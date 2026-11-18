import hashlib
import json
import unittest
from pathlib import Path

import yaml

from scripts.checks.validate_manifests import load_yaml, read_schemas, validate_objects


ROOT = Path(__file__).resolve().parents[1]
REQUIRED_GATEWAY_KINDS = {
    "GatewayClass", "Gateway", "HTTPRoute", "GRPCRoute", "TLSRoute", "ReferenceGrant", "BackendTLSPolicy",
}


class CiliumBundleTest(unittest.TestCase):
    def test_vendored_standard_bundle_matches_lock_and_has_required_v1_apis(self):
        expected = json.loads((ROOT / "versions.lock.json").read_text())["artifacts"]["gatewayApiStandard"]
        path = ROOT / "vendor/gateway-api/v1.6.3/standard-install.yaml"
        self.assertTrue(path.is_file(), "pinned Standard Gateway API bundle is absent")
        source = path.read_bytes()
        self.assertEqual(hashlib.sha256(source).hexdigest(), expected["sha256"])
        definitions = {obj["spec"]["names"]["kind"]: obj for obj in yaml.safe_load_all(source) if obj and obj.get("kind") == "CustomResourceDefinition"}
        self.assertTrue(REQUIRED_GATEWAY_KINDS <= definitions.keys())
        for name in REQUIRED_GATEWAY_KINDS:
            with self.subTest(name=name):
                versions = definitions[name]["spec"]["versions"]
                self.assertTrue(any(v["name"] == "v1" and v["served"] for v in versions))
                self.assertEqual(sum(v["storage"] for v in versions), 1)

    def test_single_supported_cilium_profile_is_declared_in_values(self):
        path = ROOT / "base/network/cilium-cloud-native-values.yaml"
        self.assertTrue(path.is_file(), "production-equivalent network values are absent")
        values = yaml.safe_load(path.read_text())
        self.assertIs(values["kubeProxyReplacement"], True)
        self.assertIs(values["l7Proxy"], True)
        self.assertNotIn("enableGamma", values["gatewayAPI"])
        self.assertIs(values["gatewayAPI"]["enabled"], True)
        self.assertIs(values["ingressController"]["enabled"], False)
        self.assertIs(values["hostFirewall"]["enabled"], True)
        self.assertEqual(values["encryption"], {"enabled": True, "type": "wireguard", "nodeEncryption": False})
        self.assertIs(type(values["envoy"]["httpRetryCount"]), int)
        self.assertEqual(values["envoy"]["httpRetryCount"], 0)

    def test_offline_schema_bundles_cover_native_gateway_and_cilium_kinds(self):
        for filename, schema in [
            ("upstream-kubernetes-1.35.0.json", "v1/Service"),
            ("upstream-gateway-api-1.6.3.json", "gateway.networking.k8s.io/v1/ReferenceGrant"),
            ("upstream-cilium-1.20.5.json", "cilium.io/v2/CiliumNetworkPolicy"),
        ]:
            with self.subTest(filename=filename):
                path = ROOT / "schemas" / filename
                self.assertTrue(path.is_file(), "pinned schema bundle is absent")
                body = json.loads(path.read_text())
                self.assertIn(schema, body["schemas"])
                self.assertTrue(all(len(value) == 64 for value in body["sources"].values()))


    def test_unknown_nested_field_and_unlocked_gvk_are_rejected(self):
        schemas = read_schemas()
        service = {"apiVersion": "v1", "kind": "Service", "metadata": {"name": "test"},
                   "spec": {"ports": [{"port": 80, "targetPort": 8080}]}}
        self.assertEqual(validate_objects([service], schemas), 1)
        service["spec"]["ports"][0]["unknownOption"] = True
        with self.assertRaisesRegex(ValueError, "violates"):
            validate_objects([service], schemas)
        with self.assertRaisesRegex(ValueError, "unlocked manifest kind"):
            validate_objects([service | {"apiVersion": "unlocked/v1"}], schemas)

    def test_cilium_rule_constraints_do_not_mask_declared_sibling_fields(self):
        schemas = read_schemas()
        policy = {
            "apiVersion": "cilium.io/v2",
            "kind": "CiliumClusterwideNetworkPolicy",
            "metadata": {"name": "restrict-api"},
            "spec": {
                "endpointSelector": {"matchLabels": {"app": "observer"}},
                "egress": [{"toEntities": ["kube-apiserver"]}],
            },
        }
        self.assertEqual(validate_objects([policy], schemas), 1)
        policy["spec"]["unknownField"] = True
        with self.assertRaisesRegex(ValueError, "additionalProperties"):
            validate_objects([policy], schemas)
        policy["spec"].pop("unknownField")
        policy["spec"].pop("endpointSelector")
        with self.assertRaisesRegex(ValueError, "violates"):
            validate_objects([policy], schemas)

    def test_duplicate_keys_are_rejected_before_yaml_validation(self):
        with self.assertRaisesRegex(ValueError, "duplicate YAML key"):
            load_yaml("kind: Service\nkind: Secret\n")


if __name__ == "__main__":
    unittest.main()
