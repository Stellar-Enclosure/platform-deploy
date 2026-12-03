# Phase4B-2 首次挂接与 socket peer 测量

这是 Phase4B-1.5 离线源码审计。Phase4B-2 确认后，先准备新 TLS 和 listener，由原生发布器使用真实 `PREPARED` 与逐 Pod `18129` ACK 挂接测试 Route，随后才能通过真实 Gateway 测量 `18128`。`BOOTSTRAP_DENY` 保持 `trustedPeerCidrs=[]` 和 `startupPeerCidrs=[]`。首次数据口拨测应收到应用 `403 TENANT_INGRESS_UNTRUSTED`，正向发布探测仍须按真实结果处理。此处未执行 B2，也未取得实测 peer。

## 原生顺序

1. 在批准的维护窗内准备新证书、固定 Route VAP/Binding、命名空间写入权限、五个 stable 接收器和专用 publisher 的私有控制面。按新鲜的 Gateway UID、resourceVersion、class 及完整七旧 listener 快照做 CAS，只追加 `tenant-entry-https`。核对指定 listener 的当前代条件及控制器数据面，客户端按批准的 CA 和 Host 校验证书链。本阶段只使用批准的双测试租户和新 Host，暂停共享 DNS 切换与常规业务放流。冻结 Route 中的静态和资产规则可转发到 `8080`（模板 137–146、636–644），已知 Host/SNI 且能到达 VIP 的来源可能访问这些资源。空的 `18128` 可信表继续拒绝五个动态接收器的请求。Route 许可和 VAP 无外部来源 ACL 前置检查。将静态资源可能可达纳入确认范围，DNS 状态和空可信表都不能证明整体 HTTP 隔离。

2. 按批准的双测试租户发布流程生成真实 `PREPARED` 快照。天枢的内部 `POST /internal/v1/tenant-ingress/route-publications:resolve` 从 PRIMARY 返回当前 head、attempt、状态、revision、fence、应用集合和快照。材料完整性会核对 canonical 内容、digest、身份、域名、revision 和应用集合。接收器通过各自已批准的私有 lease 路径加载快照。该路径允许 `PREPARED`。发布器处理启用目标时也要求快照处于 `PREPARED` 或 `SERVING`。确认其为本次真实 `PUBLISHING` head。

3. 原生发布器盘点选中 Service 的 Ready EndpointSlice 和 Pod，对实际 Pod IP 发起 `POST /internal/v1/tenant-ingress/preload-acks:resolve`，目标为 Pod 的私有 TLS `18129`。请求使用已配置的 control DNS 主机名、CA、SERVICE scope、nonce 和 Pod UID。发布器核对响应中的 nonce、接收器、Pod UID/进程 epoch、版本元组与鲜活期限。`18129` 的预加载校验读取接收 Pod 的本地快照。此阶段可在任何新 Route 挂接前完成。启动探针沿用稳定工作负载现有路径。

4. 对本次 head 取得首次 ACK 后，发布器在每次 Route 写入前重新读取 PRIMARY authority，并用同一 head、鲜活 ACK 和历史 drain 计算 `RoutePermitBO`。只有同时满足 ACK 与 drain 时才允许 attach，且这个许可也保护首次无父 CREATE。如果本次 head 确实没有被其撤销的旧 revision，前置 drain 条件自然满足。存在历史时，等待既有的进程单调计时和 PRIMARY `drainNotBefore` 双判定。发布器以专用 SA 执行无父 CREATE、GET、重新取许可、UID/resourceVersion/管理标记/版本 CAS attach。固定 VAP 约束 SA、两个测试租户的 Route 位置与域名模式、父节点和冻结规则。启用目标只挂本次 authority 允许的完整 profile，由原生 publisher 生成。准备条件未达时保留原生等待状态，禁止手工构造 Route、ACK、lease、fence 或手改状态。

5. 核对两个租户的原生 Route 都指向 `stellar-web-test/stellar-test-gw` 的 `tenant-entry-https`，以及该 Gateway 父节点当前 generation 的 `Accepted=True` 和 `ResolvedRefs=True`。收敛之后，发布器才调用数据口 `probe(head)`。正向 config、OIDC discovery、JWKS 要求 `200`，任何 `403` 进入 `TENANT_INGRESS_PROBE_INVALID`。自动探测会校验域名实际解析集合和返回证据，可能在 DNS 校验或首个错误处提前结束。批准来源应与此同时通过固定 VIP、正常证书校验和匹配的 SNI/Host 单独向每个接收器发起只读请求。预期的应用拒绝可作为 peer 采集时点。

