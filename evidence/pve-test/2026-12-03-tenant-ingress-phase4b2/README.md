# Phase 4B-2 停步与恢复报告

**结论：B2 在现场 DDL 前停步，最终 Spec 为 BLOCKED，未完成双租户运行验收。** 三库新备份及独立全量读回通过；精确隔离恢复和迁移演练未运行，0/7 步通过。旧工作负载的恢复状态以本目录最终收尾回执为准，不以迁移前的静态检查替代。

八个旧组件于 **04:15:42Z** 恢复原副本，距 T0 **88分58.777秒**。04:16:08Z首次独立集群审计通过，**04:44:06Z** 的[最终只读复核](cluster-recovery.json)再次确认25个 Deployment 的 UID／完整 spec／镜像／原副本数与 T0 一致且就绪数量符合预期；八个恢复组件的15个新 Pod 均复用原 ReplicaSet，无模板滚动。旧 Gateway 七 listener、七 Route 和25个 Service 均与 T0 匹配，实际 Ready EndpointSlice 对账通过。四个 App 暂停及17个 HPA 固定值有意保留，并非所有集群状态都已回到 T0。

本轮远端维护与临时通道收尾于 **04:45:32.663452Z** 结束，T0起总计 **118分49.441秒**。没有通过恢复硬闸门，也没有进入现场DDL；120分钟截止为04:46:43.222583Z。本报告的[最终机器可读审计](spec-audit.json)明确区分备份PASS、隔离恢复未开始、旧工作负载恢复PASS以及双租户BLOCKED。

本轮依据用户逐项确认的 [b2-confirmation.md](../2026-12-03-tenant-ingress-phase4b15/b2-confirmation.md) 和 [b2-runbook.md](../2026-12-03-tenant-ingress-phase4b15/b2-runbook.md) 执行。用户另明确允许维护窗内计划暂停旧动态 API／SERVICE，要求旧域名、TLS、静态入口和路由目的保持；T04 改为两租户内新建临时验收账号，禁止猜测或重置旧密码。

## 时钟与执行范围

所有时间为 UTC。T0 为 **2026-12-03 02:46:43.222583Z**，120 分钟恢复硬闸门 **04:46:43.222583Z**；180 分钟停止新阶段 **05:46:43.222583Z**；维护窗最晚 **06:46:43.222583Z**。时钟没有重置。隔离引擎失败后在 120 分钟截止前决定退出，没有以“备份可下载”跳过真实恢复。

`pve-test` 为本轮 overlay／业务环境；实际 expectedContext 是 `kubernetes-admin@pveprod-07-04`，API `https://api.k8s.internal.egon.top:6443`，kube-system UID `d0273516-a649-4372-8292-01e7b69f9b79`，API CA SHA-256 `840df8ea68a936651be582c9ab8563276ec6182cf526d2bac264cf16646a4172`。未按名称猜测或切换其他 context。

| 已执行 | 真实边界 |
| --- | --- |
| 环境防误操作 | 每次远端 API 会话核对 expectedContext、API、CA 和 kube-system UID；保持原 VPN／路由 |
| Argo 维护锁 | 原四个 Application 暂停 automated／selfHeal；shared 源不变；A/B/C 改到固定 commit `ac1770500a854e16a57d5cb207f29d4e69ca3976` 的无历史迁移 Hook 路径 |
| HPA 维护锁 | 仅 selective sync 17 个 HPA，波次 8／4／5；无 force／prune，没有执行 full sync |
| 共同停写点 | 八个批准的写入／派发 Deployment 原 15 个 Pod／池退出；数据库停点三库 client sessions／事务／锁等待／prepared 为 0，Outbox 状态稳定 |
| 新恢复点 | 三库 pg_dump、roles／ACL／TOC 与停点证据共九文件；现有独立备份 writer／reader 身份完成上传、全量下载及 SHA 复核 |
| 隔离准备 | 固定 PG18.7／vector0.8.7 和三个封存 Admin 镜像已校验；仅空 PG 容器曾验证 network none／TLS／SCRAM；未恢复本轮三库 |
| 现场迁移及新入口 | **均未执行**：生产 DDL、owner／OAuth 授权写、两个 CREATE、DNS、七份新入口 TLS Secret、Gateway Patch、新 Namespace／Service／Pod／listener 均未提交 |
| 退出恢复 | 保留原镜像／template／ReplicaSet，仅按原八个 Deployment 副本恢复；最终 Ready、Endpoints、旧 HTTP／SERVICE 证据另见收尾回执 |

