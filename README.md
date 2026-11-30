# Stellar Enclosure 应用拓扑部署资产（对接 pveprod 底座）

本仓库已剥离所有集群底座资产（Cilium CNI、HostFirewall、WireGuard、基础 Gateway、底座命名空间、底座准入策略、独立数据与观测系统），底层基础设施统一由 `cloud-native-platform-lab/pveprod` 提供。

本仓库专职维护 **Stellar Enclosure 应用层拓扑**：
- `base/network/`：应用层命名空间（带 `security.egon.top/business-workload=true` 与 PSA `restricted`）以及纯应用东西向/受控出口策略；
- `base/rbac/`：应用控制面最小权限 RBAC（`tianshu-*`、`yuheng-publisher`）；
- `base/mesh/`：服务间 GAMMA 东西向 `Service`、`HTTPRoute`、`GRPCRoute`；
- `base/gateway/`：应用侧后端 `Service` 与 `ReferenceGrant`（北向 Gateway 由 `pveprod` 承接）；
- `base/workloads/`：全部 Java 服务工作负载基线，已统一配置：
  - **JVM 堆大小与容器内存限制**：在线服务 `-Xms128m -Xmx384m`（`requests 100m/384Mi`、`limits 768Mi`），轻量控制面 `-Xms96m -Xmx256m`（`requests 50m/256Mi`、`limits 512Mi`）；其中 `tianshu-observer` 按实测进程内存使用 `requests 50m/512Mi`、`limits 768Mi`，JVM 堆上限保持 `256m`；
  - **跨节点弹性调度**：允许调度到 `worker` 与 `infra` 节点（优先 `worker`，余量溢出 `infra`，强制排除 `storage` 与 `control-plane`），同类副本按主机名反亲和打散；
  - **安全上下文**：非 root、只读/最小能力，满足 PSA `restricted` 与 `pveprod` 第 13 步原生 CEL 准入护栏。

## 本地离线校验

```bash
kubectl kustomize . >/dev/null
```
