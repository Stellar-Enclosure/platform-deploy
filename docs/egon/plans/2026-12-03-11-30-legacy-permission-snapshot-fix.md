# 旧天枢权限快照修复执行计划

| Field | Value |
| --- | --- |
| Document | 2026-12-03-11-30-legacy-permission-snapshot-fix.md |
| Template Version | 6 |
| Status | Completed |
| Created | 2026-12-03 11:30 UTC |
| Updated | 2026-12-03 13:48 UTC |
| Owner | 用户 |
| Repository | platform-deploy、tianquan-jianshen-service、tianshu-service |
| Scope | 旧权限故障端到端修复，两个 Admin 封存和 B2 前预检 |
| Source Requirement | 用户正式批准五次实测的一次修复包与实施边界 |
| Baseline Revision | platform-deploy 0bafd63；剑身 1a15da1f5ef3cee7a8055df18e9c01af7e544929；天枢 a82ce03e2340b405479581f81344e550a956d4bd |
| Implements Spec | [修复合约](../spec/2026-12-03-11-30-legacy-permission-snapshot-fix.md) |
| Spec Status | Accepted |
| Spec Revision | 用户批准本轮实测方案及此冻结合同 |
| Effective Specs | [修复合约](../spec/2026-12-03-11-30-legacy-permission-snapshot-fix.md), [Phase 4B-Fix](../../operations/tenant-ingress-phase4b-fix-proposal.md), [Phase 0](../spec/2026-12-02-tenant-ingress-phase0/contract.md), [Phase 4A](../spec/2026-12-02-tenant-ingress-phase4a/contract.md), [B1.5](../spec/2026-12-03-tenant-ingress-phase4b15/contract.md) |
| Depends On Plans | [Phase 4B-Fix](2026-12-03-01-15-tenant-ingress-phase4b-fix.md) |
| Supersedes | None |
| Superseded By | None |
| Related Plans | [Phase 4B-Fix](2026-12-03-01-15-tenant-ingress-phase4b-fix.md) |


## 1. Summary

批准范围分为合同、两仓代码、制品和非持久预检四步。当前不进入 B2。现场库全程不参与。

## 2. Target Spec and Effective Design

主合同 §1–6 增补原 Fix。所有 Phase 0、4A、B1.5 与原 Fix 的未修改安全、角色与维护边界保留。历史同 trace 和独立 callback 旁证用于证明待修问题，保持证据范围。

## 3. Effective Requirements and Acceptance

以下 PLAN-REQ 为合约章节追踪别名。

| Requirement | Source Spec section | Effective statement | Observable acceptance | Implementation impact |
| --- | --- | --- | --- | --- |
| PLAN-REQ-001 | §1 | 精确旧 GET 一次快照 | 原授权与 GET 返回共用一次快照；下一请求重新验证 | Starter 和天枢 |
| PLAN-REQ-002 | §2 | 精确目标 12 秒 | 取票和完整 HTTP body、本地取消且零自动重试、原默认及 15 秒外层 | 原客户端和平台 |
| PLAN-REQ-003 | §3 | 本地资格批量等价 | 全租户资格、DSD、角色图和实时目录同原边界 | 剑身 |
| PLAN-REQ-004 | §4 | 隔离、安全和低基数可验证 | 真链路、负例、冷/热与并发，pool=4 | 两仓 |
| PLAN-REQ-005 | §5 | 一个新版 Starter、两新 Admin、八旧 OCI | GAV、SHA、FULL、runtime byte 链路 | 内部制品 |
| PLAN-REQ-006 | §6 | API Dry-Run 和未来 B2 门 | exact guard、保留七旧入口及 4 App/17 HPA | 平台 |

## 4. Implementation Strategy and Dependency Order

### 4.1 Ordered strategy

合同提交后，剑身与天枢独立实现；本地共同验收必须使用精确新 Starter。正式发布先 Starter，独立 hosted/group 读回后两个 Admin 以正式 Nexus 字节构建和封存。现有外部 Maven/crane 支持无集群 CI Job。发布 parent 0.0.1 不改不重发。旧发布 Ti 父 DM 空，TiAdmin leaf 明确 ShouStarter0.0.2、JianStarter0.0.4、TiStarter0.0.2、YuWebMVC0.0.2、RPC-TiAdapter0.0.2，保留其余锁。JianAdmin leaf 按旧版本锁 ShouStarter0.0.2、TiStarter0.0.2、YuWebMVC0.0.2，并显式 JianStarter0.0.4，保留原 core/contract/processor 和 RPC 版本。

### 4.2 Test-first strategy

重点在旧双读和 5 秒已知失败、资格多 SQL、错误范围及原 renderer 缺精确属性。随后验证一次方法处读取、预算真取消、返回语义、批量全租户等价及实际模板。

### 4.3 Sequential and parallel boundaries

| Step | Depends on | May run in parallel with | Must not overlap with | Reason |
| --- | --- | --- | --- | --- |
| 1 | 用户批准 | 源只读 | 实现 | 锁合同 |
| 2 | 1 | 剑身与天枢独立路径 | Tian 未有新 Starter 时的最终 compile gate | 精确共享契约 |
| 3 | 2 | Starter 独立读回后两 Admin | 线上写与旧 GAV 覆盖 | 来源可追溯 |
| 4 | 3 | 无副作用本地校验 | 正式集群写、Argo 同步 | 仅预检 |

### 4.4 Commit boundaries

只分仓逐 Step 提交边界文件。平台历史未跟踪三个无关目录保留。内部 push 由主执行方统筹。

### 4.5 Spec Simplicity and Implementation-necessity Audit

| Spec element | Spec necessity verdict/section | Current repository evidence | Direct/reuse alternative | Interaction/implementation cost | Plan decision |
| --- | --- | --- | --- | --- | --- |
| 单次早期授权 | §1 | 原 filter 与方法 guard 再次加载 | 原 guard 严格选路保留 proof | 少一次远程读取 | Implement |
| 精确时限 | §2 | HttpRbac3AuthorizationClient 已实现默认 5 秒 | 复用 token 和 HTTP 组件，保护仅一目标 | 无全局扩时 | Implement |
| 批量资格 | §3 | RoleEligibilityService 与 JpaRoleActivationFactRepository 多条 SELECT | 复用原事务、批量局部读 | 不做缓存或 DDL | Implement |
| 预检 | §6 | Fix renderer 及 preview.py | 原有 CAS、source lock 和 guard | 无 Kubernetes 写 | Implement |

### 4.6 Change-unit Dependency Matrix

| Change unit | Requirements | Proof/RED point | Compile/runtime prerequisites | Produces | Consumers/unblocks | Owning Step |
| --- | --- | --- | --- | --- | --- | --- |
| 合同与报告 | PLAN-REQ-001, PLAN-REQ-006 | 用户批准和两次报告 | 原模板 | 精确审阅输入 | 实现 | 1 |
| 两仓修复 | PLAN-REQ-001, PLAN-REQ-002, PLAN-REQ-003, PLAN-REQ-004 | 精确目标及原行为可重现 | Starter 新本地包 | 可编译源码与隔离回执 | 正式制品 | 2 |
| 制品 | PLAN-REQ-005 | 空位和字节等价 | Step 2 | 新 Maven 与两新 OCI | 平台 | 3 |
| 预检 | PLAN-REQ-006 | 渲染负例及 server CAS | Step 3 | 保护输出与下一窗 gate | B2 | 4 |

### 4.7 Java, Spring, and Egon-COLA Implementation Standards

| Concern | Current repository evidence | Effective Spec decision | Planned implementation consequence | Owning Steps/checks |
| --- | --- | --- | --- | --- |
| Architecture | 现有 Controller、Starter、Service、Repository 三层 | 保持分层 | 复用安全/快照/资格原入口 | Step 2 MC-ARCH-001 |
| Input and model | 原 VerifiedUserTokenCarrier/IdentityPrincipal | 现有授权边界 | Spring、Jakarta 和既有安全值对象 | Step 2 MC-VALID-001 |
| Deadline and log | 原 JDK HttpClient、Spring、Micrometer | 固定阶段和单调预算 | 日志脱敏且不增加指标维度 | Step 2 MC-TIME-001 |

| Need | Candidates inspected | Exact evidence | Fit/gap | Decision | Added dependency/custom code | Owning Step/check |
| --- | --- | --- | --- | --- | --- | --- |
| 安全 | Rbac3BearerAuthenticationFilter 和 PermissionExecutionGuard | 原受验 USER 及 bearer proof | 缺目标一次读取 | 复用原 Bean | 无第三方依赖 | Step 2 MC-REUSE-001 |
| 资格 | RoleEligibilityService 和既有角色事实读取 | 原事务及目录拒绝 | 本地资格可批量 | 保留原 Egon-COLA MP 与现有 DDL/Outbox | 无新组件 | Step 2 MC-DEP-001 |
| 预检 | Fix preview.py 与原 schema | 真实 Gateway CAS | 加消费端范围 | 原 renderer 和守卫 | 无新依赖 | Step 4 MC-REUSE-001 |

### 4.8 User-mandated Java Rule Implementation Matrix

