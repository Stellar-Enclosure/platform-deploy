#!/usr/bin/env python3
"""Generate the pve-test tenant-entry candidate from protected, offline inputs."""
import argparse
import copy
import ipaddress
import json
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

import yaml
from jsonschema import Draft7Validator


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OVERLAYS = ROOT / "overlays/pve-test"
SPEC = ROOT / "docs/egon/spec/2026-12-02-tenant-ingress-phase0"
SUFFIX = "stellar.k8s.internal.egon.top"
WEB = "stellar-web-test"
PLATFORM = "stellar-platform-test"
PERMISSION = "stellar-permission-test"
APPS = "stellar-apps-test"
PUBLISHER = "yuheng-tenant-ingress-publisher"
AUTHORITY = "tianshu-tenant-route-authority"
AUTHORITY_HOST = f"{AUTHORITY}.{PLATFORM}.svc.cluster.local"
APP = "app.kubernetes.io/name"
VARIANT = "stellar.io/entry-variant"
LISTENER = "tenant-entry-https"
TLS_BUNDLE = "tenant-entry-control"
RECEIVERS = {
    "TIANSHU": ("tianshu", PLATFORM, "tianshu-admin"),
    "SHOUBING": ("shoubing", PERMISSION, "tianquan-shoubing"),
    "JIANSHEN": ("jianshen", PERMISSION, "tianquan-jianshen"),
    "YUHENG": ("yuheng", PLATFORM, "yuheng-admin"),
    "YAOGUANG": ("yaoguang", APPS, "yaoguang"),
}
STATIC = {"portal": ("PORTAL_PATH_IMAGE", "portal-web"),
          "jianshenWeb": ("JIANSHEN_PATH_IMAGE", "tianquan-jianshen-web"),
          "yuhengWeb": ("YUHENG_PATH_IMAGE", "yuheng-web"),
          "tianshuWeb": ("TIANSHU_PATH_IMAGE", "tianshu-web")}
REPOSITORIES = {key: repo for key, (_, repo) in STATIC.items()} | {
    "tianshu": "tianshu-admin", "shoubing": "tianquan-shoubing-admin", "jianshen": "tianquan-jianshen-admin",
    "yuheng": "yuheng-admin", "yaoguang": "yaoguang-admin",
}
DNS_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
DNS_NAME = re.compile(rf"{DNS_LABEL}(?:\.{DNS_LABEL})*")
PRESERVED_LISTENERS = {
    f"{name}.test.{SUFFIX}" for name in ("portal", "tianshu", "shoubing", "jianshen", "yuheng", "yaoguang", "tianji")
}


class Refusal(ValueError):
    """A rejected input or incompatible local baseline."""


def reject(condition, message):
    if condition:
        raise Refusal(message)


def unique_json(pairs):
    result = {}
    for key, value in pairs:
        reject(key in result, "JSON contains a duplicate key")
        result[key] = value
    return result


def read_private(path):
    try:
        info = path.lstat()
        reject(not stat.S_ISREG(info.st_mode) or bool(info.st_mode & 0o077) or info.st_size > 1048576,
               "Use an owner-only regular JSON input no larger than 1 MiB")
        return json.loads(path.read_text(), object_pairs_hook=unique_json)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise Refusal("Could not read the protected JSON input") from error


def documents(source):
    return [obj for obj in yaml.safe_load_all(source) if obj is not None]


def check_shape(values, template):
    reject(not isinstance(values, dict) or values.keys() != template.keys(),
           "Parameters must have exactly the template fields")
    for key, expected in template.items():
        value = values[key]
        if isinstance(expected, dict):
            check_shape(value, expected)
        elif isinstance(expected, list):
            reject(not isinstance(value, list) or not value or len(value) > 32,
                   f"{key} requires a list of 1 through 32 reviewed entries")
            reject(any(not isinstance(entry, str) or not entry for entry in value)
                   or len(set(value)) != len(value), f"{key} requires unique text entries")
        else:
            reject(not isinstance(value, str) or not value.strip() or value != value.strip()
                   or len(value) > 512 or any(ord(char) < 32 for char in value),
                   f"{key} requires a nonempty reviewed value")


def dns_name(value, key):
    reject(len(value) > 253 or DNS_NAME.fullmatch(value) is None, f"{key} must be a canonical DNS name")


def address_list(values, key, network=False, hosts_only=False):
    parsed = []
    for value in values:
        try:
            address = ipaddress.ip_network(value, strict=True) if network else ipaddress.ip_address(value)
        except ValueError as error:
            raise Refusal(f"{key} has an invalid address or CIDR") from error
        if network:
            reject("/" not in value or address.prefixlen == 0 or
                   (hosts_only and address.prefixlen != address.max_prefixlen),
                   f"{key} requires explicit, narrowly scoped CIDRs")
            check = address.network_address
        else:
            check = address
        reject(address.compressed != value or check.is_multicast or check.is_unspecified or
               check.is_loopback or check.is_link_local,
               f"{key} requires canonical routed addresses")
        parsed.append(address)
    return parsed


