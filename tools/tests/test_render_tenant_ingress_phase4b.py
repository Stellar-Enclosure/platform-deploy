#!/usr/bin/env python3
"""Offline acceptance for the Phase 4B candidate bundle."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from jsonschema import Draft7Validator
import yaml

if __package__:
    from ._ingress_baseline import ingress_checkout
else:
    from _ingress_baseline import ingress_checkout

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "candidates/pve-test/tenant-ingress-phase4b"
SUFFIX = "stellar.k8s.internal.egon.top"
REPOS = {
    "portal": "portal-web", "jianshenWeb": "tianquan-jianshen-web",
    "yuhengWeb": "yuheng-web", "tianshuWeb": "tianshu-web",
    "shoubing": "tianquan-shoubing-admin", "jianshen": "tianquan-jianshen-admin",
    "yuheng": "yuheng-admin", "tianshu": "tianshu-admin", "yaoguang": "yaoguang-admin",
}
RECEIVERS = ("TIANSHU", "SHOUBING", "JIANSHEN", "YUHENG", "YAOGUANG")


def fixture():
    return {
        "expectedContext": "synthetic-pve-test",
        "gateway": {"routeNamespace": "stellar-tenant-entry-test", "tlsSecret": "fixture-tenant-web-tls",
                    "addresses": ["192.0.2.20"], "dnsZoneRef": "private-dns-change-record"},
        "images": {name: f"harbor.k8s.internal.egon.top/stellar-enclosure/{repo}@sha256:{i:064x}"
                   for i, (name, repo) in enumerate(REPOS.items(), 1)},
        "receivers": {name: {"trustedPeerCidrs": ["192.0.2.21/32"], "startupPeerCidrs": ["192.0.2.22/32"],
                             "controlHost": f"fixture-{name.lower()}-control.example.test",
                             "controlTlsSecret": f"fixture-{name.lower()}-tls",
                             "runtimeSecret": f"fixture-{name.lower()}-input"}
                      for name in RECEIVERS},
        "publisher": {"runtimeSecret": "fixture-publisher-runtime", "credentialsSecret": "fixture-publisher-service",
                      "trustSecret": "fixture-publisher-ca", "kubeTokenAudience": "https://kubernetes.default.svc.cluster.local"},
        "authority": {"tlsSecret": "fixture-authority-tls", "tianshuPersistenceConfigMap": "fixture-tianshu-persistence"},
        "tenants": {"test1": {"name": "Synthetic One", "initialAdminSubject": "fixture-actor-one"},
                    "test2": {"name": "Synthetic Two", "initialAdminSubject": "fixture-actor-two"}},
        "maintenance": {"databaseWindowRef": "db-window-approval", "backupReadbackRef": "new-backup-readback-receipt",
                        "s3WindowRef": "object-store-window-approval", "s3Endpoints": ["192.0.2.25/32"],
                        "identityGrantRef": "fixed-service-identities-receipt", "artifactsRef": "sealed-image-and-dist-receipt"},
    }


def gateway():
    return {"apiVersion": "gateway.networking.k8s.io/v1", "kind": "Gateway",
            "metadata": {"name": "stellar-test-gw", "namespace": "stellar-web-test", "uid": "fixture-uid",
                         "resourceVersion": "fixture-rv"},
            "spec": {"gatewayClassName": "cnpl-internal", "addresses": [{"type": "IPAddress", "value": "192.0.2.20"}],
                     "listeners": [{"name": host, "hostname": f"{host}.test.{SUFFIX}", "port": 443, "protocol": "HTTPS",
                                    "tls": {"mode": "Terminate", "certificateRefs": [{"name": "stellar-test-tls"}]}}
                                   for host in ("portal", "tianshu", "shoubing", "jianshen", "yuheng", "yaoguang", "tianji")]}}


def objects(path):
    return [doc for doc in yaml.safe_load_all(path.read_text()) if doc is not None]


class TenantIngressPreparationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.renderer = ingress_checkout(cls) / HERE.relative_to(ROOT) / "render.py"

    def run_render(self, directory, settings=None, existing_gateway=None, extra=()):
        root = Path(directory)
        params = root / "protected.json"
        params.write_text(json.dumps(settings if settings is not None else fixture()))
        params.chmod(0o600)
        output = root / "output"
        command = [sys.executable, str(self.renderer), "--parameters", str(params), "--output-dir", str(output)]
        if existing_gateway is not None:
            baseline = root / "readback.json"
            baseline.write_text(json.dumps(existing_gateway))
            baseline.chmod(0o600)
            command += ["--gateway-baseline", str(baseline)]
        result = subprocess.run(command + list(extra), check=False, capture_output=True, text=True, timeout=25)
        return result, output

    def test_route_namespace_uses_live_test_security_baseline(self):
        with tempfile.TemporaryDirectory() as path:
            result, output = self.run_render(path)
            self.assertEqual(result.returncode, 0, result.stderr)
            namespace, = objects(output / "00-route-namespace.yaml")
            self.assertEqual(namespace["metadata"]["name"], "stellar-tenant-entry-test")
            self.assertEqual(namespace["metadata"].get("labels", {}), {
                "pod-security.kubernetes.io/enforce": "restricted",
                "pod-security.kubernetes.io/enforce-version": "v1.35",
                "security.egon.top/business-workload": "true",
                "workload.egon.top/environment": "test",
            })

    def test_token_transport_is_scoped_on_both_sides(self):
        with tempfile.TemporaryDirectory() as path:
            result, output = self.run_render(path)
            self.assertEqual(result.returncode, 0, result.stderr)
            policies = [d for d in objects(output / "10-access-and-policy.yaml") if d["kind"] == "CiliumNetworkPolicy"]
            publisher = next(d for d in policies if d["metadata"]["name"] == "yuheng-tenant-ingress-publisher"
                             and d["metadata"]["namespace"] == "stellar-tenant-entry-test")
            sender_labels = {"k8s:app.kubernetes.io/name": "yuheng-tenant-ingress-publisher",
                             "k8s:io.cilium.k8s.policy.serviceaccount": "yuheng-tenant-ingress-publisher"}
            receiver_labels = {"k8s:app.kubernetes.io/name": "tianquan-shoubing", "k8s:release": "stable"}
            port_18120 = [{"ports": [{"port": "18120", "protocol": "TCP"}]}]
            self.assertIn({"toEndpoints": [{"matchLabels": receiver_labels |
                                            {"k8s:io.kubernetes.pod.namespace": "stellar-permission-test"}}],
                           "toPorts": port_18120}, publisher["spec"]["egress"])
            self.assertEqual([rule["toCIDR"] for rule in publisher["spec"]["egress"] if "toCIDR" in rule],
                             [["192.0.2.20/32"]])
            self.assertEqual(publisher["spec"]["endpointSelector"]["matchLabels"], sender_labels)
            inbound = next(d for d in policies if d["metadata"]["name"] == "tenant-entry-publisher-token"
                           and d["metadata"]["namespace"] == "stellar-permission-test")
            self.assertEqual(inbound["spec"], {
                "endpointSelector": {"matchLabels": receiver_labels},
                "enableDefaultDeny": {"ingress": False},
                "ingress": [{"fromEndpoints": [{"matchLabels": sender_labels |
                                                {"k8s:io.kubernetes.pod.namespace": "stellar-tenant-entry-test"}}],
                             "toPorts": port_18120}],
            })

    def test_complete_candidate(self):
        with tempfile.TemporaryDirectory() as path:
            result, output = self.run_render(path, existing_gateway=gateway())
            self.assertEqual(result.returncode, 0, "complete Phase 4B bundle must be generated: " + result.stderr)
            manifests = objects(output / "20-backend-candidates.yaml")
            deployments = [doc for doc in manifests if doc["kind"] == "Deployment"]
            self.assertEqual(len(deployments), 5)
            for dep in deployments:
                labels = dep["spec"]["template"]["metadata"]["labels"]
                self.assertEqual(labels["release"], "tenant-entry")
                self.assertEqual(labels["stellar.io/entry-variant"], "tenant-ingress")
                container = next(c for c in dep["spec"]["template"]["spec"]["containers"] if c["name"] == "application")
                self.assertEqual(container["startupProbe"]["httpGet"]["port"], 18129)
                self.assertEqual(container["startupProbe"]["httpGet"]["scheme"], "HTTPS")
                self.assertEqual(container["startupProbe"]["httpGet"]["path"], "/internal/v1/tenant-ingress/startup")
                self.assertTrue(container["readinessProbe"])
                pod_env = next(it for it in container["env"] if it["name"] == "TENANT_ENTRY_POD_UID")
                self.assertEqual(pod_env["valueFrom"]["fieldRef"]["fieldPath"], "metadata.uid")
            self.assertEqual(len([d for d in objects(output / "30-static-candidates.yaml") if d["kind"] == "Deployment"]), 4)
            access = objects(output / "10-access-and-policy.yaml")
            self.assertFalse(any(d["kind"] in ("ClusterRole", "ClusterRoleBinding") for d in access))
            self.assertFalse(any(d["kind"] == "HTTPRoute" for d in access + manifests))
            admission = next(d for d in access if d["kind"] == "ValidatingAdmissionPolicy")
            validations = admission["spec"]["validations"]
            self.assertEqual(admission["spec"]["failurePolicy"], "Fail")
            self.assertEqual(len([entry for entry in validations if "must match the frozen profile" in entry["message"]]), 6)
            self.assertTrue(any("X-Stellar-Entry-Revision" in entry["expression"] for entry in validations))
            route_role = next(d for d in access if d["kind"] == "Role" and d["metadata"]["namespace"] == "stellar-tenant-entry-test")
            self.assertEqual(set(route_role["rules"][0]["verbs"]), {"get", "list", "create", "patch", "delete"})
            receiver_roles = [d for d in access if d["kind"] == "Role" and d != route_role]
            self.assertEqual(sum(len(r["resourceNames"]) for d in receiver_roles for r in d["rules"]
                                 if r["resources"] == ["services"]), 10)
            publisher, launcher = objects(output / "50-publisher-candidate.yaml")
            self.assertEqual(publisher["spec"]["replicas"], 0)
            pod = publisher["spec"]["template"]["spec"]
            self.assertEqual(pod["containers"][0]["args"][0], "tenant-entry-publisher")
            self.assertIn("tenant-entry-publisher.yml", launcher["data"])
            prop = json.loads(pod["containers"][0]["env"][0]["value"])["yuheng"]["admin"]["tenant-ingress-publisher"]
            self.assertTrue(prop["authority"]["url"].endswith(":18443/internal/v1/tenant-ingress/route-publications:resolve"))
            self.assertFalse(pod["automountServiceAccountToken"])
            self.assertNotIn("DB_PASSWORD", (output / "50-publisher-candidate.yaml").read_text())
            desired = objects(output / "60-two-tenant-desired.yaml")[0]
            self.assertEqual([t["code"] for t in desired["tenantIngress"]["tenants"]], ["test1", "test2"])
            for manifest in output.glob("[12345]*.yaml"):
                for target in fixture()["tenants"].values():
                    self.assertNotIn(target["initialAdminSubject"], manifest.read_text())
            self.assertEqual((output / "60-two-tenant-desired.yaml").stat().st_mode & 0o777, 0o600)
            proxy_config = next(doc for doc in manifests if doc["kind"] == "ConfigMap"
                                and doc["metadata"]["name"] == "tianshu-tenant-route-authority")
            conf = proxy_config["data"]["default.conf"]
            self.assertEqual(conf.count("location = /internal/v1/tenant-ingress/route-publications:"), 2)
            self.assertIn("http://127.0.0.1:18080", conf)
            self.assertIn("access_log off;", conf)
            self.assertFalse(any(doc["kind"] == "Service" and any(p["port"] == 18129 for p in doc["spec"]["ports"])
                                 for doc in manifests))
            self.check_frozen_schemas(access + manifests + objects(output / "40-gateway-listener-fragment.yaml"))

    def check_frozen_schemas(self, manifests):
        cache = ROOT / "evidence/pve-test/2026-12-02-tenant-ingress-phase2/schemas"
        schemas = {(d["spec"]["names"]["kind"], d["spec"]["group"] + "/" + v["name"]): v["schema"]["openAPIV3Schema"]
                   for file in ("gateway-v1.6.3.yaml", "cilium-network-policy-v1.20.5.yaml")
                   for d in objects(cache / file) if d["kind"] == "CustomResourceDefinition"
                   for v in d["spec"]["versions"] if v["served"] and "schema" in v}
        proved = set()
        for doc in manifests:
            key = doc["kind"], doc["apiVersion"]
            if key in schemas:
                Draft7Validator(schemas[key]).validate(doc)
                proved.add(doc["kind"])
        self.assertEqual(proved, {"Gateway", "ReferenceGrant", "CiliumNetworkPolicy"})

    def test_unsafe_values_fail_without_output(self):
        changes = (
            ("missing real subject", lambda x: x["tenants"]["test2"].update(initialAdminSubject=None)),
            ("all IPv4", lambda x: x["receivers"]["TIANSHU"].update(trustedPeerCidrs=["0.0.0.0/0"])),
            ("all IPv6", lambda x: x["receivers"]["TIANSHU"].update(trustedPeerCidrs=["::/0"])),
            ("mutable image", lambda x: x["images"].update(tianshu="harbor.k8s.internal.egon.top/stellar-enclosure/tianshu-admin:dev")),
            ("undeclared plaintext credentials", lambda x: x["publisher"].update(password="not-real")),
            ("undeclared token destination", lambda x: x["publisher"].update(serviceTokenCidrs=["192.0.2.24/32"])),
            ("gateway address budget", lambda x: x["gateway"].update(addresses=[f"192.0.2.{i}" for i in range(30, 47)])),
            ("route namespace overlaps web", lambda x: x["gateway"].update(routeNamespace="stellar-web-test")),
            ("unapproved duplicate test tenant", lambda x: x["tenants"].update(test3=x["tenants"]["test2"])),
        )
        for name, mutate in changes:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as path:
                settings = fixture()
                mutate(settings)
                result, output = self.run_render(path, settings=settings)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(output.exists())
                self.assertNotIn("not-real", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
        with tempfile.TemporaryDirectory() as path:
            settings = json.loads((HERE / "parameters.template.json").read_text())
            result, output = self.run_render(path, settings=settings)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(output.exists())

    def test_gateway_patch_tests_existing_identity_and_listeners(self):
        with tempfile.TemporaryDirectory() as path:
            observed = gateway()
            result, output = self.run_render(path, existing_gateway=observed)
            self.assertEqual(result.returncode, 0, result.stderr)
            operations = json.loads((output / "40-gateway-listener.patch.json").read_text())
            self.assertEqual([op["path"] for op in operations if op["op"] == "test"],
                             ["/metadata/uid", "/metadata/resourceVersion", "/spec/gatewayClassName", "/spec/listeners"])
            self.assertEqual(operations[3]["value"], observed["spec"]["listeners"])
            self.assertEqual(operations[4]["path"], "/spec/listeners/-")
            new_listener = operations[4]["value"]
            self.assertEqual(new_listener["name"], "tenant-entry-https")
            self.assertEqual(new_listener["hostname"], f"*.{SUFFIX}")
            observed["spec"]["listeners"].append(new_listener)
        with tempfile.TemporaryDirectory() as path:
            result, output = self.run_render(path, existing_gateway=observed)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(len(json.loads((output / "40-gateway-listener.patch.json").read_text())), 4)
        with tempfile.TemporaryDirectory() as path:
            conflicting = copy.deepcopy(observed)
            conflicting["spec"]["listeners"][-1]["hostname"] = f"other.{SUFFIX}"
            result, output = self.run_render(path, existing_gateway=conflicting)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(output.exists())
        with tempfile.TemporaryDirectory() as path:
            dynamically_assigned = gateway()
            dynamically_assigned["status"] = {"addresses": dynamically_assigned["spec"].pop("addresses")}
            result, output = self.run_render(path, existing_gateway=dynamically_assigned)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((output / "40-gateway-listener.patch.json").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
