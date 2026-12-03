#!/usr/bin/env python3
"""Render protected Phase 4B-1.5 stable promotions and independent resources offline."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tempfile

import yaml


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WORKSPACE = ROOT.parent
CORE = runpy.run_path(str(HERE.parent / "tenant-ingress-phase4b/render.py"))
Refusal = CORE["Refusal"]
reject = CORE["reject"]
APP, MARKER = CORE["APP"], CORE["VARIANT"]
ENTRY_LABEL = {MARKER: "tenant-ingress"}
RECEIVERS = CORE["RECEIVERS"]
REPOSITORIES = CORE["REPOSITORIES"] | {"shoubingWeb": "tianquan-shoubing-web"}
ARTIFACT_FIELDS = {
    "tianshu": "TIANSHU_ARTIFACT_DIGEST",
    "shoubing": "TIANQUAN_SHOUBING_ARTIFACT_DIGEST",
    "jianshen": "TIANQUAN_JIANSHEN_ARTIFACT_DIGEST",
    "yuheng": "egon.cola.platform.tianquan.jianshen.runtime.artifact-digest",
    "yaoguang": "STELLAR_PERMISSION_ARTIFACT_DIGEST",
}
STEADY_STATE_CAPS = {
    "stellar-permission-test/tianquan-jianshen": 3,
    "stellar-system-test/tianshu-config": 3,
    "stellar-apps-test/model-access-service": 2,
    "stellar-apps-test/mcp-access-service": 2,
    "stellar-apps-test/tianji-agent-api": 2,
}
TIANSHU_AUXILIARY = {
    ("stellar-system-test", "tianshu-config"),
    ("stellar-system-test", "tianshu-config-publisher"),
    ("stellar-system-test", "tianshu-observer"),
    ("stellar-platform-test", "tianshu-admin-canary"),
}
WAVES = ("wave-a", "wave-b", "wave-c")
DNS_REF = CORE["dns_name"]
documents = CORE["documents"]
by_name = CORE["by_name"]


class CandidateDumper(yaml.SafeDumper):
    """Retain digest strings across PyYAML and Kustomize YAML resolvers."""


def represent_text(dumper, value):
    style = '"' if re.fullmatch(r"[a-f0-9]{64}", value) else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


CandidateDumper.add_representer(str, represent_text)


def yaml_file(objects):
    return yaml.dump_all(objects, Dumper=CandidateDumper, sort_keys=False)


def validate_shape(data, schema, path=()):
    if isinstance(schema, dict):
        reject(not isinstance(data, dict) or set(data) != set(schema), "Parameters must have exactly the template fields")
        for key, child in schema.items():
            validate_shape(data[key], child, path + (key,))
    elif isinstance(schema, list):
        allow_empty = path[-1] in ("trustedPeerCidrs", "startupPeerCidrs")
        reject(not isinstance(data, list) or len(data) > 32 or (not data and not allow_empty),
               f"{'.'.join(path)} requires its approved list shape")
        reject(any(not isinstance(item, str) or not item for item in data) or len(set(data)) != len(data),
               f"{'.'.join(path)} requires unique text entries")
    elif path[:2] == ("hpaWindow", "replicas"):
        reject(type(data) is not int or not 1 <= data <= 32, f"{path[-1]} requires a confirmed positive replica count")
    elif data is not None or path != ("peerEvidenceRef",):
        reject(not isinstance(data, str) or not data or data.strip() != data or len(data) > 512
               or any(ord(char) < 32 for char in data), f"{'.'.join(path)} requires a reviewed value")


def validate_parameters(parameters):
    template = json.loads((HERE / "parameters.template.json").read_text())
    validate_shape(parameters, template)
    gateway = parameters["gateway"]
    reject(re.fullmatch(r"stellar-tenant-entry(?:-[a-z0-9]{1,24})?-test", gateway["routeNamespace"]) is None,
           "routeNamespace must identify a dedicated test namespace")
    DNS_REF(gateway["tlsSecret"], "gateway.tlsSecret")
    reject(len(gateway["addresses"]) > 16, "gateway.addresses exceeds the publisher limit of 16 addresses")
    CORE["address_list"](gateway["addresses"], "gateway.addresses")
    for key, repo in REPOSITORIES.items():
        prefix = "harbor.k8s.internal.egon.top/stellar-enclosure/" + repo + "@sha256:"
        reject(re.fullmatch(re.escape(prefix) + r"[0-9a-f]{64}", parameters["images"][key]) is None,
               f"images.{key} requires its approved Harbor repository and an immutable digest")
    for key, digest in parameters["artifactDigests"].items():
        reject(re.fullmatch(r"[a-f0-9]{64}", digest) is None or parameters["images"][key].endswith(":" + digest),
               f"artifactDigests.{key} requires the sealed JAR SHA-256, independent of the OCI digest")
    mode, evidence = parameters["peerMode"], parameters["peerEvidenceRef"]
    reject(mode not in ("BOOTSTRAP_DENY", "MEASURED"), "peerMode must be BOOTSTRAP_DENY or MEASURED")
    reject((mode == "MEASURED") != bool(evidence), "Only MEASURED requires a reviewed peerEvidenceRef")
    control_hosts = set()
    for receiver in parameters["receivers"].values():
        host = receiver["controlHost"]
        DNS_REF(host, "controlHost")
        reject("." not in host or host in control_hosts, "Each receiver requires a distinct fixed DNS SAN")
        control_hosts.add(host)
        for key in ("controlTlsSecret", "runtimeSecret"):
            DNS_REF(receiver[key], key)
        reject(bool(receiver["trustedPeerCidrs"]) != (mode == "MEASURED"),
               "BOOTSTRAP_DENY requires empty trustedPeerCidrs and MEASURED requires a list for each receiver")
        reject(bool(receiver["startupPeerCidrs"]), "Stable workloads preserve old startup probes and do not grant kubelet 18129 access")
        CORE["address_list"](receiver["trustedPeerCidrs"], "trustedPeerCidrs", network=True)
    publisher = parameters["publisher"]
    secrets = [publisher[key] for key in ("runtimeSecret", "credentialsSecret", "trustSecret")]
    for value in secrets:
        DNS_REF(value, "publisher Secret reference")
    reject(len(set(secrets)) != len(secrets), "Publisher Secret references must be distinct")
    reject(re.fullmatch(r"https://[a-zA-Z0-9._:/-]+", publisher["kubeTokenAudience"]) is None,
           "kubeTokenAudience must identify the approved Kubernetes audience")
    for key, value in parameters["authority"].items():
        DNS_REF(value, key)
    CORE["address_list"](parameters["maintenance"]["s3Endpoints"], "s3Endpoints", network=True, hosts_only=True)
    subjects = {item["initialAdminSubject"] for item in parameters["tenants"].values()}
    reject(len(subjects) != 2 or any(len(subject) > 256 for subject in subjects),
           "Two distinct reviewed administrator subjects are required")


def set_artifact(container, workload, digest):
    field = ARTIFACT_FIELDS[workload]
    if workload == "yuheng":
        row = by_name(container["env"], "SPRING_APPLICATION_JSON")
        settings = json.loads(row["value"], object_pairs_hook=CORE["unique_json"])
        reject(field not in settings, "Yuheng Admin artifact property is absent from the existing profile")
        settings[field] = digest
        row["value"] = json.dumps(settings, separators=(",", ":"))
    else:
        by_name(container["env"], field)["value"] = digest


def exclude_infra01(deployment):
    terms = deployment["spec"]["template"]["spec"]["affinity"]["nodeAffinity"]
    terms = terms["requiredDuringSchedulingIgnoredDuringExecution"]["nodeSelectorTerms"]
    roles = {rule["key"] for term in terms for rule in term["matchExpressions"] if rule["operator"] == "Exists"}
    reject(len(terms) != 2 or roles != {"node-role.kubernetes.io/worker", "node-role.kubernetes.io/infra"},
           "Jianshen node affinity differs from the reviewed worker and infrastructure pool")
    for term in terms:
        expressions = term["matchExpressions"]
        reject(any(rule["key"] == "kubernetes.io/hostname" for rule in expressions),
               "Jianshen already has a fixed hostname placement rule")
        expressions.append({"key": "kubernetes.io/hostname", "operator": "NotIn", "values": ["infra01"]})


def stable_receivers(parameters, waves, prerequisites, shared_services, deployment_counts):
    generated = CORE["candidate_receivers"](parameters, waves, prerequisites, shared_services)
    receivers = {}
    services = []
    for item in generated:
        metadata = item["metadata"]
        if item["kind"] == "Service":
            item["spec"]["selector"]["release"] = "stable"
        if item["kind"] != "Deployment":
            services.append(item)
            continue
        namespace = metadata["namespace"]
        application = item["spec"]["selector"]["matchLabels"][APP]
        original = CORE["stable_deployment"](waves, namespace, application)
        new_spec = item["spec"]
        new_spec["selector"] = copy.deepcopy(original["spec"]["selector"])
        item["metadata"] = copy.deepcopy(original["metadata"])
        stable_key = object_key(original)
        reject(stable_key not in deployment_counts, "A promoted stable Deployment must have a reviewed HPA window count")
        new_spec["replicas"] = deployment_counts[stable_key]
        app = by_name(new_spec["template"]["spec"]["containers"], "application")
        old_app = by_name(original["spec"]["template"]["spec"]["containers"], "application")
        new_spec["template"]["metadata"] = copy.deepcopy(original["spec"]["template"]["metadata"])
        new_spec["template"]["metadata"]["labels"].update(ENTRY_LABEL)
        for probe in ("startupProbe", "readinessProbe", "livenessProbe"):
            app[probe] = copy.deepcopy(old_app[probe])
        arguments = app.get("command", []) + app.get("args", [])
        java_options = [entry.get("value", "") for entry in app["env"]
                        if entry["name"] in ("JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "_JAVA_OPTIONS")]
        reject(any("trusted-peer-cidrs" in argument.lower() or "spring.application.json" in argument.lower()
                   for argument in arguments + java_options),
               "The application command must preserve the reviewed Spring JSON peer binding")
        image_key = next(key for key, ns, name in RECEIVERS.values() if (ns, name) == (namespace, application))
        set_artifact(app, image_key, parameters["artifactDigests"][image_key])
        if image_key == "jianshen":
            exclude_infra01(item)
        if image_key == "tianshu":
            authority = by_name(new_spec["template"]["spec"]["containers"], "tenant-route-authority")
            authority["resources"]["requests"]["memory"] = "64Mi"
        receivers[stable_key] = item
    reject(len(receivers) != len(RECEIVERS), "Exactly the five existing backend deployments must be promoted")
    return receivers, services


def publisher_placement(deployment):
    deployment["spec"]["template"]["spec"]["affinity"] = {
        "nodeAffinity": {
            "requiredDuringSchedulingIgnoredDuringExecution": {
                "nodeSelectorTerms": [{"matchExpressions": [
                    {"key": "node-role.kubernetes.io/infra", "operator": "Exists"},
                    {"key": "node-role.kubernetes.io/control-plane", "operator": "DoesNotExist"},
                    {"key": "node-role.kubernetes.io/storage", "operator": "DoesNotExist"},
                    {"key": "kubernetes.io/hostname", "operator": "In", "values": ["infra02"]},
                ]}]
            }
        }
    }


def access_policies(parameters, prerequisites, shared_services):
    source = CORE["scoped_access"](parameters, prerequisites, CORE["frozen_routes"](), shared_services)
    result = []
    for obj in source:
        if obj["kind"] != "CiliumNetworkPolicy":
            result.append(obj)
            continue
        name, spec = obj["metadata"]["name"], obj["spec"]
        if name.endswith("-s3-candidate"):
            continue
        labels = spec["endpointSelector"].get("matchLabels", {})
        if labels.get("k8s:release") == "tenant-entry":
            labels["k8s:release"] = "stable"
            # The new port-specific denials preserve the existing direction-wide defaults.
            spec["enableDefaultDeny"] = {"ingress": False}
        if name == CORE["PUBLISHER"]:
            for rule in spec["egress"]:
                for endpoint in rule.get("toEndpoints", []):
                    if endpoint["matchLabels"].get("k8s:release") == "tenant-entry":
                        endpoint["matchLabels"]["k8s:release"] = "stable"
        if name.endswith("-tenant-entry-control"):
            spec["ingress"] = [rule for rule in spec["ingress"] if "fromCIDR" not in rule]
            for rule in spec["ingressDeny"]:
                if "fromEntities" in rule and rule["toPorts"] == CORE["cilium_port"](18129):
                    rule["fromEntities"].extend(["host", "remote-node"])
        result.append(obj)
    return result


def local_wave_sources():
    sources = {}
    digests = {}
    for root in ("shared", *WAVES):
        result = subprocess.run(["kubectl", "kustomize", str(CORE["OVERLAYS"] / root)],
                                check=False, capture_output=True, timeout=20)
        reject(result.returncode != 0, f"Local kustomize failed for {root}")
        digests[root] = hashlib.sha256(result.stdout).hexdigest()
        if root != "shared":
            sources[root] = documents(result.stdout.decode())
    return sources, digests


def object_key(obj):
    metadata = obj["metadata"]
    return metadata.get("namespace", ""), metadata["name"]


def replace_image(deployment, target_image, container_name="application"):
    pod = deployment["spec"]["template"]["spec"]
    container = by_name(pod["containers"], container_name)
    previous_image = container["image"]
    reject(previous_image == target_image, f"{deployment['metadata']['name']} selects the old application image")
    for item in pod.get("initContainers", []) + pod["containers"]:
        if item["image"] == previous_image:
            item["image"] = target_image
    return container


def auxiliary_promotion(deployment, parameters):
    key = object_key(deployment)
    if key in TIANSHU_AUXILIARY:
        image = parameters["images"]["tianshu"]
        app = replace_image(deployment, image)
        canary = key[1].endswith("-canary")
        reject(canary and deployment["spec"]["replicas"] != 0, "Tianshu canary must stay stopped")
        # Only the canary shares the Admin's artifact semantics. System roles use the OCI digest.
        digest = parameters["artifactDigests"]["tianshu"] if canary else image.rsplit(":", 1)[1]
        set_artifact(app, "tianshu", digest)
        pod = deployment["spec"]["template"]["spec"]
        by_name(pod["volumes"], "persistence")["configMap"]["name"] = parameters["authority"]["tianshuPersistenceConfigMap"]
    elif key == ("stellar-apps-test", "yaoguang-worker"):
        app = replace_image(deployment, parameters["images"]["yaoguang"])
        set_artifact(app, "yaoguang", parameters["artifactDigests"]["yaoguang"])
    elif key == ("stellar-web-test", "tianquan-shoubing-web"):
        replace_image(deployment, parameters["images"]["shoubingWeb"], "nginx")


def hook_free(resources):
    remaining, excluded = [], []
    for obj in resources:
        annotations = obj["metadata"].get("annotations", {})
        has_hook = set(annotations) & {
            "argocd.argoproj.io/hook", "argocd.argoproj.io/hook-delete-policy", "helm.sh/hook",
        }
        if has_hook:
            reject(obj["kind"] not in ("Job", "ConfigMap") or annotations.get("argocd.argoproj.io/hook") != "PreSync",
                   "A newly introduced hook must be reviewed before promoting the existing wave")
            excluded.append(obj)
            continue
        reject(obj["kind"] in ("Job", "Secret"), "A live Job or Secret must be reviewed outside the existing wave promotion")
        remaining.append(obj)
    for obj in excluded:
        if obj["kind"] == "ConfigMap":
            quoted_name = json.dumps(obj["metadata"]["name"])
            reject(any(quoted_name in json.dumps(other) for other in remaining),
                   "A retained workload still references a migration-hook ConfigMap")
    return remaining, excluded


def window_hpa(hpa, counts):
    key = "/".join(object_key(hpa))
    spec = hpa["spec"]
    count = counts[key]
    limit = min(spec["maxReplicas"], STEADY_STATE_CAPS.get(key, spec["maxReplicas"]))
    reject(not spec.get("minReplicas", 1) <= count <= limit,
           f"{key} is outside the verified maintenance bounds. Refresh capacity before promoting.")
    spec.update(minReplicas=count, maxReplicas=count)


def window_deployment_counts(workloads, counts):
    hpas = [obj for obj in workloads if obj["kind"] == "HorizontalPodAutoscaler"]
    present = ["/".join(object_key(obj)) for obj in hpas]
    reject(len(present) != len(counts) or set(present) != set(counts) or not set(STEADY_STATE_CAPS) <= set(present),
           "Maintenance HPA counts must cover the three current waves")
    deployments = {object_key(obj) for obj in workloads if obj["kind"] == "Deployment"}
    targets = {}
    for hpa in hpas:
        namespace, name = object_key(hpa)
        target = hpa["spec"]["scaleTargetRef"]
        target_key = namespace, target["name"]
        reject(target["kind"] != "Deployment" or target["apiVersion"] != "apps/v1" or target_key not in deployments
               or target_key in targets, f"{namespace}/{name} must target one existing, uniquely managed Deployment")
        targets[target_key] = counts[f"{namespace}/{name}"]
    return targets


def promotion_files(parameters, waves, stable, source_digests, deployment_counts):
    counts = parameters["hpaWindow"]["replicas"]
    files = {}
    excluded_hooks = {}
    for wave, objects in waves.items():
        active, excluded = hook_free(objects)
        excluded_hooks[wave] = [{"kind": obj["kind"], "namespace": object_key(obj)[0], "name": object_key(obj)[1]}
                                for obj in excluded]
        promoted = []
        for source in active:
            obj = copy.deepcopy(source)
            if obj["kind"] == "Deployment":
                key = object_key(obj)
                if key in stable:
                    obj = stable[key]
                else:
                    auxiliary_promotion(obj, parameters)
                    if key in deployment_counts:
                        obj["spec"]["replicas"] = deployment_counts[key]
            if obj["kind"] == "HorizontalPodAutoscaler":
                window_hpa(obj, counts)
            promoted.append(obj)
        prefix = f"promotions/{wave}"
        files[f"{prefix}/resources.yaml"] = yaml_file(promoted)
        files[f"{prefix}/kustomization.yaml"] = yaml_file([{
            "apiVersion": "kustomize.config.k8s.io/v1beta1", "kind": "Kustomization", "resources": ["resources.yaml"],
        }])
    review = {
        "sourceRootsRenderSha256": source_digests,
        "excludedPreSyncHooks": excluded_hooks,
        "windowProfile": {
            "hpaSnapshotEvidenceRef": parameters["hpaWindow"]["evidenceRef"],
            "minReplicasEqualsMaxReplicas": counts,
        },
        "steadyStateCaps": STEADY_STATE_CAPS,
    }
    files["promotions/review.json"] = json.dumps(review, indent=2) + "\n"
    return files


def render_bundle(parameters, baseline, scratch):
    overlays = CORE["OVERLAYS"]
    prerequisites = documents((CORE["SPEC"] / "gateway-prerequisites.template.yaml").read_text())
    shared = documents((overlays / "shared/backend-services.yaml").read_text())
    waves, source_digests = local_wave_sources()
    workloads = [obj for resources in waves.values() for obj in resources]
    deployment_counts = window_deployment_counts(workloads, parameters["hpaWindow"]["replicas"])
    stable, services = stable_receivers(parameters, workloads, prerequisites, shared, deployment_counts)
    gateway = parameters["gateway"]
    ns = {"apiVersion": "v1", "kind": "Namespace", "metadata": {
        "name": gateway["routeNamespace"], "labels": {
            "pod-security.kubernetes.io/enforce": "restricted",
            "pod-security.kubernetes.io/enforce-version": "v1.35",
            "security.egon.top/business-workload": "true",
            "workload.egon.top/environment": "test",
        }}}
    publisher = CORE["render_publisher"](parameters)
    publisher_placement(publisher[0])
    fragment = CORE["gateway_fragment"](prerequisites, parameters)
    result = {
        "00-route-namespace.yaml": yaml_file([ns]),
        "10-access-and-policy.yaml": yaml_file(access_policies(parameters, prerequisites, shared)),
        "20-stable-updates.yaml": yaml_file(stable.values()),
        "21-entry-services-and-authority.yaml": yaml_file(services),
        "30-static-candidates.yaml": yaml_file(CORE["render_static"](parameters, scratch)),
        "40-gateway-listener-fragment.yaml": yaml_file([fragment]),
        "50-publisher-candidate.yaml": yaml_file(publisher),
        "60-two-tenant-desired.yaml": yaml_file([CORE["render_desired"](parameters)]),
    }
    if baseline is not None:
        patch = CORE["render_gateway_patch"](fragment, baseline, gateway["addresses"])
        result["40-gateway-listener.patch.json"] = json.dumps(patch, indent=2) + "\n"
    result.update(promotion_files(parameters, waves, stable, source_digests, deployment_counts))
    return result


def read_private(path):
    reject(path.is_symlink() or path.resolve().is_relative_to(WORKSPACE),
           "Use an owner-only input file outside the workspace")
    reject(path.stat().st_uid != os.getuid(), "Input file must belong to the current operator")
    return CORE["read_private"](path)


def output_files(output, files):
    output.mkdir(mode=0o700)
    try:
        for name, material in files.items():
            path = output / name
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            path.touch(mode=0o600, exist_ok=False)
            path.write_text(material)
    except OSError:
        shutil.rmtree(output)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parameters", required=True, type=Path, help="owner-only filled JSON")
    parser.add_argument("--output-dir", required=True, type=Path, help="new protected directory outside the workspace")
    parser.add_argument("--gateway-baseline", type=Path, help="optional owner-only Gateway JSON readback")
    args = parser.parse_args()
    try:
        reject(args.output_dir.exists() or args.output_dir.is_symlink() or args.output_dir.resolve().is_relative_to(WORKSPACE),
               "Use a new output directory outside the workspace")
        parameters = read_private(args.parameters)
        validate_parameters(parameters)
        baseline = read_private(args.gateway_baseline) if args.gateway_baseline else None
        reject(args.gateway_baseline is not None and not isinstance(baseline, dict), "Gateway readback must be a JSON object")
        with tempfile.TemporaryDirectory(prefix="tenant-entry-phase4b15-render-") as scratch:
            files = render_bundle(parameters, baseline, Path(scratch))
        output_files(args.output_dir, files)
    except Refusal as error:
        parser.exit(2, f"Candidate refused: {error}\n")
    except (OSError, KeyError, AttributeError, TypeError, ValueError, yaml.YAMLError, subprocess.TimeoutExpired):
        parser.exit(2, "Candidate could not be generated from the protected inputs and fixed local sources\n")
    print(f"Generated {len(files)} owner-only candidate files. No environment operations were performed.")


if __name__ == "__main__":
    main()
