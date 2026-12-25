package top.egon.cola.platform.tianquan.shoubing.admin.support.bootstrap;

import java.time.Clock;
import java.time.Instant;
import java.time.ZoneId;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.springframework.dao.OptimisticLockingFailureException;
import top.egon.cola.platform.tianquan.shoubing.admin.audit.domain.bo.OAuthAuditBO;
import top.egon.cola.platform.tianquan.shoubing.admin.oauth.domain.bo.OAuthClientBO;
import top.egon.cola.platform.tianquan.shoubing.admin.resource.domain.bo.OAuthGrantBO;
import top.egon.cola.platform.tianquan.shoubing.admin.resource.domain.vo.ResourceServerVO;
import top.egon.cola.platform.tianquan.shoubing.core.resource.ClientResourceGrant;

import static top.egon.cola.platform.tianquan.shoubing.admin.support.bootstrap.OwnerScopeCommand.*;

final class TestOwnerScopeLiveCas {
    static final Instant START = Instant.parse("2026-12-04T15:50:00Z");
    static final String CMD = "a".repeat(64);
    static final String ANCHOR = "b".repeat(64);
    static int passed;

    static Command command() {
        var tian = new Actor("tianshu-client",20,100,3,List.of("a","b","c","d","e"),
                "tianshu-source","https://tianshu.test.stellar.k8s.internal.egon.top/api","tianshu-manager",5);
        var jian = new Actor("jianshen-client",21,200,7,List.of("a","b","c","d","e","f","g","h","i","j"),
                "jianshen-source","https://jianshen.test.stellar.k8s.internal.egon.top/api","jianshen-manager",6);
        return new Command("ad47b37b-7cac-4e0a-8146-87ccfa51ddeb",START.plusSeconds(120),"ADD","119667689788309504","17153",
                Map.of("tianshu",tian,"jianshen",jian),Map.of(
                "tianshu-shoubing",new Grant(40,5,9,List.of("a","b")),
                "tianshu-jianshen",new Grant(41,6,8,List.of("a","b","c")),
                "jianshen-shoubing",new Grant(42,7,9,List.of("a","b","c"))));
    }

    static Security state() { return new Security(77,4,2,81,true,"BASELINE"); }
    static Security bumped() { return new Security(77,5,3,83,true,"CLIENT_CONFIGURATION_CHANGED"); }
    static ActorAnchor anchor(Actor actor) {
        return new ActorAnchor(actor.rowId(),actor.version(),30,"approved name",300,0,80,3,state());
    }

    static final class TestClock extends Clock {
        Instant ts = START;
        @Override public ZoneId getZone() { return ZoneOffset.UTC; }
        @Override public Clock withZone(ZoneId zone) { return this; }
        @Override public Instant instant() { return ts; }
    }

    static final class Fixture implements NativeStep {
        final Command command = command();
        final List<String> committed = new ArrayList<>();
        final List<Long> submitted = new ArrayList<>();
        final List<Long> delays = new ArrayList<>();
        final Map<String, Long> tokenCount = new LinkedHashMap<>(Map.of("tianshu",30L,"jianshen",30L));
        final Map<String, Long> unexplained = new LinkedHashMap<>(Map.of("tianshu",0L,"jianshen",0L));
        final TestClock clock = new TestClock();
        int races;
        int observes;
        boolean knownUnprovedConflict;
        boolean unknownCommit;
        boolean postReadFailed;
        String conflictingReason;

        @Override public Readback observe(int prefix) {
            observes++;
            check(committed.equals(order(command).subList(0,prefix)),"fixture detects illegal restore prefix");
            if (postReadFailed && !committed.isEmpty()) throw new IllegalStateException("readback unavailable");
            Map<String, ActorRead> reads = new LinkedHashMap<>();
            for (var entry : command.actors().entrySet()) {
                String name = entry.getKey();
                var initial = anchor(entry.getValue());
                boolean actorComplete = committed.contains(name);
                int ownOperations = (actorComplete ? 1 : 0) + (int) committed.stream()
                        .filter(step -> EDGES.containsKey(step) && EDGES.get(step).actor().equals(name)).count();
                long tokens = tokenCount.get(name);
                long version = initial.version() + 2 * (tokens - initial.tokenAuditCount()) + ownOperations + unexplained.get(name);
                ActorRead current = new ActorRead(version,tokens,actorComplete ? bumped() : state());
                verifyTokenFences(initial,current,ownOperations);
                verifySecurity(initial.security(),current.security(),actorComplete);
                reads.put(name,current);
            }
            return new Readback(reads);
        }