| Literal rule | Spec source | Repository evidence | Exact files and order | Implementation obligations | Validation gate | Steps | Status/blocker |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Rule 1 | 合规约 §1–6 | 现有类型语义与包层 | Step 2/4 顺序 | 保持 现有类型语义与包层 | 精确源、门槛与隔离回读 | Steps 1–4 适用范围 | PASS |
| Rule 2 | 合规约 §1–6 | 原 Jakarta 和可信作用域 | Step 2/4 顺序 | 保持 原 Jakarta 和可信作用域 | 精确源、门槛与隔离回读 | Steps 1–4 适用范围 | PASS |
| Rule 3 | 合规约 §1–6 | 原 VO/DTO、限定的 record 与原 Lombok / Egon 转换 | Step 2/4 顺序 | 保持 原 VO/DTO、限定的 record 与原 Lombok / Egon 转换 | 精确源、门槛与隔离回读 | Steps 1–4 适用范围 | PASS |
| Rule 4 | 合规约 §1–6 | 具名 Bean、构造 Qualifier 注入及脱敏 Slf4j | Step 2/4 顺序 | 保持 具名 Bean、构造 Qualifier 注入及脱敏 Slf4j | 精确源、门槛与隔离回读 | Steps 1–4 适用范围 | PASS |
| Rule 5 | 合规约 §1–6 | 现有 JDK 与 Spring/Egon | Step 2/4 顺序 | 保持 现有 JDK 与 Spring/Egon | 精确源、门槛与隔离回读 | Steps 1–4 适用范围 | PASS |
| Rule 6 | 合规约 §1–6 | 原 Jackson 结果与稳定 enum | Step 2/4 顺序 | 保持 原 Jackson 结果与稳定 enum | 精确源、门槛与隔离回读 | Steps 1–4 适用范围 | PASS |
| Rule 7 | 合规约 §1–6 | 对称结构、本轮唯一候选范围 | Step 2/4 顺序 | 保持 对称结构、本轮唯一候选范围 | 精确源、门槛与隔离回读 | Steps 1–4 适用范围 | PASS |
| Rule 9 | 合规约 §1–6 | 复用原 filter/guard 请求内机制 | Step 2/4 顺序 | 保持 复用原 filter/guard 请求内机制 | 精确源、门槛与隔离回读 | Steps 1–4 适用范围 | PASS |
| Rule 10 | 合规约 §1–6 | 单调 Duration 与既有 UTC 期限 | Step 2/4 顺序 | 保持 单调 Duration 与既有 UTC 期限 | 精确源、门槛与隔离回读 | Steps 1–4 适用范围 | PASS |
| Rule 11 | 合规约 §1–6 | 原三层、Egon-COLA MP、DDL 与 CQE/Outbox | Step 2/4 顺序 | 保持 原三层、Egon-COLA MP、DDL 与 CQE/Outbox | 精确源、门槛与隔离回读 | Steps 1–4 适用范围 | PASS |

### 4.9 Time semantics and conversion contract

Time contract: Required

| Time ID | Fields/symbols | Semantics | Java/runtime type | Storage policy | Wire policy | Business zone source | Display zone source | Boundary / DST rules | Precision / Clock | Compatibility | Verification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TIME-001 | 精确请求 deadline 及客户端剩余量 | Duration | Duration | Duration | Duration | 不涉及日历 | 报告以 ms 区别 UTC 钟 | 到期拒绝，不受 DST | 单调时间来源和 HTTP 精确夹具 | 原5秒默认保持 | Step 2 TEST-002 |
| TIME-002 | 原 token/snapshot/audit 时效 | Occurred instant | Instant | UTC instant | UTC Z | 现有权威校验时钟 | UTC 证据 | 原独立期限到期拒绝 | 原 Clock 和边界精度 | 原持久协议未变 | Step 2 TEST-001 |

## 5. Change File Tree

| Operation | Path | Current evidence/symbol | Final symbols/state | Responsibility | Step | Requirements | Validation owner |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CREATE | `docs/egon/spec/2026-12-03-11-30-legacy-permission-snapshot-fix.md` | 2026-12-03-20-30-legacy-permission-snapshot-fix | 锁定已批准的安全、时限、制品和环境门 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| CREATE | `docs/egon/plans/2026-12-03-11-30-legacy-permission-snapshot-fix.md` | 2026-12-03-20-30-legacy-permission-snapshot-fix | 记录确切基线、步骤、源码路径和验收来源 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/README.md` | README | 归档既有已脱敏授权链证据及可复核摘要 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/cluster-readonly-baseline.json` | cluster-readonly-baseline | 归档既有已脱敏授权链证据及可复核摘要 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/database-readonly-receipt.json` | database-readonly-receipt | 归档既有已脱敏授权链证据及可复核摘要 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/evidence-index.json` | evidence-index | 归档既有已脱敏授权链证据及可复核摘要 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/findings.json` | findings | 归档既有已脱敏授权链证据及可复核摘要 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/response-trace.json` | response-trace | 归档既有已脱敏授权链证据及可复核摘要 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/README.md` | README | 归档既有已脱敏授权链证据及可复核摘要 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/cluster-baseline.json` | cluster-baseline | 归档既有已脱敏授权链证据及可复核摘要 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/evidence-index.json` | evidence-index | 归档既有已脱敏授权链证据及可复核摘要 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/five-request-correlation.json` | five-request-correlation | 归档既有已脱敏授权链证据及可复核摘要 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-01.json` | request-01 | 归档既有已脱敏授权链证据及可复核摘要 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-02.json` | request-02 | 归档既有已脱敏授权链证据及可复核摘要 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-03.json` | request-03 | 归档既有已脱敏授权链证据及可复核摘要 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-04.json` | request-04 | 归档既有已脱敏授权链证据及可复核摘要 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-05.json` | request-05 | 归档既有已脱敏授权链证据及可复核摘要 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/requests-validated.json` | requests-validated | 归档既有已脱敏授权链证据及可复核摘要 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/snapshot-path.md` | snapshot-path | 归档既有已脱敏授权链证据及可复核摘要 | 锁定合约和五次实测基线 | Step 1 | PLAN-REQ-001 | Step 仓库负责人 |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/test/java/top/egon/cola/platform/tianquan/jianshen/starter/client/HttpRbac3AuthorizationClientTest.java` | HttpRbac3AuthorizationClientTest | RED 到期取票、实际半读 HTTP body、取消、无重试与默认 5 秒 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/test/java/top/egon/cola/platform/tianquan/jianshen/starter/security/Rbac3BearerAuthenticationFilterTest.java` | Rbac3BearerAuthenticationFilterTest | RED 独占旧路径与方法，其它处理和主体安全识别原样 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/iam/role/service/RoleEligibilityServiceTest.java` | RoleEligibilityServiceTest | RED 两个以上应用一批并保留全租户、空值和即时禁用 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/catalog/PermissionRuntimeSnapshotRepositoryTest.java` | PermissionRuntimeSnapshotRepositoryTest | 与原查询结果等价，事务内目录失败拒绝 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| CREATE | `tianshu-service/stellar-enclosure-tianshu-admin/src/test/java/top/egon/cola/component/tianshu/admin/permission/DdcManagedUserRuntimeTest.java` | DdcManagedUserRuntimeTest | RED 连接原过滤器、方法 guard 和 Controller 确认恰一次、第二请求重验 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/catalog/AuthorizationRuntimePostgresqlIT.java` | AuthorizationRuntimePostgresqlIT | 用随机隔离库证实查询等价和拒绝语义 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/activation/RoleActivationCandidateServiceTest.java` | RoleActivationCandidateServiceTest | 保持可选应用/DSD 真实回归 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/autoconfigure/Rbac3StarterProperties.java` | Rbac3StarterProperties | 精确目标选择和 12 秒候选 config，默认不扩大 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/autoconfigure/Rbac3StarterAutoConfiguration.java` | Rbac3StarterAutoConfiguration | 在具名安全组件原构造注入生命周期实现目标能力 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/client/HttpRbac3AuthorizationClient.java` | HttpRbac3AuthorizationClient | 严格一次单调预算涵盖取票及 HTTP body，过期取消并保留默认分支 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/security/Rbac3BearerAuthenticationFilter.java` | Rbac3BearerAuthenticationFilter | 仅严格目标入口推迟即时授权快照到原方法 guard，保留可信认证 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/permission/PermissionExecutionGuard.java` | PermissionExecutionGuard | 固定真实方法安全检查获取同一请求的新鲜快照 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/permission/CurrentEffectivePermissionView.java` | CurrentEffectivePermissionView | 响应仅使用方法授权完成的同份结果，下一请求重验 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/iam/role/service/RoleEligibilityService.java` | RoleEligibilityService | 保留全租户资格及实时目录访问，用有界批量本地读取 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/activation/repository/jpa/JpaRoleActivationFactRepository.java` | JpaRoleActivationFactRepository | 替换逐应用读取，原角色图、DSD、继承和范围等价 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/catalog/PermissionRuntimeSnapshotRepository.java` | PermissionRuntimeSnapshotRepository | 保持锁、事务、资格和目录既有 15 秒处理约束，接入等价本地批量读取 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| CREATE | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/catalog/PermissionSnapshotStageMetrics.java` | PermissionSnapshotStageMetrics | 可枚举固定阶段和结果低基数记录，无认证或敏感消息 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/security/tenancy/DdcTenantContextFilter.java` | DdcTenantContextFilter | 目标从现已验证 HUMAN 和 proof 立租户范围，Header 继续严格校验 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/controller/DdcCurrentPermissionController.java` | DdcCurrentPermissionController | 固定旧 manifest resource，原响应消费已校验快照 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianshu-service/stellar-enclosure-tianshu-admin/src/main/resources/application.yml` | application | 保持原 profile 树，新增消费者的明确受保护键 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianshu-service/stellar-enclosure-tianshu-admin/src/main/resources/application-local.yml` | application-local | 同精确键结构，默认关闭特例 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/pom.xml` | pom | 仅该真实发布模块新版本 0.0.4 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/pom.xml` | pom | 新 Admin 0.0.3 并明确新 Starter，旧依赖 mediation 保持 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| MODIFY | `tianshu-service/stellar-enclosure-tianshu-admin/pom.xml` | pom | 新 Admin 0.0.3 并明确新 Starter，原天枢 0.0.2 runtime 每字节验证 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/isolated-validation.md` | isolated-validation | 源码隔离结果、已封存外层预算实读与历史全套差分 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |
| GENERATED | `evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/artifacts.json` | artifacts | 封存准确源码与 新 Starter、两 Admin Maven/FULL/OCI 及 8 复用 digest | 构建封存两 Admin 和一个 Maven Starter | Step 3 | PLAN-REQ-003 | Step 仓库负责人 |
| MODIFY | `candidates/pve-test/tenant-ingress-phase4b-fix/test_render.py` | test_render | RED 指定目标键、12 秒范围、严格第三镜和 Gateway 无变化 | 渲染服务器预检并锁定下一 B2 冷热门 | Step 4 | PLAN-REQ-004 | Step 仓库负责人 |
| MODIFY | `candidates/pve-test/tenant-ingress-phase4b-fix/parameters.template.json` | parameters.template | 受保护配置只为真实精确天枢 producer 写 12 秒 | 渲染服务器预检并锁定下一 B2 冷热门 | Step 4 | PLAN-REQ-004 | Step 仓库负责人 |
| MODIFY | `candidates/pve-test/tenant-ingress-phase4b-fix/render.py` | render | 保留原模板结构，映射确认后的精确键和两新 digest | 渲染服务器预检并锁定下一 B2 冷热门 | Step 4 | PLAN-REQ-004 | Step 仓库负责人 |
| MODIFY | `candidates/pve-test/tenant-ingress-phase4b-fix/README.md` | README | 记准确配置和入口的失效机制及预检范围 | 渲染服务器预检并锁定下一 B2 冷热门 | Step 4 | PLAN-REQ-004 | Step 仓库负责人 |
| MODIFY | `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/b2-confirmation.md` | b2-confirmation | 新两镜像及 B2 冷热验收新门的精确签收 | 渲染服务器预检并锁定下一 B2 冷热门 | Step 4 | PLAN-REQ-004 | Step 仓库负责人 |
| MODIFY | `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/b2-runbook.md` | b2-runbook | 下轮 stable 及实际资格都完成后、创建新租户前验旧 5/5 与端到端余量 | 渲染服务器预检并锁定下一 B2 冷热门 | Step 4 | PLAN-REQ-004 | Step 仓库负责人 |
| GENERATED | `evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/dry-run.json` | dry-run | 记录真实接受/拒绝及因 Namespace 缺失的先决条件 | 渲染服务器预检并锁定下一 B2 冷热门 | Step 4 | PLAN-REQ-004 | Step 仓库负责人 |
| CREATE | `evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/final-audit.md` | final-audit | 记录原需求逐项实证、局限和新 B2 截止条件 | 渲染服务器预检并锁定下一 B2 冷热门 | Step 4 | PLAN-REQ-004 | Step 仓库负责人 |

