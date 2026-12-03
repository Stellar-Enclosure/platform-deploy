# 旧天枢五次复测与剑身热路径定向定位

本轮执行窗口为 `2026-12-03 08:17–08:26 UTC`。用户补充授权一次原生 HUMAN 登录和五次 GET 自带的快照、审计写入。没有直接修改数据库、权限、配置、集群或镜像，没有构建、发布或开启 B2。以下时间均为 UTC。

**结论：这是冷路径超出 5 秒预算、热路径仍有重复快照开销的问题，不是只有第一笔慢、后续毫秒级，也不是每次请求都失败。** 本轮两次 503 的剑身请求都有同 trace、同 span 的真实 HTTP 200 exemplar，证明下游晚于上游预算完成；该证据比上一轮独立时间窗的 10.193 秒样本更强。

## 五次结果

同一合法原生 HUMAN Token、同一现有管理主体 `S-545b45d36f48`，精确五次、串行、无重试，每次返回后等待约 1.5006 秒。

| 次数 | 开始 UTC | HTTP | 客户端总耗时 ms | 天枢 SERVER ms | 同 trace 剑身快照 SERVER ms | 实际响应码 |
| --- | --- | ---: | ---: | ---: | --- | --- |
| 1 | 08:19:03.753 | 503 | 6694.139 | 6685.786 | 6338.275，随后返回 200 | TIANQUAN_JIANSHEN_AUTHORIZATION_UNAVAILABLE |
| 2 | 08:19:11.948 | 503 | 6681.207 | 6671.167 | 5494.394，随后返回 200 | TIANQUAN_JIANSHEN_AUTHORIZATION_UNAVAILABLE |
| 3 | 08:19:20.130 | 200 | 4950.769 | 4941.646 | 2428.361 + 2142.850 | 10000 |
| 4 | 08:19:26.581 | 200 | 4932.997 | 4926.380 | 1999.153 + 2569.051 | 10000 |
| 5 | 08:19:33.015 | 200 | 4404.605 | 4398.296 | 2006.349 + 2020.746 | 10000 |

五次状态、响应头、错误体或成功体、关联 ID、耗时均已保存。两份 503 body 的原始字节 SHA-256 均为 `67501cd25729627b3e93a13368a4f205d7d7afb4c9cc16ddf72c5d9913a5b49a`，本轮错误码来自真实 body，不是长度推断。三次成功均核对管理员摘要、天枢控制 scope `81000001`、revision `4` 与原业务权限，未增加三项 tenant-ingress 权限。

本次不能称作可控制的 JVM 冷启动实验：没有重启、清缓存或固定负载均衡到单 Pod。可确认的是前两笔落到不同剑身 Pod 时更慢，后续成功，但只有五次样本，不能由此推算长期失败率或认为所有 Pod 已预热。

## 源码定位与真实慢段

核对的是线上旧版本：天枢 `29208178c31ff4778231de9c736bd858dea7b45a`，剑身 `5824a7b70e76fca359175319aa6ffad7c6b3e971`。源码行号按这些提交，不把候选代码当现场。

