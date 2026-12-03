# 旧天枢权限快照修复验收

**实施、制品和结构预检按本轮范围完成。现场业务验收待下一 B2。** 使用[执行计划](../../../docs/egon/plans/2026-12-03-11-30-legacy-permission-snapshot-fix.md)及[修复合约](../../../docs/egon/spec/2026-12-03-11-30-legacy-permission-snapshot-fix.md)。

| 要求 | 结果 |
| --- | --- |
| 单次快照读取和权限闭合 | 隔离验证通过。天枢原 `GET /api/v1/authorization/effective-permissions` 的 Rbac3 方法链每个请求只读一次。独立请求继续验证实时撤权。入站 proof、原 18128 分区、issuer、tenant、原审计和失败拒绝覆盖通过。 |
| 12 秒目标消费者与 15 秒外层 | 单调 deadline 覆盖取票和完整 HTTP，过期取消且零重试，原默认 5 秒。原浏览器制品和实际 10 个 Envoy 的 15 秒各自取证。正式依赖的隔离回环冷 7.303 秒、热 28 毫秒。远端目录和事务保留原边界。 |
| 剑身本地批量与容量 | 实际 PostgreSQL 本地资格 SQL 11→1，保留全租户角色图、DSD、实时目录和原事务。隔离四连接池能承载两次并发，满池第五次 5.010 秒内拒绝且无发布。只增三个固定阶段的低基数计时。 |
| 版本和制品 | 只新封存剑身、天枢两个 Admin `0.0.3` 和剑身 Maven Starter `0.0.4`，其他八镜像逐项复用。源码、依赖、Nexus／Harbor、OCI 与实际 JAR／FULL 的公开精确记录见[本轮制品清单](artifacts.json)。桌面 SSH 链路中断后，内网独立 reader 继续以校验 HTTPS 和全字节 SHA-256 读取 Maven 和 Harbor 大包。两个 Admin 内嵌依赖仅正式新版剑身 Starter 不同，其余剑身 364、天枢 368 个库逐字节同旧制品。 |
| API Server Dry-Run | 真实提交 66 个 dry-run 请求。58 个通过（46 create、11 replace、1 正 Gateway CAS），错误 UID／RV 两个 CAS 反例被预期拒绝。新 Namespace 尚未创建，依赖它的六对象按预期缺 Namespace，必须在 B2 建立确切 Namespace 后、安装对应对象前重跑。VAP 通过 API 结构审查，真实持久化后 CEL type-check 与负例仍在 B2。旧 Gateway 及七条精确 Route、25 Deployment、25 Service、四 App 和 17 HPA 的保护投影与停步基线及请求前后均一致。无意外拒绝或 API 警告。 [预检回执](dry-run.json) |
| 镜像与属性实际 admission 核对 | 11 个实际通过的 Deployment 全部对账容器镜像、`env` 和 `envFrom`。只有 `tianshu-admin-stable` 的 `SPRING_APPLICATION_JSON` 写入目标 `12s`，原审计与其余配置等值。正式参数与先前候选相同基线下重建请求，60 个请求体完全相同，差异只在两个新镜像涉及的六个 Deployment。Gateway patch 原样。9 项渲染检查和 10 项断线 owner 授权计划检查全部通过。 |
| 环境与下一轮停步 | pve-test 数据库、业务 OAuth 和用例无现场访问，未持久化集群变更、未同步四 App、未解冻 17 HPA、未切流。本轮结构校验不取代 B2。 |

天枢完整 `permission-producer` 对照仍有 7 项失败、1 项错误、13 项跳过，旧版与候选逐项一致。正式 Starter 和消费端 193、627、53 项复测通过，剑身独立原生与路由共 31 项通过。差分、正式字节差异及单项 SHA-256 见[源码和隔离验证](isolated-validation.md)。

下一轮只使用[维护窗放行单](../2026-12-03-tenant-ingress-phase4b-fix/b2-confirmation.md)及其关联的[执行顺序](../2026-12-03-tenant-ingress-phase4b-fix/b2-runbook.md)。三库备份与独立 SHA-256 读回仍在 T0+120 前，保持 T0+180／240 恢复时间。stable 升级并实读 FULL、控制目录、权威资格和版本绑定后，先完成旧 HUMAN 冷／热 5/5、每次 ≤14 秒、热快照 ≤4 秒和正常并发及覆盖，再创建目标租户。既有 E2E 人工身份凭据源已作元信息核验，下一窗到达门槛时以临时外部 0600 投影原生登录和核验。全套 T01–T09 与现场 Spec 审计仍待下一轮签收。

## 十镜封存清单

镜像位于 `harbor.k8s.internal.egon.top/stellar-enclosure`。

| 镜像 | 不可变 digest | 本轮状态 |
| --- | --- | --- |
| `portal-web` | `sha256:a6a705b4edf2f534955bd2add96a5348138e8d344566a6c0c701dcccae48a0db` | 核验后复用 |
| `tianquan-jianshen-web` | `sha256:2cab53eb4bd2b8d53572e1da5969245529c9f972ff741c4aad07f6bb9dea8ca3` | 核验后复用 |
| `yuheng-web` | `sha256:c5f414c7e99dde66239d5653d1191ad1c253600f54b67813de6b3bda6ca074e8` | 核验后复用 |
| `tianshu-web` | `sha256:0ec4f9b06cf9e30fb36ba36ed1c149241c511cbfd5e66fd24afd39340b587755` | 核验后复用 |
| `tianquan-shoubing-admin` | `sha256:5ee77be5377c5eddb2e7aa94002ab3a9ab3ba921ec5c3a0d06dc1b7ac73586a3` | 核验后复用 |
| `tianquan-jianshen-admin` | `sha256:9f13cb24312c3327ec507dd26ca3d6009a818741316ed5f762477c788d965781` | 新封存 |
| `tianshu-admin` | `sha256:9e410992130ff8a0813dbc5ef908efc929ef7b0e881ea40dd7aed4c440376cea` | 新封存 |
| `yuheng-admin` | `sha256:080000d75fdca761bd2196775938af11c7e6433f497aaaaf302c95fb70423a0a` | 核验后复用 |
| `yaoguang-admin` | `sha256:c16d134230e62178c34ed572d9d1df160f0c1eecd2bd2ac9f0506c87aa79d79a` | 核验后复用 |
| `tianquan-shoubing-web` | `sha256:adfe4a5b31955d188acf4590fd9f4a440b2bc7248478931690b753a2f7cb51af` | 核验后复用 |

## 实施审计

17 项 Manual Checks 均已逐项审，16 项适用并通过，领域模型转换项 N/A。10 条 literal rules 已按各源码单元适用性执行，未发现违规。检查证据包括源码范围、隔离正反例、正式制品、受保护参数范围及实际 admission 前后投影。[逐项 Manual Checks](../../../docs/egon/plans/2026-12-03-11-30-legacy-permission-snapshot-fix.md#125-blocking-manual-check) · [各单元验证收据](isolated-validation.md)

公开预检回执 SHA-256 `f72f94ba74447acec1bf8c120b6c7e398caf13c45ec57e25b15a79d0df0e66ec`。
