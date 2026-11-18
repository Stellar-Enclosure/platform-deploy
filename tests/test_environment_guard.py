import base64
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from scripts.lib.environment_guard import GuardError, verify


CA = b"synthetic CA fixture"
API = "https://staging-api.example.test:6443"
UID = "0df5329c-14fd-4ff7-a450-d7f10f6a557a"
NODE_UID = "ef3a3e8a-8dc9-44e9-8ac5-c82c18810f6e"


class EnvironmentGuardTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "cluster.json"
        self.registry = {
            "environment": "staging",
            "status": "registered",
            "context": "stellar-cloud-lab",
            "apiServer": API,
            "caSha256": hashlib.sha256(CA).hexdigest(),
            "kubeSystemUid": UID,
            "nodes": {"staging-node-01": NODE_UID},
        }
        self.cluster = {"server": API, "certificate-authority-data": base64.b64encode(CA).decode()}
        self.namespace = {"metadata": {"name": "kube-system", "uid": UID}}
        self.nodes = {"items": [{"metadata": {"name": "staging-node-01", "uid": NODE_UID}}]}

    def registry_file(self):
        self.path.write_text(json.dumps(self.registry), encoding="utf-8")
        return self.path

    def runner(self, payloads):
        return Mock(side_effect=[subprocess.CompletedProcess([], 0, json.dumps(x), "") for x in payloads])

    def test_registered_target_is_verified_with_explicit_read_only_commands(self):
        runner = self.runner([self.cluster, self.namespace, self.nodes])
        scope = verify("stellar-cloud-lab", self.registry_file(), run=runner)
        self.assertEqual(scope.kube_system_uid, UID)
        calls = [call.args[0] for call in runner.call_args_list]
        self.assertEqual(len(calls), 3)
        self.assertTrue(all(args[:3] == ["kubectl", "--context", "stellar-cloud-lab"] for args in calls))
        self.assertTrue(all(args[3] in {"config", "get"} for args in calls))

    def test_missing_default_and_foreign_contexts_never_use_kubectl(self):
        runner = Mock()
        for context in (None, "", "default", "production", "unregistered"):
            with self.subTest(context=context), self.assertRaises(GuardError):
                verify(context, self.registry_file(), run=runner)
        runner.assert_not_called()

    def test_unregistered_or_production_inventory_is_refused_before_discovery(self):
        runner = Mock()
        self.registry["status"] = "unregistered"
        with self.assertRaises(GuardError):
            verify("stellar-cloud-lab", self.registry_file(), run=runner)
        self.registry.update(status="registered", environment="production")
        with self.assertRaises(GuardError):
            verify("stellar-cloud-lab", self.registry_file(), run=runner)
        runner.assert_not_called()

    def test_invalid_ca_or_insecure_transport_never_reaches_api(self):
        for change in ({"certificate-authority-data": "YS1mYWtlLWNh"},
                       {"insecure-skip-tls-verify": True}, {"proxy-url": "https://different.test"},
                       {"server": "https://different.test:6443"}):
            runner = self.runner([self.cluster | change])
            with self.subTest(change=change), self.assertRaises(GuardError):
                verify("stellar-cloud-lab", self.registry_file(), run=runner)
            self.assertEqual(runner.call_count, 1)

    def test_namespace_replacement_does_not_discover_nodes(self):
        runner = self.runner([self.cluster, {"metadata": {"name": "kube-system", "uid": NODE_UID}}])
        with self.assertRaises(GuardError):
            verify("stellar-cloud-lab", self.registry_file(), run=runner)
        self.assertEqual(runner.call_count, 2)

    def test_same_node_name_with_different_uid_is_refused(self):
        runner = self.runner([self.cluster, self.namespace, {
            "items": [{"metadata": {"name": "staging-node-01", "uid": UID}}]
        }])
        with self.assertRaises(GuardError):
            verify("stellar-cloud-lab", self.registry_file(), run=runner)

    def test_extra_nodes_are_refused(self):
        self.nodes["items"].append({"metadata": {"name": "staging-node-02", "uid": UID}})
        runner = self.runner([self.cluster, self.namespace, self.nodes])
        with self.assertRaises(GuardError):
            verify("stellar-cloud-lab", self.registry_file(), run=runner)

    def test_duplicate_keys_fail_closed(self):
        self.path.write_text('{"environment":"production","environment":"staging"}', encoding="utf-8")
        runner = Mock()
        with self.assertRaises(GuardError):
            verify("stellar-cloud-lab", self.path, run=runner)
        runner.assert_not_called()


if __name__ == "__main__":
    unittest.main()
