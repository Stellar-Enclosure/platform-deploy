# Stellar Enclosure — PVE Production Overlay (`ziwei-prod`)

本目录定义 **Stellar Enclosure 紫微体系（`ziwei`）** 在 `pveprod-07-04` 集群的生产环境 GitOps 声明（**当前为已就绪未上线状态，待业务验收与上线审批后按波次应用**）。

## 核心规范对齐
- **业务命名空间**：统一收口至单一 `ziwei-prod`（替代旧 `apps-prod` / `permission-prod` / `platform-prod` / `platform-system` / `yuheng-routes`），通过 `app.kubernetes.io/name` 与 `app.kubernetes.io/component` 区分前后端与服务。
- **Harbor 制品项目**：`harbor.k8s.internal.egon.top/stellar-ziwei/<image>@sha256:...`（严格遵守 Stage 13 CEL 摘要锁定与私有镜像源策略）。
- **GitOps 同步源**：`https://gitlab.svc.internal.egon.top/stellar-enclosure/foundation/platform-deploy.git`（`targetRevision: main`）。
- **数据底座契约**：对接 `data-prod`（`pg-app` / `pg-platform`、`redis-prod`、`rabbitmq-prod`），`ziwei-prod` Namespace 打标 `workload.egon.top/environment=prod`，第 10 步数据 CR 与卷归属不由 Argo CD 管理。
- **域名路由**：沿用租户域名 + 路径分流模式（不按应用拆分二级域名）。

## 上线前置检查清单（上线前人工确认）
1. 在 `ziwei-prod` 创建 `stellar-harbor-pull`（使用 `robot$stellar-ziwei+pull`）、内部 CA `ConfigMap` 及各服务生产 Secret。
2. 在 `data-prod` 核对生产 PG 库/角色、Redis ACL、RabbitMQ vhost 与凭据。
3. 使用内部 CA 签发 `*.ziwei-prod.svc.cluster.local` 内部 mTLS 证书与生产租户入口 TLS 证书。
4. 先应用 `argocd/ziwei-prod.yaml`（`AppProject` 与 `Application`），再按波次同步上线。
