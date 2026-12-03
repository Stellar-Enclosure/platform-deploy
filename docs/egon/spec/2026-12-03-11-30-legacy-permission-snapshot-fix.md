# 旧天枢权限快照修复合约

| Field | Value |
| --- | --- |
| Document | 2026-12-03-11-30-legacy-permission-snapshot-fix.md |
| Status | Accepted |
| Updated | 2026-12-03 11:34 UTC |
| Authorization | 用户明确批准五次实测所列一次修复包、隔离验证、两 Admin 正式封存和 Server Dry-Run |
| Related Plan | [执行计划](../plans/2026-12-03-11-30-legacy-permission-snapshot-fix.md) |

以[五次实测](../../../evidence/pve-test/2026-12-03-legacy-tianshu-five-request/README.md)和[历史只读定位](../../../evidence/pve-test/2026-12-03-legacy-tianshu-503-readonly/README.md)为证据，实测 503、503、200、200、200。两次失败的同 trace 剑身后到 HTTP 200 耗时 6.338/5.494 秒。三次成功重复加载两个快照。独立八条目录 trace 提供同窗回调时序旁证，SQL 执行计划不证明某个索引、CPU、GC、池或锁是慢因。

## 1. 精确单次读取

仅正常 REQUEST/GET 精确旧天枢路径 /api/v1/authorization/effective-permissions 和固定 manifest key tianshu.api.authorization.current 采用单次新鲜读取。方法前认证仍须完成。保留可信 USER 和 bearer proof、issuer、受信 tenant/header/scope、manifest/artifact/catalog/policy、版本/资格、撤销、期限、拒绝及审计确认。方法授权与响应共享同一已验证请求内快照。下一独立请求立即重验。其余方法、路径、dispatch、应用、SERVICE 和普通默认行为保持，禁止全局缓存或跳过 guard。

## 2. 有界预算

仅该读取的消费者配置 12 秒。其它消费原 5 秒。可测试单调 deadline 涵盖本地等待、SERVICE 取票和完整 HTTP body，到期取消消费者的等待/接收，无自动重试。旧 TiStarter 0.0.2 不具备受信 per-call 预算契约，远端剑身事务及目录仍按原 15 秒边界，客户端取消不能保证即时终止服务器正在处理的请求。保留 pool=4 及隔离并发检查，无新增 wire budget Header 或组件坐标。保持最后 expiry、proof、审计和错误码。用封存前端已核 15 秒实际外层与 Gateway 实值验证，端到端不超过 14 秒，至少 1 秒余量。精确目标预算仍须按实际剩余的 14 秒外层并为严格审计预留 2 秒裁减。验证长读边界叠加 1.5 秒认证与审计夹具，热单次读取目标不超过 4 秒。只有对象和行为证据均通过才能签收。

## 3. 等价批量资格

合并剑身 A 个同类本地 SELECT。维持原事务、目录实时有效、全租户角色图、继承、跨应用 DSD、资格和拒绝语义。原目录 HTTP 保持可验证的实时读取和既有 15 秒处理时限。目标消费者的 12 秒取消不强停远端处理。无新的 DDL、索引、队列、缓存和授权范围。

## 4. 隔离和安全回归

真隔离验证首笔冷态、热态、普通并发、连接池仍为 4、过载/期限拒绝、下一请求撤销和原守柄严格 ACK。测试跨租户、伪造 Header、过期、资格以及所有原验收边界。固定低基数阶段、耗时、剩余预算和安全错误类别，不记录票、proof、原认证头或敏感错误文本。当前不得对 pve-test 做数据库访问（含只读）、现场登录、业务 GET、换票或运行变更。

## 5. 形式制品

预计新的剑身 Maven Starter 0.0.4、剑身 Admin 和天枢 Admin 各 0.0.3，先核 Nexus 空位；不覆盖旧版本。只把两个实际消费者显式 pin，保留 parent 0.0.1、其它依赖及天枢旧 Starter 0.0.2 字节。先构建、验证和读回新 Starter，再以已读回依赖构建两个 Admin。精确 GitLab SHA、POM/JAR/exec、FULL、OCI config/层和实际容器 JAR 逐一回读；其它八个 OCI 只读复用。不构建前端、纯埋点镜像或集群 CI Job。保留原 producer 及资格回读纪律。

## 6. 预检及下轮 B2

只允许对准确 context/API/CA/集群 UID 的对象进行 Server Dry-Run，精确比对旧七 listener/Route、Service、Deployment、Gateway UID/RV/class、Argo 四 App 暂停无 operation、17 HPA 冻结。Namespace 仍缺时六项记录为先决条件，保持实际未创建。未来另签 B2，三库备份和独立 SHA-256 读回后继续原迁移。stable 升级与实际 producer/qualification 回读后，且新租户前，真实旧身份冷/热 5/5 达到 HTTP 200、15 秒外层至少 1 秒余量及普通并发与各实际副本验证。保留旧七入口与旧 SERVICE、禁止切流、不依赖本机 Docker，遵守 120/180/240 闸门。此轮的隔离与预检不代替下一维护窗。

Phase 0、4A、B1.5 和 [Phase 4B-Fix](../../operations/tenant-ingress-phase4b-fix-proposal.md) 已接受合同的其他规则保持生效。
