"""Verify an explicitly registered staging target before cluster operations."""

import argparse
import base64
import binascii
import hashlib
import json
import re
import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit


DEFAULT_REGISTRY = Path(__file__).resolve().parents[2] / "environments/staging/cluster.json"
CONTEXT_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/@-]{0,127}")
RESERVED_CONTEXT = re.compile(r"(?:^|[._:/@-])(?:default|prod|production)(?:$|[._:/@-])", re.I)
NODE_NAME = re.compile(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?")


class GuardError(ValueError):
    """The configured target has not supplied sufficient identity evidence."""


@dataclass(frozen=True)
class StagingIdentity:
    context: str
    api_server: str
    ca_sha256: str
    kube_system_uid: str
    nodes: tuple[tuple[str, str], ...]


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise GuardError("JSON contains duplicate keys")
        result[key] = value
    return result


def _parse_object(text):
    try:
        value = json.loads(text, object_pairs_hook=_unique_object)
    except (json.JSONDecodeError, ValueError) as exc:
        raise GuardError("invalid JSON identity response") from exc
    if not isinstance(value, dict):
        raise GuardError("expected a JSON identity object")
    return value


def _canonical_uid(value):
    try:
        identity = uuid.UUID(value)
    except (AttributeError, TypeError, ValueError) as exc:
        raise GuardError("invalid Kubernetes UID") from exc
    if not identity.int or str(identity) != value:
        raise GuardError("invalid Kubernetes UID")
    return value


def _check_api_server(value):
    if not isinstance(value, str) or not value or any(c.isspace() for c in value):
        raise GuardError("invalid registered API address")
    try:
        url = urlsplit(value)
        url.port
    except ValueError as exc:
        raise GuardError("invalid registered API address") from exc
    if (url.scheme != "https" or not url.hostname or url.username is not None
            or url.query or url.fragment or url.path not in ("", "/")):
        raise GuardError("registered API address must use verified HTTPS")


def load_registration(path=DEFAULT_REGISTRY):
    try:
        data = _parse_object(Path(path).read_text(encoding="utf-8"))
    except OSError as exc:
        raise GuardError("staging inventory is unavailable") from exc
    if data.get("environment") != "staging" or data.get("status") not in ("registered", "unregistered"):
        raise GuardError("staging inventory has an invalid environment or state")
    if data["status"] == "unregistered":
        if data.get("nodes") != {} or any(data.get(field) is not None for field in (
            "context", "apiServer", "caSha256", "kubeSystemUid"
        )):
            raise GuardError("unregistered inventory contains partial identity")
        return None
    context = data.get("context")
    if not isinstance(context, str) or not CONTEXT_PATTERN.fullmatch(context) or RESERVED_CONTEXT.search(context):
        raise GuardError("registered context is absent or reserved")
    api_server = data.get("apiServer")
    _check_api_server(api_server)
    ca_sha256 = data.get("caSha256")
    if not isinstance(ca_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", ca_sha256) or not int(ca_sha256, 16):
        raise GuardError("invalid registered CA fingerprint")
    namespace = _canonical_uid(data.get("kubeSystemUid"))
    nodes = data.get("nodes")
    if not isinstance(nodes, dict) or not nodes:
        raise GuardError("a complete node name and UID inventory is required")
    for name, node_uid in nodes.items():
        if not NODE_NAME.fullmatch(name):
            raise GuardError("invalid registered node name")
        _canonical_uid(node_uid)
    if len(set(nodes.values())) != len(nodes):
        raise GuardError("registered node UIDs must be distinct")
    return StagingIdentity(context, api_server, ca_sha256, namespace, tuple(sorted(nodes.items())))


def _kubectl(context, arguments, run):
    try:
        result = run(
            ["kubectl", "--context", context, *arguments],
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise GuardError("kubectl identity discovery failed") from exc
    if result.returncode:
        raise GuardError("kubectl identity discovery failed")
    return _parse_object(result.stdout)


def _verify_tls(identity, cluster):
    if (cluster.get("server") != identity.api_server
            or cluster.get("insecure-skip-tls-verify") or cluster.get("proxy-url")
            or cluster.get("tls-server-name")):
        raise GuardError("kubeconfig endpoint or TLS options differ from the registered target")
    try:
        ca = base64.b64decode(cluster.get("certificate-authority-data", ""), validate=True)
    except (binascii.Error, TypeError, ValueError) as exc:
        raise GuardError("kubeconfig CA data is invalid") from exc
    if not ca or hashlib.sha256(ca).hexdigest() != identity.ca_sha256:
        raise GuardError("kubeconfig CA fingerprint differs from the registered target")


def verify(context, registry=DEFAULT_REGISTRY, *, run=subprocess.run):
    if not context:
        raise GuardError("an explicit staging context is required")
    identity = load_registration(registry)
    if identity is None or identity.context != context:
        raise GuardError("the requested context is not the registered staging target")
    cluster = _kubectl(context, [
        "config", "view", "--minify", "--flatten", "--raw",
        "-o", "jsonpath={.clusters[0].cluster}",
    ], run)
    _verify_tls(identity, cluster)
    namespace = _kubectl(context, ["get", "namespace", "kube-system", "-o", "json"], run)
    metadata = namespace.get("metadata")
    if (not isinstance(metadata, dict) or metadata.get("name") != "kube-system"
            or metadata.get("uid") != identity.kube_system_uid):
        raise GuardError("kube-system UID differs from the registered target")
    nodes = _kubectl(context, ["get", "nodes", "-o", "json"], run)
    try:
        discovered = [(item["metadata"]["name"], item["metadata"]["uid"]) for item in nodes["items"]]
    except (KeyError, TypeError) as exc:
        raise GuardError("node identity response is incomplete") from exc
    if any(not isinstance(key, str) or not isinstance(value, str) for key, value in discovered):
        raise GuardError("node identity response is invalid")
    if tuple(sorted(discovered)) != identity.nodes:
        raise GuardError("node identity set differs from the registered target")
    return identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", default=DEFAULT_REGISTRY, type=Path)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--context")
    target.add_argument("--validate-registry", action="store_true")
    args = parser.parse_args()
    try:
        if args.validate_registry:
            state = "registered" if load_registration(args.registry) else "unregistered"
            print(f"Staging registration schema verified ({state})")
        else:
            verify(args.context, args.registry)
            print("Staging context and node identities verified")
    except GuardError as exc:
        parser.exit(1, f"BLOCKED: {exc}\n")


if __name__ == "__main__":
    main()
