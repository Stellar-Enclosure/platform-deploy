# Stellar Enclosure 云原生部署

此仓独立维护 Kubernetes 1.35、Cilium 1.20.5 与 Gateway API 1.6.3 的部署资产。平台维护版本、Gateway、公网证书、网络、准入和验证。服务 owner 维护 Kubernetes 工作负载和东西向生产者路由。玉衡发布器独立管理北向 URL 附着状态。

官方 Cilium Chart 由 Helm 渲染。平台资源由 kubectl 内置 Kustomize 组装。离线检查只读取本仓与已核验的上游制品。版本锁分别记录制品来源、内容摘要、镜像摘要与源代码提交。

## 本地检查

在本仓根目录运行：

- python3 -m unittest discover -s tests -v
- python3 scripts/lib/environment_guard.py --validate-registry
- python3 scripts/evidence/scrub.py --help

cluster.json 默认标记为 unregistered。录入隔离环境时使用显式 context、真实 HTTPS API 地址、kubeconfig 中 CA 数据解码字节的 SHA-256、kube-system UID 以及节点名与 UID 的完整集合。下面两份盘点分别登记网络依赖与工作负载归属。标记完整之前只允许离线工作。配置查看和身份验证不输出 kubeconfig 或认证值。身份检查使用只读 kubectl config/get。后续集群操作仍须在执行前复验同一身份。

私有原始证据存到 .private/，经 scrub.py 检查的结果存到 out/。证据采用受限 JSON 合同，需给出来源、Step、验证模式和 TEST ID。诊断正文、令牌、Cookie、Secret 值及完整抓包不进入发布物。清理日志或证据保留错误分类和脱敏的可观测字段。

节点原始目的地址控制和 WireGuard 仍需隔离 Linux 集群的实测。生产交接须另行使用已经登记的目标、已验收制品及实际维护窗口。此仓初次检出与本地检查均没有部署副作用。
