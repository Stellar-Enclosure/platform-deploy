# 阶段一验收状态

两租户 T01–T09 均为 **BLOCKED / NOT RUN**。守柄启动未通过，禁止把备份、validate、静态 200 或离线渲染升格为新租户验收。

| 项目 | test1 | test2 |
| --- | --- | --- |
| T01 路由与可信请求头 | NOT RUN | NOT RUN |
| T02 路径、静态资源、API、Wujie | NOT RUN | NOT RUN |
| T03 并发登录、隔离与退出 | NOT RUN | NOT RUN |
| T04 React 登录、回调、会话、S3 头像 | NOT RUN | NOT RUN |
| T05 18128、旧端口与伪造头拒绝 | NOT RUN | NOT RUN |
| T06 跨租户、错误票据与禁用 Host | NOT RUN | NOT RUN |
| T07 双副本、ACK、lease、乱序与新 Pod 栅栏 | NOT RUN | NOT RUN |
| T08 CREATE、WAITING_CATALOG、ADOPT 与权限边界 | NOT RUN | NOT RUN |
| T09 新旧入口、旧 SERVICE 与 ReplicaSet 回归 | NOT RUN | NOT RUN |

旧七域名本窗停步后静态与 TLS 14/14 通过，不能据此声称动态 API 或内部 SERVICE 已恢复。旧 HUMAN 一冷四热为 0/5；18128/18129 未启用，没有实测最窄 CIDR。阶段二、三未开始。

本窗未创建 QA 主体、ADOPT 样本、HUMAN Token 或临时验收 Secret。用户批准的生命周期安排保持：主体留到阶段三，阶段一结束先撤会话和删本地明文，最终随机重置、撤销会话并销毁密码和临时 Secret，保留 ACTIVE 初始身份。该安排尚未进入现场执行。
