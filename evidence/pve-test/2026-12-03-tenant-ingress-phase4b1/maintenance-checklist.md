# Phase 4B-2 维护窗精确检查单

**当前不具备开窗条件。** 本文件是待单独批准的执行门槛，B1 没有执行以下写操作。窗口起止、操作人、复核人、数据库/S3/网络负责人和恢复负责人尚未指定，不能填入虚构时间。所有步骤按顺序逐项签收；任一停止条件成立时停在当前持久状态并读回，不盲目重跑或切回旧二进制。

## 开窗前必须补齐

| 检查 | 精确通过条件 | 当前状态 |
| --- | --- | --- |
| 独立 B2 放行 | 明确维护窗起止、停止权、三库/Outbox/S3 一致恢复范围、必要的兼容旧 stable 二进制与持久配置更新、新增 NS/准入/候选/listener/DNS，以及最终 T01–T09 范围 | 未放行 |
| 九应用调度 | 对最终渲染逐 Pod 装箱。原 18 应用 Pod 5680m/9792Mi；发布器 1 后 19 Pod 5780m/10048Mi。当前仅余 4898.457Mi；须批准资源与失效/滚动预留方案，并解决天枢与全部四 eligible 节点上 stable Pod 的必选反亲和冲突 | 阻塞；不能仅缩为单副本或看瞬时 metrics |
| DB 连接上界 | 确定各角色全部物理 pool、候选副本及旧 HPA 上界。天枢现 26+候选8=34>32；全 HPA 加候选总计200>普通191。玉衡、天玑已有 HPA 角色预算也需闭合，另留迁移/作业/巡检额度 | 阻塞；只读快照33会话不构成容量验收 |
| 最终制品 | 九镜像使用本轮完整 SHA 与固定 digest；五后端内嵌正式 Starter/Adapter 与同一 Outbox 时间戳哈希；四前端 fixed base/FULL 清单与镜像 dist 回读相符 | 以最终封存回执逐项核签，不替换成 root 镜像或 4A 本地 JAR |
| 守柄AuthAssets额外依赖 | 另行放行第五前端 `tianquan-shoubing-web` 已批准提交 `d31f62a3b6cac838bba8b47f35d751f1145853ce` 的正式封存；B2更新现stable镜像后核新`/login`与旧数字路径增强UI、CSRF及no-cache重验 | [实际旧镜像证据](auth-assets-gap.md)已确认；原生fallback能POST不等于批准React体验通过 |
| 实际参数 | [参数确认表](parameter-confirmation.md)的证书、身份/名称、精确allowlist、窗口与Secret输入完成；原件仍在工作区外0600。18128/18129因B1无候选而无法测量，须先签收受限隔离观测方案，按W07/W08取得实际peer后再冻结最终输入与放流门槛；结构夹具CIDR绝不能作为该方案 | 待完成；网络测量是B2中的独立停步点 |
| 证书、DNS 与控制身份 | 网关四新 Host 的证书/CA，五 receiver 18129 SAN/CA，authority 私有 SAN，固定 issuer/client/app/source/audience/context、read/report/ack/probe scope、凭据版本 floor 与投影全部闭合；真实 DNS 区和四记录变更单齐备 | 待准备 |
| 恢复件演练 | 从可核验的真实前任恢复件，对同一最终制品/target config 演练守柄、剑身和天枢12→13→14→15；完成三库、Outbox、对象版本与外部回执恢复核对 | 尚无本轮恢复回执；2026-12-01记录只有全量读回，无独立PITR |
| CI/GitOps 隔离 | 重新核 App source/targetRevision、hook、四 overlay 渲染、Gateway field owner；候选目录仍不被 Argo 引用；Gateway owner 承诺声明不会回收新增 listener | B1已核，开窗重查 |

## 窗内顺序与停步信号

