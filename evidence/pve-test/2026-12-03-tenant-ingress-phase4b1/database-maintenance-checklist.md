# pve-test B2 数据库维护窗待审批检查单

状态为 **待审批**。本单依据 B1 三库只读历史、目录和部署配置，以及现候选源代码编制。故障接续和恢复条目是待执行要求。时间、授权编号、负责人、最终制品摘要与恢复回执由维护窗审批填入受保护执行单。三库详细目标、角色引用及逐条历史可在同目录的 `database-summary.json`、`database-history-comparison.json` 和 `database-topologies.json` 核对。

## 1. 准入和目标复核

- [ ] 取得 B2 明确授权。审批覆盖计划停写影响、旧工作负载协调或缩容、三个 owner 的受管 DDL、兼容工作负载更新、备份读回、隔离恢复，以及出现未知提交后的停步和恢复权限。记录实际维护窗、操作/复核/恢复责任人和每阶段放行签收。
- [ ] 核准守柄、剑身、天枢实际运行和迁移所用不可变制品。记录候选 JAR 与镜像 digest、配套依赖、SQL manifest、当前 stable 制品及可恢复配置。用最终 JAR 内文件核对本文 SQL 内容，逐条重算 SHA-256。若摘要、内容、配置或实际拓扑漂移，重新审阅并在隔离恢复件验证后签收。
- [ ] 每次会话复核 Kubernetes context/API/集群 UID 与测试 namespace。通过证书主机名校验访问实际 pve-test PRIMARY。握手后核对 `pg_is_in_recovery()=false`、库名/OID/owner、服务端地址和端口、版本、`session_user`、`current_user`。维护查询设 `default_transaction_read_only=on`、`statement_timeout<=15s`、`lock_timeout<=2s`，用 `BEGIN READ ONLY` 与 `ROLLBACK`。迁移仅由受保护的独立 migrate 登录运行，运行副本使用对应 runtime 角色。
- [ ] 复核 CNPG PRIMARY、两 standby、同步持久性、WAL 归档可用性、复制 lag 和备份空间。B1 同步配置为 required、`ANY 1`，维护窗以实际状态为准。记录当前 SQL、各历史表名、角色和物理对象与 3 节一致。确认历史从各自 fresh baseline 起连续，Outbox 的版本、路径、checksum、SQL 类型、tenant 0 与有效拓扑都吻合。
- [ ] 按第 6 节签收实际各角色和全 HPA 的物理池预算，含维护、迁移和监测预留。所有候选，包括第二副本，须在这个预算内。以最终 YAML、发行制品的池配置以及隔离验证为依据。
- [ ] 校对准备阶段停写点和统一备份/恢复方案。确认独立读回权限、隔离恢复环境、恢复工具、受保护密钥及 TLS、RPO/RTO、停止判据和过窗口后的回退方案具备实际条件。维护窗须预留验证和恢复决策时间。

## 2. 冻结生产者、排空与恢复点

- [ ] 冻结三个 owner 的业务写、自动发布和 schema 变更，暂停会恢复旧副本的 GitOps/HPA 等协调路径。保留旧 Service、DNS 和路由定义，按批准范围限制会触发写入的旧 API、OAuth 签发/授权/审计链路、配置提交、权限目录变更和跨服务调用。能否保留特定读取以实际调用链和审计落库行为为准。
- [ ] 暂停守柄 OAuth/清理/异步收据生产者、剑身授权变更和目录/权限 worker、天枢 Admin 写、Config 配置交付、既有 Config Publisher 和 Observer 的写入；暂停对应 Outbox dispatch、重放、队列消费以及会产生相关持久回执的外部 producer。保持新入口和新独立入口发布器关闭。逐项确认在途事务、claim/lease、待确认消息和投递收据达到批准的排空状态。保留业务最后 checkpoint、消息序号/offset、未确认消息及租约状态，使恢复能判定何处重放。
- [ ] 在每个实际 PRIMARY 记录共同业务停写点、WAL timeline/LSN、历史、活动锁和事务、Outbox 与外部回执的检查点。跨库一致性由冻结、排空和可对账回执共同证明。记录新旧 workload/角色、有效持久拓扑、Realm/issuer 和密钥引用、S3 bucket 与对象版本，凭据明文留在批准的受保护渠道。
- [ ] 在同一业务停写点取得能联合恢复守柄、剑身、天枢及其 Outbox 的备份。核对 WAL/恢复所需的时间段和 timeline 连续。保护各库 schema、业务数据、历史、owner 回执、Outbox/队列、角色、扩展及对象存储版本。核对备份标识、远端位置、保留周期、故障域、WAL/LSN 和校验值。
- [ ] 用独立备份侧身份从保存位置实际取回新对象、对应 WAL 与 S3 清单，复算校验值并验证权限/加密可用。在与真实环境隔离的恢复环境恢复本次共同检查点，阻断外部 dispatch，读验三库/Outbox、身份/权限数据、角色/扩展、对象和回执。对恢复件按 4 节完整演练升级，并冷启动 5 节所列各角色。记录实际演练耗时、恢复读取证据与定向测试结果。所需恢复演练未完成或超出批准窗口即停止进入 DDL 阶段。
- [ ] 保留原备份和本次备份，先完成新备份独立读回和隔离恢复再按既有留存决定处理老备份。历史 2026-12-01 备份的全量读回只能证明当时的归档可读。本次恢复点和 PITR 结果以本次回执为准。
- [ ] 临近执行 DDL 再检查非维护会话、阻塞者、未结束事务、复制和 WAL。剑身普通索引会阻挡审计关系写入，天枢第 14 项外键涉及 `ddc_config_version_t0`，第 15 项需获得两个 ingress 表的强锁。核准工具锁与语句超时以及维护外部限时。守柄与剑身当前受管 runner 固定 30s/300s，天枢通过实际受保护 target 配置决定。剑身 Flyway 及守柄 JDBC socket timeout 各有独立边界，按最终制品演练确定停步与判定方式。

