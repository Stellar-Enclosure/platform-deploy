# pve-test Phase 4B-1 数据库与初始管理员只读核对

**维护窗需要先补天枢的第 13 个受管清单脚本。** 实际 PRIMARY 当前是 12 脚本清单前缀，20261018 fresh baseline 起共有 9 行。守柄、剑身和天枢的三个 PRIMARY 目标及三组 runtime/migrate 登录均已以 TLS 1.3、CA 与证书主机名校验连通，数据库仅执行了 `BEGIN READ ONLY` 内的查询并回滚。镜像锁定源码、现部署 ConfigMap 的离线拓扑重算、所有历史 checksum 与实际物理对象均已交叉核对。候选从真实恢复件升级、维护窗的停写备份、启用验证、双主体归属签收以及容量预算均待完成。

## 现状和计划升级

| 所有者 | 实际历史 | 当前有效指纹 | 候选差值与指纹 |
| --- | --- | --- | --- |
| 守柄 | public Flyway V1–V6，6 行。OAuth fresh baseline 20261122_001 和 20261129_001，2 行。Outbox 3 行。 | `cda1128849bdb2c14b1d2cabbd6223395c5706b1c909397636dc7a9a0cd02dfb` | 追加 `db/egon-mp/V20261202_001__tenant_ingress_identity_provision.sql`，SHA-256 `882478eb5c012362b9502cf321239413cfce5f75a623ed2eb641cb954197cc87`。`oauth_primary` 上新增两个 SINGLE profile。OAuth 2→3 行，Outbox 保持 3 行，两份历史一致更新为 `08c863d9ebe66bed824dd9b790b664503ebff7f370477e79e76c8a66f52e60c6`。public Flyway 继续 6 行。 |
| 剑身 | public RBAC3 Flyway B14、V15–V19，6 行。IAM 尾 20261129_001，1 行。Outbox 3 行。 | `2dcb565ffa8b851ac39fe3f318b5f0201ea034654bd1fa5e4c06c71f097b2859` | 追加 `db/egon-jianshen-iam/V20261202_001__index_tenant_ingress_authorization_receipts.sql`，SHA-256 `34dd189af1fb9fd3de07229ac6e15ce05016102e3636da3d62688aa956528a91`。同一 `rbac_primary`，不改路由或指纹。IAM 1→2 行，RBAC3、Outbox 分别保持 6、3 行。 |
| 天枢 | public managed 自 20261018_001 fresh baseline 至 20261123_001，9 行，对应完整清单前 12 项。Outbox 3 行。采集时未见任何 tenant-ingress 物理对象。 | `07db191739f19bc08f22ee05d1f78c5ed3837b6ef9f77ce437472d26797313df` | 同一 `tianshu_0` 上先加 Phase 2 binding/snapshot，再加 Phase 3 desired/intent/step 的 slot 0/bucket 0 `public.*_t0` 路由。第 15 个脚本变更既有新表结构。详见下面的顺序。 |

三个独立 DB 经 CNPG `data-test/pg-test-rw` 路由到同一 PostgreSQL 18.7 PRIMARY；目标的库名、OID、owner、实际 TLS 对端、身份引用已留 `database-history-comparison.json` 和 `database-deployment-references.json`。CNPG 有三副本，采集时 3 Ready，配置 required 级同步持久性 `ANY 1`，当前 standby apply lag 和本次备份恢复点需要维护窗独立读证。

三份 Outbox 的历史均为 `20260924_001`、`20261027_001`、`20261122_001`，路径和 SHA-256 与当前组件清单一致，各行 tenant 0、指纹与同库 owner 的当前拓扑一致。两份 public Flyway 的路径、CRC32 与 success 均逐条吻合当前源码。守柄/剑身/天枢有效拓扑的 42/69/46 个已配置物理对象都已在对应 catalog 找到。完整现行历史、Outbox 和 candidate SQL 的逐行校验保存在 `database-history-comparison.json`。目标脚本及新对象尚未生效。

### 天枢 12→13→14→15

