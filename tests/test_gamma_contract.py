import json
import unittest
from pathlib import Path

from scripts.checks.validate_manifests import read_manifests, read_schemas, validate_objects


ROOT = Path(__file__).resolve().parents[1]
MESH = ROOT / "base/mesh"
RETRY_HEADERS = {
    "x-envoy-retry-on", "x-envoy-retry-grpc-on", "x-envoy-max-retries",
    "x-envoy-retriable-header-names", "x-envoy-retriable-status-codes",
    "x-envoy-hedge-on-per-try-timeout", "x-envoy-upstream-rq-per-try-timeout-ms",
}


class GammaContractTest(unittest.TestCase):
    def setUp(self):
        self.documents = [document for path in MESH.glob("*.yaml") if path.stem != "kustomization"
                          for document in read_manifests(path)]

    def test_kubernetes_service_fronts_are_distinct_from_version_backends(self):
        services = {(s["metadata"]["namespace"], s["metadata"]["name"]): s["spec"]
                    for s in self.documents if s["kind"] == "Service"}
        for namespace, name, port, protocol in (
            ("permission-prod", "tianquan-shoubing-rpc", 18122, "kubernetes.io/h2c"),
            ("platform-prod", "tianshu-admin-http", 18080, "http"),
        ):
            with self.subTest(service=name):
                self.assertIn((namespace, name), services, "stable front Service is absent")
                for workload, target, release in ((name, 19099, "stable"),
                    (name + "-stable", port, "stable"), (name + "-canary", port, "canary")):
                    shape = services[namespace, workload]
                    endpoint, = shape["ports"]
                    self.assertEqual(shape.get("type", "ClusterIP"), "ClusterIP")
                    self.assertEqual(shape["selector"]["release"], release)
                    self.assertEqual((endpoint["port"], endpoint["targetPort"], endpoint["appProtocol"]),
                                     (port, target, protocol))

    def test_route_specs_use_the_fixed_producer_parent_and_attempt_boundary(self):
        routes = {r["kind"]: r for r in self.documents if r["kind"].endswith("Route")}
        self.assertEqual(set(routes), {"HTTPRoute", "GRPCRoute"})
        for kind, parent_name, namespace, port in (
            ("GRPCRoute", "tianquan-shoubing-rpc", "permission-prod", 18122),
            ("HTTPRoute", "tianshu-admin-http", "platform-prod", 18080),
        ):
            route = routes[kind]
            self.assertEqual(route["metadata"]["namespace"], namespace)
            self.assertEqual(route["spec"]["parentRefs"],
                             [{"group": "", "kind": "Service", "name": parent_name, "port": port}])
            for rule in route["spec"]["rules"]:
                self.assertNotIn("retry", rule)
                self.assertTrue(rule["matches"])
                modifier, = rule["filters"]
                self.assertEqual(modifier["type"], "RequestHeaderModifier")
                self.assertTrue(RETRY_HEADERS <= set(modifier["requestHeaderModifier"]["remove"]))
                self.assertTrue(all(b["name"] in (parent_name + "-stable", parent_name + "-canary")
                                    and b["port"] == port for b in rule["backendRefs"]))

    def test_method_weights_and_expected_convergence_contract(self):
        gamma_path = ROOT / "tests/fixtures/gamma/expected-convergence.json"
        self.assertTrue(gamma_path.is_file())
        evidence = json.loads(gamma_path.read_text())
        data = {d["kind"]: d["spec"] for d in self.documents if d["kind"].endswith("Route")}
        observed = {}
        for rule in data["GRPCRoute"]["rules"]:
            match, = rule["matches"]
            method = match["method"]
            self.assertEqual(method["type"], "Exact")
            self.assertEqual(method["service"], "egon.tianquan.shoubing.v1.IdentityDirectoryService")
            observed[method["method"]] = [b["weight"] for b in rule["backendRefs"]]
        self.assertEqual(observed, {"GetTenantMembership": [95, 5], "BatchGetIdentityProfiles": [100]})
        http, = data["HTTPRoute"]["rules"]
        self.assertEqual(http["matches"], [{"path": {"type": "Exact", "value": "/api/v1/tianshu/apps"}, "method": "GET"}])
        self.assertEqual(http["timeouts"], {"request": "2s", "backendRequest": "1500ms"})
        self.assertEqual([b["weight"] for b in http["backendRefs"]], [95, 5])
        self.assertEqual(evidence["fallbackTargetPort"], 19099)
        self.assertEqual(evidence["grpc"]["weights"], observed)
        self.assertEqual(evidence["http"]["weights"], {"/api/v1/tianshu/apps": [95, 5]})
        self.assertEqual(evidence["requiredParentConditions"], ["Accepted", "ResolvedRefs"])

    def test_mesh_sources_match_locked_schemas_and_omit_generated_objects(self):
        self.assertEqual(validate_objects(self.documents, read_schemas()), 8)
        kustomization, = read_manifests(MESH / "kustomization.yaml")
        self.assertEqual(set(kustomization["resources"]), {p.name for p in MESH.glob("*.yaml")
                                                           if p.stem != "kustomization"})
        self.assertEqual({d["kind"] for d in self.documents}, {"Service", "HTTPRoute", "GRPCRoute"})


if __name__ == "__main__":
    unittest.main()
