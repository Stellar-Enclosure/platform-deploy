# Phase 4B-Fix 执行计划

| Field | Value |
| --- | --- |
| Document | 2026-12-03-01-15-tenant-ingress-phase4b-fix.md |
| Template Version | 6 |
| Status | In Progress |
| Created | 2026-12-03 01:15 America/Puerto_Rico |
| Updated | 2026-12-03 01:15 America/Puerto_Rico |
| Owner | 用户 |
| Repository | platform-deploy、tianquan-shoubing-service、tianquan-jianshen-service、tianshu-service |
| Scope | 实现、隔离验证、三 Admin 内部封存和 B2 预检 |
| Source Requirement | 用户本轮批准闭合方案、四项验收边界和实施授权 |
| Baseline Revision | platform-deploy 15b59c9b448dd6c84caed63ad422bcb81232c98b；守柄 feb2f872f58d8091aec39ba56dab70830c711473；剑身 9004ac764a659a0ed7d02bf71ae118cfe495fe51；天枢 8f53b229b4dbb3412740bd82ae84369025bd384b |
| Implements Spec | [已批准闭合方案](../../operations/tenant-ingress-phase4b-fix-proposal.md) |
| Spec Status | Accepted |
| Spec Revision | 用户批准快照与状态摘要 SHA-256 3050f3bef47dd6b98fcf61db7256dc11d319ecf1a0b2958c5cd98a5b01f23cf9 |
| Effective Specs | [闭合方案](../../operations/tenant-ingress-phase4b-fix-proposal.md), [Phase 0 冻结契约](../spec/2026-12-02-tenant-ingress-phase0/contract.md), [Phase 4A 控制协议](../spec/2026-12-02-tenant-ingress-phase4a/contract.md), [Phase 4B-1.5 拓扑修订](../spec/2026-12-03-tenant-ingress-phase4b15/contract.md) |
| Depends On Plans | [B1.5](2026-12-03-01-34-tenant-ingress-phase4b15.md) |
| Supersedes | None |
| Superseded By | None |
| Related Plans | None |

## 1. Summary

四步完成合同锁定、三个隔离后端子单元、三镜像封存与候选预检。本轮实施授权来自用户本轮消息。下一轮 B2 开窗仍由用户签收。写集群接口仅限用户批准的 Server Dry-Run。

## 2. Target Spec and Effective Design

主合同为已批准闭合方案。Phase 0 的公开 Host/Header、旧域名与服务身份和 T01–T09 仍适用。Phase 4A 的 publisher、authority、18129 和租约仍适用。B1.5 的 stable、冻结 HPA 和无历史迁移 Hook 推广仍适用。本轮覆盖默认角色、受控目录等待、18443、容量、验收样本及新备份闸门。历史 B2 的停步证据保留其发生时的事实。

## 3. Effective Requirements and Acceptance

以下 PLAN-REQ 为用户已批准条目的追踪别名。

| Requirement | Source Spec section | Effective statement | Observable acceptance | Implementation impact |
| --- | --- | --- | --- | --- |
| PLAN-REQ-001 | 方案 §1、批准项1 | 显式应用默认角色策略 | 两应用无角色写，天枢／玉衡各一精确权限，回执绑定策略且可重放，所有原禁用前缀保持 | 剑身及天枢 |
| PLAN-REQ-002 | 方案 §2、批准项2 | 同 CREATE 等待目录并受控继续 | CLIENTS 后 PUBLISHING，分别继续两个 code，复用账本、Outbox 与旧 retry 边界 | 天枢 |
| PLAN-REQ-003 | 方案 §3、批准项3 | 18443 JVM 入口与最小接线 | 真实 TLS、精确 owner 规则，旧连接器不通 owner，原 OAuth 保留 | 守柄、剑身、平台 |
| PLAN-REQ-004 | 用户实施项2 | 仅封存三个 Admin | 远端 SHA、FULL、JAR、OCI、层回读，逐项查七旧 digest | 内部制品交付 |
| PLAN-REQ-005 | 方案 §2–4、实施项3 | 四 scope 六资格及参数、grant、位置、服务端预检 | 参数和渲染负例，现场对象 dry-run 前后相等，记录下一窗依赖 | 平台 |
| PLAN-REQ-006 | 批准项4、实施边界 | 仅预检且更新 B2 备份闸门与样本 | 无线上 DB／持久 Kube 写入，下一窗独立 SHA 读回门槛和 T04／T08 生命周期 | 维护窗签收 |

## 4. Implementation Strategy and Dependency Order

### 4.1 Ordered strategy

先锁定内部合同和仓库基线。后端三个子单元各自测试和提交。封存消费各自已验证提交，平台读取真实 digest。既有集群外 Maven／crane 路线可完成构建，无需 Kubernetes Runner。

### 4.2 Test-first strategy

各连接器先建立 TLS 与旧监听隔离测试。剑身先测试显式 skip、策略摘要和空模板保护。天枢先测试无授权副作用的暂停及每 code 的继续。平台先验证在 B1.5 基线缺少新连接器与 placement 的断言。

### 4.3 Sequential and parallel boundaries

| Step | Depends on | May run in parallel with | Must not overlap with | Reason |
| --- | --- | --- | --- | --- |
| 1 | 批准合同 | 仓库基线只读 | 行为合入 | 明确边界 |
| 2 | 1 | 三仓独立子单元 | 同仓写入及已运行依赖 | 共同合同无新 Maven 边 |
| 3 | 2 对应已验证提交 | 集群外各镜像封存及本地平台准备 | 线上部署 Job | 制品先核验 |
| 4 | 3 完整 digest | 只读 Guard | 现场写及同步 | 签收使用精确制品 |

### 4.4 Commit boundaries

Step 2 每后端仓一个路径限定提交。Step 1、3、4 各自保存可审阅平台文件，保留其它未跟踪目录。

### 4.5 Spec Simplicity and Implementation-necessity Audit

| Spec element | Spec necessity verdict/section | Current repository evidence | Direct/reuse alternative | Interaction/implementation cost | Plan decision |
| --- | --- | --- | --- | --- | --- |
| 默认角色跳过与 v2 回执 | §1 批准 | 显式四应用模板与精确 codec | 沿用审计 JSON 和事务 | 两 Admin 私有合同 | Implement |
| 受控等待与继续 | §2 批准 | 天枢连续 reconcile、原 step 和 Outbox | 复用原 retry 权限和幂等锁 | 一个持久步骤和每 code 一个事件 | Implement |
| 18443 | §3 批准 | 两 Admin 原 Tomcat 接入与 PEM bundle | 复用 Boot 附加 Connector 和原认证 | 两私有 Services 与细粒度端口策略 | Implement |
| 目录与候选 | §2–4 批准 | 原 B0/META 和 B1.5 renderer | 装载已有能力与精确租户配置 | 四 scope 六资格、新窗真实 ID | Implement |

### 4.6 Change-unit Dependency Matrix

| Change unit | Requirements | Proof/RED point | Compile/runtime prerequisites | Produces | Consumers/unblocks | Owning Step |
| --- | --- | --- | --- | --- | --- | --- |
| 合同冻结 | PLAN-REQ-001, PLAN-REQ-002, PLAN-REQ-003, PLAN-REQ-006 | 既有用户批准 | 当前 Git 状态 | 内部字段与拆分 | 后端 | 1 |
| 三 Admin | PLAN-REQ-001, PLAN-REQ-002, PLAN-REQ-003 | TLS、skip、gate 三类 RED | Step 1 | 三提交和测试 | 制品封存 | 2 |
| 正式制品 | PLAN-REQ-004 | 版本/层摘要匹配 | Step 2 | 三新与七旧读回 | 候选 | 3 |
| 候选及预检 | PLAN-REQ-005, PLAN-REQ-006 | 配置、网络、placement 反例 | Step 3 | 候选及证据 | 新 B2 | 4 |

### 4.7 Java, Spring, and Egon-COLA Implementation Standards

| Concern | Current repository evidence | Effective Spec decision | Planned implementation consequence | Owning Steps/checks |
| --- | --- | --- | --- | --- |
| Architecture | Admin 现有 config/security、应用、repository | 保留分层 | 连接器留 config，gate 留现有事务 | Step 2 MC-ARCH-001 |
| Models and validation | 不可变 receipt VO、Jackson strict codec | 原命令边界表达精确版本 | 保留单入口校验及历史重放 | Step 2 MC-VALID-001 |
| Injection and audit | 具名 Bean、显式注入、原审计 | 原认证及日志安全 | 缺配置 fail-closed，保持受限输出 | Step 2 MC-BEAN-001 |
| Time and CQE | 原 java.time Clock、CAS、Outbox | gate 审批到期独立于技术投递 | gate 步骤收据同事务 enqueue | Step 2 MC-TIME-001 |

| Need | Candidates inspected | Exact evidence | Fit/gap | Decision | Added dependency/custom code | Owning Step/check |
| --- | --- | --- | --- | --- | --- | --- |
| TLS | Boot/Tomcat SslBundle | SslConnectorCustomizer 已在当前 Boot | 挂接 TLS 可重用，缺 owner 精确分流 | 保留现有 Admin 内部附加连接器 | 无依赖 | Step 2 MC-REUSE-001 |
| 业务事件与审计 | 天枢 step/resume、剑身 receipt/audit | 原事务与 TransactionalOutbox | 持久及发布已具备 | 加 gate/receipt 语义 | 无共享依赖及 DDL | Step 2 MC-DEP-001 |
| 候选组装 | B1.5 renderer | 两阶段受保护参数、无 hook 发布 | 重用原对象路径与 render 基线 | 独立 Fix 生成配置 | 无依赖 | Step 4 MC-REUSE-001 |

