# 租户入口 Phase 4 发布前置条件与恢复手册

本手册交接 Phase 3 源码与本地验证。Phase 4 的库读取、迁移、制品发布、部署和真实探测须获该阶段授权后执行。真实流量切换按 Phase 4 批准的步骤执行。Phase 3 的 PREPARED 材料和 PUBLISHING 任务仅表示后端开通已具备后续发布条件。现有 Phase 2 浏览器制品与旧入口继续使用原批准基线。 [阶段契约 §4–7](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase0/contract.md) · [Phase 2 验证基线](../2026-12-02-tenant-ingress-phase2/README.md)

**Phase 4B-1 现场更正（2026-12-03 UTC）：** 用户已批准 4A 与 B1-A 的只读采集、内部推送/封存及 Server Dry-Run；B2 写维护窗未放行。下文保留 Phase 3 的依赖顺序与条件前任记录，正式制品以 B1 最终新坐标、源码 SHA 和 digest 回执为准，不覆盖已有 release。天枢现场实测是 manifest 12 前缀（fresh baseline 后 9 行），须先补 `upgrade-tenant-ingress`，再做 13→14→15；不是现场已处于 13。[实测历史、完整脚本差值与连接预算](../2026-12-03-tenant-ingress-phase4b1/database-assessment.md)指出节点调度和数据库角色预算尚未满足。备份、恢复演练、DDL 与部署仍按 B2 独立门槛执行。

## 1. 制品解析、构建与发布顺序

以下坐标统一使用 `top.egon`，表内省略 `stellar-enclosure-` 前缀。使用 Java 25、Parent Maven Wrapper 和干净的隔离 Maven 缓存。先用本地依赖完成候选验证。发布由批准的制品仓库和渠道完成，Admin POM 自带 `maven.deploy.skip=true`，由部署流水线封存其可执行 `*-exec.jar` 并生成不可变镜像。Parent 的 `bootstrap-workspace.sh` 可装入本地依赖，默认跳过部分测试，不能充当发布或最终测试证据。旧版本已存在时比对内容与批准摘要，内容变化须分配新坐标并重新解析所有消费者。 [Parent 构建说明](../../../../Stellar-Enclosure-Parent/README.md) · [依赖引导脚本](../../../../Stellar-Enclosure-Parent/scripts/bootstrap-workspace.sh) · [分模块发布规则](../../../../Stellar-Enclosure-Parent/docs/first-release.md)

| 顺序 | 阶段与必须解析的模块 |
| --- | --- |
| 1 | 核准 `parent` → standalone `components-bom` → `platform-parent`。然后按有效 POM 引导 Components、各服务 parent POM 与底层库，特别是 common-core、common-id、MyBatis Plus/Sharding JDBC、access guard、RPC starter，以及三个 Admin 使用的 `component-transactional-outbox-starter:0.0.2-SNAPSHOT`。对快照记录制品库实际解析的时间戳版本及 SHA-256，并在所有候选解析同一份。 |
| 2 | 分支一先解析 `tianquan-shoubing-core:0.0.1`，再解析 `tianquan-shoubing-starter:0.0.1`，另须解析 `tianquan-shoubing-rpc-contract:0.0.2`。分支二先解析 `tianquan-jianshen-contract:0.0.1`，再解析 `tianquan-jianshen-core:0.0.1` 和 `tianquan-jianshen-processor:0.0.1`，继而解析 `tianquan-jianshen-manifest-cli:0.0.1`。分支三解析 `yuheng-contract`，再解析 `yuheng-starter`、`yuheng-starter-openapi`，并在守柄 Starter 就绪后解析 `yuheng-starter-openapi-webmvc`，这些玉衡依赖当前同为 `0.0.1`。 |
| 3 | 守柄 Starter 和剑身 contract/core 就绪后，解析 `tianquan-jianshen-starter:0.0.2`。守柄 Starter 与剑身 contract 就绪后，解析 `tianshu-starter:0.0.1`，然后解析依赖该模块的 `component-rpc-tianshu-adapter:0.0.1`。本轮候选直接依赖以各服务有效 POM 为准，特别核对现行守柄 RPC 版本。 |
| 4 | 所需库的批准制品均已可用，并用第二个干净缓存验证实际下载的 jar/POM 摘要后，依次封存 `tianquan-shoubing-admin`、`tianquan-jianshen-admin`、`tianshu-admin` 三个候选。启用现有 `permission-producer` profile 验证 manifest 生成、归属与打包。天枢候选须保留 `json-schema-validator:2.0.5`、`itu:1.14.0`、Jackson 2.21.7 与 SnakeYAML 2.6 的已验解析。若 Phase 4 需要更换实际使用共享 Starter 的玉衡入口或服务，按其有效 POM 另行封存批准候选与现有候选对应物。 |

