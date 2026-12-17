# Stellar Enclosure 应用拓扑部署资产（对接 pveprod 底座）

本仓库维护应用层 GitOps 拓扑，底层基础设施（Cilium CNI、HostFirewall、WireGuard、基础 Gateway、底座准入、数据与观测系统）由工作区 `infra-sre/pveprod/` 维护。宿主机、Ceph、数据库底座操作脚本应放回底座目录。

本仓库专职维护 **Stellar Enclosure 应用层拓扑**：
- `base/network/`：应用层命名空间（带 `security.egon.top/business-workload=true` 与 PSA `restricted`）以及纯应用东西向/受控出口策略；
- `base/rbac/`：应用控制面最小权限 RBAC（`tianshu-*`、`yuheng-publisher`）；
- `base/mesh/`：服务间 GAMMA 东西向 `Service`、`HTTPRoute`、`GRPCRoute`；
- `base/gateway/`：应用侧后端 `Service` 与 `ReferenceGrant`（北向 Gateway 由 `pveprod` 承接）；
- `base/workloads/`：全部 Java 服务工作负载基线，已统一配置：
  - **JVM 堆大小与容器内存限制**：在线服务 `-Xms128m -Xmx384m`（`requests 100m/384Mi`、`limits 768Mi`），轻量控制面 `-Xms96m -Xmx256m`（`requests 50m/256Mi`、`limits 512Mi`）；其中 `tianshu-observer` 按实测进程内存使用 `requests 50m/512Mi`、`limits 768Mi`，JVM 堆上限保持 `256m`；
  - **跨节点弹性调度**：允许调度到 `worker` 与 `infra` 节点（优先 `worker`，余量溢出 `infra`，强制排除 `storage` 与 `control-plane`），同类副本按主机名反亲和打散；
  - **安全上下文**：非 root、只读/最小能力，满足 PSA `restricted` 与 `pveprod` 第 13 步原生 CEL 准入护栏。

## 目录职责与维护规范

| 目录 | 职责与边界 |
| --- | --- |
| `kustomization.yaml`、`base/` | 应用层生效拓扑基线；目录治理不得改变其路径或渲染语义。 |
| `overlays/pve-test/` | Argo CD 测试环境（`ziwei-test`）现态输入，按职责拆分为 `argocd/`、`foundation/` 与 `apps/<业务域>/`；详见 [overlays/pve-test/README.md](overlays/pve-test/README.md) 与[紫微体系命名规范](docs/specs/ziwei-naming-standard.md)。 |
| [tools/](tools/README.md) | 可复用脚本与 `tests/`；新脚本禁止直接写入 `evidence/`，提供 `--help`、显式输入/输出及离线测试。 |
| [docs/](docs/README.md) | `runbooks/` 现态手册、`specs/` 契约、`history/` 过程记录；已有引用路径按兼容策略逐步迁移。 |
| [candidates/](candidates/README.md) | 活跃维护窗的候选与兼容入口；窗口结束后核查调用关系，再清理或归档。 |
| [promotions/](promotions/README.md) | 仅保留活跃、待验收或待回退维护窗；owner 签收、回退期结束且证据封存后退场。 |
| `evidence/` | 按环境/日期保存脱敏结果、清单和摘要；二进制原始材料外置，保留对象 URI/版本与 SHA-256。已有历史 JSON 不改写。 |
| `environments/staging/` | 尚有旧流程引用的未注册输入，本次保留；不能视为已被 overlays 完全替代。 |

当前 Phase 4B-Fix / B2 的原文档、候选、`promotions/pve-test/tenant-ingress-phase4b2/` 及三处 2026-12-03 活跃证据保持兼容路径。4B / B1.5 的渲染和测试 wrapper 仍供 Fix 调用，不能单独删除。

历史 bootstrap 文档：[PLAN](docs/history/pve-test-bootstrap/PLAN-PVE-TEST.md) · [PROMPTS](docs/history/pve-test-bootstrap/PROMPTS-PVE-TEST.md) · [EVIDENCE](docs/history/pve-test-bootstrap/EVIDENCE-PVE-TEST.md)。本次治理的[变更与验收](docs/history/platform-deploy-step1/changes.md)、[脚本清单](docs/history/platform-deploy-step1/scripts.md)及[证据/staging/未跟踪资产盘点](docs/history/platform-deploy-step1/inventory.md)可供审阅。

`.gitignore` 防止未来原始二进制证据误入库，已跟踪文件不受影响；当前四个未跟踪 Phase 1 tarball 显式保留可见，待人工确认后再外置。没有删除既有二进制、未跟踪证据或 staging。

## 本地离线校验

推荐使用根目录 `Makefile` 一键执行全部离线校验（不连接集群或远端 Git）：

```bash
make check          # 依次执行 check-kustomize / lint / test / check-links
make help           # 查看全部离线校验目标
```

或分项运行原始命令：

```bash
kubectl kustomize . >/dev/null
kubectl kustomize overlays/pve-test/argocd >/dev/null
kubectl kustomize overlays/pve-test/foundation >/dev/null
for app in portal tianquan tianshu yuheng yaoguang tianji tianxuan chuanshe tianshi; do
  kubectl kustomize "overlays/pve-test/apps/$app" >/dev/null
done
python3 -m unittest discover -s tools/tests -p 'test_*.py'
```

测试依赖与 wrapper 验证命令见 [tools/README.md](tools/README.md)。这些命令只渲染本地输入、执行单测；不证明集群运行状态或维护窗验收通过。
