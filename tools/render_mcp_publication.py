#!/usr/bin/env python3
"""Deterministic offline renderer for Tianshu SI MCP publication approvals and Yuheng MCP runtime mounts.

Produces byte-exact canonical JSON and SHA-256 digests compatible with:
- DdcSiMcpPublicationApprovalConfiguration & DdcSiMcpContentStrategy (tianshu-service)
- McpPublishedBindingLoader & McpGatewayRuleCompilerStrategy (yuheng-service)
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import json
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

SOURCE_DESCRIPTOR_FIELDS = (
    "schemaVersion",
    "sourceType",
    "protocolVersion",
    "transport",
    "endpoint",
    "command",
    "args",
    "env",
    "headers",
    "credentialRef",
    "serviceBinding",
    "artifact",
    "apiMapping",
)

SAFE_READONLY_METHODS = frozenset({"GET", "HEAD"})


def _normalize_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _normalize_value(value[k]) for k in sorted(value.keys())}
    if isinstance(value, list):
        return [_normalize_value(item) for item in value]
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not (value == value and abs(value) != float("inf")):
            raise ValueError("Non-finite float is forbidden in canonical JSON")
        dec = Decimal(str(value)).normalize()
        if dec == dec.to_integral():
            return int(dec)
        return float(dec)
    raise TypeError(f"Unsupported JSON value type: {type(value)!r}")


def canonical_json_str(value: Any) -> str:
    normalized = _normalize_value(value)
    return json.dumps(normalized, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def canonical_json_bytes(value: Any) -> bytes:
    return canonical_json_str(value).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_sha256(value: Any) -> str:
    return sha256_hex(canonical_json_bytes(value))


def compute_tool_id(server_code: str, operation_key: str) -> str:
    return sha256_hex(f"{server_code}\x00{operation_key}".encode("utf-8"))


def compute_dependency_closure_digest(
    owner_tenant_id: str,
    resource_id: str,
    version_id: str,
    version_no: str,
    env_code: str,
    si_digest_sha256: str,
) -> str:
    payload = {
        "schemaVersion": "1",
        "root": {
            "tenantId": str(owner_tenant_id),
            "resourceId": str(resource_id),
            "versionId": str(version_id),
            "versionNo": str(version_no),
            "kind": "MCP",
            "envCode": str(env_code),
            "digestSha256": str(si_digest_sha256),
        },
        "source": None,
        "nodes": [],
        "edges": [],
    }
    return canonical_sha256(payload)


def seal_mapping_seed(seed: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(seed)
    out.pop("artifactSha256", None)
    payload = {
        "schemaVersion": out["schemaVersion"],
        "registeredSi": out["registeredSi"],
        "mappings": out["mappings"],
    }
    out["contentSha256"] = canonical_sha256(payload)
    without_artifact = copy.deepcopy(out)
    without_artifact.pop("artifactSha256", None)
    out["artifactSha256"] = canonical_sha256(without_artifact)
    return out


def seal_mapping_publication(proof: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(proof)
    out.pop("artifactSha256", None)
    payload = {
        "schemaVersion": out["schemaVersion"],
        "ownerTenantId": out["ownerTenantId"],
        "gatewayGroupId": out["gatewayGroupId"],
        "publishedSi": out["publishedSi"],
        "mappings": out["mappings"],
    }
    out["contentSha256"] = canonical_sha256(payload)
    without_artifact = copy.deepcopy(out)
    without_artifact.pop("artifactSha256", None)
    out["artifactSha256"] = canonical_sha256(without_artifact)
    return out


def _parse_utc_instant(raw: str, field_name: str) -> dt.datetime:
    if not isinstance(raw, str) or not raw.endswith("Z"):
        raise ValueError(f"{field_name} must be an ISO-8601 UTC timestamp ending with 'Z'")
    return dt.datetime.fromisoformat(raw[:-1] + "+00:00")


def _build_operation_artifacts(config: dict[str, Any]) -> list[dict[str, Any]]:
    server_code = str(config["serverCode"]).strip()
    readonly_only = bool(config.get("readonlyOnly", True))
    raw_ops = config.get("operations") or []
    if not raw_ops:
        raise ValueError("operations must be a non-empty list")

    built: list[dict[str, Any]] = []
    for op in raw_ops:
        method = str(op["method"]).strip().upper()
        if readonly_only and method not in SAFE_READONLY_METHODS:
            raise ValueError(f"Unsafe non-readonly HTTP method rejected: {method}")
        risk_level = str(op.get("riskLevel", "LOW")).strip().upper()
        if readonly_only and risk_level != "LOW":
            raise ValueError(f"Non-LOW riskLevel rejected for readonly MCP server: {risk_level}")

        path = str(op["path"]).strip()
        if not path.startswith("/"):
            raise ValueError(f"Operation path must start with '/': {path}")
        operation_id = str(op["operationId"]).strip()
        operation_key = str(op.get("operationKey") or f"{method} {path}").strip()
        tool_name = str(op["toolName"]).strip()
        summary = str(op["summary"]).strip()
        required_permissions = sorted({str(p).strip() for p in op.get("requiredPermissions", []) if str(p).strip()})
        tool_id = compute_tool_id(server_code, operation_key)

        query_props = op.get("queryProperties") or {}
        path_props = op.get("pathProperties") or {}
        req_properties: dict[str, Any] = {}
        req_required: list[str] = []
        if path_props:
            path_required = sorted(op.get("requiredPathParams") or list(path_props.keys()))
            path_schema: dict[str, Any] = {"type": "object", "properties": path_props}
            if path_required:
                path_schema["required"] = path_required
                req_required.append("path")
            req_properties["path"] = path_schema
        if query_props:
            query_schema: dict[str, Any] = {"type": "object", "properties": query_props}
            query_required = sorted(op.get("requiredQueryParams") or [])
            if query_required:
                query_schema["required"] = query_required
                req_required.append("query")
            req_properties["query"] = query_schema

        request_schema: dict[str, Any] = {"type": "object", "properties": req_properties}
        if req_required:
            request_schema["required"] = req_required
        response_schema: dict[str, Any] = op.get("responseSchema") or {"type": "object"}

        definition_obj = {
            "summary": summary,
            "tags": list(op.get("tags") or []),
            "requestSchema": request_schema,
            "responseSchema": response_schema,
            "errorSchema": [],
            "descriptorSnapshot": None,
            "attributes": {
                "description": summary,
                "mcpExposure": {
                    "registerMcp": True,
                    "mcpServerCode": server_code,
                    "mcpName": tool_name,
                    "riskLevel": risk_level,
                    "idempotent": True,
                    "requiredPermissions": required_permissions,
                },
            },
            "externalAccessible": False,
        }
        definition_json = canonical_json_str(definition_obj)
        definition_digest = sha256_hex(definition_json.encode("utf-8"))
        input_schema_str = canonical_json_str(request_schema)
        output_schema_str = canonical_json_str(response_schema)

        runtime_tool = {
            "toolId": tool_id,
            "serverCode": server_code,
            "name": tool_name,
            "description": summary,
            "sourceType": "LOCAL_OPERATION",
            "operationId": operation_id,
            "operationProtocol": "HTTP",
            "remoteMountId": None,
            "inputSchema": input_schema_str,
            "outputSchema": output_schema_str,
            "annotations": {},
            "requiredPermissions": required_permissions,
            "riskLevel": risk_level,
            "idempotent": True,
            "enabled": True,
        }
        si_tool = {
            "toolId": tool_id,
            "name": tool_name,
            "description": summary,
            "inputSchema": request_schema,
            "outputSchema": response_schema,
            "requiredPermissions": required_permissions,
            "riskLevel": risk_level,
            "idempotent": True,
            "enabled": True,
        }
        source_operation = {
            "operationId": operation_id,
            "operationKey": operation_key,
            "definitionDigest": definition_digest,
        }
        operation_node = {
            "operationId": operation_id,
            "operationKey": operation_key,
            "protocol": "HTTP",
            "methodIdentity": f"{method} {path}",
            "definitionDigest": definition_digest,
            "definitionJson": definition_json,
            "rpcDescriptor": None,
        }
        scopes = list(op.get("outboundScopes") or required_permissions or ["mcp:invoke"])
        audience = str(op["audience"]).strip()
        if not audience.startswith("https://"):
            raise ValueError(f"Operation audience must be an https:// URI: {audience}")
        transport_node = {
            "namespace": str(op["namespace"]).strip(),
            "service": str(op["service"]).strip(),
            "port": str(op["port"]).strip(),
            "rpcBindingId": None,
            "rpcBindingVersion": None,
            "credential": {
                "issuer": str(op.get("issuer") or "https://tianquan.stellar.internal"),
                "registrationId": str(op.get("registrationId") or "yuheng-mcp-tenant-a"),
                "appId": str(op.get("appId") or "yuheng-mcp"),
                "identityTenantId": str(config["ownerTenantId"]),
                "audience": audience,
                "scopes": scopes,
            },
        }
        built.append(
            {
                "toolId": tool_id,
                "bindingId": str(op.get("bindingId") or f"{server_code}-{tool_name.replace('_', '-')}"),
                "sourceOperation": source_operation,
                "runtimeTool": runtime_tool,
                "siTool": si_tool,
                "operationNode": operation_node,
                "transportNode": transport_node,
            }
        )

    built.sort(key=lambda item: item["toolId"])
    return built


def render_stage1(config: dict[str, Any]) -> dict[str, Any]:
    observed_dt = _parse_utc_instant(str(config["observedAt"]), "observedAt")
    valid_dt = _parse_utc_instant(str(config["validUntil"]), "validUntil")
    if valid_dt <= observed_dt:
        raise ValueError("validUntil must be strictly after observedAt")

    owner_tenant_id = str(config["ownerTenantId"]).strip()
    gateway_group_id = str(config["gatewayGroupId"]).strip()
    biz_code = str(config["bizCode"]).strip()
    namespace_code = str(config["namespaceCode"]).strip()
    env_code = str(config["envCode"]).strip()
    owner_app_raw = config.get("ownerAppCode")
    owner_app_nullable = None if owner_app_raw in (None, "") else str(owner_app_raw).strip()
    owner_app_scope = "" if owner_app_nullable is None else owner_app_nullable
    server_code = str(config["serverCode"]).strip()
    resource_id = str(config["resourceId"]).strip()
    seed_pub_id = str(config["seedPublicationId"]).strip()

    ops = _build_operation_artifacts(config)
    mcp_service = str(config.get("mcpServiceName") or "yuheng-mcp-service").strip()
    mcp_ns = str(config.get("mcpNamespace") or "ziwei-test").strip()
    mcp_port = int(config.get("mcpPort") or 18084)
    endpoint = f"http://{mcp_service}.{mcp_ns}.svc.cluster.local:{mcp_port}/mcp/{server_code}"

    reg_descriptor_sha = canonical_sha256(
        {
            "serverCode": server_code,
            "endpoint": endpoint,
            "toolIds": [o["toolId"] for o in ops],
        }
    )
    seed_raw = {
        "schemaVersion": "yuheng-mcp-mapping-seed-v1",
        "publicationId": seed_pub_id,
        "ownerTenantId": owner_tenant_id,
        "gatewayGroupId": gateway_group_id,
        "sourceDraftRevision": str(config.get("sourceDraftRevision") or "1"),
        "frozenAt": str(config["observedAt"]),
        "registeredSi": {
            "registrationId": str(config.get("registrationId") or resource_id),
            "resourceId": resource_id,
            "bizCode": biz_code,
            "namespaceCode": namespace_code,
            "envCode": env_code,
            "ownerAppCode": owner_app_nullable,
            "resourceKey": server_code,
            "kind": "MCP",
            "registrationRevision": "1",
            "registrationDescriptorSha256": reg_descriptor_sha,
        },
        "mappings": [
            {
                "toolId": o["toolId"],
                "sourceOperation": o["sourceOperation"],
                "tool": o["runtimeTool"],
            }
            for o in ops
        ],
    }
    seed = seal_mapping_seed(seed_raw)

    capability_fingerprint = canonical_sha256([o["siTool"] for o in ops])
    si_spec = {
        "schemaVersion": "mcp-server-v2",
        "sourceType": "COMPOSED_API",
        "protocolVersion": "2025-11-25",
        "transport": "STREAMABLE_HTTP",
        "capabilityFingerprint": capability_fingerprint,
        "endpoint": endpoint,
        "args": [],
        "env": {},
        "headers": {},
        "serviceBinding": {
            "bindingId": f"{server_code}-service",
            "revision": "1",
            "serviceName": mcp_service,
            "namespace": mcp_ns,
            "port": mcp_port,
        },
        "apiMapping": {
            "gatewayGroupId": gateway_group_id,
            "publicationId": seed_pub_id,
            "schemaVersion": "yuheng-mcp-mapping-seed-v1",
            "contentSha256": seed["contentSha256"],
            "artifactSha256": seed["artifactSha256"],
        },
        "tools": [o["siTool"] for o in ops],
        "dependencies": [],
        "resources": [],
        "apps": [],
        "remoteMounts": [],
    }
    si_spec_json = canonical_json_str(si_spec)
    si_digest_sha256 = sha256_hex(si_spec_json.encode("utf-8"))

    source_descriptor = {k: si_spec[k] for k in SOURCE_DESCRIPTOR_FIELDS if k in si_spec}
    source_descriptor_sha256 = canonical_sha256(source_descriptor)

    approvals_doc = {
        "schemaVersion": "1",
        "approvals": [
            {
                "approvalId": str(config.get("approvalId") or f"approval-{server_code}-v1"),
                "scope": {
                    "tenantId": owner_tenant_id,
                    "bizCode": biz_code,
                    "namespaceCode": namespace_code,
                    "envCode": env_code,
                    "ownerAppCode": owner_app_scope,
                    "resourceKey": server_code,
                    "resourceId": resource_id,
                },
                "validUntil": str(config["validUntil"]),
                "canonicalSpecSha256": si_digest_sha256,
                "sourceEvidence": {
                    "sourceType": "COMPOSED_API",
                    "protocolVersion": "2025-11-25",
                    "sourceDescriptorSha256": source_descriptor_sha256,
                    "capabilityFingerprint": capability_fingerprint,
                    "observedAt": str(config["observedAt"]),
                },
                "apiMappingEvidence": seed,
            }
        ],
    }
    approvals_json = canonical_json_str(approvals_doc)
    approvals_sha256 = sha256_hex(approvals_json.encode("utf-8"))

    return {
        "seed": seed,
        "siSpec": si_spec,
        "siSpecJson": si_spec_json,
        "siDigestSha256": si_digest_sha256,
        "approvals": approvals_doc,
        "approvalsJson": approvals_json,
        "approvalsSha256": approvals_sha256,
        "_operations": ops,
    }


def render_stage2(
    config: dict[str, Any],
    *,
    version_id: str,
    version_no: str = "1",
    catalog_version: str = "1",
    si_digest_sha256: str | None = None,
) -> dict[str, Any]:
    stage1 = render_stage1(config)
    seed = stage1["seed"]
    ops = stage1["_operations"]
    effective_si_digest = si_digest_sha256 or stage1["siDigestSha256"]

    owner_tenant_id = str(config["ownerTenantId"]).strip()
    gateway_group_id = str(config["gatewayGroupId"]).strip()
    biz_code = str(config["bizCode"]).strip()
    namespace_code = str(config["namespaceCode"]).strip()
    env_code = str(config["envCode"]).strip()
    owner_app_raw = config.get("ownerAppCode")
    owner_app_nullable = None if owner_app_raw in (None, "") else str(owner_app_raw).strip()
    server_code = str(config["serverCode"]).strip()
    resource_id = str(config["resourceId"]).strip()
    bound_pub_id = str(config["boundPublicationId"]).strip()
    valid_until = str(config["validUntil"]).strip()

    closure_digest = compute_dependency_closure_digest(
        owner_tenant_id=owner_tenant_id,
        resource_id=resource_id,
        version_id=str(version_id),
        version_no=str(version_no),
        env_code=env_code,
        si_digest_sha256=effective_si_digest,
    )
    si_ref = {
        "resourceId": resource_id,
        "versionId": str(version_id),
        "versionNo": str(version_no),
        "digestSha256": effective_si_digest,
        "bizCode": biz_code,
        "namespaceCode": namespace_code,
        "envCode": env_code,
        "ownerAppCode": owner_app_nullable,
        "resourceKey": server_code,
    }
    proof_raw = {
        "schemaVersion": "yuheng-mcp-mapping-publication-v1",
        "publicationId": bound_pub_id,
        "ownerTenantId": owner_tenant_id,
        "gatewayGroupId": gateway_group_id,
        "sourceRelease": {
            "releaseId": bound_pub_id,
            "artifactSha256": seed["artifactSha256"],
            "mappingContentSha256": seed["contentSha256"],
        },
        "publishedSi": si_ref,
        "mappings": [
            {
                "toolId": o["toolId"],
                "dependencyClosureDigest": closure_digest,
                "sourceOperation": o["sourceOperation"],
                "siServer": copy.deepcopy(si_ref),
                "tool": o["runtimeTool"],
            }
            for o in ops
        ],
    }
    proof = seal_mapping_publication(proof_raw)

    binding_entries = []
    binding_pins = []
    for o in ops:
        binding_version = str(config.get("bindingVersion") or version_no)
        binding_entries.append(
            {
                "bindingId": o["bindingId"],
                "version": binding_version,
                "ownerTenantId": owner_tenant_id,
                "serverCode": server_code,
                "toolId": o["toolId"],
                "si": copy.deepcopy(si_ref),
                "publicationEvidence": copy.deepcopy(proof),
                "sourceMappingEvidence": copy.deepcopy(seed),
                "operation": o["operationNode"],
                "transport": o["transportNode"],
            }
        )
        binding_pins.append(
            {
                "selection": {
                    "ownerTenantId": owner_tenant_id,
                    "serverCode": server_code,
                    "toolId": o["toolId"],
                },
                "pin": {
                    "bindingId": o["bindingId"],
                    "bindingVersion": binding_version,
                    "resourceId": resource_id,
                    "versionId": str(version_id),
                    "versionNo": str(version_no),
                    "siDigestSha256": effective_si_digest,
                    "publicationId": bound_pub_id,
                    "publicationArtifactSha256": proof["artifactSha256"],
                    "dependencyClosureDigest": closure_digest,
                },
            }
        )

    bindings_doc = {
        "schemaVersion": "mcp-execution-binding-v1",
        "validUntil": valid_until,
        "bindings": binding_entries,
    }
    bindings_json = canonical_json_str(bindings_doc)
    bindings_sha256 = sha256_hex(bindings_json.encode("utf-8"))

    content_doc = {
        "servers": [
            {
                "serverId": str(config["serverId"]),
                "serverCode": server_code,
                "name": str(config["serverName"]),
                "description": str(config["serverDescription"]),
                "instructions": str(
                    config.get("serverInstructions")
                    or "仅执行已获批的星垣平台只读查询操作，不修改任何业务状态。"
                ),
                "dialects": list(config.get("dialects") or ["STABLE_2025_11_25"]),
                "resourceUri": str(config["resourceUri"]),
                "listCacheTtlSeconds": int(
                    config["listCacheTtlSeconds"] if config.get("listCacheTtlSeconds") is not None else 60
                ),
                "enabled": True,
            }
        ],
        "tools": [o["runtimeTool"] for o in ops],
        "resources": [],
        "resourceTemplates": [],
        "prompts": [],
        "taskPolicies": [],
        "apps": [],
        "remoteProviders": [],
        "remoteMounts": [],
    }
    content_sha256 = canonical_sha256(content_doc)
    catalog_doc = {
        "schemaVersion": "mcp-rule-projection-v1",
        "ownerTenantId": owner_tenant_id,
        "version": str(catalog_version),
        "validUntil": valid_until,
        "contentSha256": content_sha256,
        "serverScopes": {
            server_code: list(config.get("serverScopes") or ["mcp:invoke"]),
        },
        "bindingPins": binding_pins,
        "content": content_doc,
    }
    catalog_json = canonical_json_str(catalog_doc)
    catalog_sha256 = sha256_hex(catalog_json.encode("utf-8"))

    return {
        **stage1,
        "publicationEvidence": proof,
        "dependencyClosureDigest": closure_digest,
        "bindings": bindings_doc,
        "bindingsJson": bindings_json,
        "bindingsSha256": bindings_sha256,
        "catalog": catalog_doc,
        "catalogJson": catalog_json,
        "catalogSha256": catalog_sha256,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render deterministic Tianshu & Yuheng MCP publication bundles.")
    parser.add_argument("--config", required=True, type=Path, help="Input JSON configuration file")
    parser.add_argument("--stage", choices=("stage1", "stage2"), default="stage1")
    parser.add_argument("--version-id", help="Published Tianshu SI versionId (required for stage2)")
    parser.add_argument("--version-no", default="1", help="Published Tianshu SI versionNo (default: 1)")
    parser.add_argument("--catalog-version", default="2", help="Yuheng active catalog version (default: 2)")
    parser.add_argument("--output", type=Path, help="Optional output JSON bundle path")
    args = parser.parse_args(argv)

    config = json.loads(args.config.read_text(encoding="utf-8"))
    if args.stage == "stage1":
        result = render_stage1(config)
        result.pop("_operations", None)
    else:
        if not args.version_id:
            parser.error("--version-id is required when --stage=stage2")
        result = render_stage2(
            config,
            version_id=args.version_id,
            version_no=args.version_no,
            catalog_version=args.catalog_version,
        )
        result.pop("_operations", None)

    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        sys.stdout.write(rendered + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
