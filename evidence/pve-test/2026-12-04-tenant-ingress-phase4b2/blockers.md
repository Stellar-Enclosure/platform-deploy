# 守柄冷启动停止原因与五个封存后端的 Mapper 检查

本报告只读取本机本窗已有回执、仓库源码和五个已封存的 executable JAR。JVM 仅运行本报告的 Mapper 解析器，不启动服务，不访问 DB、集群或网络。

两只守柄 Pod 于 02:38:58Z 和 02:39:03Z 分别在 `EgonColaMybatisPlusContractValidator.afterSingletonsInstantiated:176` 抛出 `MAPPER_XML_CONTRACT_MISSING`。日志来自 `platform-preflight/writer-transaction/argo-20261204T023927.710147Z-shou-previous-termination-readonly-plan/`。守柄实际镜像 `sha256:5ee77be5377c5eddb2e7aa94002ab3a9ab3ba921ec5c3a0d06dc1b7ac73586a3` 的 executable SHA-256 与本机封存 `cf0bdff167ea6b96cefba8511e22640ca2cbb84d8dcd79a291da080e8d285f78` 一致。

`OAuthPersistenceConfiguration.java:19` 从 Admin 根包扫描原生 `@Mapper`。真实 JAR 中 `TenantIngressIdentityOperationDAO`、`TenantIngressIdentityProvisionDAO` 都继承 `EgonColaMapper`，都无相应 Java default。两个包内 XML 都已经按对应 namespace 被 MyBatis 加载，但每个各缺 `selectActiveById`、`selectActiveByIds` 与 `deleteVersionedById`。真实解析器重现了六个缺失。该源码起于 Phase 3 `9f5e7f8`，最终制品 `fb5a397` 延续。原生隔离 PG 用例在 `TenantIngressIdentityProvisionPostgresTest.java:378–393` 手工建 SqlSessionFactory，保留事务和 SQL 的实际覆盖，但该测试不会实例化生产启动校验器。`migrate-only` 亦不会等同于 Admin 生产上下文。

| 封存 Admin | 实际业务/依赖 BaseMapper | 实际解析的 XML | 缺失 |
| --- | ---: | ---: | ---: |
| 守柄 | 23 / 3 | 33 | 6，仅上述两个 |
| 剑身 | 0 / 3 | 5 | 0 |
| 天枢 | 39 / 1 | 45 | 0 |
| 玉衡 | 41 / 1 | 42 | 0 |
| 瑶光 | 10 / 3 | 15 | 0 |

`five-jar-scan.json` 保存每个 exact JAR SHA、实际路径、内嵌 validator Starter SHA、解析资源范围和结果。`MapperWitness.java` 用这些 JAR 自身的 Boot loader、MybatisPlusProperties 的资源解析和 XMLMapperBuilder，扫描应用 mapper 及已注册依赖 mapper，然后按源校验器言明的 default / XML resource 条件逐一核查。玉衡使用 wave-b stable 和 publisher 已有 `MYBATIS_PLUS_MAPPER_LOCATIONS` 配置。天枢与瑶光分别使用 wave-a/c 原配置。它精确覆盖本次同类缺失，四个其他后端的完整生产启动还需各自正常验证。

## 最小修复建议

- `TenantIngressIdentityProvisionDAO` 按同仓 `OAuthResourceFenceMapper` 使用纯 `@Mapper` 精确入口。其已有 SQL 执行分区与版本 CAS，无泛型生命周期方法调用者。`TenantIngressIdentityProvisionRepository` 只被业务调用 `binding/lock/claim/update/operation/record/forIssuer/forTenant`，依赖类的泛型仓储只为未使用的继承壳。移除该壳及相应无用注入，原分区上下文、物理路由和 SQL 谓词原样保留。
- `TenantIngressIdentityOperationDAO` 按同仓 `PasswordChangeReceiptMapper` 使用纯原生读取与追加。唯一泛型调用是该仓储 `operations.insert(row)`。改为明确的 mapper XML INSERT，等价填入现 Snowflake ID、当前目录分区、固定 `version=0`、当前 actor、UTC 微秒时间、原 digest 和 receipt。保持原事务、唯一键及冲突语义。DDL `V20261202_001__tenant_ingress_identity_provision.sql:38–60` 已约束 `version=0` 和 `deleted_at IS NULL`，不可向回执开放 UPDATE、软删或硬删。
- 保留校验器、全局 XML 配置、DDL、OAuth、18443 和 ACL。按相同 `cloud-native` 配置和真实封存包在隔离环境过全部 mapper 的正常启动门槛，附原生写成功、跨分区拒绝、原回执复放和冲突回滚。只需重新封存守柄 Admin，不更新其它镜像或 shared Starter。新坐标与本窗后续动作仍走另批签收。
