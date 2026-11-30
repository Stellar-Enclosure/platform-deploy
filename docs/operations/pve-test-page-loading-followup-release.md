# 天枢页面加载后续修复的受限发布审核稿

**正式候选已核验，待本轮单独授权。** 发布窗口保持关闭。上一轮授权已用于提交 `29208178c31ff4778231de9c736bd858dea7b45a`，其发布身份已停用。本次申请仅针对下列精确天枢 Java 候选。[上一轮发布窗口回执](../../evidence/pve-test/2026-11-30-page-loading/publisher-window.json)

## 目标与候选

- 唯一目录为 `81000001`，生产者为 `tianshu-java`，测试租户为 `119667689788309504`。业务、应用、命名空间和环境为 `xingyuan`、`tianshu`、`default`、`test`。
- 后续候选针对天枢四个只读逻辑目录查询减少同请求重复策略读取，并处理首次目录投影的并发竞争。本地回归核对了入口授权、字段策略、末端新鲜校验和租户隔离，以及冲突事务退出后重读已提交投影。发布后仍需真实测试会话验收。[本轮性能观察](../../evidence/pve-test/2026-11-30-page-loading/performance-runtime-diagnostic.json)
- 天枢 Web 的请求顺序和 Retry 修改单独发布，对应源码 `2a6f1f00aca0126d254e84e9997c11c90553bc84`、CI `260` 和镜像 `tianshu-web@sha256:a3c26290cd0456e271888556849b8fd42eeb0e703f994cdae82bffc236a2b688`。该前端不使用本稿申请的目录发布权限。[正式候选制品回执](../../evidence/pve-test/2026-11-30-page-loading/followup-candidates.json)

| 审核制品 | 状态 |
| --- | --- |
| 新源码提交 | `67825811319e1e6807a69f2e41e9b71ccf0b53cc`，父提交为 `29208178c31ff4778231de9c736bd858dea7b45a` |
| 受保护 GitLab `dev` CI | 流水线 `259`，项目内编号 `18`。任务 `599`、`600`、`601` 均成功，构建 ID 为 `gitlab-259`。 |
| 正式 JAR | Harbor 镜像内 `/app/app.jar` 的 SHA-256 为 `b322395805648773572d56195f51b40bc08e8b869cc01221d02e8b6ae487b5d4`，与 CI 任务 `600` 归档成品一致。 |
| 不可变 Harbor 镜像 | `harbor.k8s.internal.egon.top/stellar-enclosure/tianshu-admin@sha256:a30a65b5f7110b70db9b85aec4b8a2c39c56d29449bba7b583aaf11867dc54b5` |
| 正式 JAR 内的完整 Manifest | `FULL` 模式，`manifestDigest` 为 `b754ee49ab0d1580f67af86c51c67406e6f9d4b5cb8b1b14e783ab746cd46e9b`。包含 803 个资源、22 项权限和 1,456 条文案。 |
| 本地验证和审查 | 109 项测试通过，真实 PostgreSQL 18 隔离环境的并发投影探针通过，独立代码审查无 P1/P2。真实测试环境的性能与并发仍需发布后验收。 |

候选的 `policyDigest` 为 `e92e194d4391c3cee0ee23b7e95cfcf5a32692dcefbe84a58b720ce2ee44a193`，`metadataDigest` 为 `4cd9cb84360d8b6d28cb2f550107039c61d033fa06dc7e3f78e201c23cdf4dc3`。两者与活动版本一致。独立使用正式 PAC 工具离线对比，资源、权限和文案的新增、修改、删除列表全部为空。[正式候选及离线对比回执](../../evidence/pve-test/2026-11-30-page-loading/followup-candidates.json)

## 已读活动基线

测试主库只读回查显示活动 revision 与激活版本均为 `4`，策略版本为 `38`，唯一活动成员 `tianshu-java` 的生产者 head 与选中版本均为 `4`。活动 JAR 摘要为 `57be5faee89528599efa958524c14acf73421dd42ddf064737d2115efb912a4c`，基线镜像为 `tianshu-admin@sha256:8903c8e2e1d273d31e92761cc56e33b74f466152ed7912f983e1a9cdcd4e264e`。采集基线时，GitOps `71333068be847135197e1ba96627970028797f34` 已同步且健康，Admin stable 副本 4/4 就绪。[主库和运行基线](../../evidence/pve-test/2026-11-30-page-loading/followup-release-baseline.json)

| 摘要 | 当前活动值 |
| --- | --- |
| `manifestDigest` | `2c0a3220ff4e00aad60254be4f47473349817c36bfbc05bce7d2477626e820bc` |
| `policyDigest` | `e92e194d4391c3cee0ee23b7e95cfcf5a32692dcefbe84a58b720ce2ee44a193` |
| `metadataDigest` | `4cd9cb84360d8b6d28cb2f550107039c61d033fa06dc7e3f78e201c23cdf4dc3` |

已有离线对比作为审核证据。原生计划仍须核对资源、权限、文案、目标租户及既有 ID 映射，确认无冲突、清空或授权扩展。实际新生产者版本以这次登记回执为准，当前活动版本及 CAS 在写入前重新回读。

