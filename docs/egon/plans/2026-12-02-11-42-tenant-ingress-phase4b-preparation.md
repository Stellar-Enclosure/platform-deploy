# 租户入口 Phase 4B 候选与执行清单准备

| Field | Value |
| --- | --- |
| Document | 2026-12-02-11-42-tenant-ingress-phase4b-preparation.md |
| Template Version | 6 |
| Status | Review |
| Created | 2026-12-02 11:42 America/Puerto_Rico |
| Updated | 2026-12-02 12:10 America/Puerto_Rico |
| Owner | Phase 4B 候选准备 |
| Repository | platform-deploy |
| Scope | Phase 4A 内的 pve-test 候选和离线验收 |
| Source Requirement | Phase 4A 第四项，准备 Phase 4B 变更清单及用户确认表 |
| Baseline Revision | 56f3b51ecd4f148350d73e05c2c1180e42285ba8 |
| Implements Spec | [租户入口契约](../spec/2026-12-02-tenant-ingress-phase0/contract.md) |
| Spec Status | Approved — Phase 1–3 交付已批准；当前仅授权 Phase 4A 源码、本机依赖与隔离验证，Phase 4B 未授权 |
| Spec Revision | 2026-12-02 11:25 America/Puerto_Rico 与 Phase 4A 实施附录 |
| Effective Specs | [租户入口契约](../spec/2026-12-02-tenant-ingress-phase0/contract.md), [Phase 4A 实施协议](../spec/2026-12-02-tenant-ingress-phase4a/contract.md), [Phase 3 前置手册](../../../evidence/pve-test/2026-12-02-tenant-ingress-phase3/phase4-prerequisites.md) |
| Depends On Plans | [Phase 3 交付计划](2026-12-02-03-35-tenant-ingress-phase3-delivery.md) |
| Supersedes | None |
| Superseded By | None |
| Related Plans | None |

## 1. Summary

新增独立候选目录，用受保护参数离线生成按顺序审阅的 4B Kubernetes 清单和 Gateway CAS 补丁，交付条件执行手册与环境确认表。4A 局部交付只产生本地工件和本地提交。

## 2. Target Spec and Effective Design

主契约 §2、§3、§4.2、§6/7 定义固定路由、共享端口、并行入口和验收。4A 附录 §1–6 定义独立 publisher、固定 HTTPS 权威和 ACK。Phase 3 手册 §1–5 规定本机依赖与数据库恢复顺序。两个阶段由用户明确分别放行。

本地渲染确认三个 wave 内的天枢、守柄、剑身、玉衡、瑶光 stable Deployment 用 app 和 stable release 选择，候选可复用其运行依赖但采用独立候选 `release` 和显式变体标签。Phase 1 的静态 renderer 可直接复用。天枢 18080 没有 TLS，独立候选以现有玉衡 `https-edge` 同模式监听 18443，精确代理两个无查询 POST 到同 Pod loopback，保留已有 SERVICE 认证。18128 仍只许网关，18129 仅用于 STARTUP 与发布器逐 Pod ACK。网关主人只合并一个 listener。`tenant-entry-publisher` 是独立无 Web / DB 的 exec.jar 子命令。

## 3. Effective Requirements and Acceptance

| Requirement | Source Spec section | Expected behavior | Observable acceptance |
| --- | --- | --- | --- |
| PLAN-REQ-001 | §2–3、4A P4A-08 | 准入、ReferenceGrant、专用 RBAC 及网关最小合并 | CAS 补丁只向 listeners 追加单项并保留现有观察值。 |
| PLAN-REQ-002 | §2.2、4A §3–4 | 静态和五个 receiver 以互斥 selector 并行，TLS 及发布者可安装 | 正向生成真实候选，保护旧 Service 不选中候选 Pod。 |
| PLAN-REQ-003 | §4.2、§6/7、Phase 3 手册 | 参数、恢复窗口、逐步验收可执行 | 空模板拒绝。给出维护、依赖、席位和 T01–T09 实际门槛。 |
| PLAN-REQ-004 | 用户4A边界与 P4A-07/08 | 保持旧代码、候选及既有证据 | 无环境写入、无新依赖，最终仅精确路径提交。 |

