# 旧天枢 effective-permissions 503：只读定位报告

采集对象为第二个 B2 维护窗在 `2026-12-03 07:24 UTC` 的旧入口异常。本轮未开启维护窗，未修改集群资源、数据库、配置、镜像或权限，未进行新的业务登录、签票或受保护接口复现。4 个 Argo App 与 17 个 HPA 保持冻结。本文件只记录证据与建议，不授权执行修复。

**结论：故障已定位到旧天枢内的 RBAC3 授权快照调用阶段。证据高度支持共用 5 秒预算耗尽，剑身同窗存在最终返回 200、耗时 10.193 秒的快照请求。不能把底层慢因进一步定为某条 SQL、CPU 节流、GC 或连接池缺陷。** 原始响应头、响应体未留存；当次原始异常类别也未记录，因此本报告不将推定写成已捕获的 `HttpTimeoutException`。

**当次响应与实际版本**

| 项目 | 已核实事实 |
| --- | --- |
| 请求 | `GET /api/v1/authorization/effective-permissions`，旧天枢精确域名入口 |
| 天枢 Pod | `tianshu-admin-stable-6566d954d7-j64qr` |
| 请求关闭时刻 | `2026-12-03T07:24:26.582530777Z`；容器原日志为 `15:24:26.582530777+08:00` |
| 状态 / 耗时 | HTTP 503 / 7,574 ms |
| 日志 responseBytes | `121`，来自响应 Content-Length 的日志字段，不是保留的完整响应体 |
| 日志 errorCode | `null`；此字段记录逃出 TraceServletFilter 的异常类型，并不表示响应 JSON 没有错误码 |
| 实际 Tempo trace | `bead3337aa23db304f63332dd3b4f792`，已由 HTTP 503 指标 exemplar 精确关联 |
| 日志内传播 trace | `c2309d3e28f4621d55081a2a20df40e6`；与日志 MDC trace 分列保留 |
| requestId | `b900921272b3292bf868491312a52f01` |
| 完整响应头 / 响应体 | **未留存，无法恢复为原文。** 原脚本 `effective()` 丢弃 headers，在 `status != 200` 时先停止，未持久化 body；相关进程、票与 cookie 已清理 |
| 原始 Envoy response flags / 上游响应头 | 未取回；Hubble 留存早于该时刻的数据已轮转，集中日志也无该交易的代理访问记录 |

实际旧天枢源码为 `29208178c31ff4778231de9c736bd858dea7b45a`，故障 Pod JAR 已读回并匹配 SHA-256 `57be5faee89528599efa958524c14acf73421dd42ddf064737d2115efb912a4c`。内嵌剑身 starter `0.0.2` SHA-256 为 `113de341606c9156d4622655fc12cd9aa376cf7166a08632a51f6c1803c51bf9`，守柄 starter `0.0.1` 为 `fa2e1189b579032bffd81ecbd6b0e495118d055565ea5463e833e2a5c99cd8bd`。实际旧剑身源码为 `5824a7b70e76fca359175319aa6ffad7c6b3e971`，旧守柄为 `f409315bceb6a153e981739ce811d73494a52927`。不能用尚未上线的 Phase 4B-Fix 源码代替故障版本。

**关联时间线（全部 UTC）**

| 时刻 | 证据与含义 |
| --- | --- |
| `07:24:19.061` | Tempo 实际进入 IdP 认证过滤器 |
| `07:24:20.675632` | 同 trace、现有管理主体 `S-545b45d36f48` 的天枢 `TOKEN_USE_VERIFIED / SUCCESS`；审计首次交付 STORED |
| `07:24:21.403` | Tempo 实际进入 `Rbac3BearerAuthenticationFilter`，说明前置 IdP 已将请求交给授权链 |
| `07:24:21.894602` | 守柄历史审计显示向剑身资源成功签发 SERVICE 票；仅作为时窗旁证，不将无同 trace 的签票行独立强绑定 |
| `07:24:22.927810` | 同 trace 的剑身 SERVICE 验证成功，首次审计 STORED |
| `07:24:24.210969` | 同 trace 的剑身 delegated USER 验证成功，主体摘要与现有管理员相符，首次审计 STORED |
| `07:24:24.338999` | 剑身同窗唯一的天枢 scope `81000001` 快照逻辑创建时刻，管理员 subject SHA-256 匹配；catalog `4` 与 active pointer 一致，auth `6`，tenant policy `46`。此时间是事务记录时间，**不是已捕获的提交或 HTTP 响应时刻** |
| `07:24:26.409771` | 同 trace、同管理员的天枢 `result=DENIED / reason=AUTHORIZATION_DENIED` 审计产生；距 RBAC3 入口约 5.007 秒 |
| `07:24:26.552514` | 上述拒绝审计首次交付终态 STORED，早于 503 响应 |
| `07:24:26.580` | Tempo 退出 RBAC3，阶段约 5.177 秒 |
| `07:24:26.582531` | 天枢关闭请求，HTTP 503 |
| `07:24:13.922` 至 `07:24:43.922` 抓取区间 | 剑身 `tianquan-jianshen-5ffc7c7c4-x6j7f` 首次出现唯一一条 exact snapshot GET HTTP 200，`count=1`、`sum=max=10.192910506s`。其余两 Pod 旧 401 计数不变，未出现 snapshot 503 系列。该 HTTP 指标无同交易 exemplar，不能称与天枢 trace 直接相连 |

