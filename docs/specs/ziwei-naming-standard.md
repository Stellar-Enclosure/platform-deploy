# 星垣紫微体系（Ziwei）Kubernetes 与运维命名规范

- **版本**：v1.0
- **生效日期**：2026-12-17
- **适用范围**：`platform-deploy`、`infra-sre`、以及 `ziwei-test` / `ziwei-prod` 命名空间下的所有 Kubernetes 资源、Argo CD 应用、可观测配置与运维脚本。

---

## 1. 核心原则

1. **按业务域分层，不用阶段编号**：业务资源归属到共享底座 `foundation` 或具体业务域 `<domain>`（`portal`、`tianquan`、`tianshu`、`yuheng`、`yaoguang`、`tianji`、`tianxuan`、`chuanshe`、`tianshi`），严禁在业务命名空间内出现 `wave-a/b/c`、`stage11/12/13`、`phase4b`、`b0/b15` 等历史阶段或临时演练前缀。
2. **体系前缀明确分工**：
   - `ziwei-*`：紫微业务运行体系级资源（命名空间、Argo CD AppProject/Application、共享底座策略、JWKS 续期任务、身份投影 Secret、观测对接对象）。
   - `<domain>-*` 或 `<app>-*`：单业务域或单应用专属资源。
   - `stellar-*`：仅保留给**平台级品牌共享原语**（CA、镜像拉取凭据、网关入口、跨体系数据认证、独立官网），不再用于新建业务工作负载或单域配置。
3. **选择器、监控标签与对象名三者一致**：工作负载的 `metadata.name`、`Service` 名称、`app.kubernetes.io/name` 标签保持一致，避免 CiliumNetworkPolicy、Prometheus `up{app=...}` 和 Grafana/Tempo 延迟映射出现漂移。
4. **严禁静态哈希名入库**：静态 YAML 中的 ConfigMap/Secret 名称必须语义化，禁止携带 8~10 位随机哈希后缀；内容哈希后缀仅允许由 Kustomize `configMapGenerator` 在渲染时动态生成。
5. **退役组件彻底清零**：已合并或下线的历史组件名（如 `tianquan-shoubing`、`tianquan-jianshen`、旧单体 `tianquan`）禁止在现役 Overlay、路由、RBAC、策略、镜像锁和告警规则中残留。

---

## 2. GitOps 目录与 Argo CD 命名规范

| 对象类型 | 命名格式 | `ziwei-test` 示例 | `ziwei-prod` 示例 |
| --- | --- | --- | --- |
| 业务命名空间 | `ziwei-<env>` | `ziwei-test` | `ziwei-prod` |
| Argo CD AppProject | `ziwei-<env>` | `ziwei-test` | `ziwei-prod` |
| 底座 Application | `ziwei-<env>-foundation` | `ziwei-test-foundation` | `ziwei-prod-foundation` |
| 业务域 Application | `ziwei-<env>-<domain>` | `ziwei-test-yuheng`、`ziwei-test-tianshi` | `ziwei-prod-yuheng`、`ziwei-prod-tianshi` |
| Overlay 目录 | `overlays/pve-<env>/{foundation,apps/<domain>}/` | `overlays/pve-test/apps/yuheng/` | `overlays/pve-prod/apps/yuheng/` |
| 域内文件拆分 | `backend.yaml`、`web.yaml`、`routes.yaml`、`network.yaml`、`rbac.yaml`、`migration.yaml` | 同左 | 同左 |

**归属规则（避免 Argo CD `FailOnSharedResource` 冲突）**：
- 跨 2 个及以上业务域共享的资源放入 `foundation/`。
- 仅服务单一业务域的资源放入 `apps/<domain>/`。

---

## 3. 工作负载、Service、HPA、PDB 与 RBAC 命名规范