八组件精确停写／恢复时间和16次 replicas CAS 见 [writer-maintenance.json](writer-maintenance.json)。数据库普通业务在恢复旧组件后继续运行；“未迁移”不代表停止了原应用自身正常启动或业务写入。

受保护原始参数、执行单、数据库及集群回执位于工作区外0700目录；凭据0600。Git 只保存本目录的脱敏汇总和原始证据 SHA。

原 [十镜像封存清单](../2026-12-03-tenant-ingress-phase4b15/artifacts.md) 保留。本轮未替换现场镜像；不可把“已封存”理解为已证明满足新增租户权限模型。新的完整 server dry-run／准入及实际 controller 验证也没有执行；恢复时八项 replicas CAS Patch 各自 server dry-run 通过仅证明这些恢复操作合法。

## 三库恢复点和现场指纹

[backup-readback.json](backup-readback.json) 记录真实独立全量读回；manifest SHA-256 为 `218b5444021f7db36344177e3d30a81d106fa6101b838d886705616628923bae`，九文件全部匹配。对象在现有 `cnpl-10-pg-test/tenant-ingress-b2/phase4b2-20261203T024643Z/`，本轮没有创建备份身份或修改 IAM。共同冻结 checkpoint 为 03:46:53.753691Z；全量读回于 03:53:16.960973Z 完成。

| 数据库 | 本次 dump 字节数 | 收尾历史／最终指纹 |
| --- | ---: | --- |
| 守柄 | 130416640 | OAuth 2、Outbox 3、Flyway 6；`cda1128849bdb2c14b1d2cabbd6223395c5706b1c909397636dc7a9a0cd02dfb` |
| 剑身 | 3966287 | IAM 1、Outbox 3、Flyway 6；`2dcb565ffa8b851ac39fe3f318b5f0201ea034654bd1fa5e4c06c71f097b2859` |
| 天枢 | 3331386 | 仍为 manifest prefix 12／public 9／Outbox 3；`07db191739f19bc08f22ee05d1f78c5ed3837b6ef9f77ce437472d26797313df` |

[database-history.json](database-history.json) 的收尾 TLS verify-full／PRIMARY／OID／owner 和逐行 version／script／type／checksum 对照全部一致。候选新增对象分别 7／2／6 个均不存在。**天枢没有完成 12→15；守柄没有到 OAuth3；剑身没有到 IAM2。** 正常旧应用恢复后的业务活动不混同为 schema 漂移。

[isolated-restore.json](isolated-restore.json) 记录 Docker 退出和一次启动失败：electron start request unexpected EOF，backend monitor exit150。证据没有确定 GUI quit 的操作者，也没有建立 OOM 原因。实际三库 restore 未开始，迁移演练 0/7，硬闸门不通过；TOC／SHA 通过不能证明可恢复性或 PITR。

## 运行验收与 Spec

双租户完整 [T01–T09 矩阵](acceptance.md) 均为 BLOCKED／未运行。真实浏览器登录、Wujie、退出、S3 头像、跨租户及伪造 Header 负向未执行。两租户和 T04 临时账号均未创建；旧主体密码没有猜测、重置、禁用或删除。

旧入口的独立恢复检查如下，不能外推为新双租户验收：

| 恢复检查 | 本轮实际结果 |
| --- | --- |
| 七域名首页／healthz／TLS | [177轮、2478项采样](legacy-http.json)全部正常，02:48:11–04:16:11Z；证书和正文摘要与基线相同。采样自T0后88秒开始、约30秒一次，不是持续可用性证明 |
| 恢复后匿名 HTTP | 04:16:05Z，七首页＋七healthz＋旧discovery／JWKS共16/16通过 |
| 旧 SERVICE 换票 | [一次真实 canonical HTTPS CLIENT_CREDENTIALS POST](legacy-service.json)，HTTP200；原issuer／audience／tenant／client／source／scope和RS256签名核验通过；未扩scope或轮转旧身份。票到期04:22:20Z，受保护业务GET未执行，不补发新票；不能据此宣称完整旧SERVICE业务回归 |
| 监测清理 | 04:17:01Z读回专属监测进程为0，共用维护SSH通道保留至最终收尾 |

