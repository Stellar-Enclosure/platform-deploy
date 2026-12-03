# 租户入口 Phase 4B 执行候选

> 当前交付入口已更新为 [Phase 4B-1.5 stable 复用](../tenant-ingress-phase4b15/README.md) 与 [本轮停步/确认单](../../../evidence/pve-test/2026-12-03-tenant-ingress-phase4b15/README.md)。本目录保留原独立并行后端候选作为历史与纯函数依赖；当前B2不得直接部署其 `20` 并行后端清单。五个后端使用升级后的stable，按1.5确认单及保护输入执行。

用户已批准 Phase 4A，并放行 Phase 4B-1 只读采集、内部源码推送、正式制品封存和 Server Dry-Run（选择 A）。数据库写入/迁移、集群正式 apply/patch/scale、Namespace/候选 Pod 创建、Gateway/DNS 改动和切流仍须单独的 Phase 4B-2 放行。本文正式执行命令只用于后者，不能在 B1 执行。[B1 执行计划](../../../docs/egon/plans/2026-12-03-00-09-tenant-ingress-phase4b1.md) · [租户入口契约](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase0/contract.md) · [Phase 4A 实施协议](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase4a/contract.md) · [备份、迁移和依赖前置手册](../../../evidence/pve-test/2026-12-02-tenant-ingress-phase3/phase4-prerequisites.md)

## 1. 用户确认表

在受保护执行单填写实际值和回执，逐项签收。Git 保留 [空参数模板](parameters.template.json) 和脱敏证据。候选参数只记录工作负载所引用的 Secret 名称，真实证书、令牌、数据库连接及管理员身份材料按现有受保护入口录入。

| 必须确认 | 所需值或可验凭据 | 执行单责任人 |
| --- | --- | --- |
| 集群、变更窗和停止权 | 实际 kube context、凭据引用、发布/维护窗起止、阶段放行单及操作、复核、恢复负责人 | 环境负责人 |
| Gateway、DNS 和网络 | `stellar-web-test/stellar-test-gw` UID、class `cnpl-internal`、七个旧 HTTPS listener、允许合并的单 listener、批准 IPv4/IPv6 地址和私有区变更编号；野卡 TLS Secret、CA 和四个应用/Auth 实际主机证书覆盖 | Gateway 与 DNS 负责人 |
| 后端来源和 Pod 控制 | 五个 receiver 在实际 Cilium 路径看到的 18128 peer CIDR，18129 kubelet 实测来源 CIDR、逐 receiver 固定 TLS SAN/Secret/CA、publisher ServiceAccount 出站允许路径和授权临时 kube token audience | 集群网络与身份负责人 |
| 权威和 SERVICE | 天枢内部 TLS Secret、专用 CA、现有控制 owner 映射；固定 authority read/report caller 和每 receiver ACK/probe caller 的 issuer/client/app/source/env/context/audience；确认每组 registration、audience、credential version floor 和受限投影；核验守柄 stable 签发 Service TCP 18120 的双向允许及拒绝证据；存续旧 SERVICE issuer/客户端的验证清单 | 天枢及守柄负责人 |
| 数据库 | 守柄、剑身、天枢及各自 Outbox 的正式 PRIMARY、库名/OID/owner/历史前缀、现行与候选拓扑指纹、迁移/runtime 角色、备份位置和新备份读回/恢复回执、LSN、RPO/RTO | 数据库及应用负责人 |
| 对象存储 | storage02 已有 443 网络边界对应的实际端点固定 IP、S3 CA/SAN、bucket/对象版本、备份读回和恢复资料，取回及跨租户隔离凭证 | 瑶光与对象存储负责人 |
| 制品及容量 | 最终全 SHA、批准依赖版本/摘要、5 个后端和 4 个静态镜像 digest、前端旧实现制品、manifest/catalog 授权摘要，服务候选配额、节点余量和预留 DB/Redis/Outbox 连接数 | 发布和容量负责人 |
| 两个真实租户 | `test1`、`test2` 对应两个不同的 ACTIVE 初始主体和两个不同实际 identityTenantId；分别确认 OAuth/目录元组、目标应用 RESOURCE/AUD、回调、权限 revision/普通角色和测试员 | 业务、身份及权限负责人 |

## 2. 隔离渲染和输出

