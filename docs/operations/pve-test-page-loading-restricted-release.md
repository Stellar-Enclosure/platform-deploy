# 测试环境页面加载性能修复的受限发布记录

本稿覆盖测试租户 `119667689788309504` 的三个目录，业务、命名空间和环境分别为 `xingyuan`、`default`、`test`。三个精确候选均已通过原生 CI 和不可变制品核验。用户已明确批准本轮“执行本次三个目录受限发布并完成全局修复”，按本稿范围执行。上一轮对天枢 `d62b180045b60e3fe691a1b57d584cb18149fb5c` 的受限授权已收尾，本轮使用新的候选、CAS 和操作 ID。[上一轮授权收尾](../../evidence/pve-test/2026-11-30-tianshu-i18n/publisher-window.json)

## 候选与活动基线

| 目录与生产者 | 精确候选源码 | 受保护 GitLab CI | 制品与镜像 | 核对状态 |
| --- | --- | --- | --- | --- |
| `81000001` 天枢 `tianshu-java` | `29208178c31ff4778231de9c736bd858dea7b45a` | `251`，项目内编号 `17`，构建 ID `gitlab-251` | JAR `57be5faee89528599efa958524c14acf73421dd42ddf064737d2115efb912a4c`。镜像 `tianshu-admin@sha256:8903c8e2e1d273d31e92761cc56e33b74f466152ed7912f983e1a9cdcd4e264e` | 流水线成功。Harbor 实际镜像的 JAR 已与 CI 成品对比。离线对比仅有制品来源变化，权限、资源、文案和元数据均一致。 |
| `81000002` 守柄 `tianquan-shoubing-web` | `e2c889cbb75ae9ba2b8f620de8088c2658f774e9` | `254`，校验任务 `585`，镜像任务 `586`，构建 ID `gitlab-254-585` | Web 静态文件摘要 `1fb1ec4d40b65f1a22fa6835a123ee67e93bdf8ffb8caecd02a9268bc2d8fe34`。镜像 `tianquan-shoubing-web@sha256:990aacd74fad7838e723501d06aac74fd30df0262fbe1a32b4ec6917dc730d2d`。 | 流水线成功。CI 静态文件归档和 Harbor 镜像文件核对一致，权限和元数据摘要与活动版本一致。 |
| `81000005` 瑶光 `yaoguang-web` | `4f03b4955e0459e7c30e4fe02a06583583cb8caf` | `252`，校验任务 `582`，镜像任务 `583`，构建 ID `gitlab-252-582` | Web 静态文件摘要 `4cd36e15dd6d812d480f849ebb5b1371ee3fe723b997924254fac7398baa6332`。镜像 `yaoguang-web@sha256:2e9f4c1c0348128aecc69eb14eaaa38e70dc03d2aa62ba624a7ea09b1b13a977`。 | 流水线成功。CI 静态文件归档和 Harbor 镜像文件核对一致，权限和元数据摘要与活动版本一致。 |

| 生产者 | 候选 `manifestDigest` |
| --- | --- |
| `tianshu-java` | `2c0a3220ff4e00aad60254be4f47473349817c36bfbc05bce7d2477626e820bc` |
| `tianquan-shoubing-web` | `c612ae2fec1aa437f532eeffdf40a2dfad37918095b3b7cfa860ee14180d351a` |
| `yaoguang-web` | `6c1e09debcce4339ce9171bcdeefc9050ba81973ba508608671ed2026cd6f743` |

两个 Web 候选的完整 Manifest 按精确源码与 CI 构建复核，生产者模式均为 `FULL`，`clearIntent=false`。其余五个前端在不改变目录生产者的独立 GitOps 批次发布，天枢 Java 和守柄、瑶光 Web 在本稿授权后先注册到 READY，再按精确镜像部署和签发资格。[实现提交](../../evidence/pve-test/2026-11-30-page-loading/implementation-commits.json) [SDK、天枢候选证据](../../evidence/pve-test/2026-11-30-page-loading/release-candidates.json)