## 3. 起点、目标和验证口径

| 所有者 | B1 起点 | 成功后 |
| --- | --- | --- |
| 守柄 | public Flyway V1–V6，6 行。OAuth `20261122_001` 至 `20261129_001`，2 行，Outbox 3 行。OAuth 与 Outbox 均为 `cda1128849bdb2c14b1d2cabbd6223395c5706b1c909397636dc7a9a0cd02dfb`。 | Flyway 6、OAuth 3、Outbox 3。新增 2 条 SINGLE 路由，均走 `oauth_primary`，两份历史指纹均为 `08c863d9ebe66bed824dd9b790b664503ebff7f370477e79e76c8a66f52e60c6`。 |
| 剑身 | RBAC3 Flyway B14 和 V15–V19，6 行。IAM `20261129_001`，1 行，Outbox 3 行。同一 `rbac_primary`。 | Flyway 6、IAM 2、Outbox 3。IAM 与 Outbox 新旧指纹均为 `2dcb565ffa8b851ac39fe3f318b5f0201ea034654bd1fa5e4c06c71f097b2859`。 |
| 天枢 | 完整清单的 12 项前缀。public 从 `20261018_001` fresh baseline 到 `20261123_001` 有 9 行，Outbox 3 行。两个指纹均为 `07db191739f19bc08f22ee05d1f78c5ed3837b6ef9f77ce437472d26797313df`。 | 清单前缀逐次 13、14、15，实际 public 分别 10、11、12 行。Outbox 保持 3 行，指纹按 4 节每步检查。 |

- [ ] 所有检查逐行比较版本、脚本路径、类型、校验值、tenant 0 和精确指纹，检查实际 schema 对象、约束、索引有效性以及 runner 标准结果。两份 Flyway 核对 success 和 CRC32。保留 B1 起点之外的任何漂移作为停步原因。
- [ ] 三份 Outbox 均核对版本 `20260924_001`、`20261027_001`、`20261122_001`，检查 message、queue member、queue lease 与记录的队列和提交点。每个 owner 的新旧 Outbox 指纹规则按上表和 4 节检查。
- [ ] 工具超时、断连或进程退出后，停止下一阶段并保留已知 checkpoint。通过新只读连接重新对齐当前 PRIMARY、完整持久历史与物理对象，确认原进程或事务结束。将观察到的状态匹配到以下允许分支后，在批准权限下由同一不可变 runner 和同一目标参数取得迁移锁并接续。未知状态保留现场并由恢复负责人决定。禁止手工补、删或改历史/schema 对象，禁止无依据强行重跑旧阶段或调整兼容指纹。

## 4. 串行迁移与断点判定

### 4.1 守柄

