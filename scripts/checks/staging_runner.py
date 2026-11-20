"""Prepare one authorized staging phase from the locked release without contacting a cluster."""

import argparse
from dataclasses import dataclass
from hashlib import sha256
import ipaddress
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from uuid import UUID

import yaml

from scripts.checks.validate_manifests import load_yaml, read_schemas, validate_objects
from scripts.checks.workload_release_set import _read_object, assemble_release, load_release_inputs
from scripts.lib.environment_guard import load_registration


PHASES = {
    "crds": ("dedicated-target", "gateway-crds-established", "api-bootstrap"),
    "cilium": ("cilium-node-readiness", "gateway-class"),
    "identities": ("namespaces-and-rbac", "admission-denials", "out-of-band-management"),
    "isolation": ("data-and-credentials", "dependency-and-deny-policies", "host-canary",
                  "original-destination-fence"),
    "inert-entry": ("gateway-and-service-bindings", "northbound-closed"),
    "workloads": ("workloads-admitted", "guard-qualified-pods"),
    "producer-routes": ("approved-service-parents", "northbound-still-closed"),
    "conditions": ("current-gateway-and-route-conditions", "current-workload-and-config-receipts",
                   "cilium-dataplane", "synthetic-probes"),
}

BATCHES = {
    "crds": ("gateway-crds",),
    "cilium": (),
    "identities": ("namespaces", "rbac", "admission-policies", "admission-bindings"),
    "isolation": ("pod-policies", "host-policies"),
    "inert-entry": ("services-and-grants", "gateway"),
    "workloads": ("deployments", "scaling-and-disruption"),
    "producer-routes": ("service-parent-routes",),
    "conditions": (),
}

GATEWAY = "gateway.networking.k8s.io/v1"
ADMISSION = "admissionregistration.k8s.io/v1"
RBAC = "rbac.authorization.k8s.io/v1"
CILIUM = "cilium.io/v2"
DESTINATIONS = {
    ("apiextensions.k8s.io/v1", "CustomResourceDefinition"): ("crds", "gateway-crds"),
    ("v1", "Namespace"): ("identities", "namespaces"),
    ("v1", "ServiceAccount"): ("identities", "rbac"),
    (RBAC, "Role"): ("identities", "rbac"),
    (RBAC, "ClusterRole"): ("identities", "rbac"),
    (RBAC, "RoleBinding"): ("identities", "rbac"),
    (RBAC, "ClusterRoleBinding"): ("identities", "rbac"),
    (ADMISSION, "ValidatingAdmissionPolicy"): ("identities", "admission-policies"),
    (ADMISSION, "ValidatingAdmissionPolicyBinding"): ("identities", "admission-bindings"),
    (CILIUM, "CiliumNetworkPolicy"): ("isolation", "pod-policies"),
    (CILIUM, "CiliumClusterwideNetworkPolicy"): ("isolation", "pod-policies"),
    ("v1", "Service"): ("inert-entry", "services-and-grants"),
    (GATEWAY, "ReferenceGrant"): ("inert-entry", "services-and-grants"),
    (GATEWAY, "Gateway"): ("inert-entry", "gateway"),
    ("apps/v1", "Deployment"): ("workloads", "deployments"),
    ("autoscaling/v2", "HorizontalPodAutoscaler"): ("workloads", "scaling-and-disruption"),
    ("policy/v1", "PodDisruptionBudget"): ("workloads", "scaling-and-disruption"),
    (GATEWAY, "HTTPRoute"): ("producer-routes", "service-parent-routes"),
    (GATEWAY, "GRPCRoute"): ("producer-routes", "service-parent-routes"),
}
UPSTREAM_KINDS = {
    ("apiextensions.k8s.io/v1", "CustomResourceDefinition"),
    (ADMISSION, "ValidatingAdmissionPolicy"),
    (ADMISSION, "ValidatingAdmissionPolicyBinding"),
}
SHA256 = re.compile(r"[a-f0-9]{64}")


class StagingError(ValueError):
    """The current run does not authorize the requested phase."""


@dataclass(frozen=True)
class Phase:
    name: str
    batches: dict[str, list[dict]]
    checks: tuple[str, ...]
    input_sha256: str


@dataclass(frozen=True)
class StagingRun:
    root: Path
    context: str
    cluster_uid: str
    run_id: str
    release_sha256: str
    phases: dict[str, Phase]
    cilium_inputs: dict[str, str]

    def scope(self):
        return {"schemaVersion": 1, "environment": "staging", "context": self.context,
                "clusterUid": self.cluster_uid, "runId": self.run_id,
                "releaseSetSha256": self.release_sha256}

    def directory(self):
        return self.root / ".private/staging" / self.run_id