| 目录 | 已读活动版本与 CAS 基线 | 本次完整集合 |
| --- | --- | --- |
| `81000001` | 激活与 revision 均为 `3`，`tianshu-java` 版本 `3` | 选入新的 `tianshu-java` 注册版本。现有 JAR 为 `f4140b9e198cac81a340be503fa70d46f87654acee8664105f872dc0a68df97e`。 |
| `81000002` | 激活与 revision 均为 `9`，Java `7`，Web `5` | 保留 `tianquan-shoubing-java` 版本 `7` 并刷新资格，选入新的 `tianquan-shoubing-web` 注册版本。原 Web 摘要为 `fbde25c23d515dd771be2844027d1bcf8ec65010677ee6a489760aa7ed51ac20`。 |
| `81000005` | 激活与 revision 均为 `5`，Java `7`，Web `4` | 保留 `yaoguang-java` 版本 `7` 并刷新资格，选入新的 `yaoguang-web` 注册版本。原 Web 摘要为 `ac121fb133a9348e68ff9e71129b48f0bea3baae7155772ace189fe4aa90cdd9`。 |

守柄 Java v7 使用原提交 `9ae7e6a0fd53a108cdfde26bc785bc58890feea7`、构建 `gitlab-236` 和 JAR `68eb8a52b793e8aa58b2d51e52d0e078060931a9e3b3a3cfce594cb809b693c4`。瑶光 Java v7 使用原提交 `1eb3803bfc4edac314a14c409efd00180fb8a011`、构建 `gitlab-235` 和 JAR `ba4b15956663b821a55cc64cb861ff36f795cfb98b206d95fba358a9b2e4e530`。两个 Java 成员沿用原注册版本和运行绑定。其历史资格继续支撑原激活，新 CAS 需要基于真实部署重新签发有效资格。[守柄、瑶光既有发布证据](../../evidence/2026-11-29-portal-profile-sso/deployment-result.json)

三个新制品的 `policyDigest` 和 `metadataDigest` 已分别与下表的活动值核对一致。天枢与两个 Web 候选的离线逐项对比均未发现权限、资源或文案变化。提交注册前用原生计划确认无冲突、删除或授权扩展，并核对既有标识映射。Web 目录资格使用正式构建静态文件的制品摘要。镜像摘要用于校验部署，两者均需保存。

| 生产者 | 活动 `policyDigest` | 活动 `metadataDigest` |
| --- | --- | --- |
| `tianshu-java` | `e92e194d4391c3cee0ee23b7e95cfcf5a32692dcefbe84a58b720ce2ee44a193` | `4cd9cb84360d8b6d28cb2f550107039c61d033fa06dc7e3f78e201c23cdf4dc3` |
| `tianquan-shoubing-web` | `5ac2766c87fa8b295f8615b3bf7b048a01ca8af1d957937ae42c84e3b5ea18f1` | `8d90b0232918eb479b6107f53012a489eac4ec87142a3fa3af05a67371f9b6fd` |
| `yaoguang-web` | `d4a8cc12139df2c5af84d09086cfe0d7a8adb4a733f76f955c0db9b65a1a3587` | `b3dae323a32267349d94938cb2697d88c5c5ef8d9a42326191e9e747a418bbc3` |

## 申请的现有发布身份与权限

tenant 机器身份仅用于已列出的目录和生产者。统一使用测试租户的原生客户端凭据流程，Issuer 为 `https://shoubing.test.stellar.k8s.internal.egon.top/tenants/119667689788309504`，接收资源为 `https://jianshen.test.stellar.k8s.internal.egon.top/api`，对应共享 Resource `stellar-test-jianshen`。仅修改表内既有专用对象，操作前回读状态、版本、来源、凭据代数和 scope，并按读取的 CAS 写入，保留审计。