def validate_parameters(parameters):
    check_shape(parameters, json.loads((HERE / "parameters.template.json").read_text()))
    gateway = parameters["gateway"]
    route_ns = gateway["routeNamespace"]
    reject(re.fullmatch(r"stellar-tenant-entry(?:-[a-z0-9]{1,24})?-test", route_ns) is None,
           "routeNamespace must identify a dedicated test namespace")
    dns_name(gateway["tlsSecret"], "gateway.tlsSecret")
    reject(len(gateway["addresses"]) > 16, "gateway.addresses exceeds the publisher limit of 16 addresses")
    address_list(gateway["addresses"], "gateway.addresses")
    for key, repository in REPOSITORIES.items():
        prefix = "harbor.k8s.internal.egon.top/stellar-enclosure/" + repository + "@sha256:"
        reject(re.fullmatch(re.escape(prefix) + r"[0-9a-f]{64}", parameters["images"][key]) is None,
               f"images.{key} requires its approved Harbor repository and an immutable digest")
    control_hosts = set()
    for receiver in parameters["receivers"].values():
        dns_name(receiver["controlHost"], "controlHost")
        reject("." not in receiver["controlHost"] or receiver["controlHost"] in control_hosts,
               "Each receiver requires a distinct fixed DNS SAN")
        control_hosts.add(receiver["controlHost"])
        for key in ("controlTlsSecret", "runtimeSecret"):
            dns_name(receiver[key], key)
        address_list(receiver["trustedPeerCidrs"], "trustedPeerCidrs", network=True)
        address_list(receiver["startupPeerCidrs"], "startupPeerCidrs", network=True)
    publisher = parameters["publisher"]
    for key in ("runtimeSecret", "credentialsSecret", "trustSecret"):
        dns_name(publisher[key], key)
    reject(len({publisher[k] for k in ("runtimeSecret", "credentialsSecret", "trustSecret")}) != 3,
           "Publisher runtime, credentials and trust must use distinct Secret references")
    reject(re.fullmatch(r"https://[a-zA-Z0-9._:/-]+", publisher["kubeTokenAudience"]) is None,
           "kubeTokenAudience must identify the approved Kubernetes audience")
    for key, value in parameters["authority"].items():
        dns_name(value, key)
    address_list(parameters["maintenance"]["s3Endpoints"], "s3Endpoints", network=True, hosts_only=True)
    subjects = {target["initialAdminSubject"] for target in parameters["tenants"].values()}
    reject(len(subjects) != 2 or any(len(subject) > 256 for subject in subjects),
           "Two distinct reviewed administrator subjects are required")


def load_waves():
    resources = []
    for name in ("wave-a", "wave-b", "wave-c"):
        try:
            result = subprocess.run(["kubectl", "kustomize", str(OVERLAYS / name)], check=False,
                                    capture_output=True, text=True, timeout=20)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise Refusal(f"Local kustomize failed for {name}") from error
        reject(result.returncode != 0, f"Local kustomize failed for {name}")
        resources.extend(documents(result.stdout))
    return resources


def picks(labels, selector):
    return bool(selector) and all(labels.get(k) == v for k, v in selector.items())


def unique(items, label):
    reject(len(items) != 1, f"Expected exactly one {label} in the fixed local baseline")
    return items[0]


def by_name(items, name):
    return unique([item for item in items if item["name"] == name], name)


def manifest(api, kind, namespace, name, **body):
    return {"apiVersion": api, "kind": kind, "metadata": {"name": name, "namespace": namespace}, **body}


def tls_mount(pod, container, volume, secret, path):
    pod.setdefault("volumes", []).append({"name": volume, "secret": {"secretName": secret}})
    container.setdefault("volumeMounts", []).append({"name": volume, "mountPath": path, "readOnly": True})


def flatten_properties(mapping, prefix=""):
    properties = {}
    for name, value in mapping.items():
        key = f"{prefix}.{name}" if prefix else name
        if isinstance(value, dict):
            properties.update(flatten_properties(value, key))
        else:
            properties[key] = value
    return properties


def spring_config(container, config):
    env = container["env"]
    existing = [it for it in env if it["name"] == "SPRING_APPLICATION_JSON"]
    if not existing:
        env.append({"name": "SPRING_APPLICATION_JSON", "value": "{}"})
        existing = [env[-1]]
    spring_json = unique(existing, "Spring JSON input")
    try:
        original = json.loads(spring_json["value"], object_pairs_hook=unique_json)
    except json.JSONDecodeError as error:
        raise Refusal("Existing Spring JSON input must be preserved") from error
    reject(not isinstance(original, dict), "Existing Spring JSON input must be an object")
    candidate = flatten_properties(config)
    reject(any(key in original and original[key] != value for key, value in candidate.items()),
           "Existing Spring JSON conflicts with a fixed candidate property")
    spring_json["value"] = json.dumps(original | candidate, separators=(",", ":"))