Portal 头像的瑶光入口继续使用 Phase 2 源码基线 `13c24c8f5b0870c2f4fb5353924b161c4fdc0b16` 的批准候选。若其镜像仍待制备，使用同一组依赖封存 `stellar-enclosure-yaoguang-admin`，校验实际部署的入口与对象存储链路。 [Phase 2 瑶光验证](../../../../yaoguang-service/docs/egon/phase2-avatar-verification.md)

权限候选使用仓库说明里的 `-Ppermission-producer -Dpermission.commit=<full-sha> -Dpermission.buildId=<build-id> clean verify`，独立保留并读验最终 JAR 的 `target/permissions/manifest-v1.json` 和 `artifact-evidence.json`。如使用远端权限交付流程，须确认 toolchain lock 已固定、真实目标已获准且受保护发布工作流能为相同制品取得部署资格。 [天枢权限构建与交付](../../../../tianshu-service/docs/permission-ci.md) · [守柄权限构建与交付](../../../../tianquan-shoubing-service/docs/permission-ci.md) · [剑身权限构建与交付](../../../../tianquan-jianshen-service/docs/permission-ci.md)

依赖证据见 [守柄 Admin POM](../../../../tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/pom.xml) · [剑身 Admin POM](../../../../tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/pom.xml) · [天枢 Admin POM](../../../../tianshu-service/stellar-enclosure-tianshu-admin/pom.xml) · [玉衡 WebMVC Starter POM](../../../../yuheng-service/stellar-enclosure-yuheng-starter-openapi-webmvc/pom.xml) · [Components BOM](../../../../Stellar-Enclosure-Components/stellar-enclosure-components-bom/pom.xml)

已由 Phase 2 本地安装并在 Phase 3 交接时重算，`top.egon:stellar-enclosure-tianquan-shoubing-starter:0.0.1` 的 jar SHA-256 为 `043f57f2a1a608230dedc327c692d4d2653a0075ff4a9969b13413adf6c391b4`。所有实际消费入口协议的候选均须在解析结果和打包依赖中比对该摘要，或改用经批准的等效新坐标并重新验证。守柄最终源码为 `9f5c928bc03f8d5ab1399546eb8d4d46a14dac00`，另保留受管拓扑升级提交 `c0df4e257e44033aae218936aff95e69e4474a0d` 用于复查迁移。剑身最终源码为 `cbde18d1ff61b2850be5dcd8605cf121db1ff5fe`，天枢使用本目录 Phase 3 交付记录的最终完整 SHA。以三个最终源码版本配对构建和验收，重新记录封存的最终制品摘要。明细须记录源码全 SHA、依赖锁定清单、构建日志、`*-exec.jar` SHA-256、镜像 digest、权限 manifest digest、资格策略与目标 catalog revision。Phase 4 单独填入实际制品与部署凭据引用。 [Phase 2 交付记录](../2026-12-02-tenant-ingress-phase2/README.md) · [天枢依赖批准](../../../../tianshu-service/docs/egon/spec/2026-12-02-tenant-ingress-phase3-dependency.md)

## 2. 一致备份和恢复演练