| 获批维护阶段 | 命令 | 追加路径、摘要和历史计数 | 两份历史指纹 |
| --- | --- | --- | --- |
| 12→13 | `upgrade-tenant-ingress` | `db/egon-mp/V20261202_001__tianshu_tenant_ingress.sql`，SHA-256 `983eab7204211f46d352b9cdefafad5ebc3b813d75a105abde58b9fbd3637cb6`，public 9→10，Outbox 3。 | 当前 → `7a885eed926725794abb178b31a3a316cc319a8c1d2083a3e1808caacd7c9e31`。 |
| 13→14 | `upgrade-tenant-ingress-management` | `db/egon-mp/V20261202_002__tianshu_tenant_ingress_management.sql`，SHA-256 `6e4d1f839edbe64a65a6a1d543fe7147f09a8b0eabf8b05407d6af6f25d15d34`，public 10→11，Outbox 3。 | Phase 2 → `aeb2c515fe3d6e4794b4d8bac8224e9c3c323b83957c23217953fe981743e999`。 |
| 14→15 | `initialize` | `db/egon-mp/V20261202_003__tianshu_tenant_ingress_route_publication.sql`，SHA-256 `89ba7a4b183c7fd3d1c8230a73db1a3f2866eaae9a27be8a8d9fd67803a45188`，public 11→12，Outbox 3。 | 保持 14 的指纹。 |
| 15 | `validate` | public 12，Outbox 3。已应用行、对象、约束齐备之后执行候选验证。 | 保持 14 的指纹。 |

完整候选 target YAML 以现场持久化 ConfigMap 为基底，保留同一 PRIMARY、既有路由、Outbox 配置和 LOCAL 事务，增加最终五条路由。首个子命令按源码自动去掉三条 management 路由，再由两个 ingress 路由推导唯一旧拓扑。第二个子命令由三条 management 路由推导唯一 Phase 2 前任。两步的 Outbox 兼容指纹列表应为空。每个已许可命令都使用 owner-only 绝对路径和 TLS verify-full，执行前核对相应历史前缀、物理对象、服务端身份、候选 digest 和锁等待预算。在批准的隔离恢复件上先执行同一序列，现场仍只完成了源码与实际历史前置核验。