def authority_objects(namespace, selector, pod, parameters, sidecar):
    sidecar = copy.deepcopy(sidecar)
    sidecar["name"] = "tenant-route-authority"
    sidecar["ports"] = [{"name": "https-authority", "containerPort": 18443, "protocol": "TCP"}]
    for name in ("readinessProbe", "livenessProbe"):
        sidecar[name]["tcpSocket"]["port"] = "https-authority"
    sidecar["volumeMounts"] = [
        {"name": "tenant-authority-config", "mountPath": "/etc/nginx/conf.d/default.conf",
         "subPath": "default.conf", "readOnly": True},
        {"name": "tenant-authority-tmp", "mountPath": "/tmp"},
    ]
    pod["volumes"].extend([
        {"name": "tenant-authority-config", "configMap": {"name": AUTHORITY}},
        {"name": "tenant-authority-tmp", "emptyDir": {"sizeLimit": "64Mi"}},
    ])
    tls_mount(pod, sidecar, "tenant-authority-tls", parameters["authority"]["tlsSecret"], "/etc/stellar/authority-tls")
    pod["containers"].append(sidecar)
    conf = f"""server {{
    listen 18443 ssl default_server;
    server_name {AUTHORITY_HOST};
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_certificate /etc/stellar/authority-tls/tls.crt;
    ssl_certificate_key /etc/stellar/authority-tls/tls.key;
    access_log off;
    error_log /dev/stderr crit;
    server_tokens off;
    client_max_body_size 32m;
    proxy_http_version 1.1;
    proxy_request_buffering off;
    proxy_buffering off;
    proxy_connect_timeout 2s;
    proxy_read_timeout 4s;
    proxy_send_timeout 4s;
    location / {{ return 404; }}
"""
    for action in ("resolve", "report"):
        endpoint = f"/internal/v1/tenant-ingress/route-publications:{action}"
        conf += f"""    location = {endpoint} {{
        if ($request_method != POST) {{ return 405; }}
        if ($request_uri != "{endpoint}") {{ return 400; }}
        proxy_pass http://127.0.0.1:18080{endpoint};
    }}
"""
    conf += "}\n"
    return [
        manifest("v1", "ConfigMap", namespace, AUTHORITY, data={"default.conf": conf}),
        manifest("v1", "Service", namespace, AUTHORITY, spec={"type": "ClusterIP", "selector": selector,
                 "ports": [{"name": "https", "port": 18443, "targetPort": 18443, "appProtocol": "https"}]}),
    ]


def candidate_receivers(parameters, wave_objects, prerequisites, shared_services):
    results = []
    _, namespace, app = RECEIVERS["YUHENG"]
    stable = stable_deployment(wave_objects, namespace, app)
    sidecar = by_name(stable["spec"]["template"]["spec"]["containers"], "https-edge")
    for receiver, (image_key, namespace, app) in RECEIVERS.items():
        stable = stable_deployment(wave_objects, namespace, app)
        deployment = copy.deepcopy(stable)
        deployment["metadata"]["name"] = f"{app}-tenant-entry"
        deployment["metadata"].setdefault("labels", {}).update({"release": "tenant-entry", VARIANT: "tenant-ingress"})
        deployment["metadata"].pop("annotations", None)
        spec = deployment["spec"]
        selector = {APP: app, "release": "tenant-entry", VARIANT: "tenant-ingress"}
        spec["selector"] = {"matchLabels": selector}
        template = spec["template"]
        labels = template["metadata"]["labels"]
        labels.update(selector)
        labels.pop("stellar.io/mesh", None)
        reject(any(d["kind"] == "Service" and d["metadata"]["namespace"] == namespace and
                   picks(labels, d["spec"].get("selector")) for d in wave_objects + shared_services),
               f"{app} candidate would join an existing Service selector")
        reject(any(d["kind"] == "Deployment" and d["metadata"]["namespace"] == namespace and
                   picks(labels, d["spec"]["selector"].get("matchLabels")) for d in wave_objects),
               f"{app} candidate intersects an existing Deployment")
        pod = template["spec"]
        container = by_name(pod["containers"], "application")
        image = parameters["images"][image_key]
        reject(image == container["image"], f"images.{image_key} selects the old application artifact")
        old_image = container["image"]
        for item in pod.get("initContainers", []) + pod["containers"]:
            if item["image"] == old_image:
                item["image"] = image
        settings = parameters["receivers"][receiver]
        container["ports"].extend([{"name": "tenant-entry", "containerPort": 18128},
                                   {"name": "tenant-control", "containerPort": 18129}])
        startup = copy.deepcopy(container["startupProbe"])
        startup["httpGet"] = {"path": "/internal/v1/tenant-ingress/startup", "port": 18129, "scheme": "HTTPS",
                              "httpHeaders": [{"name": "Host", "value": settings["controlHost"]}]}
        container["startupProbe"] = startup
        container["env"].append({"name": "TENANT_ENTRY_POD_UID", "valueFrom": {"fieldRef": {"fieldPath": "metadata.uid"}}})
        path = "/etc/stellar/tenant-receiver"
        tls_mount(pod, container, "tenant-receiver-runtime", settings["runtimeSecret"], path)
        tls_path = "/etc/stellar/tenant-control-tls"
        tls_mount(pod, container, "tenant-control-tls", settings["controlTlsSecret"], tls_path)
        additional = [it for it in container["env"] if it["name"] == "SPRING_CONFIG_ADDITIONAL_LOCATION"]
        if additional:
            additional[0]["value"] += f",file:{path}/application.yml"
        else:
            container["env"].append({"name": "SPRING_CONFIG_ADDITIONAL_LOCATION", "value": f"file:{path}/application.yml"})
        spring_config(container, {
            "server": {"forward-headers-strategy": "NONE"},
            "spring": {"ssl": {"bundle": {"pem": {TLS_BUNDLE: {"keystore": {
                "certificate": f"file:{tls_path}/tls.crt", "private-key": f"file:{tls_path}/tls.key"}}}}}},
            "egon": {"cola": {"platform": {"tianquan": {"shoubing": {"tenant-ingress": {
                "enabled": True, "receiver": receiver, "instance-id": "${TENANT_ENTRY_POD_UID}",
                "trusted-peer-cidrs": settings["trustedPeerCidrs"], "control": {
                    "enabled": True, "bind-address": "0.0.0.0", "host": settings["controlHost"], "ssl-bundle": TLS_BUNDLE},
            }}}}}},
        })
        if receiver == "TIANSHU":
            by_name(pod["volumes"], "persistence")["configMap"]["name"] = parameters["authority"]["tianshuPersistenceConfigMap"]
            results.extend(authority_objects(namespace, selector, pod, parameters, sidecar))
        service = copy.deepcopy(unique([d for d in prerequisites if d["kind"] == "Service" and
                                        d["metadata"]["name"] == f"{app}-tenant-entry"], app + " entry Service"))
        service["spec"]["selector"] = selector
        results.extend([deployment, service])
    return results