已反编译实际镜像内 Spring Security Web `7.1.2`，其 `before/after` 事件包围底层过滤器实际调用，不是预先列出的过滤器名单。Prometheus 也显示该天枢 Pod 的认证 VALID、JWT SUCCESS，审计 CONFIRMED 由 1 到 2，无 UNAVAILABLE / INVALID / FAILED 系列。这与数据库四笔同 trace、首次 STORED 的审计互相印证。

**故障边界与证据强度**

1. **已证实：天枢应用内授权链返回 503。** 请求确实进入天枢并执行 RBAC3，排除 Gateway 没有连接到天枢就独自产生本次 503 的分支。
2. **已证实：本次天枢认证与已关联的剑身身份验证成功，守柄侧严格审计首次落库成功。** 守柄的 STORED 不等于已捕获天枢收到并验证 ACK，客户端确认状态仍未取回。数据库中的 `AUTHORIZATION_DENIED` 是 fail-closed 的通用审计原因，不能解释为已证明管理员权限被撤销。缺少后续三项 tenant-ingress 业务权限不能解释本次旧权限快照入口故障。
3. **高度支持：5 秒授权调用预算耗尽。** 实际配置与字节码规定取 SERVICE 票和快照 HTTP 传输共用 5 秒 deadline；拒绝审计恰在该阶段开始后约 5.007 秒发生。同主体快照存在、同窗唯一 snapshot GET 最终为慢 200，支持下游处理晚于调用方 deadline 的解释。响应 JSON 解析与本地校验在 HTTP 传输之后，不能说整个授权处理都被硬截断在 5 秒。未保留原始异常类别及该 GET 的直接 trace/exemplar，因此不冒充捕获到确切 timeout 异常，也不据此虚构下游原始 HTTP 503。
4. **响应错误码未恢复：** 实际 RBAC3 分支的 `TIANQUAN_JIANSHEN_AUTHORIZATION_UNAVAILABLE` JSON 与 121 字节相符，只能作为候选重建，不能替代原始 body。IdP 的其他错误响应也可同长；服务端审计 STORED 亦不能独自证明客户端收到了 ACK。当前可确定授权阶段先经历约 5 秒，再生成拒绝审计，审计后半段不能解释之前的约 5 秒等待。
5. **未闭合：剑身为什么需要约 10 秒。** 跨事件的约 61.7 秒采样平均 CPU 148.54m，工作集约 684–688 MiB，低于 1 GiB 上限，事件窗重启增量为零。CFS 节流、GC、Hikari 和 PostgreSQL 锁系列没有历史样本；平均 CPU 与内存不能排除短暂节流、GC、池等待、锁或数据库/代码热路径耗时。

这属于**现网既有授权链路的延迟与调用预算不匹配问题**，不是本次尚未部署候选镜像引入。仓库 11 月 29 日报告已记录同类快照慢请求与间歇 503，12 月 2 日报告也明确其未解决。至于主要慢因是运行态资源/连接问题还是具体代码/查询缺陷，现有历史证据不能二选一盖章。实际客户端在 managed transport 分支泛化异常且丢弃 cause，是已确认的诊断信息缺口，不能将此诊断缺口本身等同于造成约 10 秒处理的性能根因。

**最小、零安全降级的修复建议（尚未实施）**