| 顺序 | 执行动作与读回证据 | 未满足时 |
| --- | --- | --- |
| W01 冻结 | 复核 exact expectedContext、API、CA、kube-system UID；每条命令显式 config/context。封存七旧 listener/Route、Gateway UID/RV/class、旧 Service EndpointSlice、Deployment/ReplicaSet/Pod UID、DNS/TLS/登录与 SERVICE 换票基线 | 身份或旧健康不同即停，先解释漂移 |
| W02 停写检查点 | 按已签维护范围收敛三 owner 业务写、天枢 config/工单生产者、worker、Outbox dispatch/重放和跨服务队列；记录在途请求、未确认交付、claim/lease、R/fence 和外部回执 | 无共同停写点不迁移；单库事务快照不能证明跨库一致 |
| W03 新备份与恢复 | 记录每库name/OID/owner/PRIMARY/LSN、history、拓扑、角色/扩展、Outbox与队列；封存S3对象版本/元数据、签名/加密/credential恢复引用。先生成并由独立身份全量读回新备份、比对SHA、完成隔离恢复和业务检查，再按保留策略处理旧备份 | 保留旧代；读回/恢复失败或同故障域未披露即停 |
| W04 迁移 | 使用本轮固定JAR/target config、verify-full和迁移角色，依次守柄→剑身→天枢；逐步核脚本路径/SHA、旧前缀、对象及owner/Outbox指纹。详见[数据库报告](database-assessment.md)与[数据库维护单](database-maintenance-checklist.md) | 超时/未知提交维持停写，分别读回持久事实，只从已识别中间态接续 |
| W05 兼容旧入口 | 在授权范围以同一新拓扑配套兼容二进制/配置，覆盖守柄、剑身、天枢Admin及其独立Config/Publisher/Observer等真实消费者；明确旧二进制冷启动能力。保持旧Service/域名路径，核旧业务、队列和Outbox | 旧入口/历史校验失败不恢复业务写；不能只上线新候选而让旧实例重启必失败 |
| W06 基础控制面 | B2正式创建带安全标签的独立NS和受保护依赖；重新dry-run 00/10/20/30/50。正式安装10后等待VAP `status.typeChecking.expressionWarnings`为空，确认Binding有效，验证专用SA RBAC及固定Route正反例 | B1中6个NotFound此时必须清零；CEL异步告警/越权放行即停 |
| W07 并行候选 | 按已签受限隔离观测方案验证18128/18129来源；publisher保持0，候选无用户流量；逐组核资源/反亲和、Pod准入、digest、启动、sockets、固定SAN/CA和所有ready实例。实际peer参数必须在此停步冻结，重渲染/复核后才能进入发布步骤；旧Service selector/EndpointSlice不能混入候选 | 观测方案或来源尚未确定就停；不得用结构夹具、宽CIDR或绕过权威准入启动公开Route |
| W08 逐路径网络 | 真实验证Gateway→18128、kubelet→18129、publisher→逐Pod ACK/TLS、仅专用SA→stable守柄18120 TOKEN、Kubernetes API audience/RBAC及publisher→VIP；普通Pod/错误SA/其他端口必须拒绝 | 不能从PodCIDR、Hubble空样本或API模板通过推定；未测不得放宽白名单 |
| W09 Listener与DNS | owner fresh GET后重渲40，先server dry-run，再只做JSON Patch CAS追加单listener；核七旧listener原值、Accepted/Programmed/ResolvedRefs。按已批四DNS记录生效，发布器源实际验证解析/SNI/CA | CAS冲突重新读回复核；不改覆盖式apply、不force、不改旧exact |
| W10 发布器与双主体 | 读真实authority head/目标、空队列与所有权后只启动1个publisher。通过现有天枢受控scope预览/保存/发布已签desired，保留旧项，核两个不同ACTIVE实际identityTenantId、changeId/R/attempt/fence | 不能把首次60文档覆盖既有head；任一凭据/owner/回执失败停止放流 |
| W11 双租户验收 | 按[T01–T09](../../../candidates/pve-test/tenant-ingress-phase4b/README.md#4-验收记录)逐项执行；全部required实例ACK与真实DNS/TLS/config/OIDC/disabled探测，同R/digest FINALIZE=SUCCESS，并持续观察迟到/重启/故障恢复及七旧入口 | 离线浏览器、镜像拉取成功或部分ACK不能代签运行验收 |
| W12 结束与恢复权 | 记录实际资源/连接峰值、Hikari active/pending、PG角色会话、Gateway/Route generation/observedGeneration、旧端点差值、S3隔离、事件/回执，完成维护负责人签收 | 未达门槛保留停步状态和恢复能力，不清理旧备份/证据 |

## T01–T09 必收证据

| 项 | 必收的运行结果 |
| --- | --- |
| T01 | 专用SA的detached CREATE、绑定父UPDATE/DELETE；普通caller、错误NS/backend/port/父引用/降R-fence拒绝；旧七Route不变 |
| T02 | 根与`/protal`、无尾斜杠、四base深链/asset/config/API、Wujie首次200，同R配置 |
| T03 | 双租户多应用同源PKCE、iframe/popup、i18n退出缓存和迟写拒绝，互不串数据 |
| T04 | 真正新旧USER登录/换票、Discovery/JWKS、canonical issuer/callback/退出与旧SERVICE换票 |
| T05 | 普通Pod/外部直连18128、伪造/重复/合并头拒绝，网关覆盖头，authority/ACK/Actuator不公开 |
| T06 | A/B token、app/aud/issuer、未知/disabled host与头像S3跨租户拒绝；真实TLS与对象读写回验 |
| T07 | 全部真实Pod UID/进程UUID的R/digest/fence与租约；换Pod/迟响应/断feed退化503、对账恢复 |
| T08 | 删除旧项409无写、停用、新旧fence/并发/权限拒绝、create/adopt幂等；一个owner/Outbox/worker故障的重放与回执 |
| T09 | 七旧域/回调/老SERVICE继续；wildcard不抢exact，旧Service EndpointSlice/ReplicaSet无未计划变化 |

## 撤销与数据库回退

新入口退役必须走天枢当前完整head的显式 `enabled:false`，保留其他项；publisher完成停续租、PRIMARY撤销事实、两侧18秒门槛、精确撤Route/拒绝探测/报告后才能缩零。控制面中断时等待15秒租约失效，恢复后重新观察完整排空，不能手拨R/fence。

如需移除listener，先证明无受管Route引用，使用fresh UID/RV/class/完整listeners及精确索引的CAS，仅移除本轮新增项，核七旧listener。数据库回退优先关闭新入口、保持匹配新拓扑并以前滚修复；必须回旧二进制时，联合恢复共同停写点的三库/Outbox/拓扑/制品/S3版本与外部检查点，验证幂等、历史与旧入口后才恢复写及dispatch。任何单条runner超时都不能证明其他目标未提交。
