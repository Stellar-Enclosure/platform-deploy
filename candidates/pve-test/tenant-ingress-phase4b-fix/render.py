#!/usr/bin/env python3
"""Build a protected Phase 4B-Fix candidate from the accepted stable renderer."""
import argparse
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import tempfile

import yaml

HERE = Path(__file__).resolve().parent
B15 = runpy.run_path(str(HERE.parent / "tenant-ingress-phase4b15/render.py"))
CORE = B15["CORE"]
Refusal, reject = CORE["Refusal"], CORE["reject"]
APP, MARKER = B15["APP"], B15["MARKER"]
PERMISSION = "stellar-permission-test"
PUBLISHER_SECRET = "tianshu-tenant-entry-config-publisher-runtime"
OWNER_SERVICES = {"SHOUBING": "shoubing-tenant-entry-control", "JIANSHEN": "jianshen-tenant-entry-control"}
SCHEDULING = {
    "tianquan-shoubing-stable": ["worker01", "worker02"],
    "tianquan-jianshen": ["infra02", "worker01", "worker02"],
}
APPS = {"tianshu": "TIANSHU_READ", "yuheng": "yuheng:read"}
SKIP = ["portal", "tianquan-jianshen"]
TWO_TENANTS = ["test1", "test2"]
CONTROL_DOMAIN = "stellar.k8s.internal.egon.top"
CONTROL_ENTRY = {"identityTenantId": "119667689788309504", "catalogScopeId": "81000001"}
CONTROL_HOSTS = (f"control.{CONTROL_DOMAIN}", f"auth-control.{CONTROL_DOMAIN}")
CONTROL_APPS = ("portal", "tianshu")
TIANSHU_PROTOCOL_SCOPES = ("openid", "profile", "tianshu:entry")
TIANSHU_USER_SCOPES = (
    "TIANSHU_READ", "TIANSHU_WRITE", "TIANSHU_PUBLISH", "TIANSHU_CACHE", "TIANSHU_I18N_READ",
    "TIANSHU_AI_READ", "TIANSHU_AI_WRITE", "TIANSHU_SI_READ", "TIANSHU_SI_WRITE",
)
ROUTE_POLICY = "stellar-pve-test-tenant-entry-routes"
TWO_TENANT_ROUTE_NAME = "^(test1|test2)-(entry|portal|jianshen|yuheng|tianshu|auth)$"
CONTROL_ROUTE_NAME = "^((test1|test2)-(entry|portal|jianshen|yuheng|tianshu|auth)|control-(entry|portal|tianshu|auth))$"
CONTROL_UNPUBLISHED_POPUPS = (
    "/auth/oidc/child-popup/tianquan-jianshen/jianshen-path-v1",
    "/auth/oidc/child-popup/yuheng/yuheng-path-v1",
    "/portal/auth/oidc/child-popup/tianquan-jianshen/jianshen-path-v1",
    "/portal/auth/oidc/child-popup/yuheng/yuheng-path-v1",
)
TARGET_PRODUCERS = {"tianshu": {"tianshu-java"}, "yuheng": {"yuheng-admin-java", "yuheng-web"}}
NS_KEY = "k8s:io.kubernetes.pod.namespace"
SA_KEY = "k8s:io.cilium.k8s.policy.serviceaccount"
APP_KEY = f"k8s:{APP}"
RELEASE_KEY = "k8s:release"
MARKER_KEY = f"k8s:{MARKER}"
PROVISIONING = "egon.cola.component.tianshu.tenant-ingress.provisioning"
LEGACY_PERMISSION_TIMEOUT = "egon.cola.platform.tianquan.jianshen.authorization.current-permission-read-timeout"
RELEASE_EVIDENCE = HERE.parents[2] / "evidence/pve-test"
BASELINE_ARTIFACTS = RELEASE_EVIDENCE / "2026-12-03-legacy-permission-snapshot-fix/artifacts.json"
SEALED_ARTIFACTS = RELEASE_EVIDENCE / "2026-12-04-shoubing-mapper-bootfix/artifacts.json"
RESEALED = {"shoubing"}
FULL_ADMINS = {"shoubing", "jianshen", "tianshu"}
ARTIFACTS_REF = "platform-deploy/evidence/pve-test/2026-12-04-shoubing-mapper-bootfix/artifacts.json"