| 资源类型 | 命名格式 | 标准示例 | 禁止模式 |
| --- | --- | --- | --- |
| 单后端服务（Deployment / Service / SA / HPA / PDB） | `<app>-service` | `tianquan-service`、`tianxuan-service`、`chuanshe-service`、`zongren-service`、`bodu-service`、`liesi-service` | 无域前缀（如旧 `mcp-access-service`）、裸域名（旧 `tianquan`） |
| 域内多后端服务 | `<domain>-<role>` 或 `<domain>-<subapp>-service` | `yuheng-admin`、`yuheng-publisher`、`yuheng-mcp-service`、`yuheng-model-service`、`tianshu-admin-stable`、`tianshu-config`、`yaoguang-stable`、`yaoguang-worker`、`tianji-agent-api`、`tianji-process-api` | 脱离所属域名的独立服务名 |
| 前端静态服务（Deployment / Service） | `<app>-web` | `portal-web`、`tianquan-web`、`tianshu-web`、`yuheng-web`、`yaoguang-web`、`tianji-web`、`tianxuan-web`、`chuanshe-web`、`zongren-web`、`bodu-web`、`liesi-web` | `*-web-path`、`*-spa` |
| PreSync 迁移 Job | `<domain>[-<scope>]-migrate` | `yaoguang-migrate`、`tianji-migrate`、`tianquan-v13-datascope-migrate` | 不以 `-migrate` 结尾的迁移 Job（会漏配 `StellarTestFlywayJobFailed` 告警） |
| 共享底座定时任务（CronJob / SA / Role / RoleBinding） | `ziwei-<task>` | `ziwei-jwks-projection-renewer` | `stellar-*` 业务定时任务 |
| 域内 Role / RoleBinding | `<domain>-<purpose>` | `tianquan-gateway-sync`、`yuheng-publisher`、`tianxuan-k8s-console` | 裸动作名 |
| 命名空间专属 ClusterRole / ClusterRoleBinding | `ziwei-<env>-<domain>-<purpose>` | `ziwei-test-tianshu-config-verifier` | `stellar-test-*` |

---

## 4. ConfigMap 与 Secret 命名规范

| 类别 | 命名格式 | 标准示例 | 禁止模式 |
| --- | --- | --- | --- |
| 前端运行/Nginx 配置 | `<app>-web-config` | `portal-web-config`、`tianshu-web-config`、`yuheng-web-config`、`yaoguang-web-config`、`tianxuan-web-config`、`chuanshe-web-config` | `*-web-path-nginx`、`*-web-path-config`、`tenant-entry-path-nginx` |
| 后端运行/身份/持久化配置 | `<service>-{runtime,identity,persistence,edge-config}` | `tianshu-runtime`、`yuheng-admin-runtime`、`yuheng-admin-identity`、`yuheng-admin-edge-config`、`yuheng-mcp-identity`、`yuheng-model-identity`、`tianji-agent-identity`、`tianji-agent-persistence` | 静态手写 10 位哈希后缀（如 `tianshu-runtime-762bfbdcd9`） |
| 跨业务共享配置 | `ziwei-<purpose>` | `ziwei-hikari-defaults`、`ziwei-jwks-projection-renewer-script` | `wave-a/b/c-hikari` |
| 身份投影 Secret（JWKS + 服务凭据） | `ziwei-<service>-identity` | `ziwei-tianshu-identity`、`ziwei-yuheng-identity`、`ziwei-yuheng-publisher-identity`、`ziwei-yuheng-model-identity`、`ziwei-yuheng-mcp-identity`、`ziwei-yaoguang-identity`、`ziwei-tianji-agent-identity`、`ziwei-tianji-process-identity` | `stellar-test-*-identity`、`*-llm-identity` |
| 业务数据库凭据 Secret | `<domain>-pg-{runtime,migrate}-auth` | `tianquan-pg-runtime-auth`、`tianshu-pg-migrate-auth` | `shoubing-*`、`jianshen-*` |

---

## 5. 网络策略（CiliumNetworkPolicy）与路由（HTTPRoute）命名规范

| 类别 | 命名格式 | 标准示例 |
| --- | --- | --- |
| 命名空间级基线与公共出口 | `ziwei-<target>-<direction>` 或 `ziwei-network-baseline` | `ziwei-network-baseline`、`ziwei-pg-egress`、`ziwei-redis-egress`、`ziwei-rabbitmq-egress`、`ziwei-platform-kube-api`、`ziwei-tianshu-kube-api` |
| 跨业务网关入站 / 身份出口 | `ziwei-gateway-*` / `ziwei-tenant-*` / `ziwei-identity-*` | `ziwei-gateway-app-http`、`ziwei-gateway-tianquan-http`、`ziwei-gateway-tianshu-http`、`ziwei-tenant-entry-ingress`、`ziwei-tenant-web-ingress` |
| 单业务域网络策略 | `<domain>-<target>-{ingress,egress}` | `tianquan-gateway-ingress`、`tianquan-web-ingress`、`yuheng-access-identity-egress`、`tianxuan-web-ingress`、`chuanshe-external-mail-egress` |
| 租户应用 HTTPRoute | `<tenant>-<app>` | `control-portal`、`control-tianquan`、`test1-tianshu`（由 `tianquan-gateway-sync` 调谐）；`control-auth`、`test1-auth`、`test2-auth`（由 `apps/tianquan/routes.yaml` 纳管并指向 `tianquan-service:18120`） |