1. **同一次天枢请求重复读取快照，已获源码和两次 SERVER span 双重证明。** `Rbac3BearerAuthenticationFilter` 首次调用 `userDetailsLoader.load`；`@PermissionResource` 方法授权经 `Rbac3MethodAuthorizationManager` 到 `PermissionExecutionGuard.requireUser` 再调用 `snapshots.load`。`CurrentEffectivePermissionView.current` 本身只读已验证上下文。两次 503 都在第一轮失败，因此消除第二轮能降低正常开销，但不能单独救回首轮超时。
2. **剑身快照事务内同步回调天枢目录。** `PermissionRuntimeSnapshotRepository.current/build` 先取得 scope、tenant policy、user 的 `FOR SHARE`，占用 PRIMARY 连接；`RoleEligibilityService` 再经 `HttpDdcCatalogGateway.listApplications(null,null)` 同步 GET 天枢 `/internal/v1/tianshu/catalog/applications`。实际回调超时为 `PT15S`，外层天枢取票加快照 HTTP 的总预算只有 `5s`。快照 head 的复用检查位于这些工作之后，已有热 head 也不会跳过前面的目录 HTTP 与资格校验。
3. **这是带认证的多层串行链，不是一个本地快照 SELECT。** 剑身入站 SERVICE 与 delegated USER 各自进行守柄权威状态读取和严格审计；目录回调又经过天枢 SERVICE 认证、守柄状态/审计以及方法 SERVICE policy 检查。后者静态调用会回到剑身的 policy GET。冷 SERVICE 票获取可再增加往返，不能把所有时间归给 SQL。完整未命中额外缓存/拒绝分支的静态路径至少包含四组守柄状态+审计（八次同步 HTTP），另有目录 GET 和 policy GET；这是调用图基线，不是按本轮跨 trace 数据还原的逐请求网络计数。
4. **目录回调本身有直接可观测的冷慢。** 八次目录 GET 均为真实 HTTP 200，SERVER 耗时依序为 `3560.022 / 1616.850 / 1666.270 / 1352.076 / 1148.889 / 1439.962 / 1193.613 / 1282.437 ms`，分别完整落入唯一一段剑身业务区间。它们使用独立 trace，SDK 未传播该调用的父 trace，故保留“时间包含关系”限定。最慢回调的安全过滤链为 `1601.564ms`，其中 IdpBearer 到 Anonymous 为约 `1592ms`；进入业务后的 secured request 为 `1955.049ms`。后续 SERVICE 身份段约 `278–612ms`。secured 段没有对应单请求 policy child，不能把其全部时间硬分配给 policy 或 SQL。
5. **SQL 有可安全优化的循环，但未证实缺索引造成这次秒级慢。** 有角色和权限的完整快照路径包含 `21 + A` 条显式 SELECT，`A` 是全租户角色涉及的不同 application 数；不是每个角色都重复查一次。一次请求内 Business grant 和 live 目录读取已经复用，权限、资源、data scope 查询也是批量。另有角色继承边对节点线性扫描的复杂度问题，但没有本次 CPU 热点证据。只有发布新 head 时额外执行两个 DML；本轮只有一份新增匹配快照，不能把 warm 成功当作省去了前置资格与目录工作。
6. **没有发现此正式认证路径读取 Redis 的证据。** 使用 projected JWKS 本地文件和数据库权威状态路径，签名验证本地完成；ProjectedJwksTrustStore 有本地 synchronized 文件校验，SERVICE 票有有界执行器/缓存与 single-flight。不能把这些进程内同步误称为 Redis 分布式锁。真实数据库共享锁与连接是在目录 HTTP 期间持续持有的。

完整 Java/SQL 方法及行号计数见 `snapshot-path.md`。天枢旧版本没有候选中的 `DdcLogicalCatalogOutputConfiguration`，本报告未将候选输出复查逻辑套到旧现场。

## 只读 EXPLAIN

在真实 PRIMARY、TLSv1.3、`BEGIN READ ONLY` 中执行五条 SELECT 的普通 `EXPLAIN`，无 `ANALYZE`、无 DDL/DML，最终 `ROLLBACK`。

| 查询 | 估算总代价 | 顶层估计行数 | 关键路径 |
| --- | ---: | ---: | --- |
| 目标目录资格 | 37.71 | 1 | activation / pointer / qualification 索引可用 |
| 租户应用资格 | 16.33 | 1 | application 主键、tenant application 状态索引 |
| 全租户 active grant | 18.86 | 1 | 小表顺扫与按键索引探测 |
| 目标有效权限 | 26.22 | 1 | ix_catalog_role_permission_lookup、权限版本 bitmap |
| 目标 data scope | 25.11 | 7 | ix_data_rule_catalog、引用主键 |

这些是优化器代价，**不是毫秒或实测执行时长**。没有支持“先加索引即可解决本次问题”的计划证据。统计有缺口，pg_stat_statements 不存在、track_io_timing 关闭；单次无阻塞抽样不能排除全部历史等待。