## 4. Implementation Strategy and Dependency Order

先使完整输入的生成测试对现有基线失败，然后锁定输入、准入和专用模板，接合离线 renderer。手册最后对齐实际 CLI 参数和输出文件。三个固定本地根供 `kubectl kustomize` 渲染，Phase 1 继续使用原 renderer。

### 4.5 Spec Simplicity and Implementation-necessity Audit

| Spec element | Spec necessity verdict/section | Current repository evidence | Direct/reuse alternative | Interaction/implementation cost | Plan decision |
| --- | --- | --- | --- | --- | --- |
| 分阶段候选 | P4A-08 | 固定 gateway-prerequisites，现有 Phase 1/2 候选 | 复用三 wave 与原前端 renderer | 一次本地输入校验及输出 | Reuse |
| HTTPS 权威 | 4A §2/4 | 18080固定HTTP；现有 yuheng https-edge 容器 | 复用现有 Nginx 非 root 探针和运行镜像，精确代理两路径 | 一个侧车及一个仅私有 Service | Implement |
| 准入/RBAC | 4A §1/3 | 普通 publisher role在另一 namespace | 新标识和窄 scope；应用校验 EndpointSlice / Route 自身 | 本地 Gateway API / Cilium 结构验证 | Implement |

### 4.6 Change-unit Dependency Matrix

| Change unit | Requirements | Proof/RED point | Prerequisites | Step |
| --- | --- | --- | --- | --- |
| 独立候选及手册 | PLAN-REQ-001, PLAN-REQ-002, PLAN-REQ-003, PLAN-REQ-004 | 先断言有效输入产生分阶段完整输出，现基线无入口 | 冻结模板、现有 rollout source 和 4A 协议 | Step 1 |

### 4.7 Java, Spring, and Egon-COLA Implementation Standards

Non-Java scope. N/A for runtime Java, Java profiles, data models and DDL sources. The candidate consumes existing applications via explicit manifest inputs and does not edit the implementations.

| Concern | Current repository evidence | Effective Spec decision | Planned implementation consequence | Owning Steps/checks |
| --- | --- | --- | --- | --- |
| Architecture and framework | Existing local Kubernetes overlay sources, no touched Java module | Operate existing roles through Kubernetes manifest references | No Java app, schema or source profile changes | Step 1 MC-ARCH-001 |
| Input and output validation | Prior local route CRD validation and web renderer | Reuse locked offline validation and candidate input ownership | Exact names, scope and no environment calls | Step 1 MC-VALID-001 |

| Need | Candidates inspected | Exact evidence | Fit/gap | Decision | Added dependency/custom code | Owning Step/check |
| --- | --- | --- | --- | --- | --- | --- |
| Three wave inputs and frozen templates | Existing kubectl kustomize and gateway prereq | Local render verifies five stable workload identities | Existing source covers runtime shape | Reuse | Existing Python pin and local assembly | Step 1 MC-REUSE-001 |
| Phase 1 path bundles and HTTPS authority | Prior renderer and actual wave-b nginx sidecar | Existing source includes static path image verification and fixed image/TLS startup shape | Need two new exact authority actions only | Reuse and configure | No runtime dependency artifact | Step 1 MC-DEP-001 |

### 4.8 User-mandated Java Rule Implementation Matrix

