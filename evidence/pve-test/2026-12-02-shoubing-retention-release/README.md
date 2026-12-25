# pve-test 手秉保留清理修复发布记录

2026-12-02 UTC。环境为 `pve-test`，集群 UID 为 `d0273516-a649-4372-8292-01e7b69f9b79`，手秉权限目录作用域为 `81000002`。手秉后端和剑身对该作用域的运行绑定已对齐至目录修订 14。Wave A 处于 `Synced / Healthy`，自动同步回到原配置。发布权限在 04:51:06.630Z 关闭，04:53:52.339Z 使用普通账号完成登录、签发和两项受保护读取。

## 制品来源与 GitOps 变更

| 项目 | 核验证据 |
| --- | --- |
| 手秉源提交 | `f409315bceb6a153e981739ce811d73494a52927`，仅推私有 GitLab 的 `dev` |
| 源码测试 | 发布前本地 57/57 通过 |
| 正式流水线 | GitLab 项目 13，流水线 271 在 04:25:30Z 查询为 `success`，提交与私有分支一致 |
| 正式作业 | 634 `stellar-ci-files`，632 `verify-build`，633 `build-image` 均成功 |
| 实际镜像 | `harbor.k8s.internal.egon.top/stellar-enclosure/tianquan-shoubing-admin@sha256:21995b3a0a6a2e726cb6bd09c5bc43f5b2e62f9658650032c77c5adc66d1285b` |
| 可执行 JAR | `d5d6e9e60477079746f291fc6bccf7fcdf75b812320ffba10066d580f341dccf`。作业 632 的归档、Harbor 按摘要读取的镜像内 JAR、最终两副本的 `/app/app.jar` 字节一致 |
| GitOps 最终提交 | `bf59ef191f7ff80d1c2bac38bef1cd5ee5a4d157`，已从私有 GitLab `dev` 回读 |

正式 JAR 的权限清单记录相同源提交和构建 `gitlab-271`。权限策略摘要 `e44a9ac75d9be26f0e5b48a16ca8299338a564c9c12d6db9c02788a8c71e836e` 和元数据摘要 `a53fb6d53a73e68433bf01012bf09712141c146f7a6f434cfc7a5ff4ba18073a` 与旧制品一致。权限目录计划无变更项、无冲突、无权限扩张。旧新 JAR 的 356 条 `BOOT-INF/lib` 路径一致，剑身授权 SDK 和客户端归档字节一致。三份本项目 reactor 库只有归档封装差异，内部条目的 CRC 和大小一致。

本次最终提交涉及三个源文件。

- `overlays/pve-test/wave-a/java.yaml` 更新手秉 stable、canary 的应用镜像、初始化镜像和 JAR 摘要。
- `overlays/pve-test/wave-a/jianshen-runtime.yml` 仅更新作用域 `81000002` 的 Java 生产者版本、JAR 摘要和权限清单摘要。
- `overlays/pve-test/images.lock.json` 更新手秉镜像记录和流水线来源。该镜像的 Trivy 结果标为 `NotObserved`。

Wave A 共渲染 59 个 Kubernetes 对象。除了两套手秉 Deployment 的制品引用，另外只变化剑身 Deployment 的运行配置引用及生成的哈希 ConfigMap。剑身范围内的其他目录绑定、镜像、模板字段维持原值。核验覆盖 shared、Wave B 和 Wave C 的渲染结果，未发现这次作用域或制品摘要的其他发布引用。

| 剑身对手秉的运行绑定 | 旧 | 新 |
| --- | --- | --- |
| Java 生产者版本 | 7 | 8 |
| JAR SHA-256 | `68eb8a52b793e8aa58b2d51e52d0e078060931a9e3b3a3cfce594cb809b693c4` | `d5d6e9e60477079746f291fc6bccf7fcdf75b812320ffba10066d580f341dccf` |
| 权限清单 SHA-256 | `d2150b0cb9f94357baa9ac04dea0826c2ed6da93e02ce1fc0349b054667e1acf` | `e3234a389d53b7f612ee49dacfdb55faebc798d58a2b3e87f4af9fb623756be0` |
| 配置引用 | `jianshen-runtime-9cmh484822` | `jianshen-runtime-5594tch7f4` |

剑身在进程启动时从挂载的 `/etc/stellar/runtime/application.yaml` 加载绑定。最终三个剑身应用容器的挂载文件 SHA-256 均为 `91912cf5462acd7c30cb13a400121a24e30a270cdc517db230d7c9eb2876aba0`，与私有 GitLab 渲染配置一致。旧 ConfigMap 有 `IgnoreExtraneous` 标记，UID `824ec28b-7052-4462-b2ef-db78044c11b7` 保留，可供回切。验证结果显示保留旧 ConfigMap 时 Wave A 仍为 `Synced / Healthy`。

## 目录切换与回退

| 目录修订 | UTC | 组合与结果 |
| --- | --- | --- |
| 11 | 切换前 | Java 7 / Web 7 |
| 12 | 04:32:45.182Z | 首次发布 Java 8 / Web 7。手秉自身健康，受保护读取复验连续 403。剑身仍加载 Java 7 固定绑定，其运行快照读取日志为 `AUTH_DEPLOYMENT_BINDING_MISMATCH` |
| 13 | 04:36:04.418Z | GitOps 回退提交 `3284c6786b9bac314c5b5596ecfa6eca3a643c11` 的树与原基线一致。选择性回滚两个手秉 Deployment，对 Java 7 / Web 7 重新资格确认后回切。04:36:49.738Z 旧版签发 0.797 秒，两项读取 HTTP 200 |
| 14 | 04:47:15.208Z | 先选择性创建并校验新哈希 ConfigMap，再选择性滚动剑身和两个手秉 Deployment。对实际 Java 8 / Web 7 做新资格确认，整组按预期修订 13 激活，API 与数据库回读一致 |

