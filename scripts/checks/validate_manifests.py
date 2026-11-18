"""Check YAML documents against the locally frozen Kubernetes and CRD schemas."""

import argparse
import json
import re
from pathlib import Path

import yaml
from jsonschema import Draft7Validator


DEFAULT_SCHEMA_DIR = Path(__file__).resolve().parents[2] / "schemas"


class UniqueLoader(yaml.SafeLoader):
    """Reject ignored shadow fields in configuration documents."""


def _construct_mapping(loader, node, deep=False):
    loader.flatten_mapping(node)
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in result:
            raise ValueError(f"duplicate YAML key: {key}")
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping)


def load_yaml(data):
    try:
        documents = list(yaml.load_all(data, Loader=UniqueLoader))
    except (yaml.YAMLError, TypeError) as exc:
        raise ValueError("invalid structured YAML") from exc
    if any(doc is not None and not isinstance(doc, dict) for doc in documents):
        raise ValueError("YAML document is not a mapping")
    return [doc for doc in documents if doc is not None]


def _strict_schema(shape, *, native=False, close_objects=True):
    if not isinstance(shape, dict):
        return shape
    if shape.get("format") == "int-or-string":
        return {"anyOf": [{"type": "string"}, {"type": "integer"}]}
    result = dict(shape)
    for key in ("properties", "definitions", "patternProperties"):
        if key in result:
            result[key] = {
                name: _strict_schema(value, native=native, close_objects=close_objects)
                for name, value in result[key].items()
            }
    if native and "properties" in shape:
        required = set(shape.get("required", []))
        for name in shape["properties"]:
            # Native Go structs accept explicit null for optional fields.
            if name not in required:
                result["properties"][name] = {
                    "anyOf": [result["properties"][name], {"type": "null"}]
                }
    for key in ("allOf", "anyOf", "oneOf"):
        if key in result:
            # Kubernetes CRDs declare the full field set beside conditional subschemas.
            # These branches test selected fields of the same object.
            complete_branch = close_objects and "properties" not in shape
            result[key] = [_strict_schema(value, native=native, close_objects=complete_branch)
                           for value in result[key]]
    for key in ("items", "additionalProperties"):
        if key in result:
            result[key] = _strict_schema(result[key], native=native, close_objects=close_objects)
    if "not" in result:
        result["not"] = _strict_schema(result["not"], native=native, close_objects=False)
    if (close_objects and "properties" in shape and "additionalProperties" not in shape
            and not shape.get("x-kubernetes-preserve-unknown-fields")):
        result["additionalProperties"] = False
    if result.pop("nullable", False):
        return {"anyOf": [result, {"type": "null"}]}
    return result


def read_schemas(schema_dir=DEFAULT_SCHEMA_DIR):
    validators = {}
    for path in sorted(Path(schema_dir).glob("upstream-*.json")):
        bundle = json.loads(path.read_text(encoding="utf-8"))
        definitions = {name: _strict_schema(shape, native=True)
                       for name, shape in bundle.get("definitions", {}).items()}
        quantity = "io.k8s.apimachinery.pkg.api.resource.Quantity"
        if quantity in definitions:
            # The native Quantity parser accepts quoted and numeric JSON representations.
            definitions[quantity] = {"anyOf": [{"type": "string"}, {"type": "number"}]}
        for key, shape in bundle["schemas"].items():
            if key in validators:
                raise ValueError(f"duplicate frozen schema: {key}")
            schema = _strict_schema(shape, native=bool(definitions))
            if definitions:
                schema["definitions"] = definitions
            validators[key] = Draft7Validator(schema)
    if not validators:
        raise ValueError("no frozen schemas found")
    return validators


def validate_objects(objects, validators):
    keys = set()
    count = 0
    for item in objects:
        version, kind = item.get("apiVersion"), item.get("kind")
        if not isinstance(version, str) or not isinstance(kind, str):
            raise ValueError("manifest is missing apiVersion or kind")
        metadata = item.get("metadata", {})
        if not isinstance(metadata, dict):
            raise ValueError("invalid manifest metadata")
        name, namespace = metadata.get("name"), metadata.get("namespace", "")
        if not isinstance(name, str) or not name or not isinstance(namespace, str):
            raise ValueError("manifest requires a fixed Kubernetes name and valid namespace")
        key = (version, kind, namespace, name)
        if key in keys:
            raise ValueError(f"duplicate manifest identity for {kind}/{name}")
        keys.add(key)
        validator = validators.get(f"{version}/{kind}")
        if validator is None:
            raise ValueError(f"unlocked manifest kind: {version}/{kind}")
        error = next(validator.iter_errors(item), None)
        if error is not None:
            # Do not print full validator values. A private Helm render may contain Secrets.
            field = "/".join(str(seg) for seg in error.absolute_path) or "document"
            raise ValueError(f"{kind}/{name}: {field} violates {error.validator}")
        count += 1
    if not count:
        raise ValueError("no manifest objects found")
    return count


def read_manifests(path):
    files = sorted(path.rglob("*")) if path.is_dir() else [path]
    return [
        doc
        for file in files if file.is_file() and file.suffix in (".yaml", ".yml")
        for doc in load_yaml(file.read_bytes())
    ]


def validate_cilium_render(documents, lock):
    classes = [doc for doc in documents if doc["kind"] == "GatewayClass"]
    if (len(classes) != 1 or classes[0]["metadata"]["name"] != "cilium"
            or classes[0]["spec"]["controllerName"] != "io.cilium/gateway-controller"):
        raise ValueError("render must contain the single supported Cilium GatewayClass")
    configs = [doc for doc in documents if doc["kind"] == "ConfigMap"
               and doc["metadata"]["name"] == "cilium-config"]
    if len(configs) != 1:
        raise ValueError("render must contain one Cilium datapath ConfigMap")
    expected = {
        "kube-proxy-replacement": "true", "enable-l7-proxy": "true",
        "enable-gateway-api": "true", "enable-envoy-config": "true",
        "enable-gateway-api-proxy-protocol": "false", "enable-wireguard": "true",
        "enable-host-firewall": "true", "http-retry-count": "0", "allow-localhost": "policy",
    }
    for name, value in expected.items():
        if configs[0]["data"].get(name) != value:
            raise ValueError(f"effective Cilium setting differs from approved profile: {name}")
    if any(doc["kind"] == "Ingress" for doc in documents):
        raise ValueError("Cilium bundle must not create Ingress")
    images = {
        c["image"]
        for doc in documents if doc["kind"] in ("Deployment", "DaemonSet")
        for section in ("containers", "initContainers")
        for c in doc["spec"]["template"]["spec"].get(section, [])
    }
    if images != set(lock["images"].values()):
        raise ValueError("rendered image digests differ from the version lock")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--schemas", type=Path, default=DEFAULT_SCHEMA_DIR)
    parser.add_argument("--cilium-lock", type=Path)
    args = parser.parse_args()
    try:
        objects = read_manifests(args.manifest)
        count = validate_objects(objects, read_schemas(args.schemas))
        if args.cilium_lock:
            validate_cilium_render(objects, json.loads(args.cilium_lock.read_text()))
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(1, f"BLOCKED: {exc}\n")
    print(f"Offline schema validation passed for {count} manifest object(s)")


if __name__ == "__main__":
    main()