```sh
# 仅供获准写维护窗与隔离恢复演练使用
java -jar "$SHOUBING_JAR" migrate-only --connection-file "$SHOUBING_CONNECTION_JSON" \
  --upgrade-tenant-ingress-owner

java -jar "$JIANSHEN_JAR" migrate-only
# TIANQUAN_JIANSHEN_POSTGRES_URL、USER、PASSWORD 使用现有受保护的 migrate 引用。
# JDBC URL 含 sslmode=verify-full 与绝对 sslrootcert。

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

### 锁、运行与恢复边界

- 三个迁移登录按 PostgreSQL 登录设置映射为对应 owner，有权限管理目标历史或表，登录角色连接上限为 6。三组 runtime 角色连接上限为 32，与数据库 owner 分离。当前部署读回的 Flyway/受管 DDL/Outbox 自动建表禁用开关已记录。
- 剑身索引 SQL 使用普通 CREATE INDEX，持 SHARE 锁期间写入会等待。审计关系采样约 504 KiB，目标事件键冲突为 0。天枢第 14 个脚本的外键涉及 `public.ddc_config_version_t0`，采样关系约 112 KiB。第 15 个脚本对新表的 ALTER 需要 ACCESS EXCLUSIVE，维护窗要保持写入口与 worker 排空。采样时相关历史/审计/config 版本关系没有别的锁持有者或等待者，写维护窗须复核。
- 受管脚本可先提交 SQL 和旧指纹尾行，再在一个事务提升 owner 与 Outbox 指纹。发生超时或未知提交时保持停写、dispatch 和外部交付限制，分别用可信 PRIMARY 读回路径、SHA、前缀、物理对象及两份指纹，只有已知中间态可用同一候选和配置接续。旧二进制冷启动要求旧历史。在必须回退二进制时使用维护窗共同恢复点恢复三库、Outbox、旧配置/制品和外部交付检查点。
- 现有 2026-12-01 备份记录包含全量读回与 gzip 校验，该记录的隔离 PITR 未执行。本次审批需要专用停写点快照、WAL/LSN、独立读回和联合恢复证据。`database-shoubing-runtime-cluster-role-capacity.ndjson` 的 LSN 是这轮只读巡检样本。

## 连接容量

测量时三次均为 34 个 DB 会话，含 1 条巡检会话。实例 `max_connections=200`，为具有 `pg_use_reserved_connections` 的角色保留 6 槽，另为超级用户保留 3 槽，普通预算 191。扣除探针后观察为 33 个会话，点位余量 158。采集的 runtime 角色只完整看得见自身会话状态，实例总数则用 `pg_stat_database.numbackends` 与 `pg_stat_activity` 登录角色汇总互相核对。

| 登录角色族 | 现副本池预算 | 加 2 候选副本 | 现 HPA 全上限 | 现 HPA 全上限加候选 | 角色上限 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 守柄 | 8 | 16 | 16 | 24 | 32 |
| 剑身 | 12 | 20 | 16 | 24 | 32 |
| 天枢 | 26 | **34** | 32 | **40** | 32 |
| 玉衡 | 22 | 30 | 42 | **50** | 32 |
| 瑶光 | 11 | 19 | 19 | 27 | 32 |
| 天玑 | 19 | 19 | 35 | 35 | 32 |
| DB Deployment 合计 | 98 | 138 | 160 | **200** | 普通预算 191 |

候选五个后端继承源码渲染的每组 2 副本，每 Pod 一个 ShardingSphere JDBC 物理池，由 JVM 读 Hikari pool-4、最小空闲 0。共 +40 槽。如果明确改为各 1 副本，基线是 +20。四组前端与新的独立玉衡入口发布器新增 0 直接 PostgreSQL 槽，publisher 的 HTTP 请求仍会给下游带来数据库工作量。

天枢现有 Admin、Config、Config Publisher、Observer 使用同一运行角色，分别是 4×4、2×3、1×2、1×2。Outbox、权限/worker 和新逻辑路由复用 `tianshu_0`。独立 operation-log target 的四条可选物理连接只有显式启用才建池，现场目标开关为默认 false，相关启用环境变量未配置。新 Secret 和最终天枢 persistence ConfigMap 提交后需复核该前提。玉衡 Admin、MCP、Model 与既有 Config Publisher 共用玉衡角色；计划的新 publisher 是另外一个无 DataSource 的独立入口。

固定现副本、各候选双副本同时耗满，天枢 34 已超 32。若现有 HPA 同时达到上限，普通实例槽位 200 超 191。既有作业、运维会话和池实际待连接队列另留额度。维护窗审批需明确候选物理 Hikari 限额、现有副本/HPA 上界、迁移与探针预留，并在候选测试中用 Hikari 实际池列表、active/pending 及 PostgreSQL 登录会话数验证。现场快照不代表并发能力验收。

## 初始主体

守柄平台目录恰有两个不同的未软删 ACTIVE 主体，两个原始 subject 均匹配 `TenantIngressIdentityProvisionDTO.SUBJECT`。两者均未锁定、有成功登录历史和 ACTIVE 密码、无需改密，已有 ACTIVE 成员关系数量分别为 1 和 2。按 subject 的 C 排序暂建议 `test1` 对应 `S-0b92135b0b87`、`test2` 对应 `S-545b45d36f48`。保护文件 `database-initial-admin-proposed-private.json` 保存建议归属和原件。真实业务/身份负责人需签收测试授权和归属，然后在候选守柄 `egon.tianquan-shoubing.tenant-ingress-identity.environments[].initial-admin-subjects` 中精确绑定两个主体。当前旧运行配置无该 allowlist，数据库资格已核与候选绑定生效是两个验收点。本次未开通或修改身份。

## 验证记录

- 正常路径覆盖三个真实 TLS PRIMARY、隔离角色、历史脚本路径与 checksum、当前 fingerprint、所有就位物理路由，以及两个主体资格。
- 高并发路径以现场连接点位、角色限额和 Deployment/HPA 池预算建模，验证发现天枢角色预算不足及全 HPA 普通实例预算不足，未运行并发负载。
- 恢复与维护边缘覆盖真实 12 前缀、三个连续尾脚本的合法状态、两份指纹同步和现有对象锁采样。真实恢复件上的迁移、可恢复备份和业务回执仍待后续批准执行。

## 现场 PRIMARY 目标身份（无凭据）

| owner | 数据库 | OID | 数据库owner角色 | SQL恢复状态 |
| --- | --- | --- | --- | --- |
| shoubing | `tianquan_shoubing_test` | `17153` | `shoubing_owner` | `pg_is_in_recovery=false` |
| jianshen | `tianquan_jianshen_test` | `17164` | `jianshen_owner` | `pg_is_in_recovery=false` |
| tianshu | `tianshu_test` | `16814` | `tianshu_owner` | `pg_is_in_recovery=false` |

三组只读连接均经现有 `pg-test-rw.data-test.svc.cluster.local:5432` 服务转发，并验证严格TLS主机名；采样CNPG PRIMARY为 `pg-test-1`。转发内SQL显示的loopback地址不是可直接用于执行参数的新数据库地址。密码和迁移连接材料仍仅使用受保护入口。