| Literal rule | Spec source | Repository evidence | Exact files and order | Implementation obligations | Validation gate | Steps | Status/blocker |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Rule 1 | P4A-08 | Java types absent | §5/7 | Java types absent | Offline and Git scope | Step 1 | N/A |
| Rule 2 | P4A-08 | Python local input gate only | §5/7 | Python local input gate only | Offline and Git scope | Step 1 | N/A |
| Rule 3 | P4A-08 | No Java models or converters | §5/7 | No Java models or converters | Offline and Git scope | Step 1 | N/A |
| Rule 4 | P4A-08 | No Java Bean | §5/7 | No Java Bean | Offline and Git scope | Step 1 | N/A |
| Rule 5 | P4A-08 | Existing offline Python dependencies only | §5/7 | Existing offline Python dependencies only | Offline and Git scope | Step 1 | N/A |
| Rule 6 | P4A-08 | Kubernetes YAML and JSON Patch only | §5/7 | Kubernetes YAML and JSON Patch only | Offline and Git scope | Step 1 | N/A |
| Rule 7 | P4A-08 | No existing Spring profile files changed | §5/7 | No existing Spring profile files changed | Offline and Git scope | Step 1 | N/A |
| Rule 9 | P4A-08 | Direct operator manifest assembly | §5/7 | Direct operator manifest assembly | Offline and Git scope | Step 1 | N/A |
| Rule 10 | P4A-08 | No business time change | §5/7 | No business time change | Offline and Git scope | Step 1 | N/A |
| Rule 11 | P4A-08 | Current deployment and application architecture preserved | §5/7 | Current deployment and application architecture preserved | Offline and Git scope | Step 1 | PASS |

### 4.9 Time semantics and conversion contract

Time contract: Not applicable

Reason: The runbook records approved maintenance windows and consumes existing lease timing. There is no application time or persistence behavior change here.

## 5. Change File Tree

- CREATE `candidates/pve-test/tenant-ingress-phase4b/test_render.py` — 离线候选功能验证
- CREATE `candidates/pve-test/tenant-ingress-phase4b/parameters.template.json` — 收敛受保护的环境输入
- CREATE `candidates/pve-test/tenant-ingress-phase4b/admission.template.yaml` — 固定专用 namespace 中的写入人和 Route 控制面
- CREATE `candidates/pve-test/tenant-ingress-phase4b/publisher.template.yaml` — 独立无数据库入口发布器的可审部署
- CREATE `candidates/pve-test/tenant-ingress-phase4b/render.py` — 生成独立分阶段候选、CAS listener 补丁和私有 desired
- CREATE `candidates/pve-test/tenant-ingress-phase4b/README.md` — 连接安装顺序、用户确认和恢复
- CREATE `docs/egon/plans/2026-12-02-11-42-tenant-ingress-phase4b-preparation.md` — 固定实施审查和实测证据

## 6. Prerequisites, Constraints, and Plan Clarifications

仓库已存在 Python 3、uv 离线缓存 PyYAML 6.0.4 / jsonschema 4.26.0、kubectl 与固定本地 Gateway/Cilium CRD。只有 `kubectl kustomize` 纯本地使用，输入固定为无远端资源的工作区 wave。候选专用的测试是该 subsystem 的永久 gate，不留下未决 scratch script。真实 Secrets、管理员 subject 和维护窗口存于工作区外。既有 Phase 1 未提交候选提供只读静态工件，父代理的契约和审查路径保持独立。

五个本地 stable Pod selector 均以 app 名加 stable release 组合，候选采用独立 release 及变体标签。瑶光 S3 网络策略原来仅匹配 stable release，候选为已批准目的地补精确许可。只从 EndpointSlice 直连 18129，Pod 证书 SAN 固定，不引入该端口的公网或 ClusterIP Service。天枢 18443 认真实 HTTPS，既有 18080 feed 例外仍适用原窄路径。旧应用 runtime 若需数据历史更新，由 4B 在维护窗对二进制和 topology 配套升级并保持旧站访问路径。

## 7. Ordered File-by-file Implementation Steps

### Step 1 — Prepare the candidate bundle and operator runbook