def stable_deployment(resources, ns, app):
    return unique([d for d in resources if d["kind"] == "Deployment" and d["metadata"]["namespace"] == ns and
                   d["spec"]["selector"].get("matchLabels") == {APP: app, "release": "stable"}], app + " stable Deployment")


def cel_eq(path, value):
    return f"{path} == {json.dumps(value)}"


def cel_path(prefix, value):
    path = value["path"]
    replacement = "replaceFullPath" if path["type"] == "ReplaceFullPath" else "replacePrefixMatch"
    return " && ".join((cel_eq(f"{prefix}.path.type", path["type"]),
                        cel_eq(f"{prefix}.path.{replacement}", path[replacement])))


def cel_filter(item):
    kind = item["type"]
    expression = cel_eq("f.type", kind)
    if kind == "URLRewrite":
        expression += " && !has(f.urlRewrite.hostname) && " + cel_path("f.urlRewrite", item["urlRewrite"])
    elif kind == "RequestRedirect":
        redirect = item["requestRedirect"]
        expression += (" && !has(f.requestRedirect.hostname) && !has(f.requestRedirect.scheme) && "
                       "!has(f.requestRedirect.port) && " + cel_eq("f.requestRedirect.statusCode", redirect["statusCode"]) +
                       " && " + cel_path("f.requestRedirect", redirect))
    elif kind == "ResponseHeaderModifier":
        modifier = "f.responseHeaderModifier"
        expression += (f" && !has({modifier}.add) && !has({modifier}.remove) && size({modifier}.set) == 2" +
                       "".join(f" && {modifier}.set.exists(h, {cel_eq('h.name', row['name'])} && "
                               f"{cel_eq('h.value', row['value'])})" for row in item["responseHeaderModifier"]["set"]))
    else:
        reject(kind != "RequestHeaderModifier", "Frozen route contains an unsupported filter")
    return f"({expression})"


def cel_rule(rule):
    matches = [f"{m['path']['type']}|{m['path']['value']}|{m.get('method', '')}" for m in rule["matches"]]
    signature = "m.path.type + '|' + m.path.value + '|' + (has(m.method) ? m.method : '')"
    parts = [
        f"size(r.matches) == {len(matches)}",
        f"r.matches.all(m, ({signature}) in {json.dumps(matches)})",
    ]
    if "backendRefs" in rule:
        backend = unique(rule["backendRefs"], "frozen rule backend")
        parts.append(" && ".join(cel_eq(f"r.backendRefs[0].{key}", backend[key]) for key in ("namespace", "name", "port")))
        parts.insert(2, "has(r.backendRefs) && size(r.backendRefs) == 1")
    else:
        parts.append("(!has(r.backendRefs) || size(r.backendRefs) == 0)")
    filters = rule["filters"]
    parts.append(f"size(r.filters) == {len(filters)}")
    for filter_ in filters:
        parts.append(f"r.filters.exists(f, {cel_filter(filter_)})")
    return "(" + " && ".join(parts) + ")"


