import hashlib
import json
import sys
import unittest
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import render_mcp_publication as mcp_pub  # noqa: E402


class RenderMcpPublicationTest(unittest.TestCase):
    def test_canonical_json_matches_java_jcs_and_step32_vectors(self) -> None:
        empty_content = {
            "servers": [],
            "tools": [],
            "resources": [],
            "resourceTemplates": [],
            "prompts": [],
            "taskPolicies": [],
            "apps": [],
            "remoteProviders": [],
            "remoteMounts": [],
        }
        canonical_empty = mcp_pub.canonical_json_bytes(empty_content)
        self.assertEqual(
            "b9046fa4b46efc153182c6849214e042f75de05033b09fd2d9e17835a71e400f",
            hashlib.sha256(canonical_empty).hexdigest(),
        )

        step32_proof = {
            "schemaVersion": "yuheng-mcp-mapping-publication-v1",
            "publicationId": "301",
            "ownerTenantId": "7",
            "gatewayGroupId": "10",
            "sourceRelease": {
                "releaseId": "301",
                "artifactSha256": "34a2c3a6c1333f1f9b35c447b46ed81bf78b1bb91f3fa6d3ddff0cf5450438ba",
                "mappingContentSha256": "0734a534012825e8414c480e33b011368cbcf02cc090610ae2be166fa1b705bd",
            },
            "publishedSi": {
                "resourceId": "201",
                "versionId": "501",
                "versionNo": "1",
                "digestSha256": "b" * 64,
                "bizCode": "commerce",
                "namespaceCode": "default",
                "envCode": "test",
                "ownerAppCode": None,
                "resourceKey": "orders",
            },
            "mappings": [
                {
                    "toolId": "da2c81693a40d61a481a91fccd5d6ee91dc6ad71508eeaa8c4c30a3267c58b7b",
                    "dependencyClosureDigest": "c" * 64,
                    "sourceOperation": {
                        "operationId": "101",
                        "operationKey": "http:orders:GET:/orders/101",
                        "definitionDigest": "a" * 64,
                    },
                    "siServer": {
                        "resourceId": "201",
                        "versionId": "501",
                        "versionNo": "1",
                        "digestSha256": "b" * 64,
                        "bizCode": "commerce",
                        "namespaceCode": "default",
                        "envCode": "test",
                        "resourceKey": "orders",
                    },
                    "tool": {
                        "toolId": "da2c81693a40d61a481a91fccd5d6ee91dc6ad71508eeaa8c4c30a3267c58b7b",
                        "serverCode": "orders",
                        "name": "orders.get",
                        "description": None,
                        "sourceType": "LOCAL_OPERATION",
                        "operationId": "101",
                        "operationProtocol": "HTTP",
                        "remoteMountId": None,
                        "inputSchema": '{"type":"object"}',
                        "outputSchema": '{"type":"object"}',
                        "annotations": {},
                        "requiredPermissions": ["mcp:orders:read"],
                        "riskLevel": "LOW",
                        "idempotent": True,
                        "enabled": True,
                    },
                }
            ],
        }
        sealed = mcp_pub.seal_mapping_publication(step32_proof)
        self.assertEqual(
            "6123dcde4b13145840a7f5699c07f4f6a63db853859cde457fb5f90db88d293e",
            sealed["contentSha256"],
        )
        self.assertEqual(
            "2c54d55f3ae4d4067774c46c4378cd7ff2d05f9306a81d5cf0242da92a2acc63",
            sealed["artifactSha256"],
        )
        self.assertEqual(
            "f16225ee00b53be57b226cf83ac7ed121a6c69642d0716085e1cc0e4bfe61436",
            hashlib.sha256(mcp_pub.canonical_json_bytes(sealed)).hexdigest(),
        )

    def test_renders_stage1_approval_and_stage2_runtime_bundles_end_to_end(self) -> None:
        config = {
            "ownerTenantId": "119667689788309504",
            "gatewayGroupId": "125894917284712448",
            "bizCode": "ziwei",
            "namespaceCode": "default",
            "envCode": "test",
            "ownerAppCode": "",
            "serverCode": "stellar-platform-readonly",
            "serverId": "127100000000000010",
            "serverName": "星垣平台只读工具服务",
            "serverDescription": "提供知识库与平台超级智能资产的只读查询能力",
            "resourceUri": "https://yuheng.test.stellar.k8s.internal.egon.top/mcp/stellar-platform-readonly",
            "serverScopes": ["mcp:invoke"],
            "resourceId": "127100000000000001",
            "seedPublicationId": "127100000000000101",
            "boundPublicationId": "127100000000000102",
            "observedAt": "2026-12-19T00:00:00Z",
            "validUntil": "2027-12-31T00:00:00Z",
            "mcpServiceName": "yuheng-mcp-service",
            "mcpNamespace": "ziwei-test",
            "mcpPort": 18084,
            "operations": [
                {
                    "operationId": "1001",
                    "method": "GET",
                    "path": "/api/v1/yuheng/admin/workspace/knowledge-bases",
                    "toolName": "list_workspace_knowledge_bases",
                    "summary": "查询当前租户工作区可见的瑶光知识库列表",
                    "requiredPermissions": ["yaoguang:kb:read"],
                    "service": "yaoguang-public",
                    "namespace": "ziwei-test",
                    "port": 80,
                    "audience": "https://yaoguang.test.stellar.k8s.internal.egon.top/api",
                    "queryProperties": {},
                },
                {
                    "operationId": "1002",
                    "method": "GET",
                    "path": "/api/v1/tianshu/si/resources",
                    "toolName": "list_si_resources",
                    "summary": "按类型查询天枢超级智能资产目录",
                    "requiredPermissions": ["tianshu:si:read"],
                    "service": "tianshu-admin-http-stable",
                    "namespace": "ziwei-test",
                    "port": 18080,
                    "audience": "https://tianshu.test.stellar.k8s.internal.egon.top/api",
                    "queryProperties": {
                        "bizCode": {"type": "string"},
                        "namespaceCode": {"type": "string"},
                        "envCode": {"type": "string"},
                        "kind": {"type": "string"},
                    },
                },
            ],
        }

        stage1 = mcp_pub.render_stage1(config)
        self.assertEqual(64, len(stage1["siDigestSha256"]))
        self.assertEqual(64, len(stage1["approvalsSha256"]))

        si_spec = json.loads(stage1["siSpecJson"])
        self.assertEqual("mcp-server-v2", si_spec["schemaVersion"])
        self.assertEqual("COMPOSED_API", si_spec["sourceType"])
        self.assertEqual("STREAMABLE_HTTP", si_spec["transport"])
        self.assertEqual("2025-11-25", si_spec["protocolVersion"])
        self.assertEqual(2, len(si_spec["tools"]))
        tool_ids = [m["toolId"] for m in stage1["seed"]["mappings"]]
        self.assertEqual(sorted(tool_ids), tool_ids)

        approvals = json.loads(stage1["approvalsJson"])
        self.assertEqual("1", approvals["schemaVersion"])
        self.assertEqual(1, len(approvals["approvals"]))
        self.assertEqual(stage1["siDigestSha256"], approvals["approvals"][0]["canonicalSpecSha256"])
        self.assertEqual("2027-12-31T00:00:00Z", approvals["approvals"][0]["validUntil"])

        stage2 = mcp_pub.render_stage2(
            config,
            version_id="127100000000000501",
            version_no="1",
            catalog_version="2",
        )
        self.assertEqual(64, len(stage2["bindingsSha256"]))
        self.assertEqual(64, len(stage2["catalogSha256"]))

        bindings = json.loads(stage2["bindingsJson"])
        self.assertEqual("mcp-execution-binding-v1", bindings["schemaVersion"])
        self.assertEqual("2027-12-31T00:00:00Z", bindings["validUntil"])
        self.assertEqual(2, len(bindings["bindings"]))
        for b in bindings["bindings"]:
            self.assertEqual("https://tianquan.stellar.internal", b["transport"]["credential"]["issuer"])
            self.assertEqual("1", b["si"]["versionNo"])
            self.assertEqual("127100000000000501", b["si"]["versionId"])

        catalog = json.loads(stage2["catalogJson"])
        self.assertEqual("mcp-rule-projection-v1", catalog["schemaVersion"])
        self.assertEqual("2027-12-31T00:00:00Z", catalog["validUntil"])
        self.assertEqual(["mcp:invoke"], catalog["serverScopes"]["stellar-platform-readonly"])
        self.assertEqual(2, len(catalog["bindingPins"]))
        self.assertEqual(2, len(catalog["content"]["tools"]))
        self.assertEqual(["STABLE_2025_11_25"], catalog["content"]["servers"][0]["dialects"])
        self.assertEqual(60, catalog["content"]["servers"][0]["listCacheTtlSeconds"])

    def test_rejects_write_operations_or_invalid_expiry(self) -> None:
        bad_method = {
            "ownerTenantId": "119667689788309504",
            "gatewayGroupId": "125894917284712448",
            "bizCode": "ziwei",
            "namespaceCode": "default",
            "envCode": "test",
            "ownerAppCode": "",
            "serverCode": "stellar-platform-readonly",
            "serverId": "127100000000000010",
            "serverName": "Readonly",
            "serverDescription": "Readonly",
            "resourceUri": "https://yuheng.test.stellar.k8s.internal.egon.top/mcp/stellar-platform-readonly",
            "serverScopes": ["mcp:invoke"],
            "resourceId": "127100000000000001",
            "seedPublicationId": "127100000000000101",
            "boundPublicationId": "127100000000000102",
            "observedAt": "2026-12-19T00:00:00Z",
            "validUntil": "2027-12-31T00:00:00Z",
            "mcpServiceName": "yuheng-mcp-service",
            "mcpNamespace": "ziwei-test",
            "mcpPort": 18084,
            "operations": [
                {
                    "operationId": "1001",
                    "method": "DELETE",
                    "path": "/api/v1/tianshu/si/resources/1",
                    "toolName": "delete_resource",
                    "summary": "Delete",
                    "requiredPermissions": ["tianshu:si:write"],
                    "service": "tianshu-admin-http-stable",
                    "namespace": "ziwei-test",
                    "port": 18080,
                    "audience": "https://tianshu.test.stellar.k8s.internal.egon.top/api",
                }
            ],
        }
        with self.assertRaises(ValueError):
            mcp_pub.render_stage1(bad_method)


if __name__ == "__main__":
    unittest.main()
