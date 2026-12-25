package top.egon.cola.platform.tianquan.shoubing.admin.support.bootstrap;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.time.Instant;
import java.time.Clock;
import java.sql.Timestamp;
import java.util.LinkedHashMap;
import java.util.Objects;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.UUID;
import org.springframework.context.ApplicationContext;
import org.springframework.dao.OptimisticLockingFailureException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.support.TransactionTemplate;
import top.egon.cola.component.common.crypto.digest.Digests;
import top.egon.cola.platform.tianquan.shoubing.admin.audit.domain.bo.OAuthAuditBO;
import top.egon.cola.platform.tianquan.shoubing.admin.audit.repository.OAuthAuditRepository;
import top.egon.cola.platform.tianquan.shoubing.admin.support.outbox.OAuthOutboxIdentity;
import top.egon.cola.platform.tianquan.shoubing.admin.token.domain.enums.OAuthSecurityTargetEnum;
import top.egon.cola.platform.tianquan.shoubing.admin.token.repository.OAuthSecurityStateRepository;
import top.egon.cola.platform.tianquan.shoubing.admin.oauth.domain.bo.OAuthClientBO;
import top.egon.cola.platform.tianquan.shoubing.admin.oauth.domain.bo.TrustedRealmBO;
import top.egon.cola.platform.tianquan.shoubing.admin.oauth.domain.dto.UpdateOAuthClientDTO;
import top.egon.cola.platform.tianquan.shoubing.admin.oauth.domain.enums.OAuthClientPurposeEnum;
import top.egon.cola.platform.tianquan.shoubing.admin.oauth.repository.OAuthClientRepository;
import top.egon.cola.platform.tianquan.shoubing.admin.oauth.service.OAuthClientService;
import top.egon.cola.platform.tianquan.shoubing.admin.oauth.service.TenantIssuerService;
import top.egon.cola.platform.tianquan.shoubing.admin.resource.domain.bo.OAuthGrantBO;
import top.egon.cola.platform.tianquan.shoubing.admin.resource.domain.dto.UpsertClientResourceGrantDTO;
import top.egon.cola.platform.tianquan.shoubing.admin.resource.domain.vo.ResourceServerVO;
import top.egon.cola.platform.tianquan.shoubing.admin.resource.repository.OAuthGrantRepository;
import top.egon.cola.platform.tianquan.shoubing.admin.resource.service.ResourceServerService;
import top.egon.cola.platform.tianquan.shoubing.core.oauth.OAuthClient;
import top.egon.cola.platform.tianquan.shoubing.core.resource.ResourceGrantType;

/** Restricted native command for the two existing B2 clients and their three existing grants. */
public final class OwnerScopeCommand {
    static final String ORIGIN = "https://shoubing.test.stellar.k8s.internal.egon.top";
    static final String DATABASE = "tianquan_shoubing_test";
    static final String PREFIX = "service:tenant-ingress:";
    static final String IDENTITY = PREFIX + "identity-provision";
    static final String AUTHORIZATION = PREFIX + "authorization-execute";
    static final String VERIFY = PREFIX + "identity-verify";
    static final Set<String> ADDITIONS = Set.of(IDENTITY, AUTHORIZATION, VERIFY);
    static final List<String> FORWARD = List.of("tianshu", "jianshen", "tianshu-shoubing", "tianshu-jianshen", "jianshen-shoubing");
    static final Map<String, ActorPolicy> ACTORS = Map.of(
            "tianshu", new ActorPolicy("tianshu", "xingyuan", 5, Set.of(IDENTITY, AUTHORIZATION)),
            "jianshen", new ActorPolicy("tianquan-jianshen", "permission", 10, Set.of(VERIFY)));
    static final Map<String, EdgePolicy> EDGES = Map.of(
            "tianshu-shoubing", new EdgePolicy("tianshu", "shoubing", 2, IDENTITY),
            "tianshu-jianshen", new EdgePolicy("tianshu", "jianshen", 3, AUTHORIZATION),
            "jianshen-shoubing", new EdgePolicy("jianshen", "shoubing", 3, VERIFY));

