"""Validate the immutable offline inputs for the native staging release set."""

import hashlib
import ipaddress
import json
import os
import re
import subprocess
import sys
import tempfile
import uuid
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import yaml

from scripts.checks.validate_manifests import load_yaml, read_manifests, read_schemas, validate_objects
from scripts.evidence.original_destination import GuardEvidenceError, verify_qualification
from scripts.evidence.si_artifact_promotion import PromotionError, verify_promotion
from scripts.lib.environment_guard import GuardError, load_registration


INVENTORY_FILES = (
    "cluster.json", "network-inventory.json", "workload-bindings.json", "infra-acl-evidence.json",
    "id-pools.json",
)
ID_POOL_LIMIT = 1024
POOL_KEYS = {
    "name", "domain", "env", "app", "authority", "leaseSeconds", "renewSeconds", "reservedSlots",
    "recoveryEvidence", "members",
}
PREREQUISITE_NAMES = {"originalDestination", "siArtifactPromotion"}


class ReleaseSetError(ValueError):
    """A release input is missing or outside its approved binding."""


def _unique_object(pairs):
    values = {}
    for key, value in pairs:
        if key in values:
            raise ReleaseSetError("release input contains duplicate JSON keys")
        values[key] = value
    return values


def _read_object(path):
    try:
        data = path.read_bytes()
        value = json.loads(data, object_pairs_hook=_unique_object)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ReleaseSetError(f"release input is missing or invalid: {path.name}") from exc
    if not isinstance(value, dict):
        raise ReleaseSetError(f"expected a release object: {path.name}")
    return value, hashlib.sha256(data).hexdigest()


def _registered(value, name):
    if value.get("environment") != "staging" or value.get("schemaVersion") != 1:
        raise ReleaseSetError(f"invalid staging schema: {name}")
    if value.get("status") != "registered":
        raise ReleaseSetError(f"staging inventory is unregistered: {name}")


def _approved_list(value, field, name):
    records = value.get(field)
    if not isinstance(records, list) or not records or any(not isinstance(record, dict) for record in records):
        raise ReleaseSetError(f"missing approved {name}")
    return records


def _verify_prerequisites(directory, lock, cluster, cluster_data):
    evidence = lock.get("evidence")
    if not isinstance(evidence, dict) or set(evidence) != PREREQUISITE_NAMES:
        raise ReleaseSetError("required release prerequisite evidence is missing")
    for name in sorted(PREREQUISITE_NAMES):
        path = directory / "evidence" / f"{name}.json"
        record, digest = _read_object(path)
        if (evidence[name] != digest or record.get("environment") != "staging"
                or record.get("clusterUid") != cluster.kube_system_uid or record.get("gate") != name
                or record.get("result") != "verified"):
            raise ReleaseSetError(f"prerequisite evidence does not match the staging lock: {name}")
        if name == "originalDestination":
            try:
                verify_qualification(record, directory.parent.parent, lock, cluster, cluster_data)
            except GuardEvidenceError as exc:
                raise ReleaseSetError(f"original-destination qualification failed: {exc}") from exc
        elif name == "siArtifactPromotion":
            workloads = _index(_approved_list(lock, "workloads", "image and runtime bindings"), "name")
            try:
                verify_promotion(record, directory.parent.parent, cluster, workloads)
            except PromotionError as exc:
                raise ReleaseSetError(f"SI artifact promotion failed: {exc}") from exc


def load_release_inputs(directory):
    """Read only the registered inputs and bind each byte sequence to the release lock."""
    directory = Path(directory)
    try:
        cluster = load_registration(directory / "cluster.json")
    except GuardError as exc:
        raise ReleaseSetError(str(exc)) from exc
    if cluster is None:
        raise ReleaseSetError("staging cluster inventory is unregistered")

    lock, _ = _read_object(directory / "release-set.lock.json")
    _registered(lock, "release-set.lock.json")
    expected = lock.get("inputs")
    if not isinstance(expected, dict) or set(expected) != set(INVENTORY_FILES):
        raise ReleaseSetError("the release lock must bind all staging inputs")
    actual = {}
    for name in INVENTORY_FILES:
        value, digest = _read_object(directory / name)
        if expected[name] != digest:
            raise ReleaseSetError(f"release input digest differs from the lock: {name}")
        if name != "cluster.json":
            _registered(value, name)
        actual[name] = value
    # Recheck the exact cluster bytes bound to the lock before using the parsed identity.
    try:
        bound_cluster = load_registration(directory / "cluster.json")
    except GuardError as exc:
        raise ReleaseSetError(str(exc)) from exc
    if cluster != bound_cluster or _read_object(directory / "cluster.json")[1] != expected["cluster.json"]:
        raise ReleaseSetError("staging cluster identity changed during validation")

    _verify_prerequisites(directory, lock, cluster, actual["cluster.json"])
    return {
        "cluster": cluster,
        "clusterData": actual["cluster.json"],
        "platformSha256": lock.get("platformSha256"),
        "workloads": _approved_list(lock, "workloads", "image and runtime bindings"),
        "bindings": _approved_list(actual["workload-bindings.json"], "bindings", "workload identities"),
        "dependencies": _approved_list(actual["network-inventory.json"], "approvedDependencies", "network dependencies"),
        "aclRules": _approved_list(actual["infra-acl-evidence.json"], "approvedRules", "infrastructure ACL rules"),
        "idPools": _approved_list(actual["id-pools.json"], "pools", "Redis ID pools"),
    }


def _identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", value) is not None


def _count(value):
    return type(value) is int and value >= 0


def validate_id_pools(pools, capacities, approved_authorities):
    """Return exact workload memberships and account for capacity during a concurrent rollout."""
    names = set()
    domains = set()
    scopes = set()
    members = {}
    for pool in pools:
        identifiers = ("name", "domain", "env", "app", "authority", "recoveryEvidence")
        if (not isinstance(pool, dict) or pool.keys() != POOL_KEYS
                or not all(_identifier(pool[key]) for key in identifiers) or pool["env"] != "staging"):
            raise ReleaseSetError("invalid staging ID pool definition")
        name, domain, authority = pool["name"], pool["domain"], pool["authority"]
        if authority not in approved_authorities:
            raise ReleaseSetError(f"unregistered Redis authority for ID pool {name}")
        scope = (authority, pool["env"], pool["app"])
        if domain in domains:
            raise ReleaseSetError(f"duplicate ID domain: {domain}")
        if name in names or scope in scopes:
            raise ReleaseSetError(f"duplicate Redis ID pool or scope: {name}")
        names.add(name)
        domains.add(domain)
        scopes.add(scope)

        lease, renew, reserve = pool["leaseSeconds"], pool["renewSeconds"], pool["reservedSlots"]
        if not all(_count(number) for number in (lease, renew, reserve)) or not 0 < renew < lease:
            raise ReleaseSetError(f"invalid lease, renewal interval or reserve for ID pool {name}")
        identities = pool["members"]
        if not isinstance(identities, list) or not identities:
            raise ReleaseSetError(f"ID pool members are absent: {name}")

        peak = reserve
        for workload in identities:
            if not isinstance(workload, str) or workload not in capacities or workload in members:
                raise ReleaseSetError("ID pool members do not match the ID-issuing workloads")
            current, maximum, surge = capacities[workload]
            if not all(_count(number) for number in (current, maximum, surge)) or maximum < current:
                raise ReleaseSetError(f"invalid replica or surge bounds for workload {workload}")
            peak += maximum + surge
            members[workload] = name
        if peak > ID_POOL_LIMIT:
            raise ReleaseSetError(f"ID pool {name} exceeds 1024 rolling and retained slots")
        for workload in identities:
            members[workload] = {"name": name, "domain": domain, "authority": authority,
                                 "env": pool["env"], "app": pool["app"], "leaseSeconds": lease,
                                 "renewSeconds": renew, "peak": peak}

    if members.keys() != capacities.keys():
        raise ReleaseSetError("ID pool members do not match the ID-issuing workloads")
    return members