def frozen_routes():
    return documents((SPEC / "httproute.template.yaml").read_text())


def admission(route_namespace, routes):
    access = documents((HERE / "admission.template.yaml").read_text().replace("@@ROUTE_NAMESPACE@@", route_namespace))
    validations = access[0]["spec"]["validations"]
    for route in routes:
        profile = route["metadata"]["name"].split("-")[-1]
        rules = route["spec"]["rules"]
        expression = (f"request.operation == 'DELETE' || variables.profile != '{profile}' || "
                      f"(size(object.spec.rules) <= {len(rules)} && object.spec.rules.all(r,\n" +
                      " ||\n".join(cel_rule(rule) for rule in rules) + "))")
        validations.append({"expression": expression, "message": f"Every {profile} rule must match the frozen profile."})
    return access


def scoped_role(namespace, name, route_namespace, rules):
    role = manifest("rbac.authorization.k8s.io/v1", "Role", namespace, name, rules=rules)
    binding = manifest("rbac.authorization.k8s.io/v1", "RoleBinding", namespace, name,
                       roleRef={"apiGroup": "rbac.authorization.k8s.io", "kind": "Role", "name": name},
                       subjects=[{"kind": "ServiceAccount", "name": PUBLISHER, "namespace": route_namespace}])
    return [role, binding]


def cilium_port(port, *protocols):
    return [{"ports": [{"port": str(port), "protocol": protocol} for protocol in protocols or ("TCP",)]}]


def label_selector(**labels):
    return {"matchLabels": labels}


def excluded_labels(field, *values):
    return {"key": field, "operator": "NotIn", "values": list(values)}


def publisher_selector(namespace):
    return {"k8s:io.kubernetes.pod.namespace": namespace, "k8s:io.cilium.k8s.policy.serviceaccount": PUBLISHER,
            f"k8s:{APP}": PUBLISHER}


def non_publisher_selectors(namespace):
    published = publisher_selector(namespace)
    namespace_key, service_account_key, app_key = published
    return [
        {"matchExpressions": [{"key": namespace_key, "operator": "Exists"}, excluded_labels(namespace_key, namespace)]},
        {"matchLabels": {namespace_key: namespace}, "matchExpressions": [excluded_labels(service_account_key, PUBLISHER)]},
        {"matchLabels": {namespace_key: namespace, service_account_key: PUBLISHER},
         "matchExpressions": [excluded_labels(app_key, PUBLISHER)]},
    ]


def stable_token_backend(shared_services):
    service = unique([d for d in shared_services if d["kind"] == "Service"
                      and d["metadata"]["namespace"] == PERMISSION
                      and d["metadata"]["name"] == "tianquan-shoubing-token"], "stable Shoubing token Service")
    spec = service["spec"]
    selector = spec["selector"]
    port = unique(spec["ports"], "stable Shoubing token Service port")
    reject(spec.get("type") != "ClusterIP" or selector != {APP: "tianquan-shoubing", "release": "stable"} or
           port.get("port") != 18120 or port.get("targetPort") != 18120 or port.get("protocol", "TCP") != "TCP" or
           port.get("appProtocol") != "http", "Stable Shoubing token Service no longer has the approved transport")
    return {f"k8s:{key}": value for key, value in selector.items()}, port["port"]


def publisher_network(parameters, shared_services):
    route_namespace = parameters["gateway"]["routeNamespace"]
    ips = [f"{value}/{ipaddress.ip_address(value).max_prefixlen}" for value in parameters["gateway"]["addresses"]]
    receiver_endpoints = [label_selector(**{"k8s:io.kubernetes.pod.namespace": namespace,
                                           f"k8s:{APP}": app, "k8s:release": "tenant-entry",
                                           f"k8s:{VARIANT}": "tenant-ingress"})
                          for _, namespace, app in RECEIVERS.values()]
    dns = label_selector(**{"k8s:io.kubernetes.pod.namespace": "kube-system", "k8s:k8s-app": "kube-dns"})
    token_labels, token_port = stable_token_backend(shared_services)
    source = publisher_selector(route_namespace)
    namespace_label = "k8s:io.kubernetes.pod.namespace"
    token_destination = label_selector(**(token_labels | {namespace_label: PERMISSION}))
    egress = [
        {"toEndpoints": [dns], "toPorts": cilium_port(53, "UDP", "TCP")},
        {"toEntities": ["kube-apiserver"], "toPorts": cilium_port(443) + cilium_port(6443)},
        {"toEndpoints": receiver_endpoints, "toPorts": cilium_port(18129)},
        {"toEndpoints": [receiver_endpoints[0]], "toPorts": cilium_port(18443)},
        {"toEndpoints": [token_destination], "toPorts": cilium_port(token_port)},
        {"toCIDR": ips, "toPorts": cilium_port(443)},
    ]
    publisher = manifest("cilium.io/v2", "CiliumNetworkPolicy", route_namespace, PUBLISHER,
                         spec={"endpointSelector": label_selector(**{key: value for key, value in source.items()
                                                                     if key != namespace_label}),
                               "ingress": [], "enableDefaultDeny": {"ingress": True, "egress": True}, "egress": egress})
    token_ingress = manifest("cilium.io/v2", "CiliumNetworkPolicy", PERMISSION, "tenant-entry-publisher-token",
                             spec={"endpointSelector": label_selector(**token_labels),
                                   "enableDefaultDeny": {"ingress": False},
                                   "ingress": [{"fromEndpoints": [label_selector(**source)],
                                                "toPorts": cilium_port(token_port)}]})
    return [publisher, token_ingress]


