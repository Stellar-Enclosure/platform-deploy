# Phase 4B-2 本窗双租户 T01–T09

**两租户所有项均 BLOCKED / 未运行。** 本窗在第 4 步守柄启动拒绝后停步，尚未到第 6 步旧 HUMAN 与第 7 步租户开通；不可将离线、模板、备份或预检升格为验收。

| 用例 | 验收内容 | test1 | test2 | 本轮边界 |
| --- | --- | --- | --- | --- |
| T01 | 实际 Route、三头覆盖、精确服务目的和旧 Route 不变 | BLOCKED / 未运行 | BLOCKED / 未运行 | 新 Route 未提交；旧 Route/Service 不变由本窗只读审计另证，不代表新 Route 通过 |
| T02 | `/`、`/protal`、斜杠、assets、深链、config 格式、API 和 Wujie | BLOCKED / 未运行 | BLOCKED / 未运行 | 新 path 前端未部署，未进行真实浏览器 Wujie 验收 |
| T03 | 并发登录事务、同源 storage、i18n 隔离、退出及迟到写保护 | BLOCKED / 未运行 | BLOCKED / 未运行 | 无新租户会话；未使用旧主体猜测或重置密码 |
| T04 | 新 `/login` 与旧数字登录、redirect/iss/token、popup/iframe、退出及旧 SERVICE | BLOCKED / 未运行 | BLOCKED / 未运行 | 用户已授权临时验收账号；因租户未创建，本轮账号创建数为 0。旧 SERVICE 维护前烟测单独记录，不能作为 T04 全量通过 |
| T05 | 18128 直连、旧端口伪三头、Gateway 覆盖、重复/合并头 | BLOCKED / 未运行 | BLOCKED / 未运行 | 新连接器未启用；无实际 socket peer，不能声称最窄 CIDR 已实测 |
| T06 | 跨租户 Token/Host、错误 app/aud/issuer、unknown/disabled Host | BLOCKED / 未运行 | BLOCKED / 未运行 | 未取得两租户真实令牌与入口；不以静态 200 或离线测试代替 |
| T07 | 双副本 R/digest、一缺 R、断通知/控制面、lease、乱序、新 Pod 栅栏 | BLOCKED / 未运行 | BLOCKED / 未运行 | 新接收器和 publisher 未启动，没有 ACK/lease 运行证据 |
| T08 | 漏项 409、禁用边界、并发冲突、create/adopt/retry、权限旁路 | BLOCKED / 未运行 | BLOCKED / 未运行 | CREATE 未提交；不为取得 ID 故意制造部分失败工单 |
| T09 | 旧 SERVICE JWT/七域名/回调、新旧 listener 并行、ReplicaSet | BLOCKED / 未运行 | BLOCKED / 未运行 | 旧七域名 TLS/static 与维护前旧 SERVICE 另有真实回执；新 wildcard 未追加，旧回调浏览器链未测，故整项不通过 |

T04 无临时用户创建或登录；新 `/login` AuthAssets 尚未滚动，天枢/玉衡 Wujie、剑身默认无权/IAM拒绝、退出及 S3 头像均未测。T08 未绑定 ADOPT 样本未创建。T09 只有维护前两笔原 scope SERVICE 200 和停步后静态/TLS 14/14；旧动态服务尚未恢复，整项不得判 PASS。18128/18129 未启用，没有最窄 socket peer CIDR。