在 `platform-deploy` 仓根使用既有离线依赖。先确认 Phase 1 的静态候选 renderer 和模板可从同一套已核准的路径取得。输入文件必须是工作区外的 owner-only 普通文件。工具只执行固定三处本地 `kubectl kustomize`，生成新的 mode 0700 目录和 mode 0600 文件。省略 Gateway readback 仍可生成审查工件。实际合并须在已放行环境重新读回后生成 JSON Patch。

```sh
umask 077
UV_CACHE_DIR=/tmp/stellar-phase0-uv-cache uv run --offline --with pyyaml==6.0.4 --with jsonschema==4.26.0 \
  python candidates/pve-test/tenant-ingress-phase4b/test_render.py

UV_CACHE_DIR=/tmp/stellar-phase0-uv-cache uv run --offline --with pyyaml==6.0.4 --with jsonschema==4.26.0 \
  python candidates/pve-test/tenant-ingress-phase4b/render.py \
  --parameters "$TENANT_ENTRY_PARAMETERS" --output-dir "$TENANT_ENTRY_OUTPUT" \
  --gateway-baseline "$TENANT_ENTRY_GATEWAY_READBACK"
```

| 输出 | 执行用途 |
| --- | --- |
| `00-route-namespace.yaml` | 独立 test namespace，继承实测 restricted/v1.35 和 Stage13 business-workload 安全标签；B2 由 owner 确认和创建 |
| `10-access-and-policy.yaml` | 专用 SA、4 个 namespace 读权限、专用 namespace 写 Route、4 组固定服务 grant、Cilium 和 ValidatingAdmissionPolicy |
| `20-backend-candidates.yaml` | 5 个独立 Deployment 和 18128 Service；天枢加私有 HTTPS 权威 Service 和 sidecar配置 |
| `30-static-candidates.yaml` | 4 个固定路径前端 Deployment 和 8080 Service |
| `40-gateway-listener-fragment.yaml` | 供网关负责人核对证书、namespace selector 和 listener 值 |
| `40-gateway-listener.patch.json` | 指定 Gateway 的 UID、resourceVersion、class、所有现有 listener 测试成功后追加单项，相同 listener 已存在时只有测试 |
| `50-publisher-candidate.yaml` | 默认 0 副本独立玉衡发布器 |
| `60-two-tenant-desired.yaml` | 含真实初始管理员 subject 的私有天枢管理文档；由已授权的现有天枢流程提交 |

先对三个 wave 渲染的 stable 镜像、网络、探针和依赖逐项复核。候选复用已证明的旧服务运行输入，独立 `release=tenant-entry` 与 `stellar.io/entry-variant=tenant-ingress` 让旧 Service 维持现有 endpoints。评估另 5 个后端、4 个前端及发布器占用的 requests、节点约束、PDB/HPA覆盖和池余量。评审候选是否继承旧 worker/job 的执行能力，确认已有去重约束或经批准禁用候选中的额外生产者后再启动。

### 受保护运行输入