def _locked_artifact(lock, artifacts, name):
    entry = lock["artifacts"][name]
    filename = entry.get("filename", "")
    if not filename or Path(filename).name != filename or filename in (".", ".."):
        raise StagingError("invalid locked artifact filename")
    payload = (artifacts / filename).read_bytes()
    if sha256(payload).hexdigest() != entry["sha256"]:
        raise StagingError(f"{name} digest mismatch")
    return payload


def _digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _resource_order(document):
    kind = document["kind"]
    # Place namespace-local or cluster bindings after the roles and ServiceAccounts they reference.
    priority = {"ServiceAccount": 0, "Role": 1, "ClusterRole": 1, "RoleBinding": 2, "ClusterRoleBinding": 2}
    metadata = document["metadata"]
    return priority.get(kind, 0), kind, metadata.get("namespace", ""), metadata["name"]


def partition_resources(documents):
    stages = {phase: {batch: [] for batch in batches} for phase, batches in BATCHES.items()}
    for document in documents:
        kind = document["kind"]
        destination = DESTINATIONS.get((document["apiVersion"], kind))
        if destination is None:
            raise StagingError("unapproved phase resource")
        phase, batch = destination
        spec = document.get("spec", {})
        if kind == "CiliumClusterwideNetworkPolicy":
            if any("nodeSelector" in rule for rule in [spec, *document.get("specs", [])]):
                batch = "host-policies"
        if kind == "Service" and (spec.get("type", "ClusterIP") != "ClusterIP" or spec.get("externalIPs")):
            raise StagingError("staged application Services require internal ClusterIP")
        if kind == "Gateway" and spec.get("gatewayClassName") != "cilium":
            raise StagingError("staging requires the registered Cilium Gateway")
        if kind in ("HTTPRoute", "GRPCRoute"):
            namespace = document["metadata"].get("namespace")
            refs = spec.get("parentRefs", [])
            if not namespace or not refs or any(
                    ref.get("group") != "" or ref.get("kind") != "Service"
                    or ref.get("namespace", namespace) != namespace for ref in refs):
                raise StagingError("staged producer routes require same-namespace Service parents")
        stages[phase][batch].append(document)
    return {phase: {batch: sorted(rows, key=_resource_order) for batch, rows in grouped.items() if rows}
            for phase, grouped in stages.items()}


def _hold_northbound(platform):
    """Apply an extra gate to the staged copy of the existing publication policy."""
    name = "stellar-north-http-route"
    resources = {item["kind"]: item["spec"] for item in platform
                 if item["apiVersion"] == ADMISSION and item["metadata"]["name"] == name}
    policy = resources.get("ValidatingAdmissionPolicy", {})
    binding = resources.get("ValidatingAdmissionPolicyBinding", {})
    if (policy.get("failurePolicy") != "Fail" or binding.get("policyName") != name
            or "Deny" not in binding.get("validationActions", [])
            or binding.get("matchResources")
            or policy.get("matchConditions") != [
                {"name": "north-namespace", "expression": "request.namespace == 'yuheng-routes'"}
            ]):
        raise StagingError("staging requires the enforced northbound publication admission policy")
    policy["validations"].append({
        "expression": "!has(object.spec.parentRefs) || size(object.spec.parentRefs) == 0",
        "message": "Northbound business routes must stay detached during staging deployment",
    })


def _networks(values, field):
    if not isinstance(values, list) or not values:
        raise StagingError(f"registered {field} are missing")
    try:
        if any(not isinstance(value, str) or "/" not in value for value in values):
            raise ValueError("expected CIDRs")
        networks = tuple(ipaddress.ip_network(value) for value in values)
    except ValueError as exc:
        raise StagingError(f"registered {field} are invalid") from exc
    if len(set(networks)) != len(networks) or any(not network.prefixlen for network in networks):
        raise StagingError(f"registered {field} are invalid")
    return networks


