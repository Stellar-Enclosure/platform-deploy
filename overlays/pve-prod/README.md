# Stellar Enclosure — PVE Production Overlay (`ziwei-prod`)

本目录定义 **Stellar Enclosure 紫微体系（`ziwei`）** 在 `pveprod-07-04` 集群的生产环境 GitOps 声明（**当前为未上线状态，与 `overlays/pve-test/` 对齐为「共享底座 + 业务域」结构，全部 Application 保持手工同步，待业务验收与上线审批后按域分批上线**）。

## 目录与 Argo CD Application 映射

所有 Application 声明位于 [`argocd/ziwei-prod.yaml`](argocd/ziwei-prod.yaml)，统一隶属 `AppProject/ziwei-prod`、跟踪 `main` 分支、关闭自动同步（仅人工审批后触发同步），并开启 `ServerSideApply=true` 与 `FailOnSharedResource=true`：

| Argo CD Application | Overlay 路径 | 说明 |
| --- | --- | --- |
| `ziwei-prod-foundation` | `foundation/` | 跨业务共享底座（网络策略、Gateway/Mesh 基线、公共 RBAC、`ziwei-hikari-defaults`） |
| `ziwei-prod-portal` | `apps/portal/` | Portal 工作台与官网（待上线前补充锁定摘要清单） |
| `ziwei-prod-tianquan` | `apps/tianquan/` | 天权身份与权限域（待上线前补充锁定摘要清单） |
| `ziwei-prod-tianshu` | `apps/tianshu/` | 天枢配置与注册中心域（待上线前补充锁定摘要清单） |
| `ziwei-prod-yuheng` | `apps/yuheng/` | 玉衡网关、OpenAPI、MCP 与模型代理域（待上线前补充锁定摘要清单） |
| `ziwei-prod-yaoguang` | `apps/yaoguang/` | 瑶光知识库与检索域（待上线前补充锁定摘要清单） |
| `ziwei-prod-tianji` | `apps/tianji/` | 天机流程与 Agent 域（待上线前补充锁定摘要清单） |
| `ziwei-prod-tianxuan` | `apps/tianxuan/` | 天璇动态线程池监控域（待上线前补充锁定摘要清单） |
| `ziwei-prod-chuanshe` | `apps/chuanshe/` | 传舍通知与邮件域（待上线前补充锁定摘要清单） |
| `ziwei-prod-tianshi` | `apps/tianshi/` | 天市套件（宗人、帛度、列肆，待上线前补充锁定摘要清单） |

## 核心规范对齐

所有资源严格遵循 [星垣紫微体系 K8s 与运维命名规范](../../docs/specs/ziwei-naming-standard.md)：

- **业务命名空间**：统一收口至单一 `ziwei-prod`，通过 `app.kubernetes.io/name` 与 `app.kubernetes.io/component` 区分前后端与服务。
- **Harbor 制品项目**：`harbor.k8s.internal.egon.top/stellar-ziwei/<image>@sha256:...`（严格遵守 Stage 13 CEL 摘要锁定与私有镜像源策略）。
- **数据底座契约**：对接 `data-prod`（`pg-app` / `pg-platform`、`redis-prod`、`rabbitmq-prod`），`ziwei-prod` Namespace 打标 `workload.egon.top/environment=prod`，第 10 步数据 CR 与卷归属不由 Argo CD 管理。
- **域名路由**：沿用租户域名 + 路径分流模式（不按应用拆分二级域名）。

## 上线前置检查清单（上线前人工确认）

1. 在 `ziwei-prod` 创建 `stellar-harbor-pull`（使用 `robot$stellar-ziwei+pull`）、内部 CA `ConfigMap` 及各服务生产 Secret。
2. 在 `data-prod` 核对生产 PG 库/角色、Redis ACL、RabbitMQ vhost 与凭据。
3. 使用内部 CA 签发 `*.ziwei-prod.svc.cluster.local` 内部 mTLS 证书与生产租户入口 TLS 证书。
4. 先按业务域在 `apps/<域>/` 补齐镜像摘要锁定清单并通过 `make check`，再应用 `argocd/ziwei-prod.yaml` 按域人工审批同步上线。
