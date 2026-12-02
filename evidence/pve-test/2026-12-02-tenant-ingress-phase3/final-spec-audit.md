# Phase 3 独立契约符合性审查

审查范围为用户批准的 Phase 3 源码、本机依赖和隔离 PostgreSQL。实际集群、Gateway、多 Pod、S3、后端制品发布及切流已由用户明确安排在 Phase 4。最终代码SHA以同目录交付清单为准；当前本地要求和门槛已全部关闭。

主依据：[Phase 0 契约 §4.2、§5、§5.1、§6/7](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase0/contract.md)。提交和精确文件见 [repository-delivery.json](repository-delivery.json)，每个执行选择器、结果与证据边界见 [test-results.json](test-results.json)。所有实现维持既有三层结构。没有增加 DDD 模块、会话存储或第二套 Outbox runner。

## 单项要求与证据

| ID | 来源与预期 | 最终代码/提交证据 | 验证与边界 | 判定 |
| --- | --- | --- | --- | --- |
| P3-01 | §5 固定 scope，仅专用权限和已验证控制 owner 可读写 | `6bd91ea`；`DdcTenantIngressAccessPolicy`、配置/任务/版本/缓存/Facade 和元数据入口 | 真实安全链、SQL 分页前过滤与 Java 旁路负向用例，权限 producer 81 项及 artifact 校验 | Satisfied |
| P3-02 | §5 普通权限不可通过详情/预览/保存/发布/回滚/删除/重放/解绑绕过 | Scope guard 与普通 native discriminator、direct reconcile 两层排除 | 基线 scope 与两条 native 路径均捕获真实 RED；候选回归和现有接口用例通过 | Satisfied |
| P3-03 | §5 冻结 Draft-07 全结构和 YAML 安全/数量/深度 | `0b06f61`；固定 checksum Schema、`DdcTenantIngressDocumentValidator` | 实际 networknt 2.0.5、Jackson 2.21.7、SnakeYAML 2.6；72 项；外部 URI/自定义 tag/alias/多文档/重复/合并键拒绝 | Satisfied |
| P3-04 | §5 省略 pending/disabled 旧项必须 409 且零副作用 | `DdcTenantIngressPublicationService` 读取 accepted head、持久 origins | 实际 MP/PRIMARY/Outbox T08 完整行集比较，无 owner 执行 | Satisfied |
| P3-05 | §5 code、host、auth-host、模式及身份绑定永久且冲突拒绝 | `7f71259`；永久意图唯一键、不可变触发器、requestedAdoptId 及 origin | 实际 PG 跨控制数据归属并发唯一/交叉 Host 冲突、Foreign reservation writer 409 和同事务回退 | Satisfied |
| P3-06 | §4.2/5.1 desired/R、规范输入及摘要、任务和事件同一物理事务 | `ac67cc3`、`af84458`；管理 material text 与版本存储 envelope 分离 | 真实 Outbox 第二条 INSERT 故障证明首条事件、配置、意图、任务与审计一起回滚；数字/字符串 schemaVersion 历史边界验证 | Satisfied |
| P3-07 | §5 create/adopt 不自行按同码接管，不重置 adopted 身份/成员 | 守柄 `9f5e7f8` owner ledger、ACTIVE 主体及受保护 caller/template | 实际 MP LOCAL/RSA 与隔离 owner 事务，复用工单/冲突/回退；既有 SERVICE 数据不修改 | Satisfied |
| P3-08 | §5.1 原工单未执行被新 R 替代仍保持原始归属 | `38b4103` immutable original command + ORIGIN_IDENTITY | T08 实际冻结 origin、旧提示与新提示受控交错、在途旧回执不附加/封存新 head | Satisfied |
| P3-09 | §5.1 外部 HTTP 位于 SQL 事务外，change/code/step 幂等 | `DdcTenantIngressProvisioningService` 持久 begin/action/finish 流程 | 实际事务 flag、真实 MP 与不同 code 部分失败、成功回执复用；未知外部提交保留相同 owner 幂等键 | Satisfied |
| P3-10 | §5.1 剑身只给目标租户/应用限定模板，adopt 保持且撤销不自动重授 | 剑身 `82a4708`；目标 ACTIVE catalog、PUBLIC/LOW、origin/app 永久成功回执 | 53 聚焦及实际 PG，角色范围/许可/活动目录与撤销后重试；JPA+同库 JDBC Outbox 夹具，不冒充部署 MP 联调 | Satisfied |
| P3-11 | §5.1 授权证明须绑定实际完成的应用集合 | 守柄 `4d59a5f` + 剑身 `9bef827`；同 caller/origin/commandDigest、IDENTITY 和 CLIENTS、准确 apps | 原 missing-app/identity-only 与 subset/different-app RED；真实 PG 拒绝错误集合；成功响应结构保持，200 表示请求集合已核验 | Satisfied |
| P3-12 | §4.2 停用递增 fence，停止所有旧 R 续租；回滚只更高 R | accepted transaction + management fence + Phase 2 authoritative feed | 实际 T08：先标记历史 SERVING 作为夹具初始态，再经真正停用使旧租约 REVOKED；实际 rollback 仅草稿，后续 publish 更高 R | Satisfied |
| P3-13 | §5.1 仅当前失败 desired 显式重试 | `af0bb42`；attempt CAS、FAILED 步骤同事务重置后再 enqueue | 真实健康 code 先完成仍能恢复失败 code；新 attempt Outbox 失败时所有重置回滚；旧 attempt 被拒 | Satisfied |
| P3-14 | §4.2 runtime material 必须真实 ID 且完整 codec/digest | `365bbe9` material factory 与 `38b4103` seal+READY+prepared hint | 实际 Phase 2 codec、loopback TLS；T08 注入 PREPARED hint INSERT 故障证明快照/READY 回滚、成功外部回执保留，重放恢复 | Satisfied |
| P3-15 | §5 不提前 SUCCESS、SERVING；保留 configs/publish-tasks DTO | 独立 TENANT_INGRESS discriminator 与 `DdcTenantIngressTaskProjection` | 所有本地任务停留 PUBLISHING/FAILED；targets 从真实步骤投影，持久 evidence.targets 空以保留原 32 workload 限制；无 Pod/Deployment 伪证据 | Satisfied |
| P3-16 | §4.2 实际 worker 消费，Admin 只用于 enqueue 校验 | `4a13e4a`；Publisher lite imports、受保护投影 SERVICE 客户端 | 实际 PostgreSQL Publisher 上下文、开关/错 issuer/缺 projection、实际 poller 消息 SUCCEEDED；Admin 两种 claim 都排除本通道 | Satisfied |
| P3-17 | §4.2 同一配置 owner 驱动发布、worker、feed 验证/启动/PRIMARY | `76fb39a`；同 prefix/key 两属性绑定与三个读入口 | 真实 HTTP 备用 owner/默认 owner 拒绝及实际 PRIMARY 两控制归属隔离；旧默认不变 | Satisfied |
| P3-18 | §4.2 完整租约并集至多1000，旧撤销行不被漏计 | `76fb39a` retained count、接受前/封存前同一容量边界 | 实际 PG retained1000/active0；新 R 拒绝且零写，满额同 R 重放与仅停用仍成功；Phase 4 负责排空/退役 | Satisfied |
| P3-19 | 用户要求附受管升级和备份/回退、构建顺序 | 天枢 managed CLI14、守柄 `c0df4e2` 双 history coordinator、剑身 IAM tail | 真 PG 和实际 JAR 的 P2/partial/current 重试、锁/CAS/未知提交，原历史 bytes/hash 保留；正式操作仅交接 | Satisfied |
| P3-20 | 名称从冻结 Schema 到身份库保留 Unicode 计数 | 天枢`f1beea1` + 守柄`9f5c928`；原command BO、私有DTO、IdentityTenantBO/PO | 实际RED后36/15 GREEN；128/200补充码点HTTP/PG精确保留，201拒绝零写入；Schema仍限制128、旧普通管理DTO保留原规则 | Satisfied |
| P3-21 | 用户要求保留四前端与候选，不推送、不发布、不部署 | [preservation.json](preservation.json)、原始620哈希、四 HEAD/status 与旧 dist | 只读复算通过；新来源在逐仓本地提交，未对部署数据库、K8s、镜像仓库或 Maven 发布执行写入 | Satisfied |