- Requirements: PLAN-REQ-001, PLAN-REQ-002, PLAN-REQ-003, PLAN-REQ-004
- Dependencies: Frozen Phase 0/2 source templates, Phase 1 static renderer, three pve-test wave overlays, approved Phase 3 maintenance handoff and Phase 4A appendix.
- Baseline state: platform-deploy 56f3b51 with no 4B bundle. Existing wave static rendering and pinned local CRDs are verified.
- Observable outcome: A complete synthetic input renders independently applicable candidate objects, a protected append-only gateway patch and two-tenant desired data with the 4B runbook.
- End state: One reviewed candidate directory, one bounded local commit and local evidence.
- Test-first gate: Required. Run candidate-output expectation before producer implementation and capture its missing behavior. Follow with the same focused candidates plus failure/recovery tests.
- Manual Checks: MC-ARCH-001, MC-REUSE-001, MC-DEP-001, MC-VALID-001, MC-UTIL-001, MC-JSON-001, MC-SCOPE-001, MC-TEST-001, MC-BLOCKER-001
- Literal Rules: Rule 11
- Ordered files:

#### File 1 — `CREATE candidates/pve-test/tenant-ingress-phase4b/test_render.py`

- Purpose: 离线候选功能验证。
- Symbols: TenantIngressPreparationTest and the synthetic Kubernetes/Gateway cases。
- Repository evidence: Phase 2 verify-routes.py pins existing Gateway API and Cilium schemas。
- Dependencies and consumers: renderer CLI、现有三 wave 和锁定 CRD。
- Why now: 在该候选的交付顺序建立 离线候选功能验证 的校验与依赖。
- Contract/signature changes: TenantIngressPreparationTest and the synthetic Kubernetes/Gateway cases 在本地候选范围内。
- Input/output and state mapping: 保留地址、合成 subject/digest，经完整渲染得到 Kubernetes、Gateway 补丁和私有 desired。
- Error and edge behavior: 先写成组正向断言；渲染器不存在时明确产生候选功能 RED。之后验证缺少参数、选中旧 workload、错误 listener 或不安全镜像均失败。
- Standards impact: MC-SCOPE-001 和 MC-TEST-001，按专用候选范围审阅文件及其结果。
- Literal rule enforcement: Rule 11，保留已经核对的原部署与应用结构边界。
- Required change: 离线候选功能验证，完成上述字段映射及边界处理。
- Verification contribution: TEST-001/002；测试留在候选目录作为永久验证入口。
- After this file: 离线候选功能验证 的本地路径已具备，按当前 Step 先行依赖推进。

#### File 2 — `CREATE candidates/pve-test/tenant-ingress-phase4b/parameters.template.json`

- Purpose: 收敛受保护的环境输入。
- Symbols: expectedContext、gateway、images、receivers、publisher、authority、tenants、maintenance。
- Repository evidence: Phase 3 §1–5 与 4A §3 确立 DB、S3、upstream 和 SERVICE 输入。
- Dependencies and consumers: render 校验器及 runbook。
- Why now: 在该候选的交付顺序建立 收敛受保护的环境输入 的校验与依赖。
- Contract/signature changes: expectedContext、gateway、images、receivers、publisher、authority、tenants、maintenance 在本地候选范围内。
- Input/output and state mapping: 固定测试租户 code、精确镜像仓和路径。所有真实可变值为空且在工作区外补齐，只描述 SecretRef/已受保护材料。
- Error and edge behavior: 拒绝未知键、空必填、明文密码字段、CIDR世界放行、可变镜像、重复或非固定 tenant code。
- Standards impact: MC-SCOPE-001 和 MC-TEST-001，按专用候选范围审阅文件及其结果。
- Literal rule enforcement: Rule 11，保留已经核对的原部署与应用结构边界。
- Required change: 收敛受保护的环境输入，完成上述字段映射及边界处理。
- Verification contribution: TEST-001 参数空模板拒绝，合成完整参数通过。
- After this file: 收敛受保护的环境输入 的本地路径已具备，按当前 Step 先行依赖推进。

#### File 3 — `CREATE candidates/pve-test/tenant-ingress-phase4b/admission.template.yaml`