        @Override public void submit(String step, long version) {
            submitted.add(version);
            boolean actor = ACTORS.containsKey(step);
            if (races-- > 0 || knownUnprovedConflict || conflictingReason != null) {
                if (!knownUnprovedConflict && conflictingReason == null) {
                    String client = actor ? step : EDGES.get(step).actor();
                    tokenCount.compute(client,(key,count) -> count + 1);
                }
                throw new OptimisticLockingFailureException(conflictingReason != null ? conflictingReason :
                        actor ? "OAUTH_CLIENT_VERSION_CONFLICT" : "OAuth client changed before grant mutation");
            }
            committed.add(step);
            if (unknownCommit) throw new IllegalStateException("transport result unknown");
        }

        Progress run(String step) throws InterruptedException {
            return perform(command,CMD,ANCHOR,step,this,clock,delay -> {
                delays.add(delay);
                clock.ts = clock.ts.plusMillis(delay);
            });
        }
    }

    static void check(boolean condition, String description) {
        if (!condition) throw new AssertionError(description);
    }

    interface Checked { void run() throws Exception; }

    static void accepted(String caseName, Checked test) throws Exception {
        test.run();
        passed++;
        System.out.println("PASS " + caseName);
    }

    static void rejects(String code, Checked test) throws Exception {
        try { test.run(); throw new AssertionError("Expected " + code); }
        catch (Refusal expected) { check(code.equals(expected.code), expected.code); }
    }