def _verify_cilium_values(root, release):
    base = "base/network/cilium-cloud-native-values.yaml"
    stage = "environments/staging/cilium-platform-values.yaml"
    payloads = {name: (root / name).read_bytes() for name in (stage, base)}
    cluster = release["clusterData"]
    base_rows = load_yaml(payloads[base])
    stage_rows = load_yaml(payloads[stage])
    binding_keys = {"k8sServiceHost", "k8sServicePort", "devices", "ipam"}
    if len(base_rows) != 1 or len(stage_rows) != 1 or binding_keys.intersection(base_rows[0]):
        raise StagingError("Cilium bootstrap settings must come only from the staging values")
    configured = stage_rows[0]
    api = urlsplit(release["cluster"].api_server)
    if (configured.get("k8sServiceHost") != api.hostname
            or str(configured.get("k8sServicePort")) != str(api.port or 443)):
        raise StagingError("Cilium API bootstrap differs from the registered HTTPS endpoint")

    devices = cluster.get("networkDevices")
    if (not isinstance(devices, list) or not devices or any(not isinstance(device, str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,14}", device) for device in devices)
            or len(set(devices)) != len(devices) or configured.get("devices") != devices):
        raise StagingError("Cilium devices differ from the registered exact device list")
    ipam = configured.get("ipam")
    mode = cluster.get("ipamMode")
    if not isinstance(mode, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,40}", mode) or (
            not isinstance(ipam, dict) or ipam.get("mode") != mode):
        raise StagingError("Cilium IPAM mode differs from the registration")
    pod_cidrs = _networks(cluster.get("podCidrs"), "Pod CIDRs")
    service_cidrs = _networks(cluster.get("serviceCidrs"), "Service CIDRs")
    if any(pod.version == service.version and pod.overlaps(service)
           for pod in pod_cidrs for service in service_cidrs):
        raise StagingError("registered Pod and Service CIDRs overlap")
    if mode == "cluster-pool":
        operator = ipam.get("operator")
        if not isinstance(operator, dict) or any(
                operator.get(f"clusterPoolIPv{version}PodCIDRList", [])
                != [str(cidr) for cidr in pod_cidrs if cidr.version == version] for version in (4, 6)):
            raise StagingError("Cilium cluster-pool CIDRs differ from the registered Pod CIDRs")
    return {name: sha256(payload).hexdigest() for name, payload in payloads.items()}


def prepare_run(root, artifacts, context, run_id):
    root = Path(root).resolve()
    stage = root / "environments/staging"
    registration = load_registration(stage / "cluster.json")
    if registration is None:
        raise StagingError("staging cluster inventory is unregistered")
    if registration.context != context:
        raise StagingError("not the registered staging context")
    try:
        identity = UUID(run_id)
        if not identity.int or str(identity) != run_id:
            raise ValueError("noncanonical UUID")
    except (ValueError, AttributeError, TypeError) as exc:
        raise StagingError("run ID requires a nonzero canonical UUID") from exc

    lock_path = stage / "release-set.lock.json"
    _, release_lock_digest = _read_object(lock_path)
    release = load_release_inputs(stage)
    if release["cluster"] != registration:
        raise StagingError("target registration changed during staging preparation")
    version_lock, version_digest = _read_object(root / "versions.lock.json")
    if version_digest != release["platformSha256"]:
        raise StagingError("staging platform version lock differs from the release")
    upstream = load_yaml(_locked_artifact(version_lock, Path(artifacts), "gatewayApiStandard"))
    cilium = _locked_artifact(version_lock, Path(artifacts), "ciliumChart")
    if not upstream or any((doc.get("apiVersion"), doc.get("kind")) not in UPSTREAM_KINDS for doc in upstream):
        raise StagingError("Gateway API bundle contains an unapproved phase resource")
    cilium_inputs = _verify_cilium_values(root, release)
    cilium_inputs[version_lock["artifacts"]["ciliumChart"]["filename"]] = sha256(cilium).hexdigest()
    platform, workloads = assemble_release(root, release)
    _hold_northbound(platform)
    documents = upstream + platform + workloads
    validate_objects(documents, read_schemas(root / "schemas"))
    grouped = partition_resources(documents)
    if any(not grouped[name] for name, batches in BATCHES.items() if batches):
        raise StagingError("registered release has an empty mandatory manifest phase")
    quarantines = {item["metadata"]["name"] for item in grouped["isolation"].get("pod-policies", [])}
    if not {"stellar-all-pods-default-deny", "unverified-path-guard-quarantine"} <= quarantines:
        raise StagingError("default deny and quarantine policies are required")
    if _read_object(lock_path)[1] != release_lock_digest:
        raise StagingError("staging release changed during preparation")

    release_digest = _digest({
        "releaseLockSha256": release_lock_digest, "versionLockSha256": version_digest,
        "ciliumInputs": cilium_inputs,
        "phaseBatches": grouped, "requiredChecks": PHASES,
    })
    phases = {name: Phase(name, grouped[name], checks, _digest({
        "releaseSetSha256": release_digest, "phase": name, "orderedBatches": list(grouped[name]),
    })) for name, checks in PHASES.items()}
    return StagingRun(root, context, registration.kube_system_uid, run_id, release_digest, phases, cilium_inputs)


