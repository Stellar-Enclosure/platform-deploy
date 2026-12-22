"""Check startup registration and managed ID lease health in the active test overlays."""
import json
from pathlib import Path
import unittest

import yaml


OVERLAY = Path(__file__).resolve().parents[2] / "overlays/pve-test"
LEGACY = "EGON_COLA_PLATFORM_TIANQUAN_JIANSHEN_CATALOG_SYNC_ON_STARTUP"
OPENAPI = "EGON_COLA_COMPONENT_YUHENG_OPENAPI_"


def deployments(domain):
    path = OVERLAY / "apps" / domain / "backend.yaml"
    for obj in yaml.safe_load_all(path.read_text()):
        if obj and obj["kind"] == "Deployment":
            pod = obj["spec"]["template"]["spec"]
            app, = (c for c in pod["containers"] if c["name"] == "application")
            env = {e["name"]: e.get("value") for e in app["env"]}
            yield obj["metadata"]["name"], obj, app, env


class CatalogRegistrationTest(unittest.TestCase):
    def assert_lease_probes(self, obj, env, readiness):
        members = "readinessState," + readiness + ",commonIdLease"
        self.assertEqual(members, env.get("MANAGEMENT_ENDPOINT_HEALTH_GROUP_READINESS_INCLUDE"))
        self.assertEqual("livenessState,commonIdLease", env.get("MANAGEMENT_ENDPOINT_HEALTH_GROUP_LIVENESS_INCLUDE"))
        annotations = obj["metadata"].get("annotations", {})
        self.assertEqual(members, annotations.get("stellar.io/readiness-members", members))
        self.assertEqual("required", annotations.get("stellar.io/id-lease", "required"))

    def assert_report(self, app, env, name):
        self.assertEqual("true", env["YUHENG_OPENAPI_REPORTING_ENABLED"])
        lock = json.loads((OVERLAY / "images.lock.json").read_text())
        image, = (i for i in lock["images"] if i["name"] == name)
        self.assertEqual(image["imageRef"], app["image"])
        self.assertEqual(image["commit"][:8] + "-" + str(image["pipelineId"]), env[OPENAPI + "BUILD_ID"])

    def test_yuheng_registry_and_reporters(self):
        names = set()
        for name, obj, app, env in deployments("yuheng"):
            if name == "yuheng-publisher":
                continue
            names.add(name)
            with self.subTest(name=name):
                self.assertEqual("false", env.get(LEGACY))
                self.assert_report(app, env, env[OPENAPI + "APPLICATION_CODE"])
                if name == "yuheng-model-service":
                    self.assertNotIn("MANAGEMENT_ENDPOINT_HEALTH_GROUP_LIVENESS_INCLUDE", env)
                else:
                    self.assertTrue(json.loads(env["SPRING_APPLICATION_JSON"])["egon.cola.component.id.redis.require-lease"])
                    self.assert_lease_probes(obj, env, "gatewayAdminAuditReadiness" if name == "yuheng-admin"
                                             else "mcpGatewayAuditReadiness,gatewayMcpRuntime")
        self.assertEqual({"yuheng-admin", "yuheng-model-service", "yuheng-mcp-service"}, names)