    public static void main(String[] args) throws Exception {
        validate(command());
        accepted("five-step prefix and actor plus grant native deltas", () -> {
            Fixture f = new Fixture();
            f.tokenCount.put("tianshu",32L);
            check(f.run("tianshu").rowVersion()==105,"live actor CAS version");
            check(f.run("jianshen").rowVersion()==201,"other actor CAS");
            check(f.run("tianshu-shoubing").actors().get("tianshu").version()==106,"first grant client fence");
            check(f.run("tianshu-jianshen").actors().get("tianshu").version()==107,"second grant client fence");
            var last = f.run("jianshen-shoubing");
            check(last.rowVersion()==8 && last.actors().get("jianshen").version()==202,"last grant");
            validateProgress(f.command,CMD,ANCHOR,"jianshen-shoubing",last);
        });
        accepted("normal ticket race three bounded retries", () -> {
            Fixture f = new Fixture();
            f.races=3;
            var done = f.run("tianshu");
            check(f.submitted.equals(List.of(100L,102L,104L,106L)) && done.attempts()==4
                    && f.delays.equals(BACKOFF_MS) && f.committed.size()==1,"read and prove every retry");
        });
        accepted("fourth native conflict terminal", () -> {
            Fixture f = new Fixture();
            f.races=4;
            rejects("CAS_NATIVE_CONFLICT_RETRY_EXHAUSTED",() -> f.run("tianshu"));
            check(f.submitted.size()==4 && f.delays.size()==3 && f.committed.isEmpty(),"four total");
        });
        accepted("real native grant conflict only with ticket proof", () -> {
            Fixture f = new Fixture();
            f.run("tianshu");
            f.run("jianshen");
            f.races=1;
            var done=f.run("tianshu-shoubing");
            check(done.expectedVersion()==5 && done.attempts()==2
                    && done.actors().get("tianshu").version()==104,"grant keeps fixed native CAS");
        });
        accepted("unproved native conflict never resubmits", () -> {
            Fixture f = new Fixture();
            f.knownUnprovedConflict=true;
            rejects("NATIVE_CONFLICT_WITHOUT_PROVEN_TOKEN_FENCE",() -> f.run("tianshu"));
            check(f.submitted.size()==1,"unproved retry prevented");
        });
        accepted("unrecognized realm conflict never retries", () -> {
            Fixture f = new Fixture();
            f.conflictingReason="OAuth realm changed before client update";
            try { f.run("tianshu"); throw new AssertionError("conflict succeeded"); }
            catch (OptimisticLockingFailureException expected) { check(f.submitted.size()==1 && f.delays.isEmpty(),"terminal conflict"); }
        });
        accepted("possible committed transport failure never retries", () -> {
            Fixture f = new Fixture();
            f.unknownCommit=true;
            try { f.run("tianshu"); throw new AssertionError("unknown commit succeeded"); }
            catch (IllegalStateException expected) { check(f.submitted.size()==1 && f.committed.size()==1 && f.delays.isEmpty(),"unknown stop"); }
        });
        accepted("failed post-commit readback never retries", () -> {
            Fixture f = new Fixture();
            f.postReadFailed=true;
            try { f.run("tianshu"); throw new AssertionError("missing readback succeeded"); }
            catch (IllegalStateException expected) { check(f.submitted.size()==1 && f.committed.size()==1 && f.delays.isEmpty(),"readback stop"); }
        });
        accepted("configuration-shaped even delta without audits is rejected", () -> {
            Fixture f = new Fixture();
            f.unexplained.put("tianshu",2L);
            rejects("CLIENT_VERSION_DELTA_NOT_EXACT_TOKEN_FENCES",() -> f.run("tianshu"));
            check(f.submitted.isEmpty(),"unexplained drift before write");
        });
        accepted("security projection mismatch is rejected", () -> {
            rejects("CLIENT_SECURITY_PROJECTION_DRIFT",() -> verifySecurity(state(),bumped(),false));
            rejects("NATIVE_CLIENT_SECURITY_CHANGE_NOT_EXACT",() -> verifySecurity(state(),state(),true));
        });
        accepted("native security audit exact event and reason precedes receipt", () -> {
            var audit = OAuthAuditBO.builder().eventType("CLIENT_SECURITY_CHANGED").result("SUCCESS")
                    .auditKind("OAUTH").reasonCode("CLIENT_CONFIGURATION_CHANGED");
            verifySecurityAudit(audit.build());
            rejects("NATIVE_CLIENT_SECURITY_AUDIT_MISMATCH",() -> verifySecurityAudit(null));
            rejects("NATIVE_CLIENT_SECURITY_AUDIT_MISMATCH",() -> verifySecurityAudit(audit.result("DENIED").build()));
        });
        accepted("configured scope and credential, source and native grant drift", () -> {
            var c = command();
            var original = c.actors().get("tianshu");
            var proof = anchor(original);
            var policy = ACTORS.get("tianshu");
            var matching = OAuthClientBO.builder().id(original.rowId()).credentialVersion(original.credentialVersion())
                    .clientName(proof.clientName()).accessTtlSeconds(300).refreshTtlSeconds(0).allowedScopes(original.oldScopes());
            verifyActorConfig(original,proof,policy,matching.build(),false);
            rejects("CLIENT_CONFIGURATION_OR_SCOPE_DRIFT",() -> verifyActorConfig(original,proof,policy,matching.credentialVersion(8L).build(),false));
            rejects("CLIENT_CONFIGURATION_OR_SCOPE_DRIFT",() -> verifyActorConfig(original,proof,policy,matching.credentialVersion(3L).allowedScopes(List.of("a")).build(),false));
            var source = new ResourceServerVO();
            source.setStatus("ACTIVE").setVersion(5).setResourceUri(original.sourceUri())
                    .setManagementClientId(original.managerClientId()).setAppCode(policy.app()).setBizCode(policy.business()).setEnvironment("test");
            verifySource(original,policy,source);
            rejects("PLATFORM_SOURCE_DRIFT",() -> verifySource(original,policy,source.setVersion(6)));
            var old = c.grants().get("tianshu-shoubing");
            var edge = EDGES.get("tianshu-shoubing");
            var grant = OAuthGrantBO.builder().id(old.rowId()).version(5L).resourceVersion(9L)
                    .allowedScopes(old.oldScopes()).status(ClientResourceGrant.Status.ACTIVE);
            verifyGrant(old,edge,grant.build(),false,false);
            rejects("GRANT_SCOPE_OR_CAS_DRIFT",() -> verifyGrant(old,edge,grant.version(6L).build(),false,false));
        });
        accepted("read-only verification protects command and anchor identity", () -> {
            Fixture f = new Fixture();
            var committed = f.run("tianshu");
            validateProgress(f.command,CMD,ANCHOR,"tianshu",committed);
            rejects("PREVIOUS_OR_COMMITTED_RECEIPT_INVALID",() -> validateProgress(f.command,CMD,"c".repeat(64),"tianshu",committed));
            check(f.submitted.size()==1,"validation does not resubmit");
        });
        accepted("deadline before attempt", () -> {
            Fixture f = new Fixture();
            f.clock.ts=START.plusSeconds(120);
            rejects("CAS_TOTAL_DEADLINE",() -> f.run("tianshu"));
            check(f.submitted.isEmpty(),"deadline blocks write");
        });
        System.out.println("OWNER_LIVE_CAS_FIXTURES_PASSED " + passed);
    }
}
