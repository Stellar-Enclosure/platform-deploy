# Phase 4B-2 停步后的前置缺口

以下是本轮源码、封存 FULL 和现库只读结果共同支持的缺口。它们没有通过线上权限扩张、修改历史、提交半成品 CREATE 或放宽 CIDR 规避。当前 B2 维护窗不继续引入这些变更。

## 1. 合法的租户初始权限模型

`AuthorizationProvisionProperties.ApplicationTemplateVO` 要求非空 `permission-codes`，并拒绝归一化 `SYSTEM_` 前缀。权限必须来自目标租户同 scope 的当前 ACTIVE、READY 且具备有效资格的目录成员。

| 应用 | 封存证据 | 实际限制 |
| --- | --- | --- |
| Portal | commit `73854bd3fa0146c9ec4d0e7204654b225e24d473`；FULL 原文 SHA `979cf02d8067c6da9ef4e6a2781188592e6bfbb2ee7426fb118c9126e7e2df14` | `portal-web` 的 FULL/shell `permissionDefinitions=[]`。OAuth `portal:entry` 不等于 IAM 权限定义，不能借用其他应用权限填表 |
| 剑身 | Java FULL SHA `c92c92d5e244b252aee6c63a383f874a0ab89b856303d1906465e732e6ca7526`；Web FULL SHA `a3e78a392e249d0febb076846a8f2673b754ab4ac826de00df32cc505bceedfc` | Java 51 个 ACTIVE 定义全部为 `system:*`；Web 定义为空；现有守卫下没有合法非空模板 |
| 天枢／玉衡 | Java FULL 分别 25／16 个定义 | 天枢 22 个、玉衡 16 个仅通过此前缀筛选；仍需批准具体业务权限、目标目录及角色模板，不能自动授予全量 |

下一轮应先审定 Portal／剑身租户初始化语义：提供真实租户权限 producer 和模板，或明确调整无 IAM 权限应用的协议与安全语义。由各 owner 提交 Spec、实现、测试和新不可变制品；不能直接删除 SYSTEM 权限保护来凑通。

## 2. 两个新租户的八个独立目标目录

`PermissionCatalogScopeRepository.lockTargetScope` 使用真实 `identityTenantId`，四应用各一 scope。因此两个 CREATE 需要八个目标 scope。`PermissionCatalogCaller` 要求签名 TENANT token 的 tenantId 等于目标 scope，旧控制租户票不能复用。原五个控制 scope、11 成员、18 条 catalog grants 只覆盖原控制目录。

在当前成员布局下，每租户预计天枢 1、剑身 2、玉衡 4、Portal 条件性 1，共至少 16 次目标成员 READY／qualification 和至少 16 条目标目录 grant；最终数量须由合法 Portal 模型及 actor 分离设计确定，不能当作已批准名额。

需要审定目标身份分配、B0 目录初始化、target-specific SERVICE actor、issuer/audience/source、权限生命周期、角色模板版本与真实 `expected-active-revision`，再完成各 scope 的 native plans → registrations → READY → qualification → activation CAS。B0 不会自动完成初始角色，B1 不能冒充正常 CREATE。两个目标 ID 尚未分配，本轮没有为获得 ID 故意提交部分失败工单。

剑身现运行配置为八个 bindings、六应用、单一控制租户。新租户还需要真实 scope、tenant、issuer/audience、actor 和运行四元绑定；不能用控制目录版本或假设 `producerVersion+1` 代替实际回执。

## 3. Provisioning owner 授权与 HTTPS 接线

原批准的九条 publisher/feed OAuth grant 不覆盖以下 owner 调用。现场只读结果：三个 scope 的现存 grant 覆盖数量均为 0；本轮没有创建原九条，也没有扩展以下权限。

| 原生调用 | 需要的 scope |
| --- | --- |
| 天枢 Admin／ConfigPublisher → 守柄 validate/execute | `service:tenant-ingress:identity-provision` |
| 天枢 ConfigPublisher → 剑身 execute | `service:tenant-ingress:authorization-execute` |
| 剑身 → 守柄 verify | `service:tenant-ingress:identity-verify` |

源码约束下，候选方案需要两个现有 TENANT client 的 scope union 和三个现有 ACTIVE target grants 的 ID/version CAS；新增 grant 行仍为原九行，另有三次既有行变更。scope policy 更新会撤销相关旧 SERVICE token，须提前审定影响并换票回归。不能随意建立另一个 appId 绕过天枢 exact `xingyuan/tianshu` caller guard。

owner 客户端要求 HTTPS。现七条旧 Gateway Route 对这些 internal 路径落入静态 8080 fallback，不能拿 SPA 200 充作 owner 成功，也不能改旧 Route 绕行。待审候选为 permission namespace 两个仅 18443 的 ClusterIP Service、五个现 stable Pod 内受限 TLS sidecar 和精确 CNP。它们尚未创建、尚未批准为本轮执行项。

五个 sidecar 另增 requests 100m／320 MiB；条件装箱要求守柄固定在 infra01／worker01、剑身排除 infra01，且保持 HPA 冻结与 maxSurge0。按该放置，最小 requests 余量为 worker01 301.121 MiB；不约束放置可压低到约 19 MiB。因此不能沿用 B1.5“全部转绿”结论直接部署新增接线。下一轮应重新 fresh 采集并连同 placement、owner 端点与授权一起审定。

## 4. 精确隔离恢复硬门槛

本轮三库新备份和独立全量读回通过。Docker Desktop 随后不可用，一次重启遇到 `starting electron: unmarshaling start request: unexpected EOF`，backend monitor exit 150。日志显示先前有 GUI quit 请求；证据不确定操作来源，不归因于具体人员，也没有建立 OOM 原因。

此前仅验证空 PG 18.7／vector 0.8.7、network none、TLS／SCRAM；没有把本轮三库 dump 恢复到隔离实例。七项迁移／终验步骤通过数为 **0/7**。因此 120 分钟闸门未满足，在截止前即决定退出，不触碰现场 DDL。本轮 T0 不重置；后续须在前述模型缺口闭合、隔离引擎可验证后，重新取得维护窗放行并生成新的共同恢复点。
