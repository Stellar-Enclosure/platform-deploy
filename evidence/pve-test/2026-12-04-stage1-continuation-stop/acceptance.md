# 双租户验收实绩

**BLOCKED / NOT RUN。未开通 test1/test2；不得将 Pod Ready、备份或旧静态 200 计入 T01–T09 通过数。**

| 项目 | test1 | test2 |
| --- | --- | --- |
| T01 路由与可信请求头 | NOT RUN | NOT RUN |
| T02 路径、静态资源、API、Wujie | NOT RUN | NOT RUN |
| T03 并发登录、隔离与退出 | NOT RUN | NOT RUN |
| T04 React 登录、回调、会话、S3 头像 | NOT RUN | NOT RUN |
| T05 18128、旧端口与伪造头拒绝 | NOT RUN | NOT RUN |
| T06 跨租户、错误票据与禁用 Host | NOT RUN | NOT RUN |
| T07 双副本、ACK、租约与乱序栅栏 | NOT RUN | NOT RUN |
| T08 CREATE、WAITING_CATALOG、ADOPT 与权限边界 | NOT RUN | NOT RUN |
| T09 新旧入口及旧 SERVICE 回归 | NOT RUN | NOT RUN |

旧 HUMAN 一冷四热：0/5，尚未执行。18128/18129 未开启，最窄 CIDR 未实测。控制目录 FULL/资格/绑定未执行本轮升级激活；6 项发布器后置 Server Dry-Run 未到执行阶段。

旧七入口静态/TLS 为14/14 HTTP 200。内部 SERVICE 实际换票、动态 API 和旧浏览器回调仍未完成验收，不能据静态探针声称恢复。