| 目录 | 既有身份与专用资源 | 本次目录能力与来源 |
| --- | --- | --- |
| 天枢 `81000001` | 临时恢复 `stellar-test-tianshu-catalog-register-service-platform`、`stellar-test-tianshu-catalog-register-service-tenant-a`、`stellar-test-tianshu-catalog-deploy-service-platform`、`stellar-test-tianshu-catalog-deploy-service-tenant-a`。对应专用 source Resources 为 `stellar-test-tianshu-catalog-register` 和 `stellar-test-tianshu-catalog-deploy`，仅恢复两个 tenant client 各自到共享接收资源的既有 `CLIENT_CREDENTIALS` grant。 | 注册 tenant client 仅有 `REGISTER`，部署 tenant client 仅有 `READ_DESCRIPTOR`、`QUALIFY_DEPLOYMENT`、`ACTIVATE`。目录 grant ID 分别为 `119963808883879936` 和 `119963808988737536`，`allowed_source_refs` 暂限 `29208178c31ff4778231de9c736bd858dea7b45a`，维持 `allowPermissionExpansion=false`。 |
| 守柄 `81000002` | 临时恢复 `stellar-test-browser-shoubing-publisher-platform` 和 `stellar-test-browser-shoubing-publisher-tenant-a`，以及专用 source Resource `stellar-test-browser-shoubing-publisher`、tenant client 到共享接收资源的既有 `CLIENT_CREDENTIALS` grant。 | Web 生产者限 `REGISTER`、`READ_DESCRIPTOR`、`QUALIFY_DEPLOYMENT`、`ACTIVATE`，来源限 `e2c889cbb75ae9ba2b8f620de8088c2658f774e9`。现行 Java v7 只需 `READ_DESCRIPTOR`、`QUALIFY_DEPLOYMENT`、`ACTIVATE`，来源限原 Java 提交 `9ae7e6a0fd53a108cdfde26bc785bc58890feea7`。该旧发布授权的扩展开关须在恢复凭据前收紧为 `false`。 |
| 瑶光 `81000005` | 使用下方四个已有启用状态的 client。专用 source Resources 为 `stellar-test-yaoguang-catalog-register`（`119806485850791936`）和 `stellar-test-yaoguang-catalog-deploy`（`119806486224084992`），两个 tenant client 到共享接收资源的 `CLIENT_CREDENTIALS` grants 分别为 `119806808745091072` 和 `119806809084829696`。两个专用 Resource 和两个 grant 均已启用，保持现有状态。 | 注册身份仅提交 Web，来源限 `4f03b4955e0459e7c30e4fe02a06583583cb8caf`。部署身份分别为新 Web 和既有 Java v7 读描述、签资格和激活，来源限新 Web SHA 和原 Java SHA `1eb3803bfc4edac314a14c409efd00180fb8a011` 对应各自生产者。保持 `allowPermissionExpansion=false`。 |

瑶光的四个 client 已通过只读回查确认。现有审计文件与集群 Secret 名称中未证实有可复用的发布凭据入口，因此本次申请已包含下表两项必要时的原生凭据轮换。对每个可从受控入口取得且与当前代数匹配的凭据，直接复用。对无法取得的 tenant 凭据，由原生 owner 按最新 CAS 对该既有 client 轮换一次。轮换后的代数以回读为准，client 继续保持 `ACTIVE`。

| 瑶光 client | 已读状态和凭据代数 | 本次凭据操作 |
| --- | --- | --- |
| `stellar-test-yaoguang-catalog-register-service-tenant-a` | `ACTIVE`，代数 `1`，对象版本 `92` | 仅用于本次 Web 注册，凭据不可用时可原生轮换一次。 |
| `stellar-test-yaoguang-catalog-deploy-service-tenant-a` | `ACTIVE`，代数 `1`，对象版本 `16` | 仅用于本次两成员的读取、资格和激活，凭据不可用时可原生轮换一次。 |
| `stellar-test-yaoguang-catalog-register-service-platform` | `ACTIVE`，代数 `1`，对象版本 `0` | 保持现状。作为既有专用资源的管理身份。 |
| `stellar-test-yaoguang-catalog-deploy-service-platform` | `ACTIVE`，代数 `1`，对象版本 `0` | 保持现状。作为既有专用资源的管理身份。 |

