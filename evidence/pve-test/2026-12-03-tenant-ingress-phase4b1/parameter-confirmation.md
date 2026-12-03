# Phase 4B 参数确认表（脱敏）

原件目录：`/Users/mario/.codex/private/tenant-ingress-phase4b1-20261203T000909Z`，目录 0700、参数及采集原件 0600。`parameters.json` 保留未确认项的 null/空列表；`parameter-status.json` 区分实测、已封存、建议和待决。它不是 B2 执行许可。真实 subject、连接材料、SERVICE 凭据及私钥不在 Git。

| 参数或事实 | 已填写/采回结果 | 状态与 B2 前置 |
| --- | --- | --- |
| `expectedContext` | `kubernetes-admin@pveprod-07-04`；pve-test 是该物理集群中的测试 overlay | 实测；每次操作仍显式 guard |
| API / 集群身份 | `https://api.k8s.internal.egon.top:6443`；kube-system UID `d0273516-a649-4372-8292-01e7b69f9b79`；CA/TLS 与无代理/非 insecure 配置已核 | 实测 |
| Gateway | `stellar-web-test/stellar-test-gw`，UID `0ad14d04-48bb-4c60-9fa7-2d6940e189c2`，采样 RV `1685867`，class `cnpl-internal`，VIP `172.22.92.202` | 实测快照；正式 CAS 必须重新 GET，不复用陈旧 RV |
| 旧入口 | portal、tianshu、shoubing、jianshen、yuheng、yaoguang、tianji 七个 `*.test.stellar.k8s.internal.egon.top` HTTPS listener / Route 均有效 | 实测冻结；B2 每步复核 |
| Argo 与 Gateway owner | 四 App 自动 selfHeal、prune=false、SSA，仅跟踪 shared/wave-a/wave-b/wave-c；Gateway owner 为 `stellar-step4-entry`，不在 App resources，AppProject 不允许 Gateway | 已核；四 overlay 输出相同。GitLab 唯一 dev hook 是现有 Argo webhook，无其他集成或自定义 CI；新增 listener 仍需 owner 签收其外部声明来源 |
| `gateway.routeNamespace` | 建议 `stellar-tenant-entry-test`；当前不存在 | 需 B2 创建；00 已补与现有测试 NS 一致的 restricted/v1.35、business-workload、environment=test 标签 |
| `gateway.tlsSecret` | 建议 `stellar-test-tenant-entry-tls` | **待证书 owner 准备**；现有 `stellar-test-tls` 仅覆盖七个旧 exact SAN 与 VIP，不能复用给四个新 host |
| `gateway.addresses` / `dnsZoneRef` | 当前 VIP 可作为目标建议；新 test1/test2/auth-test1/auth-test2 的 A/AAAA 均 NXDOMAIN | 地址实测，DNS zone/change ref、地址族与四记录方案待拍板；未改 DNS |
| 五个 receiver `trustedPeerCidrs` / `startupPeerCidrs` | 保持空列表；10 个 agent 的 Hubble 有界缓冲中两个候选端口均 0 条，旧 18120 有 13 条对照 | **尚无实际 socket peer**；Pod/Node CIDR 不作为实测替代；B2 需允许/拒绝与真实 socket 读证 |
| receiver 私有 TLS 与 runtime | 已建议各 receiver 独立 controlHost、controlTlsSecret、runtimeSecret 名称；旧依赖 20 CM / 29 Secret 引用的 metadata 已确认存在 | **待录入受保护运行输入**：实际 SAN/CA、固定 caller/issuer/app/client/source/env/context、allowlist/feed/PRIMARY、credential floor；建议名不代表 Secret 已存在 |
| 天枢 authority | 建议 `tianshu-tenant-route-authority-tls` 与 `tianshu-tenant-ingress-persistence` | 需实际私有 SAN、同一 PRIMARY 的最终拓扑、固定 control owner、read/report scope 与 caller 绑定；不接受普通用户或公开入口 |
| publisher | 建议 runtime / credentials / trust 三个独立 Secret；候选副本为 0 | 受保护登记与短期 kube token 仍待完成；新 NS 的 Harbor pull、CA 等依赖须检查 |
| `publisher.kubeTokenAudience` | 建议 `https://kubernetes.default.svc.cluster.local`，与三个 API server issuer 相同，未发现显式 api-audiences | 发行配置已实测；真实 TokenRequest、token 认证与最小 RBAC 待 B2 验证 |
| SERVICE 换票通道 | 固定现有守柄 stable token Service TCP 18120、`TOKEN/POST/HTTP` | 需逐 registration/audience 的真实投影、严格认证与正反例；不改为任意 HTTPS 出站 |
| publisher → VIP | 现有 Gateway LB source range 白名单未列 PodCIDR | 真实集群内 LB/source translation 影响未测；B2 不先放宽白名单，需实际连通/TLS 读证 |
| PRIMARY / DDL / Outbox | 三库 PostgreSQL 18.7、TLS 1.3 verify-full，CNPG `pg-test-1`；当前及候选历史/指纹见[数据库核对](database-assessment.md) | 实测；没有 DDL 或业务写入。天枢必须补 12→13，不能直接套原 13→14→15 |
| `maintenance.s3Endpoints` | `172.22.92.107/32`；`https://s3.svc.internal.egon.top`；TLS 1.3，SAN 域名+IP，证书到 2029-02-28 | 实测；storage02 443 与既有 Cilium 边界不变，候选源路径和跨租户验证待 B2 |
| S3 bucket | `business-files`，版本开启，10 GiB quota，现 2 个当前对象/版本，无 lifecycle；app HEAD 200 / 匿名 403 | 只读 owner/API 交叉核对；未读回本阶段新备份，未上传/删除对象。跨租户隔离依赖应用授权，待 T06 |
| `tenants.*.initialAdminSubject` | 恰有两个不同 ACTIVE、未锁、已登录、有效密码且无需改密；脱敏标签 `S-0b92135b0b87` / `S-545b45d36f48` | 原件与建议归属已在受保护文件；**身份/业务 owner 须签收 test1/test2 对应关系并配置精确 allowlist**，本阶段未开通租户 |
| 租户显示名称 / 业务资料 | code 固定 test1/test2；正式名称和测试员未提供 | 待业务拍板；两实际 identityTenantId 由受控流程产生并核对不同，不预填虚构 ID |
| `images.*` | 五后端与四固定路径前端共九digest全部封存、独立逐层回验，并带入最终结构预检 | 已写保护参数；[全SHA与digest](artifacts.md)、[最终预检](sealed-images-dry-run.json)；不使用旧root镜像或4A本机JAR |
| 冻结Route额外引用的AuthAssets | 现stable守柄Web来自 `a4725468…`，新`/login`仅保留原生CSRF fallback，旧数字路径增强UI正常；已批准修复 `d31f62a3…` 仍本地 | **九镜像之外的依赖缺口**；第五前端制品另行放行、既有Deployment镜像更新在B2，详见[回执](auth-assets-gap.md) |
| 节点/池容量 | 19 Pod 需要 10048 MiB，当前请求量余量 4898.457 MiB；天枢反亲和无节点；PG 候选 +40，天枢角色 34>32 | **B2 硬门槛未满足**，不得用瞬时低 metrics 代替 requests/连接预算 |
| 维护窗、备份与授权 refs | `databaseWindowRef`、`backupReadbackRef`、`s3WindowRef`、`identityGrantRef` 尚未签发 | 必须填写真实起止、操作/复核/恢复 owner、停止权、新备份读回和独立恢复回执；旧备份不能代签本轮 |

最终已用九个正式digest、真实Gateway基线和拟用引用生成受保护的00–60 **structural-only** 工件；未确认CIDR、主体/名称和窗口仍是明示夹具。00/10/20/30/50逐对象server预检，40仅Gateway CAS，60仅私有夹具且不提交API。它不把这些输入当实测或可执行参数。真实 `parameters.json` 保留null/空列表，renderer实际exit2拒绝 `dnsZoneRef requires a nonempty reviewed value`，未创建部分输出；见[拒绝回执](actual-parameters-refusal.json)。实际60必须在主体与名称确认后再封存。