    record ActorPolicy(String app, String business, int oldScopeCount, Set<String> additions) { }
    record EdgePolicy(String actor, String audience, int oldScopeCount, String addition) { }
    record Actor(String clientId, long rowId, long version, long credentialVersion, List<String> oldScopes,
                 String sourceId, String sourceUri, String managerClientId, long sourceVersion) { }
    record Grant(long rowId, long version, long resourceVersion, List<String> oldScopes) { }
    record Command(String operationId, Instant expiresAt, String direction, String tenantId, String databaseOid,
                   Map<String, Actor> actors, Map<String, Grant> grants) { }
    static final int MAX_ATTEMPTS = 4;
    static final List<Long> BACKOFF_MS = List.of(100L, 200L, 300L);

    record Security(long id, long version, long generation, long revision, boolean enabled, String reasonCode) { }
    record ActorAnchor(long rowId, long version, long tokenAuditCount, String clientName, int accessTtlSeconds,
                       int refreshTtlSeconds, long managerRowId, long managerCredentialVersion, Security security) { }
    record Anchor(String commandSha256, Instant auditSince, Instant capturedAt, Map<String, ActorAnchor> actors) { }
    record ActorRead(long version, long tokenAuditCount, Security security) { }
    record Readback(Map<String, ActorRead> actors) { }
    record Progress(String operationId, String commandSha256, String anchorSha256, String step, long rowId,
                    long expectedVersion, long rowVersion, long observedRowVersion, int attempts,
                    Map<String, ActorRead> actors) { }

    interface NativeStep {
        Readback observe(int count);
        void submit(String step, long version);
    }

    interface Delay {
        void pause(long millis) throws InterruptedException;
    }