- Purpose: 固定专用 namespace 中的写入人和 Route 控制面。
- Symbols: ValidatingAdmissionPolicy and Binding；CREATE、UPDATE、DELETE；FailurePolicy Fail、Deny。
- Repository evidence: Phase 0 固定 route 资源和 4A 受管 metadata；旧普通发布 Role 只读参考。
- Dependencies and consumers: 专用publisher SA、Gateway prerequisites 和4B API dry-run。
- Why now: 在该候选的交付顺序建立 固定专用 namespace 中的写入人和 Route 控制面 的校验与依赖。
- Contract/signature changes: ValidatingAdmissionPolicy and Binding；CREATE、UPDATE、DELETE；FailurePolicy Fail、Deny 在本地候选范围内。
- Input/output and state mapping: 精确 SA、固定 hostname/name/owner、仅固定 parent、allowlist backend namespace/name/port 与三强制 headers；CREATE 无 parentRefs。
- Error and edge behavior: 非指定 writer、未标记、漂移到其他 host/profile/后端、倒退 revision 或 fence 拒绝。当前不覆盖状态子资源。
- Standards impact: MC-SCOPE-001 和 MC-TEST-001，按专用候选范围审阅文件及其结果。
- Literal rule enforcement: Rule 11，保留已经核对的原部署与应用结构边界。
- Required change: 固定专用 namespace 中的写入人和 Route 控制面，完成上述字段映射及边界处理。
- Verification contribution: TEST-001 静态约束及冻结 route 对照。4B server dry-run 验证实际 CEL 编译。
- After this file: 固定专用 namespace 中的写入人和 Route 控制面 的本地路径已具备，按当前 Step 先行依赖推进。

#### File 4 — `CREATE candidates/pve-test/tenant-ingress-phase4b/publisher.template.yaml`

- Purpose: 独立无数据库入口发布器的可审部署。
- Symbols: yuheng-tenant-ingress-publisher Deployment、独立 SA，tenant-entry-publisher exec.jar 子命令。
- Repository evidence: wave-b/publisher.yaml 是普通有数据库模式；本候选使用独立子命令。
- Dependencies and consumers: render.py、已批准 IAM 投影、API token/CA、publisher properties。
- Why now: 在该候选的交付顺序建立 独立无数据库入口发布器的可审部署 的校验与依赖。
- Contract/signature changes: yuheng-tenant-ingress-publisher Deployment、独立 SA，tenant-entry-publisher exec.jar 子命令 在本地候选范围内。
- Input/output and state mapping: 默认零副本；固定镜像摘要、专用 projected 短期 Kube token、只读 Service credential 和 TLS 信任卷。
- Error and edge behavior: 不继承旧数据库、Redis、Outbox、Admin profile或 SA；无外部 Service、无宿主网或可写凭据。
- Standards impact: MC-SCOPE-001 和 MC-TEST-001，按专用候选范围审阅文件及其结果。
- Literal rule enforcement: Rule 11，保留已经核对的原部署与应用结构边界。
- Required change: 独立无数据库入口发布器的可审部署，完成上述字段映射及边界处理。
- Verification contribution: TEST-001 真实候选对象校验。
- After this file: 独立无数据库入口发布器的可审部署 的本地路径已具备，按当前 Step 先行依赖推进。

#### File 5 — `CREATE candidates/pve-test/tenant-ingress-phase4b/render.py`

- Purpose: 生成独立分阶段候选、CAS listener 补丁和私有 desired。
- Symbols: main、validate_parameters、render_bundle、render_gateway_patch、candidate_receivers、scoped_access。
- Repository evidence: 本地三 wave 产出五个唯一 stable Deployment，既有前端 render.py 和冻结 prereq 可复用。
- Dependencies and consumers: 仅本地 inputs、可选已保存 Gateway readback，不使用网络。
- Why now: 在该候选的交付顺序建立 生成独立分阶段候选、CAS listener 补丁和私有 desired 的校验与依赖。
- Contract/signature changes: main、validate_parameters、render_bundle、render_gateway_patch、candidate_receivers、scoped_access 在本地候选范围内。
- Input/output and state mapping: CLI --parameters PATH --output-dir PATH 可选 --gateway-baseline PATH。生成独立 selector 和 18128 服务、18129 PodDirect TLS启动、18443 天枢 exact POST 私有权威、四静态、RBAC/准入与单listener补丁。
- Error and edge behavior: 拒绝缺失、空或不匹配模板、旧 selector 交叉、覆盖现输出、错误 TLS/CIDR，网关补丁测试 UID/RV/class/listeners；路由对象由 publisher 接受，不由此脚本部署。
- Standards impact: MC-SCOPE-001 和 MC-TEST-001，按专用候选范围审阅文件及其结果。
- Literal rule enforcement: Rule 11，保留已经核对的原部署与应用结构边界。
- Required change: 生成独立分阶段候选、CAS listener 补丁和私有 desired，完成上述字段映射及边界处理。
- Verification contribution: TEST-001/002 工作区固定本地文件和出参验证。
- After this file: 生成独立分阶段候选、CAS listener 补丁和私有 desired 的本地路径已具备，按当前 Step 先行依赖推进。