## 修正与证据演进

最终审查按实际缺陷补最小修正，保留原提交，没有改写历史。修正包括历史 manifest 的字符串 schemaVersion、显式 retry 的旧失败步骤重置、守柄既有库双 history 升级、应用集合证明、同一控制 owner、含撤销行的1000条容量、明确状态码以及 Unicode 名称计量。每个变化都有归属 Plan、实际失败依据或纯表示修正说明，以及单独本地提交。

原持久化与 worker 两份已批准的简版执行记录未满足最终统一 Plan 结构校验。`81a26ab` 已保留原实测和兼容链接，新v6 Plan通过当前strict门槛；不将该结果倒推为历史已通过统一格式校验。最后逐项执行21份规范Plan strict全通过；两份Superseded指针明确不作为活动Plan。

## 独立 Manual Check

以下逐行以最终代码路径、真实命令输出和提交差异复核，不直接复制各 Step 的预测结论。

| ID | 适用性 | 判定 | 当前最终证据与结论 |
| --- | --- | --- | --- |
| MC-ARCH-001 | Applicable | PASS | 三个 Admin 都保留已有 Controller/Service/Repository/Mapper；无新模块，worker 仍显式 lite import；新管理仓储复用 MP Starter。 |
| MC-REUSE-001 | Applicable | PASS | 固定 Schema/parser、canonical codec、现有 bounded SERVICE client、registry/MDC、MapStruct 与真实 TransactionalOutbox；仅明确引擎缺口新增两坐标。 |
| MC-DEP-001 | Applicable | PASS | 用户明确批准 networknt2.0.5+itu1.14.0；完整有效依赖集合差异仅此两项。Jackson/SnakeYAML 和既有 Jackson3 路径版本保持。 |
| MC-NAME-001 | Applicable | PASS | 新 BO/PO/Event/DTO/Result、Mapper/Repository/Service/Handler 和 CLI 角色清楚；不可变 CurrentVO 不持有 mutable task 跨 HTTP。 |
| MC-VALID-001 | Applicable | PASS | 原始入口Jakarta、固定Schema和owner事务校验；应用集合/备用owner实际拒绝与成功。最终Unicode36/15通过，实际HTTP、MP/PG128/200/201边界保持统一码点计量。 |
| MC-MODEL-001 | Applicable | PASS | mutable PO 使用 EgonModel/Lombok，immutable records 复制集合；永久技术键明确不可删除而不伪装普通软删业务唯一键。现有角色业务键由其 owner 管理。 |
| MC-CONVERT-001 | Applicable | PASS | 三个新增 PO→BO converter 都继承 BaseForwardConverter 并由 MapStruct 生成；现有配置/task converter 继续使用，协议解析没有新任意转换层。 |
| MC-LOG-001 | Applicable | PASS | 新业务组件 Slf4j，仅固定错误码/事件ID/失败类型；HTTP owner body、tokens、私钥和配置材料不进入最终回执。 |
| MC-BEAN-001 | Applicable | PASS | 稳定 Bean 名、final constructor injection、显式 Autowired/Lombok 和限定依赖；实际 Publisher 与配置绑定上下文启动通过。 |
| MC-UTIL-001 | Applicable | PASS | JDK、批准组件与现有 Validation Provider；没有额外 Schema 引擎、Redis权威、定时器或通用 outbox runner。 |
| MC-JSON-001 | Applicable | PASS | Boot Jackson2，input/runtime hash 分离，ID/R 字符串，六字段事件数值schema1，版本历史文本schema1；新 enum 码显式且旧 bytes 保真。 |
| MC-TIME-001 | Applicable | PASS | Instant/UTC Z 与 legacy LocalDateTime 的 ZoneOffset.UTC 显式转换；15s/5s/3s 既有租约预算不变；锁/HTTP budget 使用既有受控 Duration。 |
| MC-CONFIG-001 | Applicable | PASS | 原 profile 共享配置；owner key 单一并有默认，templates/callers/subjects/issuer/audiences/peer CIDR 参数化；开关默认关闭。 |
| MC-PATTERN-001 | Applicable | PASS | 固定 scope policy、持久步骤 pipeline、幂等 owner ledger、Outbox SPI 与分阶段历史状态/CAS；短交易与外部副作用顺序由实际 PG 故障验证。 |
| MC-SCOPE-001 | Applicable | PASS | 每次提交逐路径；620受保护文件和四前端保持；新 DDL仅追加一个各自 owner tail，历史SQL未重写。 |
| MC-TEST-001 | Applicable | PASS | 源码/HTTP/真实PG/JAR和故障实测见19组选择器；Unicode36/15和21规范Plan严格通过。原始SQL68份逐字节保持、23提交git show --check通过；保留620/Schema29/route204复算通过。不称全仓全量全绿。 |
| MC-BLOCKER-001 | Applicable | PASS | 21项本阶段要求Satisfied、其余16项MC和10项规则均PASS。当前本地门槛已关闭；真实环境按用户授权留在Phase4，未表述为已运行通过。 |