| CREATE | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/test/java/top/egon/cola/platform/tianquan/jianshen/starter/client/CurrentPermissionSnapshotTransportTest.java` | CurrentPermissionSnapshotTransportTest | 精确目标取消、慢 body、TLS/hostname 失败和不会隐式再发请求 | 共享及两个 Admin | Step 2 | PLAN-REQ-001, PLAN-REQ-002 | owning repo |
| CREATE | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/test/java/top/egon/cola/platform/tianquan/jianshen/starter/permission/CurrentPermissionReadFilterTest.java` | CurrentPermissionReadFilterTest | 标记只能由可信 REQUEST GET 固定 URI 和 manifest 键产生 | 共享及两个 Admin | Step 2 | PLAN-REQ-001, PLAN-REQ-002 | owning repo |
| CREATE | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/permission/CurrentPermissionReadFilter.java` | CurrentPermissionReadFilter | 在天枢授权链原位置选择精确目标，记单调开始时间及请求内可信标记 | 共享及两个 Admin | Step 2 | PLAN-REQ-001, PLAN-REQ-002 | owning repo |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/security/Rbac3UserDetailsLoader.java` | Rbac3UserDetailsLoader | 在严格已认证目标分流时仍维持必要身份验证，延后单次快照到方法 | 共享及两个 Admin | Step 2 | PLAN-REQ-001, PLAN-REQ-002 | owning repo |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/cache/AuthorizationSnapshotLoader.java` | AuthorizationSnapshotLoader | 精确目标使用专门预算透传，保留默认加载和校验 | 共享及两个 Admin | Step 2 | PLAN-REQ-001, PLAN-REQ-002 | owning repo |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/client/Rbac3AuthorizationClient.java` | Rbac3AuthorizationClient | 维持旧 API 默认，新增可验证目标用途预算入口 | 共享及两个 Admin | Step 2 | PLAN-REQ-001, PLAN-REQ-002 | owning repo |
| CREATE | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/client/CurrentPermissionSnapshotTransport.java` | CurrentPermissionSnapshotTransport | 精确目标复用现有传递依赖 Reactor Netty HTTP 1.3.8，禁重试、重定向、代理，保留 JSSE/hostname | 共享及两个 Admin | Step 2 | PLAN-REQ-001, PLAN-REQ-002 | owning repo |
| MODIFY | `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/security/management/DdcAdminSecurityConfiguration.java` | DdcAdminSecurityConfiguration | 目标标记进原天枢 Servlet 安全链，保持原 IdP、审计与拒绝 | 共享及两个 Admin | Step 2 | PLAN-REQ-001, PLAN-REQ-002 | owning repo |
| MODIFY | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/registration/catalog/service/PermissionCatalogRoutedPostgresqlIT.java` | PermissionCatalogRoutedPostgresqlIT | 用现封存 ShardingSphere 5.5.3 和隔离 PostgreSQL 验证 JPA 批量事实读取 | 实现并隔离验证端到端修复 | Step 2 | PLAN-REQ-002 | Step 仓库负责人 |

## 6. Prerequisites, Constraints, and Plan Clarifications

原连接器、权限条目、候选租户和所有已应用迁移保持。任何测试只用网络隔离、回环 DNS/TLS/HTTP 夹具及随机独立 PG。基线天枢默认全套 5 fail/1 error 需独立旧回执做差分，不能掩盖候选回归。GAV 首选 Starter 0.0.4/两 Admin 0.0.3，以真实 Nexus vacant 为准。沿用上次 Maven/Harbor 真字节 source 锁和原 TiStarter 0.0.2 FULL 的 runtime/metadata 双证据。Spring 受限键为 egon.cola.platform.tianquan.jianshen.authorization.current-permission-read-timeout。缺省禁用，仅 Tian Admin 为 REQUEST/GET 目标 12 秒，原客户端全局默认不变。真实不可变 Tian Web JS index-CmCVz7Yq.js 读回固定默认 15000ms；TEST-002 分别验证原不可变外层配置、应用真实链与回环完整响应。完整旧入口浏览器运行仍留待新 B2。目标专用 Reactor Netty 当前运行 JAR 版本 1.3.8，来自既有守柄 Starter 的 WebFlux 传递图，不新增依赖或升级；现场默认 JDK25 MultiExchange 仍供原 5 秒路径。目标关闭 retry/redirect/proxy，保留 TLS 校验。12 秒上限同时受 14 秒外层子预算保护，为审计暂按 2 秒预留。此次 Nexus 受保护读回 16 个新坐标位置均为空，八个既有 OCI 已完成只读等价基线读回。剑身 clean producer 原 623 全绿，隔离 AuthorizationRuntimePostgresqlIT 原 14/15，既有 fenced checkpoint 夹具以 raw EntityTransaction 未进入 Spring 事务同步；按已确认仅改同一测试文件，使用原 JpaTransactionManager/TransactionTemplate 并保留原 token fence 断言。实现中必要的依赖、配置键和同意图测试路径按执行合同逐一补齐并 strict 校验；不扩大路径和权限语义。临时 harness 在工作区外运行和清理，Git 仅记录脱敏摘要。工作区无实际凭据或带密输出。

Plan Clarification PLAN-CLAR-003：用户精确签收的 12 秒作用于目标消费者的取票和完整 HTTP 接收。旧 TiStarter 0.0.2 没有受信 per-call budget 契约，保留原远端目录处理 15 秒及既有事务。12 秒到期只承诺本地取消 HTTP 等待/接收并停止继续处理，不宣称强制撤销正在远端执行的目录 HTTP 或 PG 语句。保留 pool=4、并发/过载回归和实时目录检查，不新增 wire Header、上下文复制或额外 SDK/Starter 发布。此澄清收敛五次报告的建议，避免实施计划把消费者取消扩大为无证据的下游硬承诺。

Plan Clarification PLAN-CLAR-004：现场同版本的 ShardingSphere 5.5.3 JDBC 实现对 `Connection.createArrayOf` 拒绝。批量事实查询沿现有 JPA 路径绑定一个由 Java Long 集合生成的文本值，SQL 以 `bigint[]` cast 解释。测试增加原生驱动路由、租户、时间与角色停用反例。剑身 Admin 叶 POM 延续既有 `0.0.2-20261127.005907-1` Outbox 版本，避免已发布 parent 的 `0.0.2-SNAPSHOT` 在外部解析时漂移。旧 parent 和 Outbox 坐标保持，部署安全边界无变化。