### 4.8 User-mandated Java Rule Implementation Matrix

| Literal rule | Spec source | Repository evidence | Exact files and order | Implementation obligations | Validation gate | Steps | Status/blocker |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Rule 1 | 方案 §1–3 | 既有 Admin 层及机制 | §7 Step 2 | 语义 VO/DTO/Event 类型保持已有位置 | 编译和导出类型审查 | Step 2 | PASS |
| Rule 2 | 方案 §1–3 | 既有 Admin 层及机制 | §7 Step 2 | Jakarta 与现有严格 codec 独占边界；拒绝未归一化输入 | 权限模板／输入反例 | Step 2 | PASS |
| Rule 3 | 方案 §1–3 | 既有 Admin 层及机制 | §7 Step 2 | 现有不可变回执、事件维持 record，持久对象沿用原类型 | 回执往返及无领域对象扩散 | Step 2 | PASS |
| Rule 4 | 方案 §1–3 | 既有 Admin 层及机制 | §7 Step 2 | 具名 Bean、显式 Autowired、实际 Qualifier；不输出 bearer | 隔离 Spring wiring 及日志检查 | Step 2 | PASS |
| Rule 5 | 方案 §1–3 | 既有 Admin 层及机制 | §7 Step 2 | 现有 JDK/Boot/Tomcat/Jackson，不借新依赖 | 有效 POM 及 import 审查 | Step 2 | PASS |
| Rule 6 | 方案 §1–3 | 既有 Admin 层及机制 | §7 Step 2 | 稳定授权结果与 JSON Schema，拒 ordinal | 固定向量和原回执兼容 | Step 2 | PASS |
| Rule 7 | 方案 §1–3 | 既有 Admin 层及机制 | §7 Step 2 | 对称保护配置，默认关闭，新增参数完整进渲染 | Binder 及候选断言 | Step 2 | PASS |
| Rule 9 | 方案 §1–3 | 既有 Admin 层及机制 | §7 Step 2 | 现有协调器保留业务读、写边界与原 Outbox | 双 code 与旧 attempt 回归 | Step 2 | PASS |
| Rule 10 | 方案 §1–3 | 既有 Admin 层及机制 | §7 Step 2 | 配置闸门截止用 Instant/Clock UTC，现有表精度不改 | 固定 UTC 边界验证 | Step 2 | PASS |
| Rule 11 | 方案 §1–3 | 既有 Admin 层及机制 | §7 Step 2 | 保留原架构、MP、不可变 DDL 与原 Outbox | 实际事务和精确 diff | Step 2 | PASS |

### 4.9 Time semantics and conversion contract

Time contract: Required

| Time ID | Fields/symbols | Semantics | Java/runtime type | Storage policy | Wire policy | Business zone source | Display zone source | Boundary / DST rules | Precision / Clock | Compatibility | Verification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TIME-001 | catalog-gate-expires-at / Clock | Occurred instant | Instant | UTC instant | UTC Z | UTC | 维护窗当地时区与 UTC 同时列明 | 缺失或达到截止时不能授权继续 | UTC 秒，注入 Clock | 旧任务与 DDL 时间不变 | Step 2 TEST-002 限时继续边界 |

## 5. Change File Tree

Step 2 路径以工作区根解析，其余以 platform-deploy 解析。后续真实运行参数、源码构建凭据与渲染含主体产物仅进入工作区外 0700/0600 承载。公开审计只包括摘要与无主体的非敏感值。
- Step 1 MODIFY `docs/operations/tenant-ingress-phase4b-fix-proposal.md` — 批准摘要。
- Step 1 CREATE `docs/egon/plans/2026-12-03-01-15-tenant-ingress-phase4b-fix.md` — 精确执行范围。
- Step 2 CREATE `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/test/java/top/egon/cola/platform/tianquan/shoubing/admin/support/security/ShoubingOwnerTlsConnectorConfigurationTest.java` — 守柄入口测试
- Step 2 CREATE `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/java/top/egon/cola/platform/tianquan/shoubing/admin/support/security/ShoubingOwnerTlsConnectorConfiguration.java` — 守柄 TLS connector
- Step 2 MODIFY `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/java/top/egon/cola/platform/tianquan/shoubing/admin/oauth/controller/filter/OAuthAuthorityAuthenticationFilter.java` — 守柄 OAuth 保护
- Step 2 MODIFY `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/AuthorizationProvisionServiceTest.java` — 剑身角色事务测试
- Step 2 MODIFY `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/domain/AuthorizationProvisionProperties.java` — 默认角色策略
- Step 2 MODIFY `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/domain/AuthorizationProvisionCommandDTO.java` — 内网命令版本
- Step 2 MODIFY `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/domain/AuthorizationProvisionReceiptVO.java` — 逐应用回执
- Step 2 MODIFY `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/repository/AuthorizationProvisionRepository.java` — 审计 JSON 存取
- Step 2 MODIFY `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/service/AuthorizationProvisionService.java` — 授权事务与原值重放
- Step 2 MODIFY `tianshu-service/stellar-enclosure-tianshu-admin/src/test/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressProvisioningServiceTest.java` — 天枢持续等待测试
- Step 2 MODIFY `tianshu-service/stellar-enclosure-tianshu-admin/src/test/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressPublicationServiceTest.java` — 天枢继续命令测试
- Step 2 MODIFY `tianshu-service/stellar-enclosure-tianshu-admin/src/test/java/top/egon/cola/component/tianshu/admin/service/ingress/HttpDdcTenantIngressProvisioningClientTest.java` — 天枢授权合同测试
- Step 2 MODIFY `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressOwnerReceiptCodec.java` — 天枢回执解析
- Step 2 MODIFY `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/HttpDdcTenantIngressProvisioningClient.java` — 天枢授权调用
- Step 2 MODIFY `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/config/DdcTenantIngressProvisioningProperties.java` — 闸门配置
- Step 2 MODIFY `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/model/event/DdcTenantIngressChangedEvent.java` — 确定性续跑身份
- Step 2 MODIFY `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressProvisioningService.java` — 持久 gate
- Step 2 MODIFY `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressTaskProjection.java` — 任务等待可观察
- Step 2 MODIFY `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressPublicationService.java` — 受权 retry 续跑
- Step 2 MODIFY `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/java/top/egon/cola/platform/tianquan/shoubing/admin/oauth/controller/TenantIngressIdentityProvisionController.java` — 沿既有私有原生控制器标记 OpenAPI Hidden，监测权限契约无公开泄漏。
- Step 2 MODIFY `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/test/java/top/egon/cola/platform/tianquan/shoubing/admin/oauth/controller/TenantIngressIdentityProvisionHttpTest.java` — 真实 owner 测试确认入口标记缺失被拒绝，保持既有鉴权条件。
- Step 2 MODIFY `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/test/java/top/egon/cola/platform/tianquan/shoubing/admin/permission/PermissionProducerCoverageTest.java` — 补既有私有原生控制器精确覆盖，将旧 71 断言对齐干净基线 77 API，39 管理入口与 214 字段不变。
- Step 2 MODIFY `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/resources/application.yml` — 18443 独立连接器在各 profile 默认为关闭。
- Step 2 MODIFY `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/resources/application-local.yml` — 18443 独立连接器在各 profile 默认为关闭。
- Step 2 MODIFY `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/resources/application-oauth-migration.yml` — 18443 独立连接器在各 profile 默认为关闭。
- Step 2 CREATE `tianquan-shoubing-service/docs/egon/phase4b-fix-shoubing-verification.md` — 记录独立测试与既有基线的覆盖断言。
- Step 2 CREATE `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/config/security/AuthorizationProvisionConnectorConfiguration.java` — 18443 独立 JVM TLS connector，精确 host/path/method 且必须真实 marker。
- Step 2 CREATE `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/config/security/AuthorizationProvisionConnectorConfigurationTest.java` — 真实环回 TLS、缺标记、旧 connector 拒绝和旧健康回归。
- Step 2 MODIFY `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/controller/AuthorizationProvisionController.java` — 授权入口强制物理 connector 绑定。
- Step 2 MODIFY `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/config/security/AuthorizationProvisionSecurityConfiguration.java` — tenant 与签名 actor 原链路复用，拒绝缺真实 owner marker。
- Step 2 MODIFY `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/AuthorizationProvisionHttpTest.java` — 验证 v2 传输与旧物理入口负例。
- Step 2 MODIFY `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/PermissionIngressProvisionPostgresqlIT.java` — 验证实际 PostgreSQL 角色、逐应用回执与授权事务。
- Step 2 MODIFY `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/iam/user/repository/IdentityProfileDirectoryTest.java` — 旧测试契约按既有 5000ms／retries0 配置正名。
- Step 2 CREATE `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/controller/package-info.java` — 为已有包提供精确职责说明，保持分层结构门槛。
- Step 2 CREATE `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/domain/package-info.java` — 为已有包提供精确职责说明，保持分层结构门槛。
- Step 2 CREATE `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/repository/package-info.java` — 为已有包提供精确职责说明，保持分层结构门槛。
- Step 2 CREATE `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/service/package-info.java` — 为已有包提供精确职责说明，保持分层结构门槛。
- Step 2 MODIFY `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/resources/application.yml` — 对称声明 18443 专属 connector 默认关闭。
- Step 2 MODIFY `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/resources/application-local.yml` — 对称声明 18443 专属 connector 默认关闭。
- Step 2 MODIFY `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressProvisioningClient.java` — 保留旧三参调用，增加内部授权策略摘要传输。
- Step 2 CREATE `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressCatalogGate.java` — 共享账本等待与继续证据、摘要、attempt 栅栏和确定性协议。
- Step 2 MODIFY `tianshu-service/stellar-enclosure-tianshu-admin/src/test/java/top/egon/cola/component/tianshu/admin/persistence/DdcTenantIngressWorkflowPersistenceIT.java` — 真实 PostgreSQL 验证同工单 gate、Outbox 原子性与 ADOPT 隔离。
- Step 2 MODIFY `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/architecture/PermissionProducerCoverageTest.java` — 对既有 SERVICE-only owner 精确核对路径、方法、INTERNAL、scope、122 个 API 键及 707 USER 字段，native 回执不进入 USER 字段遍历。
- Step 3 GENERATED `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/artifacts.json` — 正式制品回读
- Step 3 GENERATED `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/reused-images.json` — 独立用只读 Harbor pull 身份读回七 OCI manifest、config 与所有 23 个唯一 payload layer SHA。
- Step 3 MODIFY `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/pom.xml` — 只推进 Admin leaf 至新不可变 0.0.2，既有消费依赖坐标固定不变。
- Step 3 MODIFY `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/pom.xml` — 只推进 Admin leaf 至新不可变 0.0.2，既有消费依赖坐标固定不变。
- Step 3 MODIFY `tianshu-service/stellar-enclosure-tianshu-admin/pom.xml` — 只推进 Admin leaf 至新不可变 0.0.2，既有消费依赖坐标固定不变。
- Step 3 MODIFY `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/controller/AuthorizationProvisionController.java` — 补既有 owner Operation 的缺失消息标签。
- Step 3 MODIFY `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/architecture/PermissionProducerCoverageTest.java` — 将现有唯一路径的 SERVICE-only native 回执保持在原生检查范围，精确校验 122 API 与 707 USER FIELD。
- Step 3 MODIFY `tianshu-service/stellar-enclosure-tianshu-starter/pom.xml` — 将 APAC 的 producerArtifactVersion 变为默认沿用 parent version 的构建参数，仅在 Admin FULL 聚合时本地编译 Starter 权限成员。运行 JAR 与 Nexus GAV 均沿原封存。
- Step 4 CREATE `candidates/pve-test/tenant-ingress-phase4b-fix/test_render.py` — 渲染负例
- Step 4 CREATE `candidates/pve-test/tenant-ingress-phase4b-fix/parameters.template.json` — 受保护参数结构
- Step 4 CREATE `candidates/pve-test/tenant-ingress-phase4b-fix/render.py` — Fix 候选渲染
- Step 4 CREATE `candidates/pve-test/tenant-ingress-phase4b-fix/README.md` — 执行与保护边界
- Step 4 CREATE `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/owner-grant-plan.md` — 三条 owner scope 授权计划
- Step 4 GENERATED `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/dry-run.json` — 服务端证据
- Step 4 GENERATED `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/final-parent-equivalence.json` — 最终平台父提交与真实预检的离线等价回执。
- Step 4 CREATE `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/b2-confirmation.md` — 下一窗一次签收
- Step 4 CREATE `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/final-audit.md` — 最终证据与局限
- Step 4 CREATE `candidates/pve-test/tenant-ingress-phase4b-fix/preview.py` — 仅从干净树和保护结构输入执行目标 API 的预检及前后读回。
- Step 4 CREATE `candidates/pve-test/tenant-ingress-phase4b-fix/OwnerScopeCommand.java` — 两原 client 三原 grant 的有限单行原生 CAS，保护回执锁定歧义重试。
- Step 4 CREATE `candidates/pve-test/tenant-ingress-phase4b-fix/owner-command.template.json` — 列真实受保护命令的精确批准结构，只含不可执行占位。
- Step 4 CREATE `candidates/pve-test/tenant-ingress-phase4b-fix/test_owner_plan.py` — 无连接文件验证精确矩阵、scope 拒绝、期限、版本及前序记录校验。
- Step 4 CREATE `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/b2-runbook.md` — 按本次授权整理新窗口步骤及读回备份闸门。