    public static void main(String[] args) {
        try {
            require(args.length >= 2, "ARGS");
            String mode = args[0];
            require(Set.of("plan", "execute", "verify").contains(mode)
                    && args.length == (mode.equals("plan") ? 2 : 5), "ARGS");
            Path directory = PermissionBootstrapFiles.resolvedDirectory(PermissionBootstrapFiles.path(args[1]));
            ObjectMapper mapper = PermissionIdentityBootstrapCli.mapper();
            byte[] contents = PermissionBootstrapFiles.read(directory.resolve("command.json"), 65536);
            Command command = mapper.readValue(contents, Command.class);
            validate(command);
            String hash = PermissionBootstrapFiles.digest(contents);
            if (mode.equals("plan")) {
                mapper.writeValue(System.out, Map.of("sha256", hash, "direction", command.direction(), "steps", order(command),
                        "updatedClients", 2, "updatedExistingGrants", 3, "newRows", 0,
                        "ownerScopeContract", "LIVE_TOKEN_FENCE_PROOF_V2", "maximumCasAttempts", MAX_ATTEMPTS));
                return;
            }
            require(hash.equals(args[3]), "APPROVED_COMMAND_SHA_REQUIRED");
            var anchorContents = PermissionBootstrapFiles.read(directory.resolve("version-anchor.json"), 16384);
            require(PermissionBootstrapFiles.digest(anchorContents).equals(args[4]), "APPROVED_ANCHOR_SHA_REQUIRED");
            Anchor anchor = mapper.readValue(anchorContents, Anchor.class);
            validateAnchor(command, hash, anchor);
            String step = args[2];
            List<String> order = order(command);
            require(order.contains(step), "UNKNOWN_STEP");
            int index = order.indexOf(step);
            for (String prior : order.subList(0, index)) {
                Path path = directory.resolve(prior + ".done.json");
                require(Files.isRegularFile(path, LinkOption.NOFOLLOW_LINKS), "PREVIOUS_STEP_REQUIRED");
                Progress receipt = mapper.readValue(PermissionBootstrapFiles.read(path, 8192), Progress.class);
                validateProgress(command, hash, args[4], prior, receipt);
            }
            Instant now = Instant.now();
            require(command.expiresAt().isAfter(now) && !command.expiresAt().isAfter(now.plusSeconds(4 * 3600)), "WINDOW");
            var input = mapper.readValue(PermissionBootstrapFiles.read(directory.resolve("connection.json"), 16384),
                    PermissionIdentityBootstrapCommand.Connection.class);
            PermissionIdentityBootstrapCli.validateConnection(input);
            require(DATABASE.equals(input.databaseName()) && command.databaseOid().equals(input.databaseOid())
                    && "shoubing_migrate".equals(input.username()) && "shoubing_owner".equals(input.databaseOwner())
                    && ORIGIN.equals(input.publicOrigin().toString()) && input.platformStoragePartitionId() == 1
                    && input.platformManagementTenantId() == Long.parseLong(command.tenantId()) && input.idMachineId() == 722
                    && input.jdbcUrl().startsWith("jdbc:postgresql://pg-test-rw.data-test.svc.cluster.local:5432/"
                           + DATABASE + "?sslmode=verify-full&sslrootcert=/"), "FIXED_TARGET");
            B2OwnerTransportGuard.verify(input);
            Path done = directory.resolve(step + ".done.json");
            boolean recorded = Files.isRegularFile(done, LinkOption.NOFOLLOW_LINKS);
            if (mode.equals("verify") || recorded) {
                require(recorded, "NO_COMMITTED_RECEIPT_FOR_READ_ONLY_VERIFY");
                Progress stored = mapper.readValue(PermissionBootstrapFiles.read(done, 8192), Progress.class);
                validateProgress(command, hash, args[4], step, stored);
                try (var context = PermissionIdentityBootstrapCli.open(input, command.operationId())) {
                    var owner = new Owner(context, command, anchor);
                    Readback current = owner.observe(index + 1);
                    requireNonDecreasing(stored.actors(), current.actors());
                }
                System.out.println("B2_OWNER_SCOPE_ALREADY_COMMITTED " + step);
                return;
            }
            // Never replace this marker. Interruption or unrecognized failure requires independent read-only reconciliation.
            PermissionBootstrapFiles.create(directory.resolve(step + ".started"), hash.getBytes(StandardCharsets.US_ASCII));
            try (var context = PermissionIdentityBootstrapCli.open(input, command.operationId())) {
                Owner owner = new Owner(context, command, anchor);
                Progress progress = perform(command, hash, args[4], step, owner, Clock.systemUTC(), Thread::sleep);
                PermissionBootstrapFiles.receipt(done, mapper.writeValueAsBytes(progress));
            }
            System.out.println("B2_OWNER_SCOPE_STEP_COMPLETE " + step);
        } catch (Exception failure) {
            System.err.println("B2_OWNER_SCOPE_STOP " + (failure instanceof Refusal refusal ? refusal.code : failure.getClass().getSimpleName()));
            System.exit(1);
        }
    }

    static void validateAnchor(Command command, String hash, Anchor anchor) {
        Instant now = Instant.now();
        require(hash.equals(anchor.commandSha256()) && anchor.actors().keySet().equals(ACTORS.keySet())
                && !anchor.auditSince().isAfter(anchor.capturedAt()) && !anchor.capturedAt().isAfter(now)
                && !anchor.auditSince().isBefore(now.minusSeconds(4 * 3600))
                && anchor.capturedAt().isBefore(command.expiresAt()), "ANCHOR_COMMAND_OR_AUDIT_WINDOW_MISMATCH");
        for (var entry : anchor.actors().entrySet()) {
            Actor binding = command.actors().get(entry.getKey());
            ActorAnchor fact = entry.getValue();
            require(fact.rowId() == binding.rowId() && fact.version() == binding.version()
                    && fact.tokenAuditCount() >= 0 && fact.tokenAuditCount() <= 100_000
                    && fact.clientName() != null && !fact.clientName().isBlank() && fact.clientName().length() <= 200
                    && fact.clientName().equals(fact.clientName().strip())
                    && fact.accessTtlSeconds() >= 300 && fact.accessTtlSeconds() <= 600 && fact.refreshTtlSeconds() == 0
                    && fact.managerRowId() > 0 && fact.managerCredentialVersion() > 0
                    && fact.security().enabled() && fact.security().id() > 0 && fact.security().generation() >= 0
                    && fact.security().version() >= 0 && fact.security().revision() >= 0
                    && id(fact.security().reasonCode()), "ANCHOR_CLIENT_OR_SECURITY_IDENTITY_INVALID");
        }
    }