## 独立原编号规则

| Rule | 适用性 | 判定 | 当前最终证据 |
| --- | --- | --- | --- |
| Rule 1 | Applicable | PASS | 精确新增类型与已有 owner package/source清单，无多余 façade 或业务模块。 |
| Rule 2 | Applicable | PASS | 入口metadata与owner状态完整；最终原parser/factory/HTTP/真实UTF8PG及BO/PO分组校验36/15通过，128/200/201使用一致码点单位。 |
| Rule 3 | Applicable | PASS | mutable/immutable 角色分别建模；EgonModel/SuperBuilder/MapStruct 维持。 |
| Rule 4 | Applicable | PASS | named Slf4j beans 与编译后的构造注入在实际 Spring 上下文解析成功。 |
| Rule 5 | Applicable | PASS | JDK/既有基础库/Validation Provider 及用户批准的引擎，无越界依赖。 |
| Rule 6 | Applicable | PASS | Step/Outcome/Caller context、PUBLIC/LOW、入口发布状态均显式固定码；JSON/SQL实际读回及原指纹 bytes 相同。未扩展修改旧共享枚举。 |
| Rule 7 | Applicable | PASS | 同一键和默认值，在真正属性绑定、安全链和主库读取中一致。 |
| Rule 9 | Applicable | PASS | 真实需变更的 owner/state/transaction 行为由持久 pipeline/receipt/CAS 与既有交付模式表达。 |
| Rule 10 | Applicable | PASS | 新代码 java.time；旧 Token/兼容调用的旧日期类型沿用现有边界，不新写日期策略。 |
| Rule 11 | Applicable | PASS | 原传统分层，Egon MP 和 managed-DDL 追加脚本，CQE经现有 Outbox同 PRIMARY；恒久键与普通软删的语义分开。 |

