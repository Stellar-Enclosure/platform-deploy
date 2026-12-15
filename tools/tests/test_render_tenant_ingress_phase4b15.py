#!/usr/bin/env python3
"""Offline tests for the Phase 4B-1.5 stable workload boundary."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

import yaml

if __package__:
    from ._ingress_baseline import ingress_checkout
else:
    from _ingress_baseline import ingress_checkout

PLATFORM_ROOT = Path(__file__).resolve().parents[2]
HERE = PLATFORM_ROOT / "candidates/pve-test/tenant-ingress-phase4b15"
ROOT = Path(os.environ.get("STELLAR_TEST_PLATFORM_ROOT", str(PLATFORM_ROOT)))
OLD = ROOT / "candidates/pve-test/tenant-ingress-phase4b"
RENDERER = Path(os.environ.get("STELLAR_TEST_RENDERER", str(HERE / "render.py")))
CORE = runpy.run_path(str(OLD / "render.py"))
TEST_CORE = runpy.run_path(str(OLD / "test_render.py"))
MARKER = "stellar.io/entry-variant"
APP = "app.kubernetes.io/name"
PREFIX = "egon.cola.platform.tianquan.shoubing.tenant-ingress."
HPA_COUNTS = {
    "stellar-apps-test/mcp-access-service": 1,
    "stellar-apps-test/model-access-service": 1,
    "stellar-apps-test/tianji-agent-api": 1,
    "stellar-apps-test/tianji-process-api": 1,
    "stellar-apps-test/yaoguang-stable": 1,
    "stellar-permission-test/tianquan-jianshen": 1,
    "stellar-permission-test/tianquan-shoubing-stable": 1,
    "stellar-platform-test/tianshu-admin-stable": 1,
    "stellar-platform-test/yuheng-admin": 1,
    "stellar-system-test/tianshu-config": 1,
    "stellar-web-test/portal-web": 2,
    "stellar-web-test/tianji-web": 2,
    "stellar-web-test/tianquan-jianshen-web": 2,
    "stellar-web-test/tianquan-shoubing-web": 2,
    "stellar-web-test/tianshu-web": 2,
    "stellar-web-test/yaoguang-web": 2,
    "stellar-web-test/yuheng-web": 2,
}


def fixture():
    params = TEST_CORE["fixture"]()
    params["images"]["shoubingWeb"] = (
        "harbor.k8s.internal.egon.top/stellar-enclosure/tianquan-shoubing-web@sha256:" + "a" * 64
    )
    params["peerMode"] = "BOOTSTRAP_DENY"
    params["peerEvidenceRef"] = None
    params["hpaWindow"] = {"evidenceRef": "fixture-hpa-readback", "replicas": HPA_COUNTS}
    params["artifactDigests"] = {key: f"{index:064x}" for index, key in enumerate(
        ("tianshu", "shoubing", "jianshen", "yuheng", "yaoguang"), 100)}
    for receiver in params["receivers"].values():
        receiver["trustedPeerCidrs"] = []
        receiver["startupPeerCidrs"] = []
    return params


def docs(path):
    return CORE["documents"](path.read_text())


def pod_templates(resources):
    return {d["metadata"]["name"]: d["spec"]["template"] for d in resources if d["kind"] == "Deployment"}


def port_set(rules):
    return {entry["port"] for rule in rules for item in rule["toPorts"] for entry in item["ports"]}


class StableIngressTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if "STELLAR_TEST_PLATFORM_ROOT" in os.environ or "STELLAR_TEST_RENDERER" in os.environ:
            cls.root, cls.renderer = ROOT, RENDERER
        else:
            cls.root = ingress_checkout(cls)
            cls.renderer = cls.root / HERE.relative_to(PLATFORM_ROOT) / "render.py"
        cls.old_waves = [
            item for wave in ("wave-a", "wave-b", "wave-c")
            for item in CORE["documents"](cls.render_source(wave).decode())
        ]

    @classmethod
    def render_source(cls, wave):
        return subprocess.check_output(
            ["kubectl", "kustomize", str(cls.root / "overlays/pve-test" / wave)], timeout=20
        )

    def run_render(self, temp, params=None, gateway=False):
        inputs = temp / "inputs.json"
        inputs.write_text(json.dumps(fixture() if params is None else params))
        inputs.chmod(0o600)
        output = temp / "output"
        command = [sys.executable, str(self.renderer), "--parameters", str(inputs), "--output-dir", str(output)]
        if gateway:
            baseline = temp / "gateway.json"
            baseline.write_text(json.dumps(TEST_CORE["gateway"]()))
            baseline.chmod(0o600)
            command += ["--gateway-baseline", str(baseline)]
        completed = subprocess.run(command, check=False, capture_output=True, text=True, timeout=30)
        return completed, output

    def test_stable_selector_old_probes_and_new_service_scope(self):
        with tempfile.TemporaryDirectory() as scratch:
            result, output = self.run_render(Path(scratch), gateway=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            receivers = docs(output / "20-stable-updates.yaml")
            self.assertEqual(len(receivers), 5)
            services_and_authority = docs(output / "21-entry-services-and-authority.yaml")
            services = {r["metadata"]["name"]: r for r in services_and_authority if r["kind"] == "Service"}
            self.assertEqual(len(services), 6)
            before = {r["metadata"]["name"]: r for r in self.old_waves if r["kind"] == "Deployment"}
            for dep in receivers:
                name = dep["metadata"]["name"]
                orig = before[name]
                self.assertEqual(dep["spec"]["selector"], orig["spec"]["selector"])
                key = f"{dep['metadata']['namespace']}/{name}"
                self.assertEqual(dep["spec"]["replicas"], HPA_COUNTS[key])
                old_template, new_template = orig["spec"]["template"], dep["spec"]["template"]
                self.assertEqual(new_template["metadata"]["labels"], old_template["metadata"]["labels"] | {MARKER: "tenant-ingress"})
                old_app = CORE["by_name"](old_template["spec"]["containers"], "application")
                new_app = CORE["by_name"](new_template["spec"]["containers"], "application")
                for key in ("startupProbe", "readinessProbe", "livenessProbe", "resources"):
                    self.assertEqual(new_app.get(key), old_app.get(key))
                self.assertEqual(new_app["ports"][:-2], old_app["ports"])
                app = old_template["metadata"]["labels"][APP]
                service = services[f"{app}-tenant-entry"]["spec"]
                self.assertEqual(service["selector"], {APP: app, "release": "stable", MARKER: "tenant-ingress"})
                self.assertEqual([(r["port"], r["targetPort"]) for r in service["ports"]], [(18128, 18128)])
                settings = json.loads(CORE["by_name"](new_app["env"], "SPRING_APPLICATION_JSON")["value"])
                self.assertEqual(settings[PREFIX + "trusted-peer-cidrs"], [])
            tian = next(d for d in receivers if d["metadata"]["name"] == "tianshu-admin-stable")
            sidecar = CORE["by_name"](tian["spec"]["template"]["spec"]["containers"], "tenant-route-authority")
            self.assertEqual(sidecar["resources"]["requests"]["memory"], "64Mi")
            authority = services["tianshu-tenant-route-authority"]["spec"]
            self.assertEqual(authority["selector"], {APP: "tianshu-admin", "release": "stable", MARKER: "tenant-ingress"})
            self.assertEqual(authority["ports"][0]["port"], 18443)
            self.assertEqual((output / "60-two-tenant-desired.yaml").stat().st_mode & 0o777, 0o600)
            self.assertEqual(len(json.loads((output / "40-gateway-listener.patch.json").read_text())), 5)

    def test_only_new_ports_are_affected_by_stable_cilium_overlays(self):
        with tempfile.TemporaryDirectory() as scratch:
            result, output = self.run_render(Path(scratch))
            self.assertEqual(result.returncode, 0, result.stderr)
            policies = [p for p in docs(output / "10-access-and-policy.yaml") if p["kind"] == "CiliumNetworkPolicy"]
            inlets = [p["spec"] for p in policies if p["metadata"]["name"] == "tenant-entry-ingress"]
            controls = [p["spec"] for p in policies if p["metadata"]["name"].endswith("-tenant-entry-control")]
            self.assertEqual((len(inlets), len(controls)), (3, 5))
            for inlet in inlets:
                self.assertEqual(inlet["endpointSelector"]["matchLabels"], {"k8s:release": "stable", f"k8s:{MARKER}": "tenant-ingress"})
                self.assertEqual(inlet["ingress"][0]["fromEntities"], ["ingress"])
                self.assertEqual(port_set(inlet["ingressDeny"]), {"18128"})
            for control in controls:
                self.assertIn("18129", port_set(control["ingress"]))
                self.assertEqual(port_set(control["ingress"]), port_set(control["ingressDeny"]))
                self.assertTrue(port_set(control["ingressDeny"]) <= {"18129", "18443"})
                for allow in control["ingress"]:
                    self.assertNotIn("fromCIDR", allow)
                    self.assertEqual(allow["fromEndpoints"][0]["matchLabels"]["k8s:io.cilium.k8s.policy.serviceaccount"],
                                     "yuheng-tenant-ingress-publisher")
            self.assertFalse(any(p["metadata"]["name"].endswith("-s3-candidate") for p in policies))
            publisher = next(p for p in policies if p["metadata"]["name"] == "yuheng-tenant-ingress-publisher")
            egress = publisher["spec"]["egress"]
            for rule in egress:
                if port_set([rule]) & {"18129", "18443"}:
                    self.assertTrue(all(endpoint["matchLabels"]["k8s:release"] == "stable"
                                        for endpoint in rule["toEndpoints"]))
            standalone = next(d for d in docs(output / "50-publisher-candidate.yaml") if d["kind"] == "Deployment")
            self.assertEqual(standalone["spec"]["replicas"], 0)
            self.assertFalse(standalone["spec"]["template"]["spec"]["automountServiceAccountToken"])

    def test_peer_states_require_real_input_or_close_network_boundary(self):
        cases = (
            ("intro CIDR", {"trustedPeerCidrs": ["192.0.2.9/32"]}, "BOOTSTRAP_DENY", None),
            ("kubelet CIDR", {"startupPeerCidrs": ["192.0.2.9/32"]}, "BOOTSTRAP_DENY", None),
            ("missing measured evidence", {}, "MEASURED", None),
            ("empty measured peers", {}, "MEASURED", "fixture-source-evidence"),
            ("unsupported state", {}, "OFF", None),
        )
        for label, patch, mode, evidence in cases:
            params = fixture()
            params["peerMode"] = mode
            params["peerEvidenceRef"] = evidence
            params["receivers"]["TIANSHU"].update(patch)
            with self.subTest(label=label), tempfile.TemporaryDirectory() as scratch:
                result, output = self.run_render(Path(scratch), params)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(output.exists())
                self.assertNotIn("Traceback", result.stderr)
        params = fixture()
        params.update(peerMode="MEASURED", peerEvidenceRef="fixture-reviewed-peer-observation")
        for receiver in params["receivers"].values():
            receiver["trustedPeerCidrs"] = ["192.0.2.10/32"]
        with tempfile.TemporaryDirectory() as scratch:
            result, output = self.run_render(Path(scratch), params)
            self.assertEqual(result.returncode, 0, result.stderr)
            for templ in pod_templates(docs(output / "20-stable-updates.yaml")).values():
                app = CORE["by_name"](templ["spec"]["containers"], "application")
                settings = json.loads(CORE["by_name"](app["env"], "SPRING_APPLICATION_JSON")["value"])
                self.assertEqual(settings[PREFIX+"trusted-peer-cidrs"], ["192.0.2.10/32"])


    def test_full_wave_promotion_uses_existing_objects_and_freezes_only_confirmed_hpa_counts(self):
        roots = ("shared", "wave-a", "wave-b", "wave-c")
        def original_hashes():
            return {root: hashlib.sha256(self.render_source(root)).hexdigest() for root in roots}
        before_hashes = original_hashes()
        params = fixture()
        params["hpaWindow"] = {"evidenceRef": "fixture-hpa-readback", "replicas": HPA_COUNTS}
        with tempfile.TemporaryDirectory() as scratch:
            result, output = self.run_render(Path(scratch), params)
            self.assertEqual(result.returncode, 0, result.stderr)
            promoted = []
            for wave in roots[1:]:
                folder = output / "promotions" / wave
                rendered = subprocess.check_output(["kubectl", "kustomize", str(folder)], text=True)
                promoted.extend(CORE["documents"](rendered))
            self.assertEqual(before_hashes, original_hashes())
            report = json.loads((output / "promotions/review.json").read_text())
            self.assertEqual(before_hashes, report["sourceRootsRenderSha256"])
            self.assertEqual(report["windowProfile"]["minReplicasEqualsMaxReplicas"], HPA_COUNTS)
            self.assertEqual(report["steadyStateCaps"]["stellar-system-test/tianshu-config"], 3)
            self.assertEqual(len(report["steadyStateCaps"]), 5)
            self.assertFalse(any(r["kind"] in ("Job", "Secret") for r in promoted))
            self.assertFalse(any(any("hook" in key for key in r["metadata"].get("annotations", {})) for r in promoted))
            identity = lambda r: (r["kind"], r["metadata"].get("namespace"), r["metadata"]["name"])
            before = {identity(r): r for r in self.old_waves}
            after = {identity(r): r for r in promoted}
            for key, resource in before.items():
                if key[0] in ("Service", "HTTPRoute", "GRPCRoute"):
                    self.assertEqual(after[key], resource)
            self.assertEqual({key for key in before if key[0] == "Deployment"},
                             {key for key in after if key[0] == "Deployment"})
            for key, obj in after.items():
                if key[0] == "HorizontalPodAutoscaler":
                    spec = obj["spec"]
                    self.assertEqual(spec["minReplicas"], HPA_COUNTS["/".join(key[1:])])
                    self.assertEqual(spec["maxReplicas"], spec["minReplicas"])
                    deployment_key = ("Deployment", key[1], spec["scaleTargetRef"]["name"])
                    self.assertEqual(after[deployment_key]["spec"]["replicas"], spec["minReplicas"])
            workloads = {key[2]: obj for key, obj in after.items() if key[0] == "Deployment"}
            for name in ("tianshu-config", "tianshu-config-publisher", "tianshu-observer", "tianshu-admin-canary"):
                obj = workloads[name]
                pod = obj["spec"]["template"]
                self.assertNotIn(MARKER, pod["metadata"]["labels"])
                app = CORE["by_name"](pod["spec"]["containers"], "application")
                self.assertEqual(app["image"], params["images"]["tianshu"])
                env = CORE["by_name"](app["env"], "TIANSHU_ARTIFACT_DIGEST")["value"]
                self.assertEqual(env, params["artifactDigests"]["tianshu"] if name.endswith("canary")
                                 else params["images"]["tianshu"].rsplit(":", 1)[1])
                original = before[identity(obj)]["spec"]["template"]["spec"]
                probes = CORE["by_name"](original["containers"], "application")
                self.assertEqual(app["startupProbe"], probes["startupProbe"])
                self.assertEqual(CORE["by_name"](pod["spec"]["volumes"], "persistence")["configMap"]["name"],
                                 params["authority"]["tianshuPersistenceConfigMap"])
            self.assertEqual(workloads["tianshu-admin-canary"]["spec"]["replicas"], 0)
            self.assertEqual(workloads["yuheng-publisher"], before[identity(workloads["yuheng-publisher"])])
            worker = workloads["yaoguang-worker"]["spec"]["template"]
            self.assertNotIn(MARKER, worker["metadata"]["labels"])
            self.assertEqual(CORE["by_name"](worker["spec"]["containers"], "application")["image"], params["images"]["yaoguang"])
            auth_web = workloads["tianquan-shoubing-web"]["spec"]["template"]["spec"]["containers"]
            self.assertEqual(CORE["by_name"](auth_web, "nginx")["image"], params["images"]["shoubingWeb"])
            jianshen = workloads["tianquan-jianshen"]["spec"]["template"]["spec"]
            terms = jianshen["affinity"]["nodeAffinity"]["requiredDuringSchedulingIgnoredDuringExecution"]["nodeSelectorTerms"]
            self.assertEqual(len(terms), 2)
            for term in terms:
                self.assertIn({"key": "kubernetes.io/hostname", "operator": "NotIn", "values": ["infra01"]}, term["matchExpressions"])

    def test_invalid_hpa_window_does_not_contract_the_live_workload(self):
        for overrides in ({"stellar-system-test/tianshu-config": 4},
                          {"stellar-apps-test/tianji-agent-api": 3},
                          {"stellar-platform-test/tianshu-admin-stable": 0}):
            with self.subTest(overrides=overrides), tempfile.TemporaryDirectory() as scratch:
                params = fixture()
                params["hpaWindow"] = {"evidenceRef": "fixture-hpa-readback", "replicas": HPA_COUNTS | overrides}
                result, output = self.run_render(Path(scratch), params)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(output.exists())

if __name__ == "__main__":
    unittest.main()