- 每个 receiver 的 `runtimeSecret` 含 `application.yml`，由候选额外加载，现有配置路径和 readiness/liveness 继续生效。补齐实际 authoritative feed 或天枢本地 PRIMARY 源、默认关闭的配置接入项、`egon.cola.platform.tianquan.shoubing.tenant-ingress.control.publisher.{context,issuer,app-id,client-id,source-biz-code,source-app-code,environment,control-tenant-id}`。TENANT 要求真实 control tenant，PLATFORM 按绑定省略。receiver TLS Secret 使用 `tls.crt/tls.key`，生成 `tenant-entry-control` PEM bundle。Pod UID 由 Downward API 注入。启动探针仅确认首次 fresh 批，ACK 必须通过严格 CA/SAN、精确固定身份和真实 Pod 直连，在每个 receiver 的现有 resource URI 核对 `service:tenant-ingress:ack`。天枢 config 与守柄 Discovery/JWKS 另外使用 `service:tenant-ingress:probe`。
- 天枢候选 `tianshuPersistenceConfigMap` 使用与迁移目标一致的持久化配置。权威 `tlsSecret` 使用 `tls.crt/tls.key`，SAN 覆盖 `tianshu-tenant-route-authority.stellar-platform-test.svc.cluster.local`。Sidecar 只接受两条精确无查询 POST 并转发同 Pod 的 18080。天枢校验沿用固定控制 owner 和 `egon.cola.component.tianshu.tenant-ingress.publisher-callers.<client-id>`，核对 `issuer、resource-uri、app-id、source-biz-code、source-app-code、apps`。apps 为 portal、tianquan-jianshen、yuheng、tianshu、tianquan-shoubing。两动作分别授予 `service:tenant-ingress:route-read`、`service:tenant-ingress:route-report`。
- 玉衡独立发布器从 `/etc/stellar/tenant-entry-publisher.yml` 导入 `runtimeSecret` 的 `/etc/stellar/tenant-publisher/application.yml`。在 `yuheng.admin.tenant-ingress-publisher` 补齐 `authority.{ssl-bundle,registration-id,app-id,issuer,audience,context,control-tenant-id}`、每个大写 receiver 的同组字段和 `probe.ssl-bundle`。这套发布器的 authority 和五个 receiver 均使用 `TENANT` 及同一受保护控制租户的 canonical `/tenants/<id>` SERVICE issuer。CA Secret 只读挂在 `/etc/stellar/tenant-trust`，各 `spring.ssl.bundle.pem.<name>.truststore.certificate` 指向对应 `file:/etc/stellar/tenant-trust/<key>`。
- 发布器 OAuth 配置在 `egon.cola.platform.tianquan.shoubing` 下。设置 `enabled=true` 及 `service-client.{app-id,registration-id}`，核对 `service-client.credential-versions` 的最低版本，按需填写 `tenant-registration-ids` 和 `renewal-skew`。`app-id` 与上述各 endpoint 一致。`trusted-issuers.<key>` 包含实际 `issuer、jwks-uri、realm-key、realm-type、tenant-id、status、trust-version`，使用对应的 ACTIVE TENANT issuer 及同源 JWKS。`authority.timeout` 可用默认 2 秒。由现有守柄 producer 产出 Secret 的 `service-credentials.json`，核对受保护原件权限 0600、SHA-256 和 registration/version floor。运行时经固定 `projection.service-credentials-file` 读取只读投影 `/etc/stellar/tenant-service-credentials/service-credentials.json`。
- 每组不同的 registration 和 audience 都需要独立匹配的 `egon.cola.platform.tianquan.shoubing.transport.bindings.<id>`。核对 `version、canonical-issuer、canonical-endpoint、resource、registration-id、operation、method、path、namespace、service、port、transport`。其中 `resource` 为目标 audience，`canonical-endpoint` 和 `path` 精确匹配投影的 canonical `/tenants/<id>/oauth2/token`，固定 `TOKEN/POST/HTTP` 与 `stellar-permission-test/tianquan-shoubing-token:18120`。Cilium 仅增加专用 namespace/app/ServiceAccount 到 stable token 端口的双向许可。用受控 publisher 进程验证各 scope 实际换票，并验证其他 ServiceAccount 或 namespace 无法借用新增许可，publisher 无法通过此许可访问守柄其他端口。
- Kubernetes API 使用 `/etc/stellar/tenant-kube/token` 的短期 SA token 以及 `/etc/stellar/tenant-kube/ca.crt`，实际 origin、audience、端口和可达性需核对。专用 SA 可获取 10 个固定 Service，读取其 namespace 的 EndpointSlice 清单和三个后端 namespace 的 Pod 单项。Gateway、Secret、Pod list、ClusterRole 和 Route status 的权限沿用各既有 owner 的边界。
- 网关到 18128 和 Kubelet/发布器到 18129 分别核对 Cilium 身份及实际 socket peer。节点源 CIDR 的具体匹配取决于当前 Cilium 模式，须取得实际允许与拒绝读回再继续，Kubelet HTTPS startup 成功只能证明受限路径与启动状态。Publisher 直连每个 EndpointSlice Pod IP 时使用配置的固定 Host/SNI 并严格校验证书。除 Kubernetes API 的自身规则外，publisher 443 出站限定为批准的 Gateway 地址。瑶光候选沿用原 storage02:443 网络边界，参数中的 S3 端点清单供环境验证和执行回执核对。

## 3. 获批后的执行顺序与停步条件