## 6. Prerequisites, Constraints, and Plan Clarifications

授权版本和不可变历史不改。候选在独立目录生成，不成为现有 App source。平台只使用明确 context、API、CA 和 kube-system UID，保护输入只走 owner 文件。禁止修改 HPA、Argo、Namespaces、Route、Secret 或线上 DB。沿用已批准镜像基线及同域 Nexus／Harbor。守柄、剑身采用对称的 tenant-ingress-owner-connector 配置、明确 Service Host 和具名 PEM，天枢仅保存激活读回后的实际策略摘要，初次 gate 不依赖该 SHA，继续时把完整策略摘要冻结进 gate 和 continuation。跨仓固定向量 b7a9fb1978b0e44ff424a879c69cfb596dc726b41b54259532bcb0d0f800eadd 只用于测试。

后端小范围路径澄清按执行回执记录：守柄现 18128 连接器与其基线测试保持，新增 OwnerTls 真 TLS 测试并在 TenantIngressIdentityProvisionHttpTest 校验缺少物理标记拒绝。三个现有 Spring profile 声明同一默认关闭键。天枢内网 ProvisioningClient 增受控 v2 重载，DdcTenantIngressCatalogGate 共用 gate 摘要／回执／attempt fence，现 DdcTenantIngressWorkflowPersistenceIT 做物理 PG gate＋Outbox 回滚。后端私有隔离 PG 18.3/pgvector 0.8.1 仅实证行为，不宣称现场集群精确级兼容。Tian 物理测试命令使用本机随机独立数据库的显式连接参数与 TIANSHU_TENANT_INGRESS_WORKFLOW_PG_TEST=true 执行 mvn -B -o -pl stellar-enclosure-tianshu-admin -am -Dtest=DdcTenantIngressWorkflowPersistenceIT -Dsurefire.failIfNoSpecifiedTests=false test，失败就保留原测试证明边界。

剑身新建独立 AuthorizationProvisionConnectorConfiguration 及实 TLS 测试，原 18128 类只做回归。守柄私有 owner 补 OpenAPI Hidden 及原生权限库存覆盖，剑身四包 package-info 与旧纯测试超时断言是原全套验证的最小对齐。新 owner 授权逐行走原框架事务，原生 grant 的 REQUIRES_NEW 不合并成外层五步事务。真实预检从干净 c1709de 归档和本次精确路径生成。随后在独立平台整理提交 dea585dd58d73f6a26510cf6ab0c2df21637201d 的归档上，以相同八个文件、实制品参数、实际前快照重跑离线测试并逐项比对。17 个输出文件字节及 66 个规范请求的顺序、身份与内容摘要完全相等。最终提交以 dea585 为父，等价校验无需重复服务器请求。

Admin Maven 版本仅三 leaf POM 升至 0.0.2。受控 Nexus reader 已确认三组 hosted/group POM、标准 JAR 和 exec classifier 共 18 个现有位置均为 HTTP 404，已知 starter 对照为 HTTP 200。Jianshen contract/processor/manifest CLI 固定原 0.0.1，守柄 Admin 的 core 用局部 dependencyManagement 固定 0.0.1，剑身 Admin 的 core/contract/processor 用局部 dependencyManagement 固定旧 0.0.1，避免 child project.version 插值抬升共享坐标。FULL 的 Admin 版本保留 Maven project.version。GitLab 用 push option ci.skip，构建在既有集群外工具链进行。三个已验证 candidate 同时通过才开始正式 Maven 部署，以每个同一次构建的 POM、主 JAR、exec JAR 读回锁定 OCI 的源 JAR，不重新构建。

Step 2 已验证源码提交为守柄 `0a75e52e030293f7721c6d656de02dbb7730c389`、剑身 `c2017d3678d02f18b42049cde234afc98dd6e4b3`、天枢 `049dc34ea1dfabdd01d9f64e3e3e2442d3d4f723`。独审的 T08 单边启用续跑问题已修复，回执例证明仅 enabled scoped CREATE 生成 continuation。Step 3 的正式封存源码为守柄 `fb5a397b71b214c89c5722457aad06395eaf22f2`、剑身 `1a15da1f5ef3cee7a8055df18e9c01af7e544929`、天枢 `a82ce03e2340b405479581f81344e550a956d4bd`。独立复核确认剑身最后两文件只补现有标签和所限原生 SERVICE 回执测试，122 API／707 USER FIELD 与所有原权限保护保持。

## 7. Ordered File-by-file Implementation Steps

### Step 1 — Lock the approved implementation contract

- Requirements: PLAN-REQ-001, PLAN-REQ-002, PLAN-REQ-003, PLAN-REQ-006
- Dependencies: 用户本轮明示批准
- Baseline state: 旧方案待拍板状态
- Observable outcome: 授权与每仓基线明确
- End state: 方案与 Plan 状态一致
- Test-first gate: Not applicable. 已批准文档追踪
- Manual Checks: MC-ARCH-001, MC-REUSE-001, MC-DEP-001, MC-VALID-001, MC-SCOPE-001, MC-TEST-001, MC-BLOCKER-001
- Literal Rules: Rule 11
- Ordered files:

#### File 1 — `MODIFY docs/operations/tenant-ingress-phase4b-fix-proposal.md`

- Purpose: 批准摘要
- Symbols: tenant-ingress-phase4b-fix-proposal
- Repository evidence: tenant-ingress-phase4b-fix-proposal.md 及 §4.5 对应基线链路。
- Dependencies and consumers: 现有保护参数、批准范围、后续阶段操作者。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 保留原应用架构及持久边界。
- Required change: 补批准状态、原始 SHA 与计划链接。
- Verification contribution: 按 Step 1 验证与 §8 关联。
- After this file: 批准摘要 所需证据或受控能力具备。

#### File 2 — `CREATE docs/egon/plans/2026-12-03-01-15-tenant-ingress-phase4b-fix.md`

- Purpose: 精确执行范围
- Symbols: 2026-12-02-21-15-tenant-ingress-phase4b-fix
- Repository evidence: 2026-12-03-01-15-tenant-ingress-phase4b-fix.md 及 §4.5 对应基线链路。
- Dependencies and consumers: 现有保护参数、批准范围、后续阶段操作者。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 保留原应用架构及持久边界。
- Required change: 保存四仓 baseline、合同、验证与停步边界。
- Verification contribution: 按 Step 1 验证与 §8 关联。
- After this file: 精确执行范围 所需证据或受控能力具备。

- Validation working directory: platform-deploy
- Verification command: python3 ../.agents/skills/stellar-enclosure-coding-writing-plan/scripts/validate_plan.py docs/egon/plans/2026-12-03-01-15-tenant-ingress-phase4b-fix.md --strict
- Expected result: strict 与链接检查通过
- Failure returns to: 该责任文件、精确配置或未具备的证据
- Completion criteria: 方案与 Plan 状态一致
- Rollback: 仅撤回本任务路径限定提交，对外恢复仍由下轮签收
- Commit paths: `docs/operations/tenant-ingress-phase4b-fix-proposal.md`, `docs/egon/plans/2026-12-03-01-15-tenant-ingress-phase4b-fix.md`
- Commit: docs(tenant-ingress): record approved fix execution plan

### Step 2 — Implement and verify three independent Admin slices

- Requirements: PLAN-REQ-001, PLAN-REQ-002, PLAN-REQ-003
- Dependencies: Step 1 及跨仓合同向量
- Baseline state: 既有连续 CREATE 和旧入口
- Observable outcome: 三仓隔离真实验证
- End state: 三个各自提交
- Test-first gate: Required. 各子单元先行行为 RED
- Manual Checks: MC-ARCH-001, MC-REUSE-001, MC-DEP-001, MC-VALID-001, MC-SCOPE-001, MC-TEST-001, MC-BLOCKER-001, MC-NAME-001, MC-MODEL-001, MC-LOG-001, MC-BEAN-001, MC-UTIL-001, MC-JSON-001, MC-TIME-001, MC-CONFIG-001, MC-PATTERN-001
- Literal Rules: Rule 1, Rule 2, Rule 3, Rule 4, Rule 5, Rule 6, Rule 7, Rule 9, Rule 10, Rule 11
- Ordered files:

#### File 1 — `CREATE tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/test/java/top/egon/cola/platform/tianquan/shoubing/admin/support/security/ShoubingOwnerTlsConnectorConfigurationTest.java`

- Purpose: 守柄入口测试
- Symbols: ShoubingOwnerTlsConnectorConfigurationTest
- Repository evidence: ShoubingOwnerTlsConnectorConfigurationTest.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: TLS 真实连接、原 Host、精确 POST 与旧 connector 负例。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 守柄入口测试 所需证据或受控能力具备。

#### File 2 — `CREATE tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/java/top/egon/cola/platform/tianquan/shoubing/admin/support/security/ShoubingOwnerTlsConnectorConfiguration.java`

- Purpose: 守柄 TLS connector
- Symbols: ShoubingOwnerTlsConnectorConfiguration
- Repository evidence: ShoubingOwnerTlsConnectorConfiguration.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: 现有独立 Tomcat SSL bundle 作为 18443 入口，限三个 owner 动作，legacy 入口无可信标记。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 守柄 TLS connector 所需证据或受控能力具备。

#### File 3 — `MODIFY tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/java/top/egon/cola/platform/tianquan/shoubing/admin/oauth/controller/filter/OAuthAuthorityAuthenticationFilter.java`

- Purpose: 守柄 OAuth 保护
- Symbols: OAuthAuthorityAuthenticationFilter
- Repository evidence: OAuthAuthorityAuthenticationFilter.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: 保留原 bearer 校验，owner 调用还必须具备物理 connector 标记。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 守柄 OAuth 保护 所需证据或受控能力具备。

#### File 4 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/AuthorizationProvisionServiceTest.java`

- Purpose: 剑身角色事务测试
- Symbols: AuthorizationProvisionServiceTest
- Repository evidence: AuthorizationProvisionServiceTest.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: 两个 skip、两个最小模板、旧空模板与 SYSTEM_ 拒绝、完整摘要漂移和重放。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 剑身角色事务测试 所需证据或受控能力具备。

#### File 5 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/domain/AuthorizationProvisionProperties.java`

- Purpose: 默认角色策略
- Symbols: AuthorizationProvisionProperties
- Repository evidence: AuthorizationProvisionProperties.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: 环境内显式策略限定 Portal／剑身，可部署时经真实模板与 scope 激活回读决定完整 v2 摘要。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 默认角色策略 所需证据或受控能力具备。

#### File 6 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/domain/AuthorizationProvisionCommandDTO.java`

- Purpose: 内网命令版本
- Symbols: AuthorizationProvisionCommandDTO
- Repository evidence: AuthorizationProvisionCommandDTO.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: 保留既有形状，v2 仅加入受信完整策略摘要与原命令绑定。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 内网命令版本 所需证据或受控能力具备。

#### File 7 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/domain/AuthorizationProvisionReceiptVO.java`

- Purpose: 逐应用回执
- Symbols: AuthorizationProvisionReceiptVO
- Repository evidence: AuthorizationProvisionReceiptVO.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: 四应用逐项记录 SKIP／初始化与 ADOPT PRESERVED；旧形状重放兼容。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 逐应用回执 所需证据或受控能力具备。

#### File 8 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/repository/AuthorizationProvisionRepository.java`

- Purpose: 审计 JSON 存取
- Symbols: AuthorizationProvisionRepository
- Repository evidence: AuthorizationProvisionRepository.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: 记版本化结果和原接收者身份，保留索引及现有数据库表。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 审计 JSON 存取 所需证据或受控能力具备。

#### File 9 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/service/AuthorizationProvisionService.java`

- Purpose: 授权事务与原值重放
- Symbols: AuthorizationProvisionService
- Repository evidence: AuthorizationProvisionService.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: 两个 skip 不进入角色写，其他按有效 catalog／模板写；同键严格回读。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 授权事务与原值重放 所需证据或受控能力具备。

#### File 10 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/src/test/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressProvisioningServiceTest.java`

- Purpose: 天枢持续等待测试
- Symbols: DdcTenantIngressProvisioningServiceTest
- Repository evidence: DdcTenantIngressProvisioningServiceTest.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: 首次执行只进入 WAITING_CATALOG，许可信号前无授权。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 天枢持续等待测试 所需证据或受控能力具备。

#### File 11 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/src/test/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressPublicationServiceTest.java`

- Purpose: 天枢继续命令测试
- Symbols: DdcTenantIngressPublicationServiceTest
- Repository evidence: DdcTenantIngressPublicationServiceTest.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: 双 code 各一次继续、旧失败重试、窗口过期、事务未知回读。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 天枢继续命令测试 所需证据或受控能力具备。

#### File 12 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/src/test/java/top/egon/cola/component/tianshu/admin/service/ingress/HttpDdcTenantIngressProvisioningClientTest.java`

- Purpose: 天枢授权合同测试
- Symbols: HttpDdcTenantIngressProvisioningClientTest
- Repository evidence: HttpDdcTenantIngressProvisioningClientTest.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: 正负固定 v1/v2 回执与真实 app/profile 比对。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 天枢授权合同测试 所需证据或受控能力具备。

#### File 13 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressOwnerReceiptCodec.java`

- Purpose: 天枢回执解析
- Symbols: DdcTenantIngressOwnerReceiptCodec
- Repository evidence: DdcTenantIngressOwnerReceiptCodec.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: 严格解析完整逐应用结果、版本及摘要，保留旧身份／客户端协议。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 天枢回执解析 所需证据或受控能力具备。

#### File 14 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/HttpDdcTenantIngressProvisioningClient.java`

- Purpose: 天枢授权调用
- Symbols: HttpDdcTenantIngressProvisioningClient
- Repository evidence: HttpDdcTenantIngressProvisioningClient.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: 普通路径沿用原请求，继续事件带冻结的完整策略摘要。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 天枢授权调用 所需证据或受控能力具备。

#### File 15 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/config/DdcTenantIngressProvisioningProperties.java`

- Purpose: 闸门配置
- Symbols: DdcTenantIngressProvisioningProperties
- Repository evidence: DdcTenantIngressProvisioningProperties.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: 仅 test1/test2 白名单、明确 UTC 窗截止、激活后实际授权策略 SHA。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 闸门配置 所需证据或受控能力具备。