1. 记录候选与现行三服务源码/镜像、数据库与 PRIMARY 槽位、每个目标的库名/OID/owner、schema 和历史前缀、有效路由指纹、Runtime/Migrate 身份引用、S3 bucket/version、Outbox 消费检查点及活动栅栏。记录当前已接受 R、运行 R/digest、路由及现有副本。先在与目标隔离的恢复环境按同一制品和拓扑演练，比较其指纹与预期值。
2. 在批准的写维护窗冻结这批数据库的业务写和工作负载迁移。暂停天枢 Admin 对应写入口及 Publisher、其他 owner 生产者、Outbox dispatch/重放和跨服务队列消费者，等待在途事务与交付确认收敛。记录最后一笔操作、未确认的消息及租约。在各库业务与其 Outbox 无跨库进行中步骤的同一业务停写点，取得可恢复的各 PRIMARY 一致快照。单库事务快照只保证该库自身一致，跨库恢复点由维护窗和检查点证明。
3. 每份备份须包括业务数据、owner 工单回执/审计、全部相关 Flyway 和受管 DDL history、Outbox 消息及 claim/lease 队列、角色与扩展、有效拓扑文件和无值的 Secret 引用。确认可恢复相同 Realm、签名密钥、加密密钥、AAD、credential 及 S3 对象引用。待替换的备份继续保留，先用独立备份侧身份从保存位置实际读回新快照和 S3 清单，校验校验和并完成隔离恢复读验，再按既有留存政策处理旧备份。记录备份位置和故障域，实际快照 ID、WAL/LSN、RPO/RTO 与恢复校验由执行时填写。
4. 恢复演练应能按同一停写点联合还原守柄、剑身、天枢与各自 Outbox，再核对对象存储版本和已经交付的外部回执。保留旧制品、精确旧配置和路由，用检查点判断尚待重放的消息。任何迁移返回失败、超时或未知提交时，继续限制写和 dispatch，依据各库持久历史、实物及操作回执确定已经提交的目标。

[剑身持久化和同库备份约束](../../../../tianquan-jianshen-service/docs/operations-runbook.md) · [守柄回执恢复约束](../../../../tianquan-shoubing-service/docs/permission-identity-bootstrap.md) · [天枢拓扑与 Outbox 约束](../../../../tianshu-service/docs/permission-metadata-persistence.md)

## 3. 受管迁移与运行起点

**统一门槛**。只有在 §2 恢复演练通过，且以下三个迁移路径都在隔离恢复件中证明后才开启正式维护窗。运行库访问必须走实际 PostgreSQL TLS 校验与候选验证过的 PRIMARY 路由。对比候选内历史 SQL/hash/manifest 和实际应用历史前缀，确认 DB 角色、锁时限、DDL 配置与实际 Outbox manifest。保留旧 SQL 逐字节。逐 owner 按守柄 → 剑身 → 天枢完成迁移及启动校验，校验前保持入口、工单 worker、Outbox dispatch 和外部流量关闭。

### 守柄：显式升级 OAuth 和 Outbox 历史

新增 `V20261202_001__tenant_ingress_identity_provision.sql`（SHA-256 `882478eb5c012362b9502cf321239413cfce5f75a623ed2eb641cb954197cc87`）。原 public Flyway 之后，`tianquan_oauth` owner 的 native manifest 追加绑定和步骤回执两表。两表的 SINGLE 路由接入原 `oauth_primary`，变更全局 route fingerprint。恢复件须对账 `public` Flyway、`tianquan_oauth.ddl_history`、`egon_outbox.ddl_history`、历史 OAuth 对象与两张新表及其约束。 [守柄所有者计划](../../../../tianquan-shoubing-service/docs/egon/plans/2026-12-02-01-55-tenant-ingress-phase3-identity.md) · [守柄原生拓扑](../../../../tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/resources/oauth-sharding-native.yml)