1. **冻结旧基线和环境身份。** 使用保护文件内的 `expectedContext` 对比 `kubectl config current-context`。所有环境命令显式带 `--context "$TENANT_ENTRY_CONTEXT"`。记录 Argo/Gateway owner 来源、七个旧 listener/route、旧 Pod UID/ReplicaSet、旧 DNS/TLS/登录/换票、候选同名对象的 owner 及服务端状态。确认持续交付对现有 Gateway 的协调方式，确保它保留批准的 listener，不从未修改的声明意外回收。获得数据库、权限和 S3 维护人签收后才开始变更。
2. **封存制品和可恢复检查点。** 沿 Phase 3 手册的依赖图引导，先固定 Parent/BOM 和 Starter，再封存实际消费新协议的五个后端和玉衡独立子命令对应的镜像、四个静态制品。Web 基线按 Phase 2 的共享包 0.1.11 和 React SDK 0.1.5，以及四个已审固定 base 路径。记录实际 Maven 解析的摘要、各 jar/镜像、权限产物和依赖回执。在已批准维护窗停写、收敛 producer/Outbox 与队列检查点，依次创建并实际读回新备份，完成独立恢复后再按保留策略处理旧备份。任何固定制品或恢复回执缺失即停止。
3. **迁移 owner 并验证旧兼容。** 对照 Phase 3 手册按守柄 → 剑身 → 天枢。先按真实 manifest 前缀和 fresh-baseline 对应关系选择路径，禁止只数物理历史行。B1 实测天枢是 manifest 12 前缀对应的 fresh baseline 后 9 行，且没有 ingress 表，必须先用 `upgrade-tenant-ingress` 升到 Phase 2 的 13 前缀，再用 `upgrade-tenant-ingress-management` 到 14 前缀；两者需匹配各自唯一前任指纹。已经核对为 13 前缀时只执行后者。已有正确的 14 前缀直接用 `initialize` 追加；已有完整 15 前缀用 `validate`。第 15 项为 `V20261202_003__tianshu_tenant_ingress_route_publication.sql`，SHA-256 `89ba7a4b183c7fd3d1c8230a73db1a3f2866eaae9a27be8a8d9fd67803a45188`。仅在准确目标和脚本/顺序/指纹读回与演练一致后运行 `initialize`。各 SQL/Outbox 操作可分别提交，遇超时或未知提交时保留停写与 dispatch 限制，使用各 PRIMARY 的持久历史和物理结构核验决定是否原参数接续。待兼容同一拓扑的守柄、剑身和天枢 Admin 及已有天枢独立 config publisher 先启动，现有入口仍走旧 Service/路由，业务写在旧入口和 Outbox 验证后按维护决策恢复。
4. **应用控制面和并行候选。** 首次 server dry-run 时分开确认 Namespace 与其依赖。受管理 owner 先落实 `00` 与受保护 Secrets，再 dry-run `10/20/30/50`。应用准入后检查 VAP `status.typeChecking.expressionWarnings` 为空并达到有效版本。用正式专用 SA 验证冻结模板的无父 CREATE、绑定父的 UPDATE、DELETE 及劣化对象拒绝；另外验证普通调用方、未授权 namespace 和错误 backend/port 拒绝。检查 policy 权限全覆盖和拒绝结果后应用 `20/30/50`。保持 publishers 零副本，逐个 Deployment 核对 rollout status、真实 sockets、Pod UID/重启次数、旧 Service 的 EndpointSlice 完全隔离、候选 readiness、旧健康与容量信号。静态候选挂错根路径或 18129 startup 缺首次批次，先修制品/输入。
5. **只合并批准的 listener 和 DNS。** Gateway owner 重新读回 Gateway JSON 到 owner-only 文件并生成到新的输出目录，核对 class/UID/RV、全部旧 listener 和批准证书。只提交 `--type=json` 的 `40-gateway-listener.patch.json`，先 server dry-run 再执行正式 patch。补丁 CAS 拒绝后重新读回并复核变更，禁止改用覆盖或强制冲突。复查网关 `Accepted/Programmed`、每 listener 状态、七条旧精确路由和证书。按私有区批准变更使四个测试主机解析到核准地址；再由发布器 Pod 确认同一 DNS、无代理/SNI 降级和真实证书。
6. **放开独立发布器，再提交受控文档。** 扩容前读回真实 authority 的当前 head、预期受管 Route、RBAC、TLS 和空/现有队列，避免启动后处理未审的目标。先只扩一个副本，确认无 DB/Redis 依赖、能读取有界权威响应、Pod 逐副本枚举与专用 token、Kubernetes 写入的未提交状态均可观察。从天枢已登记正式控制 scope `xingyuan/platform-tenant-ingress/test/tenant-ingress/application.yml/YAML` 使用现有预览、保存和发布，保存 `changeId/R/attempt/fence`。已有 desired 从完整锁定 head 派生本次输入，保留所有既有项及身份绑定，不能覆盖使用仅适合首次两租户试验的 `60`。逐一核对创建/已存在的两个不同 ACTIVE identityTenantId、受限 OAuth/权限 catalog，等待所有需要 Route/endpoint/ACK/真实探测，与相同 R/digest 的 FINALIZE 为 SUCCESS 后才开展用户级验证。
7. **运行双租户 T01–T09。** 验收期间持续观察 Gateway generation、候选所有副本的重启/租约/迟到响应、权限/Outbox 重放、S3 TLS 和 tenant 隔离错误。保留脱敏实际状态、证书/本文摘要、run ID 与关联日志。失败停在当前步骤，先辨明已提交副作用再重试。远端 CI、注册或文件可用仅表示完成各自步骤。

