from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

import yaml

import test_workload_release_set
from scripts.checks.staging_runner import (
    StagingError, _verify_cilium_values, authorize_phase, partition_resources, prepare_run, render_batch,
)
from scripts.checks.workload_release_set import load_release_inputs


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_PHASES = ("crds", "cilium", "identities", "isolation", "inert-entry",
                   "workloads", "producer-routes", "conditions")


class StagingRunnerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.directory.cleanup)
        cls.root = Path(cls.directory.name).resolve()
        test_workload_release_set.WorkloadReleaseSetTest()._complete_checkout(cls.root)
        cls.artifacts = cls.root / "artifacts"
        cls.artifacts.mkdir()
        lock_path = cls.root / "versions.lock.json"
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        crd = {
            "apiVersion": "apiextensions.k8s.io/v1", "kind": "CustomResourceDefinition",
            "metadata": {"name": "gateways.gateway.networking.k8s.io"},
            "spec": {
                "group": "gateway.networking.k8s.io", "scope": "Namespaced",
                "names": {"kind": "Gateway", "plural": "gateways", "singular": "gateway"},
                "versions": [{"name": "v1", "served": True, "storage": True,
                              "schema": {"openAPIV3Schema": {"type": "object"}}}],
            },
        }
        # The locked standard file also contains an admission policy on the pinned version.
        admission = {
            "apiVersion": "admissionregistration.k8s.io/v1", "kind": "ValidatingAdmissionPolicy",
            "metadata": {"name": "safe-upgrades.gateway.networking.k8s.io"},
            "spec": {"failurePolicy": "Fail", "validations": [{"expression": "true"}]},
        }
        for artifact, content in (
            ("gatewayApiStandard", yaml.safe_dump_all([crd, admission]).encode("utf-8")),
            ("ciliumChart", b"synthetic-locked-chart"),
        ):
            entry = lock["artifacts"][artifact]
            (cls.artifacts / entry["filename"]).write_bytes(content)
            entry["sha256"] = sha256(content).hexdigest()
        cls._write_json(lock_path, lock)
        stage = cls.root / "environments/staging"
        inventory_path = stage / "cluster.json"
        inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
        inventory.update(networkDevices=["eth0"], ipamMode="kubernetes", podCidrs=["10.70.0.0/16"],
                         serviceCidrs=["10.71.0.0/16"])
        cls._write_json(inventory_path, inventory)
        cls.values_path = stage / "cilium-platform-values.yaml"
        cls.values = {"k8sServiceHost": "10.80.0.11", "k8sServicePort": "6443", "devices": ["eth0"],
                      "ipam": {"mode": "kubernetes"}}
        cls.values_path.write_text(yaml.safe_dump(cls.values), encoding="utf-8")
        release_path = stage / "release-set.lock.json"
        release = json.loads(release_path.read_text(encoding="utf-8"))
        release["inputs"]["cluster.json"] = sha256(inventory_path.read_bytes()).hexdigest()
        release["platformSha256"] = sha256(lock_path.read_bytes()).hexdigest()
        test_workload_release_set.WorkloadReleaseSetTest._write_locked_release(stage, release)
        cls.prepared = prepare_run(cls.root, cls.artifacts, inventory["context"], str(uuid4()))

    def setUp(self):
        run_id = str(uuid4())
        self.run = replace(self.prepared, run_id=run_id)
        self.scope = self.run.scope()
        self.run_dir = self.root / ".private/staging" / run_id
        self.journal = self.run_dir / "journal.json"

    def test_real_release_assembly_keeps_edge_inert_and_applies_only_in_order(self):
        self.assertEqual(tuple(self.run.phases), EXPECTED_PHASES)
        phase = authorize_phase(self.run, "crds")
        self.assertEqual(tuple(phase.batches), ("gateway-crds",))
        self.assertIn("kind: CustomResourceDefinition", render_batch(phase, "gateway-crds"))
        with self.assertRaisesRegex(StagingError, "next phase is crds"):
            authorize_phase(self.run, "inert-entry")

        self.assertFalse(self.run.phases["cilium"].batches)
        verify = self.run.phases["identities"].batches
        self.assertEqual(tuple(verify), ("namespaces", "rbac", "admission-policies", "admission-bindings"))
        self.assertTrue(any(obj["metadata"]["name"] == "safe-upgrades.gateway.networking.k8s.io"
                            for obj in verify["admission-policies"]))
        isolate = self.run.phases["isolation"].batches
        self.assertEqual(tuple(isolate), ("pod-policies", "host-policies"))
        self.assertTrue(any(row["metadata"]["name"] == "unverified-path-guard-quarantine"
                            for row in isolate["pod-policies"]))
        entry = self.run.phases["inert-entry"].batches
        self.assertEqual(tuple(entry), ("services-and-grants", "gateway"))
        self.assertEqual(entry["gateway"][0]["spec"]["gatewayClassName"], "cilium")
        workloads = self.run.phases["workloads"].batches
        self.assertEqual(tuple(workloads), ("deployments", "scaling-and-disruption"))
        self.assertEqual(len(workloads["deployments"]), 18)
        routes = self.run.phases["producer-routes"].batches["service-parent-routes"]
        self.assertTrue(routes)
        self.assertTrue(all(ref["kind"] == "Service" for route in routes for ref in route["spec"]["parentRefs"]))
        with self.assertRaisesRegex(StagingError, "unknown manifest batch"):
            render_batch(self.run.phases["conditions"], "all")

    def test_staged_admission_prevents_even_the_registered_publisher_from_attaching(self):
        batches = self.run.phases["identities"].batches
        def by_name(batch):
            return next(doc for doc in batches[batch] if doc["metadata"]["name"] == "stellar-north-http-route")
        policy = by_name("admission-policies")
        self.assertIn("!has(object.spec.parentRefs) || size(object.spec.parentRefs) == 0",
                      [rule["expression"] for rule in policy["spec"]["validations"]])
        self.assertEqual(policy["spec"]["failurePolicy"], "Fail")
        self.assertEqual(by_name("admission-bindings")["spec"]["validationActions"], ["Deny"])
        self.assertIn("api-bootstrap", self.run.phases["crds"].checks)
        self.assertIn("out-of-band-management", self.run.phases["identities"].checks)

    def test_refuses_northbound_attachment_external_service_and_unapproved_kind(self):
        route = deepcopy(self.run.phases["producer-routes"].batches["service-parent-routes"][0])
        route["spec"]["parentRefs"][0]["kind"] = "Gateway"
        with self.assertRaisesRegex(StagingError, "same-namespace Service parents"):
            partition_resources([route])
        service = next(obj for obj in self.run.phases["inert-entry"].batches["services-and-grants"]
                       if obj["kind"] == "Service")
        for spec in ({"type": "LoadBalancer"}, {"externalIPs": ["10.0.0.35"]}):
            with self.subTest(spec=spec), self.assertRaisesRegex(StagingError, "internal ClusterIP"):
                partition_resources([{**service, "spec": {**service["spec"], **spec}}])
        for kind in ("Secret", "Ingress", "Job"):
            with self.subTest(kind=kind), self.assertRaisesRegex(StagingError, "unapproved phase resource"):
                partition_resources([{"apiVersion": "v1", "kind": kind, "metadata": {"name": "foreign"}}])

    def test_complete_phase_prefix_is_required_up_to_runtime_conditions(self):
        receipts = []
        for index, name in enumerate(EXPECTED_PHASES):
            phase = authorize_phase(self.run, name)
            with self.assertRaisesRegex(StagingError, f"next phase is {name}"):
                authorize_phase(self.run, EXPECTED_PHASES[(index + 1) % len(EXPECTED_PHASES)])
            receipts.append(self._verified(phase))
            self._write_journal(receipts)
        with self.assertRaisesRegex(StagingError, "already complete"):
            authorize_phase(self.run, "conditions")
        args = [sys.executable, "-m", "scripts.checks.staging_runner", "--context", self.run.context,
                "--run-id", self.run.run_id, "--artifact-dir", str(self.artifacts), "--check-complete"]
        result = subprocess.run(args, cwd=self.root, capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        handoff = json.loads(result.stdout)
        self.assertEqual(handoff, {**self.scope, "verifiedPhases": list(EXPECTED_PHASES)})
        self._write_journal(receipts[:-1])
        result = subprocess.run(args, cwd=self.root, capture_output=True, text=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertFalse(result.stdout)
        self.assertIn("conditions", result.stderr)

    def test_missing_or_tampered_gate_blocks_the_next_phase(self):
        receipt = self._verified(self.run.phases["crds"])
        check, checksum = receipt["checks"].popitem()
        self._write_journal([receipt])
        with self.assertRaisesRegex(StagingError, "required gate reports are missing"):
            authorize_phase(self.run, "cilium")
        receipt["checks"][check] = checksum
        self._write_journal([receipt])
        report = self.run_dir / "evidence" / f"crds.{check}.json"
        payload = json.loads(report.read_text(encoding="utf-8"))
        payload["runId"] = str(uuid4())
        self._write_json(report, payload)
        with self.assertRaisesRegex(StagingError, "gate report digest mismatch"):
            authorize_phase(self.run, "cilium")
        receipt["checks"][check] = sha256(report.read_bytes()).hexdigest()
        self._write_journal([receipt])
        with self.assertRaisesRegex(StagingError, "gate report differs from the approved phase"):
            authorize_phase(self.run, "cilium")

    def test_failed_run_and_foreign_or_non_prefix_journals_are_closed(self):
        first = self.run.phases["crds"]
        self._write_journal([{"phase": "crds", "inputSha256": first.input_sha256,
                              "result": "failed", "checks": {}}])
        with self.assertRaisesRegex(StagingError, "failed phase crds"):
            authorize_phase(self.run, "crds")
        self._write_journal([self._verified(self.run.phases["cilium"])])
        with self.assertRaisesRegex(StagingError, "ordered phase prefix"):
            authorize_phase(self.run, "identities")
        self._write_journal([self._verified(first)], clusterUid=str(uuid4()))
        with self.assertRaisesRegex(StagingError, "journal belongs to another target, release or run"):
            authorize_phase(self.run, "cilium")
        self._write_journal([self._verified(first)], releaseSetSha256="b" * 64)
        with self.assertRaisesRegex(StagingError, "journal belongs to another target, release or run"):
            authorize_phase(self.run, "cilium")
        self._write_journal([{**self._verified(first), "inputSha256": "b" * 64}])
        with self.assertRaisesRegex(StagingError, "phase input digest changed"):
            authorize_phase(self.run, "cilium")

    def test_cli_fails_closed_on_unregistered_workspace_without_any_phase_output(self):
        result = subprocess.run(
            [sys.executable, "-m", "scripts.checks.staging_runner",
             "--context", "stellar-staging", "--run-id", str(uuid4()), "--phase", "crds"],
            cwd=ROOT, capture_output=True, text=True, timeout=10, check=False,
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertIn("unregistered", result.stderr)

    def test_persistent_entrypoints_keep_unregistered_checkout_closed(self):
        common = ["--context", "stellar-staging", "--run-id", str(self.run.run_id)]
        variants = {
            "staging": [*common, "--check-complete"],
            **{name: [*common, "--not-before", "2020-01-01T00:00:00Z",
                      "--acceptance", "out/evidence/native-staging"]
               for name in ("network", "conditions", "traffic", "wireguard", "faults")},
        }
        for name, args in variants.items():
            with self.subTest(entrypoint=name):
                result = subprocess.run(
                    ["bash", f"acceptance/{name}.sh", *args], cwd=ROOT,
                    env={**os.environ, "STELLAR_SCHEMA_PYTHON": sys.executable},
                    capture_output=True, text=True, timeout=10, check=False,
                )
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertIn("BLOCKED", result.stderr)
        self.assertFalse((ROOT / "scripts/work").exists())

    def test_guard_binding_requires_current_boot_and_explicit_unique_kernel_targets(self):
        from scripts.checks.guard_experiment import validate_binding
        from scripts.evidence.original_destination import GuardEvidenceError
        from scripts.lib.environment_guard import load_registration

        path = self.root / "environments/staging/cluster.json"
        identity = load_registration(path)
        inventory = json.loads(path.read_bytes())
        boots = inventory["guardBootIds"]
        boot = boots["node-one"]
        value = {"schemaVersion": 1, "mode": "staging-candidate", "clusterUid": identity.kube_system_uid,
                 "nodeUid": dict(identity.nodes)["node-one"], "bootId": boot,
                 "podUid": str(uuid4()), "cgroupId": "91", "cgroupLevel": 4, "workloadClass": 2,
                 "incarnation": "7", "policyEpoch": "8", "validFromBootNs": "100", "validUntilBootNs": "200",
                 "targets": [{"family": "IPv4", "address": "10.71.1.25", "protocol": "TCP", "port": 8080,
                              "kind": "front", "targetUid": str(uuid4()), "targetRevisionSha256": "a" * 64}]}
        validate_binding(self.root, value, identity, boots, "node-one", boot, 100)
        with self.assertRaisesRegex(GuardEvidenceError, "currently observed boot"):
            validate_binding(self.root, value, identity, boots, "node-one", boots["node-two"], 100)
        with self.assertRaisesRegex(GuardEvidenceError, "boot-clock lease"):
            validate_binding(self.root, value, identity, boots, "node-one", boot, 200)
        duplicate = value | {"targets": [value["targets"][0], value["targets"][0] | {"targetUid": str(uuid4())}]}
        with self.assertRaisesRegex(GuardEvidenceError, "duplicate target"):
            validate_binding(self.root, duplicate, identity, boots, "node-one", boot, 101)
        too_large = value | {"cgroupId": str(1 << 64)}
        with self.assertRaisesRegex(GuardEvidenceError, "kernel integer range"):
            validate_binding(self.root, too_large, identity, boots, "node-one", boot, 101)

    def test_guard_candidate_build_directory_requires_private_noninterpreted_destination(self):
        from scripts.checks.guard_experiment import _private_build_dir
        from scripts.evidence.original_destination import GuardEvidenceError

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            base = root / ".private/guard-candidate"
            base.mkdir(parents=True)
            self.assertEqual(_private_build_dir(root, Path(".private/guard-candidate/node-one")), base / "node-one")
            (base / "other").symlink_to(root / "not-private")
            for relative in (".private/guard-candidate/other", ".private/guard-candidate/run`id`",
                             ".private/guard-candidate/nested/target", "etc/test"):
                with self.subTest(relative=relative), self.assertRaises(GuardEvidenceError):
                    _private_build_dir(root, Path(relative))

    def test_guard_candidate_partial_compile_does_not_publish_or_overwrite(self):
        from scripts.checks.guard_experiment import _build_candidate
        from scripts.evidence.original_destination import GuardEvidenceError

        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp).resolve()
            output = directory / "candidate"

            def fake_compile(root, target, parameter):
                scratch = Path(parameter.removeprefix("BUILD_DIR="))
                scratch.mkdir()
                (scratch / "vmlinux.h").write_text("synthetic header")
                (scratch / "candidate.bpf.o").write_bytes(b"synthetic object")

            def expired():
                raise GuardEvidenceError("expired test lease")

            with patch("scripts.checks.guard_experiment._run_make", fake_compile):
                with self.assertRaisesRegex(GuardEvidenceError, "expired test"):
                    _build_candidate(directory, output, expired)
                self.assertEqual(list(directory.iterdir()), [])

                output.mkdir()
                sentinel = output / "operator-file"
                sentinel.write_bytes(b"existing")
                with self.assertRaises(FileExistsError):
                    _build_candidate(directory, output, lambda: None)
                self.assertEqual(sentinel.read_bytes(), b"existing")
                self.assertEqual(list(directory.iterdir()), [output])

    def test_guard_entrypoints_refuse_unregistered_stage_and_production(self):
        base = "experiments/service-address-guard"
        command = ["--context", "stellar-staging", "--synthetic-only"]
        cases = {"preflight": ["--node", "node-one", "--binding", "missing.json"],
                 "probe": ["--evidence", "missing.json"]}
        for script, options in cases.items():
            for environment in ("staging", "production"):
                with self.subTest(script=script, environment=environment):
                    result = subprocess.run(
                        ["bash", f"{base}/{script}.sh", "--environment", environment, *command, *options],
                        cwd=ROOT, env={**os.environ, "STELLAR_SCHEMA_PYTHON": sys.executable},
                        capture_output=True, text=True, timeout=10, check=False,
                    )
                    self.assertEqual(result.returncode, 1 if environment == "staging" else 2, result.stderr)
                    self.assertEqual(result.stdout, "")
                    self.assertIn("not registered" if environment == "staging" else "invalid choice", result.stderr)

    def test_guard_probe_review_binds_receipt_to_current_staging_inputs(self):
        base = Path("experiments/service-address-guard")
        shutil.copy2(ROOT / base / "probe.sh", self.root / base / "probe.sh")
        stage = self.root / "environments/staging"
        receipt = stage / "evidence/originalDestination.json"
        evidence = self.run_dir / "reviewed-guard.json"
        self._write_json(evidence, json.loads(receipt.read_bytes()))
        command = ["bash", str(base / "probe.sh"), "--context", self.run.context, "--environment", "staging",
                   "--synthetic-only", "--evidence", str(evidence)]

        def review():
            return subprocess.run(
                command, cwd=self.root, env={**os.environ, "STELLAR_SCHEMA_PYTHON": sys.executable},
                capture_output=True, text=True, timeout=10, check=False,
            )

        scope = subprocess.run(
            [*command[:-2], "--input-scope"], cwd=self.root,
            env={**os.environ, "STELLAR_SCHEMA_PYTHON": sys.executable},
            capture_output=True, text=True, timeout=10, check=False,
        )
        self.assertEqual(scope.returncode, 0, scope.stderr)
        self.assertEqual(json.loads(scope.stdout)["releaseInputsSha256"],
                         json.loads(receipt.read_bytes())["releaseInputsSha256"])
        accepted = review()
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        self.assertEqual(json.loads(accepted.stdout)["result"], "reviewed-receipt-matches")
        changed = json.loads(evidence.read_bytes())
        changed["nodes"]["node-one"]["cases"].pop("guard-partition")
        self._write_json(evidence, changed)
        rejected = review()
        self.assertEqual(rejected.returncode, 1, rejected.stderr)
        self.assertIn("support matrix", rejected.stderr)
        self.assertEqual(rejected.stdout, "")

    def test_rehearsal_entrypoint_cannot_use_production_or_partial_suite(self):
        for args in (["--environment", "production", "--synthetic-only", "--no-production-dns"],
                     ["--environment", "staging", "--synthetic-only", "--no-production-dns", "--suite=wireguard"]):
            with self.subTest(args=args):
                result = subprocess.run(["bash", "acceptance/cutover-rehearsal.sh", *args],
                                        cwd=ROOT, capture_output=True, text=True, timeout=10, check=False)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stdout, "")

    def test_wrong_context_and_modified_chart_are_refused(self):
        with self.assertRaisesRegex(StagingError, "not the registered staging context"):
            prepare_run(self.root, self.artifacts, "production", str(uuid4()))
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            for file in self.artifacts.iterdir():
                (target / file.name).write_bytes(file.read_bytes())
            next(target.glob("*.tgz")).write_bytes(b"tampered")
            with self.assertRaisesRegex(StagingError, "ciliumChart digest mismatch"):
                prepare_run(self.root, target, self.run.context, str(uuid4()))

    def test_bootstrap_values_cannot_drift_from_the_registered_host_network(self):
        original = self.values_path.read_bytes()
        stage = self.root / "environments/staging"
        lock_file = stage / "release-set.lock.json"
        receipt_file = stage / "evidence/originalDestination.json"
        original_lock = lock_file.read_bytes()
        original_receipt = receipt_file.read_bytes()
        lock = json.loads(original_lock)
        try:
            for overrides, message in (
                ({"k8sServiceHost": ""}, "Cilium API bootstrap differs"),
                ({"k8sServicePort": "443"}, "Cilium API bootstrap differs"),
                ({"devices": ["eth+"]}, "Cilium devices differ"),
                ({"ipam": {"mode": "cluster-pool"}}, "Cilium IPAM mode differs"),
            ):
                with self.subTest(overrides=overrides):
                    self.values_path.write_text(yaml.safe_dump({**self.values, **overrides}), encoding="utf-8")
                    test_workload_release_set.WorkloadReleaseSetTest._write_locked_release(stage, lock)
                    with self.assertRaisesRegex(StagingError, message):
                        prepare_run(self.root, self.artifacts, self.run.context, self.run.run_id)
        finally:
            self.values_path.write_bytes(original)
            receipt_file.write_bytes(original_receipt)
            lock_file.write_bytes(original_lock)

    def test_cluster_pool_ranges_must_match_the_registered_pod_cidrs(self):
        release = load_release_inputs(self.root / "environments/staging")
        release["clusterData"]["ipamMode"] = "cluster-pool"
        original = self.values_path.read_bytes()
        with tempfile.TemporaryDirectory() as temp:
            checkout = Path(temp)
            base = checkout / "base/network/cilium-cloud-native-values.yaml"
            base.parent.mkdir(parents=True)
            base.write_bytes((self.root / base.relative_to(checkout)).read_bytes())
            environment = checkout / self.values_path.relative_to(self.root)
            environment.parent.mkdir(parents=True)
            settings = yaml.safe_load(original)
            settings["ipam"] = {"mode": "cluster-pool", "operator": {
                "clusterPoolIPv4PodCIDRList": ["10.70.0.0/16"]
            }}
            environment.write_text(yaml.safe_dump(settings), encoding="utf-8")
            self.assertTrue(_verify_cilium_values(checkout, release))
            settings["ipam"]["operator"]["clusterPoolIPv4PodCIDRList"] = ["10.72.0.0/16"]
            environment.write_text(yaml.safe_dump(settings), encoding="utf-8")
            with self.assertRaisesRegex(StagingError, "pool CIDRs differ"):
                _verify_cilium_values(checkout, release)

    def test_registered_preparation_only_invokes_client_side_kustomize(self):
        original_run = subprocess.run
        seen = []
        def run_offline(arguments, **kwargs):
            self.assertEqual(arguments[:2], ["kubectl", "kustomize"])
            self.assertEqual(len(arguments), 3)
            self.assertTrue(Path(arguments[2]).is_relative_to(self.root / "base"))
            seen.append(arguments[2])
            return original_run(arguments, **kwargs)
        with patch("subprocess.run", side_effect=run_offline):
            prepared = prepare_run(self.root, self.artifacts, self.run.context, self.run.run_id)
        self.assertTrue(seen)
        self.assertEqual(prepared.release_sha256, self.run.release_sha256)

    def test_missing_journal_cannot_reset_a_run_with_existing_reports(self):
        self._verified(self.run.phases["crds"])
        with self.assertRaisesRegex(StagingError, "existing gate reports require a journal"):
            authorize_phase(self.run, "crds")

    def _verified(self, phase):
        checks = {}
        for check in phase.checks:
            report = self.run_dir / "evidence" / f"{phase.name}.{check}.json"
            self._write_json(report, {
                **self.scope, "phase": phase.name, "inputSha256": phase.input_sha256,
                "check": check, "result": "verified", "observations": [{"synthetic": "fixture"}],
            })
            checks[check] = sha256(report.read_bytes()).hexdigest()
        return {"phase": phase.name, "inputSha256": phase.input_sha256, "result": "verified", "checks": checks}

    def _write_journal(self, phases, **overrides):
        self._write_json(self.journal, {**self.scope, **overrides, "phases": phases})

    @staticmethod
    def _write_json(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
