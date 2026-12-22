"""The monitoring UI needs reads without enabling Case execution on the test API."""
import json
from pathlib import Path
import unittest

import yaml


APP = Path(__file__).resolve().parents[2] / "overlays/pve-test/apps/tianji"


class TianjiProcessQueriesTest(unittest.TestCase):
    def test_only_the_process_api_reads_cases_and_tracks_the_registered_build(self):
        resources = yaml.safe_load_all((APP / "backend.yaml").read_text())
        deployments = [r for r in resources if r and r["kind"] == "Deployment"]
        lock = json.loads((APP.parents[1] / "images.lock.json").read_text())["images"]
        target, = (image for image in lock if image["name"] == "tianji-process-server")
        readers = []
        for deployment in deployments:
            name = deployment["metadata"]["name"]
            pod = deployment["spec"]["template"]["spec"]
            for container in pod.get("initContainers", []) + pod["containers"]:
                env = {entry["name"]: entry.get("value") for entry in container.get("env", [])}
                if env.get("STELLAR_TIANJI_PROCESS_API_CASE_READ_ENABLED") == "true":
                    readers.append((name, container["name"]))
                    self.assertEqual("true", env["STELLAR_TIANJI_PROCESS_API_ENABLED"])
                    self.assertEqual("true", env["STELLAR_TIANJI_PROCESS_AUTOMATION_ENABLED"])
                    self.assertEqual(target["imageRef"], container["image"])
                    self.assertEqual(target["commit"][:8] + "-" + str(target["pipelineId"]),
                                     env["EGON_COLA_COMPONENT_YUHENG_OPENAPI_BUILD_ID"])
                self.assertNotEqual("true", env.get("STELLAR_TIANJI_PROCESS_CASES_ENABLED"))
                self.assertNotEqual("true", env.get("STELLAR_TIANJI_PROCESS_CASES_NEW_STARTS_ENABLED"))
        self.assertEqual([("tianji-process-api", "application")], readers)