#### File 16 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/model/event/DdcTenantIngressChangedEvent.java`

- Purpose: 确定性续跑身份
- Symbols: DdcTenantIngressChangedEvent
- Repository evidence: DdcTenantIngressChangedEvent.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: 每工单、revision、attempt、binding code 唯一续跑键，旧事件不能越过闸门。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 确定性续跑身份 所需证据或受控能力具备。

#### File 17 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressProvisioningService.java`

- Purpose: 持久 gate
- Symbols: DdcTenantIngressProvisioningService
- Repository evidence: DdcTenantIngressProvisioningService.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: CLIENTS 后写 PENDING gate，只有同版本继续事件且 gate 已完成时调用剑身。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 持久 gate 所需证据或受控能力具备。

#### File 18 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressTaskProjection.java`

- Purpose: 任务等待可观察
- Symbols: DdcTenantIngressTaskProjection
- Repository evidence: DdcTenantIngressTaskProjection.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: 将当前未释放 CATALOG_GATE 暴露为 TENANT_INGRESS_WAITING_CATALOG 并保持 PUBLISHING。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 任务等待可观察 所需证据或受控能力具备。

#### File 19 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressPublicationService.java`

- Purpose: 受权 retry 续跑
- Symbols: DdcTenantIngressPublicationService
- Repository evidence: DdcTenantIngressPublicationService.java 及 §4.5 对应基线链路。
- Dependencies and consumers: 同仓现有入口、测试与严密合同。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 1 语义类型、Rule 2 边界验证、Rule 6 稳定 wire，Rule 11 保留原架构。
- Required change: 按原 owner 权限、当前 head/task 锁及版本继续，每 code 同事务完成及唯一 enqueue。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 受权 retry 续跑 所需证据或受控能力具备。

#### File 20 — `MODIFY tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/java/top/egon/cola/platform/tianquan/shoubing/admin/oauth/controller/TenantIngressIdentityProvisionController.java`

- Purpose: 沿既有私有原生控制器标记 OpenAPI Hidden，监测权限契约无公开泄漏。
- Symbols: TenantIngressIdentityProvisionController
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 沿既有私有原生控制器标记 OpenAPI Hidden，监测权限契约无公开泄漏。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 21 — `MODIFY tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/test/java/top/egon/cola/platform/tianquan/shoubing/admin/oauth/controller/TenantIngressIdentityProvisionHttpTest.java`

- Purpose: 真实 owner 测试确认入口标记缺失被拒绝，保持既有鉴权条件。
- Symbols: TenantIngressIdentityProvisionHttpTest
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 真实 owner 测试确认入口标记缺失被拒绝，保持既有鉴权条件。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 22 — `MODIFY tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/test/java/top/egon/cola/platform/tianquan/shoubing/admin/permission/PermissionProducerCoverageTest.java`

- Purpose: 补既有私有原生控制器精确覆盖，将旧 71 断言对齐干净基线 77 API，39 管理入口与 214 字段不变。
- Symbols: PermissionProducerCoverageTest
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 补既有私有原生控制器精确覆盖，将旧 71 断言对齐干净基线 77 API，39 管理入口与 214 字段不变。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 23 — `MODIFY tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/resources/application.yml`

- Purpose: 18443 独立连接器在各 profile 默认为关闭。
- Symbols: application
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 18443 独立连接器在各 profile 默认为关闭。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 24 — `MODIFY tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/resources/application-local.yml`

- Purpose: 18443 独立连接器在各 profile 默认为关闭。
- Symbols: application-local
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 18443 独立连接器在各 profile 默认为关闭。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 25 — `MODIFY tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/resources/application-oauth-migration.yml`

- Purpose: 18443 独立连接器在各 profile 默认为关闭。
- Symbols: application-oauth-migration
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 18443 独立连接器在各 profile 默认为关闭。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 26 — `CREATE tianquan-shoubing-service/docs/egon/phase4b-fix-shoubing-verification.md`

- Purpose: 记录独立测试与既有基线的覆盖断言。
- Symbols: phase4b-fix-shoubing-verification
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 记录独立测试与既有基线的覆盖断言。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 27 — `CREATE tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/config/security/AuthorizationProvisionConnectorConfiguration.java`

- Purpose: 18443 独立 JVM TLS connector，精确 host/path/method 且必须真实 marker。
- Symbols: AuthorizationProvisionConnectorConfiguration
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 18443 独立 JVM TLS connector，精确 host/path/method 且必须真实 marker。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 28 — `CREATE tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/config/security/AuthorizationProvisionConnectorConfigurationTest.java`

- Purpose: 真实环回 TLS、缺标记、旧 connector 拒绝和旧健康回归。
- Symbols: AuthorizationProvisionConnectorConfigurationTest
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 真实环回 TLS、缺标记、旧 connector 拒绝和旧健康回归。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 29 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/controller/AuthorizationProvisionController.java`

- Purpose: 授权入口强制物理 connector 绑定。
- Symbols: AuthorizationProvisionController
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 授权入口强制物理 connector 绑定。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 30 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/config/security/AuthorizationProvisionSecurityConfiguration.java`

- Purpose: tenant 与签名 actor 原链路复用，拒绝缺真实 owner marker。
- Symbols: AuthorizationProvisionSecurityConfiguration
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: tenant 与签名 actor 原链路复用，拒绝缺真实 owner marker。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 31 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/AuthorizationProvisionHttpTest.java`

- Purpose: 验证 v2 传输与旧物理入口负例。
- Symbols: AuthorizationProvisionHttpTest
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 验证 v2 传输与旧物理入口负例。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 32 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/PermissionIngressProvisionPostgresqlIT.java`

- Purpose: 验证实际 PostgreSQL 角色、逐应用回执与授权事务。
- Symbols: PermissionIngressProvisionPostgresqlIT
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 验证实际 PostgreSQL 角色、逐应用回执与授权事务。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 33 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/iam/user/repository/IdentityProfileDirectoryTest.java`

- Purpose: 旧测试契约按既有 5000ms／retries0 配置正名。
- Symbols: IdentityProfileDirectoryTest
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 旧测试契约按既有 5000ms／retries0 配置正名。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 34 — `CREATE tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/controller/package-info.java`

- Purpose: 为已有包提供精确职责说明，保持分层结构门槛。
- Symbols: package-info
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 为已有包提供精确职责说明，保持分层结构门槛。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 35 — `CREATE tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/domain/package-info.java`

- Purpose: 为已有包提供精确职责说明，保持分层结构门槛。
- Symbols: package-info
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 为已有包提供精确职责说明，保持分层结构门槛。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 36 — `CREATE tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/repository/package-info.java`

- Purpose: 为已有包提供精确职责说明，保持分层结构门槛。
- Symbols: package-info
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 为已有包提供精确职责说明，保持分层结构门槛。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 37 — `CREATE tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/service/package-info.java`

- Purpose: 为已有包提供精确职责说明，保持分层结构门槛。
- Symbols: package-info
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 为已有包提供精确职责说明，保持分层结构门槛。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 38 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/resources/application.yml`

- Purpose: 对称声明 18443 专属 connector 默认关闭。
- Symbols: application
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 对称声明 18443 专属 connector 默认关闭。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 39 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/resources/application-local.yml`

- Purpose: 对称声明 18443 专属 connector 默认关闭。
- Symbols: application-local
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 对称声明 18443 专属 connector 默认关闭。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 40 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressProvisioningClient.java`

- Purpose: 保留旧三参调用，增加内部授权策略摘要传输。
- Symbols: DdcTenantIngressProvisioningClient
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 保留旧三参调用，增加内部授权策略摘要传输。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 41 — `CREATE tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressCatalogGate.java`

- Purpose: 共享账本等待与继续证据、摘要、attempt 栅栏和确定性协议。
- Symbols: DdcTenantIngressCatalogGate
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 共享账本等待与继续证据、摘要、attempt 栅栏和确定性协议。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 42 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/src/test/java/top/egon/cola/component/tianshu/admin/persistence/DdcTenantIngressWorkflowPersistenceIT.java`

- Purpose: 真实 PostgreSQL 验证同工单 gate、Outbox 原子性与 ADOPT 隔离。
- Symbols: DdcTenantIngressWorkflowPersistenceIT
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 真实 PostgreSQL 验证同工单 gate、Outbox 原子性与 ADOPT 隔离。
- Verification contribution: 按 Step 2 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 43 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/architecture/PermissionProducerCoverageTest.java`

- Purpose: 剑身原生 scoped owner 权限清单覆盖精确校准。
- Symbols: PermissionProducerCoverageTest
- Repository evidence: 独立旧 9004ac7 的 permission-producer 测试重现同两项失败。
- Dependencies and consumers: 既有 Controller、权限元数据、FULL producer 和独立校验。
- Why now: 全量 producer 发布阻断来自已存在的 SERVICE 回执与缺失 label 表达。
- Contract/signature changes: 原 native DTO、目标 scope、标签和权限保护契约保持。
- Input/output and state mapping: 原 122 API 键及 707 USER FIELD 精确集合。
- Error and edge behavior: 任意新增未审 owner 路径、scope、字段或用户暴露仍失败。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用原权限与测试架构。
- Required change: 对既有 SERVICE-only owner 精确核对路径、方法、INTERNAL、scope、122 个 API 键及 707 USER 字段，native 回执不进入 USER 字段遍历。
- Verification contribution: 独立 baseline 复现、clean producer 及保持 HTTP 负例。
- After this file: 私有回执和既有权限库存通过精确覆盖验证。

