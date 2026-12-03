# 剑身授权快照 503 只读复核

## 运行版本与事务

运行剑身源码 `5824a7b70e76fca359175319aa6ffad7c6b3e971`，镜像 `sha256:3719ad7521d1cfb5c2f72a47b2afdf0ecc83f5e1f3aa2d5353779832afff88f1`。

| 源码 | 执行内容 | 显式 SELECT |
|---|---|---:|
| `InternalAuthorizationController.java:108–127,222–228`，`PermissionRuntimeProofService.java:47–66,93–105` | SERVICE 认证之后校验完整租户、issuer、audience、client/app/source/system/scope，再独立校验受托 USER，包括守柄状态和审计。此段在授权快照事务前。 | 未计外部认证与审计 I/O |
| `PermissionRuntimeSnapshotRepository.java:72–74,137–162,275–306`，`JpaDatabaseClock.java:52–54` | 默认 `@Transactional`，数据库实测默认 READ COMMITTED。事务时钟，scope/tenant policy/USER 三处 `FOR SHARE`，另查当前启用、READY 生产者和部署资格。 | 5 |
| `RoleEligibilityService.java:79–85,165–223,279–306`，`JpaUserBusinessAccessRepository.java:111–127` | 单次快照先查询目标应用绑定和当前主体 Business grant。第一次有效目录查找才触发一次无过滤 `listApplications(null,null)`，后续同 build 复用这次成功结果。同步 HTTP 持有上述三个共享锁及 PRIMARY 连接。 | 2，另 1 次同步 HTTP |
| `JpaRoleActivationFactRepository.java:87–205,219–277` | 用户 auth/directory 版本、tenant policy、角色、继承、赋权、应用、DSD、全租户已激活 grant。对全租户角色涉及的每个独立应用再查一次本地绑定，Business 和目录 HTTP 通过上一行的请求内复用避免重复。 | 8 + A |
| `JpaUserActiveRoleRepository.java:92–107,180–204` | 按已验证本租户主体查 USER，批量读当前 active roots，无逐角色 SQL。 | 2 |
| `PermissionRuntimeSnapshotRepository.java:178–194,350–408,417–443,464–499` | 批量取目标权限、资源、数据范围，查快照头。只有完成前面的状态和资格验证后才可能复用快照头。发布新头另有 2 次 DML。 | 4（无角色或权限分支可减少） |

完整有权限路径每次快照调用是 21 + A 次源码可见 SELECT 和一次同步回调，A 是租户角色中独立应用的数量。edges 过滤还会对每条继承边线性扫描节点两次，复杂度 O(E×R)，同样没有当次热点证据。此计数不含 JDBC 事务设置、ORM 自动 flush、外部守柄状态读取和审计。返回 200 的旧天枢请求会先在安全过滤器加载，再在 `@PermissionResource` 方法守卫刷新。方法内投影仅从已验证主体取结果。

实际部署目录回调从 `TIANQUAN_JIANSHEN_LOGICAL_CATALOG_ORIGIN` 指向 `tianshu-admin-http-stable` ClusterIP Service 的 `18080` HTTP 端口和 `/internal/v1/tianshu/catalog/applications`，OAuth audience 保留天枢 canonical HTTPS `/api`，回调配置超时 `PT15S`。天枢到剑身的发信预算是 5 秒。

## PRIMARY 计划与关联

在 `BEGIN READ ONLY` 中核对主库、应用运行角色、同名库同 OID、TLS 主机名，`statement_timeout=15s`、`lock_timeout=2s`，结束 `ROLLBACK`。仅查看五条 SELECT 的估算计划。

| 旧源码 SELECT | 估算总代价 | 顶层估计行数 | 代表性访问路径 |
|---|---:|---:|---|
| 目标目录资格 | 37.71 | 1 | activation / pointer / qualification 有索引，较小元数据有顺扫 |
| 租户应用资格 | 16.33 | 1 | application 主键和 tenant application 状态索引 |
| 全租户 active grant | 18.86 | 1 | role-permission 小表顺扫后按各键探测索引 |
| 目标有效权限 | 26.22 | 1 | `ix_catalog_role_permission_lookup`、权限版本 bitmap |
| 目标数据范围 | 25.11 | 7 | `ix_data_rule_catalog`、引用主键索引 |

未发现可归因数秒延迟的执行计划。部分统计缺失，数据库未安装 `pg_stat_statements`，`track_io_timing` 关闭。08:19:21Z 只读活动抽样同时看到一条 `idle in transaction / ClientRead`、事务约 1.494 秒、未检测到阻塞者。此行缺少请求级关联。快照时间是固定事务时间，PG 不保留本次提交时间。

新五次已授权请求返回 `503 / 503 / 200 / 200 / 200`。按 trace 查询的 23 张守柄审计回执均首试 `STORED`。两次 503 的剑身 SERVICE 和受托 USER 都在失败响应前成功验证。三次 200 每次观察到两个完整的剑身 SERVICE→受托 USER 对。当前窗口只有一份匹配 S545 的天枢 scope `81000001` 快照，逻辑生成时间 `08:19:07.637288Z`，目录 `4`、策略 `46`、授权 `6`、快照头 fence `193`。