#### File 6 — `CREATE candidates/pve-test/tenant-ingress-phase4b/README.md`

- Purpose: 连接安装顺序、用户确认和恢复。
- Symbols: 维护与制品、回执、兼容运行、T01–T09、故障与退出清单。
- Repository evidence: Phase 3 前置手册与 Phase 2 SDK 0.1.11 / React 0.1.5、P4A 协议与旧入口列表。
- Dependencies and consumers: 发布、数据库、网络、安全身份、S3 和权限负责人。
- Why now: 在该候选的交付顺序建立 连接安装顺序、用户确认和恢复 的校验与依赖。
- Contract/signature changes: 维护与制品、回执、兼容运行、T01–T09、故障与退出清单 在本地候选范围内。
- Input/output and state mapping: 阶段依次做好受保护环境基线、备份读回与恢复、制品、DDL、受兼容的 stable 运行、新平行候选、网关窄 merge、扩玉衡、受控开通和双租户验收。
- Error and edge behavior: 失败停步后原状态读回，入口撤销须先停止续租并排空。旧数据库历史回退只匹配整个恢复点；回执不泄露凭据。
- Standards impact: MC-SCOPE-001 和 MC-TEST-001，按专用候选范围审阅文件及其结果。
- Literal rule enforcement: Rule 11，保留已经核对的原部署与应用结构边界。
- Required change: 连接安装顺序、用户确认和恢复，完成上述字段映射及边界处理。
- Verification contribution: TEST-003 对照真实 CLI、路径、历史和待确认表。
- After this file: 连接安装顺序、用户确认和恢复 的本地路径已具备，按当前 Step 先行依赖推进。

#### File 7 — `CREATE docs/egon/plans/2026-12-02-11-42-tenant-ingress-phase4b-preparation.md`

- Purpose: 固定实施审查和实测证据。
- Symbols: 本 v6 文档、Step lock、验证回执。
- Repository evidence: 同仓 Phase 3 已完成的文档 Step。
- Dependencies and consumers: 父代理、实施与最终审查。
- Why now: 在该候选的交付顺序建立 固定实施审查和实测证据 的校验与依赖。
- Contract/signature changes: 本 v6 文档、Step lock、验证回执 在本地候选范围内。
- Input/output and state mapping: 步骤验证、精确路径和 scope。
- Error and edge behavior: 并行 ownership 保持独立。实施完成后追加已观察的验证结果。
- Standards impact: MC-SCOPE-001 和 MC-TEST-001，按专用候选范围审阅文件及其结果。
- Literal rule enforcement: Rule 11，保留已经核对的原部署与应用结构边界。
- Required change: 固定实施审查和实测证据，完成上述字段映射及边界处理。
- Verification contribution: TEST-003 strict v6 与路径检查。
- After this file: 固定实施审查和实测证据 的本地路径已具备，按当前 Step 先行依赖推进。