6. 每个接收器的证据要将同一次受控 Gateway 请求关联到接收 Pod UID/节点、该 Pod 网络空间内的真实 TCP 目标端口 `18128` 和 socket peer、Tomcat connector worker 及状态。短时 Tomcat 格式限 `%{peer}a %I %s`。必要时用经批准的最小 TCP 元数据观察，避免采集请求内容。先确认 `403` 来自接收应用。Gateway 拒绝、`503`、超时、转发头和 Cilium/Hubble 身份都不足以证明该应用 socket peer。逐 Pod 的 `18129` 私有控制路径须按真实连接另行关联，专用 publisher CNP 身份边界继续有效。两种渲染模式都保持 `startupPeerCidrs=[]`，旧 startup probe 继续使用稳定入口。记录每个可能转发的 Gateway 工作负载和实际接收网络范围的覆盖。滚动替换或 Gateway failover 改变路径时复测，无法覆盖的路径保持待确认。只用可证明的最窄实测 CIDR 渲染 `MEASURED`，并验证逐端口反例。不得用 Node/Pod 网段推断补齐。若 Cilium 无法以该范围与真实 Gateway 端点身份配对，继续保持拒绝并复核策略。

## 五接收器的只读拨测入口

以下均匹配冻结模板。应用域或 auth 域取已有测试租户的实际批准值。确认对应应用确已在该目标中启用，避免命中固定 reject backend。请求不携带用户凭据，也不手填 Gateway 注入的保留头。模板路径为 `platform-deploy/docs/egon/spec/2026-12-02-tenant-ingress-phase0/httproute.template.yaml`。

| 接收器 | 测试域 | GET 路径 | 模板定位 |
| --- | --- | --- | --- |
| 天枢 | 应用域 | `/portal/config.js` | 107–122 |
| 剑身 | 应用域 | `/portal/api/v1/portal/applications` | 187–195 |
| 瑶光 | 应用域 | `/portal/api/v1/portal/files/avatar` | 205–213 |
| 玉衡 | 启用 yuheng 应用的应用域 | `/yuheng/api` | 432–440 |
| 守柄 | auth 域 | `/.well-known/openid-configuration` | 619–629 |

## 预期失败与原生重试

发布器在 probe 后重新读取 endpoints、Route、authority 和逐 Pod ACK，核对进程连续性和鲜活期，才通过原生 `POST /internal/v1/tenant-ingress/route-publications:report` 报告 `FINALIZE`。如果证据不足、状态中途改变或提交暂未完成，继续观察 PRIMARY，任务可能仍为 `PUBLISHING`。如天枢收到有效的失败 `FINALIZE`，任务和 desired head 进入 `FAILED`，只有全目标成功才把快照推进为 `SERVING`。因此预期的 bootstrap 拒绝可能得到真实的 `FAILED`。不得写入或模拟状态，也不得把出现的应用 `403` 计作发布通过。失败报告会留下已挂接的 Route。继续记录静态资源可能可达的窗口，并保持动态接收器拒绝，直到批准的 `MEASURED` 变更执行。

应用最窄实测 `MEASURED` 并完成同窗 preflight 和 rollout 核验后，确认 publisher 运行环境对新测试域的 DNS 解析与批准地址集合完全一致，再按 PRIMARY 实读结果继续。若仍是同一 `PUBLISHING` head，由原生发布器继续对账。若同一当前 task/head 都已为 `FAILED`，由具备通用 `PUBLISH` 和 `TENANT_INGRESS_PUBLISH` 的授权 control owner 调用 `POST /api/v1/tianshu/publish-tasks/{changeId}/retry`，传原 `changeId`。事务锁定当前 task/head，校验版本和 attempt，保留同一 changeId、revision、fence 和 desired digest，令 attempt 加一，将 task/head 恢复为 `PUBLISHING` 并重新入队。之后由发布器重新核验 Route、逐 Pod ACK、lease、正向与负向 probe，直至 PRIMARY 记录 `SUCCESS`，快照按协议进入 `SERVING`。确定当前版本总是唯一重试对象。遇到 head 已变或原生 retry 冲突，停止并重新读取。