2026-12-03T11:41:08.867806Z，原 HTTPRoute 的 `/api` 落点为 `tianshu-admin-http-stable:18080`。10/10 实际已加载 Cilium Envoy 路由均省略 upstream `timeout`，`max_stream_duration.max_stream_duration=0s`。Envoy 对应缺省 upstream 15 秒并显式禁用该项 stream 最大时长。与已封存浏览器 15 秒相互独立。读回回执 SHA-256 `1f8834d2e502ac128f1a5a9db961dfe35b4ecc41421ac07450461248e52dfe3e`。 [Envoy HTTP route protocol](https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/route/v3/route_components.proto.html#envoy-v3-api-field-config-route-v3-routeaction-timeout)

Plan Clarification PLAN-CLAR-005：实际隔离夹具位于工作区外并已清理，使用 [隔离验证回执](../../../evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/isolated-validation.md) 记录源码、回环时延、PG 和实际全套比较。天枢 `permission-producer` 旧版和候选逐项匹配 7 fail／1 error／13 skip，候选新增回归通过。三个实施提交范围共 33 个路径（剑身 Starter 16、剑身 Admin 10、天枢 Admin 7）。额外针对 routed 历史三个夹具错误及满池拒绝的全部测试在隔离实例执行。本轮已有精确应用链和外层配置证明，实际旧入口浏览器接受仍归新 B2。

Plan Clarification PLAN-CLAR-006：正式剑身 Starter `0.0.4` 和两 Admin `0.0.3` 的 hosted／group POM 与 JAR 均由独立 reader 经 HTTPS 全字节下载后重算 SHA-256。桌面 SSH 链路中断后，两 Admin 的最终 Maven 大包和 OCI layer 的大包读回使用受控内网链路，验证 TLS、独立读身份和精确内容摘要。OCI 全层原始摘要、运行层解压 tar 与 config diff ID、实际 executable JAR 和 FULL／policy／metadata 均对账。归档的完整十镜[封存单](../../../evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/artifacts.json) SHA-256 `026ac472e58f9635106ed72e6191f352c00023849716973de77d46135c513335`。两个 Admin 除正式新版剑身 Starter 外其余嵌入库完整字节沿用，天枢旧 runtime Starter 保留原件与独立 FULL 编译见证。

## 7. Ordered File-by-file Implementation Steps

### Step 1 — 锁定合约和五次实测基线

- Requirements: PLAN-REQ-001, PLAN-REQ-002, PLAN-REQ-003, PLAN-REQ-004, PLAN-REQ-005, PLAN-REQ-006
- Dependencies: 用户已正式批准；现有报告与冻结状态可读。
- Baseline state: §6 已核基线及原业务行为。
- Observable outcome: 锁定合约和五次实测基线。
- End state: 该步精确回执通过并可供后续使用。
- Test-first gate: Not applicable — 先锁定来源与边界。
- Manual Checks: MC-ARCH-001, MC-REUSE-001, MC-DEP-001, MC-VALID-001, MC-SCOPE-001, MC-TEST-001, MC-BLOCKER-001
- Literal Rules: Rule 11
- Ordered files:

#### File 1 — `CREATE docs/egon/spec/2026-12-03-11-30-legacy-permission-snapshot-fix.md`

- Purpose: 锁定已批准的安全、时限、制品和环境门。
- Symbols: 2026-12-03-20-30-legacy-permission-snapshot-fix。
- Repository evidence: `docs/egon/spec/2026-12-03-11-30-legacy-permission-snapshot-fix.md` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 锁定已批准的安全、时限、制品和环境门。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 锁定已批准的安全、时限、制品和环境门。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 2 — `CREATE docs/egon/plans/2026-12-03-11-30-legacy-permission-snapshot-fix.md`

- Purpose: 记录确切基线、步骤、源码路径和验收来源。
- Symbols: 2026-12-03-20-30-legacy-permission-snapshot-fix。
- Repository evidence: `docs/egon/plans/2026-12-03-11-30-legacy-permission-snapshot-fix.md` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 记录确切基线、步骤、源码路径和验收来源。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 记录确切基线、步骤、源码路径和验收来源。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 3 — `CREATE evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/README.md`

- Purpose: 归档既有已脱敏授权链证据及可复核摘要。
- Symbols: README。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/README.md` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 归档既有已脱敏授权链证据及可复核摘要。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 归档既有已脱敏授权链证据及可复核摘要。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 4 — `CREATE evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/cluster-readonly-baseline.json`

- Purpose: 归档既有已脱敏授权链证据及可复核摘要。
- Symbols: cluster-readonly-baseline。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/cluster-readonly-baseline.json` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 归档既有已脱敏授权链证据及可复核摘要。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 归档既有已脱敏授权链证据及可复核摘要。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 5 — `CREATE evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/database-readonly-receipt.json`

- Purpose: 归档既有已脱敏授权链证据及可复核摘要。
- Symbols: database-readonly-receipt。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/database-readonly-receipt.json` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 归档既有已脱敏授权链证据及可复核摘要。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 归档既有已脱敏授权链证据及可复核摘要。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 6 — `CREATE evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/evidence-index.json`

- Purpose: 归档既有已脱敏授权链证据及可复核摘要。
- Symbols: evidence-index。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/evidence-index.json` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 归档既有已脱敏授权链证据及可复核摘要。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 归档既有已脱敏授权链证据及可复核摘要。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 7 — `CREATE evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/findings.json`

- Purpose: 归档既有已脱敏授权链证据及可复核摘要。
- Symbols: findings。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/findings.json` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 归档既有已脱敏授权链证据及可复核摘要。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 归档既有已脱敏授权链证据及可复核摘要。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 8 — `CREATE evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/response-trace.json`

- Purpose: 归档既有已脱敏授权链证据及可复核摘要。
- Symbols: response-trace。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/response-trace.json` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 归档既有已脱敏授权链证据及可复核摘要。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 归档既有已脱敏授权链证据及可复核摘要。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 9 — `CREATE evidence/pve-test/2026-12-03-legacy-tianshu-five-request/README.md`

- Purpose: 归档既有已脱敏授权链证据及可复核摘要。
- Symbols: README。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/README.md` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 归档既有已脱敏授权链证据及可复核摘要。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 归档既有已脱敏授权链证据及可复核摘要。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 10 — `CREATE evidence/pve-test/2026-12-03-legacy-tianshu-five-request/cluster-baseline.json`

- Purpose: 归档既有已脱敏授权链证据及可复核摘要。
- Symbols: cluster-baseline。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/cluster-baseline.json` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 归档既有已脱敏授权链证据及可复核摘要。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 归档既有已脱敏授权链证据及可复核摘要。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 11 — `CREATE evidence/pve-test/2026-12-03-legacy-tianshu-five-request/evidence-index.json`

- Purpose: 归档既有已脱敏授权链证据及可复核摘要。
- Symbols: evidence-index。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/evidence-index.json` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 归档既有已脱敏授权链证据及可复核摘要。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 归档既有已脱敏授权链证据及可复核摘要。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 12 — `CREATE evidence/pve-test/2026-12-03-legacy-tianshu-five-request/five-request-correlation.json`

- Purpose: 归档既有已脱敏授权链证据及可复核摘要。
- Symbols: five-request-correlation。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/five-request-correlation.json` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 归档既有已脱敏授权链证据及可复核摘要。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 归档既有已脱敏授权链证据及可复核摘要。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 13 — `CREATE evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-01.json`

- Purpose: 归档既有已脱敏授权链证据及可复核摘要。
- Symbols: request-01。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-01.json` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 归档既有已脱敏授权链证据及可复核摘要。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 归档既有已脱敏授权链证据及可复核摘要。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 14 — `CREATE evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-02.json`

- Purpose: 归档既有已脱敏授权链证据及可复核摘要。
- Symbols: request-02。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-02.json` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 归档既有已脱敏授权链证据及可复核摘要。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 归档既有已脱敏授权链证据及可复核摘要。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 15 — `CREATE evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-03.json`

- Purpose: 归档既有已脱敏授权链证据及可复核摘要。
- Symbols: request-03。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-03.json` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 归档既有已脱敏授权链证据及可复核摘要。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 归档既有已脱敏授权链证据及可复核摘要。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 16 — `CREATE evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-04.json`

- Purpose: 归档既有已脱敏授权链证据及可复核摘要。
- Symbols: request-04。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-04.json` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 归档既有已脱敏授权链证据及可复核摘要。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 归档既有已脱敏授权链证据及可复核摘要。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 17 — `CREATE evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-05.json`

- Purpose: 归档既有已脱敏授权链证据及可复核摘要。
- Symbols: request-05。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-05.json` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 归档既有已脱敏授权链证据及可复核摘要。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 归档既有已脱敏授权链证据及可复核摘要。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 18 — `CREATE evidence/pve-test/2026-12-03-legacy-tianshu-five-request/requests-validated.json`

- Purpose: 归档既有已脱敏授权链证据及可复核摘要。
- Symbols: requests-validated。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/requests-validated.json` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 归档既有已脱敏授权链证据及可复核摘要。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 归档既有已脱敏授权链证据及可复核摘要。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 19 — `CREATE evidence/pve-test/2026-12-03-legacy-tianshu-five-request/snapshot-path.md`

- Purpose: 归档既有已脱敏授权链证据及可复核摘要。
- Symbols: snapshot-path。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/snapshot-path.md` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 锁定合约和五次实测基线 的必要证据。
- Contract/signature changes: 归档既有已脱敏授权链证据及可复核摘要。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 归档既有已脱敏授权链证据及可复核摘要。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

- Validation working directory: platform-deploy，制品用私有干净 clone 与只读工具
- Verification command: python3 ../.agents/skills/stellar-enclosure-coding-writing-plan/scripts/validate_plan.py docs/egon/plans/2026-12-03-11-30-legacy-permission-snapshot-fix.md --strict，git diff --check
- Expected result: 对应的 §8 门槛可实际检查。
- Failure returns to: 精确职责文件或依赖证据，已提交发布保留。
- Completion criteria: 逐项验证通过，清洁 diff，独立 scope 及 commit 核验。
- Rollback: 撤回未发布代码必须限定本步，已封存坐标不可变；运行回退另签。
- Commit paths: `docs/egon/spec/2026-12-03-11-30-legacy-permission-snapshot-fix.md`, `docs/egon/plans/2026-12-03-11-30-legacy-permission-snapshot-fix.md`, `evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/README.md`, `evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/cluster-readonly-baseline.json`, `evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/database-readonly-receipt.json`, `evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/evidence-index.json`, `evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/findings.json`, `evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/response-trace.json`, `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/README.md`, `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/cluster-baseline.json`, `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/evidence-index.json`, `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/five-request-correlation.json`, `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-01.json`, `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-02.json`, `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-03.json`, `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-04.json`, `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/request-05.json`, `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/requests-validated.json`, `evidence/pve-test/2026-12-03-legacy-tianshu-five-request/snapshot-path.md`
- Commit: docs(authorization): lock approved legacy snapshot repair

### Step 2 — 实现并隔离验证端到端修复

- Requirements: PLAN-REQ-001, PLAN-REQ-002, PLAN-REQ-003, PLAN-REQ-004
- Dependencies: Step 1 已提交。Jian 两模块同 repo 分工；Tian 可并行预备，但必须消费通过验证的新本地 Starter。
- Baseline state: §6 已核基线及原业务行为。
- Observable outcome: 实现并隔离验证端到端修复。
- End state: 该步精确回执通过并可供后续使用。
- Test-first gate: Required — 现有双读、5 秒截止、多个资格查询可重现。
- Manual Checks: MC-ARCH-001, MC-REUSE-001, MC-DEP-001, MC-VALID-001, MC-SCOPE-001, MC-TEST-001, MC-BLOCKER-001, MC-NAME-001, MC-MODEL-001, MC-LOG-001, MC-BEAN-001, MC-UTIL-001, MC-JSON-001, MC-TIME-001, MC-CONFIG-001, MC-PATTERN-001
- Literal Rules: Rule 1, Rule 2, Rule 3, Rule 4, Rule 5, Rule 6, Rule 7, Rule 9, Rule 10, Rule 11
- Ordered files:

#### File 1 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/test/java/top/egon/cola/platform/tianquan/jianshen/starter/client/HttpRbac3AuthorizationClientTest.java`

- Purpose: RED 到期取票、实际半读 HTTP body、取消、无重试与默认 5 秒。
- Symbols: HttpRbac3AuthorizationClientTest。
- Repository evidence: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/test/java/top/egon/cola/platform/tianquan/jianshen/starter/client/HttpRbac3AuthorizationClientTest.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: RED 到期取票、实际半读 HTTP body、取消、无重试与默认 5 秒。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: RED 到期取票、实际半读 HTTP body、取消、无重试与默认 5 秒。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 2 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/test/java/top/egon/cola/platform/tianquan/jianshen/starter/security/Rbac3BearerAuthenticationFilterTest.java`

- Purpose: RED 独占旧路径与方法，其它处理和主体安全识别原样。
- Symbols: Rbac3BearerAuthenticationFilterTest。
- Repository evidence: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/test/java/top/egon/cola/platform/tianquan/jianshen/starter/security/Rbac3BearerAuthenticationFilterTest.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: RED 独占旧路径与方法，其它处理和主体安全识别原样。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: RED 独占旧路径与方法，其它处理和主体安全识别原样。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 3 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/iam/role/service/RoleEligibilityServiceTest.java`

- Purpose: RED 两个以上应用一批并保留全租户、空值和即时禁用。
- Symbols: RoleEligibilityServiceTest。
- Repository evidence: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/iam/role/service/RoleEligibilityServiceTest.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: RED 两个以上应用一批并保留全租户、空值和即时禁用。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: RED 两个以上应用一批并保留全租户、空值和即时禁用。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 4 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/catalog/PermissionRuntimeSnapshotRepositoryTest.java`

- Purpose: 与原查询结果等价，事务内目录失败拒绝。
- Symbols: PermissionRuntimeSnapshotRepositoryTest。
- Repository evidence: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/catalog/PermissionRuntimeSnapshotRepositoryTest.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 与原查询结果等价，事务内目录失败拒绝。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 与原查询结果等价，事务内目录失败拒绝。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 5 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/src/test/java/top/egon/cola/component/tianshu/admin/permission/DdcManagedUserRuntimeTest.java`

- Purpose: RED 连接原过滤器、方法 guard 和 Controller 确认恰一次、第二请求重验。
- Symbols: DdcManagedUserRuntimeTest。
- Repository evidence: `tianshu-service/stellar-enclosure-tianshu-admin/src/test/java/top/egon/cola/component/tianshu/admin/permission/DdcManagedUserRuntimeTest.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: RED 连接原过滤器、方法 guard 和 Controller 确认恰一次、第二请求重验。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: RED 连接原过滤器、方法 guard 和 Controller 确认恰一次、第二请求重验。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 6 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/catalog/AuthorizationRuntimePostgresqlIT.java`

- Purpose: 用随机隔离库证实查询等价和拒绝语义。
- Symbols: AuthorizationRuntimePostgresqlIT。
- Repository evidence: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/catalog/AuthorizationRuntimePostgresqlIT.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 用随机隔离库证实查询等价和拒绝语义。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 用随机隔离库证实查询等价和拒绝语义。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 7 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/activation/RoleActivationCandidateServiceTest.java`

- Purpose: 保持可选应用/DSD 真实回归。
- Symbols: RoleActivationCandidateServiceTest。
- Repository evidence: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/activation/RoleActivationCandidateServiceTest.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 保持可选应用/DSD 真实回归。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 保持可选应用/DSD 真实回归。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 8 — `CREATE tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/test/java/top/egon/cola/platform/tianquan/jianshen/starter/client/CurrentPermissionSnapshotTransportTest.java`

- Purpose: 精确目标取消、慢 body、TLS/hostname 失败和不会隐式再发请求。
- Symbols: CurrentPermissionSnapshotTransportTest。
- Repository evidence: 实际旧 JAR 依赖、精确 Servlet 路径、现有 Rbac3 stack 或同目录测试。
- Dependencies and consumers: 当前共享 Starter、Jian Admin 与 Tian 管理 API。
- Why now: 使目标时限或来源限制可精确验证。
- Contract/signature changes: 精确目标取消、慢 body、TLS/hostname 失败和不会隐式再发请求。
- Input/output and state mapping: 可信原请求、验证 user 与请求内剩余预算。
- Error and edge behavior: 不符合相应的入口、权限、TLS 或剩余时间即拒绝。
- Standards impact: MC-VALID-001、MC-LOG-001、MC-SCOPE-001、MC-TEST-001。
- Literal rule enforcement: Rule 11 保持 Spring 现有层与反向调用边界。
- Required change: 精确目标取消、慢 body、TLS/hostname 失败和不会隐式再发请求。
- Verification contribution: 目标消费者、默认行为及会话负例。
- After this file: 原入口接线及测试可验证。

#### File 9 — `CREATE tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/test/java/top/egon/cola/platform/tianquan/jianshen/starter/permission/CurrentPermissionReadFilterTest.java`

- Purpose: 标记只能由可信 REQUEST GET 固定 URI 和 manifest 键产生。
- Symbols: CurrentPermissionReadFilterTest。
- Repository evidence: 实际旧 JAR 依赖、精确 Servlet 路径、现有 Rbac3 stack 或同目录测试。
- Dependencies and consumers: 当前共享 Starter、Jian Admin 与 Tian 管理 API。
- Why now: 使目标时限或来源限制可精确验证。
- Contract/signature changes: 标记只能由可信 REQUEST GET 固定 URI 和 manifest 键产生。
- Input/output and state mapping: 可信原请求、验证 user 与请求内剩余预算。
- Error and edge behavior: 不符合相应的入口、权限、TLS 或剩余时间即拒绝。
- Standards impact: MC-VALID-001、MC-LOG-001、MC-SCOPE-001、MC-TEST-001。
- Literal rule enforcement: Rule 11 保持 Spring 现有层与反向调用边界。
- Required change: 标记只能由可信 REQUEST GET 固定 URI 和 manifest 键产生。
- Verification contribution: 目标消费者、默认行为及会话负例。
- After this file: 原入口接线及测试可验证。

#### File 10 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/autoconfigure/Rbac3StarterProperties.java`

- Purpose: 精确目标选择和 12 秒候选 config，默认不扩大。
- Symbols: Rbac3StarterProperties。
- Repository evidence: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/autoconfigure/Rbac3StarterProperties.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 精确目标选择和 12 秒候选 config，默认不扩大。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 精确目标选择和 12 秒候选 config，默认不扩大。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 11 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/autoconfigure/Rbac3StarterAutoConfiguration.java`

- Purpose: 在具名安全组件原构造注入生命周期实现目标能力。
- Symbols: Rbac3StarterAutoConfiguration。
- Repository evidence: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/autoconfigure/Rbac3StarterAutoConfiguration.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 在具名安全组件原构造注入生命周期实现目标能力。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 在具名安全组件原构造注入生命周期实现目标能力。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 12 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/client/HttpRbac3AuthorizationClient.java`

- Purpose: 严格一次单调预算涵盖取票及 HTTP body，过期取消并保留默认分支。
- Symbols: HttpRbac3AuthorizationClient。
- Repository evidence: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/client/HttpRbac3AuthorizationClient.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 严格一次单调预算涵盖取票及 HTTP body，过期取消并保留默认分支。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 严格一次单调预算涵盖取票及 HTTP body，过期取消并保留默认分支。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 13 — `CREATE tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/permission/CurrentPermissionReadFilter.java`

- Purpose: 在天枢授权链原位置选择精确目标，记单调开始时间及请求内可信标记。
- Symbols: CurrentPermissionReadFilter。
- Repository evidence: 实际旧 JAR 依赖、精确 Servlet 路径、现有 Rbac3 stack 或同目录测试。
- Dependencies and consumers: 当前共享 Starter、Jian Admin 与 Tian 管理 API。
- Why now: 使目标时限或来源限制可精确验证。
- Contract/signature changes: 在天枢授权链原位置选择精确目标，记单调开始时间及请求内可信标记。
- Input/output and state mapping: 可信原请求、验证 user 与请求内剩余预算。
- Error and edge behavior: 不符合相应的入口、权限、TLS 或剩余时间即拒绝。
- Standards impact: MC-VALID-001、MC-LOG-001、MC-SCOPE-001、MC-TEST-001。
- Literal rule enforcement: Rule 11 保持 Spring 现有层与反向调用边界。
- Required change: 在天枢授权链原位置选择精确目标，记单调开始时间及请求内可信标记。
- Verification contribution: 目标消费者、默认行为及会话负例。
- After this file: 原入口接线及测试可验证。

#### File 14 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/security/Rbac3UserDetailsLoader.java`

- Purpose: 在严格已认证目标分流时仍维持必要身份验证，延后单次快照到方法。
- Symbols: Rbac3UserDetailsLoader。
- Repository evidence: 实际旧 JAR 依赖、精确 Servlet 路径、现有 Rbac3 stack 或同目录测试。
- Dependencies and consumers: 当前共享 Starter、Jian Admin 与 Tian 管理 API。
- Why now: 使目标时限或来源限制可精确验证。
- Contract/signature changes: 在严格已认证目标分流时仍维持必要身份验证，延后单次快照到方法。
- Input/output and state mapping: 可信原请求、验证 user 与请求内剩余预算。
- Error and edge behavior: 不符合相应的入口、权限、TLS 或剩余时间即拒绝。
- Standards impact: MC-VALID-001、MC-LOG-001、MC-SCOPE-001、MC-TEST-001。
- Literal rule enforcement: Rule 11 保持 Spring 现有层与反向调用边界。
- Required change: 在严格已认证目标分流时仍维持必要身份验证，延后单次快照到方法。
- Verification contribution: 目标消费者、默认行为及会话负例。
- After this file: 原入口接线及测试可验证。

#### File 15 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/cache/AuthorizationSnapshotLoader.java`

- Purpose: 精确目标使用专门预算透传，保留默认加载和校验。
- Symbols: AuthorizationSnapshotLoader。
- Repository evidence: 实际旧 JAR 依赖、精确 Servlet 路径、现有 Rbac3 stack 或同目录测试。
- Dependencies and consumers: 当前共享 Starter、Jian Admin 与 Tian 管理 API。
- Why now: 使目标时限或来源限制可精确验证。
- Contract/signature changes: 精确目标使用专门预算透传，保留默认加载和校验。
- Input/output and state mapping: 可信原请求、验证 user 与请求内剩余预算。
- Error and edge behavior: 不符合相应的入口、权限、TLS 或剩余时间即拒绝。
- Standards impact: MC-VALID-001、MC-LOG-001、MC-SCOPE-001、MC-TEST-001。
- Literal rule enforcement: Rule 11 保持 Spring 现有层与反向调用边界。
- Required change: 精确目标使用专门预算透传，保留默认加载和校验。
- Verification contribution: 目标消费者、默认行为及会话负例。
- After this file: 原入口接线及测试可验证。

#### File 16 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/client/Rbac3AuthorizationClient.java`

- Purpose: 维持旧 API 默认，新增可验证目标用途预算入口。
- Symbols: Rbac3AuthorizationClient。
- Repository evidence: 实际旧 JAR 依赖、精确 Servlet 路径、现有 Rbac3 stack 或同目录测试。
- Dependencies and consumers: 当前共享 Starter、Jian Admin 与 Tian 管理 API。
- Why now: 使目标时限或来源限制可精确验证。
- Contract/signature changes: 维持旧 API 默认，新增可验证目标用途预算入口。
- Input/output and state mapping: 可信原请求、验证 user 与请求内剩余预算。
- Error and edge behavior: 不符合相应的入口、权限、TLS 或剩余时间即拒绝。
- Standards impact: MC-VALID-001、MC-LOG-001、MC-SCOPE-001、MC-TEST-001。
- Literal rule enforcement: Rule 11 保持 Spring 现有层与反向调用边界。
- Required change: 维持旧 API 默认，新增可验证目标用途预算入口。
- Verification contribution: 目标消费者、默认行为及会话负例。
- After this file: 原入口接线及测试可验证。

#### File 17 — `CREATE tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/client/CurrentPermissionSnapshotTransport.java`

- Purpose: 精确目标复用现有传递依赖 Reactor Netty HTTP 1.3.8，禁重试、重定向、代理，保留 JSSE/hostname。
- Symbols: CurrentPermissionSnapshotTransport。
- Repository evidence: 实际旧 JAR 依赖、精确 Servlet 路径、现有 Rbac3 stack 或同目录测试。
- Dependencies and consumers: 当前共享 Starter、Jian Admin 与 Tian 管理 API。
- Why now: 使目标时限或来源限制可精确验证。
- Contract/signature changes: 精确目标复用现有传递依赖 Reactor Netty HTTP 1.3.8，禁重试、重定向、代理，保留 JSSE/hostname。
- Input/output and state mapping: 可信原请求、验证 user 与请求内剩余预算。
- Error and edge behavior: 不符合相应的入口、权限、TLS 或剩余时间即拒绝。
- Standards impact: MC-VALID-001、MC-LOG-001、MC-SCOPE-001、MC-TEST-001。
- Literal rule enforcement: Rule 11 保持 Spring 现有层与反向调用边界。
- Required change: 精确目标复用现有传递依赖 Reactor Netty HTTP 1.3.8，禁重试、重定向、代理，保留 JSSE/hostname。
- Verification contribution: 目标消费者、默认行为及会话负例。
- After this file: 原入口接线及测试可验证。

#### File 18 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/security/management/DdcAdminSecurityConfiguration.java`

- Purpose: 目标标记进原天枢 Servlet 安全链，保持原 IdP、审计与拒绝。
- Symbols: DdcAdminSecurityConfiguration。
- Repository evidence: 实际旧 JAR 依赖、精确 Servlet 路径、现有 Rbac3 stack 或同目录测试。
- Dependencies and consumers: 当前共享 Starter、Jian Admin 与 Tian 管理 API。
- Why now: 使目标时限或来源限制可精确验证。
- Contract/signature changes: 目标标记进原天枢 Servlet 安全链，保持原 IdP、审计与拒绝。
- Input/output and state mapping: 可信原请求、验证 user 与请求内剩余预算。
- Error and edge behavior: 不符合相应的入口、权限、TLS 或剩余时间即拒绝。
- Standards impact: MC-VALID-001、MC-LOG-001、MC-SCOPE-001、MC-TEST-001。
- Literal rule enforcement: Rule 11 保持 Spring 现有层与反向调用边界。
- Required change: 目标标记进原天枢 Servlet 安全链，保持原 IdP、审计与拒绝。
- Verification contribution: 目标消费者、默认行为及会话负例。
- After this file: 原入口接线及测试可验证。

#### File 19 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/security/Rbac3BearerAuthenticationFilter.java`

- Purpose: 仅严格目标入口推迟即时授权快照到原方法 guard，保留可信认证。
- Symbols: Rbac3BearerAuthenticationFilter。
- Repository evidence: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/security/Rbac3BearerAuthenticationFilter.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 仅严格目标入口推迟即时授权快照到原方法 guard，保留可信认证。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 仅严格目标入口推迟即时授权快照到原方法 guard，保留可信认证。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 20 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/permission/PermissionExecutionGuard.java`

- Purpose: 固定真实方法安全检查获取同一请求的新鲜快照。
- Symbols: PermissionExecutionGuard。
- Repository evidence: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/permission/PermissionExecutionGuard.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 固定真实方法安全检查获取同一请求的新鲜快照。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 固定真实方法安全检查获取同一请求的新鲜快照。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 21 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/permission/CurrentEffectivePermissionView.java`

- Purpose: 响应仅使用方法授权完成的同份结果，下一请求重验。
- Symbols: CurrentEffectivePermissionView。
- Repository evidence: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/permission/CurrentEffectivePermissionView.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 响应仅使用方法授权完成的同份结果，下一请求重验。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 响应仅使用方法授权完成的同份结果，下一请求重验。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 22 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/iam/role/service/RoleEligibilityService.java`

- Purpose: 保留全租户资格及实时目录访问，用有界批量本地读取。
- Symbols: RoleEligibilityService。
- Repository evidence: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/iam/role/service/RoleEligibilityService.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 保留全租户资格及实时目录访问，用有界批量本地读取。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 保留全租户资格及实时目录访问，用有界批量本地读取。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 23 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/activation/repository/jpa/JpaRoleActivationFactRepository.java`

- Purpose: 替换逐应用读取，原角色图、DSD、继承和范围等价。
- Symbols: JpaRoleActivationFactRepository。
- Repository evidence: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/activation/repository/jpa/JpaRoleActivationFactRepository.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 替换逐应用读取，原角色图、DSD、继承和范围等价。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 替换逐应用读取，原角色图、DSD、继承和范围等价。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 24 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/catalog/PermissionRuntimeSnapshotRepository.java`

- Purpose: 保持锁、事务、资格和目录既有 15 秒处理约束，接入等价本地批量读取。
- Symbols: PermissionRuntimeSnapshotRepository。
- Repository evidence: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/catalog/PermissionRuntimeSnapshotRepository.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 保持锁、事务、资格和目录既有 15 秒处理约束，接入等价本地批量读取。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 保持锁、事务、资格和目录既有 15 秒处理约束，接入等价本地批量读取。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 25 — `CREATE tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/catalog/PermissionSnapshotStageMetrics.java`

- Purpose: 可枚举固定阶段和结果低基数记录，无认证或敏感消息。
- Symbols: PermissionSnapshotStageMetrics。
- Repository evidence: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/catalog/PermissionSnapshotStageMetrics.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 可枚举固定阶段和结果低基数记录，无认证或敏感消息。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 可枚举固定阶段和结果低基数记录，无认证或敏感消息。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 26 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/security/tenancy/DdcTenantContextFilter.java`

- Purpose: 目标从现已验证 HUMAN 和 proof 立租户范围，Header 继续严格校验。
- Symbols: DdcTenantContextFilter。
- Repository evidence: `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/security/tenancy/DdcTenantContextFilter.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 目标从现已验证 HUMAN 和 proof 立租户范围，Header 继续严格校验。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 目标从现已验证 HUMAN 和 proof 立租户范围，Header 继续严格校验。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 27 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/controller/DdcCurrentPermissionController.java`

- Purpose: 固定旧 manifest resource，原响应消费已校验快照。
- Symbols: DdcCurrentPermissionController。
- Repository evidence: `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/controller/DdcCurrentPermissionController.java` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 固定旧 manifest resource，原响应消费已校验快照。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 固定旧 manifest resource，原响应消费已校验快照。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 28 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/src/main/resources/application.yml`

- Purpose: 保持原 profile 树，新增消费者的明确受保护键。
- Symbols: application。
- Repository evidence: `tianshu-service/stellar-enclosure-tianshu-admin/src/main/resources/application.yml` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 保持原 profile 树，新增消费者的明确受保护键。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 保持原 profile 树，新增消费者的明确受保护键。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 29 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/src/main/resources/application-local.yml`

- Purpose: 同精确键结构，默认关闭特例。
- Symbols: application-local。
- Repository evidence: `tianshu-service/stellar-enclosure-tianshu-admin/src/main/resources/application-local.yml` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 同精确键结构，默认关闭特例。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 同精确键结构，默认关闭特例。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 30 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/pom.xml`

- Purpose: 仅该真实发布模块新版本 0.0.4。
- Symbols: pom。
- Repository evidence: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/pom.xml` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 仅该真实发布模块新版本 0.0.4。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 仅该真实发布模块新版本 0.0.4。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 31 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/pom.xml`

- Purpose: 新 Admin 0.0.3 并明确新 Starter，旧依赖 mediation 保持。
- Symbols: pom。
- Repository evidence: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/pom.xml` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 新 Admin 0.0.3 并明确新 Starter，旧依赖 mediation 保持。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 新 Admin 0.0.3 并明确新 Starter，旧依赖 mediation 保持。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 32 — `MODIFY tianshu-service/stellar-enclosure-tianshu-admin/pom.xml`

- Purpose: 新 Admin 0.0.3 并明确新 Starter，原天枢 0.0.2 runtime 每字节验证。
- Symbols: pom。
- Repository evidence: `tianshu-service/stellar-enclosure-tianshu-admin/pom.xml` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 新 Admin 0.0.3 并明确新 Starter，原天枢 0.0.2 runtime 每字节验证。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 新 Admin 0.0.3 并明确新 Starter，原天枢 0.0.2 runtime 每字节验证。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 33 — `CREATE evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/isolated-validation.md`

- Purpose: 记录真实过滤器应用链、回环线路、原生 PG、外层预算及全套历史差分。
- Symbols: isolated-validation。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/isolated-validation.md` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 实现并隔离验证端到端修复 的必要证据。
- Contract/signature changes: 记录真实过滤器应用链、回环线路、原生 PG、外层预算及全套历史差分。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 记录真实过滤器应用链、回环线路、原生 PG、外层预算及全套历史差分。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 34 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/registration/catalog/service/PermissionCatalogRoutedPostgresqlIT.java`

- Purpose: 验证封存 ShardingSphere 5.5.3 路由路径上的同一次批量读取。
- Symbols: PermissionCatalogRoutedPostgresqlIT。
- Repository evidence: 现有服务的 JDBC 驱动版本和隔离 PostgreSQL 路由夹具。
- Dependencies and consumers: 既有 ActivationFact JPA 实现和 Authorization runtime。
- Why now: 批量查询必须经过真实部署驱动，单独 PG 直连不能验证该路径。
- Contract/signature changes: 用现有事务路径绑定一个受控 Long 集合的 `bigint[]`。
- Input/output and state mapping: 全量角色事实映射，维持应用、租户和历史时点范围。
- Error and edge behavior: 禁用或时间范围不符的角色不可出现，租户错误应拒绝或为空。
- Standards impact: MC-DEP-001、MC-VALID-001、MC-TEST-001。
- Literal rule enforcement: Rule 11 保持现有 JPA 层以及参数化 SQL。
- Required change: 通过同版路由驱动和隔离 PostgreSQL 验证批量绑定及原有否决。
- Verification contribution: PostgreSQL routed integration gate，和直连 PG 的跨应用等价性共同验证。
- After this file: 能区分真实驱动兼容性与纯数据库等价性。

- Validation working directory: 对应拥有仓及工作区外独立编译／回环夹具目录
- Verification command: mvn -B -o -pl stellar-enclosure-tianquan-jianshen-starter,stellar-enclosure-tianquan-jianshen-admin -am -Dtest=HttpRbac3AuthorizationClientTest,Rbac3BearerAuthenticationFilterTest,RoleEligibilityServiceTest,PermissionRuntimeSnapshotRepositoryTest,AuthorizationRuntimePostgresqlIT,PermissionCatalogRoutedPostgresqlIT -Dsurefire.failIfNoSpecifiedTests=false test；天枢用独立新 Starter cache 执行 mvn -B -o -pl stellar-enclosure-tianshu-admin -am -Dtest=DdcManagedUserRuntimeTest -Dsurefire.failIfNoSpecifiedTests=false test；实际独立命令、隔离回环时间与 PostgreSQL 项目见该步收据
- Expected result: 对应的 §8 门槛可实际检查。
- Failure returns to: 精确职责文件或依赖证据，已提交发布保留。
- Completion criteria: 逐项验证通过，清洁 diff，独立 scope 及 commit 核验。
- Rollback: 撤回未发布代码必须限定本步，已封存坐标不可变；运行回退另签。
- Commit paths: `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/test/java/top/egon/cola/platform/tianquan/jianshen/starter/client/CurrentPermissionSnapshotTransportTest.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/test/java/top/egon/cola/platform/tianquan/jianshen/starter/permission/CurrentPermissionReadFilterTest.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/permission/CurrentPermissionReadFilter.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/security/Rbac3UserDetailsLoader.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/cache/AuthorizationSnapshotLoader.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/client/Rbac3AuthorizationClient.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/client/CurrentPermissionSnapshotTransport.java`, `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/security/management/DdcAdminSecurityConfiguration.java`, `evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/isolated-validation.md`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/test/java/top/egon/cola/platform/tianquan/jianshen/starter/client/HttpRbac3AuthorizationClientTest.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/test/java/top/egon/cola/platform/tianquan/jianshen/starter/security/Rbac3BearerAuthenticationFilterTest.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/iam/role/service/RoleEligibilityServiceTest.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/catalog/PermissionRuntimeSnapshotRepositoryTest.java`, `tianshu-service/stellar-enclosure-tianshu-admin/src/test/java/top/egon/cola/component/tianshu/admin/permission/DdcManagedUserRuntimeTest.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/catalog/AuthorizationRuntimePostgresqlIT.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/activation/RoleActivationCandidateServiceTest.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/autoconfigure/Rbac3StarterProperties.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/autoconfigure/Rbac3StarterAutoConfiguration.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/client/HttpRbac3AuthorizationClient.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/security/Rbac3BearerAuthenticationFilter.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/permission/PermissionExecutionGuard.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/src/main/java/top/egon/cola/platform/tianquan/jianshen/starter/permission/CurrentEffectivePermissionView.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/iam/role/service/RoleEligibilityService.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/activation/repository/jpa/JpaRoleActivationFactRepository.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/catalog/PermissionRuntimeSnapshotRepository.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/catalog/PermissionSnapshotStageMetrics.java`, `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/security/tenancy/DdcTenantContextFilter.java`, `tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/controller/DdcCurrentPermissionController.java`, `tianshu-service/stellar-enclosure-tianshu-admin/src/main/resources/application.yml`, `tianshu-service/stellar-enclosure-tianshu-admin/src/main/resources/application-local.yml`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-starter/pom.xml`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/pom.xml`, `tianshu-service/stellar-enclosure-tianshu-admin/pom.xml`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/registration/catalog/service/PermissionCatalogRoutedPostgresqlIT.java`
- Commit: fix(authorization): scope one snapshot and preserve bounded verification

### Step 3 — 构建封存两 Admin 和一个 Maven Starter

- Requirements: PLAN-REQ-005
- Dependencies: Step 2 精确源码与真实隔离验收通过；先发布 Starter 并回读两个仓库入口。
- Baseline state: §6 已核基线及原业务行为。
- Observable outcome: 构建封存两 Admin 和一个 Maven Starter。
- End state: 该步精确回执通过并可供后续使用。
- Test-first gate: Not applicable — 当前测试是不可变来路和精确字节。
- Manual Checks: MC-ARCH-001, MC-REUSE-001, MC-DEP-001, MC-VALID-001, MC-SCOPE-001, MC-TEST-001, MC-BLOCKER-001
- Literal Rules: Rule 11
- Ordered files:

#### File 1 — `GENERATED evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/artifacts.json`

- Purpose: 封存准确源码与 新 Starter、两 Admin Maven/FULL/OCI 及 8 复用 digest。
- Symbols: artifacts。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/artifacts.json` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 构建封存两 Admin 和一个 Maven Starter 的必要证据。
- Contract/signature changes: 封存准确源码与 新 Starter、两 Admin Maven/FULL/OCI 及 8 复用 digest。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 封存准确源码与 新 Starter、两 Admin Maven/FULL/OCI 及 8 复用 digest。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

- Validation working directory: platform-deploy，制品用私有干净 clone 与只读工具
- Verification command: mvn -B -s <保护设置> -Dmaven.repo.local=<私有NexusCache> -Ppermission-producer -pl <批准模块> clean verify；GitLab source、Nexus hosted/group、Harbor OCI 和实际 JAR 分别 SHA-256 对账
- Expected result: 对应的 §8 门槛可实际检查。
- Failure returns to: 精确职责文件或依赖证据，已提交发布保留。
- Completion criteria: 逐项验证通过，清洁 diff，独立 scope 及 commit 核验。
- Rollback: 撤回未发布代码必须限定本步，已封存坐标不可变；运行回退另签。
- Commit paths: `evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/artifacts.json`
- Commit: docs(authorization): attest two admin seals and new starter

### Step 4 — 渲染服务器预检并锁定下一 B2 冷热门

- Requirements: PLAN-REQ-002, PLAN-REQ-005, PLAN-REQ-006
- Dependencies: Step 3 两真实 digest 与八复用读回通过。
- Baseline state: §6 已核基线及原业务行为。
- Observable outcome: 渲染服务器预检并锁定下一 B2 冷热门。
- End state: 该步精确回执通过并可供后续使用。
- Test-first gate: Required — 原 renderer 不能输出精确批准 scope 参数。
- Manual Checks: MC-ARCH-001, MC-REUSE-001, MC-DEP-001, MC-VALID-001, MC-SCOPE-001, MC-TEST-001, MC-BLOCKER-001
- Literal Rules: Rule 11
- Ordered files:

#### File 1 — `MODIFY candidates/pve-test/tenant-ingress-phase4b-fix/test_render.py`

- Purpose: RED 指定目标键、12 秒范围、严格第三镜和 Gateway 无变化。
- Symbols: test_render。
- Repository evidence: `candidates/pve-test/tenant-ingress-phase4b-fix/test_render.py` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 渲染服务器预检并锁定下一 B2 冷热门 的必要证据。
- Contract/signature changes: RED 指定目标键、12 秒范围、严格第三镜和 Gateway 无变化。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: RED 指定目标键、12 秒范围、严格第三镜和 Gateway 无变化。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 2 — `MODIFY candidates/pve-test/tenant-ingress-phase4b-fix/parameters.template.json`

- Purpose: 受保护配置只为真实精确天枢 producer 写 12 秒。
- Symbols: parameters.template。
- Repository evidence: `candidates/pve-test/tenant-ingress-phase4b-fix/parameters.template.json` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 渲染服务器预检并锁定下一 B2 冷热门 的必要证据。
- Contract/signature changes: 受保护配置只为真实精确天枢 producer 写 12 秒。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 受保护配置只为真实精确天枢 producer 写 12 秒。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 3 — `MODIFY candidates/pve-test/tenant-ingress-phase4b-fix/render.py`

- Purpose: 保留原模板结构，映射确认后的精确键和两新 digest。
- Symbols: render。
- Repository evidence: `candidates/pve-test/tenant-ingress-phase4b-fix/render.py` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 渲染服务器预检并锁定下一 B2 冷热门 的必要证据。
- Contract/signature changes: 保留原模板结构，映射确认后的精确键和两新 digest。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 保留原模板结构，映射确认后的精确键和两新 digest。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 4 — `MODIFY candidates/pve-test/tenant-ingress-phase4b-fix/README.md`

- Purpose: 记准确配置和入口的失效机制及预检范围。
- Symbols: README。
- Repository evidence: `candidates/pve-test/tenant-ingress-phase4b-fix/README.md` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 渲染服务器预检并锁定下一 B2 冷热门 的必要证据。
- Contract/signature changes: 记准确配置和入口的失效机制及预检范围。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 记准确配置和入口的失效机制及预检范围。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 5 — `MODIFY evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/b2-confirmation.md`

- Purpose: 新两镜像及 B2 冷热验收新门的精确签收。
- Symbols: b2-confirmation。
- Repository evidence: `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/b2-confirmation.md` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 渲染服务器预检并锁定下一 B2 冷热门 的必要证据。
- Contract/signature changes: 新两镜像及 B2 冷热验收新门的精确签收。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 新两镜像及 B2 冷热验收新门的精确签收。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 6 — `MODIFY evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/b2-runbook.md`

- Purpose: 下轮 stable 及实际资格都完成后、创建新租户前验旧 5/5 与端到端余量。
- Symbols: b2-runbook。
- Repository evidence: `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/b2-runbook.md` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 渲染服务器预检并锁定下一 B2 冷热门 的必要证据。
- Contract/signature changes: 下轮 stable 及实际资格都完成后、创建新租户前验旧 5/5 与端到端余量。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 下轮 stable 及实际资格都完成后、创建新租户前验旧 5/5 与端到端余量。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 7 — `GENERATED evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/dry-run.json`

- Purpose: 记录真实接受/拒绝及因 Namespace 缺失的先决条件。
- Symbols: dry-run。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/dry-run.json` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 渲染服务器预检并锁定下一 B2 冷热门 的必要证据。
- Contract/signature changes: 记录真实接受/拒绝及因 Namespace 缺失的先决条件。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 记录真实接受/拒绝及因 Namespace 缺失的先决条件。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

#### File 8 — `CREATE evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/final-audit.md`

- Purpose: 记录原需求逐项实证、局限和新 B2 截止条件。
- Symbols: final-audit。
- Repository evidence: `evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/final-audit.md` 所在层及 §4.5 对应入口。
- Dependencies and consumers: 按 §4.6 当前分工及下游对象。
- Why now: 当前步骤建立 渲染服务器预检并锁定下一 B2 冷热门 的必要证据。
- Contract/signature changes: 记录原需求逐项实证、局限和新 B2 截止条件。
- Input/output and state mapping: 保持原请求、状态及回执含义，按精确范围传递经过验证的输入。
- Error and edge behavior: 未通过权威、期限、授权、来源或 CAS 时拒绝并保全。
- Standards impact: MC-VALID-001、MC-SCOPE-001、MC-TEST-001，保持原层。
- Literal rule enforcement: Rule 11 保持应用和持久边界，Java 文件还按 §4.8 独立审查。
- Required change: 记录原需求逐项实证、局限和新 B2 截止条件。
- Verification contribution: 当前步骤命令和 §8 目标对账。
- After this file: 当前职责已可独立纳入验收。

- Validation working directory: platform-deploy，制品用私有干净 clone 与只读工具
- Verification command: python3 -B -m unittest discover -s candidates/pve-test/tenant-ingress-phase4b-fix -p 'test_*.py'；python3 -B candidates/pve-test/tenant-ingress-phase4b-fix/preview.py --parameters <外部0600参数> --output-dir <新私有输出> --server-dry-run
- Expected result: 对应的 §8 门槛可实际检查。
- Failure returns to: 精确职责文件或依赖证据，已提交发布保留。
- Completion criteria: 逐项验证通过，清洁 diff，独立 scope 及 commit 核验。
- Rollback: 撤回未发布代码必须限定本步，已封存坐标不可变；运行回退另签。
- Commit paths: `candidates/pve-test/tenant-ingress-phase4b-fix/test_render.py`, `candidates/pve-test/tenant-ingress-phase4b-fix/parameters.template.json`, `candidates/pve-test/tenant-ingress-phase4b-fix/render.py`, `candidates/pve-test/tenant-ingress-phase4b-fix/README.md`, `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/b2-confirmation.md`, `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/b2-runbook.md`, `evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/dry-run.json`, `evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/final-audit.md`
- Commit: feat(deploy): preflight the legacy permission repair

## 8. Test, Validation, and Quality Gates

| Gate/order | Scope | Required result |
| --- | --- | --- |
| TEST-001 | 原认证、方法与响应 | 恰一次新鲜快照，下一请求撤销；错误路径/主体/issuer/header/资格/审计全部严格 |
| TEST-002 | deadline 与外层 | 客户端取票、排队与 HTTP/body 受同一局部预算保护；取消无重试；真实 15 秒外层 ≤14 秒，长阶段+1.5秒复核 |
| TEST-003 | 隔离 PG 与容量 | 全租户角色和 DSD 原样，批量结果等价、pool=4、普通并发/过载 |
| TEST-004 | 依赖字节与原兼容路径 | 新 Maven、两 Admin FULL/OCI、原八字节读回 |
| TEST-005 | 真实 Server Dry-Run | 当前实际 Gateway CAS 正反例和保护对象前后相等，六个 Namespace 先决条件单列 |
| TEST-006 | 另签 B2 | 冷/热 5/5 200，普通并发和实际稳定副本；外层至少余1秒、热单读取目标≤4秒，本轮待验证 |

## 9. Migration, Compatibility, Rollout, and Rollback

无入现场 DB、DDL、Gateway apply、Namespace 创建、Argo 操作、HPA 解冻、业务登录或旧入口切流。未来窗保持三库备份独立 SHA-256 读回、不用本机 Docker，原迁移次序和 120/180/240 控制。新旧资格和镜像必须同时对账。运行切换及回退只在另行批准的窗中执行。

## 10. Requirement-to-Step Traceability Matrix

| Requirement | Effective Spec section | Steps | Tests/gates |
| --- | --- | --- | --- |
| PLAN-REQ-001 | §1 | 1、2 | TEST-001 |
| PLAN-REQ-002 | §2 | 1、2、4 | TEST-002、TEST-006 |
| PLAN-REQ-003 | §3 | 1、2 | TEST-003 |
| PLAN-REQ-004 | §4 | 1、2 | TEST-001–003 |
| PLAN-REQ-005 | §5 | 1、3、4 | TEST-004–005 |
| PLAN-REQ-006 | §6 | 1、4 | TEST-005–006 |

## 11. Risks, Blockers, and User Decisions

用户已明确批准本轮实施。现场冷/热验证、新租户和所有正式部署属于后续 B2。12 秒设置须用封存外层测验证实际余量。空位占用须选新不可变值。若 CAS、部分发布、安全约束或隔离目标失败，保全证据，禁止强行覆盖。

## 12. Review and Acceptance

### 12.1 Original requirement fidelity

符合单次、局部时限与批量资格的用户范围。

### 12.2 Spec consistency

旧权限、原维护窗及阶段依赖不变。

### 12.3 Repository executability

现有三仓类型、依赖路径和候选工具可独立运行。

### 12.4 Test and release completeness

正式 Starter 与消费端复测通过，天枢 full APAC 八项历史失败与 13 跳过逐项有对照。两镜、八复用的封存和内网独立返回物已验证。9 项 renderer、10 项断线 owner 计划检查通过。执行 66 次真实 Server Dry-Run 请求，58 正向通过、2 CAS 预期拒绝、6 Namespace 条件待 B2。原七入口和冻结对象 UID/spec／Gateway RV 前后一致。 [验收与范围](../../../evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/final-audit.md)

### 12.5 Blocking Manual Check

| Check ID | Applicability | Status | Evidence | Finding | Required action/exception |
| --- | --- | --- | --- | --- | --- |
| MC-ARCH-001 | Applicable | PASS | 原三层与现有 Starter 方向 | 具体责任与证据分别记于 §7–8 | None |
| MC-REUSE-001 | Applicable | PASS | 原客户端、权限快照与 renderer | 具体责任与证据分别记于 §7–8 | None |
| MC-DEP-001 | Applicable | PASS | 原库，两个 Admin 消费一个新坐标 | 具体责任与证据分别记于 §7–8 | None |
| MC-NAME-001 | Applicable | PASS | 既有 Controller Service Repository 类型 | 具体责任与证据分别记于 §7–8 | None |
| MC-VALID-001 | Applicable | PASS | 原安全契约与负例 | 具体责任与证据分别记于 §7–8 | None |
| MC-MODEL-001 | Applicable | PASS | 现有身份及请求内快照 | 具体责任与证据分别记于 §7–8 | None |
| MC-CONVERT-001 | Not applicable | N/A | 未新增领域对象 Converter | 具体责任与证据分别记于 §7–8 | None |
| MC-LOG-001 | Applicable | PASS | 低基数固定阶段与原审计 | 具体责任与证据分别记于 §7–8 | None |
| MC-BEAN-001 | Applicable | PASS | 复用现有安全具名组件 | 具体责任与证据分别记于 §7–8 | None |
| MC-UTIL-001 | Applicable | PASS | 原 JDK 和 Spring/Egon | 具体责任与证据分别记于 §7–8 | None |
| MC-JSON-001 | Applicable | PASS | 旧错误响应形状与 Jackson | 具体责任与证据分别记于 §7–8 | None |
| MC-TIME-001 | Applicable | PASS | §4.9 时间表、实际 deadline | 具体责任与证据分别记于 §7–8 | None |
| MC-CONFIG-001 | Applicable | PASS | 原 profile 和精确候选参数 | 具体责任与证据分别记于 §7–8 | None |
| MC-PATTERN-001 | Applicable | PASS | 原过滤器至方法 guard 责任链 | 具体责任与证据分别记于 §7–8 | None |
| MC-SCOPE-001 | Applicable | PASS | 确切三仓路径及八旧镜 | 具体责任与证据分别记于 §7–8 | None |
| MC-TEST-001 | Applicable | PASS | §8 隔离及预检实测门 | 具体责任与证据分别记于 §7–8 | None |
| MC-BLOCKER-001 | Applicable | PASS | §11 批准且明确暂停点 | 具体责任与证据分别记于 §7–8 | None |

### 12.6 Final verdict

PASS — Ready for user review

本计划四步实施、制品封存及真实非持久预检完成。提交的 [预检回执](../../../evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/dry-run.json) 和 [现行 B2 放行单](../../../evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/b2-confirmation.md) 保留现场业务验收待签收状态。
