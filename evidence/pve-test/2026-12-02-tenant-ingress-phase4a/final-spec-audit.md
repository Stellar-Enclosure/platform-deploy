# Phase 4A 最终 Spec 审计

审计日期：2026-12-02，America/Puerto_Rico。基线为用户批准 Phase 3 后、仅授权 Phase 4A 的工作树；[baseline.json](baseline.json) 保存起始 HEAD、工作区状态和 823 个保护摘要。[repository-delivery.json](repository-delivery.json) 保存本地 dev 提交与精确路径，记录的 platform-deploy HEAD 为本目录文档提交前的候选 HEAD；本目录自身以 Git 提交识别，不嵌入自身 SHA。

有效 Spec：[入口契约](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase0/contract.md) §2/4.2/6/7、[4A 实施附录](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase4a/contract.md) v1。Schema、路由模板、旧公开 JS 与三头协议没有变化。源码验收与真实环境验收分开计账。

## Step 和证据基线

| Plan / Step | 状态与提交 | 实际验证与路径范围 |
| --- | --- | --- |
| [守柄接收端](../../../../tianquan-shoubing-service/docs/egon/plans/2026-12-02-11-27-tenant-ingress-phase4a-receiver.md) | Committed `cde90a7` | 私有端点、完整 SERVICE 验证、普通 PREPARED 不服务、受限候选探测与启动；12 精确路径，66 项 |
| [固定模板/K8s](../../../../yuheng-service/docs/egon/plan/2026-12-02-11-25-tenant-ingress-kubernetes.md) Steps 1/2 及原归属纠正 | Committed `1d2bc6a / 94869c5 / 86a45c6 / 109464d` | 模板及资源摘要、受限 Client、Endpoint/Route 服务、CRD 验证器；最终联合回归中实际执行 |
| [天枢权威](../../../../tianshu-service/docs/egon/plan/2026-12-02-11-25-tenant-ingress-phase4a-authority.md) 及 nullable controller 观察纠正 | Committed `7bc5889 / 765a7a9` | 初始35路径及3路径纠正；真实 PostgreSQL 18.3、HTTP、DDL、现 UI retry/OBSERVE、退役等85项 |
| [TLS/ACK/Probe](../../../../yuheng-service/docs/egon/plan/2026-12-02-11-49-tenant-ingress-publisher-evidence.md) Steps 1/2 及归属纠正 | Committed `dba5047 / 0eaabe2 / f50e528 / 04233d6 / a1a4443` | 严格传输/DTO/启用配置、真实逐Pod及Gateway取证、合法停用与注入规范；最终源码合并回归 |
| [持续对账](../../../../yuheng-service/docs/egon/plan/2026-12-02-11-55-tenant-ingress-phase4a-reconciliation.md) Step 1 | Committed `55f407f` | 精确5路径；固定权威与SERVICE控制元组，真实TLS及关联25项，当前联合回归再执行 |
| 同 Plan Step 2 | Committed `4d0a1713875b77d356e231688d88eba67e01a75c` | 精确8路径；Root26、Config6及完整18类共152项，零失败/错误/跳过 |
| [4B本地准备](../../../docs/egon/plans/2026-12-02-11-42-tenant-ingress-phase4b-preparation.md) 及 TOKEN 网络纠正 | Committed `12afbfc / f285516` | 原7路径与其中5路径纠正；4组候选测试、真实本机Nginx TLS和保护检查 |

最终命令和日志原始/归档摘要见 [test-results.json](test-results.json)。所有被选 Java 测试实际执行，152/66/85 均零跳过。代码实际创建的 Route 输出另有 36 条、8 子集及整停用0条的 CRD 验证。CRD 结果只证明离线形状和声明，不证明服务端 CEL、Cilium 或 Envoy 行为。

## 要求逐项映射

