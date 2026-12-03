# Phase 1 并行静态候选

本目录只准备四个 `*-web-path` Deployment/ClusterIP Service、独立 Nginx ConfigMap 与静态 Pod 的 Cilium ingress 许可。不被现有 wave 或根 kustomization 引用；没有 Gateway、HTTPRoute、旧 Deployment、旧运行配置或后端资源。本阶段未 apply。

| 前端 | VITE_BASE_PATH | 候选 Deployment / Service | 镜像输入键 |
| --- | --- | --- | --- |
| portal | `/portal/` | `portal-web-path` | `PORTAL_PATH_IMAGE` |
| tianquan-jianshen-web | `/jianshen/` | `tianquan-jianshen-web-path` | `JIANSHEN_PATH_IMAGE` |
| yuheng-web | `/yuheng/` | `yuheng-web-path` | `YUHENG_PATH_IMAGE` |
| tianshu-web | `/tianshu/` | `tianshu-web-path` | `TIANSHU_PATH_IMAGE` |

四个镜像必须来自本阶段相应固定路径 dist 的独立构建，并记录制品摘要及镜像 digest。不得填写旧根路径镜像。Phase 1 的验收是实际 dist 与清单；未构建/推送镜像，未观测候选 Pod、EndpointSlice 或就绪状态。

准备一个仅含上表四个键的 JSON，每个值为相应 Harbor 仓库的 `@sha256:<64位小写hex>` 引用，再运行：

```sh
python3 render.py --images /secure/tenant-entry-path-images.json --output /tmp/tenant-entry-web-candidates.yaml
```

渲染器验证固定仓库、不可变摘要及与旧镜像不同，拒绝覆盖已有输出文件，不调用 kubectl。摘要与 dist 的真实来源还须以构建记录核对，渲染器不能证明该关系。

Pod 与 Service 都使用独立名称及 `stellar.io/entry-variant: tenant-path`；不会与旧 Service selector 或旧 Deployment selector 相交。保留既有非 root、资源限制、镜像拉取与调度基线。Nginx 将回源路径视为已由后继网关剥离应用前缀，`/api` 不落 SPA；静态 `/config.js` 显式返回 503/no-store，等待 Phase 2 动态配置接管。不会装载旧租户 runtime ConfigMap。

候选访问日志仅记录 `$request_method $uri`，不记录查询串、Referer、Cookie、Authorization；错误日志写入 `/dev/null`，避免 Nginx 默认错误上下文包含 OAuth 查询串。此取舍会减少候选故障日志，应结合 Pod/健康指标诊断；后继可在同样不泄露回调参数的前提下改进。健康探针与静态资产可单独验证；真实认证、Header 安全边界及公开路由切换在后续 Phase 验收。
