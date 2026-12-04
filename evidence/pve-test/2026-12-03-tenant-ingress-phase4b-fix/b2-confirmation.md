# Phase 4B-2 续接维护窗放行单

> 本次已批准续接窗于2026-12-04 06:42:58 UTC按非预期异常停步纪律终止，未重试。后续不得自动重放本次操作；见[停步与当前落点](../2026-12-04-shoubing-mapper-bootfix/b2-stop.md)。

**续接已获用户批准。** 以本单和[续接执行步骤](b2-runbook.md)为签收件。新 T0 取本次预检实际通过并记为 READY 的时间。上次窗口的 T0、停步时间和实际回执保持原记录。 [上次停步报告](../2026-12-04-tenant-ingress-phase4b2/README.md)

**制品与启动校验**　仅重封存守柄 `tianquan-shoubing-admin` Maven `0.0.3`，源码 `d06ddbc9922fc32b793bfad94b7da012386167b7`，OCI digest `sha256:5237da42b2ca41c4ca35dddcd7ed520b2cc282e88683151f4d5f0470a717e6b4`，Maven 双入口六件及 OCI 全层独立读回均已匹配。其余 9 个镜像按上一窗已签 digest 复用。真实生产 Mapper 启动校验器已复现旧守柄失败并验证修复后的守柄、复用的剑身与天枢通过。正式字节核验和现场冷启动仍分别为闸门。 [正式封存回执](../2026-12-04-shoubing-mapper-bootfix/artifacts.json)

**第 6 项旧链路凭据来源**　此前已核验既有 E2E 保护源仍存在、0600、Git 忽略且属当前操作用户。此前创建的临时副本已清理，探针票已到期。新窗口到达本步骤时，经原生流程生成外部 0600 临时投影，登录并校验同一旧控制租户 HUMAN。凭据有效性留待该步骤实测。`test1`／`test2` 的 T04 主体在第 7 项另行处理。