DNS_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
OCI_IMAGE = re.compile(
    rf"{DNS_LABEL}(?:\.{DNS_LABEL})+(?::[1-9][0-9]{{0,4}})?"
    r"(?:/[a-z0-9]+(?:[._-][a-z0-9]+)*)+@sha256:([0-9a-f]{64})"
)


def _workload_key(namespace, name):
    if not all(isinstance(value, str) and re.fullmatch(DNS_LABEL, value) for value in (namespace, name)):
        raise ReleaseSetError("workload namespace or Deployment name is invalid")
    return f"{namespace}/{name}"


def _index(records, deployment_field):
    indexed = {}
    for record in records:
        key = _workload_key(record.get("namespace"), record.get(deployment_field))
        if key in indexed:
            raise ReleaseSetError(f"duplicate workload binding: {key}")
        indexed[key] = record
    return indexed


def _valid_uid(value):
    if not isinstance(value, str):
        return False
    try:
        identifier = uuid.UUID(value)
    except ValueError:
        return False
    return identifier.int != 0 and str(identifier) == value


def validate_workload_bindings(documents, artifacts, identities, cluster_id):
    """Pair each planned Deployment with its exact inventory and immutable build."""
    if not _identifier(cluster_id):
        raise ReleaseSetError("staging cluster binding ID is invalid")
    deployments = {}
    for item in documents:
        if item["kind"] == "Deployment":
            metadata = item["metadata"]
            key = _workload_key(metadata.get("namespace"), metadata.get("name"))
            if key in deployments:
                raise ReleaseSetError(f"duplicate Deployment template: {key}")
            deployments[key] = item

    by_artifact = _index(artifacts, "name")
    by_identity = _index(identities, "deployment")
    if not deployments or by_artifact.keys() != deployments.keys() or by_identity.keys() != deployments.keys():
        raise ReleaseSetError("exactly one artifact and identity are required for every Deployment")

    resolved = {}
    used_uids = set()
    for key, deployment in sorted(deployments.items()):
        artifact, identity = by_artifact[key], by_identity[key]
        reference = artifact.get("image")
        digest = OCI_IMAGE.fullmatch(reference) if isinstance(reference, str) else None
        revision = artifact.get("sourceCommit")
        if (not digest or not int(digest.group(1), 16) or not isinstance(revision, str)
                or not re.fullmatch(r"[0-9a-f]{40}", revision) or not int(revision, 16)):
            raise ReleaseSetError(f"workload image must use a verified immutable digest and source commit: {key}")

        pod = deployment["spec"]["template"]
        labels = pod["metadata"]["labels"]
        containers = pod["spec"]["containers"]
        if len(containers) != 1 or artifact.get("container") != containers[0]["name"]:
            raise ReleaseSetError(f"workload container identity differs from the template: {key}")
        declared = {row["name"]: row["containerPort"] for row in containers[0].get("ports", [])}
        if (identity.get("cluster") != cluster_id or identity.get("serviceAccount") != pod["spec"]["serviceAccountName"]
                or identity.get("application") != labels["app.kubernetes.io/name"]
                or identity.get("securityDomain") != labels["stellar.io/security-domain"]
                or identity.get("ports") != declared):
            raise ReleaseSetError(f"workload identity or port inventory differs from the template: {key}")
        if not all(_identifier(identity.get(field)) for field in ("tenant", "business", "logicalNamespace")):
            raise ReleaseSetError(f"logical workload scope is absent or invalid: {key}")
        uid = identity.get("workloadUid")
        if not _valid_uid(uid) or uid in used_uids:
            raise ReleaseSetError(f"workload UID is invalid or shared: {key}")
        used_uids.add(uid)
        resolved[key] = {"deployment": deployment, "artifact": artifact, "identity": identity}
    return resolved


API_PROJECTIONS = {
    "tianshu-verifier": ("tianshu-config-verifier", "TIANSHU_CONFIG_K8S_API_SERVER"),
    "tianshu-observer": ("tianshu-observer", "TIANSHU_CONFIG_OBSERVER_API_SERVER"),
    "tianshu-publisher": ("tianshu-config-publisher", "TIANSHU_CONFIG_PUBLISHER_API_SERVER"),
    "yuheng-publisher": ("yuheng-publisher", "YUHENG_PUBLISHER_API_SERVER"),
}
CONFIG_BINDING_ENV = {
    "yaoguang": ("YAOGUANG_CONFIG_TARGET_BINDING_ID", "YAOGUANG_CONFIG_TARGET_BINDING_REVISION",
                 "YAOGUANG_CONFIG_BASELINE_VALID_UNTIL", "YAOGUANG_TIANSHU_CONFIG_SERVICE_ORIGIN"),
    "shoubing": ("TIANQUAN_SHOUBING_CONFIG_TARGET_BINDING_ID", "TIANQUAN_SHOUBING_CONFIG_TARGET_BINDING_REVISION",
                 "TIANQUAN_SHOUBING_BASELINE_VALID_UNTIL", "TIANSHU_CONFIG_SERVICE_ORIGIN"),
    "jianshen": ("TIANSHU_CONFIG_BINDING_ID", "TIANSHU_CONFIG_BINDING_REVISION",
                 "EGON_COLA_COMPONENT_TIANSHU_DELIVERY_BASELINEVALIDUNTIL", "TIANSHU_CONFIG_SERVICE_ORIGIN"),
}
POD_FIELDS = {
    "POD_UID": "metadata.uid", "POD_IP": "status.podIP", "POD_NAMESPACE": "metadata.namespace",
    "POD_NAME": "metadata.name", "KUBERNETES_POD_UID": "metadata.uid", "DEPLOYMENT_NAMESPACE": "metadata.namespace",
}
CONFIG_SERVICE = "http://tianshu-config.platform-system.svc.cluster.local"


def _env(container, name, **source):
    values = container.setdefault("env", [])
    if any(value["name"] == name for value in values):
        raise ReleaseSetError(f"an environment-owned field is already set by the template: {name}")
    values.append({"name": name, **source})


def _mount(pod, container, name, path, volume, *, read_only=True):
    pod.setdefault("volumes", []).append({"name": name, **volume})
    container.setdefault("volumeMounts", []).append({"name": name, "mountPath": path, "readOnly": read_only})


def _pod_token(audience, path):
    return {"serviceAccountToken": {"path": path, "audience": audience, "expirationSeconds": 600}}


