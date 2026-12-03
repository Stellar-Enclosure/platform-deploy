#!/usr/bin/env python3
"""Render structural candidates and run a guarded API-only server preflight."""
import argparse
import base64
from collections import Counter
import copy
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
FIX = runpy.run_path(str(HERE / "render.py"))
B15 = FIX["B15"]
CONTEXT = "kubernetes-admin@pveprod-07-04"
ROUTE_NAMESPACE = "stellar-tenant-entry-test"
FILES = ("00-route-namespace.yaml", "10-access-and-policy.yaml", "21-entry-services-and-authority.yaml",
         "30-static-candidates.yaml", "50-publisher-candidate.yaml")
CREATE_KINDS = {"Namespace", "ServiceAccount", "Service", "ConfigMap", "Role", "RoleBinding", "ClusterRole",
                "ClusterRoleBinding", "Deployment", "CiliumNetworkPolicy", "NetworkPolicy", "BackendTLSPolicy",
                "ValidatingAdmissionPolicy", "ValidatingAdmissionPolicyBinding", "ReferenceGrant"}

REMOTE = r'''
import base64, hashlib, json, os, stat, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CONTEXT = "kubernetes-admin@pveprod-07-04"
kubeconfig = Path("/home/ops/.kube/pveprod-07-04.conf")
env = {k: v for k, v in os.environ.items() if k.lower() not in
       ("http_proxy", "https_proxy", "all_proxy", "no_proxy", "kubeconfig")}
assert not kubeconfig.is_symlink() and kubeconfig.stat().st_uid == os.getuid() and stat.S_IMODE(kubeconfig.stat().st_mode) == 0o600

def k(params, body=None):
    return subprocess.run(["/usr/bin/kubectl", f"--kubeconfig={kubeconfig}", f"--context={CONTEXT}",
                           "--request-timeout=15s", *params], env=env, input=body,
                          text=True, capture_output=True, timeout=21)

def checked(params):
    result = k(params)
    assert result.returncode == 0
    return result.stdout

assert checked(["config", "current-context"]).strip() == CONTEXT
view = json.loads(checked(["config", "view", "--minify", "--flatten", "-o", "json"]))
assert view["current-context"] == CONTEXT and len(view["clusters"]) == 1
config = view["clusters"][0]["cluster"]
assert config["server"] == "https://api.k8s.internal.egon.top:6443" and not config.get("insecure-skip-tls-verify") and not config.get("proxy-url")
ca = checked(["config", "view", "--raw", "--flatten", "--minify", "-o", "jsonpath={.clusters[0].cluster.certificate-authority-data}"])
assert hashlib.sha256(base64.b64decode(ca, validate=True)).hexdigest() == "840df8ea68a936651be582c9ab8563276ec6182cf526d2bac264cf16646a4172"
assert checked(["get", "namespace", "kube-system", "-o", "jsonpath={.metadata.uid}"]) == "d0273516-a649-4372-8292-01e7b69f9b79"

def snapshot():
    result = {}
    route_ns = "stellar-tenant-entry-test"
    result["routeNamespace"] = bool(checked(["get", "namespace", route_ns, "--ignore-not-found", "-o", "name"]).strip())
    namespaces = ["stellar-web-test", "stellar-platform-test", "stellar-permission-test", "stellar-system-test", "stellar-apps-test"]
    if result["routeNamespace"]:
        namespaces.append(route_ns)
    resources = ("deployments.apps", "horizontalpodautoscalers.autoscaling", "services", "httproutes.gateway.networking.k8s.io")
    for resource in resources:
        result[resource] = []
    def list_kind(entry):
        resource, namespace = entry
        return resource, json.loads(checked(["-n", namespace, "get", resource, "-o", "json"]))["items"]
    with ThreadPoolExecutor(max_workers=5) as pool:
        for resource, items in pool.map(list_kind, [(r, n) for r in resources for n in namespaces]):
            result[resource].extend(items)
    result["applications"] = json.loads(checked(["-n", "argocd", "get", "applications.argoproj.io", "stellar-test-shared",
        "stellar-test-wave-a", "stellar-test-wave-b", "stellar-test-wave-c", "-o", "json"]))["items"]
    result["gateway"] = json.loads(checked(["-n", "stellar-web-test", "get", "gateway.gateway.networking.k8s.io", "stellar-test-gw", "-o", "json"]))
    return result

def preview(entry):
    name, verb, body = entry
    if verb in ("create", "replace"):
        result = k([verb, "--dry-run=server", "--validate=strict", "-f", "-", "-o", "json"], json.dumps(body))
    else:
        assert verb == "gateway-cas" and name in ("gatewayValid", "gatewayBadUid", "gatewayBadRv")
        result = k(["-n", "stellar-web-test", "patch", "gateway.gateway.networking.k8s.io", "stellar-test-gw", "--dry-run=server",
                    "--type=json", "--patch-file=/dev/stdin", "-o", "json"], json.dumps(body))
    return [name, {"accepted": result.returncode == 0, "object": json.loads(result.stdout) if result.returncode == 0 else None,
                   "diagnostic": result.stderr}]

requests = json.loads(base64.b64decode(REQUESTS, validate=True))
print(json.dumps(snapshot() if requests is None else [preview(entry) for entry in requests]))
'''