## 验证限制与 Phase 4

天枢 T08 的业务数据库、MP、LOCAL事务、受管脚本和 TransactionalOutbox 是真实执行；跨服务身份和授权响应是明确的端口契约夹具。守柄另有真实 MP/PostgreSQL/RSA 运行，剑身另有原 JPA事务和同库JDBC Outbox测试。它们证明各自本地边界，不证明真实跨进程 SERVICE、网络、集群或对象存储联调。

全量测试不宣称全绿：天枢较广权限 producer 的 SI FIELD 元数据治理、旧权限总数断言，以及 Phase2已报告的守柄 schema列表断言，均保留其独立基线证据。当前入口专项、实际 producer artifact 检查和本阶段各选择器结果另外列示。将其解释为所有 runtime 已通过是不正确的。

Phase 4 待用户放行后再执行：真实数据库恢复件升级/读回，protected TLS/凭据/目录资格，固定模板 Route 发布器、实际探测和所有副本 ACK、DNS/Cilium/Envoy headers、OIDC popup/iframe、新旧 SERVICE/入口、S3头像与跨租户负向、断控制面/乱序/扩缩容。PREPARED 与技术 Outbox SUCCEEDED 都不表示任务 SUCCESS。详见 [Phase 4 前置清单](phase4-prerequisites.md)。

## 最终判定

PASS — Implementation conforms to the effective Specs。此判定限定用户批准的Phase3源码和隔离验证，不包含Phase4真实部署、网关、跨进程、多副本或S3验收。

## 最终可重查门槛及临时验证产物