    static void validateProgress(Command command, String hash, String anchorHash, String step, Progress progress) {
        boolean actor = ACTORS.containsKey(step);
        require(progress.commandSha256().equals(hash) && progress.anchorSha256().equals(anchorHash)
                && progress.operationId().equals(command.operationId()) && progress.step().equals(step)
                && progress.rowId() == rowId(command, step) && progress.expectedVersion() >= baselineVersion(command, step)
                && (actor || progress.expectedVersion() == baselineVersion(command, step))
                && progress.rowVersion() == Math.addExact(progress.expectedVersion(), 1)
                && progress.observedRowVersion() >= progress.rowVersion()
                && progress.attempts() >= 1 && progress.attempts() <= MAX_ATTEMPTS
                && progress.actors().keySet().equals(ACTORS.keySet())
                && (!actor && progress.observedRowVersion() == progress.rowVersion()
                    || actor && progress.actors().get(step).version() == progress.observedRowVersion()),
                "PREVIOUS_OR_COMMITTED_RECEIPT_INVALID");
    }

    static Progress perform(Command command, String hash, String anchorHash, String step,
                            NativeStep owner, Clock clock, Delay delay) throws InterruptedException {
        int index = order(command).indexOf(step);
        boolean actor = ACTORS.containsKey(step);
        String caller = actor ? step : EDGES.get(step).actor();
        Instant deadline = clock.instant().plusSeconds(45);
        if (deadline.isAfter(command.expiresAt())) deadline = command.expiresAt();
        Readback before = null;
        for (int attempt = 1; attempt <= MAX_ATTEMPTS; attempt++) {
            require(clock.instant().isBefore(deadline), "CAS_TOTAL_DEADLINE");
            Readback fresh = owner.observe(index);
            if (before != null) {
                requireNonDecreasing(before.actors(), fresh.actors());
                var old = before.actors().get(caller);
                var current = fresh.actors().get(caller);
                require(current.version() > old.version() && current.tokenAuditCount() > old.tokenAuditCount()
                        && current.version() - old.version() == Math.multiplyExact(2, current.tokenAuditCount() - old.tokenAuditCount()),
                        "NATIVE_CONFLICT_WITHOUT_PROVEN_TOKEN_FENCE");
            }
            before = fresh;
            long version = actor ? before.actors().get(step).version() : baselineVersion(command, step);
            require(clock.instant().isBefore(deadline), "CAS_TOTAL_DEADLINE");
            try {
                owner.submit(step, version);
            } catch (OptimisticLockingFailureException conflict) {
                if (!isProvenUncommittedConflict(actor, conflict)) throw conflict;
                require(attempt < MAX_ATTEMPTS, "CAS_NATIVE_CONFLICT_RETRY_EXHAUSTED");
                long backoff = BACKOFF_MS.get(attempt - 1);
                require(clock.instant().plusMillis(backoff).isBefore(deadline), "CAS_TOTAL_DEADLINE");
                delay.pause(backoff);
                continue;
            }
            // Never enter the retry branch after native update has returned, even if readback fails.
            Readback after = owner.observe(index + 1);
            requireNonDecreasing(before.actors(), after.actors());
            long committed = Math.addExact(version, 1);
            long seen = actor ? after.actors().get(step).version() : committed;
            require(seen >= committed, "COMMITTED_NATIVE_VERSION_NOT_OBSERVED");
            return new Progress(command.operationId(), hash, anchorHash, step, rowId(command, step),
                    version, committed, seen, attempt, after.actors());
        }
        throw new Refusal("CAS_NATIVE_CONFLICT_RETRY_EXHAUSTED");
    }

