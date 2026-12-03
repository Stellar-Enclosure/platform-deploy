#!/usr/bin/env python3
"""Compile the owner scope command and exercise its disconnected paths against the pinned Admin API."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
MAIN = "top.egon.cola.platform.tianquan.shoubing.admin.support.bootstrap.OwnerScopeCommand"


def fixture():
    def actor(name, index, scopes):
        return {"clientId": name + "-client", "rowId": index, "version": 8, "credentialVersion": 1,
                "oldScopes": scopes, "sourceId": name + "-source", "managerClientId": name + "-manager",
                "sourceUri": f"https://{name}.test.stellar.k8s.internal.egon.top/api", "sourceVersion": 4}

    t = [f"testing:t:{i}" for i in range(5)]
    j = [f"testing:j:{i}" for i in range(10)]
    def grant(index, scopes):
        return {"rowId": index, "version": 0, "resourceVersion": 1, "oldScopes": scopes}

    return {"operationId": "65e497de-7977-4475-8fcb-3f25f0c2fea3", "expiresAt": "2999-01-01T00:00:00Z",
            "direction": "ADD", "tenantId": "123", "databaseOid": "1234",
            "actors": {"tianshu": actor("tianshu", 1001, t), "jianshen": actor("jianshen", 1002, j)},
            "grants": {"tianshu-shoubing": grant(4001, t[:2]), "tianshu-jianshen": grant(4002, t[:3]),
                       "jianshen-shoubing": grant(4003, j[:3])}}


def main(boot_inf):
    code = fixture()
    checks = 0
    with tempfile.TemporaryDirectory(prefix="phase4b-fix-owner-") as directory:
        base = Path(directory).resolve()
        cp = f"{boot_inf / 'classes'}:{boot_inf / 'lib'}/*"
        subprocess.run(["javac", "-proc:none", "-cp", cp, "-d", str(base), str(HERE / "OwnerScopeCommand.java")], check=True)
        command_path = base / "command.json"
        command_path.touch(mode=0o600)

        def call(contents, *extra):
            command_path.write_text(json.dumps(contents))
            mode = "execute" if extra else "plan"
            return subprocess.run(["java", "-cp", f"{base}:{cp}", MAIN, mode, str(base), *extra],
                                  text=True, capture_output=True, timeout=15)

        plan = call(code)
        assert plan.returncode == 0, plan.stderr
        data = json.loads(plan.stdout)
        assert data["newRows"] == 0 and data["updatedClients"] == 2 and data["updatedExistingGrants"] == 3
        assert data["steps"] == ["tianshu", "jianshen", "tianshu-shoubing", "tianshu-jianshen", "jianshen-shoubing"]
        checks += 1
        restore = call(code | {"direction": "RESTORE"})
        assert restore.returncode == 0 and json.loads(restore.stdout)["steps"] == list(reversed(data["steps"]))
        checks += 1

        for problem in ("extra-edge", "scope-injection", "duplicate-row", "stale-target", "unknown-key"):
            bad = copy.deepcopy(code)
            if problem == "extra-edge":
                bad["grants"]["tianshu-yuheng"] = bad["grants"]["tianshu-shoubing"]
            if problem == "scope-injection":
                bad["actors"]["tianshu"]["oldScopes"][0] = "service:tenant-ingress:identity-verify"
            if problem == "duplicate-row":
                bad["grants"]["tianshu-jianshen"]["rowId"] = bad["grants"]["tianshu-shoubing"]["rowId"]
            if problem == "stale-target":
                bad["grants"]["jianshen-shoubing"]["resourceVersion"] += 1
            if problem == "unknown-key":
                bad["secret"] = "nonsecret-test-placeholder"
            assert call(bad).returncode != 0, problem
            checks += 1

        for args, refusal in ((("tianshu", "0" * 64), "APPROVED_COMMAND_SHA_REQUIRED"),
                              (("tianshu", data["sha256"]), "WINDOW"),
                              (("jianshen", data["sha256"]), "PREVIOUS_STEP_REQUIRED")):
            bad = call(code, *args)
            assert bad.returncode != 0 and refusal in bad.stderr, (refusal, bad.stderr)
            assert not list(base.glob("*.started"))
            checks += 1
    print(f"{checks} owner scope plan checks passed without a connection file")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