| ID / 来源 | 结果与实现证据 | 验证证据 | 状态 / 剩余边界 |
| --- | --- | --- | --- |
| P4A-01.1 固定模板与应用组合 | TenantIngressRouteRenderer 的 classpath 固定资源和固定 backend/parent/header；全启用6条、部分3–6条、停用0条 | Java实际36条/8组合 CRD；Renderer3项 | Satisfied，4A范围 |
| P4A-01.2 所有权与旧能力 | GatewayKubernetesClient 独立受限工厂和opaque RouteArtifact；限定namespace/标签/身份，外来对象不覆盖；普通URL compiler未放宽 | K8s TLS/CAS、旧publisher67项及架构/配置回归，保护摘要 | Satisfied，4A范围 |
| P4A-02.1 当前永久权威与反重放 | AuthorityClient严格当前材料/摘要；Reconciler每副作用fresh读取、R/attempt/fence高水位；无流量CREATE、UID/RV写和未知提交读回 | 旧head/旧fence/迟到CREATE、attach及父变更；Tian当前attempt事务拒绝 | Satisfied，4A范围 |
| P4A-02.2 应用移除和整停用 | Root仅将停用的effective apps投影为空，保留合法原wire apps；entry/Portal popup更新、独立子Route撤销均检查排空 | 合法`[portal,tianshu]`停用真实TLS；17/18秒、缺新ACK仍可撤旧子Route | Satisfied，4A范围 |
| P4A-03.1 实际副本库存 | EndpointService固定Service UID/selector及全部分页Slice、Pod UID/主容器ID/restartCount；未知readiness拒绝 | Endpoint5项、K8s Client18项；前后库存变化拒绝 | Satisfied，实际pve实例仍待4B |
| P4A-03.2 ACK和启动 | Starter实际进程UUID；私有TLS端点严格SERVICE与nonce/tuple；两轮batch ACK绑定同一UID/进程，报告前再次验证monotonic TTL | 接收端66项，真实ACK TLS4项、Root缺ACK/重启/末次查询过期/100目标 | Satisfied，4A范围 |
| P4A-03.3 周期补偿和有界资源 | 一个在途、有界probe pool、周期当前head查询；无事件载荷授权、丢通知仍发现新head | Root真实调度无通知用例、busy并发及预算边界；Config有界池与无自动环境调用 | Satisfied，实际容量/时延待4B |
| P4A-04.1 候选只读许可 | 18128与信任peer/Host/三头先验证，再认证probe SERVICE；仅config/Discovery/JWKS且隐藏控制Bearer；普通PREPARED仍503 | 接收端正/负、拒错误scope/路径/过期/重放，Tian config digest header | Satisfied，4A范围 |
| P4A-04.2 DNS/TLS/内容 | 正常Host/SNI/SAN/CA直连每个批准地址，完整JS/MIME/no-store/nonce/R/digest、OIDC issuer/端点及public JWKS，停用双404 | 本机真实TLS、错误CA/SAN、错nonce/body/issuer/JWKS私钥、部分DNS/不可达地址拒绝；DNS为固定夹具 | Satisfied，4A证据；真实DNS/证书/Gateway未验 |
| P4A-05.1 最终原子成功 | Tian同PRIMARY锁定当前配置/任务/intent/snapshot，验证全目标后同事务SERVING/SUCCESS；外部owner READY不直接成功 | 85项中真实双租户成功、第二快照失败整笔回滚、旧attempt/缺证据拒绝 | Satisfied，4A范围 |
| P4A-05.2 失败与现UI重试 | probe与确认的ownership冲突逐项FAILED；暂缺ACK不切并保持PUBLISHING；SUCCESS退化OBSERVE追加历史；当前FAILED仅显式新attempt | Root逐项失败/不自动重跑/OBSERVE；Tian真实PG retry/旧回执拒绝；旧UI DTO未改 | Satisfied，真实UI操作待4B |
| P4A-05.3 证据时间 | history每次重取六槽；最后authority读后对所有报告执行gate；ACK及10秒Route观测期限保留实际单调起点 | 6项review RED和2项失败新鲜度RED实际复现，修后Root26项通过 | Satisfied，4A范围 |
| P4A-06.1 双重排空 | 已提交REVOKED，PRIMARY issuedAt/18秒下界和本机nanoTime18秒；物理REVOKED跨新兼容发布可补起点，重启重新等待 | Root双时钟/wall jump/restart/兼容新R，Tian PRIMARY历史与未排空拒绝 | Satisfied，4A范围 |
| P4A-06.2 退役和上限 | 新受管003只增加单向生命周期字段，不删除身份/材料/业务；真实无引用且排空后退出保留预算；旧known正确恢复 | PostgreSQL retirement/known，原14 SQL字节前缀及003摘要，1000保留边界；历史空/外来/读失败不能证明无引用 | Satisfied，实际迁移未运行 |
| P4A-07 保留/授权边界 | 823保护文件、四前端原HEAD/status/dist、旧overlay及原主Maven Starter保持；所有仓库仅本地路径提交 | [preservation.json](preservation.json)，原Starter SHA `043f57f…391b4`；三源码工作区clean | Satisfied |
| P4A-08 4B可执行准备 | 原有升级手册+新候选/参数/RBAC/admission；Gateway CAS单listener；私有authority TLS；仅专用SA的18120双向TOKEN通道 | 候选4组、真实本机Nginx正/负、空/危险输入拒绝；[最终确认表](../../../candidates/pve-test/tenant-ingress-phase4b/README.md) | Satisfied，本阶段只准备 |
| NG-01 禁止环境操作 | 无pve-test数据库、Kubernetes环境读写、后端push/包或镜像发布、部署或切流 | 本阶段本地工具命令/各Plan执行记录，候选保持零副本声明 | Satisfied |
| T01/T05 真实网关和网络 | 源码与候选已具备；实际API admission/CEL、Cilium身份/peer、Envoy重写头和旁路拒绝 | 本轮未执行共享环境命令 | Runtime unverified — Phase4B |
| T02/T03/T04/T06 真实浏览器与S3 | 原前端/头像保持，服务端协议隔离已测；双真实租户SSO、popup/iframe、退出/撤销、同源storage、S3隔离待验 | 原阶段已批准的受控证据保留，不重复声称本轮环境验收 | Runtime unverified — Phase4B |
| T07/T08/T09 环境故障和旧入口 | 本机故障/PG/并发通过；实际多Pod、断feed、真实DDL/备份恢复、旧SERVICE/七域名/ReplicaSet验证待验 | 精确维护与恢复步骤和真实参数签收表已交付 | Runtime unverified — Phase4B |