- 修复范围先限定天枢的 `HttpRbac3AuthorizationClient` 失败分类与剑身 `PermissionRuntimeSnapshotRepository.current/build` 热路径：保留同一关联 ID、固定阶段枚举、剩余预算、耗时、上游状态、安全的异常类别以及严格审计 ACK 结果。关联 ID 只进请求日志/trace，不作高基数 metric label。不得记录 Token、用户口令、原始 Authorization/header、审计 proof 或可能含凭据的异常消息。
- 在保持原校验与事务语义下，根据分段耗时只优化实际慢段，例如同次决策内重复事实读取或可批量的现有查询。不得通过跳过撤销/资格/版本/fence/审计、沿用失效快照、放宽 SYSTEM_、增加管理员权限或新增绕过入口来获得 200。现有证据不足以直接指定某条 SQL、索引、连接池参数或 CPU 参数为修复点。
- 不凭本次 10.193 秒样本盲调大 5 秒上限，不把串行预热后的一次成功当稳定修复。增加分段观察只解决可定位性，不能单独签收为性能故障已修复。
- 若实施上述两端代码范围，预计仅需重新封存 **`tianshu-admin` 与 `tianquan-jianshen-admin`**；最终以实际 diff 与依赖锁为准。若改共享 Starter，须发布新不可变 Maven 坐标，并重封实际采用该版本的消费者，至少包括天枢；不自动要求所有消费者更换。守柄验证与服务端审计此次有成功证据，不因本次故障要求重建 `tianquan-shoubing-admin`，其余 7 个镜像继续复用。若最终证实仅需运行配置修正，则不需重封存镜像。
- 已封存 Fix 天枢镜像的权限 controller、安全配置和 11 个剑身旧授权链类与当前旧版逐字节相同。新镜像不能被认为会自然修复此故障；本轮全部 10 个既有 digest 保持不变。

**验证与重开 B2 的建议闸门（本轮不执行）**

1. 修复获批后，使用现有管理主体的合法原生 HUMAN 登录，完整记录脱敏响应头、body 错误码、trace/request ID、每阶段耗时和审计回执。原始票与凭据仅留受保护临时文件，失败原文先安全采集再停，不再先丢弃 body。
2. 覆盖天枢 4 个、剑身 3 个现有后端的冷请求、热请求与正常页面并发。建议连续至少 15 分钟零 503、授权调用总预算内 P99 小于 4 秒，并核验无新增池等待/过载；取票和 HTTP 必须计入同一个端到端预算，不能只测 snapshot SQL。
3. 正向仍是原管理员的旧 `effective-permissions` HTTP 200；无权主体、跨租户与伪造 Header 继续拒绝；撤销、严格审计、目录/资格不可用的 fail-closed 保持。旧 7 域名和旧 SERVICE 回归通过。
4. 在以上证据闭合并获新维护窗放行前继续保持 Argo/HPA 冻结。新的 B2 仍需当窗三库新备份及独立 SHA-256 读回，遵守 T0+120 / T0+180；不使用本机 Docker 演练，不切流、不下线旧入口。

**只读与现场保全回执**

三库访问均验证 PRIMARY、TLSv1.3、事务 `read_only=on`，使用 `statement_timeout=15s`、`lock_timeout=2s`，最终 `ROLLBACK`，退出码全部为 0。临时数据库凭据副本已清除，隧道已关闭。没有新业务登录/签票，没有业务接口复现或数据库写入。该 GET 正常路径本身可能发布权限快照并更新 head，失败路径也会写审计，所以不适合在本轮纯只读约束下重演。

`08:02:11.576659Z` 的集群结束基线与第二窗停步基线一致：Gateway UID `0ad14d04-48bb-4c60-9fa7-2d6940e189c2`、RV `1685867`、7 个 listener；旧 7 Route、25 Deployment、25 Service 的 UID/spec 一致；4 App 暂停且无 operation，17 HPA 冻结；剑身仍为原 3 Pod 和 Ready endpoints；候选独立 Namespace 未创建。后续数据库只读事务没有改变此资源基线。

脱敏结构化证据见本目录 `database-readonly-receipt.json`、`response-trace.json`、`cluster-readonly-baseline.json` 与 `evidence-index.json`。完整只读原始采集位于工作区外 0700 目录 `/private/tmp/stellar-503-ro-0x771vqc`，文件权限为 0600；不将原始运行配置、日志或私密连接材料纳入 Git。