- Validation working directory: 各后端仓根
- Verification command: mvn -B -ntp -pl 对应Admin模块 -am test 及隔离集成命令，按实证记录
- Expected result: 完整单测无失败；真实本机 TLS 和隔离事务通过
- Failure returns to: 该责任文件、精确配置或未具备的证据
- Completion criteria: 三个各自提交
- Rollback: 仅撤回本任务路径限定提交，对外恢复仍由下轮签收
- Commit paths: `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/test/java/top/egon/cola/platform/tianquan/shoubing/admin/support/security/ShoubingOwnerTlsConnectorConfigurationTest.java`, `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/java/top/egon/cola/platform/tianquan/shoubing/admin/support/security/ShoubingOwnerTlsConnectorConfiguration.java`, `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/java/top/egon/cola/platform/tianquan/shoubing/admin/oauth/controller/filter/OAuthAuthorityAuthenticationFilter.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/AuthorizationProvisionServiceTest.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/domain/AuthorizationProvisionProperties.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/domain/AuthorizationProvisionCommandDTO.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/domain/AuthorizationProvisionReceiptVO.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/repository/AuthorizationProvisionRepository.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/service/AuthorizationProvisionService.java`, `tianshu-service/stellar-enclosure-tianshu-admin/src/test/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressProvisioningServiceTest.java`, `tianshu-service/stellar-enclosure-tianshu-admin/src/test/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressPublicationServiceTest.java`, `tianshu-service/stellar-enclosure-tianshu-admin/src/test/java/top/egon/cola/component/tianshu/admin/service/ingress/HttpDdcTenantIngressProvisioningClientTest.java`, `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressOwnerReceiptCodec.java`, `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/HttpDdcTenantIngressProvisioningClient.java`, `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/config/DdcTenantIngressProvisioningProperties.java`, `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/model/event/DdcTenantIngressChangedEvent.java`, `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressProvisioningService.java`, `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressTaskProjection.java`, `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressPublicationService.java`, `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/java/top/egon/cola/platform/tianquan/shoubing/admin/oauth/controller/TenantIngressIdentityProvisionController.java`, `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/test/java/top/egon/cola/platform/tianquan/shoubing/admin/oauth/controller/TenantIngressIdentityProvisionHttpTest.java`, `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/test/java/top/egon/cola/platform/tianquan/shoubing/admin/permission/PermissionProducerCoverageTest.java`, `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/resources/application.yml`, `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/resources/application-local.yml`, `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/resources/application-oauth-migration.yml`, `tianquan-shoubing-service/docs/egon/phase4b-fix-shoubing-verification.md`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/config/security/AuthorizationProvisionConnectorConfiguration.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/config/security/AuthorizationProvisionConnectorConfigurationTest.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/controller/AuthorizationProvisionController.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/config/security/AuthorizationProvisionSecurityConfiguration.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/AuthorizationProvisionHttpTest.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/PermissionIngressProvisionPostgresqlIT.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/iam/user/repository/IdentityProfileDirectoryTest.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/controller/package-info.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/domain/package-info.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/repository/package-info.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/service/package-info.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/resources/application.yml`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/resources/application-local.yml`, `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressProvisioningClient.java`, `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressCatalogGate.java`, `tianshu-service/stellar-enclosure-tianshu-admin/src/test/java/top/egon/cola/component/tianshu/admin/persistence/DdcTenantIngressWorkflowPersistenceIT.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/architecture/PermissionProducerCoverageTest.java`
- Commit: feat(tenant-ingress): implement scoped fix

### Step 3 — Seal only three Admins and read back retained digests

- Requirements: PLAN-REQ-004
- Dependencies: Step 2 精确 HEAD
- Baseline state: B1.5 十 digest
- Observable outcome: 三新与七复用
- End state: 完整镜像制品证据
- Test-first gate: Not applicable. 封存复用已通过的行为测试
- Manual Checks: MC-ARCH-001, MC-REUSE-001, MC-DEP-001, MC-VALID-001, MC-SCOPE-001, MC-TEST-001, MC-BLOCKER-001
- Literal Rules: Rule 11
- Ordered files:

#### File 1 — `GENERATED evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/artifacts.json`

- Purpose: 正式制品回读
- Symbols: artifacts
- Repository evidence: artifacts.json 及 §4.5 对应基线链路。
- Dependencies and consumers: 现有保护参数、批准范围、后续阶段操作者。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 保留原应用架构及持久边界。
- Required change: 记录三个新 Admin 的精确 Git SHA/FULL/JAR/OCI/层及七个旧 digest。
- Verification contribution: 按 Step 3 验证与 §8 关联。
- After this file: 正式制品回读 所需证据或受控能力具备。

#### File 2 — `GENERATED evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/reused-images.json`

- Purpose: 独立用只读 Harbor pull 身份读回七 OCI manifest、config 与所有 23 个唯一 payload layer SHA。
- Symbols: reused-images
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 独立用只读 Harbor pull 身份读回七 OCI manifest、config 与所有 23 个唯一 payload layer SHA。
- Verification contribution: 按 Step 3 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 3 — `MODIFY tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/pom.xml`

- Purpose: 只推进 Admin leaf 至新不可变 0.0.2，既有消费依赖坐标固定不变。
- Symbols: pom
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 只推进 Admin leaf 至新不可变 0.0.2，既有消费依赖坐标固定不变。
- Verification contribution: 按 Step 3 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 4 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/pom.xml`

- Purpose: 只推进 Admin leaf 至新不可变 0.0.2，既有消费依赖坐标固定不变。
- Symbols: pom
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 只推进 Admin leaf 至新不可变 0.0.2，既有消费依赖坐标固定不变。
- Verification contribution: 按 Step 3 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 5 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/pom.xml`

- Purpose: 只推进 Admin leaf 至新不可变 0.0.2，既有消费依赖坐标固定不变。
- Symbols: pom
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 只推进 Admin leaf 至新不可变 0.0.2，既有消费依赖坐标固定不变。
- Verification contribution: 按 Step 3 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 6 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/controller/AuthorizationProvisionController.java`

- Purpose: 补既有 owner Operation 的缺失消息标签。
- Symbols: AuthorizationProvisionController
- Repository evidence: 独立原始 9004ac7 在相同 producer profile 重现两项旧覆盖失败。修正以 1a15da1f5ef3cee7a8055df18e9c01af7e544929 实际最终源码为准。
- Dependencies and consumers: 既有权限 manifest 生成与独立 schema/HTTP 安全测试。
- Why now: 完成 Step 3 的正式 producer 校验所需原生覆盖校准。
- Contract/signature changes: 保留原 scope、路径、方法、消息结构、保护与定义集合。
- Input/output and state mapping: 原 API 与 FIELD 精确键集，新增的文案仅属于既有条目。
- Error and edge behavior: 其他路径、非 SERVICE、未知 scope 或 USER 返回使用仍失败。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用原架构及既有权限。
- Required change: 补既有 owner Operation 的缺失消息标签。
- Verification contribution: 实际 -Ppermission-producer 定向 25/25 并比对完整 manifest 键集，对 USER 请求继续拒绝。
- After this file: 正式 producer 的现存权限库存和内网回执可审计。

#### File 7 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/architecture/PermissionProducerCoverageTest.java`

- Purpose: 将现有唯一路径的 SERVICE-only native 回执保持在原生检查范围，精确校验 122 API 与 707 USER FIELD。
- Symbols: PermissionProducerCoverageTest
- Repository evidence: 独立原始 9004ac7 在相同 producer profile 重现两项旧覆盖失败。修正以 1a15da1f5ef3cee7a8055df18e9c01af7e544929 实际最终源码为准。
- Dependencies and consumers: 既有权限 manifest 生成与独立 schema/HTTP 安全测试。
- Why now: 完成 Step 3 的正式 producer 校验所需原生覆盖校准。
- Contract/signature changes: 保留原 scope、路径、方法、消息结构、保护与定义集合。
- Input/output and state mapping: 原 API 与 FIELD 精确键集，新增的文案仅属于既有条目。
- Error and edge behavior: 其他路径、非 SERVICE、未知 scope 或 USER 返回使用仍失败。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用原架构及既有权限。
- Required change: 将现有唯一路径的 SERVICE-only native 回执保持在原生检查范围，精确校验 122 API 与 707 USER FIELD。
- Verification contribution: 实际 -Ppermission-producer 定向 25/25 并比对完整 manifest 键集，对 USER 请求继续拒绝。
- After this file: 正式 producer 的现存权限库存和内网回执可审计。

#### File 8 — `MODIFY tianshu-service/stellar-enclosure-tianshu-starter/pom.xml`