以下命令只在获批后的对应步骤执行。三条天枢命令按现有历史选择上文给定顺序；旧窗口的 `runtime` 和 `migrate` 权限仍独立。

```sh
TENANT_ENTRY_CONTEXT="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["expectedContext"])' "$TENANT_ENTRY_PARAMETERS")"
TENANT_ENTRY_NAMESPACE="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["gateway"]["routeNamespace"])' "$TENANT_ENTRY_PARAMETERS")"
test "$(kubectl config current-context)" = "$TENANT_ENTRY_CONTEXT" || exit 1

tianshu_migrate() {
  java -Dloader.main=top.egon.cola.component.tianshu.admin.migration.DdcPersistenceMigrationCli \
    -cp "$TIANSHU_JAR" org.springframework.boot.loader.launch.PropertiesLauncher \
    "$1" --target-config "$TIANSHU_TARGET_YAML"
}
# 按真实历史选择，不能无条件执行下面整组。
# manifest 12 / fresh baseline 后 9 行且匹配唯一前任时，先补 Phase 2：
tianshu_migrate upgrade-tenant-ingress
# 已达到且精确匹配 manifest 13 前缀时：
tianshu_migrate upgrade-tenant-ingress-management
tianshu_migrate initialize
tianshu_migrate validate

kubectl --context "$TENANT_ENTRY_CONTEXT" -n stellar-web-test get gateway stellar-test-gw -o json \
  > "$TENANT_ENTRY_GATEWAY_READBACK"

kubectl --context "$TENANT_ENTRY_CONTEXT" -n stellar-web-test patch gateway stellar-test-gw \
  --type=json --patch-file "$TENANT_ENTRY_OUTPUT/40-gateway-listener.patch.json" --dry-run=server
kubectl --context "$TENANT_ENTRY_CONTEXT" -n stellar-web-test patch gateway stellar-test-gw \
  --type=json --patch-file "$TENANT_ENTRY_OUTPUT/40-gateway-listener.patch.json"

kubectl --context "$TENANT_ENTRY_CONTEXT" -n "$TENANT_ENTRY_NAMESPACE" scale \
  deployment/yuheng-tenant-ingress-publisher --replicas=1
kubectl --context "$TENANT_ENTRY_CONTEXT" -n "$TENANT_ENTRY_NAMESPACE" rollout status \
  deployment/yuheng-tenant-ingress-publisher --timeout=120s
```

## 4. 验收记录

同一 run ID 记录两个租户的实际 identityTenantId、change/R/attempt/fence、所有候选 digest 与探测结果。身份值和凭据原件仅存放在受保护执行单。保存实际证据引用与负责人签收。