## 授权申请限于既有天枢发布对象

单独授权后复用测试环境原生 owner 流程。在窗口内以最新 CAS 恢复下表四个已停用的 client、两个专用 source Resource 和两个到共享鉴身的 tenant `CLIENT_CREDENTIALS` grant。上一窗口的临时明文已销毁，本次申请包含对这四个既有发布 client 各一次原生临时凭据轮换。

| 对象 | 当前只读回查 |
| --- | --- |
| `stellar-test-tianshu-catalog-register-service-platform` | `DISABLED`，凭据代数 `5`，对象版本 `13` |
| `stellar-test-tianshu-catalog-register-service-tenant-a` | `DISABLED`，凭据代数 `5`，对象版本 `47` |
| `stellar-test-tianshu-catalog-deploy-service-platform` | `DISABLED`，凭据代数 `5`，对象版本 `13` |
| `stellar-test-tianshu-catalog-deploy-service-tenant-a` | `DISABLED`，凭据代数 `5`，对象版本 `35` |
| source Resource `stellar-test-tianshu-catalog-register` 和 `stellar-test-tianshu-catalog-deploy` | 两者 `DISABLED`，版本均为 `10` |
| 注册和部署 OAuth grants `119963656328650752`、`119963659365326848` | 两者 `DISABLED`，版本均为 `9`，接收资源版本 `1` |
| 注册目录 grant `119963808883879936` | 启用，版本 `4`，仅 `REGISTER`。原来源为 `252cc3fd6a69b3377a3600de1e9607d3b21fcd59` |
| 部署目录 grant `119963808988737536` | 启用，版本 `7`，仅 `ACTIVATE`、`QUALIFY_DEPLOYMENT`、`READ_DESCRIPTOR`。原来源为 `252cc3fd6a69b3377a3600de1e9607d3b21fcd59` 和 `2e432e561f1f5c9aa7bde0d09b01276a6360c675` |

只对两个 tenant 发布身份换票，platform 管理身份的发布 scope 保持为空。租户 Issuer 为 `https://shoubing.test.stellar.k8s.internal.egon.top/tenants/119667689788309504`，接收资源为 `https://jianshen.test.stellar.k8s.internal.egon.top/api`。注册仅用 `tianquan-jianshen:permission-manifest:register`。部署仅用 `tianquan-jianshen:permission-catalog:read`、`tianquan-jianshen:permission-catalog:qualify` 和 `tianquan-jianshen:permission-catalog:activate`。两个目录授权的来源暂限 `67825811319e1e6807a69f2e41e9b71ccf0b53cc`，维持 `allowPermissionExpansion=false`。

常驻身份 `stellar-test-tianshu-service-tenant-a` 的凭据代数 `1` 与目标 grant `119671386274562048` v1 保留目录读取 scope。目录 grant `120778396118351872` 继续启用，版本 `0`，唯一能力为 `READ_DESCRIPTOR`。共享接收 Resource `stellar-test-jianshen` 保持启用和版本 `1`。本稿仅涵盖天枢一个目录，守柄和瑶光的已结束发布窗口不在范围内。

## 获得具体授权后的执行与收尾

1. 回读两测试主库、活动成员、各授权及当前 CAS、原生 owner 所需的临时资源和凭据代数。核对候选的真实制品和授权回执，准备独立短时窗口与退出清理。在启用发布身份前收紧来源。
2. 用精确候选 Manifest 执行原生计划、注册和状态回读。计划通过权限、元数据和 no-expansion 核对后才注册。等待 META `READY` 和不可变源回执。保留每个操作的 UUID 以便处理状态未知。
3. 在测试环境观察实际候选部署，核对运行镜像、Admin JAR、健康状态和制品证据。以新实际生产者版本签发有效部署资格，然后按完整成员集合和最新活动 CAS 激活。
4. 读取不可变激活描述符，核对实际 producer 版本、Manifest、策略和 JAR 摘要。同步天枢运行镜像与鉴身绑定，Admin 使用真实 JAR 摘要，其他角色沿用各自制品字段语义。等待 GitOps 同步及相关副本就绪。
5. 成功或中止时都收尾。停用四个临时 client、两个专用 source Resource 和两个 target grants，恢复两个目录 grant 的原来源和能力。验证两个 tenant 换票端点均返回 `401 invalid_client`，销毁临时明文，按 UID 清理临时 Job 和 Secret，保存脱敏 CAS 和回执，再确认运行身份 v0 仍启用。
6. 以真实测试会话复测首次进入、换页、返回、语言切换、退出重登和隔离，记录逐请求状态、耗时和页面可操作时间。确认并发冷投影恢复、匿名 admin bundle 返回 401，且用户读取仍在自己的授权范围内。

候选部署在 CAS 前失败时，恢复原镜像和绑定并保留原活动集合。CAS 完成后若需回退，核对回退制品的来源授权，使用真实回退制品的有效新资格提交完整集合 CAS，并同步 GitOps。响应中断时，使用原 UUID 对照不可变描述符确定提交结果后再处理。
