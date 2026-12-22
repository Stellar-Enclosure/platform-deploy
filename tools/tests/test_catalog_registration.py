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

    def test_central_catalog_does_not_turn_off_openapi(self):
        legacy_clients = set()
        reporters = set()
        for domain in ("tianshu", "yaoguang", "tianji", "tianquan", "tianxuan"):
            for name, obj, app, env in deployments(domain):
                with self.subTest(name=name):
                    if "httpGet" not in app["readinessProbe"]:
                        continue
                    if domain in ("tianshu", "yaoguang", "tianji"):
                        legacy_clients.add(name)
                        self.assertEqual("false", env.get(LEGACY))
                    if domain in ("tianshu", "yaoguang"):
                        member = "ddcAuditReadiness" if domain == "tianshu" else "gatewayAdminAuditReadiness"
                        self.assert_lease_probes(obj, env, member)
                    if env.get("YUHENG_OPENAPI_REPORTING_ENABLED") == "true":
                        image = "tianquan" if domain == "tianquan" else env[OPENAPI + "APPLICATION_CODE"]
                        self.assert_report(app, env, image)
                        reporters.add(name)
        self.assertEqual({"tianshu-admin-stable", "tianshu-config", "yaoguang-stable", "yaoguang-worker",
                          "yaoguang-canary", "tianji-agent-api", "tianji-process-api"}, legacy_clients)
        self.assertEqual({"tianshu-admin-stable", "yaoguang-stable", "tianji-agent-api", "tianji-process-api",
                          "tianquan-service", "tianxuan-service"}, reporters)

    def test_tianquan_registers_reviewed_resources_without_replaying_bootstrap(self):
        service, = (env for name, _, _, env in deployments("tianquan") if name == "tianquan-service")
        self.assertEqual("true", service.get("TIANQUAN_CATALOG_REGISTRATION_ENABLED"))
        self.assertEqual("false", service.get("TIANQUAN_SCHEMA_INIT_ENABLED"))