| 门槛 | 双租户及兼容性观察 |
| --- | --- |
| T01 路由准入 | 用实际 API server 验证 CA、准入、仅固定 Gateway parent、ReferenceGrant，逐 forward 规则检查三个覆盖头和固定 backend，七个旧精确 listener 和 Route 保持原值 |
| T02 Web 路径 | 验证根、`/protal`、无尾斜杠、四 base 路径的深链与静态 assets、四份同 R config.js、API forward、Wujie 子应用首次请求 200 |
| T03 同源隔离 | 双租户、多应用并发 PKCE、iframe 和 popup 不互删；验证 i18n 失效、退出私有缓存、迟写拒绝与同源 storage 矩阵 |
| T04 OAuth | 验证新旧登录、完整重定向/issuer/callback、真正 token 换取、Discovery/JWKS 与统一退出；旧 SERVICE 换票继续成功 |
| T05 网络和传输 | 从外部及集群普通 Pod 直接访问 18128 被拒，旧口伪造头/Host 被拒，网关覆盖恶意客户端头，重复/合并返回 400；不公开 authority、ACK 和 Actuator |
| T06 租户边界 | A/B Token 交叉、app、aud、issuer、未知和 disabled Host 均被拒，保留旧库映射证据；S3 头像以实际 TLS、读写和跨租户拒绝验证 |
| T07 ACK 和退化 | 每 Service 的全部就绪 Pod 用实际 UID/进程 UUID 返回正确 R、digest、fence。同版本字节一致；更换 Pod/容器后重取证，缺 R 与断控制面租约到期 503，断通知对账恢复，旧/迟到操作不回开 |
| T08 开通故障 | 漏旧项 409 无写、显式停用、新旧 fence、并发冲突、权限拒绝、create/adopt 幂等。注入一个 owner/Outbox/worker 故障，核对同一 changeId、步骤回执、重放和恢复 |
| T09 旧入口 | 旧七域名和旧回调、老 SERVICE JWT/换票继续；新 wildcard 不抢 exact；对比旧 Service EndpointSlice 和 ReplicaSet 的非计划变化 |

对天枢 PRIMARY 的 SUCCESS 与 publisher 的观测逐项配对。Forward Route 记录实际 UID/resourceVersion、generation/observedGeneration 和 Accepted/ResolvedRefs。静态 endpoint 观察 readiness，动态 endpoint 观察每实例 nonce、剩余租约及对应真实 Gateway DNS/TLS/config/OIDC/disabled 探测。记录回执落库时间、失败 reason、重试 attempt 和恢复时间。附实际候选资源占用、延迟、断 feed 时故障窗口及可见旧入口影响。

## 5. 失败、撤销和恢复

- Namespace、VAP、RBAC 或候选部分应用失败时保持发布器为 0，比较精确 owner/UID 与 apply 前记录。补齐依赖或移除本次新增的独有对象，再逐阶段重做正式及反例验证。Gateway CAS 失败时读回现存对象。保留旧路径，等待重新确认。
- 受理后的失败先观察实际 PRIMARY head、各 owner 回执、当前 Routes、全部 Pod/租约和外部调用检查点。修正输入后从天枢对当前失败 head 做既有 retry，attempt 递增并复用已完成 owner 结果。未知写只以真实读回判定。对已成功后退化版本，保留原历史并通过限定 OBSERVE 写入当前失败证据。
- 停用用户入口时由受保护天枢文档提交显式 `enabled:false` 或更高修订，保留其他目标和身份。发布器继续运行完成停续租、可观察的 PRIMARY 撤销事实、数据库及本进程各自 18 秒门槛、精确撤 Route、拒绝探测和报告。验证公网旧 R 已拒绝、Route 全部读回且历史确实退役后才缩零。控制面中断时观察 15 秒租约失效与真实拒绝，在发布器恢复后重新观察并等待完整排空；无确认不手工回拨 R/fence。
- 如需清理 listener，确认两个租户已按上项撤销、没有受管 Route 引用它、旧 exact 验证通过。由 Gateway owner 用最新 UID、resourceVersion、class、完整 listeners 和目标索引值作为 JSON Patch test，只移除该精确 listener。重新读回并核验七个旧 listener。再按变更记录处理私有 DNS 和候选新增对象，保持外部引用和 shared Secret 所有权。
- 数据库迁移后的应用回退优先保留匹配的新拓扑，关闭已停用新入口并用兼容候选前滚。必须恢复旧二进制时，从同停写点联合恢复三库、Outbox、业务与 S3 实际回执、拓扑配置和原制品。恢复后先验证 PRIMARY 历史/指纹、旧服务、任务幂等、外部回执和七个老入口，再放开写及 dispatch。数据库和外部服务有各自提交边界，仅凭某个 runner 超时不能断定其他目标状态。

本地交付证据覆盖合成渲染、锁定Gateway/Cilium结构、CAS重跑/冲突和空/不安全参数失败。B1已用九正式digest做真实API结构预检，54对象48接受、6因新NS缺失，Gateway CAS正反例通过；VAP异步类型检查/实际拒绝、Pod运行网络/TLS、数据库恢复迁移、容量、双租户T01–T09仍留B2。实际参数未填项继续被renderer拒绝。[B1停步报告](../../../evidence/pve-test/2026-12-03-tenant-ingress-phase4b1/README.md)列明资源/历史/额外AuthAssets依赖与精确维护门槛。