def _report(path):
    if path.resolve() != path or not path.is_file():
        raise StagingError("required private journal or gate report is unavailable")
    return _read_object(path)


def _check_receipt(run, phase, receipt):
    if not isinstance(receipt, dict) or set(receipt) != {"phase", "inputSha256", "result", "checks"}:
        raise StagingError("invalid staging phase receipt")
    if receipt["phase"] != phase.name:
        raise StagingError("journal must be an ordered phase prefix")
    if receipt["inputSha256"] != phase.input_sha256:
        raise StagingError("phase input digest changed")
    if receipt["result"] == "failed":
        raise StagingError(f"failed phase {phase.name} requires isolation and a new approved run")
    if receipt["result"] != "verified":
        raise StagingError("staging phase has no verified result")
    checks = receipt["checks"]
    if not isinstance(checks, dict) or set(checks) != set(phase.checks):
        raise StagingError("required gate reports are missing or unexpected")
    scope = run.scope()
    for gate, expected in checks.items():
        report, digest = _report(run.directory() / "evidence" / f"{phase.name}.{gate}.json")
        if not isinstance(expected, str) or not SHA256.fullmatch(expected) or digest != expected:
            raise StagingError("gate report digest mismatch")
        binding = {**scope, "phase": phase.name, "inputSha256": phase.input_sha256,
                   "check": gate, "result": "verified"}
        if any(report.get(key) != value for key, value in binding.items()):
            raise StagingError("gate report differs from the approved phase")
        observations = report.get("observations")
        if not isinstance(observations, list) or not observations or any(
                not isinstance(item, dict) or not item for item in observations):
            raise StagingError("gate report requires recorded observations")


def verified_phases(run):
    journal_path = run.directory() / "journal.json"
    if journal_path.resolve() != journal_path:
        raise StagingError("staging journal must remain in the private run directory")
    sequence = tuple(run.phases.values())
    completed = []
    if journal_path.exists():
        journal, _ = _report(journal_path)
        if set(journal) != set(run.scope()) | {"phases"} or any(
                journal.get(key) != value for key, value in run.scope().items()):
            raise StagingError("journal belongs to another target, release or run")
        completed = journal.get("phases")
        if not isinstance(completed, list) or len(completed) > len(sequence):
            raise StagingError("journal must be an ordered phase prefix")
        for phase, receipt in zip(sequence, completed):
            _check_receipt(run, phase, receipt)
    elif any((run.directory() / "evidence").glob("*.json")):
        raise StagingError("existing gate reports require a journal for this run")
    return tuple(phase.name for phase in sequence[:len(completed)])


def authorize_phase(run, requested):
    verified = verified_phases(run)
    if len(verified) == len(run.phases):
        raise StagingError("staging run is already complete")
    phase = tuple(run.phases.values())[len(verified)]
    if requested != phase.name:
        raise StagingError(f"next phase is {phase.name}")
    return phase


def render_batch(phase, batch):
    if batch not in phase.batches:
        raise StagingError("unknown manifest batch for this phase")
    return yaml.safe_dump_all(phase.batches[batch], sort_keys=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", required=True)
    parser.add_argument("--run-id", required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--phase", choices=PHASES)
    mode.add_argument("--check-complete", action="store_true")
    parser.add_argument("--artifact-dir", type=Path, default=Path(".private/artifacts"))
    parser.add_argument("--batch", help="emit only this manifest batch instead of the phase summary")
    args = parser.parse_args()
    if args.batch and args.check_complete:
        parser.error("--batch requires --phase")
    try:
        run = prepare_run(Path.cwd(), args.artifact_dir, args.context, args.run_id)
        if args.check_complete:
            verified = verified_phases(run)
            if len(verified) != len(run.phases):
                raise StagingError(f"next phase is {tuple(run.phases)[len(verified)]}")
            print(json.dumps({**run.scope(), "verifiedPhases": verified}, indent=2))
            return
        phase = authorize_phase(run, args.phase)
        if args.batch:
            sys.stdout.write(render_batch(phase, args.batch))
        else:
            summary = {**run.scope(), "phase": phase.name, "inputSha256": phase.input_sha256,
                       "batches": {name: len(rows) for name, rows in phase.batches.items()},
                       "requiredChecks": phase.checks}
            if phase.name == "cilium":
                summary["ciliumInputs"] = run.cilium_inputs
            print(json.dumps(summary, indent=2))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        reason = str(exc) if isinstance(exc, ValueError) else "staging input or evidence is unavailable"
        parser.exit(1, f"BLOCKED: {reason}\n")


if __name__ == "__main__":
    main()
