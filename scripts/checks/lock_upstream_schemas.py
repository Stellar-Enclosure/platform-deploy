"""Extract deterministic schema bundles from the pinned local Kubernetes/CRD files."""

import argparse
import hashlib
import json
from pathlib import Path

from validate_manifests import load_yaml


KUBE_KINDS = {
    "ClusterRole", "ClusterRoleBinding", "ConfigMap", "CronJob", "CustomResourceDefinition",
    "DaemonSet", "Deployment", "EndpointSlice", "HorizontalPodAutoscaler", "Job",
    "Lease", "Namespace", "NetworkPolicy", "Node", "PersistentVolumeClaim", "Pod",
    "PodDisruptionBudget", "Role", "RoleBinding", "Secret", "Service", "ServiceAccount",
    "StatefulSet", "ValidatingAdmissionPolicy", "ValidatingAdmissionPolicyBinding",
    "ValidatingWebhookConfiguration",
}


def _artifact(lock, name, cache):
    item = lock["artifacts"][name]
    filename = item["filename"]
    if not filename or Path(filename).name != filename or filename in (".", ".."):
        raise ValueError(f"invalid filename for {name}")
    data = (cache / filename).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != item["sha256"]:
        raise ValueError(f"digest mismatch for {name}")
    return data, digest


def _references(node):
    if isinstance(node, dict):
        if isinstance(node.get("$ref"), str):
            prefix = "#/definitions/"
            ref = node["$ref"]
            if not ref.startswith(prefix):
                raise ValueError("unexpected non-local Kubernetes schema ref")
            yield ref.removeprefix(prefix)
        for value in node.values():
            yield from _references(value)
    elif isinstance(node, list):
        for value in node:
            yield from _references(value)


def _native_bundle(data):
    definitions = json.loads(data)["definitions"]
    schemas = {}
    pending = set()
    for definition, shape in definitions.items():
        for gvk in shape.get("x-kubernetes-group-version-kind", []):
            if gvk["kind"] not in KUBE_KINDS or gvk["version"] not in ("v1", "v2"):
                continue
            version = f"{gvk['group']}/{gvk['version']}" if gvk["group"] else gvk["version"]
            key = f"{version}/{gvk['kind']}"
            if key in schemas:
                raise ValueError(f"duplicate Kubernetes GVK: {key}")
            schemas[key] = {"$ref": f"#/definitions/{definition}"}
            pending.add(definition)
    closure = {}
    while pending:
        name = pending.pop()
        if name not in closure:
            closure[name] = definitions[name]
            pending.update(set(_references(closure[name])) - closure.keys())
    return {"schemas": schemas, "definitions": closure}


def _crd_bundle(artifacts):
    schemas = {}
    for body in artifacts:
        for item in load_yaml(body):
            kind = item.get("kind")
            if kind in ("ValidatingAdmissionPolicy", "ValidatingAdmissionPolicyBinding"):
                continue  # Standard installation includes upstream admission objects.
            if kind != "CustomResourceDefinition":
                raise ValueError("unexpected object in an upstream CRD bundle")
            spec = item["spec"]
            for version in spec["versions"]:
                if version["served"]:
                    key = f"{spec['group']}/{version['name']}/{spec['names']['kind']}"
                    if key in schemas:
                        raise ValueError(f"duplicate served CRD schema: {key}")
                    schemas[key] = version["schema"]["openAPIV3Schema"]
    return {"schemas": schemas}


def build(lock, cache):
    versions = lock["versions"]
    native, native_sha = _artifact(lock, "kubernetesOpenApi", cache)
    gateway, gateway_sha = _artifact(lock, "gatewayApiStandard", cache)
    cilium = {
        name: _artifact(lock, name, cache)
        for name in lock["artifacts"] if name.startswith("ciliumCrd")
    }
    if not cilium:
        raise ValueError("no pinned Cilium CRDs")
    return {
        f"upstream-kubernetes-{versions['kubernetes']}.json": {
            "sources": {"kubernetesOpenApi": native_sha}, **_native_bundle(native)
        },
        f"upstream-gateway-api-{versions['gatewayApi']}.json": {
            "sources": {"gatewayApiStandard": gateway_sha}, **_crd_bundle([gateway])
        },
        f"upstream-cilium-{versions['cilium']}.json": {
            "sources": {name: sha for name, (_, sha) in cilium.items()},
            **_crd_bundle([body for body, _ in cilium.values()]),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lock", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--artifact-dir", type=Path, default=Path(".private/artifacts"))
    parser.add_argument("--offline", required=True, action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        sources = build(json.loads(args.lock.read_text()), args.artifact_dir)
        if not args.check:
            args.output.mkdir(parents=True, exist_ok=True)
        for filename, data in sources.items():
            path = args.output / filename
            # Stable compact output is generated data and includes the source hashes.
            content = json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n"
            if args.check:
                if path.read_text(encoding="utf-8") != content:
                    raise ValueError(f"schema drift: {filename}")
            else:
                path.write_text(content, encoding="utf-8")
    except (OSError, KeyError, ValueError) as exc:
        parser.exit(1, f"BLOCKED: {exc}\n")
    print(f"Verified versioned schema bundles: {len(sources)}")


if __name__ == "__main__":
    main()