## 建议一次性修复包：不先发纯埋点镜像

这是供确认的方案，本轮没有实现、构建或改配置。

- **天枢精确端点只做一次临近方法授权的新鲜加载。** 仅限 REQUEST/GET/精确路径与 manifest key `tianshu.api.authorization.current`，重接早期 `DdcTenantContextFilter` 与方法 guard 对 Rbac3UserDetails 的依赖。保留已验证 USER、bearer proof、issuer equality、租户/header、scope、完整 manifest/artifact/catalog/policy 绑定、有效期和审计。方法授权与响应使用同一份刚取得的快照，下一独立请求重新验证。不能直接删掉方法校验、只跳过过滤器或全局缓存权限。
- **同时修正已实测不足的读取预算。** 建议将该消费者/读取的有界预算作为 `12s` 候选进入同一修改包和隔离验证：本轮已直接测得 `6.338 / 5.494s` 的成功下游，原 5 秒对这两笔不足；历史独立 `10.193s` 样本只用于留裕量的场景，不是本轮冷上限。默认值和其他消费者不自动扩到 12 秒；这是显式契约/参数修订，不是当前 5 秒配置可直接填 12。deadline 覆盖 SERVICE 取票与 HTTP body，超时取消、不自动重试，返回前仍重验 token/snapshot/绑定有效期。嵌套目录请求须遵守剩余预算，不能继续无条件用 15 秒独立等待。当前 web-sdk 源码的 bootstrap 默认是 15 秒，天枢未显式覆盖；必须核对封存 bundle、Gateway 实值及前置 IdP/审计/排队余量，不能认为 12 秒天然适配外层 15 秒。不将延长预算当作缩短了下游耗时。
- **剑身只批量合并 A 个同类资格 SELECT。** 保留全租户角色图、跨应用 DSD、原有效期和全部资格语义，不随意裁成只查询目标应用。继续保留实时目录读取。当前目录返回没有权威 generation/lease，不能仅凭剑身本地版本就把 HTTP 无条件移到事务外；否则会改变天枢禁用目录时的拒绝边界。
- **必要观测随实际修复同批加入。** 固定阶段码、耗时、剩余预算、状态类别和安全异常族即可，不记录票、proof、原始认证头或敏感异常消息，不把 requestId 用作 metric label。无需先上线诊断镜像。
- **发布前先在隔离验证中完成一次验收。** 覆盖首笔和热请求、普通并发、pool=4 不增长、有界排队/过载拒绝、下一请求立即观察撤销、issuer/tenant/header/scope/资格/manifest/artifact/expiry/审计故障，以及其它原业务路径行为不变。只通过单请求五笔不能承诺生产稳定或并发余量，未验证 12 秒前也不能声称该候选已修复。

预计重新封存 `tianshu-admin` 与 `tianquan-jianshen-admin`。共享 Jian Starter 若修改，发布新不可变 Maven 坐标，并仅更新实际采用它的消费者。两份新 JAR 的 artifact/producer/qualification 绑定也必须按既有流程更新和回读；不能只替换 OCI digest。守柄 Admin、其他业务镜像与四前端以复用为基线；只有端到端时限验证证明必须改前端时才把对应前端纳入同一批交付。10 个现有 digest 本轮均未改变。

## 现场与凭据回执

一次原生登录、五次业务 GET，无业务重试、无新增 consent、无改权。23 条同 trace 守柄审计均首尝 STORED。凭据副本、cookie、PKCE 已清理，Token 仅进程内存，进程已退出；票的原生到期时间为 `08:24:03Z`，未额外执行撤销。原始凭据文件未变。

`08:25:22Z` 最终资源基线与 B2 停步基线一致：Gateway UID/RV/7 listener、旧 7 Route、25 Deployment、25 Service、4 个暂停 App 及 source/no-operation、17 个冻结 HPA、剑身原 3 Pod 与 endpoints 均一致，无新 Namespace。SQL 核查没有写库；只有上述获批原生登录与五次 GET 的附带写入。当前不开放 B2，也不恢复 Argo/HPA。
