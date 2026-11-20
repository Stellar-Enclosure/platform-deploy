from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]


class WorkloadReleaseSetTest(unittest.TestCase):
    def test_release_set_rejects_unregistered_staging_before_rendering(self):
        with tempfile.TemporaryDirectory() as temp:
            checkout = Path(temp)
            shutil.copytree(ROOT / "acceptance", checkout / "acceptance")
            shutil.copytree(ROOT / "scripts", checkout / "scripts")
            inventory = checkout / "environments" / "staging"
            inventory.mkdir(parents=True)
            (inventory / "cluster.json").write_text(
                json.dumps({"environment": "staging", "status": "unregistered", "nodes": {}}), encoding="utf-8"
            )
            result = subprocess.run(
                ["bash", "acceptance/render.sh", "--environment", "staging", "--offline", "--release-set"],
                cwd=checkout,
                env={"PATH": "/usr/bin:/bin", "STELLAR_SCHEMA_PYTHON": sys.executable},
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )

            self.assertIn("BLOCKED: staging cluster inventory is unregistered", result.stderr)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assertFalse((checkout / ".private" / "rendered").exists())
            self.assertFalse((checkout / "out" / "rendered").exists())

    def test_runtime_requires_registered_non_root_linux_identities(self):
        from scripts.checks.workload_release_set import ReleaseSetError, _runtime

        runtime = {"replicas": 1, "maxReplicas": 3, "maxSurge": 1, "minAvailable": 1,
                   "terminationSeconds": 45, "startupSeconds": 100, "cpuRequestMillis": 100,
                   "cpuLimitMillis": 500, "memoryRequestMiB": 256, "memoryLimitMiB": 512,
                   "runAsUser": 10001, "runAsGroup": 10002}
        self.assertEqual(_runtime("platform-system/tianshu-observer", {"runtime": runtime}), runtime)
        for field, invalid in (("runAsUser", None), ("runAsUser", "yuheng"), ("runAsUser", 0),
                               ("runAsGroup", 0), ("runAsGroup", True), ("runAsUser", 2**31)):
            with self.subTest(field=field, invalid=invalid):
                changed = dict(runtime)
                if invalid is None:
                    del changed[field]
                else:
                    changed[field] = invalid
                with self.assertRaisesRegex(ReleaseSetError, "numeric.*UID/GID"):
                    _runtime("platform-system/tianshu-observer", {"runtime": changed})

    def test_rolling_versions_share_one_recoverable_id_scope(self):
        from scripts.checks.workload_release_set import validate_id_pools

        pool = self._identity_pool()
        workload_capacity = {"permission-prod/shoubing-stable": (2, 5, 1),
                             "permission-prod/shoubing-canary": (1, 2, 1)}
        result = validate_id_pools([pool], workload_capacity, {"identity-redis"})
        self.assertEqual(result["permission-prod/shoubing-stable"], result["permission-prod/shoubing-canary"])
        self.assertEqual(result["permission-prod/shoubing-stable"]["peak"], 12)

    def test_id_pool_capacity_counts_unreleased_slots_and_rollout_surge(self):
        from scripts.checks.workload_release_set import ReleaseSetError, validate_id_pools

        capacity = {"permission-prod/shoubing-stable": (2, 512, 1),
                    "permission-prod/shoubing-canary": (1, 507, 1)}
        exact = validate_id_pools([self._identity_pool()], capacity, {"identity-redis"})
        self.assertEqual(next(iter(exact.values()))["peak"], 1024)
        capacity["permission-prod/shoubing-canary"] = (1, 508, 1)
        with self.assertRaisesRegex(ReleaseSetError, "exceeds 1024"):
            validate_id_pools([self._identity_pool()], capacity, {"identity-redis"})

    def test_each_id_domain_has_exactly_one_scope_and_authority(self):
        from scripts.checks.workload_release_set import ReleaseSetError, validate_id_pools

        stable, canary = self._identity_pool()["members"]
        capacities = {stable: (1, 2, 1), canary: (1, 1, 1)}
        pool = self._identity_pool() | {"members": [stable]}
        split = pool | {"name": "second-pool", "app": "separate", "members": [canary]}
        with self.assertRaisesRegex(ReleaseSetError, "duplicate ID domain"):
            validate_id_pools([pool, split], capacities, {"identity-redis"})
        with self.assertRaisesRegex(ReleaseSetError, "unregistered Redis authority"):
            validate_id_pools([self._identity_pool()], capacities, {"different-redis"})
        capacities["permission-prod/third-writer"] = (1, 1, 0)
        with self.assertRaisesRegex(ReleaseSetError, "do not match the ID-issuing workloads"):
            validate_id_pools([self._identity_pool()], capacities, {"identity-redis"})

    def test_rejects_tampered_inventory_and_unverified_prerequisites(self):
        from scripts.checks.workload_release_set import ReleaseSetError, load_release_inputs

        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / 'environments/staging'
            lock = self._registered_inputs(directory)
            self.assertEqual(load_release_inputs(directory)["cluster"].context, "stellar-staging-lab")

            rule_file = directory / "infra-acl-evidence.json"
            original = rule_file.read_bytes()
            rule_file.write_bytes(original + b"\n")
            with self.assertRaisesRegex(ReleaseSetError, "digest differs.*infra-acl-evidence"):
                load_release_inputs(directory)
            rule_file.write_bytes(original)

            evidence = directory / "evidence" / "originalDestination.json"
            original = json.loads(evidence.read_text(encoding="utf-8"))
            lock["evidence"]["originalDestination"] = self._write_json(evidence, original | {"result": "pending"})
            self._write_json(directory / "release-set.lock.json", lock)
            with self.assertRaisesRegex(ReleaseSetError, "prerequisite evidence does not match"):
                load_release_inputs(directory)

    def test_si_promotion_rejects_marker_only_even_with_matching_digest(self):
        from scripts.checks.workload_release_set import ReleaseSetError, load_release_inputs

        with tempfile.TemporaryDirectory() as temp:
            stage = Path(temp) / "environments/staging"
            lock = self._registered_inputs(stage)
            receipt = stage / "evidence/siArtifactPromotion.json"
            record = json.loads(receipt.read_bytes())
            marker = {key: record[key] for key in ("environment", "clusterUid", "gate", "result")}
            lock["evidence"]["siArtifactPromotion"] = self._write_json(receipt, marker)
            self._write_json(stage / "release-set.lock.json", lock)
            with self.assertRaisesRegex(ReleaseSetError, "SI artifact promotion"):
                load_release_inputs(stage)

    def test_si_promotion_rejects_wrong_image_material_with_resealed_receipt(self):
        from scripts.checks.workload_release_set import ReleaseSetError, load_release_inputs

        with tempfile.TemporaryDirectory() as temp:
            stage = Path(temp) / "environments/staging"
            lock = self._registered_inputs(stage)
            receipt = stage / "evidence/siArtifactPromotion.json"
            baseline = json.loads(receipt.read_bytes())
            consumer = "platform-prod/tianshu-admin-canary"
            for change, expected in (
                (lambda row: row.update(context="another-target"), "registered target"),
                (lambda row: row["artifact"].update(coordinate="top.egon:wrong:0.0.1"), "coordinates"),
                (lambda row: row["artifact"].update(buildSha256="3" * 64), "reviewed build"),
                (lambda row: row["artifact"].update(repositoryEvidenceSha256="0" * 64), "digest"),
                (lambda row: row["consumers"].pop(consumer), "cover all locked SI consumers"),
                (lambda row: row["consumers"][consumer].update(image="registry.test/si@sha256:" + "2" * 64),
                 "locked image"),
                (lambda row: row["consumers"][consumer].update(sourceCommit="2" * 40), "source commit"),
                (lambda row: row["consumers"][consumer].update(adapterSha256="3" * 64), "wrong adapter bytes"),
                (lambda row: row["consumers"][consumer].update(imageEvidenceSha256="0" * 64), "missing evidence"),
            ):
                with self.subTest(expected=expected):
                    record = deepcopy(baseline)
                    change(record)
                    lock["evidence"]["siArtifactPromotion"] = self._write_json(receipt, record)
                    self._write_json(stage / "release-set.lock.json", lock)
                    with self.assertRaisesRegex(ReleaseSetError, expected):
                        load_release_inputs(stage)

    def test_si_promotion_rechecks_read_back_jar_bytes(self):
        from scripts.checks.workload_release_set import ReleaseSetError, load_release_inputs
        from scripts.evidence.si_artifact_promotion import ADAPTER_PATH

        with tempfile.TemporaryDirectory() as temp:
            checkout = Path(temp)
            stage = checkout / "environments/staging"
            self._registered_inputs(stage)
            path = checkout / ADAPTER_PATH
            verified = path.read_bytes()

            with ZipFile(path, "a") as changed:
                changed.writestr("META-INF/build-tag", "different")
            with self.assertRaisesRegex(ReleaseSetError, "adapter bytes differ"):
                load_release_inputs(stage)

            path.write_bytes(verified)
            catalog = checkout / "outside.jar"
            path.rename(catalog)
            path.symlink_to(catalog)
            with self.assertRaisesRegex(ReleaseSetError, "private staging input"):
                load_release_inputs(stage)
            path.unlink()
            with self.assertRaisesRegex(ReleaseSetError, "read-back JAR is missing"):
                load_release_inputs(stage)

    def test_si_promotion_requires_a_locked_role_and_immutable_image(self):
        from scripts.checks.workload_release_set import ReleaseSetError, load_release_inputs

        with tempfile.TemporaryDirectory() as temp:
            stage = Path(temp) / "environments/staging"
            lock = self._registered_inputs(stage)
            role = next(row for row in lock["workloads"] if row["name"] == "tianji-agent-api")
            role["image"] = "registry.staging.internal/stellar/tianji-agent-api:latest"
            self._write_locked_release(stage, lock)
            with self.assertRaisesRegex(ReleaseSetError, "locked image"):
                load_release_inputs(stage)
            lock["workloads"].remove(role)
            self._write_locked_release(stage, lock)
            receipt = stage / "evidence/siArtifactPromotion.json"
            updated = json.loads(receipt.read_bytes())
            updated["consumers"]["apps-prod/tianji-agent-api"] = {}
            lock["evidence"]["siArtifactPromotion"] = self._write_json(receipt, updated)
            self._write_json(stage / "release-set.lock.json", lock)
            with self.assertRaisesRegex(ReleaseSetError, "release lock omits an SI consumer"):
                load_release_inputs(stage)

    def test_si_archive_inspector_rejects_retired_and_wrong_packaged_bytes(self):
        from scripts.evidence.si_artifact_promotion import (
            ADAPTER_PATH, ARTIFACT, RETIRED_REGISTRATION, VERSION, PromotionError, inspect_adapter, inspect_executable,
        )

        with tempfile.TemporaryDirectory() as temp:
            checkout = Path(temp)
            self._registered_inputs(checkout / "environments/staging")
            adapter = checkout / ADAPTER_PATH
            adapter_digest = inspect_adapter(adapter)
            raw = adapter.read_bytes()
            boot = checkout / "consumer.jar"
            nested = f"BOOT-INF/lib/{ARTIFACT}-{VERSION}.jar"

            def archive(files):
                with ZipFile(boot, "w") as jar:
                    jar.writestr("org/springframework/boot/loader/launch/JarLauncher.class", b"launcher fixture")
                    jar.writestr("BOOT-INF/classes/Application.class", b"application fixture")
                    for name, content in files.items():
                        jar.writestr(name, content)

            archive({nested: raw})
            self.assertEqual(inspect_executable(boot, adapter_digest),
                             {"adapterSha256": adapter_digest, "bootJarSha256": hashlib.sha256(boot.read_bytes()).hexdigest()})
            for files, expected in (
                ({}, "exactly the promoted"),
                ({nested: raw, f"BOOT-INF/lib/{ARTIFACT}-0.0.2.jar": raw}, "exactly the promoted"),
                ({nested: raw, f"BOOT-INF/lib/{RETIRED_REGISTRATION}-{VERSION}.jar": b"old"}, "retired HTTP"),
                ({nested: b"other adapter"}, "embedded adapter bytes differ"),
            ):
                with self.subTest(expected=expected):
                    archive(files)
                    with self.assertRaisesRegex(PromotionError, expected):
                        inspect_executable(boot, adapter_digest)

            archive({nested: raw})
            with ZipFile(boot, "a") as jar, self.assertWarns(UserWarning):
                jar.writestr(nested, raw)
            with self.assertRaisesRegex(PromotionError, "duplicate entries"):
                inspect_executable(boot, adapter_digest)

            with ZipFile(adapter, "a") as old:
                old.writestr("top/egon/cola/component/rpc/tianshu/security/DdcRpcRequestSigner.class", b"old")
            with self.assertRaisesRegex(PromotionError, "retired DDC"):
                inspect_adapter(adapter)

    def test_guard_prerequisite_rejects_marker_only_even_with_matching_digest(self):
        from scripts.checks.workload_release_set import ReleaseSetError, load_release_inputs

        with tempfile.TemporaryDirectory() as temp:
            checkout = Path(temp)
            self._complete_checkout(checkout)
            stage = checkout / "environments/staging"
            lock_file = stage / "release-set.lock.json"
            lock = json.loads(lock_file.read_bytes())
            evidence = stage / "evidence/originalDestination.json"
            receipt = json.loads(evidence.read_bytes())
            marker = {key: receipt[key] for key in ("environment", "clusterUid", "gate", "result")}
            lock["evidence"]["originalDestination"] = self._write_json(evidence, marker)
            self._write_json(lock_file, lock)
            with self.assertRaisesRegex(ReleaseSetError, "original-destination"):
                load_release_inputs(stage)

    def test_guard_prerequisite_rejects_bad_runtime_evidence_with_resealed_bytes(self):
        from scripts.checks.workload_release_set import ReleaseSetError, load_release_inputs

        def expired(node):
            node.update(observedAt="2026-01-01T00:00:00Z", validUntil="2026-01-01T00:00:01Z")

        with tempfile.TemporaryDirectory() as temp:
            stage = Path(temp) / "environments/staging"
            lock = self._registered_inputs(stage)
            receipt_file = stage / "evidence/originalDestination.json"
            verified = json.loads(receipt_file.read_bytes())
            changes = (
                (expired, "expired"),
                (lambda node: node.update(bootId="d34e2759-0227-4e0f-ac77-23fb933b4b21"), "boot"),
                (lambda node: node["cases"].pop("direct-pod"), "support matrix"),
                (lambda node: node["cases"]["direct-pod"].update(unexpectedHandlerHits=1), "outcomes differ"),
                (lambda node: node["cases"]["cross-node"].update(destinationNodeUid=node["nodeUid"]), "placement"),
                (lambda node: node["cases"]["alias-service"].update(identitySha256="d" * 64), "scoped client"),
                (lambda node: node["cases"]["guard-partition"].update(priorConnectionsClosed=False), "connections"),
                (lambda node: node.update(attachedHooks=["socket_connect"]), "attachments"),
            )
            for change, reason in changes:
                with self.subTest(reason=reason):
                    receipt = deepcopy(verified)
                    change(receipt["nodes"]["node-one"])
                    lock["evidence"]["originalDestination"] = self._write_json(receipt_file, receipt)
                    self._write_json(stage / "release-set.lock.json", lock)
                    with self.assertRaisesRegex(ReleaseSetError, reason):
                        load_release_inputs(stage)

    def test_guard_prerequisite_rejects_reuse_after_guard_or_release_changes(self):
        from scripts.checks.workload_release_set import ReleaseSetError, load_release_inputs

        with tempfile.TemporaryDirectory() as temp:
            stage = Path(temp) / "environments/staging"
            lock = self._registered_inputs(stage)
            baseline = deepcopy(lock)
            lock["workloads"][0]["name"] = "changed-workload"
            self._write_json(stage / "release-set.lock.json", lock)
            with self.assertRaisesRegex(ReleaseSetError, "current release inputs"):
                load_release_inputs(stage)

            self._write_json(stage / "release-set.lock.json", baseline)
            values = stage / "cilium-platform-values.yaml"
            values.write_bytes(values.read_bytes() + b"\n# different candidate\n")
            with self.assertRaisesRegex(ReleaseSetError, "current release inputs"):
                load_release_inputs(stage)

    def test_stable_and_canary_bind_exact_workload_identities_ports_and_digests(self):
        from scripts.checks.workload_release_set import ReleaseSetError, validate_workload_bindings

        deployments = []
        artifacts = []
        identities = []
        for version, suffix in (("stable", "1"), ("canary", "2")):
            name = f"yaoguang-{version}"
            deployments.append({"kind": "Deployment", "metadata": {"namespace": "apps-prod", "name": name},
                                "spec": {"template": {"metadata": {"labels": {"app.kubernetes.io/name": "yaoguang",
                                "stellar.io/security-domain": "knowledge-prod"}}, "spec": {
                                "serviceAccountName": "yaoguang", "containers": [{"name": "application",
                                "ports": [{"name": "http", "containerPort": 8080},
                                          {"name": "management", "containerPort": 9090}]}]}}}})
            artifacts.append({"namespace": "apps-prod", "name": name, "container": "application",
                              "image": "registry.staging.internal/stellar/yaoguang@sha256:" + suffix * 64,
                              "sourceCommit": suffix * 40})
            identities.append({"namespace": "apps-prod", "deployment": name, "cluster": "cluster-staging",
                               "serviceAccount": "yaoguang", "application": "yaoguang", "securityDomain": "knowledge-prod",
                               "workloadUid": "a6afe462-788a-4cef-a88a-aeb34323ac0" + suffix,
                               "ports": {"http": 8080, "management": 9090}, "tenant": "knowledge-platform",
                               "business": "knowledge", "logicalNamespace": "knowledge-services"})
        bound = validate_workload_bindings(deployments, artifacts, identities, "cluster-staging")
        self.assertEqual(set(bound), {"apps-prod/yaoguang-stable", "apps-prod/yaoguang-canary"})
        self.assertNotEqual(*(row["artifact"]["image"] for row in bound.values()))
        bad_ports = identities[1] | {"ports": {"http": 19099, "management": 9090}}
        with self.assertRaisesRegex(ReleaseSetError, "identity or port inventory differs"):
            validate_workload_bindings(deployments, artifacts, [identities[0], bad_ports], "cluster-staging")
        with self.assertRaisesRegex(ReleaseSetError, "every Deployment"):
            validate_workload_bindings(deployments, artifacts[:1], identities, "cluster-staging")
        with self.assertRaisesRegex(ReleaseSetError, "immutable digest"):
            validate_workload_bindings(deployments, [artifacts[0], artifacts[1] | {
                "image": "registry.staging.internal/stellar/yaoguang:latest"}], identities, "cluster-staging")

    def test_workload_and_api_tokens_use_separate_audiences_and_identities(self):
        from copy import deepcopy
        from scripts.checks.validate_manifests import read_manifests, read_schemas, validate_objects
        from scripts.checks.workload_release_set import ReleaseSetError, bind_pod_identity

        def deployment(file, name):
            return next(deepcopy(item) for item in read_manifests(ROOT / "base/workloads" / file)
                        if item["kind"] == "Deployment" and item["metadata"]["name"] == name)

        publisher = deployment("yuheng-control-plane.yaml", "yuheng-publisher")
        client = deployment("knowledge.yaml", "yaoguang-stable")
        cluster = {"id": "cluster-staging", "apiServer": "https://10.80.0.11:6443",
                   "apiAudience": "stellar-kube-api-staging"}
        uid = "a6afe462-788a-4cef-a88a-aeb34323ac01"
        baseline = {"name": "tianshu-baseline-" + "a" * 64, "bindingId": "455", "bindingRevision": "8",
                    "validUntil": "2032-02-02T00:00:00Z"}
        bind_pod_identity(client, cluster, uid, baseline)
        bind_pod_identity(publisher, cluster, uid)

        for item in (client, publisher):
            pod = item["spec"]["template"]["spec"]
            self.assertIs(pod["automountServiceAccountToken"], False)
            container = pod["containers"][0]
            field = next(env for env in container["env"] if env["name"] == "POD_UID")
            self.assertEqual(field["valueFrom"]["fieldRef"]["fieldPath"], "metadata.uid")
        client_volumes = {volume["name"]: volume for volume in client["spec"]["template"]["spec"]["volumes"]}
        tokens = client_volumes["tianshu-identity"]["projected"]["sources"]
        self.assertEqual(tokens, [{"serviceAccountToken": {"path": "workload-token", "audience": "tianshu-config",
                                                          "expirationSeconds": 600}}])
        self.assertNotIn("kube-identity", client_volumes)
        self.assertEqual(client_volumes["tianshu-baseline"]["configMap"]["name"], baseline["name"])
        api_pod = publisher["spec"]["template"]["spec"]
        tokens, = api_pod["volumes"]
        sources = tokens["projected"]["sources"]
        self.assertEqual(sources[0]["serviceAccountToken"]["audience"], cluster["apiAudience"])
        self.assertEqual(sources[1]["configMap"]["name"], "kube-root-ca.crt")
        self.assertEqual(validate_objects([client, publisher], read_schemas()), 2)

        imposter = deployment("knowledge.yaml", "yaoguang-stable")
        imposter["metadata"]["annotations"]["stellar.io/api-projection"] = "yuheng-publisher"
        with self.assertRaisesRegex(ReleaseSetError, "API projection is not owned by this ServiceAccount"):
            bind_pod_identity(imposter, cluster, uid, baseline)

    def test_render_binds_final_manifest_to_registered_inputs(self):
        from scripts.checks.validate_manifests import read_manifests, read_schemas, validate_objects

        with tempfile.TemporaryDirectory() as temp:
            checkout = Path(temp)
            self._complete_checkout(checkout)
            result = self._run_release(checkout)
            self.assertEqual(result.returncode, 0, result.stderr)
            bundle = checkout / ".private/rendered/staging/bundle.yaml"
            exact_bytes = bundle.read_bytes()
            resources = read_manifests(bundle)
            self.assertEqual(len(resources), validate_objects(resources, read_schemas()))
            objects = {(obj["kind"], obj["metadata"].get("namespace"), obj["metadata"]["name"]): obj
                       for obj in resources}
            self.assertEqual(sum(item["kind"] == "Deployment" for item in resources), 18)
            stable = objects["Deployment", "apps-prod", "yaoguang-stable"]["spec"]
            canary = objects["Deployment", "apps-prod", "yaoguang-canary"]["spec"]
            pod = stable["template"]["spec"]
            app = pod["containers"][0]
            self.assertEqual(stable["replicas"], 1)
            self.assertEqual(canary["replicas"], 0)
            self.assertNotEqual(app["image"], canary["template"]["spec"]["containers"][0]["image"])
            self.assertIn(("HorizontalPodAutoscaler", "apps-prod", "yaoguang-stable"), objects)
            self.assertNotIn(("HorizontalPodAutoscaler", "apps-prod", "yaoguang-canary"), objects)
            self.assertIn(("PodDisruptionBudget", "apps-prod", "yaoguang-stable"), objects)
            self.assertIn("commonIdLease", next(row["value"] for row in app["env"]
                          if row["name"] == "MANAGEMENT_ENDPOINT_HEALTH_GROUP_READINESS_INCLUDE"))
            self.assertEqual(app["readinessProbe"]["httpGet"]["port"], "management")
            self.assertIn({"name": "EGON_COLA_COMPONENT_ID_REDIS_REQUIRELEASE", "value": "true"}, app["env"])
            self.assertIn({"name": "STELLAR_SHARED_ID_REDIS_ENDPOINTS", "value": (
                "rediss://redis-one.staging.testnet:6379,rediss://redis-two.staging.testnet:6379,"
                "rediss://redis-three.staging.testnet:6379")}, app["env"])
            self.assertFalse(pod["automountServiceAccountToken"])
            restricted = pod["securityContext"]
            self.assertEqual(restricted["seccompProfile"], {"type": "RuntimeDefault"})
            self.assertTrue(restricted["runAsNonRoot"])
            self.assertEqual((restricted["runAsUser"], restricted["runAsGroup"], restricted["fsGroup"]),
                             (10001, 10002, 10001))
            self.assertIn("client.yml", [item["path"] for volume in pod["volumes"]
                          for item in volume.get("secret", {}).get("items", [])])
            for role in ("yuheng-publisher", "tianshu-config-publisher", "tianshu-observer"):
                worker = objects["Deployment", "platform-system", role]["spec"]["template"]["spec"]
                application = worker["containers"][0]
                for probe in ("startup", "readiness", "liveness"):
                    self.assertEqual(application[f"{probe}Probe"]["exec"]["command"], ["/opt/stellar/probe", probe])
                self.assertIn({"name": "STELLAR_WORKER_PROBE_ENABLED", "value": "true"}, application["env"])
                self.assertIn({"name": "worker-probe", "emptyDir": {"sizeLimit": "1Mi"}}, worker["volumes"])
                self.assertIn({"name": "worker-probe", "mountPath": "/var/run/stellar/probe", "readOnly": False},
                              application["volumeMounts"])
                self.assertNotIn("ports", application)
            self.assertFalse(any(row["name"] == "STELLAR_WORKER_PROBE_ENABLED" for row in app["env"]))
            self.assertNotIn("Secret", {item["kind"] for item in resources})
            gateways = [item for item in resources if item["kind"] == "Gateway"]
            self.assertEqual([item["spec"]["gatewayClassName"] for item in gateways], ["cilium"])
            self.assertEqual(gateways[0]["spec"]["listeners"][0]["hostname"], "api.staging.stellar.testnet")
            edge = objects["ValidatingAdmissionPolicy", None, "stellar-managed-gateway"]["spec"]["validations"][0]["expression"]
            self.assertIn("a.value == '10.85.0.12'", edge)
            self.assertIn("c.name == 'staging-gateway-tls'", edge)
            self.assertIn("l.hostname == 'api.staging.stellar.testnet'", edge)
            for placeholder in (b"example.com", b"10.50.0.0/24", b"10.40.0.53/32", b"cluster-id: stellar-prod"):
                self.assertFalse(placeholder in exact_bytes, f"environment placeholder remained: {placeholder}")
            routes = [item for item in resources if item["kind"] in ("HTTPRoute", "GRPCRoute")]
            self.assertTrue(all(parent["kind"] == "Service" for route in routes for parent in route["spec"]["parentRefs"]))
            for route in routes:
                for rule in route["spec"]["rules"]:
                    weights = {backend["name"].split("-")[-1]: backend["weight"] for backend in rule["backendRefs"]}
                    self.assertEqual(weights.get("canary", 0), 0, "scaled-to-zero GAMMA version took traffic")
                    self.assertEqual(weights["stable"], 100)
            self.assertEqual(self._run_release(checkout).returncode, 0)
            self.assertEqual(bundle.read_bytes(), exact_bytes)

            inputs = checkout / "environments/staging/release-set.lock.json"
            lock = json.loads(inputs.read_text(encoding="utf-8"))
            original_lock = deepcopy(lock)
            lock["workloads"][0]["image"] = "registry.staging.internal/stellar/rejected:latest"
            self._write_locked_release(inputs.parent, lock)
            invalid = self._run_release(checkout)
            self.assertEqual(invalid.returncode, 1, invalid.stderr)
            self.assertIn("immutable digest", invalid.stderr)
            self.assertEqual(bundle.read_bytes(), exact_bytes)

            wrong_probe = deepcopy(original_lock)
            entry = next(item for item in wrong_probe["workloads"] if item["name"] == "yuheng-publisher")
            entry["runtime"]["probeExec"] = "/opt/stellar/alternate"
            self._write_locked_release(inputs.parent, wrong_probe)
            invalid = self._run_release(checkout)
            self.assertEqual(invalid.returncode, 1, invalid.stderr)
            self.assertIn("/opt/stellar/probe", invalid.stderr)
            self.assertEqual(bundle.read_bytes(), exact_bytes)

            for item in original_lock["workloads"]:
                if item["name"].endswith("-canary"):
                    item["runtime"].update(replicas=1, minAvailable=1)
            self._write_locked_release(inputs.parent, original_lock)
            result = self._run_release(checkout)
            self.assertEqual(result.returncode, 0, result.stderr)
            resources = read_manifests(bundle)
            route = next(item for item in resources if item["kind"] == "HTTPRoute")
            self.assertEqual([backend["weight"] for backend in route["spec"]["rules"][0]["backendRefs"]], [95, 5])

    def test_actual_bootstrap_and_full_digest_baseline_are_immutable(self):
        from scripts.checks.validate_manifests import read_manifests

        with tempfile.TemporaryDirectory() as temp:
            checkout = Path(temp)
            self._complete_checkout(checkout)
            inputs = checkout / "environments/staging/release-set.lock.json"
            lock = json.loads(inputs.read_text(encoding="utf-8"))
            item = next(row for row in lock["workloads"] if row["name"] == "yaoguang-stable")
            path = checkout / ".private/inputs/staging/configmaps/apps-prod" / (item["bootstrapConfigMap"] + ".yaml")
            original, = read_manifests(path)
            result = self._run_release(checkout)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("kind: ConfigMap", (checkout / ".private/rendered/staging/bundle.yaml").read_text())
            item["bootstrapConfigSha256"] = self._write_configmap(path, original | {"immutable": False})
            self._write_locked_release(inputs.parent, lock)
            denied = self._run_release(checkout)
            self.assertEqual(denied.returncode, 1, denied.stderr)
            self.assertIn("does not bind an immutable ConfigMap", denied.stderr)

            original["data"]["application.yaml"] = "egon.cola.component.id.machine-id: 0\n"
            item["bootstrapConfigSha256"] = self._write_configmap(path, original)
            self._write_locked_release(inputs.parent, lock)
            denied = self._run_release(checkout)
            self.assertEqual(denied.returncode, 1, denied.stderr)
            self.assertIn("static machine ID", denied.stderr)

    def test_redis_seed_must_match_the_approved_tls_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            checkout = Path(temp)
            self._complete_checkout(checkout)
            staging = checkout / "environments/staging"
            lock_file = staging / "release-set.lock.json"
            network_file = staging / "network-inventory.json"
            lock = json.loads(lock_file.read_text(encoding="utf-8"))
            network = json.loads(network_file.read_text(encoding="utf-8"))
            authority = next(row for row in network["approvedDependencies"] if row["kind"] == "redis-id-authority")
            for endpoint, reason in (("redis://redis-one.staging.testnet:6379", "registered rediss address"),
                                     ("rediss://pending.staging.testnet:6379", "DNS name is not approved"),
                                     ("rediss://10.91.2.31:6379", "IP is outside its approved ACL")):
                with self.subTest(endpoint=endpoint):
                    authority["tlsEndpoints"][0] = endpoint
                    lock["inputs"]["network-inventory.json"] = self._write_json(network_file, network)
                    self._write_locked_release(lock_file.parent, lock)
                    result = self._run_release(checkout)
                    self.assertEqual(result.returncode, 1, result.stderr)
                    self.assertIn(reason, result.stderr)
                    self.assertFalse((checkout / ".private/rendered/staging").exists())

    def _run_release(self, checkout):
        return subprocess.run(
            ["bash", "acceptance/render.sh", "--environment", "staging", "--offline", "--release-set"],
            cwd=checkout, env={**os.environ, "STELLAR_SCHEMA_PYTHON": sys.executable},
            capture_output=True, text=True, timeout=25, check=False,
        )

    def _complete_checkout(self, checkout):
        from scripts.checks.validate_manifests import read_manifests

        for name in ("acceptance", "base", "schemas", "scripts", "environments"):
            shutil.copytree(ROOT / name, checkout / name)
        shutil.copy2(ROOT / "versions.lock.json", checkout / "versions.lock.json")
        staging = checkout / "environments/staging"
        lock = self._registered_inputs(staging)
        lock["platformSha256"] = hashlib.sha256((checkout / "versions.lock.json").read_bytes()).hexdigest()
        records = {name: json.loads((staging / name).read_text()) for name in lock["inputs"]}
        records["cluster.json"].update(id="cluster-staging", apiAudience="stellar-kube-api-staging")
        artifacts, identities, members = [], [], []
        for index, item in enumerate(read_manifests(checkout / "base/workloads"), 1):
            if item["kind"] != "Deployment":
                continue
            metadata, spec = item["metadata"], item["spec"]
            name, namespace = metadata["name"], metadata["namespace"]
            selection = spec["template"]
            labels = selection["metadata"]["labels"]
            pod = selection["spec"]
            port_map = {port["name"]: port["containerPort"] for port in pod["containers"][0].get("ports", [])}
            annotations = metadata["annotations"]
            enabled = labels["release"] != "canary"
            content = {"namespace": namespace, "name": name, "container": "application",
                       "sourceCommit": f"{index:040x}", "image": f"registry.staging.internal/stellar/{name}@sha256:{index:064x}",
                       "runtime": {"replicas": int(enabled), "maxReplicas": 3, "maxSurge": 1, "minAvailable": int(enabled),
                                   "terminationSeconds": 45, "startupSeconds": 100, "cpuRequestMillis": 100,
                                   "cpuLimitMillis": 500, "memoryRequestMiB": 256, "memoryLimitMiB": 512,
                                   "runAsUser": 10001, "runAsGroup": 10002},
                       "bootstrapConfigMap": f"{name}-bootstrap", "secretRefs": {"oauth": f"{name}-oauth"}}
            scope = {"namespace": namespace, "deployment": name, "cluster": "cluster-staging",
                     "serviceAccount": pod["serviceAccountName"], "application": labels["app.kubernetes.io/name"],
                     "securityDomain": labels["stellar.io/security-domain"], "workloadUid": f"a6afe462-788a-4cef-a88a-{index:012x}",
                     "ports": port_map, "tenant": "71", "business": "platform", "logicalNamespace": "native"}
            if annotations["stellar.io/id-lease"] == "required":
                members.append(f"{namespace}/{name}")
                content["idAuthoritySecret"] = f"{name}-redis"
                content["runtime"]["leaseReadiness"] = "commonIdLease"
            if annotations["stellar.io/probe-mode"] == "exec":
                content["runtime"]["probeExec"] = "/opt/stellar/probe"
            if "stellar.io/config-delivery" in annotations:
                target = {"bindingId": str(index), "bindingRevision": "1", "clusterId": scope["cluster"],
                          "kubernetesNamespace": namespace, "workloadKind": "Deployment", "workloadName": name,
                          "workloadUid": scope["workloadUid"], "containerName": "application"}
                baseline_scope = {"tenantId": scope["tenant"], "bizCode": scope["business"], "env": "staging",
                                  "appCode": scope["application"], "resourceName": "application.yml"}
                baseline = json.dumps({"schemaVersion": "1", "targetBindings": [target], "scope": baseline_scope},
                                      separators=(",", ":"))
                digest_name = "tianshu-baseline-" + hashlib.sha256(baseline.encode()).hexdigest()
                config_path = checkout / ".private/inputs/staging/configmaps" / namespace
                baseline_sha = self._write_configmap(config_path / (digest_name + ".yaml"),
                    {"apiVersion": "v1", "kind": "ConfigMap", "immutable": True,
                     "metadata": {"name": digest_name, "namespace": namespace}, "data": {"baseline.json": baseline}})
                content["baseline"] = {"name": digest_name, "bindingId": str(index), "bindingRevision": "1",
                                       "manifestSha256": baseline_sha, "validUntil": "2032-02-02T00:00:00Z"}
            bootstrap = content["bootstrapConfigMap"]
            config_path = checkout / ".private/inputs/staging/configmaps" / namespace / (bootstrap + ".yaml")
            content["bootstrapConfigSha256"] = self._write_configmap(config_path,
                {"apiVersion": "v1", "kind": "ConfigMap", "immutable": True,
                 "metadata": {"name": bootstrap, "namespace": namespace}, "data": {"application.yaml": "app.name: fixture\n"}})
            identities.append(scope)
            artifacts.append(content)
        records["workload-bindings.json"]["bindings"] = identities
        records["id-pools.json"]["pools"][0]["members"] = sorted(members)
        records["network-inventory.json"]["approvedDependencies"] = [
            {"name": "identity-redis", "kind": "redis-id-authority", "port": 6379,
             "cidrs": ["10.90.2.31/32", "10.90.2.32/32", "10.90.2.33/32"],
             "dnsNames": ["redis-one.staging.testnet", "redis-two.staging.testnet", "redis-three.staging.testnet"],
             "tlsEndpoints": ["rediss://redis-one.staging.testnet:6379", "rediss://redis-two.staging.testnet:6379",
                              "rediss://redis-three.staging.testnet:6379"],
             "workloads": sorted(members), "aclRule": "redis-id-authority"},
            {"name": "gateway-vip", "kind": "gateway-vip", "hostname": "api.staging.stellar.testnet",
             "ip": "10.85.0.12", "tlsSecret": "staging-gateway-tls", "aclRule": "gateway-vip"},
            {"name": "cluster-dns", "kind": "dns", "cidrs": ["10.80.2.53/32"]}, {"name": "staging-api", "kind": "kubernetes-api"},
            {"name": "registry", "kind": "registry", "dnsNames": ["registry.staging.internal"], "cidrs": ["10.80.2.60/32"]},
            {"name": "ntp", "kind": "ntp", "cidrs": ["10.80.2.123/32"]}, {"name": "management", "kind": "management"},
            {"name": "csi", "kind": "csi"}, {"name": "webhook", "kind": "webhook"},
            {"name": "app-postgres", "kind": "postgresql", "cidrs": ["10.90.3.31/32"], "port": 5432,
             "workloads": ["apps-prod/yaoguang-stable"], "aclRule": "postgresql"},
            {"name": "app-redis", "kind": "redis", "cidrs": ["10.90.4.31/32"], "port": 6379,
             "workloads": ["apps-prod/yaoguang-stable"], "aclRule": "redis"},
            {"name": "models", "kind": "model-provider", "dnsNames": ["models.staging.testnet"],
             "port": 443, "workloads": ["apps-prod/model-access-service"], "aclRule": "model-egress"},
            {"name": "tools", "kind": "remote-mcp", "dnsNames": ["tools.staging.testnet"],
             "port": 443, "workloads": ["apps-prod/mcp-access-service"], "aclRule": "remote-mcp-egress"},
        ]
        config_clients = [f"{row['namespace']}/{row['name']}" for row in artifacts if "baseline" in row]
        records["network-inventory.json"]["approvedDependencies"] += [
            {"name": "tianshu-configuration", "kind": "workload-service", "target": "platform-system/tianshu-config",
             "port": 80, "workloads": config_clients},
            {"name": "config-oauth-token", "kind": "workload-service", "target": "permission-prod/tianquan-shoubing-token",
             "port": 18120, "workloads": config_clients},
        ]
        acl = {}
        for name, port in (("gateway-vip", 443), ("gateway-health-checks", 443), ("kubernetes-api", 6443),
                           ("platform-management", 9090), ("postgresql", 5432), ("redis", 6379),
                           ("redis-id-authority", 6379), ("model-egress", 443), ("remote-mcp-egress", 443)):
            acl[name] = {"name": name, "owner": "staging-platform", "evidenceReference": "staging-firewall-run",
                         "constraintPoint": "staging-firewall", "originalSourceCIDRs": ["10.86.3.0/24"],
                         "visibleSourceCIDRs": ["10.86.3.0/24"], "destinationCIDRs": ["10.90.0.0/16"],
                         "protocol": "TCP", "port": port}
        acl["gateway-vip"]["destinationCIDRs"] = ["10.85.0.12/32"]
        records["infra-acl-evidence.json"]["approvedRules"] = list(acl.values())
        lock["inputs"] = {name: self._write_json(staging / name, value) for name, value in records.items()}
        lock["workloads"] = artifacts
        self._write_locked_release(staging, lock)

    def _registered_inputs(self, directory):
        from scripts.evidence.original_destination import QUALIFICATION_INPUTS

        checkout = directory.parent.parent
        for relative in QUALIFICATION_INPUTS:
            local = checkout / relative
            if not local.exists():
                local.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / relative, local)
        cluster_uid = "054f8796-7978-4021-9cba-1ea4f1e7ea41"
        registration = {"schemaVersion": 1, "environment": "staging", "status": "registered"}
        nodes = {"node-one": "65d34fdb-8ea6-4da0-bfe5-13bdc7a4dce0",
                 "node-two": "65d34fdb-8ea6-4da0-bfe5-13bdc7a4dce1"}
        boots = {"node-one": "dd0930fd-69b7-4bf4-8468-bca16f4d5d91",
                 "node-two": "dd0930fd-69b7-4bf4-8468-bca16f4d5d92"}
        inventories = {
            "cluster.json": {"context": "stellar-staging-lab", "apiServer": "https://10.80.0.11:6443",
                             "caSha256": "1" * 64, "kubeSystemUid": cluster_uid, "nodes": nodes, "guardBootIds": boots},
            "network-inventory.json": {"approvedDependencies": [{"name": "identity-redis"}]},
            "workload-bindings.json": {"bindings": [{"application": "shoubing"}]},
            "infra-acl-evidence.json": {"approvedRules": [{"name": "identity-redis"}]},
            "id-pools.json": {"pools": [self._identity_pool()]},
        }
        inputs = {file: self._write_json(directory / file, registration | content)
                  for file, content in inventories.items()}
        evidence_dir = directory / "evidence"
        evidence_dir.mkdir()
        from scripts.evidence.si_artifact_promotion import CONSUMERS

        artifacts = [{"namespace": "permission-prod", "name": "shoubing-stable"}]
        for index, key in enumerate(sorted(CONSUMERS), 1):
            namespace, name = key.split("/")
            artifacts.append({"namespace": namespace, "name": name, "sourceCommit": f"{index:040x}",
                              "image": f"registry.staging.internal/stellar/{name}@sha256:{index:064x}"})
        lock = registration | {"inputs": inputs, "evidence": {}, "workloads": artifacts,
                               "platformSha256": hashlib.sha256((checkout / "versions.lock.json").read_bytes()).hexdigest()}
        self._write_locked_release(directory, lock)
        return lock

    @classmethod
    def _write_locked_release(cls, staging, lock):
        """Reissue synthetic approval after an authorized fixture change."""
        from scripts.evidence.original_destination import (
            ALLOWED, CASES, FENCED, HOOKS, MIXED, PAIRED, qualification_inputs,
        )

        cluster = json.loads((staging / "cluster.json").read_bytes())
        release_inputs, version = qualification_inputs(staging.parent.parent, lock)
        now = datetime.now(timezone.utc)
        profiles = {}
        for name, node_uid in cluster["nodes"].items():
            cases = {}
            for case in sorted(CASES):
                good, bad = ((1, 0) if case in ALLOWED else (1, 1) if case in MIXED else (0, 1))
                value = {"proofSha256": hashlib.sha256((name + case).encode()).hexdigest(),
                         "attempts": good + bad, "admitted": good, "rejected": bad,
                         "handlerHits": good, "unexpectedHandlerHits": 0, "originalDestinationObserved": True,
                         "policyVerdictObserved": True}
                if case in PAIRED:
                    value["identitySha256"] = hashlib.sha256(name.encode()).hexdigest()
                if case in FENCED:
                    value["priorConnectionsClosed"] = True
                if case == "same-node":
                    value["destinationNodeUid"] = node_uid
                if case == "cross-node":
                    value["destinationNodeUid"] = next(uid for uid in cluster["nodes"].values() if uid != node_uid)
                cases[case] = value
            profiles[name] = {
                "nodeUid": node_uid, "bootId": cluster["guardBootIds"][name], "cgroupMode": "v2",
                "kernel": "6.12.1", "clangVersion": "22.1.8", "bpftoolVersion": "7.7",
                "btfSha256": "a" * 64, "candidateObjectSha256": "b" * 64, "policySha256": "c" * 64,
                "cleanupSha256": "e" * 64, "policyEpoch": "7", "ciliumVersion": version,
                "attachedHooks": sorted(HOOKS), "cases": cases,
                "observedAt": (now - timedelta(minutes=1)).isoformat().replace("+00:00", "Z"),
                "validUntil": (now + timedelta(hours=1)).isoformat().replace("+00:00", "Z"),
            }
        payload = {"schemaVersion": 1, "environment": "staging", "context": cluster["context"],
                   "clusterUid": cluster["kubeSystemUid"], "gate": "originalDestination", "result": "verified",
                   "scope": "dedicated-staging-candidate", "releaseInputsSha256": release_inputs, "nodes": profiles}
        lock["evidence"]["originalDestination"] = cls._write_json(staging / "evidence/originalDestination.json", payload)
        cls._write_si_promotion(staging, lock, cluster)
        cls._write_json(staging / "release-set.lock.json", lock)

    @classmethod
    def _write_si_promotion(cls, staging, lock, cluster):
        from scripts.evidence.si_artifact_promotion import (
            ADAPTER_AUTO_CONFIGURATION, ADAPTER_CLASSES, ADAPTER_IMPORTS, ADAPTER_PATH, ADAPTER_PROPERTIES,
            ADAPTER_PROTO, ARTIFACT, CONSUMERS, COORDINATE, GROUP, SI_METHODS, VERSION,
        )

        artifact = staging.parent.parent / ADAPTER_PATH
        artifact.parent.mkdir(parents=True, exist_ok=True)
        if not artifact.exists():
            with ZipFile(artifact, "w") as jar:
                for entry in sorted(ADAPTER_CLASSES):
                    jar.writestr(entry, "synthetic class packaging fixture")
                jar.writestr(ADAPTER_PROPERTIES, f"artifactId={ARTIFACT}\ngroupId={GROUP}\nversion={VERSION}\n")
                jar.writestr(ADAPTER_IMPORTS, ADAPTER_AUTO_CONFIGURATION + "\n")
                methods = "\n".join(f"rpc {name}(Request) returns (Response);" for name in sorted(SI_METHODS))
                jar.writestr(ADAPTER_PROTO, methods + "\nSiExecutionBundleProto execution_bundle = 2;\n")
        digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
        consumers = {}
        for row in lock["workloads"]:
            key = f"{row['namespace']}/{row['name']}"
            if key in CONSUMERS:
                consumers[key] = {"image": row["image"], "sourceCommit": row["sourceCommit"], "adapterSha256": digest,
                                  "bootJarSha256": hashlib.sha256(key.encode()).hexdigest(),
                                  "imageEvidenceSha256": hashlib.sha256(f"proof:{key}".encode()).hexdigest()}
        payload = {"schemaVersion": 1, "environment": "staging", "context": cluster["context"],
                   "clusterUid": cluster["kubeSystemUid"], "gate": "siArtifactPromotion", "result": "verified",
                   "scope": "staging-registry-promotion", "consumers": consumers,
                   "artifact": {"coordinate": COORDINATE, "sourceCommit": "8" * 40, "buildSha256": digest,
                                "repositorySha256": digest, "repositoryEvidenceSha256": "9" * 64}}
        lock["evidence"]["siArtifactPromotion"] = cls._write_json(staging / "evidence/siArtifactPromotion.json", payload)

    @staticmethod
    def _write_configmap(path, data):
        import yaml

        path.parent.mkdir(parents=True, exist_ok=True)
        payload = yaml.safe_dump(data, sort_keys=True).encode()
        path.write_bytes(payload)
        return hashlib.sha256(payload).hexdigest()

    @staticmethod
    def _write_json(path, data):
        payload = json.dumps(data, sort_keys=True).encode()
        path.write_bytes(payload)
        return hashlib.sha256(payload).hexdigest()

    @staticmethod
    def _identity_pool():
        return {
            "name": "identity", "domain": "identity-data", "env": "staging", "app": "identity",
            "authority": "identity-redis", "leaseSeconds": 300, "renewSeconds": 60, "reservedSlots": 3,
            "recoveryEvidence": "redis-identity-staging",
            "members": ["permission-prod/shoubing-stable", "permission-prod/shoubing-canary"],
        }