- Validation working directory: platform-deploy repository root.
- Verification command: `UV_CACHE_DIR=/tmp/stellar-phase0-uv-cache uv run --offline --with pyyaml==6.0.4 --with jsonschema==4.26.0 python candidates/pve-test/tenant-ingress-phase4b/test_render.py` and `python3 ../.agents/skills/stellar-enclosure-coding-writing-plan/scripts/validate_plan.py docs/egon/plans/2026-12-02-11-42-tenant-ingress-phase4b-preparation.md --strict`.
- Expected result: Initial missing-output case is red. Final offline tests pass and check assertions for CRD shape, TLS paths, safe output, Gateway CAS, scoped ownership, and no overlay path changes.
- Failure returns to: Inputs/test fixture, renderer's scope checks, or manifest contract as indicated by the failed test.
- Completion criteria: Offline checks, exact scope, durable instructions and a new local commit.
- Rollback: Revert only the local candidate preparation commit or discard local private render outputs.
- Commit paths: `candidates/pve-test/tenant-ingress-phase4b/test_render.py`, `candidates/pve-test/tenant-ingress-phase4b/parameters.template.json`, `candidates/pve-test/tenant-ingress-phase4b/admission.template.yaml`, `candidates/pve-test/tenant-ingress-phase4b/publisher.template.yaml`, `candidates/pve-test/tenant-ingress-phase4b/render.py`, `candidates/pve-test/tenant-ingress-phase4b/README.md`, `docs/egon/plans/2026-12-02-11-42-tenant-ingress-phase4b-preparation.md`.
- Commit: `docs(tenant-ingress): prepare controlled phase 4b rollout`

## 8. Test, Validation, and Quality Gates

| Test | Command/method and boundary | Expected result | Failure returns to |
| --- | --- | --- | --- |
| TEST-001 | Candidate offline suite with fixed local CRDs and local kustomize | Complete fixture shape and ports pass, malformed input fails before writing | Templates and renderer |
| TEST-002 | Same suite with local recorded Gateway fixture | Only one listener appended, strict readback CAS, conflict refusal | Gateway patch assembly |
| TEST-003 | Strict v6, Markdown relative links, diff check and explicit staged paths | Complete and path-limited scope with no old files | Plan, runbook and Git selection |

## 9. Migration, Compatibility, Rollout, and Rollback

这里只写运维说明。手册引用 Phase 3 按 owner 的受管迁移，再补天枢第15段同指纹 tail，按已提交源码确定历史 prefix CLI 路径。先备份读回并验证恢复后才允许维护。原 entry 和旧 token 兼容受运行门槛约束，回退只使用匹配的数据库历史和二进制，不在任意路由上手工倒退 R/fence。

## 10. Requirement-to-Step Traceability Matrix

| Requirement | Step | Gate |
| --- | --- | --- |
| PLAN-REQ-001 | 1 | TEST-001, TEST-002 |
| PLAN-REQ-002 | 1 | TEST-001 |
| PLAN-REQ-003 | 1 | TEST-001, TEST-003 |
| PLAN-REQ-004 | 1 | TEST-001, TEST-003 |

## 11. Risks, Blockers, and User Decisions

Kubernetes RBAC 无法按动态 label 限制 EndpointSlice list 或按未知 Pod UID 限制 get。精确准入由专用 namespace、固定 writer 与校验逻辑双重保证。4B 验证目标 API 的 CEL、网关 listener 证书与真实 peer、Kubelet 18129 来源、受保护 authority CA/SAN、DB 主库/窗口及 S3、两个租户各自确认真实 ACTIVE subject 和各 OAuth/权限目录元组。只有 Phase 4B 的明确授权可启用这些变更。

## 12. Review and Acceptance

### 12.5 Blocking Manual Check