def scoped_access(parameters, prerequisites, routes, shared_services):
    route_namespace = parameters["gateway"]["routeNamespace"]
    result = [
        manifest("v1", "ServiceAccount", route_namespace, PUBLISHER, automountServiceAccountToken=False),
        *publisher_network(parameters, shared_services),
    ]
    grant_rules = {}
    for source in prerequisites:
        metadata = source["metadata"]
        if source["kind"] == "ReferenceGrant":
            grant = copy.deepcopy(source)
            grant["spec"]["from"][0]["namespace"] = route_namespace
            names = [target["name"] for target in grant["spec"]["to"]]
            grant_rules[metadata["namespace"]] = names
            result.append(grant)
        if source["kind"] != "CiliumNetworkPolicy":
            continue
        policy = copy.deepcopy(source)
        spec = policy["spec"]
        if metadata["name"] == "tenant-entry-ingress":
            spec["endpointSelector"]["matchLabels"] = {"k8s:release": "tenant-entry", f"k8s:{VARIANT}": "tenant-ingress"}
        result.append(policy)
    route_rules = [{"apiGroups": ["gateway.networking.k8s.io"], "resources": ["httproutes"],
                   "verbs": ["get", "list", "create", "patch", "delete"]}]
    result.extend(scoped_role(route_namespace, PUBLISHER, route_namespace, route_rules))
    for namespace, services in grant_rules.items():
        rules = [{"apiGroups": [""], "resources": ["services"], "resourceNames": services, "verbs": ["get"]},
                 {"apiGroups": ["discovery.k8s.io"], "resources": ["endpointslices"], "verbs": ["list"]}]
        if namespace != WEB:
            rules.append({"apiGroups": [""], "resources": ["pods"], "verbs": ["get"]})
        result.extend(scoped_role(namespace, PUBLISHER, route_namespace, rules))
    for receiver, (_, namespace, app) in RECEIVERS.items():
        selected = label_selector(**{f"k8s:{APP}": app, "k8s:release": "tenant-entry", f"k8s:{VARIANT}": "tenant-ingress"})
        sender = label_selector(**publisher_selector(route_namespace))
        ingress = [
            {"fromEndpoints": [sender], "toPorts": cilium_port(18129)},
            {"fromCIDR": parameters["receivers"][receiver]["startupPeerCidrs"], "toPorts": cilium_port(18129)},
        ]
        ingress_deny = [
            {"fromEndpoints": non_publisher_selectors(route_namespace), "toPorts": cilium_port(18129)},
            {"fromEntities": ["ingress", "world", "kube-apiserver", "unmanaged", "init", "health"],
             "toPorts": cilium_port(18129)},
        ]
        if receiver == "TIANSHU":
            ingress.append({"fromEndpoints": [sender], "toPorts": cilium_port(18443)})
            ingress_deny.extend([
                {"fromEndpoints": non_publisher_selectors(route_namespace), "toPorts": cilium_port(18443)},
                {"fromEntities": ["ingress", "world", "host", "remote-node", "kube-apiserver", "unmanaged", "init", "health"],
                 "toPorts": cilium_port(18443)},
            ])
        result.append(manifest("cilium.io/v2", "CiliumNetworkPolicy", namespace, f"{app}-tenant-entry-control",
                               spec={"endpointSelector": selected, "ingress": ingress, "ingressDeny": ingress_deny}))
    s3 = documents((OVERLAYS / "shared/portal-avatar-s3-egress.yaml").read_text())[0]
    s3["metadata"]["name"] += "-candidate"
    s3["spec"]["endpointSelector"]["matchLabels"].update({"k8s:release": "tenant-entry", f"k8s:{VARIANT}": "tenant-ingress"})
    result.append(s3)
    result.extend(admission(route_namespace, routes))
    return result


def gateway_fragment(prerequisites, parameters):
    fragment = copy.deepcopy(unique([d for d in prerequisites if d["kind"] == "Gateway"], "Gateway merge fragment"))
    gateway = parameters["gateway"]
    listener = fragment["spec"]["listeners"][0]
    listener["tls"]["certificateRefs"][0]["name"] = gateway["tlsSecret"]
    listener["allowedRoutes"]["namespaces"]["selector"]["matchLabels"]["kubernetes.io/metadata.name"] = gateway["routeNamespace"]
    return fragment


