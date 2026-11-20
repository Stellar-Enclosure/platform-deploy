from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from jsonschema import Draft7Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / "experiments/service-address-guard"
POD_UID = "fa976a64-c2a3-4cfe-853c-2198974f0941"


class PathGuardContractTest(unittest.TestCase):
    def test_binding_contract_requires_runtime_identity_and_exact_target(self):
        validator = Draft7Validator(
            json.loads((GUARD / "bindings.schema.json").read_bytes()), format_checker=FormatChecker(),
        )
        value = {
            "schemaVersion": 1, "mode": "staging-candidate", "nodeUid": "d217a1e3-5619-41a6-969f-80b7c834cc26",
            "clusterUid": "df666855-b5aa-465e-a470-6f812b0d6b28", "bootId": "bae51029-86e7-455c-902c-eb85064aa136",
            "podUid": POD_UID, "cgroupId": "26208", "cgroupLevel": 4, "workloadClass": 18,
            "incarnation": "2", "policyEpoch": "7", "validFromBootNs": "1000", "validUntilBootNs": "2000",
            "targets": [
                {"family": "IPv4", "address": "10.72.1.15", "protocol": "TCP", "port": 9090, "kind": "front",
                 "targetUid": "567f2f05-2877-4e48-855e-134532958e80", "targetRevisionSha256": "4" * 64},
                {"family": "IPv6", "address": "fd00::53", "protocol": "UDP", "port": 53, "kind": "dns",
                 "targetUid": "cd8f22c7-b75c-4cd0-a5fa-81d92a5cc2a1", "targetRevisionSha256": "8" * 64},
            ],
        }
        validator.validate(value)
        for field in ("podUid", "cgroupId", "workloadClass", "policyEpoch", "validUntilBootNs"):
            with self.subTest(field=field):
                invalid = deepcopy(value)
                invalid.pop(field)
                self.assertFalse(validator.is_valid(invalid))
        for field, wrong in (("address", "10.72.0.0/16"), ("protocol", "UDP"), ("kind", "pod"),
                             ("targetUid", "00000000-0000-0000-0000-000000000000"), ("port", 19099)):
            with self.subTest(field=field):
                invalid = deepcopy(value)
                invalid["targets"][0][field] = wrong
                self.assertFalse(validator.is_valid(invalid))

    def test_matrix_keeps_all_unobserved_runtime_paths_unqualified(self):
        matrix = json.loads((GUARD / "support-matrix.json").read_bytes())
        self.assertEqual(matrix["runtimeStatus"], "UNEXECUTED")
        self.assertEqual(matrix["supportedProfiles"], [])
        by_id = {case["id"]: case for case in matrix["cases"]}
        self.assertEqual(len(by_id), len(matrix["cases"]))
        self.assertTrue({
            "same-node", "cross-node", "direct-version-service", "direct-pod", "alias-service",
            "guard-partition", "pod-replacement", "cgroup-reuse", "service-replacement", "node-reboot",
            "same-socket-epoch-change", "ipv4-mapped-ipv6", "ipv6", "tcp-fast-open",
            "async-connect", "sendfile-splice", "fd-handoff", "child-process",
            "unconnected-dns", "route-detached", "wireguard-peer-rekey",
        } <= by_id.keys())
        self.assertTrue(all(case["status"] == "UNEXECUTED" for case in by_id.values()))

    def test_native_decision_core_rejects_bypasses_and_stale_sockets(self):
        # Compile the exact decision predicates used by the kernel candidate in ordinary C.
        fixture = r'''
#include <assert.h>
#include "candidate.bpf.c"

int main(void)
{
    struct guard_identity id = {.cgroup_id = 65537, .pod_uid = {11, 12}, .cgroup_level = 4,
                                .incarnation = 9, .workload_class = 15};
    struct guard_policy policy = {.identity = id, .epoch = 7, .valid_from_ns = 100, .valid_until_ns = 200};
    assert(guard_policy_live(&id, &policy, 100));
    assert(!guard_policy_live(&id, &policy, 99));
    assert(!guard_policy_live(&id, &policy, 200));
    assert(!guard_policy_live(&id, 0, 100));
    struct guard_policy changed = policy;
    changed.identity.pod_uid[1]++;
    assert(!guard_policy_live(&id, &changed, 100));
    changed = policy;
    changed.identity.incarnation++;
    assert(!guard_policy_live(&id, &changed, 100));
    changed = policy;
    changed.identity.cgroup_id++;
    assert(!guard_policy_live(&id, &changed, 100));
    changed = policy;
    changed.identity.workload_class++;
    assert(!guard_policy_live(&id, &changed, 100));

    struct guard_target front = {.family = GUARD_AF_INET, .protocol = GUARD_TCP, .port = 9090, .address = {42}};
    struct guard_rule rule = {.kind = GUARD_FRONT, .target_uid = {35, 27}};
    assert(guard_rule_allows(&front, &rule));
    assert(!guard_rule_allows(&front, 0));
    struct guard_target nonfront = front;
    nonfront.address[0] = 43;
    assert(!guard_targets_equal(&front, &nonfront));
    nonfront = front;
    nonfront.port = 19099;
    assert(!guard_rule_allows(&nonfront, &rule));
    nonfront = front;
    nonfront.protocol = GUARD_UDP;
    assert(!guard_rule_allows(&nonfront, &rule));
    nonfront.port = 53;
    struct guard_rule dns = {.kind = GUARD_DNS, .target_uid = {1, 2}};
    assert(guard_rule_allows(&nonfront, &dns));
    nonfront.address[2] = 1;
    assert(!guard_rule_allows(&nonfront, &dns));

    struct guard_target ipv6 = {.family = GUARD_AF_INET6, .protocol = GUARD_TCP, .port = 443, .address = {1, 0, 0, 2}};
    assert(guard_rule_allows(&ipv6, &rule));
    ipv6.address[0] = 0;
    unsigned char *raw = (unsigned char *)ipv6.address;
    raw[10] = 255;
    raw[11] = 255;
    assert(!guard_rule_allows(&ipv6, &rule));

    struct guard_peer established = {.target = front, .rule = rule, .epoch = 7};
    assert(guard_peer_current(&established, &front, &rule, 7));
    assert(!guard_peer_current(&established, &front, &rule, 8));
    assert(!guard_peer_current(&established, &nonfront, &rule, 7));
    rule.target_uid[0]++;
    assert(!guard_peer_current(&established, &front, &rule, 7));
    assert(!guard_peer_current(0, &front, &rule, 7));
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "guard-decision"
            subprocess.run(
                [os.environ.get("CC", "cc"), "-std=c11", "-Wall", "-Wextra", "-Werror", "-DGUARD_HOST_TEST",
                 "-I", GUARD, "-x", "c", "-", "-o", output],
                input=fixture, text=True, check=True, timeout=20,
            )
            subprocess.run([output], check=True, timeout=10)


if __name__ == "__main__":
    unittest.main()