从空库建库继续使用 `java -jar "$SHOUBING_JAR" migrate-only --connection-file "$SHOUBING_CONNECTION_JSON"`。已有 Phase 2 受管库须使用包含拓扑升级修订的候选，以同样的受保护连接文件显式运行以下命令。文件及引用文件为 owner-only，绑定实际 DB name/OID/owner、TLS 根证书引用和迁移身份。该模式验证既有 public Flyway，不为不符合预期的库创建历史或补跑其他迁移。 [守柄 CLI](../../../../tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/java/top/egon/cola/platform/tianquan/shoubing/admin/support/bootstrap/ShoubingPersistenceMigrationCli.java)

```sh
java -jar "$SHOUBING_JAR" migrate-only --connection-file "$SHOUBING_CONNECTION_JSON" \
  --upgrade-tenant-ingress-owner
```

升级类校验两个完整 SINGLE profile，只移除这两条地址得到唯一前任拓扑，运营无需配置旧指纹列表。原 SQL 和旧指纹尾行先由共享 runner 原子提交。工具再持有 OAuth 与 Outbox 的两把受管 DDL 锁，从同一物理库的独立只读连接核验结构与前任 Outbox 历史，然后以一个事务提升两份历史。已完成、完整旧库、旧指纹脚本已提交、OAuth 兼容模式只先提交准确新尾且 Outbox 仍全旧，均有明确处理。其他混合指纹、额外历史、缺表或错误目标失败关闭。遇到 `SHOUBING_INGRESS_UPGRADE_COMMIT_UNKNOWN` 先保持停写，用相同候选和已确认的目标重跑，让工具在新连接加锁核实已提交状态。 [守柄升级协调器](../../../../tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/java/top/egon/cola/platform/tianquan/shoubing/admin/support/bootstrap/ShoubingTenantIngressTopologyUpgrade.java) · [共享 DDL runner](../../../../Stellar-Enclosure-Components/stellar-enclosure-component-common/stellar-enclosure-component-common-mybatis-plus-sharding-jdbc-ext-spring-boot-starter/src/main/java/top/egon/cola/component/common/mybatis/ddl/EgonColaPostgreDdlRunner.java) · [Outbox 历史校验](../../../../Stellar-Enclosure-Components/stellar-enclosure-component-transactional-outbox-starter/src/main/java/top/egon/cola/component/outbox/persistence/OutboxSchemaMetadataValidator.java)

PostgreSQL 18.3 隔离验证中，Phase 2（`ae450641`）两份历史的拓扑指纹为 `cda1128849bdb2c14b1d2cabbd6223395c5706b1c909397636dc7a9a0cd02dfb`。原 Phase 3（`9f5e7f8`）新装与只读校验通过，当前指纹为 `08c863d9ebe66bed824dd9b790b664503ebff7f370477e79e76c8a66f52e60c6`。旧命令升级失败后历史原样，兼容旧指纹的组件路径曾只提交 OAuth 新尾。修订后的可执行 JAR 在这三类 fixture 各运行两次成功，两份历史均收敛到当前指纹，旧行原 SQL 版本、路径、checksum 和执行元数据保持。另有 40 项定向回归，其中 10 项使用真实隔离库。Phase 4 须按实际有效配置重新计算指纹，并在受保护备份的恢复件重做验证。 [升级计划与执行证据](../../../../tianquan-shoubing-service/docs/egon/plans/2026-12-02-03-27-tenant-ingress-owner-topology-upgrade.md)

显式升级和目标只读校验通过后，以 runtime DML 身份逐副本启动，设 `stellar.tianquan.shoubing.ddl.migrate-on-startup=false`、`egon.cola.component.transactional-outbox.storage.mp.auto-initialize-ddl=false`。验证 OAuth 状态表、Outbox 历史及读写路由，保留现有 canonical Realm、storageIssuer、原 SERVICE token/资源授予及凭据。 [守柄控制迁移与启动说明](../../../../tianquan-shoubing-service/docs/permission-identity-bootstrap.md)

### 剑身：在相同物理拓扑上追加 IAM 回执索引

