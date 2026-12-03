# Phase 4B-Fix 交付审计

**运行 Spec 审计待下一次 Phase 4B-2。** 本轮有源码、隔离测试、制品和候选 API 准入等层次的证据。双租户 T01–T09、真实浏览器、在线 TLS／OAuth 路径、最窄 socket peer CIDR 及旧七域名实际新旧并行回归需在新维护窗完成。

| 验证边界 | 证据 |
| --- | --- |
| 守柄 | 隔离真实 18443 TLS 与既有服务端口回归，独立真实 PostgreSQL owner 事务测试。`mvn -Ppermission-producer clean test` 的测试报告为 888 项，871 通过、17 条按既有条件跳过、0 失败。原源码已有 77 项 API 清单和 214 字段，修复全量断言避免将原私有身份开通控制器当公开端点。全量回执日志 SHA-256 `e76b44fb07b51fab5ec92c261c718f1363b6b7b892b9f2a5019efc0d4b0b68f7`。 |
| 守柄最终 Admin POM | 最终 `fb5a397b71b214c89c5722457aad06395eaf22f2` clean producer 共 888 项，871 通过、17 既有条件跳过、0 失败或错误。404 节点依赖树仅根 Admin 变更，20 个 first-party 与 2 个工具 JAR 沿用原摘要，日志 SHA-256 `333a6372cfd1500fa71dbbaab66ff8e5c3246463dd2402adb40872191569780f`。 |
| 剑身 | 936 项中 931 通过，5 条按既有条件跳过，0 失败。最终 22/22 定向含授权 HTTP、服务事务、旧 Connector 回归、真实 TLS、隔离原生 PostgreSQL 18.3。独立复核完整模板策略 SHA、固定 authority、SKIP 角色表无写和授权审计事务。全量日志 SHA-256 `30d11eef3cdb391b03559f33a1da0d107afd39b618030c4df188d4ee178412d0`，定向日志 SHA-256 `da4e03388cc9ddaa13cdf31342b0a42c74bbe58360d374257ba3944f5f80bdf6`。 |
| 剑身最终 producer 与依赖 | 最终 `1a15da1f5ef3cee7a8055df18e9c01af7e544929` 的 clean producer 全量 623/623，0 跳过、0 失败或错误，另做 25/25 定向覆盖。独立原始基线在同一 profile 重现两项既存覆盖问题，修正原生 SERVICE-only 回执分类和既有 owner 的缺失 label。独审复核同样的 122 API／707 FIELD／51 definitions 键集合与权限定义，全量证据 SHA-256 `fb03b88a42a32b11f7d2f43cf7624a719a5712c8adf7d481cd9bb081f1fe3747`，清单差值 SHA-256 `3ba10731c6150e934874dbafb49d18e91eefbadcdb809a934bc65c8aa5ad6fd3`。有效依赖管理 2299 项、直接 37 项、详细依赖树 1413 行仅叶 Admin 版本发布坐标改变。 |
| 源码边界复核 | 独立源码复核关注两个 owner 既有 OAuth 保留及真实 Connector 标记、固定 Origin、完整模板策略摘要、SKIP 无角色表写、授权审计事务、WAITING_CATALOG 挂起及同工单续跑。原租户业务流量仍须在新维护窗对证。 |
| 天枢 T08 独审与隔离 | 新 revision 只为当前 enabled 的 scoped CREATE 形成原工单续跑，覆盖 `test1` 禁用而 `test2` 继续及原身份不改。最终定向 35/35，包括 19 publication、10 provisioning、4 真实回环 HTTPS、2 原生 PostgreSQL，日志 SHA-256 `67ea3b49ab089a16806686872ba3d273d395e7bc8d25a83273847cf313feabe0`。原生双租户闸门＋Outbox 回滚 12/12 在本机 PostgreSQL 18.3／pgvector 0.8.1 行为测试通过。 |
| 天枢最终 Admin POM | 最终 `ac89ae4e0f9630d9fff00ac981773d307b004ff0` 独立 `-Ppermission-producer clean test` 33/33。426 个依赖节点除 Admin 版本一致，22 个 first-party 与 2 个 APAC 工具复用原 JAR 摘要。有效依赖比对 SHA-256 `6b7a78138283d5b83e61e9976c8a3c091030efb32a42d8157d627b7b7191b638`。 |
| 天枢 FULL 构建输入 | 原 CLI 拒绝旧 Nexus Starter 片段与新 Admin 的 artifact provenance 混合。最终 `a82ce03e2340b405479581f81344e550a956d4bd` 相对已验证 Admin 源码仅增加 Starter POM 的构建参数，默认仍为 parent version 0.0.1。显式取值 0.0.2 的同源编译与运行期原 Nexus Starter 有 324 个 payload 文件逐字节相同，其中 320 个 class，两个 PARTIAL 的非 artifact 语义完全一致。真实 FULL 编译目录输入 SHA-256 `233907c4923ca279708c03365d656d896d891439d669a3c0afeac30c559724e0`，执行 JAR 内旧 Starter SHA-256 `1280f79d1605f24d79782b84b21bbb46a67bcf50d8321b9da8e2d99492733a86`。双态 effective 验证 SHA-256 `fd3b12f3679e5c9444e6b052eccc3195a11878cf776b10b3da46e642bdeab58b`，双来源见证 SHA-256 `9448d2e2e8132aa4ef7e83242b05b0bb8fcbcbc4fc08cd9d59168d57591be109`。 |
| 天枢默认全量基线 | 终版 T08 单边修正前，全量 starter 255/255；Admin 1258 项有 1208 通过、5 个失败、1 个错误及 44 个条件跳过。独立原始基线以同依赖检查 17 项，5 失败／1 错误的逐方法与归一诊断一致。涉及 Lifecycle 技术 scope／system tenant 与 ownerTenantId 测试夹具、List/SI SQL shape，既有 List DAO 直接调用／非 Egon mapper、跨仓 RPC 凭证模板和 MCP tenant 属性，以及既有 ListScope 声明 SHA 差异。此次范围的定向与隔离结果另列，不将默认全量称为通过。 |
| 平台候选 | `c1709de`（tree `ebcb8cbc13196be7c37dc79636caf7cca30bb06d`）归档与本次精确文件之上运行，7 项离线渲染和预检构造测试通过。另以已封存原生 Admin API 编译有限 owner 工具，无连接文件的 10 项命令用例通过，包括 scope 扩张、额外 edge、CAS、顺序和窗口拒绝。并行的平台整理通过其独立提交保留。 |
| 最终平台父提交等价复核 | 在外部整理提交 `dea585dd58d73f6a26510cf6ab0c2df21637201d` 的干净归档上叠加本轮八个精确文件，七项离线测试通过。用实制品保护参数及实际预检前快照复现全部 17 份渲染文件和 66 个请求，其字节、顺序及规范 JSON 摘要逐项等同于 `c1709de` 的服务端预检；本轮等价核对没有额外 API 请求。 [最终父提交等价回执](final-parent-equivalence.json) |
| 真实目标 API server dry-run | 11 个 existing Deployment 严格 replace 预检通过，52 个拟新建对象中 46 通过，余 6 个玉衡 publisher 对象因精确 Namespace 暂未建而条件延期。Gateway 正 CAS 通过，错误 UID 与错误 resourceVersion 两个负例均拒绝。VAP 与 Binding 获 API 结构准入，实际生效后的 CEL 否定请求留 B2 演练。无 admission warnings，4 个 App 前后无正在执行的操作。 [服务端机器回执](dry-run.json) |
| 保持测试环境 | 本轮只读检查确认 25 Deployment、25 Service、8 Route 中原 Gateway 七 Route、17/17 HPA 冻结、4/4 App 自动同步暂停、Gateway 仅原七 listener。候选 Namespace 仍缺失。B2 只在已批准创建该 Namespace 之后、部署受影响六对象之前补跑其 server dry-run。 |

