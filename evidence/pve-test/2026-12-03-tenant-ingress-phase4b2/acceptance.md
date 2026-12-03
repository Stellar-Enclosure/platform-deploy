# Phase 4B-2 双租户运行验收矩阵

本轮在现场 DDL 前停步。test1/test2 CREATE 未提交，未创建 T04 临时账号，未启用 18128/18129，未部署新入口。以下状态记录实际执行边界，不能把 B1.5 的离线验证或 server dry-run 升格为运行通过。

用例来源：[冻结合同 T01–T09](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase0/contract.md)。

| 用例 | 验收内容 | test1 | test2 | 本轮证据与阻塞 |
| --- | --- | --- | --- | --- |
| T01 | 实际 Route、三头覆盖、精确服务目的和旧 Route 不变 | BLOCKED / 未运行 | BLOCKED / 未运行 | 新对象未提交；旧 Route/Service 不变由恢复审计另证，不代表新 Route 通过 |
| T02 | `/`、`/protal`、斜杠、assets、深链、config 格式、API 和 Wujie | BLOCKED / 未运行 | BLOCKED / 未运行 | 新 path 前端未部署，未进行真实浏览器 Wujie 验收 |
| T03 | 并发登录事务、同源 storage、i18n 隔离、退出及迟到写保护 | BLOCKED / 未运行 | BLOCKED / 未运行 | 无新租户会话；未使用旧主体猜测或重置密码 |
| T04 | 新 `/login` 与旧数字登录、redirect/iss/token、popup/iframe、退出及旧 SERVICE | BLOCKED / 未运行 | BLOCKED / 未运行 | 用户已授权临时验收账号；因租户未创建，本轮账号创建数为 0。旧 SERVICE 恢复烟测单独记录，不能作为 T04 全量通过 |
| T05 | 18128 直连、旧端口伪三头、Gateway 覆盖、重复/合并头 | BLOCKED / 未运行 | BLOCKED / 未运行 | 新连接器未启用；无实际 socket peer，不能声称最窄 CIDR 已实测 |
| T06 | 跨租户 Token/Host、错误 app/aud/issuer、unknown/disabled Host | BLOCKED / 未运行 | BLOCKED / 未运行 | 未取得两租户真实令牌与入口；不以静态 200 或离线测试代替 |
| T07 | 双副本 R/digest、一缺 R、断通知/控制面、lease、乱序、新 Pod 栅栏 | BLOCKED / 未运行 | BLOCKED / 未运行 | 新接收器和 publisher 未启动，没有 ACK/lease 运行证据 |
| T08 | 漏项 409、禁用边界、并发冲突、create/adopt/retry、权限旁路 | BLOCKED / 未运行 | BLOCKED / 未运行 | CREATE 未提交；不为取得 ID 故意制造部分失败工单 |
| T09 | 旧 SERVICE JWT/七域名/回调、新旧 listener 并行、ReplicaSet | BLOCKED / 未运行 | BLOCKED / 未运行 | 旧七域名 TLS/static 与旧服务恢复另有真实回执；新 wildcard 未追加，旧回调浏览器链未测，故整项不通过 |

S3 头像上传和跨租户头像访问也未运行。没有因此产生需删除的验收头像对象、临时用户或新租户凭据。历史账号及主体归属保持。

最终 Spec 状态：**BLOCKED，不能升级为 PASS**。具体静态缺口见 [blockers.md](blockers.md)，恢复点与停步摘要见 [README.md](README.md)。