    static boolean isProvenUncommittedConflict(boolean actor, OptimisticLockingFailureException failure) {
        return (actor ? "OAUTH_CLIENT_VERSION_CONFLICT" : "OAuth client changed before grant mutation").equals(failure.getMessage())
                && failure.getCause() == null && failure.getSuppressed().length == 0;
    }

    static void requireNonDecreasing(Map<String, ActorRead> before, Map<String, ActorRead> after) {
        require(before.keySet().equals(ACTORS.keySet()) && after.keySet().equals(ACTORS.keySet()), "ACTOR_READBACK_MATRIX");
        before.forEach((name, known) -> {
            ActorRead current = after.get(name);
            require(current.version() >= known.version() && current.tokenAuditCount() >= known.tokenAuditCount()
                    && current.security().generation() >= known.security().generation(),
                    "UNEXPECTED_VERSION_OR_AUDIT_DECREASE");
        });
    }

    static void verifyTokenFences(ActorAnchor anchor, ActorRead current, int ownOperations) {
        long issued = Math.subtractExact(current.tokenAuditCount(), anchor.tokenAuditCount());
        require(issued >= 0 && issued <= 100_000 && current.version() ==
                Math.addExact(Math.addExact(anchor.version(), ownOperations), Math.multiplyExact(2, issued)),
                "CLIENT_VERSION_DELTA_NOT_EXACT_TOKEN_FENCES");
    }

    static void verifySecurity(Security baseline, Security live, boolean actorStepCompleted) {
        if (!actorStepCompleted) {
            require(baseline.equals(live), "CLIENT_SECURITY_PROJECTION_DRIFT");
            return;
        }
        require(live.id() == baseline.id() && live.enabled() && live.version() == Math.addExact(baseline.version(), 1)
                && live.generation() == Math.addExact(baseline.generation(), 1) && live.revision() > baseline.revision()
                && "CLIENT_CONFIGURATION_CHANGED".equals(live.reasonCode()), "NATIVE_CLIENT_SECURITY_CHANGE_NOT_EXACT");
    }

    static void verifySecurityAudit(OAuthAuditBO recorded) {
        require(recorded != null && "CLIENT_SECURITY_CHANGED".equals(recorded.getEventType())
                && "SUCCESS".equals(recorded.getResult()) && "OAUTH".equals(recorded.getAuditKind())
                && "CLIENT_CONFIGURATION_CHANGED".equals(recorded.getReasonCode()),
                "NATIVE_CLIENT_SECURITY_AUDIT_MISMATCH");
    }

    static void verifyActorConfig(Actor approved, ActorAnchor signed, ActorPolicy policy,
                                  OAuthClientBO client, boolean added) {
        require(client.getId() == approved.rowId() && client.getCredentialVersion() == approved.credentialVersion()
                && signed.clientName().equals(client.getClientName()) && signed.accessTtlSeconds() == client.getAccessTtlSeconds()
                && signed.refreshTtlSeconds() == client.getRefreshTtlSeconds()
                && Set.copyOf(client.getAllowedScopes()).equals(scopes(approved.oldScopes(), policy.additions(), added)),
                "CLIENT_CONFIGURATION_OR_SCOPE_DRIFT");
    }

    static void verifySource(Actor approved, ActorPolicy policy, ResourceServerVO source) {
        require("ACTIVE".equals(source.getStatus()) && source.getVersion() == approved.sourceVersion()
                && approved.sourceUri().equals(source.getResourceUri()) && approved.managerClientId().equals(source.getManagementClientId())
                && policy.app().equals(source.getAppCode()) && policy.business().equals(source.getBizCode())
                && "test".equals(source.getEnvironment()), "PLATFORM_SOURCE_DRIFT");
    }