三个新 Admin 均完成 0.0.2 的 POM、主 JAR、exec classifier 发布，18 个 Nexus hosted／group 文件逐字节 SHA-256 相同。三个 OCI 镜像各自验证原始 manifest、config、全部六层、实际运行 JAR 与嵌入 FULL，最后独立读回时间 `2026-12-03T06:45:58Z`。七个旧镜像逐 OCI manifest、config 与 23 个唯一层完整读回。 [十镜和 Maven 摘要](artifacts.json) [复用摘要](reused-images.json)

本轮候选调用路径与运行参数边界见 [候选说明](../../../candidates/pve-test/tenant-ingress-phase4b-fix/README.md)。正式读回完成后已移除四份工作区外 0600 临时发布凭据副本，关闭本次 SSH／HTTPS 中继，受管凭据源保持原状态。Git 内容只含脱敏证据与占位参数。

后续动作按 [新维护窗放行单](b2-confirmation.md) 和 [执行步骤](b2-runbook.md)。启用 skip 的测试环境应拒绝无历史回执的新 V1 CREATE，历史已提交 V1 replay 与 ADOPT 保持。每个新 revision 按实际 enabled 的受控 CREATE 条目重新 gate。落实完整运行验收前保持旧入口并行，Argo 自动同步与 HPA 继续冻结。