用批准的候选 `java -jar "$JIANSHEN_JAR" migrate-only`。三项 `TIANQUAN_JIANSHEN_POSTGRES_{URL,USER,PASSWORD}` 由部署注入，JDBC URL 需 `sslmode=verify-full` 和可读绝对路径 `sslrootcert`。命令依次完成 RBAC3 Flyway、IAM managed DDL、Outbox 初始化和校验。新增 IAM 尾脚本 `V20261202_001__index_tenant_ingress_authorization_receipts.sql`（SHA-256 `34dd189af1fb9fd3de07229ac6e15ce05016102e3636da3d62688aa956528a91`），在 `public.rbac3_audit_log` 添加工单唯一与 origin 检索部分索引。维护前核对是否有索引键冲突和表写入锁风险。检查 `jianshen_iam.ddl_history` 版本/路径/hash/fingerprint/tenant 0，相关索引的谓词和唯一性，以及 RBAC3 和 Outbox history；原 IAM 路由与 Outbox 物理拓扑沿用现状。 [剑身 CLI](../../../../tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/config/flyway/Rbac3PersistenceMigrationCli.java) · [剑身受管 DDL](../../../../tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/config/flyway/JianshenIamManagedDdlInitializer.java) · [IAM 索引脚本](../../../../tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/resources/db/egon-jianshen-iam/V20261202_001__index_tenant_ingress_authorization_receipts.sql)

runtime 显式设 `stellar.tianquan.jianshen.flyway.migrate-on-startup=false`、`egon.cola.component.mybatis-plus.ddl.enabled=false`、`egon.cola.component.transactional-outbox.storage.mp.auto-initialize-ddl=false`，使用 DML 身份。旧候选起动的 IAM 守卫使用旧 manifest 精确逐行比对，追加历史行后旧候选无法冷启动，即使物理拓扑指纹相同。 [剑身运行参数](../../../../tianquan-jianshen-service/docs/operations-runbook.md)

### 天枢：从 Phase 2 的 13 个脚本升级到 14 个

目标为 Phase 2 已受管拓扑，在同一物理 PRIMARY 的 LOCAL 事务上追加 `ddc_tenant_ingress_desired`、`ddc_tenant_ingress_intent`、`ddc_tenant_ingress_step` 三个 `STANDARD_TENANT_ID` 逻辑路由，均只有 slot 0、bucket 0、物理 `public.*_t0`。目标配置绝对路径、owner-only，保留原广播表/schema/旧路由与有效 Outbox manifest。新增 `V20261202_002__tianshu_tenant_ingress_management.sql`（SHA-256 `6e4d1f839edbe64a65a6a1d543fe7147f09a8b0eabf8b05407d6af6f25d15d34`）。其中 desired 的外键引用既有 `public.ddc_config_version_t0`，维护窗须覆盖该表写锁竞争和相关长事务。停写和排空既有 config 与 Publisher 任务后，核对目标锁持有者及等待者，用候选 DDL 配置的 `egon.cola.component.mybatis-plus.ddl.lock-timeout` 与 `statement-timeout` 控制边界，默认分别为 30 秒与 300 秒，目标值按实际窗口审阅。锁等待超预算即停止本轮，记录阻塞原因及实际历史，释放维护锁并在授权窗内择机恢复。 [天枢迁移计划](../../../../tianshu-service/docs/egon/plan/2026-12-02-04-00-tenant-ingress-phase3-persistence.md) · [天枢 SQL](../../../../tianshu-service/stellar-enclosure-tianshu-admin/src/main/resources/db/egon-mp/V20261202_002__tianshu_tenant_ingress_management.sql)