- Purpose: 将 APAC 的 producerArtifactVersion 变为默认沿用 parent version 的构建参数，仅在 Admin FULL 聚合时本地编译 Starter 权限成员。运行 JAR 与 Nexus GAV 均沿原封存。
- Symbols: permission.producerArtifactVersion, Apac.version
- Repository evidence: 原封存 Nexus Starter PARTIAL 的 artifact provenance 为旧 SHA/build/version，原聚合器精确校验两成员 artifact 相等。新源码根为 a82ce03e2340b405479581f81344e550a956d4bd。
- Dependencies and consumers: 原 Starter 运行 JAR 与现有 APAC 处理器和 CLI 保持，Admin FULL 聚合使用从同 GitLab SHA 编译的成员目录。
- Why now: 首次正式聚合忠实拒绝新 Admin 和旧封存 Starter fragment 的来源不匹配。
- Contract/signature changes: 默认生成与原 parent version 一致，仅正式 Admin 构建命令显式传 0.0.2，Starter GAV 和运行 JAR 不变。
- Input/output and state mapping: 同源代码、同 commit/buildId/producer artifact version 的编译成员进入 FULL；原运行 JAR 与嵌入依赖按 Nexus 原 SHA 另证。
- Error and edge behavior: 任何源码子树、class/resource、fragment 语义、输入目录 SHA 或运行 JAR SHA 不符停止发布。
- Standards impact: MC-REUSE-001、MC-DEP-001、MC-VALID-001、MC-TEST-001
- Literal rule enforcement: Rule 11 原运行依赖与共享工具维持。
- Required change: 将 APAC 的 producerArtifactVersion 变为默认沿用 parent version 的构建参数，仅在 Admin FULL 聚合时本地编译 Starter 权限成员。运行 JAR 与 Nexus GAV 均沿原封存。
- Verification contribution: 默认/override 两态 Maven effective 属性、字节等价、双来源摘要、真实 FULL 和原运行依赖核验。
- After this file: 步骤可用相同发布坐标与同源材料完成 FULL，并能独立证明原运行依赖未变。

- Validation working directory: 集群外保护 checkout
- Verification command: git ls-remote pve-gitlab refs/heads/dev；crane digest、manifest、config 与 blob
- Expected result: 独立读回 digest 和制品一致
- Failure returns to: 该责任文件、精确配置或未具备的证据
- Completion criteria: 完整镜像制品证据
- Rollback: 仅撤回本任务路径限定提交，对外恢复仍由下轮签收
- Commit paths: `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/artifacts.json`, `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/reused-images.json`, `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/pom.xml`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/pom.xml`, `tianshu-service/stellar-enclosure-tianshu-admin/pom.xml`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/controller/AuthorizationProvisionController.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/architecture/PermissionProducerCoverageTest.java`, `tianshu-service/stellar-enclosure-tianshu-starter/pom.xml`
- Commit: docs(tenant-ingress): record fix image seals

### Step 4 — Render the candidate and complete B2 preflight

- Requirements: PLAN-REQ-005, PLAN-REQ-006
- Dependencies: Step 3 全量 digest 与 Guard
- Baseline state: B1.5 renderer 和旧 B2 停步证据
- Observable outcome: 受控 candidate 与预检回执
- End state: 签收材料齐备
- Test-first gate: Required. 先验证原 baseline 缺少新渲染
- Manual Checks: MC-ARCH-001, MC-REUSE-001, MC-DEP-001, MC-VALID-001, MC-SCOPE-001, MC-TEST-001, MC-BLOCKER-001
- Literal Rules: Rule 11
- Ordered files:

#### File 1 — `CREATE candidates/pve-test/tenant-ingress-phase4b-fix/test_render.py`

- Purpose: 渲染负例
- Symbols: test_render
- Repository evidence: test_render.py 及 §4.5 对应基线链路。
- Dependencies and consumers: 现有保护参数、批准范围、后续阶段操作者。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 保留原应用架构及持久边界。
- Required change: 校验精确 18443、资源与 placement、HPA 及旧对象不变。
- Verification contribution: 按 Step 4 验证与 §8 关联。
- After this file: 渲染负例 所需证据或受控能力具备。

#### File 2 — `CREATE candidates/pve-test/tenant-ingress-phase4b-fix/parameters.template.json`

- Purpose: 受保护参数结构
- Symbols: parameters.template
- Repository evidence: parameters.template.json 及 §4.5 对应基线链路。
- Dependencies and consumers: 现有保护参数、批准范围、后续阶段操作者。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 保留原应用架构及持久边界。
- Required change: 包含对称 TLS、剑身策略、天枢闸门及角色模板／目标真实材料边界。
- Verification contribution: 按 Step 4 验证与 §8 关联。
- After this file: 受保护参数结构 所需证据或受控能力具备。

#### File 3 — `CREATE candidates/pve-test/tenant-ingress-phase4b-fix/render.py`

- Purpose: Fix 候选渲染
- Symbols: render
- Repository evidence: render.py 及 §4.5 对应基线链路。
- Dependencies and consumers: 现有保护参数、批准范围、后续阶段操作者。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 保留原应用架构及持久边界。
- Required change: B1.5 之上叠加两 18443 Service、精确 CNP、标准放置资源及新配置引用，输出区分 dry-run 结构与实际值。
- Verification contribution: 按 Step 4 验证与 §8 关联。
- After this file: Fix 候选渲染 所需证据或受控能力具备。

#### File 4 — `CREATE candidates/pve-test/tenant-ingress-phase4b-fix/README.md`

- Purpose: 执行与保护边界
- Symbols: README
- Repository evidence: README.md 及 §4.5 对应基线链路。
- Dependencies and consumers: 现有保护参数、批准范围、后续阶段操作者。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 保留原应用架构及持久边界。
- Required change: 精确使用方式、隔离对象、真实窗口配置和只读审计。
- Verification contribution: 按 Step 4 验证与 §8 关联。
- After this file: 执行与保护边界 所需证据或受控能力具备。

#### File 5 — `CREATE evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/owner-grant-plan.md`

- Purpose: 三条 owner scope 授权计划
- Symbols: owner-grant-plan
- Repository evidence: owner-grant-plan.md 及 §4.5 对应基线链路。
- Dependencies and consumers: 现有保护参数、批准范围、后续阶段操作者。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 保留原应用架构及持久边界。
- Required change: 两原 client＋三原 grant 的原生 CAS 并集，另列新租户身份和 META 运行绑定。
- Verification contribution: 按 Step 4 验证与 §8 关联。
- After this file: 三条 owner scope 授权计划 所需证据或受控能力具备。

#### File 6 — `GENERATED evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/dry-run.json`

- Purpose: 服务端证据
- Symbols: dry-run
- Repository evidence: dry-run.json 及 §4.5 对应基线链路。
- Dependencies and consumers: 现有保护参数、批准范围、后续阶段操作者。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 保留原应用架构及持久边界。
- Required change: 逐对象结果，缺 NS 项单列，前后 Kubernetes／Argo/HPA 状态只读比对。
- Verification contribution: 按 Step 4 验证与 §8 关联。
- After this file: 服务端证据 所需证据或受控能力具备。

#### File 7 — `CREATE evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/b2-confirmation.md`

- Purpose: 下一窗一次签收
- Symbols: b2-confirmation
- Repository evidence: b2-confirmation.md 及 §4.5 对应基线链路。
- Dependencies and consumers: 现有保护参数、批准范围、后续阶段操作者。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 保留原应用架构及持久边界。
- Required change: 三库共同停写备份和独立 SHA 读回作为 DDL gate，并保存止损、T04/T08、目录切换与放置。
- Verification contribution: 按 Step 4 验证与 §8 关联。
- After this file: 下一窗一次签收 所需证据或受控能力具备。

#### File 8 — `CREATE evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/final-audit.md`

- Purpose: 最终证据与局限
- Symbols: final-audit
- Repository evidence: final-audit.md 及 §4.5 对应基线链路。
- Dependencies and consumers: 现有保护参数、批准范围、后续阶段操作者。
- Why now: 建立此文件责任的 RED、输入或必要装配，再验证完整边界。
- Contract/signature changes: 原公开合同保持，新增行为具体见 Required change。
- Input/output and state mapping: 按精准身份与现有状态输出在当前步骤范围内可验证的结果。
- Error and edge behavior: 字段、编排、授权前提或实际 CAS 不匹配时停止或拒绝。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 保留原应用架构及持久边界。
- Required change: 列验证、仓面、发布、dry-run、实际运行延后及私有材料处置。
- Verification contribution: 按 Step 4 验证与 §8 关联。
- After this file: 最终证据与局限 所需证据或受控能力具备。

#### File 9 — `CREATE candidates/pve-test/tenant-ingress-phase4b-fix/preview.py`

- Purpose: 仅从干净树和保护结构输入执行目标 API 的预检及前后读回。
- Symbols: preview
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 仅从干净树和保护结构输入执行目标 API 的预检及前后读回。
- Verification contribution: 按 Step 4 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 10 — `CREATE candidates/pve-test/tenant-ingress-phase4b-fix/OwnerScopeCommand.java`

- Purpose: 两原 client 三原 grant 的有限单行原生 CAS，保护回执锁定歧义重试。
- Symbols: OwnerScopeCommand
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 两原 client 三原 grant 的有限单行原生 CAS，保护回执锁定歧义重试。
- Verification contribution: 按 Step 4 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 11 — `CREATE candidates/pve-test/tenant-ingress-phase4b-fix/owner-command.template.json`

- Purpose: 列真实受保护命令的精确批准结构，只含不可执行占位。
- Symbols: owner-command.template
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 列真实受保护命令的精确批准结构，只含不可执行占位。
- Verification contribution: 按 Step 4 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 12 — `CREATE candidates/pve-test/tenant-ingress-phase4b-fix/test_owner_plan.py`

- Purpose: 无连接文件验证精确矩阵、scope 拒绝、期限、版本及前序记录校验。
- Symbols: test_owner_plan
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 无连接文件验证精确矩阵、scope 拒绝、期限、版本及前序记录校验。
- Verification contribution: 按 Step 4 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 13 — `CREATE evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/b2-runbook.md`