    static void verifyGrant(Grant approved, EdgePolicy policy, OAuthGrantBO grant, boolean changed, boolean added) {
        require(grant.getId() == approved.rowId() && grant.getVersion() == approved.version() + (changed ? 1 : 0)
                && grant.getResourceVersion() == approved.resourceVersion() && "ACTIVE".equals(grant.getStatus().name())
                && Set.copyOf(grant.getAllowedScopes()).equals(scopes(approved.oldScopes(), Set.of(policy.addition()), added)),
                "GRANT_SCOPE_OR_CAS_DRIFT");
    }

    static void validate(Command c) {
        require(UUID.fromString(c.operationId()).toString().equals(c.operationId()) && c.expiresAt() != null
                && Set.of("ADD", "RESTORE").contains(c.direction()) && c.tenantId().matches("[1-9][0-9]{1,18}")
                && c.databaseOid().matches("[1-9][0-9]{0,9}"), "COMMAND");
        require(c.actors().keySet().equals(ACTORS.keySet()) && c.grants().keySet().equals(EDGES.keySet()), "EXACT_MATRIX");
        Set<String> ids = new HashSet<>();
        Set<Long> rows = new HashSet<>();
        for (var entry : ACTORS.entrySet()) {
            Actor a = c.actors().get(entry.getKey());
            require(id(a.clientId()) && id(a.sourceId()) && id(a.managerClientId())
                    && ids.add(a.clientId()) && ids.add(a.sourceId()) && ids.add(a.managerClientId()), "DUPLICATE_OR_INVALID_ACTOR_ID");
            require(a.rowId() > 0 && rows.add(a.rowId()) && validVersion(a.version()) && validVersion(a.sourceVersion())
                    && a.credentialVersion() > 0 && a.sourceUri().matches("https://[a-z-]+\\.test\\.stellar\\.k8s\\.internal\\.egon\\.top/[A-Za-z0-9/_:-]+"),
                    "ACTOR_BASELINE");
            oldScopes(a.oldScopes(), entry.getValue().oldScopeCount());
        }
        rows.clear();
        for (var entry : EDGES.entrySet()) {
            Grant g = c.grants().get(entry.getKey());
            require(g.rowId() > 0 && rows.add(g.rowId()) && validVersion(g.version()) && validVersion(g.resourceVersion()), "GRANT_BASELINE");
            oldScopes(g.oldScopes(), entry.getValue().oldScopeCount());
            require(c.actors().get(entry.getValue().actor()).oldScopes().containsAll(g.oldScopes()), "OLD_GRANT_SUBSET_REQUIRED");
        }
        require(c.grants().get("tianshu-shoubing").resourceVersion() == c.grants().get("jianshen-shoubing").resourceVersion(),
                "SAME_AUDIENCE_VERSION_REQUIRED");
    }

    static void oldScopes(List<String> scopes, int count) {
        require(scopes.size() == count && new HashSet<>(scopes).size() == count
                && scopes.stream().allMatch(s -> s != null && s.matches("[A-Za-z0-9._:-]{1,128}"))
                && Collections.disjoint(scopes, ADDITIONS), "UNAPPROVED_SCOPE_OR_BASELINE");
    }

    static boolean id(String value) { return value != null && value.matches("[A-Za-z0-9._:-]{1,128}"); }

    static boolean validVersion(long value) { return value >= 0 && value < Long.MAX_VALUE; }

    static List<String> order(Command c) { return c.direction().equals("ADD") ? FORWARD : FORWARD.reversed(); }

    static long rowId(Command c, String step) { return ACTORS.containsKey(step) ? c.actors().get(step).rowId() : c.grants().get(step).rowId(); }

    static long baselineVersion(Command c, String step) {
        return ACTORS.containsKey(step) ? c.actors().get(step).version() : c.grants().get(step).version();
    }

    static Set<String> scopes(List<String> old, Set<String> added, boolean active) {
        var scopes = new TreeSet<>(old);
        if (active) scopes.addAll(added);
        return scopes;
    }

    static void require(boolean condition, String code) { if (!condition) throw new Refusal(code); }

    static final class Refusal extends RuntimeException {
        final String code;
        Refusal(String code) { this.code = code; }
    }