18128／18129 未启用，**最窄 CIDR 未实测**。BOOTSTRAP_DENY 候选保持空 trusted 列表；没有把 Cilium PodCIDR／NodeCIDR 冒充 socket peer，也没有扩大网络规则。

详细 [blockers.md](blockers.md) 说明当前 sealed Portal FULL 为空、剑身 51 个 system 权限均不适用初始化模板、八个新目标目录及 runtime bindings、owner scope／HTTPS 接线缺口。前两项是权限模型／制品缺口，不能只加三个 scope 或填写 Secret 解决。最终审计不能升级为 PASS。

## 收尾与后续维护纪律

本轮没有旧入口下线或切流。**四个 Argo App 保持暂停、17 个 HPA 保持维护窗固定值。** A/B/C 当前期望新镜像的推广源与实际旧镜像有意不一致；不得直接恢复自动同步或 full sync，也不得切回含历史 PreSync 迁移 Hook 的旧路径后全量同步。先审查修复模型和实际配置，制定受控源与现场一致方案，再单独复核 HPA 稳态扩容的逐节点 requests／反亲和／PG 连接预算。

原八个组件恢复期间，一个守柄 Pod 出现一次 `OAUTH_SECURITY_RECOVERY_REPLICA_INCOMPLETE` 并自然重启。退出码1、无 OOM；两个副本并发启动的 checked projection CAS 竞争只是源码支持的可能原因，未证明为唯一原因。恢复守卫立即停住；核验同 UID、精确单次退出、192秒稳定 Ready、22个 readiness／liveness GET 均 UP、原 runtime ConfigMap 不变后，才使用只准恢复余下四个辅助组件的限定续接。没有清零 restart 记录、删除 Pod 或全局忽略故障。

另两项执行工具适配均保留原始失败回执：SSH banner 超时发生在初始 GET 前，没有提交 API 写；改用已有受保护 ControlMaster，未跳过 CAS。Kubernetes v1.35 的 HPA currentReplicas=0 序列化省略仅在 desired=0、ScalingDisabled、Deployment／Pod均0时作等价判读；没有修改 HPA status。计划停 TianConfig 后剑身 DDC 超过5分钟进入 OUT_OF_SERVICE／liveness UP，按明确依赖证据处理，没有放宽探针。

[清理回执](cleanup.json)确认八个后端临时文件allowlist均已不存在（本次删除5件，其他此前已清）；另已删除3个本轮数据库／浏览器凭据副本和本地／远端恢复叶私钥副本。未读出或公开这些凭据的值／摘要。原E2E配置保持0600；原始Secret／KEK、备份与独立读回件保留，根CA私钥未导出，旧七证书未替换。

补清15个本轮健康探测遗留的回环port-forward，逐个核对同owner、精确Pod／端口命令、任务专用已删日志路径及进程start ticks后仅SIGTERM，读回均已退出。04:45:32Z关闭本轮专属SSH master，socket及本地29673监听均已消失；没有关闭其他会话或修改SSH／VPN配置。此清理不变更Pod／Service等集群资源。

Docker引擎不可用，[两个具名空恢复容器／卷残留](docker-residue.json)尚不能经引擎删除。源dump从未导入；明文叶key／密码由stdin写容器tmpfs，未置于创建argv／env；持久PGDATA含初始化数据和SCRAM verifier。不能声称引擎内部已清。没有手删VM磁盘或再启动另一引擎；引擎恢复可用后应只清理回执中的这两个本轮对象，保留原备份。

## B1.5 记录勘误

旧 runbook“现场 CNPG 没有配置备份”结论不准确：只检查 `.spec.backup` 漏掉现有 `.spec.plugins` Barman ObjectStore／Schedule。插件及独立 writer／reader 自11月26日已存在，fresh 比对没有相关配置漂移。本轮仍使用本次共同停写点的新逻辑备份，不把既有每日备份、WAL／LSN 来源或下载校验说成已通过三库恢复／PITR。保留 B1.5 封存文件，在本报告显式勘误。

下一轮顺序：先审定合法租户权限和 scope／actor 生命周期 → 修复并封存必要制品和接线 → fresh 容量／PG／旧入口检查 → 验证可用的精确隔离恢复引擎 → 重新放行维护窗并取得新共同恢复点 → 完整真实恢复／迁移演练通过后才进入现场 DDL。当前窗口不继续执行未闭合的新阶段。