- [ ] 准备 owner-only、绝对路径的 `SHOUBING_CONNECTION_JSON` 及引用文件。在受保护输入核对 `jdbcUrl` 的 `sslmode=verify-full&sslrootcert=<可读绝对路径>`、`databaseName/databaseOid/databaseOwner/username/passwordFile`、现行 `publicOrigin/platformStoragePartitionId/idMachineId/platformManagementTenantId/keyId/keyFile`。守柄 CLI 会校对登录用户和生效 owner。备齐 CLI 所校验 32 字节 KEK 与权限，保留 Realm/storageIssuer/AAD。迁移选择显式 owner upgrade 模式。
- [ ] 执行 `java -jar "$SHOUBING_JAR" migrate-only --connection-file "$SHOUBING_CONNECTION_JSON" --upgrade-tenant-ingress-owner`。发布 JAR 中新增 `db/egon-mp/V20261202_001__tenant_ingress_identity_provision.sql`，SHA-256 `882478eb5c012362b9502cf321239413cfce5f75a623ed2eb641cb954197cc87`。成功后核对第 3 节最终状态及两个 `tianquan_oauth.oauth_ingress_identity_*` 表、约束索引、已验证 OAuth/Outbox 结构。
- [ ] 断连或 `SHOUBING_INGRESS_UPGRADE_COMMIT_UNKNOWN` 时，确认允许的四种状态。旧前缀 2 行、两份全旧且新表未出现可以同命令继续。已有精确新尾、两表齐、两份历史全旧，可由同命令提升。代码另接受只有 OAuth 新尾为新指纹且该历史其他行与 Outbox 全部为旧指纹的既有兼容中间态，须由同命令校验处理。两份历史均全新且目标对象齐备时复验完成状态。部分表、无历史新表、错误新行或其他混合指纹停步。

### 4.2 剑身

- [ ] 用受保护注入提供 `TIANQUAN_JIANSHEN_POSTGRES_URL`、`TIANQUAN_JIANSHEN_POSTGRES_USER`、`TIANQUAN_JIANSHEN_POSTGRES_PASSWORD`。JDBC 目标使用 `sslmode=verify-full` 和可读绝对路径 `sslrootcert`。独立复核库名/OID/owner 与登录映射。确认 `public.rbac3_audit_log` 目标部分索引谓词下的现有唯一键冲突为 0，锁预算符合批准。
- [ ] 执行 `java -jar "$JIANSHEN_JAR" migrate-only`。runner 按 RBAC3 Flyway、IAM managed DDL、Outbox 顺序处理。追加 `db/egon-jianshen-iam/V20261202_001__index_tenant_ingress_authorization_receipts.sql`，SHA-256 `34dd189af1fb9fd3de07229ac6e15ce05016102e3636da3d62688aa956528a91`。核对 IAM 历史 1→2 行、Flyway 6 行、Outbox 3 行和相同指纹。查验 `uq_rbac3_ingress_authorization_operation` 与 `idx_rbac3_ingress_authorization_origin` 的键、谓词、唯一性及 `indisvalid/indisready`。
- [ ] 状态未知时，若三份旧历史均完整且这两个新索引未出现，重新检查锁/数据冲突后可同命令继续。若 IAM 准确新尾及索引均已就位，依次核对 Flyway 和 Outbox 完整性，再用同一 runner 配置受锁校验或按完整状态进入下一步。历史与索引不对应、任何 Flyway 漂移或 Outbox 不完整时停步并核查提交边界。

### 4.3 天枢

- [ ] 准备 mode 0600 的绝对路径 `TIANSHU_TARGET_YAML`，从现场生效的持久化配置派生。保留一个 `tianshu_0` PRIMARY、LOCAL、原路由和 Outbox manifest。新增 `ddc_tenant_ingress_binding/snapshot/desired/intent/step` 五个 `STANDARD_TENANT_ID`，物理路由均为 slot 0 / bucket 0 的 `public.*_t0`。用 migrate 角色、TLS verify-full 与受保护 CA。两次 topology upgrade 的 Outbox `previous-route-fingerprints` 均为空。代码在第一步自动从 target 配置剔除 management 三条，第二步使用完整五条推导唯一前任。
- [ ] 实际执行 wrapper 绑定获批候选和同一目标配置。每一行是上一阶段核对完成后的独立决策。

```sh
tianshu_migrate() {
  java -Dloader.main=top.egon.cola.component.tianshu.admin.migration.DdcPersistenceMigrationCli \
    -cp "$TIANSHU_JAR" org.springframework.boot.loader.launch.PropertiesLauncher \
    "$1" --target-config "$TIANSHU_TARGET_YAML"
}
tianshu_migrate upgrade-tenant-ingress
tianshu_migrate upgrade-tenant-ingress-management
tianshu_migrate initialize
tianshu_migrate validate
```