    static final class Owner implements NativeStep {
        final Command command;
        final Anchor anchor;
        final TransactionTemplate readonly;
        final JdbcTemplate jdbc;
        final OAuthSecurityStateRepository security;
        final OAuthAuditRepository audit;
        final OAuthOutboxIdentity outboxIdentity;
        final TrustedRealmBO tenant;
        final TrustedRealmBO platform;
        final OAuthClientRepository clients;
        final OAuthGrantRepository grants;
        final OAuthClientService clientOwner;
        final ResourceServerService resourceOwner;

        Owner(ApplicationContext context, Command command, Anchor anchor) {
            this.command = command;
            this.anchor = anchor;
            readonly = new TransactionTemplate(context.getBean("transactionManager", PlatformTransactionManager.class));
            readonly.setReadOnly(true);
            readonly.setIsolationLevel(TransactionDefinition.ISOLATION_REPEATABLE_READ);
            readonly.setTimeout(12);
            jdbc = new JdbcTemplate(context.getBean("dataSource", javax.sql.DataSource.class));
            jdbc.setQueryTimeout(10);
            security = context.getBean(OAuthSecurityStateRepository.class);
            audit = context.getBean(OAuthAuditRepository.class);
            outboxIdentity = context.getBean(OAuthOutboxIdentity.class);
            var issuers = context.getBean(TenantIssuerService.class);
            tenant = issuers.resolveExactIssuer(URI.create(ORIGIN + "/tenants/" + command.tenantId()));
            platform = issuers.resolveExactIssuer(URI.create(ORIGIN + "/platform"));
            clients = context.getBean(OAuthClientRepository.class);
            grants = context.getBean(OAuthGrantRepository.class);
            clientOwner = context.getBean(OAuthClientService.class);
            resourceOwner = context.getBean(ResourceServerService.class);
        }

        OAuthClientBO liveClient(TrustedRealmBO realm, String clientId, String app) {
            var client = clients.findByClientId(realm, clientId).orElseThrow();
            require(client.getStatus() == OAuthClient.Status.ACTIVE && client.getPurpose() == OAuthClientPurposeEnum.SERVICE
                    && client.getClientType() == OAuthClient.ClientType.CONFIDENTIAL && !client.isBrowserBound()
                    && client.getRedirectUris().isEmpty() && client.getResourceUris().isEmpty() && client.getPostLogoutRedirectUris().isEmpty()
                    && app.equals(client.getAppId()), "CLIENT_IDENTITY_DRIFT");
            return client;
        }

        @Override
        public Readback observe(int completedCount) {
            return Objects.requireNonNull(readonly.execute(status -> expectState(completedCount)));
        }