若首次没有有效应用 peer 证据、静态路径响应超出约定范围、Route 条件不收敛或控制面无法取得真实 ACK，停止推进并维持动态接收器的拒绝。中止需要拆除 Route 时，执行批准的原生撤销、撤挂和 drain 恢复流程。缩容 publisher 不会撤下既有 Route。七个既有入口及旧工作负载入口行为遵守本轮已批准边界。

## 源码定位

相对各仓库根路径。以下版本用于本次静态复核。

| 仓库及 revision | Java 源码目录 |
| --- | --- |
| `yuheng-service@433e38b19b8b` | `stellar-enclosure-yuheng-admin/src/main/java/top/egon/cola/component/yuheng/admin`，下称玉衡目录 |
| `tianshu-service@8f53b229b4db` | `stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin`，下称天枢目录 |
| `tianquan-shoubing-service@feb2f872f58d` | `stellar-enclosure-tianquan-shoubing-starter/src/main/java/top/egon/cola/platform/tianquan/shoubing/starter/ingress`，下称 starter 目录 |
| `platform-deploy@4a85b7644844` | `candidates/pve-test/tenant-ingress-phase4b`，下称 Route 准入目录 |

| 机制 | 路径与行号 |
| --- | --- |
| PRIMARY authority 读当前 head、快照和 owner step 校验 | 天枢 `controller/config/DdcTenantIngressRoutePublicationController.java:46–72`、`service/ingress/DdcTenantIngressRoutePublicationService.java:78–89,274–288,304–328` |
| READY 生成 `PREPARED`、私有 lease 解析 | 天枢 `service/ingress/DdcTenantIngressProvisioningService.java:99,146,193`、`controller/config/DdcTenantIngressLeaseController.java:47–61`、`service/config/DdcTenantIngressLeaseService.java:133` |
| 拒绝未准备的快照，从真实 authority 生成 release | 玉衡 `tenantingress/service/TenantIngressReconciler.java:100–113,233–242,295–305,312–333`、`tenantingress/service/TenantIngressAuthorityClient.java:66–75,107–117` |
| Ready EndpointSlice 和 Pod，`18129` 的直接 Pod 拨号、TLS、token 与 ACK | 玉衡 `tenantingress/service/TenantIngressReconciler.java:115–126,434–446`、`tenantingress/service/TenantIngressReplicaAckService.java:55–57,114–156,182–214`、starter `TenantIngressPreloadControlEndpoint.java:110–132,151–182` |
| fresh authority 与 drain permit | 玉衡 `tenantingress/service/TenantIngressReconciler.java:128–150,277–284,302–310`、天枢 `service/ingress/DdcTenantIngressRoutePublicationService.java:291–295` |
| 根据许可无父 CREATE、GET、重新许可、CAS attach 和读回 | 玉衡 `tenantingress/service/TenantIngressKubernetesService.java:59–77,94–109,140–151,256–267`、`exposure/service/GatewayKubernetesClient.java:186–225` |
| SA、固定父节点、路由模板 CEL | Route 准入 `admission.template.yaml:15–81`、`render.py:412–421,506` |
| 模式检查要求实测引用并保持启动 peer 列表为空 | platform-deploy `candidates/pve-test/tenant-ingress-phase4b15/render.py:104–118` |
| 空可信 peer 在业务处理之前返回应用 403 | starter `TenantIngressContextFilter.java:47–79`、`TenantIngressPeerPolicy.java:9–19`、`TenantIngressErrorEnum.java:5` |
| attach 后 probe，校验 DNS 和确切 HTTP 状态 | 玉衡 `tenantingress/service/TenantIngressReconciler.java:147–197`、`tenantingress/service/TenantIngressProbeService.java:152–169,188–193,196–227` |
| 真实 FINALIZE 决定 FAILED/SUCCESS/SERVING | 天枢 `service/ingress/DdcTenantIngressRoutePublicationService.java:145–185`、`service/ingress/DdcTenantIngressGateEvidenceValidator.java:59–68` |
| FAILED 需要显式 retry，权限及原 changeId 校验 | 玉衡 `tenantingress/service/TenantIngressReconciler.java:100–103`、天枢 `controller/config/DdcPublishTaskController.java:33,97–105`、`service/publish/DdcPublishService.java:195`、`service/ingress/DdcTenantIngressPublicationService.java:196–209,331–355` |