```sh
java -Dloader.main=top.egon.cola.component.tianshu.admin.migration.DdcPersistenceMigrationCli \
  -cp "$TIANSHU_JAR" org.springframework.boot.loader.launch.PropertiesLauncher \
  upgrade-tenant-ingress-management --target-config "$TIANSHU_TARGET_YAML"

java -Dloader.main=top.egon.cola.component.tianshu.admin.migration.DdcPersistenceMigrationCli \
  -cp "$TIANSHU_JAR" org.springframework.boot.loader.launch.PropertiesLauncher \
  validate --target-config "$TIANSHU_TARGET_YAML"
```

迁移先把第 14 条 SQL 与旧指纹历史一起提交，再以一个事务提升天枢和 Outbox 两份历史指纹。合法中间态为 SQL 已提交、物理表齐全、两份历史仍为完整旧指纹。保留候选及配置，重新运行同命令可以从该状态接续。指纹只提升一侧、表与历史不一致或未知提交时，保留现场，重新连接 PRIMARY 并在锁保护下确认两份历史、实际对象和任务回执，核实后方可接续。启动校验要求三张表、FK/索引/触发器和 Outbox 同拓扑齐全，所有 Admin 与独立 `--config-publisher` 副本须使用相同候选和新配置，入口开关关闭也要满足库启动校验。 [天枢迁移 CLI](../../../../tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/migration/DdcPersistenceMigrationCli.java) · [指纹提升与未知提交处理](../../../../tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/migration/DdcI18nTopologyUpgrade.java) · [可执行 JAR 启动方式](../../../../tianshu-service/docs/tianshu-operation-log-rollout.md)

### 失败、部分提交与回退

通用 DDL runner 的提交边界是单脚本、单物理目标，后续失败时前面的目标可能已经提交。按实际目标逐一核对 schema、路径、sha256、版本前缀、路由指纹、收据与 Outbox 未交付清单。遇到 `DDL_COMMIT_UNKNOWN` 或天枢提升提交不确定，重新取得相同目标锁，读取持久历史和物理对象，再决定原候选/固定配置是否可以继续。业务 owner 未返回时保留相同 `changeId+code+step`、原始 owner 关联及请求 digest，复用持久结果。已授予后撤销的角色、既有 adopted 身份/成员、老凭据不通过发布重试重建。

迁移后首选关闭新入口和 worker、保留现有旧访问路径并以修正候选前滚。应用旧版本仅在**整套匹配的旧数据库快照、每库 Outbox 状态、运行拓扑和制品**恢复且已对账外部开通/交付后重启。不同库局部回退会破坏跨 owner 收据与幂等性。入口业务回滚使用更高 R 和单调 fence。需要撤销入口时先停止旧 R 续租并等在用租约截止，再撤 Route。保留持久工单、旧身份以及历史对象。 [阶段契约 §4–5](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase0/contract.md) · [剑身授权恢复规则](../../../../tianquan-jianshen-service/docs/egon/plan/2026-12-02-01-52-tenant-ingress-authorization-provision.md)

## 4. 部署配置、授权目录与启用门槛