---

## 6. 可观测性对接命名规范

| 对象 | 命名规范 | 说明 |
| --- | --- | --- |
| `ziwei-test` 内 Alloy 发现 RBAC | `Role/ziwei-observability-discovery`、`RoleBinding/ziwei-observability-discovery` | 替代旧 `stage12-alloy-discovery`，仅授予 `pods` `list/watch` |
| `ziwei-test` 与 `observability` 间遥测网络策略 | `CiliumNetworkPolicy/ziwei-observability-telemetry` | 替代旧 `stage12-stellar-test-telemetry`，放行 `:9090` 指标抓取与 `:4317/:4318` OTLP 链路导出 |
| Spring Boot Actuator 抓取要求 | Pod 标注 `stellar.io/management-port: "9090"`，应用放行 `/actuator/prometheus` | 确保 Prometheus `up{job="stellar-enclosure-test",app="<name>"} == 1` |
| Tempo P99 延迟兜底映射 | `rules.yaml` 与 Grafana 大盘中 `app` 标签必须与现役工作负载一致 | 统一使用 `tianquan-service`、`yuheng-mcp-service`、`yuheng-model-service` |

---

## 7. 冻结基础设施基线例外清单

以下资源属于底层平台基线、品牌原语或历史监控连续性锚点，**明确豁免**改名，严禁为追求字面统一而破坏重建：

| 资源 / 类别 | 豁免原因 |
| --- | --- |
| `Gateway/stellar-test-gw`（`ziwei-test`）、`Secret/stellar-test-tls` | 网关 UID 与 VIP `172.22.92.202` 被 `yuheng-publication-inventory` 与 Cilium 策略引用；`stellar-*` 属平台入口品牌原语 |
| `ConfigMap/stellar-internal-ca`、`Secret/stellar-harbor-pull`、`Secret/stellar-{redis,rabbitmq}-test-auth`、`Secret/stellar-yuheng-admin-*-tls` | 跨环境/平台级共享信任与数据底座原语 |
| `Deployment/stellar-website`、`Service/stellar-website`、`HTTPRoute/stellar-website` | 独立官网站点（产品品牌名即为 `stellar-website`） |
| `Deployment/mailpit`、`Deployment/llama-bge-m3` | 第三方通用工具/推理服务，沿用上游组件名 |
| `ns/cnpl-0801`（`Gateway/internal` VIP `172.22.92.201`）、`ns/cnpl-0901`（`console-proxy`） | 集群管理面冻结底座，被全套基础设施脚本与 TLS 探针绑定 |
| Harbor 基础设施项目（`stage11-platform`、`stage12-observability`、`stage13-recovery`、`bootstrap`）及 `observability` 内部 `stage12-*` 底座对象 | 阶段化基础设施镜像仓与平台内部底座，非紫微业务工作负载；业务镜像统一在 `stellar-ziwei` |
| Prometheus `job="stellar-enclosure-test"`、告警规则名 `StellarTest*`、Grafana UID `stage12-stellar-test` | 保持既有监控历史时序与告警链接连续性（大盘标题已统一为 `Ziwei Test (Stellar Enclosure)`） |

---

## 8. 改名与滚动切换操作准则（Zero-Downtime）

对现役资源执行命名规范化改造时，必须严格遵守**“先增后切、验收再删”**四步流程（利用 Argo CD `prune: false` 保护）：

1. **前置凭据克隆**：若涉及 Secret 改名，在跳板机通过 `kubectl get secret <old> -o json | jq ... | kubectl apply -f -` 管道原地克隆，严禁明文输出凭据。
2. **新增与同步**：在 `platform-deploy` 提交新名称资源（保留或先创建新 Service / Deployment / ConfigMap / NetworkPolicy），等待 Argo CD 自动同步完成且所有新 Pod 全部 `Ready`。
3. **流量切换与行为验收**：确认 `tianquan-gateway-sync`（或声明式 `HTTPRoute`）已全部切向新 Service，门户 HTTPS 返回 `200`，JWKS 续期 Job 执行成功，Prometheus 目标 `up == 1`。
4. **旧对象退场**：先确认无现役 Pod 挂载旧 Secret / ConfigMap，再删除已替代的旧工作负载、旧 Service、旧策略与旧配置，最终确认全部 Argo CD Application 回到 `Synced + Healthy` 且 `0` 告警条件。