| 项 | 续接动作和停步闸门 |
| --- | --- |
| 1 | 开启最长 4 小时 `pve-test` 维护窗。T0+120 前完成第 2 项，T0+180 停止开启新阶段，保留 60 分钟恢复或安全停步，T0+240 硬截止。确认四个 Argo App 继续暂停自动同步，17 HPA 继续冻结。窗口内允许已批准的旧动态 API／SERVICE 短暂停，旧七域名、TLS、静态入口、旧 Route 和 Service 目的始终保留。fresh 状态漂移、非计划旧流量失败、`COMMIT_UNKNOWN` 或 Gateway CAS 冲突立即保全现场停步。 |
| 2 | 在已确认的共同停写点重新完成守柄、剑身、天枢三库备份，记录角色、ACL、历史／Outbox、PRIMARY OID、LSN／timeline 和 S3 关联。由独立身份从保存侧实际读回并逐文件重算 SHA-256，全部匹配才进入第 3 项。本机 Docker Desktop 和隔离恢复演练已从闸门删除。缺任一件、不匹配或 T0+120 未通过立即停步。 |
| 3 | 三库以已完成的 **守柄 OAuth 3／Outbox 3、剑身 IAM 2／Outbox 3、天枢 public 12＋Outbox 3（完整前缀 15）** 为当前起点。新备份读回后串行执行只读 validate，逐行对照最终历史、checksum、DDL／Outbox 拓扑和物理对象。守柄 2→3、剑身 1→2、天枢 12→13→14→15 已完成，本窗无升级 DDL。需恢复旧二进制时，保留配套共同备份与旧发布联合恢复边界。 [最终历史与拓扑](../2026-12-04-tenant-ingress-phase4b2/database-history.json) |
| 4 | 只读复核已完成的剑身 `infra01`→`worker02` 迁移和三副本硬反亲和落点，保持守柄两 worker、天枢每 host 一个 Admin、四静态服务在 infra02／worker02、独立玉衡发布器在 infra02。按守柄一新、其余九复用核对逐镜像 digest、可执行 JAR 与已审精确 Git revision，再用原 owner 逐对象受控推进 A/B/C 无迁移 Hook wave 的变更。shared 源保持原位，四个 App 继续暂停自动同步。守柄先通过冷启动及实际运行制品检查，再启下一后端。串行、`maxSurge=0`，实读旧池退出，复算节点余量和 PG 122/191 上界，超预算停步。 |
| 5 | 只读复核已新增的 `test1`、`test2`、`auth-test1`、`auth-test2` 四条 `stellar.k8s.internal.egon.top` 私有 A 记录仍指向 fresh 核对的 Gateway VIP `172.22.92.202`，TTL 60。复核在用 DNS serial、旧七条、七份已签 TLS Secret 的 UID／RV、指纹、内部 CA、通配叶和实际 18129／authority SAN，18443 复用两份已验 control SAN。DNS 和 TLS 保持现状。专用 Namespace 缺位经确认后按原范围创建，再重跑六项 server dry-run，实查 VAP CEL 类型和允许／拒绝行为。18128 初始 `BOOTSTRAP_DENY`，18129 仅专用发布器，18443 两个 ClusterIP 仅收精确 owner POST／Bearer／Cilium 身份。Gateway 按最新 UID/RV/class/原七 listener 做 CAS，只追加新通配 listener。 [基础设施回执](../2026-12-04-tenant-ingress-phase4b2/infrastructure.json) |
| 6 | 依原生 owner 步骤完成控制目录 B1.5 九条授权、11 个生产者资格及刷新，三 Admin 按封存制品及各控制 scope 的实际 registration、FULL、JAR／policy／manifest、READY／资格和 ACTIVE 读回绑定（守柄用新封存 FULL，剑身与天枢复用签收制品，业务序号由原生回执给出）。按 [增补授权](owner-grant-plan.md) 在暂停内更新两既有 Service client 和三既有 grant，保留原 audience、issuer、Source、凭据代次及旧 scope。重取 SERVICE 票并回归旧 scope。stable 升级、控制目录资格读回后，以本单确认的旧 HUMAN 进入[旧授权冷／热闸门](b2-runbook.md#6-旧授权冷热门)。旧真实身份 HTTP 200 必须 5/5，每次完整响应 ≤14 秒，热态单快照 ≤4 秒，核对旧证明、隔离的即时撤权拒绝回执，覆盖各实际副本与正常并发。原来源无法使用、登录或主体核验失败、任一验收失败均停在创建新租户之前。临时凭据副本和会话数据按回执清理。当窗仅在此闸门通过后开展目标 META、目录和 proof。 |
| 7 | 准备两个专用 ACTIVE 初始主体及一个独立未绑定 ADOPT 样本，明文仅外部 0600。一次发布同时包含 `test1`/`test2` 两条 `CREATE` 的一份文档，等两条分别到 `CATALOG_GATE=PENDING`，取得真实 tenant ID；每个目标先装复核后的 registration／issuer／runtime 绑定，再准备四个 scope、六份独立 READY 与资格、完整 activation CAS 并读回。以同工单、同 revision／attempt、相同 UTC 到期点执行一次继续，为两个 code 分别入队。Portal／剑身 `SKIP_DEFAULT_ROLE`，天枢仅 `TIANSHU_READ`、玉衡仅 `yuheng:read`，测试配置下无历史回执的新 V1 CREATE 须拒绝，已提交的 V1 replay 与 ADOPT 保持。后续 revision 仍按实际 enabled 的受控 CREATE 重新 gate。临时主体/样本验收后按回执禁用或清理。 |
| 8 | 以实际 socket／对应 Pod netns 证据定出 18128/18129 最窄 peer，继续只读核对旧入口与旧 SERVICE。验证全 Pod ACK、authority／policy，补齐双租户全部 T01–T09，包括真实浏览器登录／退出、天枢玉衡 Wujie、剑身无管理磁贴且 IAM 拒绝、S3 本租户头像、跨租户／伪 Header／旧口绕过及 ADOPT 正向。处理明文临时文件。完成结果才决定 Spec 审计，旧入口不下线、不切流，HPA 不解冻。 |
