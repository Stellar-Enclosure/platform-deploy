# Phase 4B-1.5 守柄登录制品封存

第十份镜像已封存并通过 Harbor 独立只读回验。受保护 dev 的源提交为 `d31f62a3b6cac838bba8b47f35d751f1145853ce`，新增发布范围只有已审的两条登录文件改动。GitLab 流水线 `289` 采用 ci.skip，零任务、零下游流水线。构建采用集群外 Node 24 和锁定 Nexus，SDK 保持 `0.1.9`，普通根路径构建和 Nginx 配置沿用原版本。

| 字段 | 值 |
| --- | --- |
| 新标签 | `d31f62a3b6ca-auth-assets-b15` |
| 不可变镜像 | `harbor.k8s.internal.egon.top/stellar-enclosure/tianquan-shoubing-web@sha256:adfe4a5b31955d188acf4590fd9f4a440b2bc7248478931690b753a2f7cb51af` |
| FULL 权限 manifest | `e3afb5d6dd7c26aafed07b7eb46b635ce07d8663df6fc50474223c0ac1f1fbec` |
| dist 文件摘要 | `569471b9127b08e2b0b9b31a542f2e40898c1acb58e735c4efe818441b333193` |
| 独立 Harbor 读回 | `linux/amd64`，应用 source/revision、基础层和 39 个 dist 文件摘要均相符 |

14 项 Vitest 和类型检查通过。Chromium 复验正式制品在 `/login` 和旧数字租户路径均挂载增强界面并发出带 CSRF 的原生表单 POST，错 action 和缺 CSRF 均拒绝挂载。Nginx 对登录 JS/CSS 的 GET/HEAD 均返回 200，保留正确 MIME、`nosniff` 和缓存头，三条其他 auth 资源路径返回 404。

本轮止于制品封存。稳定 Deployment 的镜像更新和 T04 的真实 OAuth 验收留待 Phase 4B-2 单独授权。
