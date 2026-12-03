# pve-test 剑身权限目录 B2 CAS 前置

2026-12-03T01:57:38.781026+00:00 的 PRIMARY、TLS verify-full 和 `REPEATABLE READ READ ONLY` 实读覆盖五个 scope。B2 计划为 **6 个替换版本 + 5 个保留版本**。五个 scope 的 active pointer、激活记录和启用成员逐项对账，共 11 个 manifest 为 READY。当前 11 个 active 关联资格均已过期。全量摘要、选中版本、旧 proof ID、SHA、artifact、source/version、readiness digest、scope tuple 及结构化候选在同目录 `database-catalog-baseline.json`。

| 实际 scope / 应用 | expectedActiveRevision 基线 | pointer policy | 当前完整 selected set | B2 替换 | 保留版本 |
| --- | ---: | ---: | --- | --- | --- |
| `81000001` tianshu | 4 | 38 | tianshu-java v4 | tianshu-java | 无 |
| `81000002` tianquan-shoubing | 14 | 46 | tianquan-shoubing-java v8, tianquan-shoubing-web v7 | tianquan-shoubing-java, tianquan-shoubing-web | 无 |
| `81000003` tianquan-jianshen | 9 | 40 | tianquan-jianshen-java v8, tianquan-jianshen-web v5 | tianquan-jianshen-java | tianquan-jianshen-web v5 |
| `81000004` yuheng | 3 | 41 | yuheng-admin-java v2, yuheng-llm-java v1, yuheng-mcp-java v1, yuheng-web v3 | yuheng-admin-java | yuheng-llm-java v1, yuheng-mcp-java v1, yuheng-web v3 |
| `81000005` yaoguang | 7 | 42 | yaoguang-java v7, yaoguang-web v6 | yaoguang-java | yaoguang-web v6 |

**现行 11 张旧资格**

| Scope | Producer | 现选版本 | 旧 qualificationId | 实际到期 UTC | B2 动作 |
| --- | --- | ---: | --- | --- | --- |
| `81000001` | `tianshu-java` | 4 | `120849283116929024` | 2026-11-30T11:36:53+00:00 | 换新版本 |
| `81000002` | `tianquan-shoubing-java` | 8 | `121472216076152832` | 2026-12-02T04:52:12+00:00 | 换新版本 |
| `81000002` | `tianquan-shoubing-web` | 7 | `121472219276406784` | 2026-12-02T04:52:12+00:00 | 换新版本 |
| `81000003` | `tianquan-jianshen-java` | 8 | `121292855419084800` | 2026-12-01T16:59:29+00:00 | 换新版本 |
| `81000003` | `tianquan-jianshen-web` | 5 | `121292858581590016` | 2026-12-01T16:59:29+00:00 | 保留版本，重取资格 |
| `81000004` | `yuheng-admin-java` | 2 | `121292949245665280` | 2026-12-01T16:59:51+00:00 | 换新版本 |
| `81000004` | `yuheng-llm-java` | 1 | `121292952252981248` | 2026-12-01T16:59:51+00:00 | 保留版本，重取资格 |
| `81000004` | `yuheng-mcp-java` | 1 | `121292955172216832` | 2026-12-01T16:59:51+00:00 | 保留版本，重取资格 |
| `81000004` | `yuheng-web` | 3 | `121292958070480896` | 2026-12-01T16:59:51+00:00 | 保留版本，重取资格 |
| `81000005` | `yaoguang-java` | 7 | `121293027100336128` | 2026-12-01T17:00:10+00:00 | 换新版本 |
| `81000005` | `yaoguang-web` | 6 | `121293030405447680` | 2026-12-01T17:00:10+00:00 | 保留版本，重取资格 |

在同一个数据库快照按源码的 enabled grant、sourceRef、摘要和未到期条件扫描当前选中版本，找到 0 条可复用的资格候选。即使观察到候选，也须在 B2 的实际 CAS 时重新核验。

