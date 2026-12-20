"""Guard the test-only Agent projection DDL and its bounded retention job."""
import hashlib
import json
from pathlib import Path
import re
import unittest

import yaml


APP = Path(__file__).resolve().parents[2] / "overlays/pve-test/apps/tianxuan"
# tianxuan-service's db/egon-mp/repository-manifest.json version 20261220_001.
DDL_SHA256 = "cb5d63936c0cb4c5e23925642827d6d6814bdd5f67975b026821e5f5d5f5f10f"


class AgentObservationJobsTest(unittest.TestCase):
    def load(self, name, kind):
        self.assertIn(name, yaml.safe_load((APP / "kustomization.yaml").read_text())["resources"])
        resource = yaml.safe_load((APP / name).read_text())
        self.assertEqual(kind, resource["kind"])
        self.assertEqual("ziwei-test", resource["metadata"]["namespace"])
        spec = resource["spec"]
        if kind == "CronJob":
            self.assertEqual("Forbid", spec["concurrencyPolicy"])
            self.assertEqual("Etc/UTC", spec["timeZone"])
            spec = spec["jobTemplate"]["spec"]
        pod = spec["template"]["spec"]
        self.assertTrue(pod["securityContext"]["runAsNonRoot"])
        self.assertFalse(pod["automountServiceAccountToken"])
        container, = pod["containers"]
        self.assertRegex(container["image"], "@sha256:[a-f0-9]{64}$")
        self.assertIn("ALL", container["securityContext"]["capabilities"]["drop"])
        env = {e["name"]: e for e in container["env"]}
        for key in ("PGPASSWORD", "PGUSER"):
            self.assertEqual("tianxuan-pg-runtime-auth", env[key]["valueFrom"]["secretKeyRef"]["name"])
        self.assertEqual("verify-full", env["PGSSLMODE"]["value"])
        self.assertEqual("pg-test-rw.data-test.svc.cluster.local", env["PGHOST"]["value"])
        script, = container["args"]
        self.assertIn("--dbname=tianxuan_single_test", script)
        self.assertIn("--single-transaction", script)
        self.assertIn("--set=ON_ERROR_STOP=1", script)
        self.assertIn("<<'SQL'", script)
        return resource, script.split("<<'SQL'\n", 1)[1].split("\nSQL")[0] + "\n"

    def test_ddl_is_identical_to_reviewed_master_data_migration(self):
        job, ddl = self.load("migration.yaml", "Job")
        self.assertEqual("PreSync", job["metadata"]["annotations"]["argocd.argoproj.io/hook"])
        self.assertEqual(DDL_SHA256, hashlib.sha256(ddl.encode()).hexdigest())

    def test_retention_only_expires_agent_projection(self):
        _, sql = self.load("retention.yaml", "CronJob")
        self.assertEqual({"tianxuan_agent_observation_events"}, set(re.findall(r"public\.(\w+)", sql)))
        self.assertIn("SET content = NULL", sql)
        self.assertIn("INTERVAL '30 days'", sql)
        self.assertIn("INTERVAL '90 days'", sql)
        self.assertEqual(2, sql.count("LIMIT 10000"))
        self.assertNotRegex(sql, r"(?i)\b(?:truncate|drop|cascade)\b")
        self.assertEqual(2, sql.count("SKIP LOCKED"))

    def test_coding_and_delivery_enable_together_only_on_the_agent_api(self):
        tianji = APP.parent / "tianji"
        resources = list(yaml.safe_load_all((tianji / "backend.yaml").read_text()))
        deployments = {o["metadata"]["name"]: o["spec"] for o in resources if o and o["kind"] == "Deployment"}
        agent = deployments["tianji-agent-api"]
        self.assertEqual(1, agent["replicas"])
        self.assertEqual({"maxSurge": 1, "maxUnavailable": 0}, agent["strategy"]["rollingUpdate"])
        switches = {"TIANJI_AGENT_OUTBOX_ENABLED", "TIANJI_OBSERVATIONS_ENABLED", "TIANJI_CODING_ENABLED"}
        applications = []
        for name, spec in deployments.items():
            pod = spec["template"]["spec"]
            for container in pod.get("initContainers", []) + pod["containers"]:
                env = {e["name"]: e.get("value") for e in container.get("env", [])}
                if (name, container["name"]) == ("tianji-agent-api", "application"):
                    applications.append(name)
                    self.assertTrue(all(env.get(k) == "true" for k in switches))
                    self.assertEqual("false", env["ADK_CAPTURE_MESSAGE_CONTENT_IN_SPANS"])
                    self.assertEqual("http://tianxuan-service.ziwei-test.svc.cluster.local:8080"
                                     "/api/v1/tianxuan/agent-observations/events", env["TIANJI_OBSERVATION_ENDPOINT"])
                else:
                    self.assertFalse(switches.intersection(env))
        self.assertEqual(["tianji-agent-api"], applications)

    def test_agent_catalog_and_observation_api_builds_track_their_locked_images(self):
        lock = json.loads((APP.parents[1] / "images.lock.json").read_text())["images"]
        for domain, name, image in (
            ("tianshu", "tianshu-admin-stable", "tianshu-admin"),
            ("tianji", "tianji-agent-api", "tianji-agent-server"),
            ("yaoguang", "yaoguang-stable", "yaoguang-admin"),
            ("tianxuan", "tianxuan-service", "tianxuan-service"),
        ):
            with self.subTest(domain=domain):
                entries = yaml.safe_load_all((APP.parent / domain / "backend.yaml").read_text())
                spec, = (entry["spec"] for entry in entries if entry and entry["kind"] == "Deployment"
                         and entry["metadata"]["name"] == name)
                container, = (c for c in spec["template"]["spec"]["containers"] if c["name"] == "application")
                target, = (item for item in lock if item["name"] == image)
                env = {e["name"]: e.get("value") for e in container["env"]}
                self.assertEqual(target["imageRef"], container["image"])
                self.assertEqual(target["commit"][:8] + "-" + str(target["pipelineId"]),
                                 env["EGON_COLA_COMPONENT_YUHENG_OPENAPI_BUILD_ID"])
                if domain == "tianshu":
                    self.assertEqual({"maxSurge": 1, "maxUnavailable": 0}, spec["strategy"]["rollingUpdate"])
