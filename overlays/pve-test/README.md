# Stellar Enclosure — PVE Test Overlay (`ziwei-test`)

本目录定义 **Stellar Enclosure 紫微体系（`ziwei`）** 在 `pveprod-07-04` 集群测试环境（单一命名空间 `ziwei-test`）的现态 GitOps 声明，由 Argo CD `AppProject/ziwei-test` 下的 **1 个底座应用 + 10 个业务域应用**自动跟踪 `dev` 分支并同步。

所有资源命名严格遵循 [星垣紫微体系 K8s 与运维命名规范](../../docs/specs/ziwei-naming-standard.md)。

## 目录与 Argo CD Application 映射

所有 Application 声明统一位于 [`argocd/ziwei-test.yaml`](argocd/ziwei-test.yaml)，均开启 `ServerSideApply=true`、`FailOnSharedResource=true`、`RespectIgnoreDifferences=true` 与自动同步（`selfHeal: true`、`prune: false`）。

| Argo CD Application | Overlay 路径 | 职责与纳管范围 |
| --- | --- | --- |
| `ziwei-test-foundation` | `foundation/` | 跨业务共享底座：`ziwei-*` 命名空间级 `CiliumNetworkPolicy`、`ziwei-hikari-defaults`、`llama-bge-m3` 向量推理服务、`CronJob/ziwei-jwks-projection-renewer` |
| `ziwei-test-portal` | `apps/portal/` | 工作台前端 `portal-web`（配置 `portal-web-config`）与官网 `stellar-website` |
| `ziwei-test-tianquan` | `apps/tianquan/` | 天权（身份/组织/OAuth2/RBAC3）：`tianquan-service`、`tianquan-web`、`control/test1/test2-auth` HTTPRoute、`tianquan-gateway-sync` RBAC 与迁移 Job |
| `ziwei-test-tianshu` | `apps/tianshu/` | 天枢（配置/注册发现/多语言/主数据）：`tianshu-admin-stable`、`tianshu-config`、`tianshu-config-publisher`、`tianshu-observer`、`tianshu-web` 及应用级 RBAC |
| `ziwei-test-yuheng` | `apps/yuheng/` | 玉衡（应用接入/路由发布/OpenAPI/MCP/模型代理）：`yuheng-admin`、`yuheng-publisher`、`yuheng-mcp-service`、`yuheng-model-service`、`yuheng-web` 及网络策略/RBAC |
| `ziwei-test-yaoguang` | `apps/yaoguang/` | 瑶光（知识库/检索问答/Wiki）：`yaoguang-stable`、`yaoguang-worker`、`yaoguang-canary`、`yaoguang-web`、S3 头像网络策略与 PreSync 迁移 Job |
| `ziwei-test-tianji` | `apps/tianji/` | 天机（流程/任务/Agent 会话）：`tianji-agent-api`、`tianji-process-api`、`tianji-web` 及迁移 Job |
| `ziwei-test-tianxuan` | `apps/tianxuan/` | 天璇（动态线程池监控与治理）：`tianxuan-service`、`tianxuan-web`、观测出口策略与控制台只读 RBAC |
| `ziwei-test-kaiyang` | `apps/kaiyang/` | 开阳（AI 质量与自动化测试平台）：`kaiyang-service`、`kaiyang-web`、沙箱 Job RBAC 与观测/GitLab 出口策略 |
| `ziwei-test-chuanshe` | `apps/chuanshe/` | 传舍（通知与外部邮件投递）：`chuanshe-service`、`chuanshe-web`、`mailpit` 及外发邮件网络策略 |
| `ziwei-test-tianshi` | `apps/tianshi/` | 天市套件（宗人 `zongren`、帛度 `bodu`、列肆 `liesi` 前后端 `*-service`/`*-web` 与网关入站策略） |

## 资源归属边界（防止 `FailOnSharedResource` 冲突）

1. **跨 2 个及以上业务域共用的资源**必须放入 `foundation/`。
2. **仅服务于单一业务域的资源**放入 `apps/<业务域>/`，域内按职责拆分为 `backend.yaml`、`web.yaml`、`routes.yaml`、`migration.yaml`、`rbac.yaml`、`network.yaml`。
3. 新增业务域时，在 `apps/<新域>/` 建立 `kustomization.yaml`，同步在 [`argocd/ziwei-test.yaml`](argocd/ziwei-test.yaml) 与仓库根目录 [`Makefile`](../../Makefile) 的 `KUSTOMIZE_PATHS` 中登记。
4. 更新镜像摘要时，同步更新 [`images.lock.json`](images.lock.json)，推送前执行根目录 `make check` 及针对对应域目录的 `kubectl diff --server-side`。