def bind_pod_identity(deployment, cluster, workload_uid, baseline=None):
    """Install role-specific Pod identity and credential projections on a Deployment candidate."""
    metadata = deployment["metadata"]
    profile = metadata.get("annotations", {})
    pod = deployment["spec"]["template"]["spec"]
    container, = pod["containers"]
    cluster_id = cluster.get("id")
    if not _identifier(cluster_id) or not _valid_uid(workload_uid):
        raise ReleaseSetError("stable cluster or workload identity is invalid")
    api = profile.get("stellar.io/api-projection")
    delivery = profile.get("stellar.io/config-delivery")
    if api and (api not in API_PROJECTIONS or metadata["namespace"] != "platform-system"
                or pod["serviceAccountName"] != API_PROJECTIONS[api][0] or delivery):
        raise ReleaseSetError("API projection is not owned by this ServiceAccount")

    pod["automountServiceAccountToken"] = False
    for name, field in POD_FIELDS.items():
        _env(container, name, valueFrom={"fieldRef": {"fieldPath": field}})
    for name, value in (
        ("DEPLOYMENT_ENV", "staging"), ("CLUSTER_ID", cluster_id), ("KUBERNETES_CLUSTER_ID", cluster_id),
        ("WORKLOAD_UID", workload_uid), ("KUBERNETES_WORKLOAD_UID", workload_uid),
        ("KUBERNETES_CONTAINER_NAME", container["name"]),
    ):
        _env(container, name, value=value)
    if api:
        _bind_api_identity(pod, container, api, cluster)
    if delivery:
        _bind_config_identity(pod, container, delivery, baseline)
    elif baseline is not None:
        raise ReleaseSetError("immutable baselines require a declared config delivery client")


def _bind_api_identity(pod, container, role, cluster):
    audience, api_server = cluster.get("apiAudience"), cluster.get("apiServer")
    if (not isinstance(audience, str) or not 1 <= len(audience) <= 256
            or audience == "tianshu-config" or not re.fullmatch(r"[A-Za-z0-9:/._-]+", audience)):
        raise ReleaseSetError("registered Kubernetes API audience is invalid")
    try:
        address = urlsplit(api_server) if isinstance(api_server, str) else None
        valid = (address and address.scheme == "https" and address.hostname and address.port != 0
                 and address.username is None and address.password is None and not address.query and not address.fragment
                 and address.path in ("", "/"))
    except ValueError:
        valid = False
    if not valid:
        raise ReleaseSetError("registered role requires a verified HTTPS API server")
    _env(container, API_PROJECTIONS[role][1], value=api_server)
    if role == "yuheng-publisher":
        _env(container, "YUHENG_PUBLISHER_NODE_ID", valueFrom={"fieldRef": {"fieldPath": "metadata.uid"}})
    if role == "tianshu-publisher":
        _env(container, "EGON_COLA_COMPONENT_TRANSACTIONALOUTBOX_NODEID",
             valueFrom={"fieldRef": {"fieldPath": "metadata.uid"}})
    _mount(pod, container, "kube-identity", "/var/run/stellar/kube", {"projected": {"sources": [
        _pod_token(audience, "token"), {"configMap": {"name": "kube-root-ca.crt", "items": [
            {"key": "ca.crt", "path": "ca.crt"},
        ]}},
    ]}})


def _bind_config_identity(pod, container, role, baseline):
    if role not in CONFIG_BINDING_ENV or not isinstance(baseline, dict):
        raise ReleaseSetError("a config client requires an immutable baseline binding")
    name, binding, revision, expiry = (baseline.get(field) for field in ("name", "bindingId", "bindingRevision", "validUntil"))
    if (not isinstance(name, str) or not re.fullmatch(r"tianshu-baseline-[0-9a-f]{64}", name)
            or not _identifier(binding) or not _positive_decimal(revision)):
        raise ReleaseSetError("invalid immutable baseline binding reference")
    if not isinstance(expiry, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?Z", expiry):
        raise ReleaseSetError("immutable baseline expiry must be an ISO 8601 UTC timestamp")
    try:
        expiration = datetime.fromisoformat(expiry.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ReleaseSetError("immutable baseline expiry is invalid") from exc
    if expiration <= datetime.now(timezone.utc):
        raise ReleaseSetError("immutable baseline validity has expired")
    for key, value in zip(CONFIG_BINDING_ENV[role], (binding, revision, expiry, CONFIG_SERVICE)):
        _env(container, key, value=value)
    if role == "yaoguang":
        _env(container, "YAOGUANG_CONTAINER_NAME", value=container["name"])
    _mount(pod, container, "tianshu-baseline", "/var/run/tianshu/config", {"configMap": {
        "name": name, "items": [{"key": "baseline.json", "path": "baseline.json"}],
    }})
    _mount(pod, container, "tianshu-identity", "/var/run/tianshu/identity", {"projected": {"sources": [
        _pod_token("tianshu-config", "workload-token"),
    ]}})
    _mount(pod, container, "tianshu-state", "/var/run/tianshu/state", {"emptyDir": {"sizeLimit": "64Mi"}}, read_only=False)


CONFIG_SCOPE_ENV = {
    "yaoguang": ("TIANSHU_TENANT_ID", "YAOGUANG_CONFIG_BIZ_CODE", "YAOGUANG_CONFIG_APP_CODE"),
    "shoubing": ("TIANSHU_TENANT_ID", "TIANQUAN_SHOUBING_RESOURCE_BIZ_CODE", "TIANQUAN_SHOUBING_RESOURCE_APP_CODE"),
    "jianshen": ("TIANSHU_CONFIG_TENANT_ID", "TIANQUAN_JIANSHEN_RESOURCE_BIZ_CODE", "TIANQUAN_JIANSHEN_RESOURCE_APP_CODE"),
}


def _positive_decimal(value):
    return (isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,18}", value) is not None
            and int(value) <= (2 ** 63) - 1)


def _config_artifact(directory, namespace, name, digest, key):
    if (not isinstance(name, str) or not re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,251}[a-z0-9]|[a-z0-9]", name)
            or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)):
        raise ReleaseSetError("locked ConfigMap file reference is invalid")
    path = directory / namespace / (name + ".yaml")
    if path.resolve() != path:
        raise ReleaseSetError("locked ConfigMap file must stay inside the private input directory")
    try:
        size = path.stat().st_size
        if not 0 < size <= 1024 * 1024:
            raise ReleaseSetError(f"locked ConfigMap file exceeds its permitted size: {namespace}/{name}")
        with path.open("rb") as stream:
            content = stream.read((1024 * 1024) + 1)
    except OSError as exc:
        raise ReleaseSetError(f"locked ConfigMap file is unavailable: {namespace}/{name}") from exc
    if len(content) != size or hashlib.sha256(content).hexdigest() != digest:
        raise ReleaseSetError(f"locked ConfigMap digest differs from the release: {namespace}/{name}")
    objects = load_yaml(content)
    if len(objects) != 1:
        raise ReleaseSetError(f"locked input does not bind an immutable ConfigMap: {namespace}/{name}")
    manifest, = objects
    metadata, data = manifest.get("metadata"), manifest.get("data")
    if (manifest.get("apiVersion") != "v1" or manifest.get("kind") != "ConfigMap" or manifest.get("immutable") is not True
            or not isinstance(metadata, dict) or metadata.get("name") != name or metadata.get("namespace") != namespace
            or not isinstance(data, dict) or data.keys() != {key} or not isinstance(data[key], str) or "binaryData" in manifest):
        raise ReleaseSetError(f"locked input does not bind an immutable ConfigMap: {namespace}/{name}")
    return data[key]


def _yaml_keys(doc, prefix=""):
    if isinstance(doc, dict):
        for key, value in doc.items():
            qualified = f"{prefix}.{key}"
            yield qualified
            yield from _yaml_keys(value, qualified)
    elif isinstance(doc, list):
        for item in doc:
            yield from _yaml_keys(item, prefix)


