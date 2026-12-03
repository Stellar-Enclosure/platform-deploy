package top.egon.cola.platform.tianquan.shoubing.admin.support.bootstrap;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.time.Instant;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.UUID;
import org.springframework.context.ApplicationContext;
import top.egon.cola.platform.tianquan.shoubing.admin.oauth.domain.bo.OAuthClientBO;
import top.egon.cola.platform.tianquan.shoubing.admin.oauth.domain.bo.TrustedRealmBO;
import top.egon.cola.platform.tianquan.shoubing.admin.oauth.domain.dto.UpdateOAuthClientDTO;
import top.egon.cola.platform.tianquan.shoubing.admin.oauth.domain.enums.OAuthClientPurposeEnum;
import top.egon.cola.platform.tianquan.shoubing.admin.oauth.repository.OAuthClientRepository;
import top.egon.cola.platform.tianquan.shoubing.admin.oauth.service.OAuthClientService;
import top.egon.cola.platform.tianquan.shoubing.admin.oauth.service.TenantIssuerService;
import top.egon.cola.platform.tianquan.shoubing.admin.resource.domain.dto.UpsertClientResourceGrantDTO;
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
    record Progress(String operationId, String commandSha256, String step, long rowId, long rowVersion) { }

    public static void main(String[] args) {
        try {
            require(args.length >= 2, "ARGS");
            String mode = args[0];
            require(Set.of("plan", "execute").contains(mode) && args.length == (mode.equals("plan") ? 2 : 4), "ARGS");
            Path directory = PermissionBootstrapFiles.resolvedDirectory(PermissionBootstrapFiles.path(args[1]));
            ObjectMapper mapper = PermissionIdentityBootstrapCli.mapper();
            byte[] contents = PermissionBootstrapFiles.read(directory.resolve("command.json"), 65536);
            Command command = mapper.readValue(contents, Command.class);
            validate(command);
            String hash = PermissionBootstrapFiles.digest(contents);
            if (mode.equals("plan")) {
                mapper.writeValue(System.out, Map.of("sha256", hash, "direction", command.direction(), "steps", order(command),
                        "updatedClients", 2, "updatedExistingGrants", 3, "newRows", 0));
                return;
            }
            require(hash.equals(args[3]), "APPROVED_COMMAND_SHA_REQUIRED");
            String step = args[2];
            List<String> order = order(command);
            require(order.contains(step), "UNKNOWN_STEP");
            int index = order.indexOf(step);
            for (String prior : order.subList(0, index)) {
                Path path = directory.resolve(prior + ".done.json");
                require(Files.isRegularFile(path, LinkOption.NOFOLLOW_LINKS), "PREVIOUS_STEP_REQUIRED");
                Progress receipt = mapper.readValue(PermissionBootstrapFiles.read(path, 2048), Progress.class);
                require(receipt.commandSha256().equals(hash) && receipt.operationId().equals(command.operationId())
                        && receipt.step().equals(prior) && receipt.rowId() == rowId(command, prior)
                        && receipt.rowVersion() == baselineVersion(command, prior) + 1,
                        "PREVIOUS_STEP_REQUIRED");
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
            try (var connection = PermissionIdentityBootstrapCli.guardedDataSource(input).getConnection();
                 var query = connection.prepareStatement("select not pg_is_in_recovery() and ssl from pg_stat_ssl where pid=pg_backend_pid()");
                 var rows = query.executeQuery()) {
                require(rows.next() && rows.getBoolean(1) && !rows.next(), "PRIMARY_TLS");
            }
            // CREATE_NEW blocks concurrent runs and any blind retry after an ambiguous commit.
            PermissionBootstrapFiles.create(directory.resolve(step + ".started"), hash.getBytes(StandardCharsets.US_ASCII));
            try (var context = PermissionIdentityBootstrapCli.open(input, command.operationId())) {
                Owner owner = new Owner(context, command);
                owner.expectState(index);
                owner.update(step);
                owner.expectState(index + 1);
                var progress = new Progress(command.operationId(), hash, step, rowId(command, step), baselineVersion(command, step) + 1);
                PermissionBootstrapFiles.receipt(directory.resolve(step + ".done.json"), mapper.writeValueAsBytes(progress));
            }
            System.out.println("B2_OWNER_SCOPE_STEP_COMPLETE " + step);
        } catch (Exception failure) {
            System.err.println("B2_OWNER_SCOPE_STOP " + (failure instanceof Refusal refusal ? refusal.code : failure.getClass().getSimpleName()));
            System.exit(1);
        }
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

    static final class Owner {
        final Command command;
        final TrustedRealmBO tenant;
        final TrustedRealmBO platform;
        final OAuthClientRepository clients;
        final OAuthGrantRepository grants;
        final OAuthClientService clientOwner;
        final ResourceServerService resourceOwner;

        Owner(ApplicationContext context, Command command) {
            this.command = command;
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

        void expectState(int completedCount) {
            List<String> completed = order(command).subList(0, completedCount);
            boolean adding = command.direction().equals("ADD");
            for (var entry : ACTORS.entrySet()) {
                String key = entry.getKey();
                ActorPolicy policy = entry.getValue();
                Actor a = command.actors().get(key);
                var client = liveClient(tenant, a.clientId(), policy.app());
                boolean changed = completed.contains(key);
                require(client.getId() == a.rowId() && client.getVersion() == a.version() + (changed ? 1 : 0)
                        && client.getCredentialVersion() == a.credentialVersion()
                        && Set.copyOf(client.getAllowedScopes()).equals(scopes(a.oldScopes(), policy.additions(), changed == adding)),
                        "CLIENT_SCOPE_OR_CAS_DRIFT");
                var source = resourceOwner.detail(platform, a.sourceId());
                require("ACTIVE".equals(source.getStatus()) && source.getVersion() == a.sourceVersion()
                        && a.sourceUri().equals(source.getResourceUri()) && a.managerClientId().equals(source.getManagementClientId())
                        && policy.app().equals(source.getAppCode()) && policy.business().equals(source.getBizCode())
                        && "test".equals(source.getEnvironment()), "PLATFORM_SOURCE_DRIFT");
                liveClient(platform, a.managerClientId(), policy.app());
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
                require(grant.getId() == g.rowId() && grant.getVersion() == g.version() + (changed ? 1 : 0)
                        && grant.getResourceVersion() == g.resourceVersion() && "ACTIVE".equals(grant.getStatus().name())
                        && Set.copyOf(grant.getAllowedScopes()).equals(scopes(g.oldScopes(), Set.of(policy.addition()), changed == adding)),
                        "GRANT_SCOPE_OR_CAS_DRIFT");
            }
        }

        void update(String step) {
            boolean adding = command.direction().equals("ADD");
            if (ACTORS.containsKey(step)) {
                Actor a = command.actors().get(step);
                ActorPolicy policy = ACTORS.get(step);
                var client = liveClient(tenant, a.clientId(), policy.app());
                clientOwner.update(tenant, a.clientId(), new UpdateOAuthClientDTO(client.getClientName(), client.getStatus(),
                        client.getAccessTtlSeconds(), client.getRefreshTtlSeconds(), a.version(),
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