def canonical_listener(listener):
    result = copy.deepcopy(listener)
    for ref in result.get("tls", {}).get("certificateRefs", []):
        ref.setdefault("group", "")
        ref.setdefault("kind", "Secret")
    return result


def render_gateway_patch(fragment, existing, addresses):
    meta = existing.get("metadata", {})
    spec = existing.get("spec", {})
    observed = spec.get("listeners")
    reject(existing.get("apiVersion") != fragment["apiVersion"] or existing.get("kind") != fragment["kind"] or
           any(meta.get(key) != fragment["metadata"][key] for key in ("name", "namespace")) or
           not all(isinstance(meta.get(key), str) and meta[key] for key in ("uid", "resourceVersion")) or
           spec.get("gatewayClassName") != fragment["spec"]["gatewayClassName"] or not isinstance(observed, list),
           "Gateway readback does not identify the fixed cluster-owned Gateway")
    address_records = [block.get("addresses", []) for block in (spec, existing.get("status", {}))]
    address_sets = [{ipaddress.ip_address(entry["value"]).compressed for entry in records
                     if entry.get("type", "IPAddress") == "IPAddress"} for records in address_records]
    observed_sets = [values for values in address_sets if values]
    reject(not observed_sets or any(values != set(addresses) for values in observed_sets),
           "Gateway address readback differs from the approved IP set")
    old_hosts = {entry.get("hostname") for entry in observed
                 if entry.get("protocol") == "HTTPS" and entry.get("port") == 443}
    reject(not PRESERVED_LISTENERS <= old_hosts, "Gateway readback lacks the seven existing HTTPS listeners")
    chosen = unique(fragment["spec"]["listeners"], "tenant entry Gateway listener")
    present = [entry for entry in observed if entry.get("name") == LISTENER]
    reject(len(present) > 1 or (present and canonical_listener(present[0]) != chosen),
           "The named tenant entry listener already exists with conflicting fields")
    reject(any(entry.get("name") != LISTENER and entry.get("hostname") in (None, chosen["hostname"])
               and entry.get("port") == 443 and entry.get("protocol") in ("HTTPS", "TLS") for entry in observed),
           "An existing Gateway listener overlaps the tenant entry wildcard")
    operations = [{"op": "test", "path": path, "value": value} for path, value in (
        ("/metadata/uid", meta["uid"]), ("/metadata/resourceVersion", meta["resourceVersion"]),
        ("/spec/gatewayClassName", spec["gatewayClassName"]), ("/spec/listeners", observed))]
    if not present:
        operations.append({"op": "add", "path": "/spec/listeners/-", "value": chosen})
    return operations


def render_static(parameters, directory):
    phase1 = HERE.parent / "tenant-entry-web"
    inputs = {placeholder: parameters["images"][key] for key, (placeholder, _) in STATIC.items()}
    # Prefer the proven Phase 1 renderer. Its existing candidate is also independently reviewable.
    reject(not (phase1 / "render.py").is_file() or not (phase1 / "web-path.template.yaml").is_file(),
           "Restore the verified Phase 1 static candidate and renderer before generating this bundle")
    image_input = directory / "web-images.json"
    output = directory / "web-rendered.yaml"
    image_input.write_text(json.dumps(inputs))
    rendering = subprocess.run([sys.executable, str(phase1 / "render.py"), "--images", str(image_input),
                                "--output", str(output)], check=False, capture_output=True, text=True, timeout=10)
    reject(rendering.returncode != 0, "Phase 1 static candidate renderer refused the input")
    objects = documents(output.read_text())
    for resource in objects:
        if resource["kind"] == "Service":
            # The publisher accepts an explicit numeric target port for the four candidate Services.
            unique(resource["spec"]["ports"], "static Service port")["targetPort"] = 8080
    return objects


def render_publisher(parameters):
    gateway, publisher = parameters["gateway"], parameters["publisher"]
    variables = {
        "ROUTE_NAMESPACE": gateway["routeNamespace"], "YUHENG_IMAGE": parameters["images"]["yuheng"],
        "RUNTIME_SECRET": publisher["runtimeSecret"], "CREDENTIALS_SECRET": publisher["credentialsSecret"],
        "TRUST_SECRET": publisher["trustSecret"], "KUBE_TOKEN_AUDIENCE": publisher["kubeTokenAudience"],
    }
    template = (HERE / "publisher.template.yaml").read_text()
    for key, value in variables.items():
        template = template.replace(f"@@{key}@@", value)
    deployment = unique(documents(template), "standalone publisher Deployment")
    config = {
        "enabled": True, "environment": "test", "route-namespace": gateway["routeNamespace"],
        "kubernetes": {"api-server": "https://kubernetes.default.svc", "ca-file": "/etc/stellar/tenant-kube/ca.crt",
                       "token-file": "/etc/stellar/tenant-kube/token"},
        "authority": {"url": f"https://{AUTHORITY_HOST}:18443/internal/v1/tenant-ingress/route-publications:resolve"},
        "receivers": {receiver: {"control-host": settings["controlHost"]}
                      for receiver, settings in parameters["receivers"].items()},
        "probe": {"gateway-addresses": gateway["addresses"]},
    }
    container = deployment["spec"]["template"]["spec"]["containers"][0]
    by_name(container["env"], "SPRING_APPLICATION_JSON")["value"] = json.dumps({
        "egon.cola.platform.tianquan.shoubing.projection.service-credentials-file":
            "/etc/stellar/tenant-service-credentials/service-credentials.json",
        "yuheng": {"admin": {"tenant-ingress-publisher": config}},
    }, separators=(",", ":"))
    launcher = {"spring": {"main": {"web-application-type": "none"},
                           "config": {"import": "file:/etc/stellar/tenant-publisher/application.yml"}}}
    startup = manifest("v1", "ConfigMap", gateway["routeNamespace"], PUBLISHER,
                       data={"tenant-entry-publisher.yml": yaml.safe_dump(launcher, sort_keys=False)})
    return [deployment, startup]