| 所有者 | 必须具备的运行参数 |
| --- | --- |
| 共享入口 | `egon.cola.platform.tianquan.shoubing.tenant-ingress.enabled` 默认 false。批准启用时为各进程提供实际 `receiver`、`trusted-peer-cidrs` 和 `instance-id`，配置 `server.forward-headers-strategy=NONE`。采集真实 connector peer 和 Cilium 路径后填 CIDR。补齐固定 snapshot feed、registration、issuer、control tenant 和 audience，Feed 使用 `service:tenant-ingress:snapshot`，只给明确的 environment/apps 作用域。只有契约已批准的 pve-test 固定 feed 地址适用现有 HTTP 例外。 |
| 天枢 | `egon.cola.component.tianshu.tenant-ingress.provisioning.enabled` 默认 false。提供固定 HTTPS `identity-endpoint` 与 `authorization-endpoint`、各自 registration/app/issuer/audience/context/tenant、`portal-environment`、`permission-namespace`、`permission-environment` 及各 workbench 的公开版本、契约和 capabilities。为独立 Publisher 挂载守柄受管身份投影，校验 registration、固定 issuer 与实际凭据关联。天枢发往守柄 `identity-provisions:validate` / `:execute` 使用 `service:tenant-ingress:identity-provision`，发往剑身 `authorization-provisions:execute` 使用 `service:tenant-ingress:authorization-execute`。这些接口固定在 `/internal/v1/tenant-ingress/` 下，从外部路由剔除。 |
| 守柄 | `egon.tianquan-shoubing.tenant-ingress-identity.environments` 默认空。按 env 配置真实 domainSuffix、已验证 ACTIVE 的 `initial-admin-subjects`、分别收窄的 `provisioning-callers`、`verification-callers` 和各 app 的受控 OAuth 模板。模板须满足真实资源、resource URI、business/app/RBAC app、entry permission、现有 ACTIVE 管理客户端、PUBLIC 人类回调与精确 scopes。保留原 SERVICE 客户端、Grant、Realm/AAD，使用目标 app 已准入的 USER 资源别名。 |
| 剑身 | `egon.tianquan-jianshen.tenant-ingress-provisioning.environments` 默认空。每 env 固定天枢 caller 与独立的守柄 proof authority。剑身使用部署指定的 HTTPS origin/token issuer/registration/app/audience/context，调用守柄 `identity-provisions:verify`，只持有 `service:tenant-ingress:identity-verify`。每个新租户应用模板提供 `version`、`business-code`、`namespace-code`、`expected-active-revision`、`role-name`、`permission-codes`。 |

OWNER SERVICE 访问须对真实环境、来源业务/app、client、verified issuer、audience/resource 和 scope 做精确绑定。TENANT context 使用匹配的控制身份租户与 canonical `/tenants/<id>` issuer，PLATFORM context 使用 `/platform` issuer 且 tenant 字段为空。凭据、subject、CA、具体 CIDR 和真实环境绑定来自受保护配置。TLS/出站限制由实际网络验证，入口域名和待开通业务租户不能决定控制凭据。 [共享入口配置](../../../../tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-starter/src/main/java/top/egon/cola/platform/tianquan/shoubing/starter/ingress/TenantIngressProperties.java) · [天枢出站配置](../../../../tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/config/DdcTenantIngressProvisioningProperties.java) · [守柄白名单配置](../../../../tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/java/top/egon/cola/platform/tianquan/shoubing/admin/oauth/config/TenantIngressIdentityProvisionProperties.java) · [剑身调用者和模板配置](../../../../tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/domain/AuthorizationProvisionProperties.java)

