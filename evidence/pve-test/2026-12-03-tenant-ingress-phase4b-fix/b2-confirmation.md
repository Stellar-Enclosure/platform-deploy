# Phase 4B-2 新维护窗放行单

**待新一轮批准。** 请回复 `1确认，2确认，3确认，4确认，5确认，6确认，7确认，8确认`。全部确认后以 fresh 预检通过时间为 T0。以本单和 [本轮执行步骤](b2-runbook.md) 作为本轮签收件。旧 B2 记录保留当时事实。

**第 6 项旧链路凭据来源**　已核验上轮使用的既有 E2E 保护源仍存在、0600、Git 忽略且属当前操作用户。上一轮临时副本已清理，探针票已到期。新窗口到达本步骤时，经原生流程生成外部 0600 临时投影，登录并校验同一旧控制租户 HUMAN。凭据有效性留待该步骤实测。`test1`／`test2` 的 T04 主体在第 7 项另行处理。

| 项 | 确认后放行的动作和停步闸门 |
| --- | --- |
| 1 | 开启最长 4 小时 `pve-test` 维护窗。T0+120 前完成第 2 项，T0+180 停止开启新阶段并保留 60 分钟恢复或安全停步。确认四个 Argo App 继续暂停自动同步，17 HPA 继续冻结。窗口内允许已批准的旧动态 API／SERVICE 短暂停，旧七域名、TLS、静态入口、旧 Route 和 Service 目的始终保留。fresh 状态漂移、非计划旧流量失败、`COMMIT_UNKNOWN` 或 Gateway CAS 冲突立即保全现场停步。 |
| 2 | 共同停写点完成守柄、剑身、天枢新备份及角色、ACL、历史／Outbox、PRIMARY OID、LSN／timeline、S3 关联记录。通过独立身份从保存侧读回三库备份并逐文件重新算 SHA-256，和原摘要全量匹配后方可进入现场 DDL。本机 Docker Desktop 和隔离恢复演练步骤已从本轮闸门删除。缺任一件、不匹配或 T0+120 未通过则停在 DDL 前。 |
| 3 | 按实际历史及新版封存 persistence 串行执行守柄 OAuth 2→3／Outbox、剑身 IAM 1→2、天枢 12→13→14→15／validate 所需链路。每步读回版本、DDL／Outbox 指纹，已精确完成的步骤仅 validate。恢复使用本窗共同备份与对应旧发布，禁止单库随意回拨；未知提交先锁定事实。 |
| 4 | 先将剑身的 infra01 副本迁至 worker02，保持 3 副本硬反亲和，守柄两 worker、天枢每 host 一个 Admin、四静态服务在 infra02／worker02，独立玉衡 publisher 在 infra02。按本轮两新 Admin 和八个复用镜像逐 digest／可执行 JAR 验证，以原 owner 按本次精确 Git revision 受控采用 A/B/C 完整无迁移 Hook wave，shared 源保持原位。串行推进、`maxSurge=0`，实读旧池退出及 122/191 上界，超预算停步。 |
| 5 | 添加 `test1`、`test2`、`auth-test1`、`auth-test2` 四个 `stellar.k8s.internal.egon.top` 私有 A 记录，指向 fresh 核对的 Gateway VIP `172.22.92.202`，TTL 60。核对既有内部 CA、通配叶和实际 18129／authority SAN，18443 复用两份 control SAN。精确新 Namespace 建成后先重跑其六项 server dry-run。18128 初始 `BOOTSTRAP_DENY`，18129 仅专用 publisher，18443 两个 ClusterIP 仅收精确 owner POST／Bearer／Cilium 身份。Gateway 按最新 UID/RV/class/原七 listener 做 CAS，只追加新通配 listener。 |
| 6 | 依原生 owner 步骤完成控制目录 B1.5 九条授权、11 个生产者资格及刷新，三 Admin 按封存制品及各控制 scope 的实际 registration、FULL、JAR／policy／manifest、READY／资格和 ACTIVE 读回绑定（守柄镜像复用，业务序号由原生回执给出）。按 [增补授权](owner-grant-plan.md) 在暂停内更新两既有 Service client 和三既有 grant，保留原 audience、issuer、Source、凭据代次及旧 scope。重取 SERVICE 票并回归旧 scope。stable 升级、控制目录资格读回后，以本单确认的旧 HUMAN 进入[旧授权冷／热闸门](b2-runbook.md#6-旧授权冷热门)。旧真实身份 HTTP 200 必须 5/5，每次完整响应 ≤14 秒，热态单快照 ≤4 秒，核对旧证明、隔离的即时撤权拒绝回执，覆盖各实际副本与正常并发。原来源无法使用、登录或主体核验失败、任一验收失败均停在创建新租户之前。临时凭据副本和会话数据按回执清理。当窗仅在此闸门通过后开展目标 META、目录和 proof。 |
| 7 | 准备两个专用 ACTIVE 初始主体及一个独立未绑定 ADOPT 样本，明文仅外部 0600。一次发布同时包含 `test1`/`test2` 两条 `CREATE` 的一份文档，等两条分别到 `CATALOG_GATE=PENDING`，取得真实 tenant ID；每个目标先装复核后的 registration／issuer／runtime 绑定，再准备四个 scope、六份独立 READY 与资格、完整 activation CAS 并读回。以同工单、同 revision／attempt、相同 UTC 到期点执行一次继续，为两个 code 分别入队。Portal／剑身 `SKIP_DEFAULT_ROLE`，天枢仅 `TIANSHU_READ`、玉衡仅 `yuheng:read`，测试配置下无历史回执的新 V1 CREATE 须拒绝，已提交的 V1 replay 与 ADOPT 保持。后续 revision 仍按实际 enabled 的受控 CREATE 重新 gate。临时主体/样本验收后按回执禁用或清理。 |
| 8 | 以实际 socket／对应 Pod netns 证据定出 18128/18129 最窄 peer，继续只读核对旧入口与旧 SERVICE。验证全 Pod ACK、authority／policy，补齐双租户全部 T01–T09，包括真实浏览器登录／退出、天枢玉衡 Wujie、剑身无管理磁贴且 IAM 拒绝、S3 本租户头像、跨租户／伪 Header／旧口绕过及 ADOPT 正向。处理明文临时文件。完成结果才决定 Spec 审计，旧入口不下线、不切流，HPA 不解冻。 |
