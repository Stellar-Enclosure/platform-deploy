# 天枢租户 CTE 修复的受限制品发布

本文件记录本次单独批准的后端发布操作范围。原先批准的只读运行授权不包含本节的注册、资格签发或激活权限；用户随后明确授权“本次受限发布并完成修复”，本次操作已执行并关闭临时授权窗口。

## 已准备的修复

候选源码提交是 `d62b180045b60e3fe691a1b57d584cb18149fb5c`。只为两个 Mapper 的 CTE 传递 `tenant_id`，使真实租户拦截器追加的条件有对应列；租户、目录、来源和软删除条件均保留。回归结果为 42 项定向测试通过，其中 5 项使用隔离 PostgreSQL；另以 TenantLine、ShardingSphere 5.5.3 和 PostgreSQL 18 复现失败并验证修复。

修复前的运行故障见[Mapper 诊断证据](../../evidence/pve-test/2026-11-30-tianshu-i18n/mapper-exception.json)。

## 必须满足的制品与目标约束

- 目标仅为测试租户 `119667689788309504`、目录 `81000001`、生产者 `tianshu-java`，业务维度为 `xingyuan/tianshu/default/test`。
- 使用该精确源码提交的受保护 GitLab CI，回读真实可执行 JAR、镜像摘要、完整 Manifest 与构建编号。
- 与当前激活版本 2 比较，`policyDigest` 必须仍为 `e92e194d4391c3cee0ee23b7e95cfcf5a32692dcefbe84a58b720ce2ee44a193`，`metadataDigest` 必须仍为 `4cd9cb84360d8b6d28cb2f550107039c61d033fa06dc7e3f78e201c23cdf4dc3`。计划必须无冲突、无授权扩展；不满足即中止。
- 使用新的真实 JAR/Manifest 摘要和部署观察签发资格。不能沿用旧 JAR 摘要或绕过运行时制品绑定。
- 激活前重新读取完整生产者集合和当前 CAS；只替换本生产者的候选版本，其他成员保留。不能假设版本号或复用过期资格。

## 本次批准的临时发布授权

复用已有的有限发布配置，仅在本次登记、资格签发和激活窗口恢复以下现有对象；操作前逐项读取真实状态和版本，以 CAS 更新并审计。

- 注册身份 `stellar-test-tianshu-catalog-register-service-platform` 和 `stellar-test-tianshu-catalog-register-service-tenant-a`，及其既有 source Resource `stellar-test-tianshu-catalog-register` 和到 `stellar-test-jianshen` 的客户端凭据授权。tenant 身份仅使用 `tianquan-jianshen:permission-manifest:register`；platform 身份的 scope 集合保持为空。
- 部署身份 `stellar-test-tianshu-catalog-deploy-service-platform` 和 `stellar-test-tianshu-catalog-deploy-service-tenant-a`，及其既有 source Resource `stellar-test-tianshu-catalog-deploy` 和到 `stellar-test-jianshen` 的客户端凭据授权。tenant 身份仅使用目录读取、资格签发与激活 scope；platform 身份的 scope 集合保持为空。
- 对应的鉴身目录服务授权只作用于上述 tenant 身份、目标目录和 `tianshu-java`。部署来源仅允许本次精确提交 `d62b180045b60e3fe691a1b57d584cb18149fb5c`，保持 `allowPermissionExpansion=false`。
- 历史租约已在验证令牌端点拒绝后销毁临时凭据明文，无法直接复用旧秘密。按现有原生 owner 恢复流程，为这四个既有发布 client 做本次所需的短期凭据轮转，以最新 CAS 和凭据代数读取、签发；只对两个 tenant 发布 client 申请发布令牌，platform client 的 scope 集合保持为空。不新增客户端、账号或角色。
- 天枢的常驻运行身份继续仅保留已批准的 `READ_DESCRIPTOR`，不借用发布身份运行应用。

完成或失败退出时恢复这批发布对象原先禁用的状态，核对两个 tenant token endpoint 再次拒绝发放令牌，销毁本次临时凭据明文，保留脱敏审计与回读。不能原样重跑历史 driver 中硬编码的旧版本、旧 CAS、旧提交或旧资格。

## 发布后验收

在同一受控发布中同步后端镜像、`TIANSHU_ARTIFACT_DIGEST` 和鉴身目录的目标生产者/制品绑定。等待 GitOps 同步和相关副本就绪，再以真实登录会话验证英文、中文 bundle，Portal 语言菜单和顶部应用切换。保留匿名 admin bundle 的 401。回退也必须取得有效资格并执行完整 CAS，不能只回退镜像。

## 本次执行结果

- 受保护 CI 为 GitLab pipeline `247`；实际镜像为 `tianshu-admin@sha256:aafe1cf6febff1ce0e017a8617d6fee88970fde34243e704a89cf78d534e94c8`，真实 JAR 摘要为 `f4140b9e198cac81a340be503fa70d46f87654acee8664105f872dc0a68df97e`。完整 Manifest 比较无权限、资源或消息变更，无冲突、无授权扩展。
- 原生注册得到生产者版本 `3`，资格 `120790686429302784` 在有效期内完成激活；目录激活版本和 revision 均为 `3`，操作为 `d5947b17-9f60-54fd-a426-31b8c75753ba`。不可变描述和主库回读一致，见[激活证据](../../evidence/pve-test/2026-11-30-tianshu-i18n/backend-activation.json)。
- 临时窗口于 `2026-11-30T07:40:05Z` 关闭：四个发布 client、两个独立 source Resource、两个 target grant 均恢复 `DISABLED`；两个 tenant 发布令牌端点均为 `401 invalid_client`；临时明文、Job 和 Secret 已清理。运行身份继续仅保留目标目录的 `READ_DESCRIPTOR`。见[授权窗口关闭证据](../../evidence/pve-test/2026-11-30-tianshu-i18n/publisher-window.json)。
- GitOps 配置提交 `e44cef16e4d16b2bee0f638dbec38cc4613ae473` 已同步；鉴身四个新副本、天枢 Admin 三个副本、Portal 和天枢前端各两个副本均已就绪。