天枢 Admin 与独立 Publisher 共用 `egon.cola.component.tianshu.tenant-ingress.control-owner-identity-tenant-id`。pve-test 的契约默认值为 `119667689788309504`。如经批准从受保护配置覆盖，发布权限、worker、feed 鉴权及 PRIMARY 租约读取都须解析为同一 owner，通过现有 registry 映射到同一数据租户。每个 feed 消费者的 `feed-control-tenant-id`、既有 TENANT SERVICE issuer 和实际凭据应对应新值。覆盖验收用同一已批准 caller 测试配置 owner 与原默认 owner 的 token，分别确认允许和拒绝。 [控制身份与保留容量契约](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase0/contract.md#51-phase-3-已授权的实现澄清) · [天枢持久化纠正计划](../../../../tianshu-service/docs/egon/plan/2026-12-02-03-41-tenant-ingress-phase3-feed-corrections.md)

守柄与剑身候选配对验收时，剑身向 `:verify` 提交本次请求的应用集合。守柄从相同工单和修订的持久 IDENTITY、CLIENTS 回执验证该集合，缺 CLIENTS 或应用集合不匹配时阻止后续授予。 [守柄应用证明](../../../../tianquan-shoubing-service/docs/egon/plans/2026-12-02-03-37-tenant-ingress-application-proof-owner.md) · [剑身应用证明调用](../../../../tianquan-jianshen-service/docs/egon/plan/2026-12-02-03-37-tenant-ingress-application-proof-client.md)

通过现有权限发布流程给天枢控制 scope 注册并显式授予 `TIANSHU_TENANT_INGRESS_READ/WRITE/PUBLISH`，核对映射 `119667689788309504` / `xingyuan/platform-tenant-ingress/test/tenant-ingress/application.yml/YAML`。这些权限属于控制面。新 tenant 每个目标应用在 owner 生成真实 identityTenantId 后须经既有权限发布路径完成资格、manifest digest 与 ACTIVE catalog revision 的比对，并逐一确认普通权限实际位于该目标 tenant/app 环境和命名空间。缺 catalog 的发布可保留失败回执，合规补齐后从当前 desired 的同一工单重试。create 限定角色为目标租户应用的 `PUBLIC/LOW` 普通角色，adopt 保留原授权，同一 app 已完成的初始化不重授。 [天枢受控 scope 契约](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase0/contract.md#5-天枢受控-scope-与-yaml-schema) · [剑身权限模板和隔离](../../../../tianquan-jianshen-service/docs/egon/plan/2026-12-02-01-52-tenant-ingress-authorization-provision.md)

为每个控制数据租户和环境监测未删除保留快照。1000 条上限覆盖 feed 可能返回的有效与已知撤销修订并集，包含旧 fence、已撤销和暂未被消费者请求的保留行。新修订在接受和封存前检查容量。达到上限时，可对同一不可变修订做精确重放，也可发布仅停用项。释放容量须在 Phase 4 完成所需实例 ACK、租约与在途请求排空并执行受管历史退役。 [保留与容量协议](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase0/contract.md#42-快照拥有者同步与栅栏)

## 5. 真实 Phase 4 放行证据

- 玉衡固定模板、Route 准入/ReferenceGrant 和 Cilium 网络边界先在目标集群实际 API dry-run。验证真实 Gateway/Envoy 重写每条转发 rule 的三个入口头，证书链和 app/auth 主机名覆盖，DNS 解析、18128 socket peer、世界与集群内直接访问拒绝、旧口保留头拒绝、重复/合并头拒绝，以及 `/internal/v1/*` 和 Actuator 未出公网。已批准的旧 exact 和新 wildcard 必须并行可用。 [路由矩阵](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase0/routes.md) · [准入模板](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase0/gateway-prerequisites.template.yaml)
- 为两套不同的真实租户跑正负探测，涵盖 DNS/TLS、Portal/三个子应用深链和静态制品、真正的 OIDC 302/issuer/callback/token、popup/iframe、退出、错误 app/audience/issuer、错租户和 disabled。旧域应用和旧 SERVICE 继续验证。用实际对象存储访问验证 S3 TLS、最小授权、上传/读取与跨租户头像隔离，再验证带实际 owner 数据与消息传输的 MP Outbox 投递、同事务回执、重放及断通知对账。发布证据中保存可审计的脱敏探测和凭据引用。 [Phase 2 未关闭运行项](../2026-12-02-tenant-ingress-phase2/README.md)
- 从 EndpointSlice 持续对账所有实际 config/API/auth 实例。以 Pod UID、进程启动 epoch、host/R/digest 做预加载 ACK，验证每副本同 R 字节一致、缺 R 返回 503、通知断开靠对账、控制面断开租约过期、乱序不回退、扩缩容和新旧副本并行。Gate probe 将实际网络/TLS/OIDC 探测和 ACK 绑定同一候选 R/digest；缺任一条件保留 PUBLISHING 或 FAILED。满足发布契约后才能推进 SERVING/SUCCESS，批准流量变更单独留证。 [多副本快照与租约契约](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase0/contract.md#42-快照拥有者同步与栅栏)

实际 cluster/namespace、Gateway listeners 和 source CIDR、DB 目标/OID/roles、迁移与备份凭据、S3 endpoint/bucket、两个身份/应用/权限元组、镜像及各 R/digest 均须在 Phase 4 执行记录填入。本阶段未执行这些操作，也未形成真实环境通过结论。
