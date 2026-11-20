"""Check SI-only packaging and bind reviewed promotion to the locked staging images."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from zipfile import BadZipFile, ZipFile


GROUP = "top.egon"
ARTIFACT = "stellar-enclosure-component-rpc-tianshu-adapter"
VERSION = "0.0.1"
COORDINATE = f"{GROUP}:{ARTIFACT}:{VERSION}"
ADAPTER_PATH = Path(".private/inputs/staging/si-promotion/adapter.jar")
ADAPTER_NAMESPACE = "top/egon/cola/component/rpc/tianshu"
ADAPTER_AUTO_CONFIGURATION = "top.egon.cola.component.rpc.tianshu.autoconfigure.DdcRpcAutoConfiguration"
ADAPTER_IMPORTS = "META-INF/spring/org.springframework.boot.autoconfigure.AutoConfiguration.imports"
ADAPTER_PROPERTIES = f"META-INF/maven/{GROUP}/{ARTIFACT}/pom.properties"
ADAPTER_PROTO = "tianshu_si_resource.proto"
ADAPTER_CLASSES = {
    f"{ADAPTER_NAMESPACE}/autoconfigure/DdcRpcAutoConfiguration.class",
    f"{ADAPTER_NAMESPACE}/client/si/DdcSiCatalogRpcClient.class",
    f"{ADAPTER_NAMESPACE}/contract/proto/v1/DdcSiResourceGrpcServiceGrpc.class",
    f"{ADAPTER_NAMESPACE}/contract/proto/v1/SiExecutionBundleProto.class",
}
SI_METHODS = {"ListSiCatalog", "ResolveSiResource", "SemanticSearchSiResources", "RegisterManagedSiResource"}
RETIRED_TYPES = (
    "DdcAiResourceGrpcService", "DdcConfigGrpcService", "DdcManagementGrpcService", "DdcRegistryGrpcService",
    "DdcRpcOperation", "DdcRpcRequestSigner", "DdcRegistryAutoConfiguration",
    "DdcRpcClientFactory", "DdcConfigData", "RpcDdc",
)
RETIRED_REGISTRATION = "stellar-enclosure-tianshu-http-registration-starter"
MAX_ADAPTER_BYTES = 8 * 1024 * 1024
MAX_TEXT_BYTES = 128 * 1024
CONSUMERS = {
    "apps-prod/mcp-access-service", "apps-prod/tianji-agent-api",
    "platform-prod/tianshu-admin-stable", "platform-prod/tianshu-admin-canary", "platform-prod/yuheng-admin",
    "platform-system/tianshu-config", "platform-system/tianshu-config-publisher",
    "platform-system/tianshu-observer", "platform-system/yuheng-publisher",
}
SHA256 = re.compile(r"[0-9a-f]{64}")
SOURCE_COMMIT = re.compile(r"[0-9a-f]{40}")


class PromotionError(ValueError):
    """The artifact or promotion record does not qualify the release."""


def _require(condition, reason):
    if not condition:
        raise PromotionError(reason)


def _keys(value, expected, reason):
    _require(isinstance(value, dict) and value.keys() == expected, reason)


def _hex(value, pattern):
    return isinstance(value, str) and pattern.fullmatch(value) is not None and int(value, 16) != 0


def _entries(archive):
    names = archive.namelist()
    _require(len(set(names)) == len(names), "archive contains duplicate entries")
    return set(names)


def _entry_text(archive, name):
    item = archive.getinfo(name)
    _require(item.file_size <= MAX_TEXT_BYTES, "adapter metadata exceeds its size bound")
    return archive.read(item).decode("utf-8")


def inspect_adapter(path):
    """Return the digest of the actual repository read-back JAR after checking its SI packaging."""
    try:
        with Path(path).open("rb") as artifact:
            content = artifact.read(MAX_ADAPTER_BYTES + 1)
        _require(len(content) <= MAX_ADAPTER_BYTES, "adapter exceeds its size bound")
        with ZipFile(BytesIO(content)) as archive:
            entries = _entries(archive)
            _require(ADAPTER_CLASSES <= entries and {name for name in entries if name.endswith(".proto")} == {ADAPTER_PROTO},
                     "adapter must contain the native SI wire and client only")
            _require(not any(retired in name for retired in RETIRED_TYPES for name in entries),
                     "adapter contains retired DDC types")
            properties = _entry_text(archive, ADAPTER_PROPERTIES)
            rows = [line.strip() for line in properties.splitlines() if line.strip() and not line.lstrip().startswith("#")]
            _require(sorted(rows) == sorted([f"groupId={GROUP}", f"artifactId={ARTIFACT}", f"version={VERSION}"]),
                     "adapter Maven coordinates do not match the promotion")
            _require(_entry_text(archive, ADAPTER_IMPORTS).strip() == ADAPTER_AUTO_CONFIGURATION,
                     "adapter Spring import does not match the native SI wiring")
            proto = _entry_text(archive, ADAPTER_PROTO)
            methods = re.findall(r"^\s*rpc\s+([A-Za-z][A-Za-z0-9]*)\s*\(", proto, flags=re.MULTILINE)
            _require(len(methods) == len(SI_METHODS) and set(methods) == SI_METHODS
                     and re.search(r"^\s*SiExecutionBundleProto\s+execution_bundle\s*=\s*2\s*;", proto, flags=re.MULTILINE),
                     "adapter SI methods or frozen execution wire differ")
    except (OSError, BadZipFile, KeyError, UnicodeError, RuntimeError, NotImplementedError) as exc:
        raise PromotionError("adapter read-back JAR is missing or invalid") from exc
    return sha256(content).hexdigest()


def inspect_executable(path, adapter_digest):
    """Measure a Boot JAR taken from an externally verified image without extracting or executing it."""
    try:
        with Path(path).open("rb") as executable:
            with ZipFile(executable) as archive:
                entries = _entries(archive)
                adapter = f"BOOT-INF/lib/{ARTIFACT}-{VERSION}.jar"
                matches = {name for name in entries if name.startswith(f"BOOT-INF/lib/{ARTIFACT}-")}
                _require(matches == {adapter}, "executable must contain exactly the promoted adapter coordinates")
                _require("org/springframework/boot/loader/launch/JarLauncher.class" in entries
                         and any(name.startswith("BOOT-INF/classes/") and name.endswith(".class") for name in entries),
                         "consumer JAR lacks the executable Spring Boot layout")
                _require(not any(name.startswith(f"BOOT-INF/lib/{RETIRED_REGISTRATION}-") for name in entries),
                         "executable contains the retired HTTP instance-registration starter")
                item = archive.getinfo(adapter)
                _require(item.file_size <= MAX_ADAPTER_BYTES, "embedded adapter exceeds its size bound")
                observed = sha256(archive.read(item)).hexdigest()
                _require(observed == adapter_digest, "embedded adapter bytes differ from the repository read-back")
            executable.seek(0)
            digest = sha256()
            for chunk in iter(lambda: executable.read(1024 * 1024), b""):
                digest.update(chunk)
            return {"bootJarSha256": digest.hexdigest(), "adapterSha256": observed}
    except (OSError, BadZipFile, KeyError, RuntimeError, NotImplementedError) as exc:
        raise PromotionError("consumer Boot JAR is missing or invalid") from exc


def verify_promotion(record, root, cluster, workloads):
    """Check the approved receipt against the source, Maven bytes and the current OCI release bindings."""
    _keys(record, {"schemaVersion", "environment", "context", "clusterUid", "gate", "result", "scope",
                   "artifact", "consumers"}, "incomplete promotion receipt")
    _require(type(record["schemaVersion"]) is int and record["schemaVersion"] == 1
             and record["environment"] == "staging" and record["context"] == cluster.context
             and record["clusterUid"] == cluster.kube_system_uid and record["gate"] == "siArtifactPromotion"
             and record["result"] == "verified" and record["scope"] == "staging-registry-promotion",
             "promotion receipt scope differs from the registered target")
    artifact = record["artifact"]
    _keys(artifact, {"coordinate", "sourceCommit", "buildSha256", "repositorySha256",
                     "repositoryEvidenceSha256"}, "incomplete promoted Maven artifact")
    _require(artifact["coordinate"] == COORDINATE and _hex(artifact["sourceCommit"], SOURCE_COMMIT)
             and all(_hex(artifact[key], SHA256) for key in ("buildSha256", "repositorySha256", "repositoryEvidenceSha256")),
             "invalid promoted Maven coordinates, source commit or digest")
    _require(artifact["buildSha256"] == artifact["repositorySha256"],
             "promoted artifact differs from the reviewed build")
    path = Path(root).resolve() / ADAPTER_PATH
    _require(path.resolve() == path, "adapter must be inside the private staging input directory")
    digest = inspect_adapter(path)
    _require(digest == artifact["repositorySha256"], "adapter bytes differ from the promotion receipt")

    _keys(record["consumers"], CONSUMERS, "promotion receipt must cover all locked SI consumers")
    _require(CONSUMERS <= workloads.keys(), "release lock omits an SI consumer")
    for key, observed in record["consumers"].items():
        _keys(observed, {"image", "sourceCommit", "bootJarSha256", "adapterSha256", "imageEvidenceSha256"},
              f"incomplete SI image observation for {key}")
        expected = workloads[key]
        image = expected.get("image")
        revision = expected.get("sourceCommit")
        _require(isinstance(image, str) and image.count("@") == 1 and "@sha256:" in image
                 and _hex(image.split("@sha256:", 1)[1], SHA256) and _hex(revision, SOURCE_COMMIT),
                 f"locked image must use a verified immutable digest and source commit for {key}")
        _require(observed["image"] == image and observed["sourceCommit"] == revision,
                 f"SI image observation differs from the locked image or source commit for {key}")
        _require(observed["adapterSha256"] == digest and all(_hex(observed[field], SHA256)
                 for field in ("bootJarSha256", "imageEvidenceSha256")),
                 f"SI image observation has wrong adapter bytes or missing evidence for {key}")


def main():
    parser = argparse.ArgumentParser(description="Inspect the promoted SI adapter and an optional consumer Boot JAR offline")
    parser.add_argument("--adapter", type=Path, required=True)
    parser.add_argument("--boot-jar", type=Path)
    args = parser.parse_args()
    try:
        digest = inspect_adapter(args.adapter)
        observed = (inspect_executable(args.boot_jar, digest) if args.boot_jar is not None
                    else {"adapterSha256": digest})
    except PromotionError as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"coordinate": COORDINATE, **observed}, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