| 阶段 | SQL 与 SHA-256 | 成功时历史与对象 | 安全接续状态 |
| --- | --- | --- | --- |
| 12→13 | `db/egon-mp/V20261202_001__tianshu_tenant_ingress.sql`，`983eab7204211f46d352b9cdefafad5ebc3b813d75a105abde58b9fbd3637cb6` | public 9→10，Outbox 3，两份历史提升到 `7a885eed926725794abb178b31a3a316cc319a8c1d2083a3e1808caacd7c9e31`。核对 binding、snapshot、FK 与不可变触发器。 | 12 的确切旧前缀、目标对象缺席可执行。13 的准确 SQL 已提交、对象齐且两份历史都仍是 12 旧指纹，可用同一子命令接续事务提升。13 全新可复验。 |
| 13→14 | `db/egon-mp/V20261202_002__tianshu_tenant_ingress_management.sql`，`6e4d1f839edbe64a65a6a1d543fe7147f09a8b0eabf8b05407d6af6f25d15d34` | public 10→11，Outbox 3，两份历史提升到 `aeb2c515fe3d6e4794b4d8bac8224e9c3c323b83957c23217953fe981743e999`。核对 desired、intent、step，约束/索引/触发器以及到 config version 的 FK。 | 13 确切旧前缀、目标对象缺席可执行。14 精确尾行已提交、对象齐且两份仍为 13 的指纹，可用同一子命令接续事务提升。14 全新可复验。 |
| 14→15 | `db/egon-mp/V20261202_003__tianshu_tenant_ingress_route_publication.sql`，`89ba7a4b183c7fd3d1c8230a73db1a3f2866eaae9a27be8a8d9fd67803a45188` | public 11→12，Outbox 3，两份均保持 14 的指纹。核对状态约束、`drain_observed_at`、`retired_at`、保留索引和替换的 guard。 | 完整 14 历史、未出现 003 内容时可用同一参数 `initialize`。15 的精确尾行和结构已齐，按 15 的分支执行 `validate`。出现新结构与历史不对应先停步。 |
| 15 验证 | `validate` | public 12，Outbox 3，历史精确且对应 14/15 终版指纹。核对结构和 Outbox 校验。 | 超时后先独立读回状态。完整 15 才用同一配置复验。 |

天枢两次 topology upgrade 允许准确的“SQL 尾行已提交、两份历史仍保持前任指纹”。只提升了一份历史、结构不符合相应尾行、锁超时或出现未知 fingerprint 时保留停写并复核。确认已进入下一阶段后，从当前前缀选择命令。较早子命令按自己固定前缀校验，不能在已增加后续历史时用来恢复。第 15 项只有 SQL/历史顺序推进。

## 5. 旧 stable 兼容和重启顺序

- [ ] 在首个 DDL 之前审批实际 stable 的镜像、ConfigMap/Secret 引用、逐副本启停顺序、canary 与自动调谐的处理。先准备新制品和配置，保持新入口/开通/dispatch 关闭。在现场完成 4 节某 owner 的 DDL 与读回后，才用该 owner 的新候选和配套持久配置冷启动。读回通过后再恢复最少数量的旧入口用途应用，保持业务停写。禁止依赖未重启旧实例在迁移后继续运行作为兼容证据。
- [ ] 守柄 `tianquan-shoubing-stable` 的旧 native rules 和 Outbox 启动验收只能匹配旧指纹，须批准换成支持新两条路由的候选；`tianquan-shoubing-canary` 若仍保留旧模板须锁在 0，扩容权限须绑定同样的兼容镜像和配置。新 runtime 设置 `stellar.tianquan.shoubing.ddl.migrate-on-startup=false`、禁用 runtime Flyway 与 Outbox DDL 自动初始化。
- [ ] 剑身 `tianquan-jianshen` 的旧 IAM 启动校验按旧 manifest 精确读完且拒绝尾外行。IAM 追加后即使指纹未变，仍需批准升级该 Deployment。新 runtime 设置 `stellar.tianquan.jianshen.flyway.migrate-on-startup=false`、`egon.cola.component.mybatis-plus.ddl.enabled=false`、`egon.cola.component.transactional-outbox.storage.mp.auto-initialize-ddl=false`。
- [ ] 天枢审批同步更新 `stellar-platform-test/tianshu-admin-stable`、`stellar-system-test/tianshu-config`、`tianshu-config-publisher`、`tianshu-observer`。它们连接同一库并依赖持久化验证。最终全用同一支持 15 的候选和对应五条新逻辑表路由的配置，runtime Flyway/DDL/Outbox 自动初始化关闭。旧镜像或旧 persistence ConfigMap 在新增前缀后不满足启动校验。旧 `tianshu-admin-canary` 保持 0，扩容前须切兼容制品与配置。独立天枢 Config Publisher 和 Config Observer 在兼容冷启动验收通过后仍按停写检查点受控恢复。
- [ ] 每个角色至少用一个副本验证容器启动、PRIMARY、历史/指纹、runtime 权限和预期物理池；再按预算逐副本验证。按业务依赖顺序验证守柄、剑身、天枢，继而核对旧 Service selector、EndpointSlice、现行 OAuth issuer/旧应用数据路径、Config 投递和权限链路。会写数据或换票的探针须在审批允许的阶段执行。任一副本进入 CrashLoop、自动建表开启、原生路由不一致或旧入口健康回归失败，继续冻结并停在当前状态。