def compact(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def checksum(obj):
    return sha256(compact(obj)).hexdigest()


def session(requests):
    payload = base64.b64encode(compact(requests)).decode()
    proc = subprocess.run(["ssh", "-T", "-J", "ProdPVE92", "-oBatchMode=yes", "-oConnectTimeout=8", "pve-admin", "python3 -"],
                          input=f"REQUESTS = {payload!r}\n" + REMOTE, text=True, capture_output=True, timeout=100)
    if proc.returncode:
        raise FIX["Refusal"]("Guarded Kubernetes session failed before a trustworthy preview was returned")
    return json.loads(proc.stdout)


def identity(obj):
    meta = obj["metadata"]
    return obj["kind"], meta.get("namespace", ""), meta["name"]


def protected_projection(snapshot):
    projection = {section: {"/".join(identity(item)): (item["metadata"]["uid"], item["spec"]) for item in objects}
                  for section, objects in snapshot.items() if isinstance(objects, list)}
    gate = snapshot["gateway"]
    projection["gateway"] = {"uid": gate["metadata"]["uid"], "resourceVersion": gate["metadata"]["resourceVersion"], "spec": gate["spec"]}
    projection["routeNamespace"] = snapshot["routeNamespace"]
    return projection


def no_manual_sync(snapshot):
    return all(not app.get("operation") for app in snapshot.get("applications", []))


def authored_delta(live, baseline, candidate):
    if baseline == candidate:
        return copy.deepcopy(live)
    if isinstance(live, dict) and isinstance(baseline, dict) and isinstance(candidate, dict):
        return {**{k: copy.deepcopy(v) for k, v in live.items() if k not in baseline and k not in candidate},
                **{k: authored_delta(live.get(k), baseline[k], v) if k in baseline else copy.deepcopy(v) for k, v in candidate.items()}}
    def named(items):
        return isinstance(items, list) and bool(items) and all(isinstance(i, dict) and isinstance(i.get("name"), str) for i in items)
    if all(map(named, (live, baseline, candidate))):
        before, running, after = ({item["name"]: item for item in values} for values in (baseline, live, candidate))
        return [authored_delta(running.get(k), before[k], value) if k in before else copy.deepcopy(value) for k, value in after.items()] + [
            copy.deepcopy(value) for k, value in running.items() if k not in before and k not in after]
    return copy.deepcopy(candidate)


def requests(files, before):
    source = {identity(r): r for r in FIX["CORE"]["load_waves"]() if r["kind"] == "Deployment"}
    live = {identity(r): r for r in before["deployments.apps"]}
    result = []
    reject = FIX["reject"]
    for wave in ("wave-a", "wave-b", "wave-c"):
        for obj in B15["documents"](files[f"promotions/{wave}/resources.yaml"]):
            key = identity(obj)
            if obj["kind"] != "Deployment" or obj == source[key]:
                continue
            current = copy.deepcopy(live[key])
            current.pop("status", None)
            spec = authored_delta(current["spec"], source[key]["spec"], obj["spec"])
            reject(any(spec[k] != current["spec"][k] for k in ("selector", "replicas")), "Existing selector or replicas drifted")
            current["spec"] = spec
            result.append(["replace/" + "/".join(key), "replace", current])
    for file in FILES:
        for obj in B15["documents"](files[file]):
            kind, ns, name = identity(obj)
            reject(kind not in CREATE_KINDS or kind == "Namespace" and name != ROUTE_NAMESPACE
                   or ns and not re.fullmatch(r"stellar-(web|platform|permission|system|apps|tenant-entry)-test", ns), "Unexpected preview kind or namespace")
            result.append(["create/" + "/".join(identity(obj)), "create", obj])
    patch = json.loads(files["40-gateway-listener.patch.json"])
    result.append(["gatewayValid", "gateway-cas", patch])
    for index, label, bad in ((0, "gatewayBadUid", "00000000-0000-0000-0000-000000000000"), (1, "gatewayBadRv", "0")):
        mutant = copy.deepcopy(patch)
        mutant[index]["value"] = bad
        result.append([label, "gateway-cas", mutant])
    reject(len({item[0] for item in result}) != len(result), "Duplicate preview target")
    return result


def evaluate(previews, submissions, before, after):
    counts = Counter()
    warnings = Counter()
    results = []
    for name, verb, body in submissions:
        preview = previews[name]
        accepted, current, diagnostic = preview["accepted"], preview["object"], preview["diagnostic"]
        if name == "gatewayValid":
            expected = copy.deepcopy(before["gateway"]["spec"])
            expected["listeners"].append(body[-1]["value"])
            verdict = "accepted" if accepted and current["spec"] == expected else "unexpected"
        elif name in {"gatewayBadUid", "gatewayBadRv"}:
            verdict = "casRejected" if not accepted and re.search(r"invalid|test operation", diagnostic, re.I) else "unexpected"
        elif accepted and identity(current) == identity(body):
            verdict = "accepted"
        elif not accepted and not before["routeNamespace"] and verb == "create" and identity(body)[1] == ROUTE_NAMESPACE and f'namespaces "{ROUTE_NAMESPACE}" not found' in diagnostic:
            verdict = "namespaceNotFound"
        else:
            verdict = "unexpected"
        counts[verb, verdict] += 1
        lint = Counter()
        for line in diagnostic.splitlines():
            if line.startswith("Warning:"):
                # Keep API strings private. Only fixed warning classes enter the portable report.
                category = "podSecurity" if "PodSecurity" in line else "deprecatedApi" if "deprecated" in line.lower() else "other"
                lint[category] += 1
        warnings.update(lint)
        results.append({"target": name, "verb": verb, "inputSha256": checksum(body), "outcome": verdict,
                        **({"warningCategories": dict(lint)} if lint else {})})
    old, new = map(protected_projection, (before, after))
    return {"schemaVersion": 1, "phase": "STRUCTURAL_ONLY", "serverDryRun": True,
            "collectedAtUtc": datetime.now(timezone.utc).isoformat(), "expectedContext": CONTEXT,
            "inputSnapshotSha256": checksum(old), "outputSnapshotSha256": checksum(new),
            "liveProtectedProjectionEqual": old == new, "preservedObjectCounts": {k: len(v) for k, v in old.items() if k not in ("gateway", "routeNamespace")},
            "noArgoOperationBeforeOrAfter": no_manual_sync(before) and no_manual_sync(after),
            "routeNamespacePresent": before["routeNamespace"], "totals": {"/".join(k): v for k, v in sorted(counts.items())},
            "warningsByCategory": dict(warnings),
            "validatingAdmissionPolicyPreview": "API structural admission only; runtime policy activation and denials require B2",
            "expectedGatewayCasRejections": counts["gateway-cas", "casRejected"],
            "namespaceDependentObjects": [r["target"] for r in results if r["outcome"] == "namespaceNotFound"],
            "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parameters", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--server-dry-run", action="store_true", required=True)
    args = parser.parse_args()
    reject = FIX["reject"]
    try:
        output = args.output_dir
        reject(output.exists() or output.is_symlink() or output.resolve().is_relative_to(B15["WORKSPACE"]), "Use a new directory outside the workspace")
        params = B15["read_private"](args.parameters)
        FIX["validate_parameters"](params)
        reject(params["expectedContext"] != CONTEXT or params["fix"]["provisioningPhase"] != "STRUCTURAL_ONLY", "Structural input and exact context required")
        before = session(None)
        persisted = protected_projection(before)
        legacy = [r for r in before["httproutes.gateway.networking.k8s.io"] if any(p["name"] == "stellar-test-gw" for p in r["spec"].get("parentRefs", []))]
        reject(len(legacy) != 7 or len(before["gateway"]["spec"]["listeners"]) != 7 or len(persisted["applications"]) != 4
               or len(persisted["horizontalpodautoscalers.autoscaling"]) != 17 or before["routeNamespace"], "Frozen baseline drifted")
        reject(any(a["spec"].get("syncPolicy", {}).get("automated", {}).get("enabled") is not False
                   for a in before["applications"] if a["spec"].get("syncPolicy", {}).get("automated") is not None), "Argo automation is active")
        reject(not no_manual_sync(before), "An Argo Application already has a manual operation")
        reject(any(h["spec"].get("minReplicas") != h["spec"]["maxReplicas"] for h in before["horizontalpodautoscalers.autoscaling"]), "HPA is not frozen")
        with tempfile.TemporaryDirectory(prefix="phase4b-fix-preview-") as scratch:
            files = FIX["render_bundle"](params, before["gateway"], Path(scratch))
        submissions = requests(files, before)
        answers = {}
        for start in range(0, len(submissions), 8):
            batch = submissions[start:start + 8]
            results = dict(session(batch))
            answers.update(results)
            if any(k.endswith("/unexpected") for k in evaluate(results, batch, before, before)["totals"]):
                break
        after = session(None)
        report = evaluate(answers, [entry for entry in submissions if entry[0] in answers], before, after)
        report["skippedAfterStop"] = [name for name, *_ in submissions if name not in answers]
        B15["output_files"](output, files | {
            "preview-private.json": json.dumps({"before": before, "after": after, "answers": answers}, indent=2) + "\n",
            "preview-report.json": json.dumps(report, indent=2) + "\n"})
        print(json.dumps({"totals": report["totals"], "liveProtectedProjectionEqual": report["liveProtectedProjectionEqual"]}))
        reject(not report["liveProtectedProjectionEqual"] or not report["noArgoOperationBeforeOrAfter"]
               or any(k.endswith("/unexpected") for k in report["totals"]), "Unexpected rejection, Argo operation, or protected state drift")
    except (FIX["Refusal"], OSError, KeyError, TypeError, ValueError, subprocess.TimeoutExpired) as failure:
        parser.exit(2, f"Preview stopped: {failure}" if isinstance(failure, FIX["Refusal"]) else "Preview stopped due to an invalid input or unconfirmed environment read\n")


if __name__ == "__main__":
    main()