def _validate_config_artifacts(root, key, entry):
    artifact, identity = entry["artifact"], entry["identity"]
    namespace = identity["namespace"]
    path = root / ".private/inputs/staging/configmaps"
    bootstrap = _config_artifact(path, namespace, artifact.get("bootstrapConfigMap"),
                                 artifact.get("bootstrapConfigSha256"), "application.yaml")
    for document in load_yaml(bootstrap):
        for name in _yaml_keys(document):
            normalized = re.sub(r"[^a-z0-9]", "", name.lower())
            if normalized in {"egoncolacomponentidmachineid", "egonidmachineid"}:
                raise ReleaseSetError(f"static machine ID is forbidden in the workload bootstrap: {key}")
    if "stellar.io/config-delivery" not in entry["deployment"]["metadata"]["annotations"]:
        return
    baseline = artifact.get("baseline")
    if not isinstance(baseline, dict):
        raise ReleaseSetError(f"immutable Tianshu baseline binding is missing: {key}")
    name = baseline.get("name")
    content = _config_artifact(path, namespace, name, baseline.get("manifestSha256"), "baseline.json")
    if name != "tianshu-baseline-" + hashlib.sha256(content.encode("utf-8")).hexdigest():
        raise ReleaseSetError(f"Tianshu baseline name differs from its full content digest: {key}")
    try:
        payload = json.loads(content, object_pairs_hook=_unique_object)
    except ValueError as exc:
        raise ReleaseSetError(f"Tianshu baseline is not a valid locking manifest: {key}") from exc
    scope = {"tenantId": identity["tenant"], "bizCode": identity["business"], "env": "staging",
             "appCode": identity["application"], "resourceName": "application.yml"}
    expected = {"bindingId": baseline.get("bindingId"), "bindingRevision": baseline.get("bindingRevision"),
                "clusterId": identity["cluster"], "kubernetesNamespace": namespace, "workloadKind": "Deployment",
                "workloadName": identity["deployment"], "workloadUid": identity["workloadUid"], "containerName": artifact["container"]}
    targets = payload.get("targetBindings") if isinstance(payload, dict) else None
    if ((not _positive_decimal(scope["tenantId"])) or not isinstance(targets, list)
            or targets.count(expected) != 1 or payload.get("scope") != scope):
        raise ReleaseSetError(f"Tianshu baseline scope or target differs from the workload binding: {key}")


RUNTIME_NUMBERS = {
    "replicas", "maxReplicas", "maxSurge", "minAvailable", "terminationSeconds", "startupSeconds", "cpuRequestMillis",
    "cpuLimitMillis", "memoryRequestMiB", "memoryLimitMiB",
}
TLS_SECRET_SLOTS = {"oauth", "database", "audit", "storage", "registry", "signing", "protocol"}
PROBE_PERIOD_SECONDS = 5


def _runtime(key, artifact):
    runtime = artifact.get("runtime")
    if not isinstance(runtime, dict) or not RUNTIME_NUMBERS.issubset(runtime) or any(
            not _count(runtime[field]) for field in RUNTIME_NUMBERS):
        raise ReleaseSetError(f"workload runtime capacity is incomplete: {key}")
    for field in ("runAsUser", "runAsGroup"):
        value = runtime.get(field)
        if not _count(value) or not 1 <= value <= 2**31 - 1:
            raise ReleaseSetError(f"runtime requires a registered non-root numeric UID/GID: {key}/{field}")
    if (runtime["replicas"] > runtime["maxReplicas"] or runtime["minAvailable"] > runtime["replicas"]
            or not runtime["maxSurge"] or not 30 <= runtime["terminationSeconds"] <= 600
            or not 10 <= runtime["startupSeconds"] <= 600
            or not 0 < runtime["cpuRequestMillis"] <= runtime["cpuLimitMillis"]
            or not 0 < runtime["memoryRequestMiB"] <= runtime["memoryLimitMiB"]):
        raise ReleaseSetError(f"workload request, rollout or probe budget is invalid: {key}")
    return runtime


def _config_name(value):
    return isinstance(value, str) and len(value) <= 253 and all(
        re.fullmatch(DNS_LABEL, part) for part in value.split(".")
    )


def _bootstrap_volumes(pod, container, artifact, key):
    bootstrap = artifact.get("bootstrapConfigMap")
    if not _config_name(bootstrap):
        raise ReleaseSetError(f"immutable bootstrap ConfigMap reference is missing: {key}")
    _mount(pod, container, "stellar-bootstrap", "/var/run/stellar/bootstrap", {"configMap": {
        "name": bootstrap, "items": [{"key": "application.yaml", "path": "application.yaml"}],
    }})
    _env(container, "SPRING_CONFIG_ADDITIONAL_LOCATION", value="file:/var/run/stellar/bootstrap/application.yaml")

    slots = artifact.get("secretRefs")
    if not isinstance(slots, dict) or not set(slots) <= TLS_SECRET_SLOTS or any(
            not _config_name(name) for name in slots.values()):
        raise ReleaseSetError(f"invalid workload Secret references: {key}")
    for slot, reference in sorted(slots.items()):
        if slot == "registry":
            pod["imagePullSecrets"] = [{"name": reference}]
            continue
        _mount(pod, container, f"credential-{slot}", f"/var/run/stellar/credentials/{slot}",
               {"secret": {"secretName": reference, "defaultMode": 0o440}})

    claims = artifact.get("volumeClaims", {})
    if not isinstance(claims, dict) or any(not _config_name(slot) or not re.fullmatch(DNS_LABEL, slot)
                                           or not _config_name(name) for slot, name in claims.items()):
        raise ReleaseSetError(f"invalid workload PVC references: {key}")
    for name, claim in sorted(claims.items()):
        _mount(pod, container, f"pvc-{name}", f"/var/lib/stellar/{name}",
               {"persistentVolumeClaim": {"claimName": claim}}, read_only=False)


def _bind_redis_id(pod, container, artifact, identity_pool, endpoints, key):
    secret = artifact.get("idAuthoritySecret")
    if not _config_name(secret):
        raise ReleaseSetError(f"registered Redis ID authority Secret is missing: {key}")
    _mount(pod, container, "redis-id-authority", "/var/run/stellar/id", {"secret": {
        "secretName": secret, "defaultMode": 0o440,
        "items": [{"key": "client.yml", "path": "client.yml"}, {"key": "ca.crt", "path": "ca.crt"}],
    }})
    for name, value in (
        ("EGON_COLA_COMPONENT_ID_ENABLED", "true"), ("EGON_COLA_COMPONENT_ID_REDIS_ENABLED", "true"),
        ("EGON_COLA_COMPONENT_ID_REDIS_REQUIRELEASE", "true"),
        ("EGON_COLA_COMPONENT_ID_REDIS_ENV", identity_pool["env"]),
        ("EGON_COLA_COMPONENT_ID_REDIS_APP", identity_pool["app"]),
        ("EGON_COLA_COMPONENT_ID_REDIS_LEASEDURATION", f"{identity_pool['leaseSeconds']}s"),
        ("EGON_COLA_COMPONENT_ID_REDIS_RENEWINTERVAL", f"{identity_pool['renewSeconds']}s"),
        ("STELLAR_SHARED_ID_AUTHORITY_CONFIG_FILE", "/var/run/stellar/id/client.yml"),
        ("STELLAR_SHARED_ID_REDIS_ENDPOINTS", ",".join(endpoints)),
    ):
        _env(container, name, value=value)