- Purpose: 按本次授权整理新窗口步骤及读回备份闸门。
- Symbols: b2-runbook
- Repository evidence: 对应已批准方案和同仓原生路径，见 §4.5、§6。
- Dependencies and consumers: 原接口合同及本 Step 的后续验证。
- Why now: 将执行期间确认的必要文件纳入原授权范围和精确路径边界。
- Contract/signature changes: 沿用原共享合同，变化限本文件的已审职责。
- Input/output and state mapping: 以本 Step 的真实回执和预期状态验证。
- Error and edge behavior: 失败、漂移或未核实输入停步。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用既有架构与依赖边界。
- Required change: 按本次授权整理新窗口步骤及读回备份闸门。
- Verification contribution: 按 Step 4 验证与 §8 关联。
- After this file: 精确职责已实现或对应证据明确。

#### File 14 — `GENERATED evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/final-parent-equivalence.json`

- Purpose: 保留已推送的独立平台整理提交并验证交付树等价。
- Symbols: final-parent-equivalence
- Repository evidence: 最终父提交 dea585dd58d73f6a26510cf6ab0c2df21637201d；真实 server dry-run 基线 c1709de751beb06ff904547cfd493987599dd23a。
- Dependencies and consumers: 原真实预检保护快照、十镜实制品参数及本轮八个精确候选文件。
- Why now: 将独立平台整理保留在最终父链后，检查实际送审的 Kubernetes 请求保持相同。
- Contract/signature changes: 预检和运行合同沿用实测值。
- Input/output and state mapping: 复现 17 个输出文件和 66 个规范 JSON 请求，使用字节与 SHA-256 逐项比对。
- Error and edge behavior: 任一清单、顺序或请求差异停止签收。
- Standards impact: MC-REUSE-001、MC-SCOPE-001、MC-TEST-001
- Literal rule enforcement: Rule 11 复用已封存制品和既有验证边界。
- Required change: 在干净最终父树重跑七个离线测试并从已保存快照复现真实预检输入。
- Verification contribution: 记录八个源码文件、17 个渲染输出和 66 个请求的等价证据。
- After this file: 最终父树与实际预检材料对应且可独立重算。

- Validation working directory: platform-deploy
- Verification command: python3 candidates/pve-test/tenant-ingress-phase4b-fix/test_render.py；python3 test_owner_plan.py <BOOT-INF>；preview.py 受控逐对象 create/replace --dry-run=server 与 Gateway JSON Patch CAS
- Expected result: 合法对象接受，缺 namespace 依赖延期，现场前后保持
- Failure returns to: 该责任文件、精确配置或未具备的证据
- Completion criteria: 签收材料齐备
- Rollback: 仅撤回本任务路径限定提交，对外恢复仍由下轮签收
- Commit paths: `candidates/pve-test/tenant-ingress-phase4b-fix/test_render.py`, `candidates/pve-test/tenant-ingress-phase4b-fix/parameters.template.json`, `candidates/pve-test/tenant-ingress-phase4b-fix/render.py`, `candidates/pve-test/tenant-ingress-phase4b-fix/README.md`, `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/owner-grant-plan.md`, `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/dry-run.json`, `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/b2-confirmation.md`, `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/final-audit.md`, `candidates/pve-test/tenant-ingress-phase4b-fix/preview.py`, `candidates/pve-test/tenant-ingress-phase4b-fix/OwnerScopeCommand.java`, `candidates/pve-test/tenant-ingress-phase4b-fix/owner-command.template.json`, `candidates/pve-test/tenant-ingress-phase4b-fix/test_owner_plan.py`, `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/b2-runbook.md`, `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/final-parent-equivalence.json`
- Commit: feat(tenant-ingress): prepare fix candidate and B2 gate


## 8. Test, Validation, and Quality Gates

| Gate/order | Scope | Required result |
| --- | --- | --- |
| TEST-001 | 守柄／剑身真实本地 TLS 与旧接口隔离 | 两物理入口和原 OAuth 边界实际验证 |
| TEST-002 | 剑身 skip／重放、天枢同键／双 code／过期／CAS | 零越界授权，现有事件和回执可判 |
| TEST-003 | 三仓全部单测与可用的隔离 PG 测试 | 原 DDL 历史不变，只用 disposable，受限路径单列 |
| TEST-004 | 内部 GitLab/Nexus/Harbor provenance | 精确源码、权限清单、JAR 和 OCI 逐一匹配 |
| TEST-005 | 结构渲染、现场 Guard、server dry-run | 对象级证据与前后状态不变，未运行项明示 |

## 9. Migration, Compatibility, Rollout, and Rollback

Fix 不新增 DDL。下一 B2 三库共同停写备份后先独立 SHA-256 读回，再按原顺序迁移。不使用本机 Docker 演练。剑身先从 infra01 移至 worker02，保持硬反亲和及 frozen HPA，逐波只同步已审对象。旧线上端口、selector、域名、探针和 18129 私有协议保留。新运行特性采用受保护参数。未知提交、精确依赖漂移或旧服务异常走 stop/reconcile。旧版本必须匹配共同数据库与 Outbox 恢复点。不得手工改迁移历史。

## 10. Requirement-to-Step Traceability Matrix

| Requirement | Effective Spec section | Steps | Tests/gates |
| --- | --- | --- | --- |
| PLAN-REQ-001 | 方案 §1 | 1,2 | TEST-002, TEST-003 |
| PLAN-REQ-002 | 方案 §2 | 1,2 | TEST-002, TEST-003 |
| PLAN-REQ-003 | 方案 §3 | 1,2,4 | TEST-001, TEST-005 |
| PLAN-REQ-004 | 用户实施项2 | 3 | TEST-004 |
| PLAN-REQ-005 | 方案 §2–4 | 4 | TEST-005 |
| PLAN-REQ-006 | 批准项4 | 1,4 | TEST-005 |

## 11. Risks, Blockers, and User Decisions

新 Namespace 不存在时，待建 Namespace 的依赖只能在新窗已授权创建后复跑。真实 scope／资格、18443 caller、JWT、TLS、socket 收紧和双租户验收均以新窗为准。审批到期拒绝继续。隔离测试组件不足时按实报告，不用现场替代。

## 12. Review and Acceptance

### 12.1 Original requirement fidelity

四条用户验收边界、三个新制品及同次预检均可追踪，现场变更不属于本阶段。

### 12.2 Spec consistency

保持旧协议、原 DDL、现有 starter 与无新依赖。新增运行目录覆盖仅两个租户的天枢／玉衡。

### 12.3 Repository executability

按步骤锁定实现文件与验证命令。后端实际增加的测试或装配文件记录为批准意图内的小范围澄清。

### 12.4 Test and release completeness

本地、内网工件、服务端预检和后续运行使用独立事实回执。

### 12.5 Blocking Manual Check

| Check ID | Applicability | Status | Evidence | Finding | Required action/exception |
| --- | --- | --- | --- | --- | --- |
| MC-ARCH-001 | Applicable | PASS | 三 Admin 原结构和现有 renderer | 保持应用层边界 | None |
| MC-REUSE-001 | Applicable | PASS | SslConnectorCustomizer、Outbox、B1.5 renderer | 复用授权依赖 | None |
| MC-DEP-001 | Applicable | PASS | 既有 POM 与锁定 Boot API | 无新依赖 | None |
| MC-NAME-001 | Applicable | PASS | 现有 ReceiptVO、CommandDTO 和 Event | 保持 Java 类型语义 | None |
| MC-VALID-001 | Applicable | PASS | 严格 codec、TLS 入口和模板 guard | 所有新路径 fail-closed | None |
| MC-MODEL-001 | Applicable | PASS | 原不可变 receipt，现有 step JSON | 不增 Java 持久化字段或 DDL | None |
| MC-CONVERT-001 | Not applicable | N/A | 只在现有 JSON codec 增版本 | 无领域对象转换新增 | None |
| MC-LOG-001 | Applicable | PASS | 原事务审计和固定摘要 | 凭据不入日志 | None |
| MC-BEAN-001 | Applicable | PASS | 现有 Spring Bean、实际 Qualifier | 复用原注入 | None |
| MC-UTIL-001 | Applicable | PASS | JDK、Boot、Jackson | 无额外工具依赖 | None |
| MC-JSON-001 | Applicable | PASS | 逐应用回执、事件和参数结构 | 严格版本并保持旧形状 | None |
| MC-TIME-001 | Applicable | PASS | catalog gate 绝对 UTC 窗截止 | 现有 Clock，不增加时间列 | None |
| MC-CONFIG-001 | Applicable | PASS | 两个 TLS 受控驱动和环境参数 | 默认关闭、严密渲染 | None |
| MC-PATTERN-001 | Applicable | PASS | 原天枢协调器与 Outbox | 同事务状态和消息 | None |
| MC-SCOPE-001 | Applicable | PASS | 四仓精准路径、仅三镜像 | 无 release 外额外变更 | None |
| MC-TEST-001 | Applicable | PASS | §8 精确检查 | 结果都有证据 | None |
| MC-BLOCKER-001 | Applicable | PASS | §11 限制与下一窗口隔离 | 本轮实施批准完整 | None |

### 12.6 Final verdict

PASS — Ready for user review

用户已授权立即实施，本判定针对执行文档。最终成果依据实际测试、封存和预检回执。