目录能力与 OAuth scope 按角色一一对应。注册使用 `tianquan-jianshen:permission-manifest:register`，部署使用 `tianquan-jianshen:permission-catalog:read`、`tianquan-jianshen:permission-catalog:qualify` 和 `tianquan-jianshen:permission-catalog:activate`。天枢和守柄只对 tenant 发布身份换票，配套 platform 管理身份沿用空的发布 scope。天枢和守柄原发布明文已经销毁，复用原生 owner 流程在本次受控窗口轮转所需既有发布 client。凭据明文只通过短期受保护文件交接。不新增客户端、角色或接收资源，不恢复泛用分支来源，不授予清空生产者权限，不修改共享鉴身接收资源或常驻身份。天枢常驻 grant `120778396118351872` 继续仅允许 `READ_DESCRIPTOR`，保留现有 OAuth 目录读取 scope。[天枢常驻授权证据](../../evidence/pve-test/2026-11-30-tianshu-i18n/authorization.json)

## 执行、失败处理与验证

1. 取得本稿三个精确候选的书面授权后，回读目标目录的完整活动集合和 producer、active CAS，以及发布 OAuth 和目录 grant 的现有状态。任何与已审核基线的实质差异都要先核对。对预先收紧的授权保留原值及回读证据，完成原生恢复后才换取发布令牌。
2. 对三个新候选逐一执行原生 `diff`、`sync`、`status`。校验计划与离线 Manifest 对比一致，任务到达 `READY` 并取得来源回执后继续。守柄、瑶光沿用两个 Java v7 的原来源回执。
3. 同步候选镜像并取得平台可信的实际部署观察，核对镜像摘要、Pod 就绪状态和真实制品。天枢读取可执行 JAR，守柄和瑶光读取对应静态目录的 `permission-build.json` 并核对 Web 制品证明。以新观察签发三个候选资格，同时按既有两个 Java v7 原制品新签两份资格。只提交仍在有效期的资格。上述 Java v7 应继续保持当前镜像、原 JAR 和原运行绑定。
4. 按目录重读完整生产者集合和活动 CAS，以原生 API 提交完整集合并回读已激活描述符。天枢将 Admin 的实际注册版本、Manifest 和真实 JAR 摘要同步到鉴身运行绑定。天枢其他运行角色和迁移任务使用同一候选镜像，制品字段遵循各自现有配置语义。守柄和瑶光继续使用现有 Java 运行绑定，其 Web 活动成员更新为本次新资格。若响应中断，以原操作 ID 查询状态和不可变描述符，确认提交结果后再处理。未完成的目录以实际状态为准，已完成的目录单独保全证据。
5. 无论成功还是中止，都在同一发布窗口收尾。天枢四个临时 client、两个专用 source Resources、两个目标 grants 和守柄两个临时 client、一个专用 source Resource、一个目标 grant 恢复 `DISABLED`。恢复临时修改的来源和能力原值，先关闭临时发布身份再恢复守柄旧扩展标志。瑶光恢复本次临时收紧的来源、能力和授权初态。用受控的临时租约验证停用后的发布换票均为 `401 invalid_client`，然后销毁本次临时明文，终止辅助进程并按 UID 清理临时 Job 和 Secret。保存脱敏 CAS、操作 ID、凭据代数、回读和清理证据。
6. 回读各目录的活动描述符、GitOps 同步状态和新副本镜像。使用真实测试会话按相同路径测试首次进入、同应用新页面、返回已访问页面、切换语言和退出重登，记录接口耗时、请求数及页面可操作时间。确认退出后旧会话数据无法复用，匿名天枢 admin bundle 继续返回 401。[性能基线和测量方法](../../evidence/pve-test/2026-11-30-page-loading/baseline.json)

在 CAS 之前若候选部署验证失败，可恢复上一镜像与绑定并保留此前活动目录。CAS 完成后需要回退时，先核对回退制品的来源授权是否有效，为真实回退制品取得有效资格，再以完整集合 CAS 与 GitOps 配置共同回退。单独回退镜像会造成活动资格与实际部署失配。