## 最终 Manual Check

| Check ID | Applicability | Status | Evidence | Finding | Required action/exception |
| --- | --- | --- | --- | --- | --- |
| MC-ARCH-001 | Applicable | PASS | 四仓现有三层/Starter；Root独立窄bootstrap、无DataSource/普通writer；架构3项 | 没有新DDD/混合层或第二持久化runner | None |
| MC-REUSE-001 | Applicable | PASS | Spring Boot SSL/Jackson/Validation、原OAuth SDK、Egon MP/MP-SDJ、既有Outbox owner、材料codec/受限K8s端口 | 已记录现有能力与职责 | None |
| MC-DEP-001 | Applicable | PASS | 本阶段无新增POM坐标；新Starter仅独立本机缓存，原GAV文件未覆盖；现MapStruct1.6.3生成 | 没有未批准依赖或远端发行 | None |
| MC-NAME-001 | Applicable | PASS | Service/Client/Configuration/Application/Converter，DTO/BO/Result/Command/Enum语义角色 | 新载体用途与边界明确 | None |
| MC-VALID-001 | Applicable | PASS | 严格wire/Jakarta owning边界、Enabled及Authority/Receiver group cascade、固定SERVICE认证；Root只检查状态与证据 | 没有默认租户/格式回退 | None |
| MC-MODEL-001 | Applicable | PASS | immutable records防御复制，配置class为完整Lombok基线；SQL退役保留原事实与唯一性 | 无新增业务Entity/唯一键重设计，原历史不变 | None |
| MC-CONVERT-001 | Applicable | PASS | Root RouteEvidence MapStruct/BaseForwardConverter；Tian既有MP Converter复用；生成源码及大ID/null代次验证 | 手工字段投影finding已关闭 | None |
| MC-LOG-001 | Applicable | PASS | Slf4j、固定安全码和异常类型；原严格审计保留；无Bearer/secret/material原文日志 | bootstrap仅技术分派 | None |
| MC-BEAN-001 | Applicable | PASS | 具名factory、Lombok Autowired和Qualifier复制；a1a4443实际reflection及双Clock Spring上下文 | 原ACK/Probe手写注入已纠正 | None |
| MC-UTIL-001 | Applicable | PASS | JDK/Spring及现有Egon/MapStruct/Netty，未新增Utils库 | 使用已解析依赖 | None |
| MC-JSON-001 | Applicable | PASS | BootJackson2、重复/未知/尾随/数字ID拒绝、精确字符串枚举与UTC；完整material摘要 | wire精确且不可变 | None |
| MC-TIME-001 | Applicable | PASS | Instant/UTC、PRIMARY观察、Duration/nanoTime、2秒未来容忍、18秒双排空/10秒证据/15秒ACK；真实PG时间回读 | 不依赖OS时区或wall clock缩门禁 | None |
| MC-CONFIG-001 | Applicable | PASS | 默认关闭接收端、单一启用结构、命名独立profile/CLI；原profile parity7项，缺投影/TLS/坏参数拒绝 | 真实值留在受保护参数单 | None |
| MC-PATTERN-001 | Applicable | PASS | 受限能力、IO ports、单管线阶段守卫；事务状态由Tian拥有；现Outbox开通链复用 | 没有多余状态引擎/通用runner | None |
| MC-SCOPE-001 | Applicable | PASS | 精确仓库/Step提交，823文件及四前端证明；无环境动作 | 所有用户边界保持 | None |
| MC-TEST-001 | Applicable | PASS | 152+66+85正常执行零跳过、真实本机TLS/PG、CRD36/8、候选4组与具体RED | 明确区分本机与环境证据 | None |
| MC-BLOCKER-001 | Applicable | PASS | 已发现的source/规范finding均有归属纠正和重验；4B仅未授权运行验收 | 没有以Runtime unverified掩盖代码缺陷 | None |

