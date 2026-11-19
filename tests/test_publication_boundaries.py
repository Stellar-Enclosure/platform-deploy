import unittest
from pathlib import Path

from scripts.checks.validate_manifests import read_manifests, read_schemas, validate_objects


ROOT = Path(__file__).resolve().parents[1]


def documents(relative):
    return read_manifests(ROOT / relative)


class PublicationBoundaryTest(unittest.TestCase):
    def test_gateway_allows_only_the_dedicated_http_route_namespace(self):
        gateways = documents("base/gateway/public-apps.yaml")
        self.assertEqual(len(gateways), 1, "canonical Gateway is missing")
        gateway = gateways[0]
        self.assertEqual(gateway["metadata"]["namespace"], "edge-system")
        self.assertEqual(gateway["spec"]["gatewayClassName"], "cilium")
        listener, = gateway["spec"]["listeners"]
        self.assertEqual((listener["name"], listener["port"], listener["protocol"]), ("https-api", 443, "HTTPS"))
        self.assertEqual(listener["tls"]["mode"], "Terminate")
        self.assertEqual(listener["tls"]["certificateRefs"], [{"group": "", "kind": "Secret", "name": "public-apps-tls"}])
        self.assertEqual(listener["allowedRoutes"]["kinds"], [{"group": "gateway.networking.k8s.io", "kind": "HTTPRoute"}])
        self.assertEqual(listener["allowedRoutes"]["namespaces"]["selector"]["matchLabels"],
                         {"kubernetes.io/metadata.name": "yuheng-routes"})

    def test_grants_name_exact_versioned_h1_backends(self):
        services = {s["metadata"]["name"]: s for s in documents("base/gateway/yaoguang-services.yaml")}
        self.assertEqual(set(services), {"yaoguang-public", "yaoguang-public-canary"})
        self.assertEqual({s["spec"]["selector"]["release"] for s in services.values()}, {"stable", "canary"})
        for svc in services.values():
            port, = svc["spec"]["ports"]
            self.assertEqual(svc["spec"]["type"], "ClusterIP")
            self.assertEqual((port["port"], port["targetPort"]), (80, 8080))
            self.assertNotIn("appProtocol", port)
        grants = documents("base/gateway/yaoguang-referencegrants.yaml")
        self.assertEqual({g["spec"]["to"][0]["name"] for g in grants}, set(services))
        for grant in grants:
            self.assertEqual(grant["metadata"]["namespace"], "apps-prod")
            self.assertEqual(grant["spec"]["from"], [
                {"group": "gateway.networking.k8s.io", "kind": "HTTPRoute", "namespace": "yuheng-routes"}
            ])
            self.assertEqual(len(grant["spec"]["to"]), 1)
            self.assertEqual(grant["spec"]["to"][0]["kind"], "Service")

    def test_service_accounts_cannot_exchange_control_plane_capabilities(self):
        for filename in ("yuheng-publisher", "tianshu-observer", "tianshu-config-verifier", "tianshu-config-publisher"):
            with self.subTest(account=filename):
                bundle = documents(f"base/rbac/{filename}.yaml")
                self.assertTrue(bundle, "RBAC bundle is required")
                grants = [g for d in bundle if d["kind"] in ("Role", "ClusterRole") for g in d["rules"]]
                self.assertTrue(grants)
                self.assertTrue(all("*" not in g[key] for g in grants for key in ("apiGroups", "resources", "verbs")))
                self.assertTrue(all("secrets" not in g["resources"] for g in grants))
                self.assertEqual(any("tokenreviews" in g["resources"] for g in grants),
                                 filename == "tianshu-config-verifier")
                self.assertEqual(any("httproutes" in g["resources"] and "patch" in g["verbs"] for g in grants),
                                 filename == "yuheng-publisher")
                self.assertFalse(any("delete" in g["verbs"] for g in grants))
                if filename == "tianshu-config-publisher":
                    updates = [g for g in grants if "deployments" in g["resources"]]
                    self.assertTrue(updates and all(g.get("resourceNames") for g in updates))

    def test_admission_uses_fail_closed_bindings_and_inert_fixture_is_never_applied(self):
        policies = documents("base/admission/publication-boundaries.yaml") + documents("base/admission/workload-boundaries.yaml")
        definitions = {p["metadata"]["name"]: p for p in policies if p["kind"] == "ValidatingAdmissionPolicy"}
        bindings = [p for p in policies if p["kind"] == "ValidatingAdmissionPolicyBinding"]
        self.assertGreaterEqual(len(definitions), 4)
        self.assertEqual({p["spec"]["policyName"] for p in bindings}, set(definitions))
        self.assertTrue(all(p["spec"]["validationActions"] == ["Deny"] for p in bindings))
        self.assertTrue(all(p["spec"]["failurePolicy"] == "Fail" for p in definitions.values()))
        fixture, = documents("tests/fixtures/north/exposure-inert.yaml")
        self.assertEqual(fixture["spec"]["parentRefs"], [])
        kustomize, = documents("base/gateway/kustomization.yaml")
        self.assertEqual(set(kustomize["resources"]), {
            "public-apps.yaml", "yaoguang-services.yaml", "yaoguang-referencegrants.yaml",
        })

    def test_config_publisher_changes_only_owned_template_annotations_and_volume(self):
        policy = next(d for d in documents("base/admission/publication-boundaries.yaml")
                      if d["metadata"]["name"] == "stellar-tianshu-config-write"
                      and d["kind"] == "ValidatingAdmissionPolicy")
        spec = policy["spec"]
        variables = {variable["name"]: variable["expression"] for variable in spec.get("variables", [])}
        self.assertEqual(variables.get("ownedConfigAnnotations"), (
            "['stellar.io/config-revision', 'stellar.io/config-content-sha256', 'stellar.io/config-restart-digest']"
        ))
        expr, = (validation["expression"] for validation in spec["validations"])
        self.assertIn("variables.newTemplateAnnotations.all", expr)
        self.assertIn("variables.oldTemplateAnnotations.all", expr)
        self.assertIn("int(variables.newTemplateAnnotations['stellar.io/config-revision']) >=", expr)
        self.assertIn("size(object.data) == 1 && 'baseline.json' in object.data", expr)
        self.assertIn("v.name == 'tianshu-baseline'", expr)
        self.assertNotIn("object.spec.template.metadata == oldObject.spec.template.metadata", expr)

    def test_step_owned_manifests_match_pinned_schemas(self):
        paths = [
            "base/network/namespaces.yaml", "base/gateway/public-apps.yaml",
            "base/gateway/yaoguang-services.yaml", "base/gateway/yaoguang-referencegrants.yaml",
            "base/admission/publication-boundaries.yaml", "base/admission/workload-boundaries.yaml",
            "base/rbac/yuheng-publisher.yaml", "base/rbac/tianshu-observer.yaml",
            "base/rbac/tianshu-config-verifier.yaml", "base/rbac/tianshu-config-publisher.yaml",
            "tests/fixtures/north/exposure-inert.yaml",
        ]
        items = [item for path in paths for item in documents(path)]
        self.assertGreater(validate_objects(items, read_schemas()), 20)


if __name__ == "__main__":
    unittest.main()