def _probe(pod, container, annotations, runtime, pool, key):
    mode = annotations.get("stellar.io/probe-mode")
    if pool and runtime.get("leaseReadiness") != "commonIdLease":
        raise ReleaseSetError(f"image runtime lacks the required ID lease readiness contract: {key}")
    if mode == "http":
        members = annotations.get("stellar.io/readiness-members", "readinessState").split(",")
        if pool:
            members = list(dict.fromkeys(members + ["commonIdLease"]))
        for name, value in (
            ("MANAGEMENT_SERVER_PORT", "9090"), ("MANAGEMENT_SERVER_SSL_ENABLED", "false"),
            ("MANAGEMENT_ENDPOINT_HEALTH_PROBES_ENABLED", "true"), ("MANAGEMENT_ENDPOINTS_WEB_EXPOSURE_INCLUDE", "health,info,metrics"),
            ("MANAGEMENT_ENDPOINT_HEALTH_GROUP_READINESS_INCLUDE", ",".join(members)),
        ):
            existing = next((entry for entry in container.get("env", []) if entry["name"] == name), None)
            if existing is None:
                _env(container, name, value=value)
            elif existing.get("value") != value:
                raise ReleaseSetError(f"probe is outside the management listener: {key}")
        handlers = {kind: {"httpGet": {"path": "/actuator/health/" + state, "port": "management", "scheme": "HTTP"}}
                    for kind, state in (("startup", "liveness"), ("readiness", "readiness"), ("liveness", "liveness"))}
    elif mode == "exec":
        executable = "/opt/stellar/probe"
        if runtime.get("probeExec") != executable:
            raise ReleaseSetError(f"non-Web role requires the image executable {executable}: {key}")
        _env(container, "STELLAR_WORKER_PROBE_ENABLED", value="true")
        _mount(pod, container, "worker-probe", "/var/run/stellar/probe",
               {"emptyDir": {"sizeLimit": "1Mi"}}, read_only=False)
        handlers = {kind: {"exec": {"command": [executable, kind]}}
                    for kind in ("startup", "readiness", "liveness")}
    else:
        raise ReleaseSetError(f"workload probe mode is undefined: {key}")
    for kind, check in handlers.items():
        failures = (runtime["startupSeconds"] + PROBE_PERIOD_SECONDS - 1) // PROBE_PERIOD_SECONDS if kind == "startup" else 3
        container[f"{kind}Probe"] = check | {"periodSeconds": PROBE_PERIOD_SECONDS, "timeoutSeconds": 2,
                                             "failureThreshold": failures}


def _workload_resources(key, entry, cluster, runtime, pool, authority_nodes):
    deployment = deepcopy(entry["deployment"])
    artifact, identity = entry["artifact"], entry["identity"]
    metadata, spec = deployment["metadata"], deployment["spec"]
    pod = spec["template"]["spec"]
    container, = pod["containers"]
    bind_pod_identity(deployment, cluster, identity["workloadUid"], artifact.get("baseline"))
    _bootstrap_volumes(pod, container, artifact, key)
    role = metadata["annotations"].get("stellar.io/config-delivery")
    if role:
        for env, item in zip(CONFIG_SCOPE_ENV[role], (identity["tenant"], identity["business"], identity["application"])):
            _env(container, env, value=item)
    if pool:
        _bind_redis_id(pod, container, artifact, pool, authority_nodes[pool["authority"]], key)
    elif "idAuthoritySecret" in artifact:
        raise ReleaseSetError(f"non-issuing role requested ID authority credentials: {key}")
    _probe(pod, container, metadata["annotations"], runtime, pool, key)
    spec["replicas"] = runtime["replicas"]
    spec["minReadySeconds"] = 5
    spec["progressDeadlineSeconds"] = runtime["startupSeconds"] + runtime["terminationSeconds"] + 30
    spec["strategy"] = {"type": "RollingUpdate", "rollingUpdate": {"maxSurge": runtime["maxSurge"], "maxUnavailable": 0}}
    pod["terminationGracePeriodSeconds"] = runtime["terminationSeconds"]
    pod["securityContext"] = {
        "runAsNonRoot": True,
        "runAsUser": runtime["runAsUser"],
        "runAsGroup": runtime["runAsGroup"],
        "fsGroup": 10001,
        "seccompProfile": {"type": "RuntimeDefault"},
    }
    pod["topologySpreadConstraints"] = [{"maxSkew": 1, "topologyKey": "kubernetes.io/hostname",
                                        "whenUnsatisfiable": "ScheduleAnyway", "labelSelector": deepcopy(spec["selector"])}]
    container["securityContext"] = {"allowPrivilegeEscalation": False, "capabilities": {"drop": ["ALL"]}}
    container["image"] = artifact["image"]
    container["resources"] = {
        "requests": {"cpu": f"{runtime['cpuRequestMillis']}m", "memory": f"{runtime['memoryRequestMiB']}Mi"},
        "limits": {"cpu": f"{runtime['cpuLimitMillis']}m", "memory": f"{runtime['memoryLimitMiB']}Mi"},
    }
    _env(container, "SERVER_SSL_ENABLED", value="false")
    _env(container, "SERVER_SHUTDOWN", value="graceful")
    _env(container, "SPRING_LIFECYCLE_TIMEOUTPERSHUTDOWNPHASE", value=f"{runtime['terminationSeconds'] - 5}s")
    resources = [deployment]
    identity_metadata = {field: metadata[field] for field in ("name", "namespace")}
    if runtime["replicas"] and runtime["minAvailable"]:
        resources.append({"apiVersion": "policy/v1", "kind": "PodDisruptionBudget", "metadata": identity_metadata,
                          "spec": {"minAvailable": runtime["minAvailable"], "selector": deepcopy(spec["selector"])}})
    if runtime["replicas"] and runtime["maxReplicas"] > runtime["replicas"]:
        resources.append({"apiVersion": "autoscaling/v2", "kind": "HorizontalPodAutoscaler", "metadata": identity_metadata,
                          "spec": {"scaleTargetRef": {"apiVersion": "apps/v1", "kind": "Deployment", "name": metadata["name"]},
                                   "minReplicas": runtime["replicas"], "maxReplicas": runtime["maxReplicas"],
                                   "metrics": [{"type": "Resource", "resource": {"name": "cpu", "target": {
                                       "type": "Utilization", "averageUtilization": 70,
                                   }}}]}})
    return resources


REQUIRED_NETWORK_KINDS = {
    "kubernetes-api", "dns", "registry", "ntp", "gateway-vip", "management", "postgresql", "redis",
    "redis-id-authority", "csi", "webhook", "model-provider", "remote-mcp",
}
REQUIRED_ACL_RULES = {
    "gateway-vip", "gateway-health-checks", "kubernetes-api", "platform-management", "postgresql", "redis",
    "redis-id-authority", "model-egress", "remote-mcp-egress",
}
HOST_EXAMPLE_EGRESS = {"10.40.0.53/32": "dns", "10.40.0.60/32": "registry", "10.40.0.123/32": "ntp"}
EXTERNAL_ACL_KINDS = {"postgresql": "postgresql", "redis": "redis", "redis-id-authority": "redis-id-authority",
                      "model-provider": "model-egress", "remote-mcp": "remote-mcp-egress"}
EXTERNAL_ADAPTERS = {"model-provider": "apps-prod/model-access-service", "remote-mcp": "apps-prod/mcp-access-service"}
CORE_DNS = {"k8s:io.kubernetes.pod.namespace": "kube-system", "k8s:k8s-app": "kube-dns",
            "k8s:io.cilium.k8s.policy.serviceaccount": "coredns"}


def _port(number):
    return type(number) is int and 1 <= number <= 65535