def render_desired(parameters):
    desired = json.loads((SPEC / "tenant-ingress.example.json").read_text())
    for tenant in desired["tenantIngress"]["tenants"]:
        settings = parameters["tenants"][tenant["code"]]
        tenant["name"] = settings["name"]
        tenant["provisioning"]["initialAdminSubject"] = settings["initialAdminSubject"]
    validation = Draft7Validator(json.loads((SPEC / "tenant-ingress.schema.json").read_text()))
    reject(not validation.is_valid(desired), "The filled desired document violates the frozen schema")
    return desired


def yaml_file(objects):
    return yaml.safe_dump_all(objects, sort_keys=False)


def render_bundle(parameters, existing_gateway, directory):
    prerequisites = documents((SPEC / "gateway-prerequisites.template.yaml").read_text())
    shared_services = documents((OVERLAYS / "shared/backend-services.yaml").read_text())
    route_namespace = parameters["gateway"]["routeNamespace"]
    ns = copy.deepcopy(unique([d for d in prerequisites if d["kind"] == "Namespace"], "route Namespace"))
    ns["metadata"]["name"] = route_namespace
    ns["metadata"].setdefault("labels", {}).update({
        "pod-security.kubernetes.io/enforce": "restricted",
        "pod-security.kubernetes.io/enforce-version": "v1.35",
        "security.egon.top/business-workload": "true",
        "workload.egon.top/environment": "test",
    })
    fragment = gateway_fragment(prerequisites, parameters)
    files = {
        "00-route-namespace.yaml": yaml_file([ns]),
        "10-access-and-policy.yaml": yaml_file(scoped_access(parameters, prerequisites, frozen_routes(), shared_services)),
        "20-backend-candidates.yaml": yaml_file(candidate_receivers(parameters, load_waves(), prerequisites, shared_services)),
        "30-static-candidates.yaml": yaml_file(render_static(parameters, directory)),
        "40-gateway-listener-fragment.yaml": yaml_file([fragment]),
        "50-publisher-candidate.yaml": yaml_file(render_publisher(parameters)),
        "60-two-tenant-desired.yaml": yaml_file([render_desired(parameters)]),
    }
    if existing_gateway is not None:
        addresses = parameters["gateway"]["addresses"]
        patch = render_gateway_patch(fragment, existing_gateway, addresses)
        files["40-gateway-listener.patch.json"] = json.dumps(patch, indent=2) + "\n"
    return files


def output_files(output, files):
    output.mkdir(mode=0o700)
    written = []
    try:
        for name, material in files.items():
            path = output / name
            path.touch(mode=0o600, exist_ok=False)
            written.append(path)
            path.write_text(material)
    except OSError:
        for path in written:
            path.unlink()
        output.rmdir()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parameters", required=True, type=Path, help="owner-only filled JSON")
    parser.add_argument("--output-dir", required=True, type=Path, help="new directory for private candidate outputs")
    parser.add_argument("--gateway-baseline", type=Path, help="optional owner-only Gateway JSON readback")
    args = parser.parse_args()
    try:
        reject(args.output_dir.exists() or args.output_dir.is_symlink(), "Use a new output directory")
        parameters = read_private(args.parameters)
        validate_parameters(parameters)
        existing = read_private(args.gateway_baseline) if args.gateway_baseline else None
        if args.gateway_baseline:
            reject(not isinstance(existing, dict), "Gateway readback must be a JSON object")
        with tempfile.TemporaryDirectory(prefix="tenant-entry-phase4b-render-") as scratch:
            bundle = render_bundle(parameters, existing, Path(scratch))
        output_files(args.output_dir, bundle)
    except Refusal as error:
        parser.exit(2, f"Candidate refused: {error}\n")
    except (OSError, KeyError, AttributeError, TypeError, ValueError, yaml.YAMLError, subprocess.TimeoutExpired):
        parser.exit(2, "Candidate could not be generated from the protected inputs and fixed local sources\n")
    print(f"Generated {len(bundle)} owner-only candidate files. No environment operations were performed.")


if __name__ == "__main__":
    main()