| Check ID | Applicability | Status | Evidence | Finding | Required action/exception |
| --- | --- | --- | --- | --- | --- |
| MC-ARCH-001 | Applicable | PASS | Only candidate and runbook paths | Independent local verification | None |
| MC-REUSE-001 | Applicable | PASS | Three tested local kustomize inputs and existing Phase 1 renderer | Independent local verification | None |
| MC-DEP-001 | Applicable | PASS | Existing Python 3 and pinned offline packages | Independent local verification | None |
| MC-NAME-001 | Not applicable | N/A | No corresponding runtime Java or business boundary changes | Outside candidate source scope | None |
| MC-VALID-001 | Applicable | PASS | Strict parameter and rendered CRD tests | Independent local verification | None |
| MC-MODEL-001 | Not applicable | N/A | No corresponding runtime Java or business boundary changes | Outside candidate source scope | None |
| MC-CONVERT-001 | Not applicable | N/A | No corresponding runtime Java or business boundary changes | Outside candidate source scope | None |
| MC-LOG-001 | Not applicable | N/A | No corresponding runtime Java or business boundary changes | Outside candidate source scope | None |
| MC-BEAN-001 | Not applicable | N/A | No corresponding runtime Java or business boundary changes | Outside candidate source scope | None |
| MC-UTIL-001 | Applicable | PASS | Local CLI uses existing kube and Python validation | Independent local verification | None |
| MC-JSON-001 | Applicable | PASS | Exact private JSON and Kubernetes patch paths | Independent local verification | None |
| MC-TIME-001 | Not applicable | N/A | No corresponding runtime Java or business boundary changes | Outside candidate source scope | None |
| MC-CONFIG-001 | Not applicable | N/A | No corresponding runtime Java or business boundary changes | Outside candidate source scope | None |
| MC-PATTERN-001 | Not applicable | N/A | No corresponding runtime Java or business boundary changes | Outside candidate source scope | None |
| MC-SCOPE-001 | Applicable | PASS | Seven explicit paths, original candidates read only | Independent local verification | None |
| MC-TEST-001 | Applicable | PASS | Exact offline test phases and expected negative evidence | Independent local verification | None |
| MC-BLOCKER-001 | Applicable | PASS | Remaining real input and deployment authorization belong to phase 4B | Independent local verification | None |

### 12.6 Final verdict

PASS — Ready for user review

## Step 1 executed evidence

- RED reproduced before the renderer existed. Complete-bundle and protected Gateway patch tests failed on the absent entry point. The final sealed fixture suite passed all three groups, including eight unsafe-input/empty cases, Gateway append/idempotency/conflict checks, status-address readback, fixed local rendering of three waves, scoped roles, and locked Gateway API/Cilium CRD shape.
- The generated HTTPS authority configuration passed local `nginx -t` and a loopback TLS exercise with a generated DNS SAN and synthetic header. Both exact POSTs reached the fixture, GET returned 405, query forms returned 400, and an unrelated path returned 404.
- The 823 SHA-256 digests from the starting protection inventory matched after generation. The four protected frontend repositories kept their starting HEAD and worktree status. Relative runbook links and the strict v6 Plan validator passed. Candidate objects and runbook remain within the seven §7 paths.
- The build reads the previously verified Phase 1 static renderer and template. A fresh checkout requires that existing handoff separately. The Step commit records the completed Phase 4A preparation work. The Plan stays in Review with the primary Spec approval wording, and Phase 4B awaits separate authorization. Targets still require independently approved Phase 4B validation, including actual API/CEL, Cilium, kubelet, certificate, capacity, DB, DNS, S3 and two real tenants.

### Step 1 corrective verification for the existing SERVICE token path

The narrow OAuth client uses the managed TOKEN binding for a projected credential. A local review found that the initial bundle restricted arbitrary 443 destinations but omitted the existing stable Shoubing token Service on TCP 18120. The candidate now derives the endpoint selector and port from `overlays/pve-test/shared/backend-services.yaml`, adds matched publisher-SA egress and stable-backend ingress, and retains the prior ingress default behavior for the stable workload. The original overlay stays read-only. The protected input no longer exposes a generic token destination list, and its Gateway list is capped at the publisher's 16-address limit.

- RED reproduced before changing the renderer. The new test could not find the 18120 egress rule in the generated candidate.
- GREEN verifies the exact stable selector and port on both sides, source namespace/workload/ServiceAccount labels, Gateway-only 443 CIDRs, and rejection of arbitrary token addresses and oversized Gateway lists.
- The runbook identifies the required projected registration, fixed TOKEN POST binding per audience, actual stable Service, and running-cluster allow/deny checks. No policy or credential was applied to pve-test in this step.