def _cidrs(values):
    if not isinstance(values, list) or not values or any(not isinstance(value, str) for value in values):
        raise ReleaseSetError("approved network requires explicit CIDRs")
    try:
        networks = [ipaddress.ip_network(value) for value in values]
    except ValueError as exc:
        raise ReleaseSetError("invalid CIDR in network evidence") from exc
    test_ranges = [ipaddress.ip_network(value) for value in (
        "192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24", "2001:db8::/32",
    )]
    if (len(set(networks)) != len(networks) or any(
            network.prefixlen == 0 or network.is_loopback or network.is_link_local or network.is_multicast
            or any(network.version == candidate.version and network.overlaps(candidate) for candidate in test_ranges)
            for network in networks)):
        raise ReleaseSetError("network evidence contains a wildcard, test or unsafe CIDR")
    return values


def _hosts(hosts):
    if (not isinstance(hosts, list) or not hosts or any(not _config_name(host) or "." not in host
            or host.endswith((".example", ".invalid", ".localhost", ".example.com", ".example.net", ".example.org"))
            or host in ("example.com", "example.net", "example.org") for host in hosts)
            or len(set(hosts)) != len(hosts)):
        raise ReleaseSetError("approved DNS hostnames must be exact and registered")
    return hosts


def _network_index(dependencies, rules):
    indexed = {}
    for record in dependencies:
        name, kind = record.get("name"), record.get("kind")
        if not isinstance(name, str) or not re.fullmatch(DNS_LABEL, name) or name in indexed:
            raise ReleaseSetError("network dependency names are invalid or repeated")
        if kind not in REQUIRED_NETWORK_KINDS | {"workload-service"}:
            raise ReleaseSetError(f"unsupported registered network dependency: {name}")
        indexed[name] = record
    if not REQUIRED_NETWORK_KINDS <= {record["kind"] for record in indexed.values()}:
        raise ReleaseSetError("registered network dependency kinds are incomplete")

    acls = {}
    for rule in rules:
        name = rule.get("name")
        if (not _identifier(name) or name in acls or not _port(rule.get("port"))
                or rule.get("protocol") not in ("TCP", "UDP")):
            raise ReleaseSetError("infrastructure ACL rule is invalid or repeated")
        if not all(_identifier(rule.get(field)) for field in ("owner", "constraintPoint", "evidenceReference")):
            raise ReleaseSetError(f"infrastructure ACL owner or evidence is missing: {name}")
        for field in ("originalSourceCIDRs", "visibleSourceCIDRs", "destinationCIDRs"):
            _cidrs(rule.get(field))
        acls[name] = rule
    if not REQUIRED_ACL_RULES <= acls.keys():
        raise ReleaseSetError("infrastructure ACL evidence is incomplete")
    return indexed, acls


def _one_dependency(network, kind):
    rows = [row for row in network.values() if row["kind"] == kind]
    if len(rows) != 1:
        raise ReleaseSetError(f"staging requires one explicit {kind} dependency")
    return rows[0]


def _match_acl(record, rules, port, rule, destination=None):
    acl = rules.get(record.get("aclRule"))
    if not acl or acl["name"] != rule or acl["port"] != port or acl["protocol"] != "TCP":
        raise ReleaseSetError(f"registered destination and infrastructure ACL disagree: {record['name']}")
    if destination:
        allowed = [ipaddress.ip_network(value) for value in acl["destinationCIDRs"]]
        for value in destination:
            network = ipaddress.ip_network(value)
            if not any(network.version == enclosing.version and network.subnet_of(enclosing) for enclosing in allowed):
                raise ReleaseSetError(f"destination is outside the approved infrastructure ACL: {record['name']}")
    return acl


def _ns_workload_selectors(entry):
    metadata = entry["deployment"]["metadata"]
    pod = entry["deployment"]["spec"]["template"]
    labels = {f"k8s:{key}": value for key, value in pod["metadata"]["labels"].items()
              if key in ("app.kubernetes.io/name", "stellar.io/security-domain", "release")}
    labels["k8s:io.cilium.k8s.policy.serviceaccount"] = pod["spec"]["serviceAccountName"]
    return metadata["namespace"], labels | {"k8s:io.kubernetes.pod.namespace": metadata["namespace"]}


def _policy(namespace, name, labels, direction, rules):
    local = {key: value for key, value in labels.items() if key != "k8s:io.kubernetes.pod.namespace"}
    return {"apiVersion": "cilium.io/v2", "kind": "CiliumNetworkPolicy", "metadata": {"namespace": namespace, "name": name},
            "spec": {"endpointSelector": {"matchLabels": local}, direction: rules}}


def _to_port(port, protocol="TCP"):
    return [{"ports": [{"port": str(port), "protocol": protocol}]}]


def _source_workloads(dep, bindings):
    statements = dep.get("workloads")
    if (not isinstance(statements, list) or not statements or any(not isinstance(item, str) or item not in bindings
            for item in statements) or len(set(statements)) != len(statements)):
        raise ReleaseSetError(f"network dependency must name exact approved workloads: {dep['name']}")
    return statements



def _redis_endpoints(dep):
    values = dep.get("tlsEndpoints")
    if (not isinstance(values, list) or not 1 <= len(values) <= 16
            or any(not isinstance(value, str) for value in values) or len(set(values)) != len(values)):
        raise ReleaseSetError("Redis ID authority requires explicit TLS endpoints")
    names = set(_hosts(dep["dnsNames"])) if "dnsNames" in dep else set()
    cidrs = [ipaddress.ip_network(cidr) for cidr in _cidrs(dep.get("cidrs"))]
    for value in values:
        try:
            parsed = urlsplit(value)
            host = parsed.hostname
            canonical = f"[{host}]" if host and ":" in host else host
            valid = (host and value == f"rediss://{canonical}:{parsed.port}" and parsed.port == dep.get("port")
                     and _port(parsed.port) and parsed.username is None and parsed.password is None
                     and not parsed.path and not parsed.query and not parsed.fragment)
        except ValueError:
            valid = False
        if not valid:
            raise ReleaseSetError("Redis ID authority endpoint requires the registered rediss address and port")
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            if host not in names:
                raise ReleaseSetError("Redis ID authority DNS name is not approved")
        else:
            if not any(address.version == cidr.version and address in cidr for cidr in cidrs):
                raise ReleaseSetError("Redis ID authority IP is outside its approved ACL")
    return values


def _external_links(dep, acl, bindings):
    name, kind, port = dep["name"], dep["kind"], dep.get("port")
    if not _port(port):
        raise ReleaseSetError(f"approved destination requires a fixed port: {name}")
    sources = _source_workloads(dep, bindings)
    hosts = _hosts(dep["dnsNames"]) if "dnsNames" in dep else []
    if kind in EXTERNAL_ADAPTERS:
        if port != 443 or sources != [EXTERNAL_ADAPTERS[kind]] or not hosts:
            raise ReleaseSetError(f"external protocol egress must belong to its adapter on port 443: {name}")
        _match_acl(dep, acl, port, EXTERNAL_ACL_KINDS[kind])
        peers = {"toFQDNs": [{"matchName": host} for host in hosts]}
    else:
        cidrs = _cidrs(dep.get("cidrs"))
        _match_acl(dep, acl, port, EXTERNAL_ACL_KINDS[kind], cidrs)
        peers = {"toCIDR": cidrs}
    rules = []
    if hosts:
        dns = _to_port(53, "ANY")
        dns[0]["rules"] = {"dns": [{"matchName": host} for host in hosts]}
        rules.append({"toEndpoints": [{"matchLabels": CORE_DNS}], "toPorts": dns})
    rules.append(peers | {"toPorts": _to_port(port)})
    result = []
    for key in sources:
        namespace, labels = _ns_workload_selectors(bindings[key])
        result.append(_policy(namespace, f"dep-{name}-{key.split('/')[-1]}", labels, "egress", rules))
    return result