六个独立标准关注点分别已审：模型（record/class/enum及复制）、组件与MP复用、入口验证/分组、DDL与原唯一事实、CQE交付、原三层架构。新进程不创建业务 Event；Phase3开通仍经既有 Transactional Outbox，新增回执作为受控 Command 在同一PRIMARY完成。新增SQL只由现有 MP-SDJ受管CLI追加，原有业务唯一键/deleted_at和不可变SQL保持，不借生命周期清理重建身份。

## 最终 Literal Rule

| Rule | Applicability | Status | Diff/path evidence | Actual validation | Finding | Required action/exception |
| --- | --- | --- | --- | --- | --- | --- |
| Rule 1 | Applicable | PASS | 语义类名与不可变DTO/BO/Result、受管SQL版本 | 编译、架构及符号检查 | 无模糊carrier | None |
| Rule 2 | Applicable | PASS | Controller/私有端点/client/config各拥有入口一次验证，内部仅状态不变式 | TLS/HTTP/Spring组校验正负与PG状态测试 | 无未保护入口 | None |
| Rule 3 | Applicable | PASS | 配置完整Lombok、immutable records及集合副本；MapStruct继承Egon单向基类 | 生成源码、真实JSON及大ID/null代次 | 没有手工模型旁路 | None |
| Rule 4 | Applicable | PASS | 业务Slf4j、明确Bean名、final依赖、Autowired Lombok及Qualifier，测试辅助构造不作为DI | 全152项及实际reflection/双Clock上下文 | 构造finding已关闭 | None |
| Rule 5 | Applicable | PASS | 原JDK/Apache/Guava与既有框架/组件；无新工具库/POM | 各Step diff与依赖缓存核对 | allowlist符合 | None |
| Rule 6 | Applicable | PASS | BootJackson2、显式wire/持久状态码，ID/R文本，材料SHA与UTC Z | TLS、PG、DTO序列化/拒绝矩阵 | 不混用JSON栈 | None |
| Rule 7 | Applicable | PASS | 原环境profiles保持；新角色单结构受保护配置、默认关闭接收端 | parity7与Config6、原Starter关闭回归 | 配置未单环境漂移 | None |
| Rule 9 | Applicable | PASS | 原CQE/Outbox owner、opaque模板能力、IO边界和单管线状态门禁 | 并发/乱序/缺证据/原子回执/未知提交 | 责任明确 | None |
| Rule 10 | Applicable | PASS | 只有java.time与单调elapsed；PRIMARY时间不换成publisher wall clock | 时钟跳变/重启/边界/UTC/PG | 无java.util日期 | None |
| Rule 11 | Applicable | PASS | 原三层/现Starter、Egon MP/MP-SDJ、原Outbox投递；无新业务DB或hybrid层 | 原包架构与PG迁移/工作流，原SQL前缀 | 架构和数据责任保持 | None |

## 修订、临时验证与交付状态

文档归档提交 `9b49ca1` 中，Maven 原样日志的行尾空白触发 diff check，其失败被后续统计命令的成功状态掩盖。后续独立文档纠正仅规范日志行尾空白，原始路径、原始SHA和规范后SHA一并保留；不重写历史、不改变任何测试输出含义或源码。该纠正以全范围 `git diff --check` 及摘要/152-66-85结果一致性验证关闭。

实施细节修订都保持原意：受限 SERVICE 只读许可解决 PREPARED 不能普通服务又须先真实探测的顺序；私有18129与实际进程ACK建立逐副本证明；双时钟18秒与单向退役避免壁钟和1000上限问题；nullable controller generation只用于启动排空，成功仍要求当前代次。进一步的合法disabled应用、历史观测时效、物理REVOKED跨版本、末次读取后ACK期限和受管构造均有实际RED及独立纠正。没有修改冻结Schema/模板来迁就实现。

JUnit、实际Route CRD校验和候选测试均已成为永久检查。本目录 `verify-delivery.py` 是唯一新增交付验证器，输入旧证据只读。Root临时源码副本与一次性生成/本机Nginx验证脚本在日志/摘要封存后删除；本轮无未定性的 `scripts/work/` 脚本。受控Maven缓存、最终封存JAR与日志保留作4B制品核对。

守柄、天枢、玉衡源码仓库工作区干净。platform-deploy只提交本轮契约元数据/新准备候选/新证据，保留原未跟踪Phase1候选、旧数据库恢复和保留发布证据。四前端源改动及dist保持原状态；没有stage或commit这些用户保留内容。

**阶段结论：Phase 4A 的实现与约定隔离验收已完成。完整入口最终判定：PARTIAL — Spec requirements are unmet or unverified。未完成项只有表列 Phase 4B 真实环境门槛；本轮没有运行实际DDL/共享数据库、真实集群/浏览器/Gateway/Cilium/S3验收，没有push、PR、后端包/镜像发布、部署或切流。**