最终手秉 stable 两副本分别在 worker01 和 infra01，UID 为 `b9477214-80e9-40aa-9d89-a2b2914155ef` 和 `c35d579c-deae-4146-83dd-ac3ffecc90b6`。Canary 保持 0。两次发布都使用显式 Argo CD 资源清单。最终滚动时，手工操作未显式传入原同步选项，剑身在线副本数被写回清单默认的 2。04:45:29.750Z 以同一 Deployment UID、资源版本与当前值为前置条件，恢复到原在线副本数 3。激活前已复核三副本全部就绪。HPA 策略和 GitOps 默认副本数保留原值。回退脚本现在显式传入原应用的同步选项，包括 `RespectIgnoreDifferences=true` 和 `ServerSideApply=true`，服务端 dry run 已通过。

四项原有迁移及初始化 Job 的 UID 与启动时间在发布前、首次回退后和最终发布后相同。

| Job | UID | 原启动时间 UTC |
| --- | --- | --- |
| `stellar-permission-test/shoubing-migrate` | `e9ade5ad-6c76-42a2-9891-e96d0b02e9b3` | 2026-12-01 16:41:56Z |
| `stellar-permission-test/jianshen-migrate` | `1fb6a301-d030-4fab-80ab-5eebb66fbda9` | 2026-12-01 16:41:56Z |
| `stellar-permission-test/jianshen-iam-runtime-grants` | `7f97b7f0-879c-48ca-bed2-d101185abecc` | 2026-12-01 16:42:17Z |
| `stellar-platform-test/tianshu-migrate` | `5eae5e9a-0ef6-403f-91c1-31bcda409424` | 2026-12-01 16:41:56Z |

## 收权与真实请求验证

- 第二次发布窗口在 04:42:28.940Z 开启。Java 和 Web 仅允许对应提交的目录读取、部署资格确认和激活。
- 04:48:10Z Wave A 自动同步恢复为原 `selfHeal=true`、`prune=false`。
- 撤销首次发生并发版本冲突。核对资源身份并清除本窗口临时资源后，沿相同撤销操作重试，04:51:03.229Z 获得成功收据。收据记录禁用两客户端、一个源资源并处理一项授权。数据库独立回读确认租户和平台的两个发布客户端均为 `DISABLED`。
- 04:51:06.630Z 核验发布客户端签发被拒绝，HTTP 401 `invalid_client`。两项目录授权恢复原有设置，临时 Job 和 Secret 均为 0，临时凭据文件已删除。Runner 与 worker02 临时容量设置在发布之前已恢复。
- 04:47:59.635Z 普通账号完成新会话 PKCE 签发，HTTP 200，2.054 秒。本人读取与权限视图均返回 HTTP 200。04:53:52.339Z 在收权之后复验通过，签发 0.587 秒，本人信息与同一访问身份匹配，权限视图显示作用域 `81000002`、目录版本 14、原有本人读取权限，业务码 10000。该次安全追踪编号为 `5793278734bb5ed16fece393e0d28ef2`。

旧版和新版均观测到剑身授权链路间歇性 HTTP 503 `TIANQUAN_JIANSHEN_AUTHORIZATION_UNAVAILABLE`。第二次切换后的成功样本证明新版目录绑定和普通账号权限读取可用，间歇性超时仍有独立观测记录。整点清理和签发锁等待由发布后的单独观察窗口验收。


## 05:00 UTC 整点运行验收

12 月 2 日 01:00 AST（05:00 UTC）进行了发布后的真实整点对照。窗口从 04:59:55 至 05:00:50，前后验证同两个指定新版 Pod 和同一个 PostgreSQL 主库。数据库会话强制只读，500 毫秒采样，没有注入业务请求。

| 项目 | 旧版窗口 | 新版窗口 |
| --- | --- | --- |
| realm 行锁等待 | 发放语句至少等待 22.513 秒 | 最长观测 0.993 秒，阻塞点为提交 WAL |
| 自然 SERVICE token 发放阶段 | 23.031 秒 | 0.337 秒 |
| 该自然请求 HTTP 总耗时 | 23.375 秒 | 0.808 秒 |
| 清理结果 | 长锁链及模型校验失败 | 两副本清理 592 和 1 条，失败事件为 0 |

两副本任务仍各运行约 30.3 秒，按原预算推进。采到的 70 个不同 OAuth 事务最大年龄为 0.994 秒，其中 4 个明确清理写事务的最大观测年龄为 69 毫秒；未再捕获原有的整段清理阻塞发放链。新窗口自然发放 Trace 为 `aa0a5b32c85c48501ddd110f3490eeea`。

这是一轮整点窗口，只有一条自然发放 Trace。这里记录的是采样时刻所见的最大事务年龄，不能当作所有事务的精确时长，也不据此宣称全服务延迟分位数已达标。完整脱敏证据见 [retention-acceptance.json](retention-acceptance.json)。