def _service_targets(service, bindings):
    selector = service["spec"].get("selector")
    if not selector:
        return []
    namespace = service["metadata"]["namespace"]
    return [key for key, entry in bindings.items() if entry["identity"]["namespace"] == namespace
            and selector.items() <= entry["deployment"]["spec"]["template"]["metadata"]["labels"].items()]


def _set_mesh_weights(platform, services, bindings, runtimes):
    for route in platform:
        if route["kind"] not in ("HTTPRoute", "GRPCRoute"):
            continue
        namespace = route["metadata"]["namespace"]
        for rule in route["spec"]["rules"]:
            active = []
            for backend in rule["backendRefs"]:
                name = backend["name"]
                service = services.get(f"{namespace}/{name}")
                if not service or backend.get("namespace", namespace) != namespace:
                    raise ReleaseSetError("mesh route backend differs from the registered workload Service")
                targets = _service_targets(service, bindings)
                if not targets:
                    raise ReleaseSetError("mesh route backend has no registered workload")
                if any(runtimes[key]["replicas"] for key in targets) and backend.get("weight", 1):
                    active.append(backend)
                else:
                    backend["weight"] = 0
            if len(active) == 1:
                active[0]["weight"] = 100


def _internal_links(dep, bindings, services):
    name, port, target = dep["name"], dep.get("port"), dep.get("target")
    sources = _source_workloads(dep, bindings)
    service = services.get(target) if isinstance(target, str) else None
    if not service or service["spec"].get("type", "ClusterIP") != "ClusterIP" or not _port(port):
        raise ReleaseSetError(f"internal link requires the registered ClusterIP Service: {name}")
    ports = [row for row in service["spec"]["ports"] if row["port"] == port]
    if len(ports) != 1 or ports[0].get("targetPort") in (9090, 19099):
        raise ReleaseSetError(f"internal link cannot target the management or fallback listener: {name}")
    target_port = ports[0].get("targetPort", port)
    selector = service["spec"].get("selector")
    if not _port(target_port) or not selector:
        raise ReleaseSetError(f"internal link requires a fixed workload target port and identity: {name}")
    targets = [bindings[key] for key in _service_targets(service, bindings)]
    if not targets or any(target_port not in entry["identity"]["ports"].values() for entry in targets):
        raise ReleaseSetError(f"registered Service target has no matching workload: {name}")
    from_endpoints, to_endpoints = [], []
    for entry in targets:
        _, labels = _ns_workload_selectors(entry)
        to_endpoints.append({"matchLabels": labels})
    result = []
    for key in sources:
        ns, labels = _ns_workload_selectors(bindings[key])
        from_endpoints.append({"matchLabels": labels})
        result.append(_policy(ns, f"link-{name}-{key.split('/')[-1]}", labels, "egress",
                              [{"toEndpoints": to_endpoints, "toPorts": _to_port(target_port)}]))
    for entry in targets:
        ns, labels = _ns_workload_selectors(entry)
        result.append(_policy(ns, f"link-{name}-in-{entry['identity']['deployment']}", labels, "ingress",
                              [{"fromEndpoints": from_endpoints, "toPorts": _to_port(target_port)}]))
    return result


def _replace_cluster_label(value, cluster_id):
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "stellar.io/cluster-id" and item == "stellar-prod":
                value[key] = cluster_id
            else:
                _replace_cluster_label(item, cluster_id)
    elif isinstance(value, list):
        for item in value:
            _replace_cluster_label(item, cluster_id)


def _approved_host_rules(spec, network, acl):
    for direction, peer in (("ingress", "fromCIDR"), ("egress", "toCIDR")):
        if direction not in spec:
            continue
        resolved = []
        for rule in spec[direction]:
            addresses = rule.get(peer, [])
            if addresses == ["10.50.0.0/24"]:
                port, = [int(item["port"]) for group in rule["toPorts"] for item in group["ports"]]
                kind = {22: "node-management", 6443: "kubernetes-api", 9090: "platform-management"}[port]
                approved = acl.get(kind)
                if not approved and port == 22:
                    continue
                if not approved or approved["protocol"] != "TCP" or approved["port"] != port:
                    raise ReleaseSetError(f"host management ACL does not match {kind}")
                rule[peer] = approved["visibleSourceCIDRs"]
            elif len(addresses) == 1 and addresses[0] in HOST_EXAMPLE_EGRESS:
                kind = HOST_EXAMPLE_EGRESS[addresses[0]]
                rule[peer] = _cidrs(_one_dependency(network, kind).get("cidrs"))
            resolved.append(rule)
        spec[direction] = resolved


def _configure_gateway(gateway, dep, acl):
    try:
        address = ipaddress.ip_address(dep.get("ip"))
    except ValueError as exc:
        raise ReleaseSetError("staging Gateway requires a registered VIP") from exc
    address_prefix = f"{address}/{address.max_prefixlen}"
    _cidrs([address_prefix])
    _match_acl(dep, acl, 443, "gateway-vip", [address_prefix])
    spec = gateway["spec"]
    listener, = spec["listeners"]
    refs = listener["tls"]["certificateRefs"]
    reference, = refs
    hostname, = _hosts([dep.get("hostname")])
    if (spec.get("gatewayClassName") != "cilium" or listener.get("port") != 443 or not _config_name(dep.get("tlsSecret"))
            or listener.get("protocol") != "HTTPS" or reference.get("kind") != "Secret"):
        raise ReleaseSetError("staging HTTPS gateway differs from the approved edge contract")
    listener["hostname"] = hostname
    reference["name"] = dep["tlsSecret"]
    spec["addresses"] = [{"type": "IPAddress", "value": str(address)}]



def _bind_gateway_admission(documents, gateway):
    gateway_spec = gateway["spec"]
    listener, = gateway_spec["listeners"]
    address, = gateway_spec["addresses"]
    certificate, = listener["tls"]["certificateRefs"]
    names = {"stellar-managed-gateway", "stellar-north-http-route"}
    policies = {obj["metadata"]["name"]: obj for obj in documents
                if obj["kind"] == "ValidatingAdmissionPolicy" and obj["metadata"]["name"] in names}
    if policies.keys() != names:
        raise ReleaseSetError("staging Gateway requires both publication admission policies")
    for name, policy in policies.items():
        validations = policy["spec"]["validations"]
        matches = [validation for validation in validations if "'public.apps.example.com'" in validation["expression"]]
        if len(matches) != 1:
            raise ReleaseSetError(f"publication admission is missing its registered host anchor: {name}")
        match, = matches
        match["expression"] = match["expression"].replace("'public.apps.example.com'", f"'{listener['hostname']}'")
        if name == "stellar-managed-gateway":
            anchor = "object.spec.gatewayClassName == 'cilium' &&"
            expression = match["expression"]
            if expression.count(anchor) != 1 or expression.count("c.name == 'public-apps-tls'") != 1:
                raise ReleaseSetError("Gateway admission is missing its registered listener anchors")
            vip_check = ("has(object.spec.addresses) && size(object.spec.addresses) == 1 && "
                         "object.spec.addresses.all(a, a.type == 'IPAddress' && "
                         f"a.value == '{address['value']}') &&")
            match["expression"] = expression.replace(anchor, f"{anchor} {vip_check}").replace(
                "c.name == 'public-apps-tls'", f"c.name == '{certificate['name']}'"
            )