`verify-delivery.py` 已重放相同Phase2校验来源，保护620份文件与四前端HEAD/status/dist；29项Schema/语义、12条HTTPRoute和204个匹配用例通过。23个后端提交逐个`git show --check`通过；68份原SQL逐字节不变；仅批准的天枢Admin POM变化。21份当前规范Plan严格通过，精确命令/输出存于`test-results.json.finalGates`。

功能验证夹具已成为各owner仓库正式测试。一次性归档、隔离数据库与凭据文件在各自owner验证完成后删除并停止监听；保留的临时脱敏日志用于回执核对。可重放的保护/离线契约校验已提升为本目录`verify-delivery.py`。仓库`scripts/work/`未留下本阶段待定脚本，未以临时程序替代生产runner。

## 步骤与提交对账

所有条目状态为Committed，精确文件路径由同目录`repository-delivery.json.repositories.*.localCommits[].paths`逐项给出；逐条运行证据映射到本节Plan和`test-results.json`。文档规范化只重查格式/历史/链接，未重跑运行用例。

| 仓库 | 本地提交 | 步骤 | 归属Plan |
| --- | --- | --- | --- |
| `tianshu-service` | `6bd91ea` | feat(tianshu): isolate tenant ingress control scope | [2026-12-02-01-52-tenant-ingress-phase3-scope.md](../../../../tianshu-service/docs/egon/plan/2026-12-02-01-52-tenant-ingress-phase3-scope.md) |
| `tianshu-service` | `0b06f61` | feat(ingress): validate and freeze tenant ingress documents | [2026-12-02-02-20-tenant-ingress-phase3-intake.md](../../../../tianshu-service/docs/egon/plan/2026-12-02-02-20-tenant-ingress-phase3-intake.md) |
| `tianshu-service` | `7f71259` | feat(tianshu): persist tenant ingress management progress | [2026-12-02-04-00-tenant-ingress-phase3-persistence.md](../../../../tianshu-service/docs/egon/plan/2026-12-02-04-00-tenant-ingress-phase3-persistence.md) |
| `tianshu-service` | `365bbe9` | feat(ingress): prepare verified owner provisioning and runtime material | [2026-12-02-02-25-tenant-ingress-phase3-owner-material.md](../../../../tianshu-service/docs/egon/plan/2026-12-02-02-25-tenant-ingress-phase3-owner-material.md) |
| `tianshu-service` | `ac67cc3` | feat(tianshu): accept tenant ingress desired revisions | [2026-12-02-02-29-tenant-ingress-phase3-publication.md](../../../../tianshu-service/docs/egon/plan/2026-12-02-02-29-tenant-ingress-phase3-publication.md) |
| `tianshu-service` | `af84458` | fix(tianshu): match ingress version manifest storage shape | [2026-12-02-03-08-tenant-ingress-phase3-version-manifest.md](../../../../tianshu-service/docs/egon/plan/2026-12-02-03-08-tenant-ingress-phase3-version-manifest.md) |
| `tianshu-service` | `af0bb42` | fix(tianshu): reset failed ingress steps before retry delivery | [2026-12-02-03-12-tenant-ingress-phase3-retry-attempt.md](../../../../tianshu-service/docs/egon/plan/2026-12-02-03-12-tenant-ingress-phase3-retry-attempt.md) |
| `tianshu-service` | `38b4103` | feat(tianshu): reconcile tenant ingress provisioning durably | [2026-12-02-02-41-tenant-ingress-phase3-orchestration.md](../../../../tianshu-service/docs/egon/plan/2026-12-02-02-41-tenant-ingress-phase3-orchestration.md) |
| `tianshu-service` | `4a13e4a` | feat(tianshu): wire tenant ingress config publisher worker | [2026-12-02-04-00-tenant-ingress-phase3-worker.md](../../../../tianshu-service/docs/egon/plan/2026-12-02-04-00-tenant-ingress-phase3-worker.md) |
| `tianshu-service` | `6a6eaa4` | test(ingress): verify tenant ingress workflow on PostgreSQL | [2026-12-02-02-58-tenant-ingress-phase3-t08-persistence.md](../../../../tianshu-service/docs/egon/plan/2026-12-02-02-58-tenant-ingress-phase3-t08-persistence.md) |
| `tianshu-service` | `42234f4` | docs(tianshu): record approved ingress schema dependency | 批准依赖记录；仅文档 |
| `tianshu-service` | `76fb39a` | fix(tianshu): align tenant ingress lease authority and capacity | [2026-12-02-03-41-tenant-ingress-phase3-feed-corrections.md](../../../../tianshu-service/docs/egon/plan/2026-12-02-03-41-tenant-ingress-phase3-feed-corrections.md) |
| `tianshu-service` | `bd9901b` | fix(tianshu): pin tenant ingress publication codes | [2026-12-02-03-41-tenant-ingress-phase3-feed-corrections.md](../../../../tianshu-service/docs/egon/plan/2026-12-02-03-41-tenant-ingress-phase3-feed-corrections.md) |
| `tianshu-service` | `f1beea1` | fix(tianshu): count ingress tenant names by Unicode code points | [2026-12-02-03-55-tenant-ingress-unicode-command.md](../../../../tianshu-service/docs/egon/plan/2026-12-02-03-55-tenant-ingress-unicode-command.md) |
| `tianshu-service` | `81a26ab` | docs(tianshu): normalize tenant ingress implementation plans | [2026-12-02-04-00-tenant-ingress-phase3-persistence.md](../../../../tianshu-service/docs/egon/plan/2026-12-02-04-00-tenant-ingress-phase3-persistence.md) · [2026-12-02-04-00-tenant-ingress-phase3-worker.md](../../../../tianshu-service/docs/egon/plan/2026-12-02-04-00-tenant-ingress-phase3-worker.md) |
| `tianquan-shoubing-service` | `9f5e7f8` | feat(ingress): provision tenant identity and human OAuth at the owner | [2026-12-02-01-55-tenant-ingress-phase3-identity.md](../../../../tianquan-shoubing-service/docs/egon/plans/2026-12-02-01-55-tenant-ingress-phase3-identity.md) |
| `tianquan-shoubing-service` | `c0df4e2` | fix(shoubing): coordinate ingress owner topology upgrade | [2026-12-02-03-27-tenant-ingress-owner-topology-upgrade.md](../../../../tianquan-shoubing-service/docs/egon/plans/2026-12-02-03-27-tenant-ingress-owner-topology-upgrade.md) |
| `tianquan-shoubing-service` | `4d59a5f` | fix(ingress): attest committed identity proof applications | [2026-12-02-03-37-tenant-ingress-application-proof-owner.md](../../../../tianquan-shoubing-service/docs/egon/plans/2026-12-02-03-37-tenant-ingress-application-proof-owner.md) |
| `tianquan-shoubing-service` | `8b35408` | fix(ingress): pin owner boundary codes | [2026-12-02-03-49-tenant-ingress-rule6-owner.md](../../../../tianquan-shoubing-service/docs/egon/plans/2026-12-02-03-49-tenant-ingress-rule6-owner.md) |
| `tianquan-shoubing-service` | `9f5c928` | fix(shoubing): align ingress tenant name validation with database characters | [2026-12-02-03-55-tenant-ingress-unicode-owner.md](../../../../tianquan-shoubing-service/docs/egon/plans/2026-12-02-03-55-tenant-ingress-unicode-owner.md) |
| `tianquan-jianshen-service` | `82a4708` | feat(rbac): provision limited tenant ingress authorization | [2026-12-02-01-52-tenant-ingress-authorization-provision.md](../../../../tianquan-jianshen-service/docs/egon/plan/2026-12-02-01-52-tenant-ingress-authorization-provision.md) |
| `tianquan-jianshen-service` | `9bef827` | fix(ingress): send requested apps for ingress identity proof | [2026-12-02-03-37-tenant-ingress-application-proof-client.md](../../../../tianquan-jianshen-service/docs/egon/plan/2026-12-02-03-37-tenant-ingress-application-proof-client.md) |
| `tianquan-jianshen-service` | `cbde18d` | fix(ingress): pin limited role codes | [2026-12-02-03-49-tenant-ingress-rule6-sword.md](../../../../tianquan-jianshen-service/docs/egon/plan/2026-12-02-03-49-tenant-ingress-rule6-sword.md) |
