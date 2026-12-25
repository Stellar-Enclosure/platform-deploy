#!/usr/bin/env python3
"""Offline behavior checks for the Phase 4B-Fix candidate."""
import copy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import runpy
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BASE_TEST = runpy.run_path(str(HERE.parent / "tenant-ingress-phase4b15/test_render.py"))
NOW = datetime(2026, 12, 3, 5, tzinfo=timezone.utc)
FIXTURE_SHA = "b7a9fb1978b0e44ff424a879c69cfb596dc726b41b54259532bcb0d0f800eadd"
RELEASE_REF = "platform-deploy/evidence/pve-test/2026-12-04-shoubing-mapper-bootfix/artifacts.json"


def fixture():
    parameters = BASE_TEST["fixture"]()
    parameters["receivers"]["SHOUBING"]["controlHost"] = "shoubing-tenant-entry-control.stellar-permission-test.svc.cluster.local"
    parameters["receivers"]["JIANSHEN"]["controlHost"] = "jianshen-tenant-entry-control.stellar-permission-test.svc.cluster.local"
    release = HERE.parents[2] / Path(RELEASE_REF).relative_to("platform-deploy")
    rows = {row["image"].rsplit("/", 1)[1].split("@")[0]: row
            for row in json.loads(release.read_text())["images"]}
    for role, previous in parameters["images"].items():
        repo = previous.rsplit("/", 1)[1].split("@")[0]
        parameters["images"][role] = rows[repo]["image"]
        if role in parameters["artifactDigests"]:
            parameters["artifactDigests"][role] = rows[repo]["jarSha256"]
    parameters["maintenance"]["artifactsRef"] = RELEASE_REF
    parameters["fix"] = {
        "legacyPermissionReadTimeout": "12s",
        "provisioningPhase": "STRUCTURAL_ONLY",
        "catalogGateExpiresAt": None,
        "catalogProfile": None,
        "tianshuConfigPublisherRuntimeSecret": "tianshu-tenant-entry-config-publisher-runtime",
    }
    return parameters


def waiting_fixture():
    parameters = fixture()
    for i, tenant in enumerate(parameters["tenants"].values(), 1):
        tenant["initialAdminSubject"] = f"opaque-test-subject-{i}"
    parameters["fix"].update(provisioningPhase="WAITING_CATALOG", catalogGateExpiresAt="2026-12-03T08:30:00Z")
    return parameters


def ready_fixture():
    parameters = waiting_fixture()
    templates = {
        app: {"templateVersion": "1", "businessCode": "xingyuan", "namespaceCode": "default",
              "expectedActiveRevision": "1", "roleName": title, "permissionCodes": [permission]}
        for app, title, permission in (("tianshu", "Tianshu Basic Viewer", "TIANSHU_READ"),
                                       ("yuheng", "Yuheng Basic Viewer", "yuheng:read"))
    }
    activations = []
    for i, tenant in enumerate(("test1", "test2"), 1):
        for app, producers in (("tianshu", ("tianshu-java",)), ("yuheng", ("yuheng-admin-java", "yuheng-web"))):
            activations.append({"bindingCode": tenant, "tenantId": str(i), "application": app,
                "scopeId": str(len(activations) + 1), "activeRevision": "1", "descriptorSha256": f"{i:064x}",
                "members": [{"producer": producer, "producerVersion": "1", "qualificationId": f"{tenant}-{producer}",
                             "readyReceiptSha256": "c" * 64, "qualificationReceiptSha256": "d" * 64}
                            for producer in producers]})
    parameters["fix"].update(provisioningPhase="AUTHORIZATION_READY",
                             catalogProfile={"templates": templates, "activations": activations, "profileDigest": FIXTURE_SHA})
    return parameters


class FixRenderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fix = runpy.run_path(os.environ.get("STELLAR_TEST_RENDERER", str(HERE / "render.py")))
        cls.docs = staticmethod(cls.fix.get("B15", cls.fix)["documents"])

    def render(self, parameters=None):
        parameters = parameters or fixture()
        self.fix["validate_parameters"](parameters, now=NOW)
        with tempfile.TemporaryDirectory(prefix="phase4b-fix-tests-") as temp:
            return self.fix["render_bundle"](parameters, BASE_TEST["TEST_CORE"]["gateway"](), Path(temp))

    def test_exact_control_service_and_no_old_service_or_selector_changes(self):
        result = self.render()
        independent = self.docs(result["21-entry-services-and-authority.yaml"])
        old_deployments = {
            d["metadata"]["name"]: d for d in BASE_TEST["CORE"]["load_waves"]() if d["kind"] == "Deployment"
        }
        candidate = {d["metadata"]["name"]: d for d in self.docs(result["20-stable-updates.yaml"])}
        self.assertEqual(len(candidate), 5)
        for host_app, workload, cpu, cpu_limit in (
            ("shoubing", "tianquan-shoubing-stable", "2020m", "2020m"),
            ("jianshen", "tianquan-jianshen", "220m", "1"),
        ):
            with self.subTest(workload=workload):
                name = f"{host_app}-tenant-entry-control"
                service, = [r for r in independent if r["kind"] == "Service" and r["metadata"]["name"] == name]
                self.assertEqual(service["spec"]["type"], "ClusterIP")
                self.assertEqual(service["spec"]["ports"], [{
                    "name": "https-owner", "port": 18443, "targetPort": 18443,
                    "protocol": "TCP", "appProtocol": "https",
                }])
                dep, old = candidate[workload], old_deployments[workload]
                self.assertEqual(dep["spec"]["selector"], old["spec"]["selector"])
                self.assertEqual(service["spec"]["selector"], dep["spec"]["selector"]["matchLabels"] | {
                    "stellar.io/entry-variant": "tenant-ingress",
                })
                spec = dep["spec"]["template"]["spec"]
                old_spec = old["spec"]["template"]["spec"]
                app = self.fix["B15"]["by_name"](spec["containers"], "application")
                old_app = self.fix["B15"]["by_name"](old_spec["containers"], "application")
                self.assertEqual(len(spec["containers"]), len(old_spec["containers"]))
                for probe in ("startupProbe", "readinessProbe", "livenessProbe"):
                    self.assertEqual(app[probe], old_app[probe])
                self.assertEqual(app["resources"]["requests"], {"cpu": cpu, "memory": "1088Mi"})
                self.assertEqual(app["resources"]["limits"], {"cpu": cpu_limit, "memory": "1088Mi"})
                config = json.loads(self.fix["B15"]["by_name"](app["env"], "SPRING_APPLICATION_JSON")["value"])
                prefix = f"egon.tianquan-{host_app}.tenant-ingress-owner-connector"
                self.assertTrue(config[f"{prefix}.enabled"])
                self.assertEqual(config[f"{prefix}.host"], f"{name}.stellar-permission-test.svc.cluster.local")
                self.assertEqual(config[f"{prefix}.ssl-bundle"], "tenant-entry-control")

    def test_18443_policy_partitions_allowed_from_denied(self):
        result = self.render()
        policies = [p for p in self.docs(result["10-access-and-policy.yaml"])
                    if p["metadata"]["name"] in ("shoubing-owner-https", "jianshen-owner-https")]
        self.assertEqual(len(policies), 2)
        key_ns = "k8s:io.kubernetes.pod.namespace"
        key_sa = "k8s:io.cilium.k8s.policy.serviceaccount"
        key_app = "k8s:app.kubernetes.io/name"
        key_release = "k8s:release"
        key_marker = "k8s:stellar.io/entry-variant"
        legitimate = [
            {key_ns: namespace, key_sa: app, key_app: app, key_release: "stable", key_marker: "tenant-ingress"}
            for namespace, app in (("stellar-platform-test", "tianshu-admin"),
                                   ("stellar-system-test", "tianshu-config-publisher"),
                                   ("stellar-permission-test", "tianquan-jianshen"))
        ]

        def matches(selector, source):
            if any(source.get(k) != v for k, v in selector.get("matchLabels", {}).items()):
                return False
            for expression in selector.get("matchExpressions", []):
                key = expression["key"]
                if expression["operator"] == "NotIn" and source.get(key) in expression["values"]:
                    return False
                if expression["operator"] == "Exists" and key not in source:
                    return False
                if expression["operator"] == "DoesNotExist" and key in source:
                    return False
            return True

        for policy in policies:
            spec = policy["spec"]
            self.assertEqual(spec["enableDefaultDeny"], {"ingress": False})
            allowed = spec["ingress"][0]["fromEndpoints"]
            denied = spec["ingressDeny"][0]["fromEndpoints"]
            self.assertEqual(len(allowed), 3 if policy["metadata"]["name"] == "shoubing-owner-https" else 1)
            for src in legitimate:
                should_match = len(allowed) == 3 or src[key_ns] == "stellar-system-test"
                self.assertIs(any(matches(a, src) for a in allowed), should_match)
                self.assertIs(any(matches(a, src) for a in denied), not should_match)
                for key in src:
                    for invalid in (src | {key: "unexpected"}, {k: v for k, v in src.items() if k != key}):
                        if key == key_ns and key not in invalid:
                            continue
                        self.assertFalse(any(matches(a, invalid) for a in allowed))
                        self.assertTrue(any(matches(a, invalid) for a in denied))
            for rule in spec["ingress"] + spec["ingressDeny"]:
                self.assertEqual(rule["toPorts"], [{"ports": [{"port": "18443", "protocol": "TCP"}]}])
            self.assertIn("remote-node", spec["ingressDeny"][1]["fromEntities"])
            self.assertNotIn("cluster", spec["ingressDeny"][1]["fromEntities"])

    def test_scheduler_exact_candidate_and_publisher_mount(self):
        result = self.render()
        promotion = {
            d["metadata"]["name"]: d for d in self.docs(result["promotions/wave-a/resources.yaml"])
            if d["kind"] == "Deployment"
        }
        for workload, nodes in (
            ("tianquan-shoubing-stable", ["worker01", "worker02"]),
            ("tianquan-jianshen", ["infra02", "worker01", "worker02"]),
        ):
            pod = promotion[workload]["spec"]["template"]["spec"]
            terms = pod["affinity"]["nodeAffinity"]["requiredDuringSchedulingIgnoredDuringExecution"]["nodeSelectorTerms"]
            expected = {"key": "kubernetes.io/hostname", "operator": "In", "values": nodes}
            self.assertTrue(all([e for e in term["matchExpressions"] if e["key"] == expected["key"]] == [expected]
                                for term in terms))
        static = [x for x in self.docs(result["30-static-candidates.yaml"]) if x["kind"] == "Deployment"]
        self.assertEqual(len(static), 4)
        for dep in static:
            pod = dep["spec"]["template"]["spec"]
            terms = pod["affinity"]["nodeAffinity"]["requiredDuringSchedulingIgnoredDuringExecution"]["nodeSelectorTerms"]
            self.assertTrue(all({"key": "kubernetes.io/hostname", "operator": "In", "values": ["infra02", "worker02"]}
                                in term["matchExpressions"] for term in terms))
        config_publisher = promotion["tianshu-config-publisher"]["spec"]["template"]["spec"]
        self.assertTrue(any(v.get("secret", {}).get("secretName") == fixture()["fix"]["tianshuConfigPublisherRuntimeSecret"]
                            for v in config_publisher["volumes"]))
        self.assertTrue(all(x["kind"] != "Secret" for x in self.docs(result["promotions/wave-a/resources.yaml"])))

    def test_fixture_cannot_supply_unready_or_guessed_profiles(self):
        params = fixture()
        for patch in (
            {"provisioningPhase": "WAITING_CATALOG"},
            {"provisioningPhase": "AUTHORIZATION_READY", "catalogGateExpiresAt": "2099-01-01T00:00:00Z"},
            {"catalogProfile": {"profileDigest": "0" * 64}},
            {"tianshuConfigPublisherRuntimeSecret": "use-a-different-secret"},
        ):
            altered = copy.deepcopy(params)
            altered["fix"].update(patch)
            with self.subTest(patch=patch), self.assertRaises(self.fix["Refusal"]):
                self.fix["validate_parameters"](altered)

    def test_catalog_waiting_and_ready_project_only_the_required_protocol(self):
        ready = ready_fixture()
        profile = ready["fix"]["catalogProfile"]
        self.assertEqual(self.fix["profile_digest"](profile["templates"]), FIXTURE_SHA)
        for parameters in (fixture(), waiting_fixture(), ready):
            objects = {obj["metadata"]["name"]: obj for obj in self.docs(self.render(parameters)["promotions/wave-a/resources.yaml"])
                       if obj["kind"] == "Deployment"}
            def settings(workload):
                pod = objects[workload]["spec"]["template"]["spec"]
                app = self.fix["B15"]["by_name"](pod["containers"], "application")
                return json.loads(self.fix["B15"]["by_name"](app["env"], "SPRING_APPLICATION_JSON")["value"])
            config_publisher = settings("tianshu-config-publisher")
            tian = self.fix["PROVISIONING"]
            gate = {key: value for key, value in config_publisher.items() if key.startswith(tian)}
            self.assertEqual(gate, {key: value for key, value in settings("tianshu-admin-stable").items()
                                    if key.startswith(tian)})
            phase = parameters["fix"]["provisioningPhase"]
            self.assertEqual(gate[f"{tian}.enabled"], phase != "STRUCTURAL_ONLY")
            self.assertEqual(gate.get(f"{tian}.catalog-gated-bindings"), None if phase == "STRUCTURAL_ONLY" else ["test1", "test2"])
            self.assertEqual(gate.get(f"{tian}.authorization-policy-profile-digest"), FIXTURE_SHA if phase == "AUTHORIZATION_READY" else None)
            prefix = "egon.tianquan-jianshen.tenant-ingress-provisioning.environments.test."
            jian = {key.removeprefix(prefix): value for key, value in settings("tianquan-jianshen").items()
                    if key.startswith(prefix)}
            if phase == "AUTHORIZATION_READY":
                self.assertEqual(jian["skip-default-role"], ["portal", "tianquan-jianshen"])
                self.assertEqual(jian["authority.origin"], "https://shoubing-tenant-entry-control.stellar-permission-test.svc.cluster.local:18443")
                self.assertEqual(jian["templates.tianshu.permission-codes"], ["TIANSHU_READ"])
                self.assertEqual(jian["templates.yuheng.permission-codes"], ["yuheng:read"])
            else:
                self.assertEqual(jian, {})

    def test_catalog_head_producer_and_scope_disagreement_refuse_ready(self):
        for failure in ("head", "producer", "qualification", "scope", "role", "cutoff"):
            parameters = ready_fixture()
            profile = parameters["fix"]["catalogProfile"]
            a, b, *_ = profile["activations"]
            if failure == "head":
                a["activeRevision"] = "2"
            if failure == "producer":
                a["members"][0]["producer"] = "yuheng-web"
            if failure == "qualification":
                a["members"][0]["qualificationId"] = b["members"][0]["qualificationId"]
            if failure == "scope":
                a["scopeId"] = b["scopeId"]
            if failure == "role":
                profile["templates"]["tianshu"]["roleName"] = "Drifted Viewer"
            if failure == "cutoff":
                parameters["fix"]["catalogGateExpiresAt"] = "2026-12-03T09:00:01Z"
            with self.subTest(failure=failure), self.assertRaises(self.fix["Refusal"]):
                self.fix["validate_parameters"](parameters, now=NOW)

    def test_legacy_snapshot_timeout_is_only_set_on_tianshu_stable(self):
        target = "egon.cola.platform.tianquan.jianshen.authorization.current-permission-read-timeout"
        default = "egon.cola.platform.tianquan.jianshen.authorization.timeout"
        for parameters in (fixture(), waiting_fixture(), ready_fixture()):
            result = self.render(parameters)
            for filename in ("20-stable-updates.yaml", "promotions/wave-a/resources.yaml",
                             "promotions/wave-b/resources.yaml", "promotions/wave-c/resources.yaml"):
                configured = []
                for obj in self.docs(result[filename]):
                    if obj["kind"] != "Deployment":
                        continue
                    for container in obj["spec"]["template"]["spec"]["containers"]:
                        settings = next((env["value"] for env in container.get("env", [])
                                         if env["name"] == "SPRING_APPLICATION_JSON"), "{}")
                        settings = json.loads(settings)
                        if target in settings:
                            configured.append((obj["metadata"]["name"], container["name"], settings[target]))
                            self.assertNotEqual(settings.get(default), "12s")
                expected = [("tianshu-admin-stable", "application", "12s")] if filename in (
                    "20-stable-updates.yaml", "promotions/wave-a/resources.yaml") else []
                self.assertEqual(configured, expected, filename)

            bindings = json.loads(result["62-fix-review.json"])["sealedLegacyPermissionBindings"]
            self.assertEqual(set(bindings), {"shoubing", "tianshu", "jianshen"})
            release = self.fix["image_records"](self.fix["SEALED_ARTIFACTS"])
            for role, binding in bindings.items():
                record = release[self.fix["B15"]["REPOSITORIES"][role]]
                self.assertEqual(binding["artifactDigest"], record["jarSha256"])
                self.assertEqual(binding["manifestDigest"], record["permissionManifestDigest"])
                self.assertEqual(binding["policyDigest"], record["permissionPolicyDigest"])
                self.assertEqual(binding["metadataDigest"], record["permissionMetadataDigest"])
                self.assertEqual(binding["fullManifestRawSha256"], record["permissionManifestRawSha256"])
                self.assertEqual(binding["aggregationReceiptSha256"], record["permissionReceiptSha256"])
                self.assertEqual(binding["sourceSha"], record["sourceSha"])
                self.assertIsNone(binding["producerVersion"])
                self.assertIsNone(binding["qualificationId"])

    def test_legacy_snapshot_release_rejects_wrong_budget_or_unsealed_images(self):
        for timeout in (None, "11s", "13s", "PT12S"):
            altered = fixture()
            if timeout is None:
                altered["fix"].pop("legacyPermissionReadTimeout")
            else:
                altered["fix"]["legacyPermissionReadTimeout"] = timeout
            with self.subTest(timeout=timeout), self.assertRaises(self.fix["Refusal"]):
                self.fix["validate_parameters"](altered, now=NOW)
        for role in ("shoubing", "tianshu", "jianshen", "tianshuWeb"):
            altered = fixture()
            altered["images"][role] = altered["images"][role].rsplit(":", 1)[0] + ":" + "f" * 64
            with self.subTest(role=role), self.assertRaisesRegex(self.fix["Refusal"], "sealed OCI"):
                self.fix["validate_parameters"](altered, now=NOW)
        altered = fixture()
        altered["maintenance"]["artifactsRef"] = "platform-deploy/evidence/pve-test/prior-release/artifacts.json"
        with self.assertRaisesRegex(self.fix["Refusal"], "protected release reference"):
            self.fix["validate_parameters"](altered, now=NOW)
        baseline = self.fix["image_records"](self.fix["BASELINE_ARTIFACTS"])["tianquan-shoubing-admin"]
        altered = fixture()
        altered["artifactDigests"]["shoubing"] = baseline["jarSha256"]
        with self.assertRaisesRegex(self.fix["Refusal"], "sealed executable JAR"):
            self.fix["validate_parameters"](altered, now=NOW)
        altered = fixture()
        altered["artifactDigests"]["tianshu"] = altered["images"]["tianshu"].rsplit(":", 1)[1]
        with self.assertRaisesRegex(self.fix["Refusal"], "independent of the OCI digest"):
            self.fix["validate_parameters"](altered, now=NOW)

    def test_one_shoubing_reseal_preserves_nine_records_and_requires_unassigned_full_bindings(self):
        old_path, new_path = self.fix["BASELINE_ARTIFACTS"], self.fix["SEALED_ARTIFACTS"]
        baseline = self.fix["image_records"](old_path)
        sealed = self.fix["image_records"](new_path)
        shoubing = "tianquan-shoubing-admin"
        self.assertEqual({repo for repo, row in sealed.items() if row["source"] == "newAdmin"}, {shoubing})
        for repo, row in sealed.items():
            if repo != shoubing:
                self.assertEqual(row, baseline[repo] | {"source": "reused"})

        validator = self.fix["validate_sealed_release"]
        previous = copy.deepcopy(baseline)
        previous[shoubing].pop("permissionPolicyDigest", None)
        previous[shoubing].pop("permissionMetadataDigest", None)
        records = {old_path: previous, new_path: sealed}
        parameters = fixture()
        with patch.dict(validator.__globals__, image_records=records.__getitem__):
            self.assertEqual(set(validator(parameters)), {"shoubing", "tianshu", "jianshen"})

        for repo, field, value, error in (
            ("tianshu-admin", "buildId", "altered-readback", "preserve nine full receipts"),
            (shoubing, "sourceSha", baseline[shoubing]["sourceSha"], "only the Shou Admin image"),
            (shoubing, "permissionPolicyDigest", None, "requires complete sealed FULL"),
            (shoubing, "producerVersion", 3, "unassigned live producerVersion/qualification"),
            (shoubing, "qualificationId", "unverified", "unassigned live producerVersion/qualification"),
        ):
            with self.subTest(repo=repo, field=field):
                changed = copy.deepcopy(sealed)
                if value is None:
                    changed[repo].pop(field)
                else:
                    changed[repo][field] = value
                records[new_path] = changed
                with patch.dict(validator.__globals__, image_records=records.__getitem__), self.assertRaisesRegex(
                        self.fix["Refusal"], error):
                    validator(parameters)

    def test_server_preview_request_scope_and_missing_namespace_are_exact(self):
        preview = runpy.run_path(str(HERE / "preview.py"))
        result = self.render()
        baseline = {"gateway": BASE_TEST["TEST_CORE"]["gateway"](), "routeNamespace": False,
                    "deployments.apps": [d for d in self.fix["CORE"]["load_waves"]() if d["kind"] == "Deployment"]}
        placements = {preview["identity"](obj): obj["spec"]["replicas"]
                      for wave in ("wave-a", "wave-b", "wave-c")
                      for obj in self.docs(result[f"promotions/{wave}/resources.yaml"]) if obj["kind"] == "Deployment"}
        for d in baseline["deployments.apps"]:
            d["metadata"].update(uid=d["metadata"]["name"], resourceVersion="999")
            d["spec"]["replicas"] = placements[preview["identity"](d)]
        submissions = preview["requests"](result, baseline)
        self.assertEqual(len([body for name, verb, body in submissions if verb == "replace"]), 11)
        self.assertEqual(len([body for name, verb, body in submissions if verb == "create"]), 52)
        self.assertEqual(len([body for name, verb, body in submissions if verb == "gateway-cas"]), 3)
        self.assertFalse(any(body.get("kind") in ("Secret", "Application", "HorizontalPodAutoscaler", "HTTPRoute", "Job")
                             for name, verb, body in submissions if verb != "gateway-cas"))
        same = preview["evaluate"]({}, [], baseline, copy.deepcopy(baseline))
        self.assertTrue(same["liveProtectedProjectionEqual"])
        self.assertTrue(same["noArgoOperationBeforeOrAfter"])
        self.assertFalse(preview["no_manual_sync"]({"applications": [{"operation": {"sync": {}}}]}))
        name, verb, body = next(entry for entry in submissions if entry[0].startswith("create/Role/stellar-tenant-entry-test/"))
        errors = {name: {"accepted": False, "object": None, "diagnostic": 'namespaces "stellar-tenant-entry-test" not found'}}
        absent = preview["evaluate"](errors, [(name, verb, body)], baseline, baseline)
        self.assertEqual(absent["totals"], {"create/namespaceNotFound": 1})

    def test_control_exact_adopt_stays_outside_the_two_qa_catalog_gate(self):
        parameters = ready_fixture()
        parameters["fix"]["controlEntry"] = {"identityTenantId": "119667689788309504", "catalogScopeId": "81000001"}
        result = self.render(parameters)
        baseline = self.render(ready_fixture())
        self.assertEqual(set(result) - set(baseline), {"60-three-tenant-desired.yaml"})
        self.assertEqual(set(baseline) - set(result), {"60-two-tenant-desired.yaml"})
        self.assertEqual({path for path in result.keys() & baseline.keys() if result[path] != baseline[path]},
                         {"10-access-and-policy.yaml", "62-fix-review.json"})
        self.assertNotIn("60-two-tenant-desired.yaml", result)
        desired, = self.docs(result["60-three-tenant-desired.yaml"])
        old = self.fix["CORE"]["render_desired"](parameters)
        entries = desired["tenantIngress"]["tenants"]
        self.assertEqual(entries[:2], old["tenantIngress"]["tenants"])
        self.assertEqual(entries[2], {"code": "control", "name": "Tianshu Control",
            "hostname": "control.stellar.k8s.internal.egon.top", "enabled": True,
            "provisioning": {"mode": "adopt", "identityTenantId": "119667689788309504"},
            "applications": ["portal", "tianshu"]})
        review = json.loads(result["62-fix-review.json"])
        self.assertEqual(review["reviewedAuthorizationProfileDigest"], FIXTURE_SHA)
        self.assertEqual((review["scopeCount"], review["qualificationCount"]), (4, 6))
        self.assertEqual(review["controlEntry"]["exactDnsNames"], [
            "control.stellar.k8s.internal.egon.top", "auth-control.stellar.k8s.internal.egon.top"])
        settings = self.fix["grow_provisioning_settings"](parameters["fix"])
        self.assertEqual(settings[f"{self.fix['PROVISIONING']}.catalog-gated-bindings"], ["test1", "test2"])
        self.assertEqual(parameters["fix"]["catalogProfile"]["templates"]["tianshu"]["permissionCodes"], ["TIANSHU_READ"])
        for value in ({"identityTenantId": "81000001", "catalogScopeId": "81000001"},
                      {"identityTenantId": "119667689788309504", "catalogScopeId": "81000002"},
                      parameters["fix"]["controlEntry"] | {"hostname": "other.stellar.k8s.internal.egon.top"},
                      {}, True):
            bad = copy.deepcopy(parameters)
            bad["fix"]["controlEntry"] = value
            with self.subTest(value=value), self.assertRaisesRegex(self.fix["Refusal"], "Control must adopt"):
                self.fix["validate_parameters"](bad, now=NOW)

    def test_control_admission_keeps_frozen_profiles_headers_and_two_qa_names(self):
        core = self.fix["CORE"]
        original, binding = core["admission"]("stellar-tenant-entry-test", core["frozen_routes"]())
        result = self.fix["project_control_admission"](original)
        before = original["spec"]["validations"]
        after = result["spec"]["validations"]
        self.assertEqual(result["spec"] | {"validations": before}, original["spec"])
        self.assertEqual(after[0], before[0])
        self.assertEqual(after[2:-1], before[2:])
        self.assertEqual(binding["spec"]["validationActions"], ["Deny"])
        old_name = self.fix["TWO_TENANT_ROUTE_NAME"]
        new_name = self.fix["CONTROL_ROUTE_NAME"]
        identity_guard = " && (variables.code == 'control' ? variables.identity == '119667689788309504' : " \
                         "variables.identity != '119667689788309504')"
        self.assertEqual(after[1]["expression"], before[1]["expression"].replace(old_name, new_name) + identity_guard)
        name_pattern = re.compile(new_name)
        for prefix, profiles in (("test1", ("entry", "portal", "jianshen", "yuheng", "tianshu", "auth")),
                                 ("test2", ("entry", "portal", "jianshen", "yuheng", "tianshu", "auth")),
                                 ("control", ("entry", "portal", "tianshu", "auth"))):
            for profile in profiles:
                self.assertIsNotNone(name_pattern.fullmatch(f"{prefix}-{profile}"))
        for name in ("control-jianshen", "control-yuheng", "auth-control", "control-auth-extra", "test3-auth", "xcontrol-auth"):
            self.assertIsNone(name_pattern.fullmatch(name))
        paths = {match["path"]["value"] for route in core["frozen_routes"]() for rule in route["spec"]["rules"]
                 for match in rule["matches"] if "/auth/oidc/child-popup/" in match["path"]["value"]}
        self.assertTrue(all(json.dumps(path) in after[-1]["expression"] for path in paths if "/tianshu/" not in path))
        self.assertTrue(all(json.dumps(path) not in after[-1]["expression"] for path in paths if "/tianshu/" in path))
        drift = copy.deepcopy(original)
        drift["spec"]["validations"][1]["expression"] = "true"
        with self.assertRaisesRegex(self.fix["Refusal"], "two-tenant route admission"):
            self.fix["project_control_admission"](drift)

    def test_control_shoubing_user_scope_projection_preserves_service_and_other_apps(self):
        apps = [{"app": name, "scopes": ["openid", "profile", f"{name}:entry"] + business,
                 "resource-uri": f"https://resources.example.invalid/{name}/api"}
                for name, business in (("portal", []), ("tianshu", ["TIANSHU_READ"]),
                                       ("tianquan-jianshen", []), ("yuheng", ["yuheng:read"]))]
        service = {"issuer": "https://service.example.invalid", "client-id": "existing-service", "scopes": ["existing-scope"]}
        test = {"environment": "test", "domain-suffix": "stellar.k8s.internal.egon.top", "applications": apps,
                "provisioning-callers": [service], "verification-callers": [service]}
        evergreen = {"environment": "example", "domain-suffix": "example.invalid", "applications": apps}
        runtime = {"egon": {"tianquan-shoubing": {"tenant-ingress-identity": {"environments": [evergreen, test]},
                    "oauth": {"token-service": {"port": 18120, "clients": [service]}}}}}
        baseline = copy.deepcopy(runtime)
        path = self.fix["project_control_runtime"]
        actual = path(runtime)
        self.assertEqual(runtime, baseline)
        expected = copy.deepcopy(runtime)
        test_entry = expected["egon"]["tianquan-shoubing"]["tenant-ingress-identity"]["environments"][1]
        actual_apps = test_entry["applications"] = copy.deepcopy(test_entry["applications"])
        actual_apps[1]["scopes"] = sorted([
            "openid", "profile", "tianshu:entry", "TIANSHU_READ", "TIANSHU_WRITE", "TIANSHU_PUBLISH", "TIANSHU_CACHE",
            "TIANSHU_I18N_READ", "TIANSHU_AI_READ", "TIANSHU_AI_WRITE", "TIANSHU_SI_READ", "TIANSHU_SI_WRITE"])
        self.assertEqual(actual, expected)
        for deviation in ([], ["openid", "profile", "tianshu:entry"], ["openid", "profile", "tianshu:entry", "*"],
                          ["openid", "profile", "tianshu:entry", "TIANSHU_READ", "TIANSHU_TENANT_INGRESS_PUBLISH"]):
            bad = copy.deepcopy(runtime)
            bad_test = bad["egon"]["tianquan-shoubing"]["tenant-ingress-identity"]["environments"][1]
            bad_test["applications"][1]["scopes"] = deviation
            with self.subTest(scopes=deviation), self.assertRaisesRegex(self.fix["Refusal"], "starting scopes"):
                path(bad)


if __name__ == "__main__":
    unittest.main(verbosity=2)
