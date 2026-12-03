# 守柄登录资源发布缺口

**T04 仍待验收。** 冻结路由将新登录 Host 的 `/login` 发往守柄 18128，将 `/auth-assets/stellar-login.js` 和 `.css` 发往 `stellar-web-test/tianquan-shoubing-web:8080`。

两个 Ready Pod 均运行 `sha256:668ef3c2edaa2f1203d89174d40de98a54d89ccee10de203a4450aac18b291ac`。Harbor 只读回验了镜像配置和 12 个层的摘要。登录资产层内的应用构建记录指向 `a472546897541e1e0c0e539dffb63340c11bb25e`，对应 GitLab 流水线 268、任务 625。镜像通用 revision 标签与 Nginx 基础镜像一致。

| Chromium 本地夹具 | 现行稳定资源 | Phase 2 本地资源 |
| --- | --- | --- |
| 有效 `/login` 上下文 | 保留服务端原生表单 | React 登录界面挂载 |
| 有效 `/tenants/12/login` 上下文 | React 登录界面挂载 | React 登录界面挂载 |
| 错 action 或缺 CSRF | React 登录界面拒绝挂载 | React 登录界面拒绝挂载 |

两种资源在有效场景均发出了带 CSRF 的原生 POST，由本地夹具拦截。当前缺口是新路径上的增强登录界面。真实 redirect、issuer、token、popup、iframe、统一退出和旧 SERVICE 换票仍待验收。

待构建坐标是内部 `stellar-enclosure/tianquan-shoubing-web` 的已批准源码 `d31f62a3b6cac838bba8b47f35d751f1145853ce`。第五前端的推送和制品封存需要单独授权，`stellar-web-test/tianquan-shoubing-web` 稳定 Deployment 的镜像更新需要 Phase 4B-2 放行。此次执行环境读回和本地验证。
