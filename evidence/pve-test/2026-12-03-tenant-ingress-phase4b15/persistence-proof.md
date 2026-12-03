# B2 天枢持久化输入与离线读回

可直接封存的 UTF-8 内容为同目录 `database-tianshu-final-persistence.yaml`，文件 SHA-256 **`2344817db72bc24e1b87d5409eb9f561af97c671bbddeb42a6f14dec57e5e79e`**。向 `stellar-platform-test/tianshu-tenant-ingress-persistence` 和 `stellar-system-test/tianshu-tenant-ingress-persistence` 提供相同的内容，ConfigMap 统一使用 key `tianshu-persistence.yaml`。B2 的受保护 `TIANSHU_TARGET_YAML` 使用同一字节。Runtime 和 migrate 仍从各自受保护注入获得用户名、密码和 TLS JDBC URL。配置保留 `TIANSHU_JDBC_URL`、`TIANSHU_DB_USERNAME`、`TIANSHU_DB_PASSWORD` 引用。

基础为 B1.5 两个 namespace 读取的 `tianshu-runtime-persistence-t6tm8mtc46`，旧 data key 内容完全相同，SHA-256 为 `50abc1de79959f2379dce7bbd6e7e46785756d65dcf52af37c817f463254f98e`。新文件只新增五条 `STANDARD_TENANT_ID` 逻辑路由。保留既有 `tianshu_0` PRIMARY、LOCAL 事务、全部既有表路由、Outbox、操作日志的开关和引用。五条逻辑路由均落 `public.*_t0` 的 slot 0、bucket 0。受管历史使用 tenant 0。Hikari 2/3/4 由现有 Workload 挂载的 JVM 配置提供，本输入沿用其配置边界。文件正文不含密码值。

| 阶段 | 完整 manifest 长度 | fresh baseline 后的历史行 | 路由 profiles | 离线 fingerprint |
| --- | ---: | ---: | ---: | --- |
| 实测前任 | 12 | 9 | 46 | `07db191739f19bc08f22ee05d1f78c5ed3837b6ef9f77ce437472d26797313df` |
| `upgrade-tenant-ingress` | 13 | 10 | 48 | `7a885eed926725794abb178b31a3a316cc319a8c1d2083a3e1808caacd7c9e31` |
| `upgrade-tenant-ingress-management` | 14 | 11 | 51 | `aeb2c515fe3d6e4794b4d8bac8224e9c3c323b83957c23217953fe981743e999` |
| `initialize`、随后 `validate` | 15 | 12 | 51 | `aeb2c515fe3d6e4794b4d8bac8224e9c3c323b83957c23217953fe981743e999` |

离线校验读取封存候选 JAR 的 `propertiesForMode`、两个 `priorTenantIngress*Topology` 和 Sharding loader/validator。第一步的实际模式会过滤三条 management 路由，得到 48 条 profile 的 Phase 2；再移除两条入口路由得到唯一真实前任。Management 模式反推的前任与 Phase 2 的完整 profiles、schema map、broadcast 集与 fingerprint 相同。最终 Phase 4A 的 15 个脚本清单以 14 的配置为基础，与 14 相同 fingerprint。

| 脚本版本 | JAR classpath 路径 | 源码和封存候选一致的 SHA-256 |
| --- | --- | --- |
| `20261202_001` | `db/egon-mp/V20261202_001__tianshu_tenant_ingress.sql` | `983eab7204211f46d352b9cdefafad5ebc3b813d75a105abde58b9fbd3637cb6` |
| `20261202_002` | `db/egon-mp/V20261202_002__tianshu_tenant_ingress_management.sql` | `6e4d1f839edbe64a65a6a1d543fe7147f09a8b0eabf8b05407d6af6f25d15d34` |
| `20261202_003` | `db/egon-mp/V20261202_003__tianshu_tenant_ingress_route_publication.sql` | `89ba7a4b183c7fd3d1c8230a73db1a3f2866eaae9a27be8a8d9fd67803a45188` |

候选 JAR 内受管清单 SHA-256 为 `3aab1f5ba5229c7e69fbc42beb9cfd263288b57b4586b9de81aaaca8988ab7b0`。离线校验 JAR SHA-256 为 `d192c4bddc938a311430c92486fc22ee874677807eec8d62692b7275d55bc5e3`。B2 切换用的正式 JAR 须按获批制品摘要和相同 manifest/SQL 内容复验。待授权窗口仍以实际库身份、历史行、对象、TLS 和恢复件检查为执行门槛。

守柄候选的 native rules 已存在于受保护候选工作区。与当前源码、已编译资源和 JAR 内 `BOOT-INF/classes/oauth-sharding-native.yml` 逐字节一致，SHA-256 为 `b3a29c33d02ea7b9c32519fb216716d70470dfd73f2c4beb8100be62cfec12d5`。从新 native rules 去掉两个 `oauth_primary.tianquan_oauth.oauth_ingress_identity_*` SINGLE 地址，结果与旧部署规则逐字节一致，旧→新 fingerprint 为 `cda1128849bdb2c14b1d2cabbd6223395c5706b1c909397636dc7a9a0cd02dfb` → `08c863d9ebe66bed824dd9b790b664503ebff7f370477e79e76c8a66f52e60c6`。守柄运行和迁移继续使用 JAR 内的 classpath 规则。现有文件路径及原件引用见同目录 `database-tianshu-persistence-proof.json`。

本次仅处理本机离线生成和校验，没有连接数据库或集群，也未构建 DataSource、启动应用或运行 migration CLI。
