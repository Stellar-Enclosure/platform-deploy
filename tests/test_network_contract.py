import json
import unittest
from pathlib import Path

import yaml


REPO = Path(__file__).resolve().parents[1]
NETWORK = REPO / "base/network"


def resources(*sources):
    return {
        (resource["kind"], resource["metadata"]["name"]): resource
        for source in sources
        for resource in yaml.safe_load_all((NETWORK / source).read_text())
        if resource is not None
    }


class NetworkContractTest(unittest.TestCase):

    def test_default_deny_applies_to_all_namespaces_in_both_directions(self):
        policy = resources("default-deny.yaml")[
            ("CiliumClusterwideNetworkPolicy", "stellar-all-pods-default-deny")
        ]["spec"]
        self.assertEqual(policy["endpointSelector"], {
            "matchExpressions": [{"key": "k8s:io.kubernetes.pod.namespace", "operator": "Exists"}],
        })
        self.assertEqual(policy["ingress"], [{}])
        self.assertEqual(policy["egress"], [{}])

    def test_reserved_listener_port_and_metadata_network_are_explicit_denies(self):
        policies = resources("reserved-denies.yaml")
        fallback = policies[("CiliumClusterwideNetworkPolicy", "gamma-front-fallback-port-deny")]["spec"]
        metadata = policies[("CiliumClusterwideNetworkPolicy", "managed-pods-no-linklocal-metadata")]["spec"]
        denied_ports = [
            port for peer in fallback["ingressDeny"]
            for group in peer["toPorts"]
            for port in group["ports"]
        ]
        self.assertIn({"port": "19099", "protocol": "TCP"}, denied_ports)
        self.assertIn({"toCIDR": ["169.254.0.0/16"]}, metadata["egressDeny"])

    def test_north_and_gamma_use_separate_policy_identities(self):
        policies = resources("north-ingress.yaml", "gamma-identity-directory.yaml", "gamma-tianshu-http.yaml")
        public = policies[("CiliumNetworkPolicy", "yaoguang-public")]["spec"]
        self.assertIn({"fromEntities": ["ingress"]}, [
            {"fromEntities": peer["fromEntities"]}
            for peer in public["ingress"] if "fromEntities" in peer
        ])
        for name in ("shoubing-rpc-from-jianshen", "jianshen-to-shoubing-rpc",
                     "tianshu-http-from-validation-probe", "validation-probe-to-tianshu-http"):
            spec = policies[("CiliumNetworkPolicy", name)]["spec"]
            self.assertIn("k8s:io.cilium.k8s.policy.serviceaccount", spec["endpointSelector"]["matchLabels"])
            self.assertIn("k8s:stellar.io/security-domain", spec["endpointSelector"]["matchLabels"])
            direction = "ingress" if "-from-" in name else "egress"
            peer_key = "fromEndpoints" if direction == "ingress" else "toEndpoints"
            for rule in spec[direction]:
                self.assertIn(peer_key, rule)
                self.assertIn("toPorts", rule)

    def test_unregistered_target_cannot_claim_any_approved_links(self):
        inventory = json.loads((REPO / "environments/staging/infra-acl-evidence.json").read_text())
        links = yaml.safe_load((NETWORK / "platform-links.yaml").read_text())
        self.assertEqual(inventory["status"], "unregistered")
        self.assertEqual(inventory["approvedRules"], [])
        self.assertEqual(links["kind"], "List")
        self.assertEqual(links["items"], [])

    def test_cluster_dns_and_optional_external_egress_have_different_allowlists(self):
        policies = resources("dns.yaml", "egress-model.yaml", "egress-mcp.yaml")
        dns = policies[("CiliumClusterwideNetworkPolicy", "stellar-managed-pods-dns")]["spec"]["egress"][0]
        resolver = dns["toEndpoints"][0]["matchLabels"]
        self.assertEqual(resolver["k8s:io.kubernetes.pod.namespace"], "kube-system")
        self.assertEqual(resolver["k8s:io.cilium.k8s.policy.serviceaccount"], "coredns")
        self.assertEqual(dns["toPorts"][0]["rules"]["dns"], [
            {"matchPattern": "*.*.svc.cluster.local"}, {"matchPattern": "*.*.*.svc.cluster.local"},
        ])
        for name, domain in (("model", "models.example.com"), ("mcp", "mcp.tools.example.com")):
            with self.subTest(name=name):
                policy = policies[("CiliumNetworkPolicy", f"{name}-access-service-external")]
                self.assertEqual(policy["metadata"]["namespace"], "apps-prod")
                selector = policy["spec"]["endpointSelector"]["matchLabels"]
                self.assertEqual(selector["k8s:io.cilium.k8s.policy.serviceaccount"], f"{name}-access-service")
                local_dns, destinations = policy["spec"]["egress"]
                self.assertEqual(local_dns["toPorts"][0]["rules"]["dns"], [{"matchName": domain}])
                self.assertEqual(destinations["toFQDNs"], [{"matchName": domain}])
                self.assertEqual(destinations["toPorts"], [{"ports": [{"port": "443", "protocol": "TCP"}]}])

    def test_worker_and_control_plane_have_different_host_planes(self):
        policies = resources("host-worker.yaml", "host-control-plane.yaml")
        for profile, mandatory in (
            ("worker-v1", {"51871", "8472", "4240", "10250"}),
            ("control-plane-v1", {"51871", "8472", "4240", "6443", "2379", "2380"}),
        ):
            with self.subTest(profile=profile):
                spec = policies[("CiliumClusterwideNetworkPolicy", f"stellar-{profile.replace('-v1', '')}-host-profile-v1")]["spec"]
                self.assertEqual(spec["nodeSelector"]["matchLabels"]["stellar.io/host-firewall-profile"], profile)
                self.assertEqual(spec["nodeSelector"]["matchLabels"]["stellar.io/cluster-id"], "stellar-prod")
                self.assertNotIn("endpointSelector", spec)
                ingress_ports = {port["port"] for rule in spec["ingress"]
                                 for group in rule.get("toPorts", [])
                                 for port in group["ports"]}
                self.assertTrue(mandatory <= ingress_ports, mandatory - ingress_ports)
                self.assertNotIn({"fromEntities": ["world"]}, spec["ingress"])
                self.assertTrue(all("all" not in rule.get("fromEntities", []) for rule in spec["ingress"]))

    def test_tianshu_api_network_permissions_match_the_projected_rbac_identities(self):
        policies = resources("platform-api.yaml", "host-control-plane.yaml")
        egress = policies[("CiliumClusterwideNetworkPolicy", "explicit-platform-kube-api")]["specs"]
        host = policies[("CiliumClusterwideNetworkPolicy", "stellar-control-plane-host-profile-v1")]["spec"]
        sa_key = "k8s:io.cilium.k8s.policy.serviceaccount"
        namespace_key = "k8s:io.kubernetes.pod.namespace"
        for file in ("tianshu-config-verifier", "tianshu-observer", "tianshu-config-publisher"):
            with self.subTest(file=file):
                account = next(obj["metadata"] for obj in yaml.safe_load_all(
                    (REPO / "base/rbac" / (file + ".yaml")).read_text()) if obj["kind"] == "ServiceAccount")
                labels = {namespace_key: account["namespace"], sa_key: account["name"],
                          "k8s:io.cilium.k8s.namespace.labels.stellar.io/network-zone": "platform"}
                rule, = [item for item in egress if item["endpointSelector"].get("matchLabels") == labels]
                self.assertEqual(rule["egress"], [{"toEntities": ["kube-apiserver"], "toPorts": [{"ports": [
                    {"port": "443", "protocol": "TCP"}, {"port": "6443", "protocol": "TCP"},
                ]}]}])
                ingress, = [item for item in host["ingress"] if {"matchLabels": labels} in item.get("fromEndpoints", [])]
                self.assertEqual(ingress["toPorts"], [{"ports": [{"port": "6443", "protocol": "TCP"}]}])
        admitted_names = [item["endpointSelector"].get("matchLabels", {}).get(sa_key) for item in egress]
        admitted_names += [peer.get("matchLabels", {}).get(sa_key)
                           for item in host["ingress"] for peer in item.get("fromEndpoints", [])]
        self.assertNotIn("tianshu-workload-observer", admitted_names)

    def test_quarantine_denies_both_directions_even_if_a_peer_allow_exists(self):
        spec = resources("quarantine.yaml")[
            ("CiliumClusterwideNetworkPolicy", "unverified-path-guard-quarantine")
        ]["spec"]
        self.assertEqual(spec["endpointSelector"]["matchLabels"], {"k8s:stellar.io/network-state": "quarantined"})
        self.assertEqual(spec["ingressDeny"], [{"fromEntities": ["all"]}])
        self.assertEqual(spec["egressDeny"], [{"toEntities": ["all"]}])

    def test_management_allowlists_do_not_use_the_public_ingress_identity(self):
        policies = resources("management.yaml")
        spec = policies[("CiliumClusterwideNetworkPolicy", "managed-application-management")]["spec"]
        self.assertTrue(all("ingress" not in rule.get("fromEntities", []) for rule in spec["ingress"]))
        self.assertTrue(any("ingress" in rule.get("fromEntities", []) for rule in spec["ingressDeny"]))
        port_number = {"port": "9090", "protocol": "TCP"}
        self.assertTrue(all(port_number in group["ports"] for rule in spec["ingressDeny"]
                            for group in rule["toPorts"]))

    def test_candidate_inventory_preserves_actual_id_authority_as_an_activation_requirement(self):
        inventory = json.loads((REPO / "environments/staging/infra-acl-evidence.json").read_text())
        self.assertIn("redis-id-authority", inventory["requiredRules"])
        self.assertTrue({"originalSourceCIDRs", "visibleSourceCIDRs", "evidenceReference"}
                        <= set(inventory["requiredRuleFields"]))
        kustomization = yaml.safe_load((NETWORK / "kustomization.yaml").read_text())
        self.assertIn("platform-links.yaml", kustomization["resources"])
        self.assertNotIn("cilium-cloud-native-values.yaml", kustomization["resources"])
        self.assertNotIn("namespaces.yaml", kustomization["resources"])