五个 scope 共读取 18 条脱敏剑身发布 grant。按 issuer/client/resource 组合逐成员匹配，每个 scope 在剑身配置层均有一组完整 ACTIVATE 绑定。此查询未验证守柄对应 SERVICE 客户端、OAuth grant、凭据投影或真实 token。维护前以新候选和不变成员的实际 sourceRef 核对有限授权，签收临时启用与撤权。

## 待审批执行口径

- 每个 scope 编一个完整 CAS，按当前 enabled 全集合。替换五个后端 Java 和守柄既有 stable Web 生产者。守柄 Web 使用本轮批准的 d31 FULL manifest 与对应新 stable 制品。六个替换版本字段均保留 `null`，由实际注册/READY 回执填写。其他五个成员复用记录中的 producer version，逐个复核未变 commit/build、manifest/policy 和实际 artifact。
- 四个新 path 前端走单独发布，保留现行根路径 Service 的本次计划以外生产者。新租户开通目录与新路径前端的生产者和 Java 绑定仍需在 T01/T04 用真实目标、目录 revision、资源和实际 OAuth 链路验证。
- 在维护动作之前重新读每个 scope 的 active revision、启用成员与选中版本、producer registration head、manifest/policy/metadata/artifact 和 immutable descriptor digest。漂移须重新审阅，避免覆盖其他人的目录变更。选中版本来自真实回执，CAS revision 使用当下活动 pointer，policy version 以实际签收回执为准。
- 清单 Plan 与 Register 走 `/api/v1/permission-manifests/plans` 和 `/api/v1/permission-manifests/registrations`。现端点和 SOURCE import 流程产生真实 READY，再由已审批部署操作者核验可复验 workload/readiness，调用 `/internal/v1/permission-catalogs/deployment-qualifications`。资格签发要求真实检查时间在过去 5 分钟内、自签发起最多 900 秒且不得晚于调用 token 到期。
- 同 scope 的 `/api/v1/permission-catalogs/activations` 请求含 `target`、唯一 UUID `operationId`、`expectedActiveRevision` 和所有 `producers[]` 的 `producerId/producerVersion/qualificationId`。本文件的预填表供签收，待补字段为 `null`。同一激活 SERVICE caller 必须对本 scope 每个选中生产者有 ACTIVATE。每个资格的原签发者 grant 在 CAS 时仍须 enabled、含 QUALIFY_DEPLOYMENT 且精确允许 sourceRef。资格、READY 回执、manifest/policy、commit/build 和真实部署制品须逐条相配。
- 按 scope 分批做真实资格与 CAS，以免超过短资格窗口。对有效收据、完整 sibling 集合和 activation 新 descriptor 做读回后，再按批准窗口撤回临时发布资格。若返回未知，先用相同 operationId 查原结果和 pointer，保持相同请求摘要。
- 激活可能出现授权扩展或跨生产者引用闭包变化。以正式 plan diff 和现有 owner 规则签收，确认变化范围后才放行。工件 provenance 和真实 READY 由现受控 operator 核验。构建流水线成功不等同于部署证明。

表结构与读取条件由 [V16 migration](/Users/mario/SelfProject/Stellar-Enclosure/tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/resources/db/migration/V16__permission_catalog_and_runtime.sql)、[ActivationRepository](/Users/mario/SelfProject/Stellar-Enclosure/tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/registration/catalog/repository/PermissionCatalogActivationRepository.java)、[ActivationService](/Users/mario/SelfProject/Stellar-Enclosure/tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/registration/catalog/service/PermissionCatalogActivationService.java)、[QualificationRepository](/Users/mario/SelfProject/Stellar-Enclosure/tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/registration/catalog/repository/DeploymentQualificationRepository.java) 和 [QualificationService](/Users/mario/SelfProject/Stellar-Enclosure/tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/registration/catalog/service/DeploymentQualificationService.java) 复核。

采集仅读取权限目录表和相关 `information_schema` 列描述。无 token、原始客户端凭据、Shoubing 授权写、目录注册、激活或资格写入。