def owner_host(receiver):
    return f"{OWNER_SERVICES[receiver]}.{PERMISSION}.svc.cluster.local"


def exact_keys(value, keys, label):
    reject(not isinstance(value, dict) or set(value) != set(keys.split()), f"{label} requires exactly its declared fields")


def sha(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[a-f0-9]{64}", value))


def positive_decimal(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[1-9][0-9]{0,18}", value)) and int(value) <= 2**63 - 1


def project_control_runtime(runtime):
    """Update only the known test-environment USER scope template in the protected Shoubing YAML."""
    egon = runtime["egon"]
    shoubing = egon["tianquan-shoubing"]
    identity = shoubing["tenant-ingress-identity"]
    environments = identity["environments"]
    test_index = CORE["unique"]([i for i, item in enumerate(environments) if item["environment"] == "test"],
                               "Shoubing test environment")
    target = environments[test_index]
    reject(target["domain-suffix"] != CONTROL_DOMAIN,
           "The Shoubing USER template requires the exact test environment")
    apps = target["applications"]
    reject(len(apps) != 4 or {item["app"] for item in apps} != {*SKIP, *APPS},
           "The Shoubing USER template requires the four approved application entries")
    app_index = next(i for i, item in enumerate(apps) if item["app"] == "tianshu")
    tianshu = apps[app_index]
    baseline_scopes = {*TIANSHU_PROTOCOL_SCOPES, "TIANSHU_READ"}
    scopes = tianshu["scopes"]
    reject(not isinstance(scopes, list) or len(scopes) != len(baseline_scopes) or set(scopes) != baseline_scopes,
           "The Shoubing Tianshu USER template does not match the approved starting scopes")
    apps = list(apps)
    apps[app_index] = tianshu | {"scopes": sorted((*TIANSHU_PROTOCOL_SCOPES, *TIANSHU_USER_SCOPES))}
    environments = list(environments)
    environments[test_index] = target | {"applications": apps}
    identity = identity | {"environments": environments}
    shoubing = shoubing | {"tenant-ingress-identity": identity}
    egon = egon | {"tianquan-shoubing": shoubing}
    return deepcopy(runtime | {"egon": egon})


def project_control_admission(policy):
    """Add only the adopted identity's four exact route names to the original fail-closed policy."""
    updated = deepcopy(policy)
    spec = updated["spec"]
    reject(updated["apiVersion"] != "admissionregistration.k8s.io/v1"
           or updated["kind"] != "ValidatingAdmissionPolicy"
           or updated["metadata"]["name"] != ROUTE_POLICY or spec["failurePolicy"] != "Fail",
           "Control requires the approved route admission policy")
    original_match = f"variables.route.metadata.name.matches('{TWO_TENANT_ROUTE_NAME}')"
    row = CORE["unique"]([row for row in spec["validations"] if original_match in row["expression"]],
                         "two-tenant route admission condition")
    expression = row["expression"]
    reject(expression.count(original_match) != 1 or "variables.identity.matches(" not in expression
           or "variables.route.spec.hostnames[0] ==" not in expression,
           "Control requires the original exact hostname and identity conditions")
    identity = CONTROL_ENTRY["identityTenantId"]
    row["expression"] = expression.replace(original_match,
        f"variables.route.metadata.name.matches('{CONTROL_ROUTE_NAME}')") + (
        f" && (variables.code == 'control' ? variables.identity == '{identity}' : variables.identity != '{identity}')")
    unavailable = json.dumps(CONTROL_UNPUBLISHED_POPUPS)
    spec["validations"].append({
        "expression": "request.operation == 'DELETE' || variables.code != 'control' || "
                      "(has(object.spec.rules) && object.spec.rules.all(r, has(r.matches) && "
                      "r.matches.all(m, has(m.path) && has(m.path.value) && "
                      f"!(m.path.value in {unavailable}))))",
        "message": "Control does not publish JianShen or Yuheng child popup routes.",
    })
    return updated


def project_control_desired(desired):
    updated = deepcopy(desired)
    ingress = updated["tenantIngress"]
    tenants = ingress["tenants"]
    reject(len(tenants) != len(TWO_TENANTS) or {item["code"] for item in tenants} != set(TWO_TENANTS)
           or any(item["provisioning"]["mode"] != "create" or item["hostname"] != f"{item['code']}.{CONTROL_DOMAIN}"
                  or set(item["applications"]) != {*SKIP, *APPS} for item in tenants),
           "The control candidate requires the two reviewed CREATE entries")
    tenants.append({"code": "control", "name": "Tianshu Control", "hostname": CONTROL_HOSTS[0], "enabled": True,
                    "provisioning": {"mode": "adopt", "identityTenantId": CONTROL_ENTRY["identityTenantId"]},
                    "applications": list(CONTROL_APPS)})
    schema = json.loads((CORE["SPEC"] / "tenant-ingress.schema.json").read_text())
    reject(not CORE["Draft7Validator"](schema).is_valid(updated),
           "The control desired document violates the frozen tenant ingress schema")
    return updated


def profile_digest(templates):
    entries = [{"application": app, "policy": "SKIP_DEFAULT_ROLE", "policyVersion": "1"} for app in SKIP]
    for app, template in templates.items():
        entries.append({
            "application": app, "policy": "DEFAULT_ROLE",
            **template,
            "permissionCodes": sorted(template["permissionCodes"]),
        })
    canonical = json.dumps({
        "schemaVersion": 2, "environment": "test", "applications": sorted(entries, key=lambda x: x["application"]),
    }, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def validate_catalog_profile(profile):
    exact_keys(profile, "templates activations profileDigest", "catalogProfile")
    exact_keys(profile["templates"], "tianshu yuheng", "catalogProfile.templates")
    templates = profile["templates"]
    for app, template in templates.items():
        exact_keys(template, "templateVersion businessCode namespaceCode expectedActiveRevision roleName permissionCodes", "Owner template")
        reject(not positive_decimal(template["templateVersion"]) or not positive_decimal(template["expectedActiveRevision"]),
               "Template version and real active head revision must be positive canonical long strings")
        for key in ("businessCode", "namespaceCode"):
            value = template[key]
            reject(not isinstance(value, str) or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", value) is None,
                   "Template scope code is malformed")
        name = template["roleName"]
        reject(not isinstance(name, str) or len(name) > 128 or not name.strip() or name != name.strip()
               or any(ord(ch) < 32 for ch in name), "Template role name is malformed")
        reject(template["permissionCodes"] != [APPS[app]], "Only the approved exact basis permission may be assigned")
    digest = profile_digest(templates)
    reject(profile["profileDigest"] != digest, "Catalog profile SHA-256 does not match the complete canonical template policy")
    activations = profile["activations"]
    reject(not isinstance(activations, list) or len(activations) != 4, "Four actual target scope activation receipts are required")
    targets = set()
    scope_ids, quals, tenant_ids = set(), set(), {}
    for activation in activations:
        exact_keys(activation, "bindingCode tenantId application scopeId activeRevision descriptorSha256 members", "Target receipt")
        tenant, app = activation["bindingCode"], activation["application"]
        reject(tenant not in TWO_TENANTS or app not in APPS or (tenant, app) in targets, "Target receipt has a wrong or duplicated scope")
        targets.add((tenant, app))
        scope_id, tenant_id = activation["scopeId"], activation["tenantId"]
        reject(not positive_decimal(scope_id) or scope_id in scope_ids or not positive_decimal(tenant_id),
               "A target receipt must identify an independent real target scope")
        scope_ids.add(scope_id)
        reject(tenant_ids.setdefault(tenant, tenant_id) != tenant_id, "A binding has inconsistent verified tenant identities")
        reject(activation["activeRevision"] != templates[app]["expectedActiveRevision"]
               or not sha(activation["descriptorSha256"]), "Target head readback disagrees with the policy template")
        members = activation["members"]
        reject(not isinstance(members, list) or len(members) != len(TARGET_PRODUCERS[app]),
               "Target receipt must prove the full approved producer set")
        seen = set()
        for member in members:
            exact_keys(member, "producer producerVersion readyReceiptSha256 qualificationId qualificationReceiptSha256", "Target member")
            producer = member["producer"]
            reject(producer not in TARGET_PRODUCERS[app] or producer in seen or not positive_decimal(member["producerVersion"]),
                   "Unexpected or duplicate target producer")
            seen.add(producer)
            qualification = member["qualificationId"]
            reject(not isinstance(qualification, str) or not qualification or len(qualification) > 128 or qualification in quals
                   or any(ord(ch) < 33 for ch in qualification) or not sha(member["readyReceiptSha256"])
                   or not sha(member["qualificationReceiptSha256"]), "Target requires unique observed READY and qualification receipts")
            quals.add(qualification)
    reject(len(set(tenant_ids.values())) != 2, "The two binding codes must have different real tenant identities")


def image_records(path):
    report = json.loads(path.read_text(), object_pairs_hook=CORE["unique_json"])
    records = {}
    for record in report["images"]:
        reference = record["image"]
        repository, digest = reference.rsplit("/", 1)[1].split("@")
        reject(repository in records or digest != record["ociManifestDigest"],
               "Sealed OCI receipt has a duplicate role or digest mismatch")
        records[repository] = record
    reject(set(records) != set(B15["REPOSITORIES"].values()), "Sealed receipt must bind all ten reviewed image roles")
    return records


def validate_sealed_release(parameters):
    baseline, sealed = image_records(BASELINE_ARTIFACTS), image_records(SEALED_ARTIFACTS)
    bindings = {}
    for role, repository in B15["REPOSITORIES"].items():
        previous, current = baseline[repository], sealed[repository]
        resealed = role in RESEALED
        reject(current["source"] != ("newAdmin" if resealed else "reused")
               or (previous["image"] == current["image"]) == resealed
               or resealed and previous["sourceSha"] == current["sourceSha"]
               or not resealed and {key: value for key, value in previous.items() if key != "source"}
               != {key: value for key, value in current.items() if key != "source"},
               "Sealed release must replace only the Shou Admin image and preserve nine full receipts")
        reject(parameters["images"][role] != current["image"], f"images.{role} does not match the sealed OCI receipt")
        if role in parameters["artifactDigests"]:
            jar = current["jarSha256"]
            reject(not sha(jar) or current["executableJarSha256"] != jar
                   or (previous["jarSha256"] == jar) == resealed
                   or parameters["artifactDigests"][role] != jar,
                   f"artifactDigests.{role} does not match the sealed executable JAR receipt")
        if role in FULL_ADMINS:
            digests = {
                "manifestDigest": current.get("permissionManifestDigest"),
                "policyDigest": current.get("permissionPolicyDigest"),
                "metadataDigest": current.get("permissionMetadataDigest"),
                "fullManifestRawSha256": current.get("permissionManifestRawSha256"),
                "aggregationReceiptSha256": current.get("permissionReceiptSha256"),
            }
            reject(not re.fullmatch(r"[0-9a-f]{40}", current["sourceSha"]) or not all(map(sha, digests.values()))
                   or current.get("producerVersion") is not None or current.get("qualificationId") is not None,
                   f"{role} requires complete sealed FULL and unassigned live producerVersion/qualification")
            bindings[role] = {
                "image": current["image"], "artifactDigest": current["jarSha256"], "sourceSha": current["sourceSha"],
                **digests, "producerVersion": None, "qualificationId": None,
            }
    return bindings


def validate_parameters(parameters, now=None):
    base = {k: v for k, v in parameters.items() if k != "fix"}
    B15["validate_parameters"](base)
    fix = parameters.get("fix")
    required_fix = "provisioningPhase catalogGateExpiresAt catalogProfile tianshuConfigPublisherRuntimeSecret legacyPermissionReadTimeout"
    exact_keys(fix, required_fix + (" controlEntry" if isinstance(fix, dict) and "controlEntry" in fix else ""), "Fix")
    control = fix.get("controlEntry")
    reject(control is not None and control != CONTROL_ENTRY,
           "Control must adopt the reviewed existing identity tenant and catalog scope")
    reject(fix["legacyPermissionReadTimeout"] != "12s", "The legacy Tian Admin target read budget is exactly 12s")
    reject(parameters["maintenance"]["artifactsRef"] != ARTIFACTS_REF, "The protected release reference must match the sealed candidate receipt")
    validate_sealed_release(parameters)
    reject(parameters["gateway"]["routeNamespace"] != "stellar-tenant-entry-test"
           or set(parameters["tenants"]) != set(TWO_TENANTS), "Fix is limited to the reviewed route namespace and test1/test2")
    reject(fix["tianshuConfigPublisherRuntimeSecret"] != PUBLISHER_SECRET, "Publisher must use the approved protected runtime mount")
    for receiver in OWNER_SERVICES:
        reject(parameters["receivers"][receiver]["controlHost"] != owner_host(receiver),
               "18443 Service FQDN must match the already reviewed control TLS SAN")
    phase = fix["provisioningPhase"]
    reject(phase not in ("STRUCTURAL_ONLY", "WAITING_CATALOG", "AUTHORIZATION_READY"), "Invalid Fix provisioning phase")
    expires, profile = fix["catalogGateExpiresAt"], fix["catalogProfile"]
    if phase == "STRUCTURAL_ONLY":
        reject(expires is not None or profile is not None, "Structural preflight cannot bind an approval deadline or live profile")
        return
    reject(not isinstance(expires, str) or re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", expires) is None,
           "A reviewed B2 cutoff is required as a UTC instant")
    try:
        expiry = datetime.fromisoformat(expires.replace("Z", "+00:00"))
    except ValueError as failure:
        raise Refusal("B2 cutoff is not a real UTC instant") from failure
    now = now or datetime.now(timezone.utc)
    reject(not now < expiry <= now + timedelta(hours=4), "B2 cutoff is expired or more than four hours away")
    reject(any(re.search(r"(?:^|[-_])(?:fixture|synthetic|dryrun)(?:$|[-_])",
                         parameters["tenants"][code]["initialAdminSubject"], re.IGNORECASE) for code in TWO_TENANTS),
           "A real protected initial subject is required for runtime phases")
    if phase == "WAITING_CATALOG":
        reject(profile is not None, "The waiting phase must not contain guessed policy facts")
        return
    validate_catalog_profile(profile)


def port():
    return CORE["cilium_port"](18443)


def application_selector(namespace, name):
    return {NS_KEY: namespace, SA_KEY: name, APP_KEY: name, RELEASE_KEY: "stable", MARKER_KEY: "tenant-ingress"}


def outside_callers(callers):
    namespace_values = [caller[NS_KEY] for caller in callers]
    selectors = [{"matchExpressions": [{"key": NS_KEY, "operator": "Exists"},
                                       CORE["excluded_labels"](NS_KEY, *namespace_values)]}]
    for caller in callers:
        matched = {NS_KEY: caller[NS_KEY]}
        for key in (SA_KEY, APP_KEY, RELEASE_KEY, MARKER_KEY):
            selectors.append({"matchLabels": dict(matched),
                              "matchExpressions": [CORE["excluded_labels"](key, caller[key])]})
            matched[key] = caller[key]
    return selectors


def owner_objects():
    provision = application_selector("stellar-platform-test", "tianshu-admin")
    config = application_selector("stellar-system-test", "tianshu-config-publisher")
    verify = application_selector(PERMISSION, "tianquan-jianshen")
    services, policies = [], []
    for receiver, callers in (("SHOUBING", [provision, config, verify]), ("JIANSHEN", [config])):
        app = f"tianquan-{receiver.lower()}"
        selector = {APP: app, "release": "stable", MARKER: "tenant-ingress"}
        services.append(CORE["manifest"]("v1", "Service", PERMISSION, OWNER_SERVICES[receiver], spec={
            "type": "ClusterIP", "selector": selector, "ports": [{
                "name": "https-owner", "port": 18443, "targetPort": 18443, "protocol": "TCP", "appProtocol": "https",
            }],
        }))
        policies.append(CORE["manifest"]("cilium.io/v2", "CiliumNetworkPolicy", PERMISSION,
            f"{receiver.lower()}-owner-https", spec={
                "endpointSelector": {"matchLabels": {f"k8s:{key}": value for key, value in selector.items()}},
                "enableDefaultDeny": {"ingress": False},
                "ingress": [{"fromEndpoints": [{"matchLabels": caller} for caller in callers], "toPorts": port()}],
                "ingressDeny": [
                    {"fromEndpoints": outside_callers(callers), "toPorts": port()},
                    {"fromEntities": ["ingress", "world", "host", "remote-node", "kube-apiserver", "unmanaged", "init", "health"],
                     "toPorts": port()},
                ],
            }))
    return services, policies


def pin_hosts(pod, nodes):
    terms = pod["affinity"]["nodeAffinity"]["requiredDuringSchedulingIgnoredDuringExecution"]["nodeSelectorTerms"]
    reject(not terms, "Candidate nodeSelectorTerms are absent")
    for term in terms:
        expressions = term["matchExpressions"]
        old_rules = [rule for rule in expressions if rule["key"] == "kubernetes.io/hostname"]
        reject(old_rules not in ([], [{"key": "kubernetes.io/hostname", "operator": "NotIn", "values": ["infra01"]}]),
               "New hostname placement requires re-review")
        term["matchExpressions"] = [rule for rule in expressions if rule["key"] != "kubernetes.io/hostname"]
        term["matchExpressions"].append({"key": "kubernetes.io/hostname", "operator": "In", "values": nodes})


def configure_owner(app, receiver):
    reject(any(p["containerPort"] == 18443 for p in app["ports"]), "Owner connector port already present")
    app["ports"].append({"name": "https-owner", "containerPort": 18443, "protocol": "TCP"})
    baseline_cpu = {"SHOUBING": ("2", "2"), "JIANSHEN": ("200m", "1")}[receiver]
    for key, cpu in zip(("requests", "limits"), baseline_cpu):
        resources = app["resources"][key]
        expected_cpu = (cpu, "2000m") if cpu == "2" else (cpu, "1000m") if cpu == "1" else (cpu,)
        reject(str(resources["cpu"]) not in expected_cpu or resources["memory"] != "1Gi", "Reviewed JVM resource baseline drifted")
        resources["memory"] = "1088Mi"
        resources["cpu"] = "2020m" if receiver == "SHOUBING" else ("220m" if key == "requests" else "1")
    CORE["spring_config"](app, {f"egon.tianquan-{receiver.lower()}.tenant-ingress-owner-connector": {
        "enabled": True, "host": owner_host(receiver), "ssl-bundle": CORE["TLS_BUNDLE"],
    }})


def grow_provisioning_settings(fix):
    settings = {
        f"{PROVISIONING}.enabled": fix["provisioningPhase"] != "STRUCTURAL_ONLY",
        f"{PROVISIONING}.identity-endpoint.url":
            f"https://{owner_host('SHOUBING')}:18443/internal/v1/tenant-ingress/identity-provisions:execute",
        f"{PROVISIONING}.authorization-endpoint.url":
            f"https://{owner_host('JIANSHEN')}:18443/internal/v1/tenant-ingress/authorization-provisions:execute",
    }
    if fix["provisioningPhase"] != "STRUCTURAL_ONLY":
        settings |= {f"{PROVISIONING}.catalog-gated-bindings": TWO_TENANTS,
                     f"{PROVISIONING}.catalog-gate-expires-at": fix["catalogGateExpiresAt"]}
    if fix["catalogProfile"]:
        settings[f"{PROVISIONING}.authorization-policy-profile-digest"] = fix["catalogProfile"]["profileDigest"]
    return settings


def configure_workload(deployment, fix):
    name = deployment["metadata"]["name"]
    if name not in {"tianquan-shoubing-stable", "tianquan-jianshen", "tianshu-admin-stable", "tianshu-config-publisher"}:
        return
    pod = deployment["spec"]["template"]["spec"]
    app = B15["by_name"](pod["containers"], "application")
    if name in SCHEDULING:
        receiver = "SHOUBING" if name == "tianquan-shoubing-stable" else "JIANSHEN"
        configure_owner(app, receiver)
        pin_hosts(pod, SCHEDULING[name])
        if receiver == "JIANSHEN" and fix["catalogProfile"]:
            config = {"skip-default-role": SKIP, "authority": {"origin": f"https://{owner_host('SHOUBING')}:18443"}}
            config["templates"] = {
                application: {
                    "version": int(template["templateVersion"]), "business-code": template["businessCode"],
                    "namespace-code": template["namespaceCode"], "expected-active-revision": int(template["expectedActiveRevision"]),
                    "role-name": template["roleName"], "permission-codes": template["permissionCodes"],
                } for application, template in fix["catalogProfile"]["templates"].items()
            }
            CORE["spring_config"](app, {"egon.tianquan-jianshen.tenant-ingress-provisioning.environments.test": config})
        return
    if name == "tianshu-config-publisher":
        deployment["spec"]["template"]["metadata"]["labels"][MARKER] = "tenant-ingress"
        mount = "/etc/stellar/tenant-receiver"
        CORE["tls_mount"](pod, app, "tenant-receiver-runtime", PUBLISHER_SECRET, mount)
        additional = B15["by_name"](app["env"], "SPRING_CONFIG_ADDITIONAL_LOCATION")
        additional["value"] += f",file:{mount}/application.yml"
    settings = grow_provisioning_settings(fix)
    if name == "tianshu-admin-stable":
        reject(deployment["metadata"]["namespace"] != "stellar-platform-test", "Unexpected Tian Admin deployment namespace")
        settings[LEGACY_PERMISSION_TIMEOUT] = fix["legacyPermissionReadTimeout"]
    CORE["spring_config"](app, settings)


def render_bundle(parameters, baseline, scratch):
    base = {k: v for k, v in parameters.items() if k != "fix"}
    files = B15["render_bundle"](base, baseline, scratch)
    fix = parameters["fix"]
    for path in ("20-stable-updates.yaml", "promotions/wave-a/resources.yaml"):
        docs = B15["documents"](files[path])
        for obj in docs:
            if obj["kind"] == "Deployment":
                configure_workload(obj, fix)
        files[path] = B15["yaml_file"](docs)
    path = "30-static-candidates.yaml"
    docs = B15["documents"](files[path])
    for dep in docs:
        if dep["kind"] == "Deployment":
            pin_hosts(dep["spec"]["template"]["spec"], ["infra02", "worker02"])
    files[path] = B15["yaml_file"](docs)
    services, policies = owner_objects()
    for filename, objects in (("10-access-and-policy.yaml", policies), ("21-entry-services-and-authority.yaml", services)):
        prior = B15["documents"](files[filename])
        keys = {(obj["kind"], B15["object_key"](obj)) for obj in prior}
        reject(any((obj["kind"], B15["object_key"](obj)) in keys for obj in objects), "The new owner resource identity overlaps existing candidate")
        files[filename] = B15["yaml_file"](prior + objects)
    control_review = None
    if fix.get("controlEntry") is not None:
        access_file = "10-access-and-policy.yaml"
        access = B15["documents"](files[access_file])
        policy_index = CORE["unique"]([i for i, item in enumerate(access)
            if item["kind"] == "ValidatingAdmissionPolicy" and item["metadata"]["name"] == ROUTE_POLICY],
            "tenant entry ValidatingAdmissionPolicy")
        access[policy_index] = project_control_admission(access[policy_index])
        files[access_file] = B15["yaml_file"](access)
        desired = CORE["unique"](B15["documents"](files.pop("60-two-tenant-desired.yaml")), "two-tenant desired document")
        files["60-three-tenant-desired.yaml"] = B15["yaml_file"]([project_control_desired(desired)])
        control_review = {**CONTROL_ENTRY, "exactDnsNames": list(CONTROL_HOSTS), "applications": list(CONTROL_APPS),
                          "tianshuProtocolScopes": list(TIANSHU_PROTOCOL_SCOPES), "tianshuUserScopes": list(TIANSHU_USER_SCOPES)}
    files["62-fix-review.json"] = json.dumps({
        "phase": fix["provisioningPhase"], "serverDryRunOnly": fix["provisioningPhase"] == "STRUCTURAL_ONLY",
        "provisioningGateIsOperationalRuntimeFact": False,
        "approvedMigrationOfExistingPod": {"deployment": "tianquan-jianshen", "from": "infra01", "to": "worker02"},
        "ownerServices": OWNER_SERVICES, "ownerTlsContainerRequestsPerPod": {"cpu": "20m", "memory": "64Mi"},
        "extraOwnerPods": 0, "extraOwnerPgPools": 0, "scopeCount": 4, "qualificationCount": 6,
        "sealedLegacyPermissionBindings": validate_sealed_release(parameters),
        "legacyPermissionRead": {"deployment": "stellar-platform-test/tianshu-admin-stable", "method": "GET",
                                 "path": "/api/v1/authorization/effective-permissions",
                                 "budget": fix["legacyPermissionReadTimeout"]},
        "catalogGateExpiresAt": fix["catalogGateExpiresAt"],
        "reviewedAuthorizationProfileDigest": (fix["catalogProfile"] or {}).get("profileDigest"),
        **({"controlEntry": control_review} if control_review is not None else {}),
    }, indent=2) + "\n"
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parameters", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--gateway-baseline", type=Path)
    args = parser.parse_args()
    try:
        output = args.output_dir
        reject(output.exists() or output.is_symlink() or output.resolve().is_relative_to(B15["WORKSPACE"]),
               "Use a new output directory outside the workspace")
        parameters = B15["read_private"](args.parameters)
        validate_parameters(parameters)
        baseline = B15["read_private"](args.gateway_baseline) if args.gateway_baseline else None
        reject(args.gateway_baseline and not isinstance(baseline, dict), "Gateway baseline must be a JSON object")
        with tempfile.TemporaryDirectory(prefix="tenant-entry-fix-render-") as scratch:
            B15["output_files"](output, render_bundle(parameters, baseline, Path(scratch)))
    except Refusal as failure:
        parser.exit(2, f"Candidate refused: {failure}\n")
    except (OSError, KeyError, AttributeError, TypeError, ValueError, yaml.YAMLError, subprocess.TimeoutExpired):
        parser.exit(2, "Candidate could not be generated from the protected inputs and fixed local sources\n")
    print("Generated owner-only Phase 4B-Fix candidates without environment writes.")


if __name__ == "__main__":
    main()