## 6. 连接预算闭合

B1 普通槽位为 191，总上限 200，其中保留槽位 6、超级用户保留 3。采样常态 33 个连接是点位参考。业务 runtime 登录上限均为 32，三个 migrate 登录各上限 6。候选五组双副本，各一物理池、每池 4，则增加 40 个实际可分配连接。新入口独立发布器与静态前端没有直接 PostgreSQL 池。天枢新路由只增加表，仍依赖一个业务池，独立 operation-log target 默认关闭，最终配置需再次检查。

| 角色或范围 | B1 现副本加候选 | B1 现有 HPA 全上限加候选 | 审批判定 |
| --- | ---: | ---: | --- |
| 守柄 | 16 | 24 | 上限 32，另留角色内余量。 |
| 剑身 | 20 | 24 | 上限 32，另留角色内余量。 |
| 天枢 | **34** | **40** | 上限 32，预算需调整。 |
| 玉衡 | 30 | **50** | 上限 32，HPA 预算需调整。 |
| 瑶光 | 19 | 27 | 上限 32，另留角色内余量。 |
| 天玑 | 19 | **35** | 上限 32，现有 HPA 预算需约束。 |
| 已识别 DB Deployment 合计 | 138 | **200** | 普通预算 191 且需额外留出维护、作业和非 Deployment 客户端配额。 |

- [ ] 签收可执行表格，逐进程填写 `实际或批准 HPA 最大副本 + 允许额外副本`、`同一登录角色的物理 JDBC 池实例数`、`每池 maxTotal/maxPoolSize`、其他直连会话和保留额度。逐角色汇总加应急余量不超过该角色连接限额。全 HPA 的普通会话总和加维护、探针、运维、作业和应急余量不超过 191。记录迁移是串行，测量单 runner 峰值并计入其登录角色 6 和共用实例普通槽。
- [ ] 如审批选择冻结当前副本上限，天枢现副本 26 的前提下，双候选每 Pod 场景设物理池 2 时总数为 30，角色余量为 2。此为待审批的算例。放宽天枢/玉衡/天玑 HPA 前按新增池重新闭合全量预算。最终值以批准的池上限、HPA 上限、运行度量和负载结果为准。
- [ ] 在恢复件和放量前检查每个候选真实 Hikari 池名、物理池数量及限额，确认最终天枢额外 audit/目标池状态。以并发峰值下 Hikari active/pending、获取连接超时和 PostgreSQL 按角色的真实会话验证容量。发现池数、每池上限、角色映射、HPA 或回滚重叠超过签收即停步。

## 7. 恢复门槛和阶段签收

- [ ] 迁移都未提交时，确认现场仍与统一停写点一致，按批准流程恢复旧工作负载和入口前验证旧角色与持久拓扑。
- [ ] 任一 owner 局部提交或状态未知，保持冻结、worker/dispatch 限制和原回执，按 4 节从实际状态安全前滚。只有 4 节最终读回、5 节兼容冷启、6 节连接预算以及后续业务/投递核对通过后才逐项恢复业务写。外部回执按记录的精确键对账，受控重放并比对已确认消息和租约。
- [ ] 需要回退旧二进制时，使用已独立验证的共同停写点联合恢复三库、Outbox、外部回执、旧拓扑配置、制品和对象存储关联。维护中若已产生额外外部提交，先核对对账/补偿策略和恢复授权，再选择恢复点。局部库回拨，或单独降镜像、删索引、改 history，无法恢复整套配对关系。
- [ ] 恢复后在 PRIMARY 验证三库历史、原指纹、对象、权限和幂等检查点，核对存储对象版本、队列未确认交付及旧入口正常行为。读取复制/归档恢复健康证据，按批准检查点逐项恢复 dispatch、worker、旧入口写及 GitOps/HPA 协调。保留实际步骤、制品与配置版本、发生的等待/降级、检查结果及责任人签收。新入口的开通与流量恢复另按总执行单审批。