def _kustomize(root):
    try:
        # `kustomize` is a client-side transform. No kubeconfig or service client participates.
        result = subprocess.run(["kubectl", "kustomize", str(root)], capture_output=True, timeout=45, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ReleaseSetError("offline Kustomize could not run") from exc
    if result.returncode:
        raise ReleaseSetError(f"offline Kustomize rejected {root.name}")
    return load_yaml(result.stdout)


def _platform_resources(root, cluster_id, network, acl):
    documents = read_manifests(root / "base/network/namespaces.yaml")
    for name in ("network", "gateway", "mesh"):
        documents.extend(_kustomize(root / "base" / name))
    for name in ("admission", "rbac"):
        documents.extend(read_manifests(root / "base" / name))
    staged = []
    gateways = []
    for obj in documents:
        kind = obj["kind"]
        if kind == "List":
            if obj.get("items"):
                raise ReleaseSetError("unbound base platform dependency resources")
            continue
        name = obj["metadata"]["name"]
        if kind in ("CiliumNetworkPolicy", "CiliumClusterwideNetworkPolicy"):
            if name in ("model-access-service-external", "mcp-access-service-external"):
                continue
            _replace_cluster_label(obj, cluster_id)
            for spec in [obj.get("spec", {}), *obj.get("specs", [])]:
                _approved_host_rules(spec, network, acl)
        if kind == "Gateway":
            gateways.append(obj)
        if kind == "HTTPRoute" and any(parent.get("kind", "Gateway") == "Gateway"
                                       for parent in obj["spec"].get("parentRefs", [])):
            raise ReleaseSetError("northbound URLs must be published by Yuheng")
        if kind in ("Ingress", "Secret"):
            raise ReleaseSetError("base contains a prohibited edge or credential resource")
        staged.append(obj)
    if len(gateways) != 1:
        raise ReleaseSetError("staging requires one Cilium edge Gateway")
    _configure_gateway(gateways[0], _one_dependency(network, "gateway-vip"), acl)
    _bind_gateway_admission(staged, gateways[0])
    return staged


def assemble_release(root, release):
    """Assemble a registered release into role-bound Kubernetes and Cilium resources."""
    installed_lock = _read_object(root / "versions.lock.json")[1]
    if release["platformSha256"] != installed_lock:
        raise ReleaseSetError("platform version lock differs from the staging release")
    registry = release["clusterData"]
    cluster_id = registry.get("id")
    if not _identifier(cluster_id) or re.search(r"(?:^|[._-])(?:prod|production)(?:$|[._-])", cluster_id, re.I):
        raise ReleaseSetError("staging cluster ID is missing or reserved")
    cluster = {"id": cluster_id, "apiServer": release["cluster"].api_server, "apiAudience": registry.get("apiAudience")}
    base = _kustomize(root / "base/workloads")
    bindings = validate_workload_bindings(base, release["workloads"], release["bindings"], cluster_id)
    network, acls = _network_index(release["dependencies"], release["aclRules"])
    registry_hosts = set(_hosts(_one_dependency(network, "registry").get("dnsNames")))
    if any(entry["artifact"]["image"].split("/", 1)[0].split(":", 1)[0] not in registry_hosts
           for entry in bindings.values()):
        raise ReleaseSetError("workload image is outside the registered registry")
    runtimes = {key: _runtime(key, entry["artifact"]) for key, entry in bindings.items()}
    capacities = {key: (rows["replicas"], rows["maxReplicas"], rows["maxSurge"])
                  for key, rows in runtimes.items() if bindings[key]["deployment"]["metadata"]["annotations"]
                  .get("stellar.io/id-lease") == "required"}
    authorities = {name for name, dep in network.items() if dep["kind"] == "redis-id-authority"}
    pools = validate_id_pools(release["idPools"], capacities, authorities)
    authority_nodes = {name: _redis_endpoints(network[name]) for name in authorities}
    for authority in authorities:
        assignees = {key for key, pool in pools.items() if pool["authority"] == authority}
        if set(_source_workloads(network[authority], bindings)) != assignees:
            raise ReleaseSetError(f"Redis ID authority network identities differ from the pool bindings: {authority}")

    platform = _platform_resources(root, cluster_id, network, acls)
    workloads = [obj for obj in base if obj["kind"] != "Deployment"]
    services = {f"{item['metadata']['namespace']}/{item['metadata']['name']}": item for item in platform + workloads
                if item["kind"] == "Service"}
    _set_mesh_weights(platform, services, bindings, runtimes)
    config_clients = {key for key, entry in bindings.items()
                      if "stellar.io/config-delivery" in entry["deployment"]["metadata"]["annotations"]}
    for target in ("platform-system/tianshu-config", "permission-prod/tianquan-shoubing-token"):
        sources = {key for dep in network.values() if dep["kind"] == "workload-service" and dep.get("target") == target
                   for key in _source_workloads(dep, bindings)}
        if not config_clients <= sources:
            raise ReleaseSetError("Tianshu config delivery requires both the service and OAuth token links")
    for key, entry in bindings.items():
        _validate_config_artifacts(root, key, entry)
        workloads.extend(_workload_resources(key, entry, cluster, runtimes[key], pools.get(key), authority_nodes))
    for dep in network.values():
        if dep["kind"] in EXTERNAL_ACL_KINDS:
            platform.extend(_external_links(dep, acls, bindings))
        elif dep["kind"] == "workload-service":
            platform.extend(_internal_links(dep, bindings, services))
    return platform, workloads


def render_release(root):
    staging = root / "environments/staging"
    release = load_release_inputs(staging)
    platform, workloads = assemble_release(root, release)
    with tempfile.TemporaryDirectory(prefix="stellar-offline-release-") as directory:
        candidate = Path(directory)
        for name, manifests in (("platform.yaml", platform), ("workloads.yaml", workloads)):
            (candidate / name).write_text(yaml.safe_dump_all(manifests, sort_keys=False), encoding="utf-8")
        composition = (staging / "kustomization.yaml").read_bytes()
        if load_yaml(composition) != [{"apiVersion": "kustomize.config.k8s.io/v1beta1", "kind": "Kustomization",
                                      "resources": ["platform.yaml", "workloads.yaml"]}]:
            raise ReleaseSetError("release-set Kustomize composition must use the two validated local resource files")
        (candidate / "kustomization.yaml").write_bytes(composition)
        documents = _kustomize(candidate)
    count = validate_objects(documents, read_schemas(root / "schemas"))
    canonical = lambda items: sorted(json.dumps(item, sort_keys=True) for item in items)
    if canonical(documents) != canonical(platform + workloads):
        raise ReleaseSetError("release-set Kustomize composition changes the approved resource inventory")
    output = root / ".private/rendered/staging"
    if output.resolve() != output:
        raise ReleaseSetError("release output must remain inside the private staging directory")
    output.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=output, prefix=".release-", delete=False) as candidate:
        temporary = Path(candidate.name)
        try:
            yaml.safe_dump_all(documents, candidate, sort_keys=False)
            candidate.flush()
            os.fsync(candidate.fileno())
            os.replace(temporary, output / "bundle.yaml")
        finally:
            temporary.unlink(missing_ok=True)
    print(f"Stored validated staging release set ({count} objects) in .private/rendered/staging/bundle.yaml")


def main():
    try:
        render_release(Path.cwd().resolve())
    except ValueError as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 1
    except OSError:
        print("BLOCKED: registered staging release inputs or private output are unavailable", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