        Readback expectState(int completedCount) {
            List<String> completed = order(command).subList(0, completedCount);
            Map<String, ActorRead> facts = new LinkedHashMap<>();
            boolean adding = command.direction().equals("ADD");
            for (var entry : ACTORS.entrySet()) {
                String key = entry.getKey();
                ActorPolicy policy = entry.getValue();
                Actor a = command.actors().get(key);
                var client = liveClient(tenant, a.clientId(), policy.app());
                boolean changed = completed.contains(key);
                ActorAnchor signed = anchor.actors().get(key);
                verifyActorConfig(a, signed, policy, client, changed == adding);
                var projection = security.findByTarget(tenant, OAuthSecurityTargetEnum.CLIENT, Long.toString(a.rowId())).orElseThrow();
                Security state = new Security(projection.getId(), projection.getVersion(), projection.getGeneration(),
                        projection.getRevision(), projection.isEnabled(), projection.getReasonCode());
                long count = tokenAudits(a.rowId());
                ActorRead current = new ActorRead(client.getVersion(), count, state);
                int ownChanges = (changed ? 1 : 0) + (int) completed.stream()
                        .filter(step -> EDGES.containsKey(step) && key.equals(EDGES.get(step).actor())).count();
                verifyTokenFences(signed, current, ownChanges);
                verifySecurity(signed.security(), state, changed);
                if (changed) requireSecurityAudit(a.rowId(), state.revision());
                facts.put(key, current);
                var source = resourceOwner.detail(platform, a.sourceId());
                verifySource(a, policy, source);
                var manager = liveClient(platform, a.managerClientId(), policy.app());
                require(manager.getId() == signed.managerRowId() && manager.getCredentialVersion() == signed.managerCredentialVersion(),
                        "PLATFORM_MANAGER_IDENTITY_OR_CREDENTIAL_DRIFT");
            }
            for (var entry : EDGES.entrySet()) {
                String key = entry.getKey();
                EdgePolicy policy = entry.getValue();
                Grant g = command.grants().get(key);
                Actor a = command.actors().get(policy.actor());
                String resourceId = "stellar-test-" + policy.audience();
                var resource = resourceOwner.detail(platform, resourceId);
                require(resource.getVersion() == g.resourceVersion() && "ACTIVE".equals(resource.getStatus())
                        && "test".equals(resource.getEnvironment())
                        && ("https://" + policy.audience() + ".test.stellar.k8s.internal.egon.top/api").equals(resource.getResourceUri()),
                        "TARGET_AUDIENCE_DRIFT");
                var grant = grants.findGrant(tenant, a.rowId(), resourceId, ResourceGrantType.CLIENT_CREDENTIALS).orElseThrow();
                boolean changed = completed.contains(key);
                verifyGrant(g, policy, grant, changed, changed == adding);
            }
            return new Readback(Map.copyOf(facts));
        }

        long tokenAudits(long actorId) {
            return Objects.requireNonNull(jdbc.queryForObject("""
                    SELECT count(*) FROM tianquan_oauth.oauth_audit
                     WHERE tenant_id = ? AND occurred_at >= ? AND deleted_at IS NULL
                       AND client_ref = ? AND subject_ref IS NULL AND event_type = 'CLIENT_CREDENTIALS_TOKEN_ISSUED'
                       AND reason_code = 'CLIENT_CREDENTIALS_TOKEN_ISSUED' AND result = 'SUCCESS' AND audit_kind = 'OAUTH'
                    """, Long.class, tenant.getStoragePartitionId(), Timestamp.from(anchor.auditSince()),
                    Digests.sha256Hex(Long.toString(actorId))));
        }

        void requireSecurityAudit(long rowId, long revision) {
            String key = "oauth-security:" + tenant.getRealmKey() + ":"
                    + OAuthSecurityTargetEnum.CLIENT.getCode() + ":" + rowId + ":" + revision;
            String id = outboxIdentity.forTenant("oauth_security_state", tenant.getStoragePartitionId()).messageId(Digests.sha256Hex(key));
            verifySecurityAudit(audit.findByEventId(tenant, id).orElse(null));
        }

        @Override
        public void submit(String step, long expectedLiveVersion) {
            boolean adding = command.direction().equals("ADD");
            if (ACTORS.containsKey(step)) {
                Actor a = command.actors().get(step);
                ActorPolicy policy = ACTORS.get(step);
                var signed = anchor.actors().get(step);
                clientOwner.update(tenant, a.clientId(), new UpdateOAuthClientDTO(signed.clientName(), OAuthClient.Status.ACTIVE,
                        signed.accessTtlSeconds(), signed.refreshTtlSeconds(), expectedLiveVersion,
                        List.copyOf(scopes(a.oldScopes(), policy.additions(), adding))));
                return;
            }
            EdgePolicy policy = EDGES.get(step);
            Grant g = command.grants().get(step);
            resourceOwner.putGrant(tenant, platform, command.actors().get(policy.actor()).clientId(), "stellar-test-" + policy.audience(),
                    UpsertClientResourceGrantDTO.of(ResourceGrantType.CLIENT_CREDENTIALS, command.tenantId(),
                            scopes(g.oldScopes(), Set.of(policy.addition()), adding), g.resourceVersion(), g.version()));
        }
    }
}
