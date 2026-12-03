# Phase 4B-1.5 stable 后端兼容与启动取证

本报告核对五个 B1 已封存后端的本地 Git 源码、Java 25 工具对 Tomcat 11.0.27 的字节码只读检查、Spring Boot 4.1.2 本地源码包、已封存回执、平台声明和同轮只读环境快照。五仓 HEAD 均匹配下列镜像回执，工作树无修改。本轮未构建应用、未运行 HTTP 探测、未读取凭据值、未修改 Git、集群或数据库。

| Stable Deployment | Namespace | 已封存源码 | 剑身 catalog scope / 当前声明的生产者版本 |
|---|---|---|---|
| tianshu-admin-stable | stellar-platform-test | `8f53b229b4dbb3412740bd82ae84369025bd384b` | 81000001 / tianshu-java 4 |
| tianquan-shoubing-stable | stellar-permission-test | `feb2f872f58d8091aec39ba56dab70830c711473` | 81000002 / tianquan-shoubing-java 8 |
| tianquan-jianshen | stellar-permission-test | `9004ac764a659a0ed7d02bf71ae118cfe495fe51` | 81000003 / tianquan-jianshen-java 8 |
| yuheng-admin | stellar-platform-test | `433e38b19b8b56059c44f6ca6c11506ca0b15050` | 81000004 / yuheng-admin-java 2 |
| yaoguang-stable | stellar-apps-test | `b825b6e0a4aa68a629df35d320cf46c6961ee58d` | 81000005 / yaoguang-java 7 |

完整镜像、最终 JAR、FULL manifest 与构建身份在 B1 protected `backend-release-for-git.json`，本轮核对的最终值见同目录 `backend-stable-artifact-bindings.json`。各 scope 的实际 cursor、成员和 READY 生产者版本在维护窗重新读取。表中版本来自 `platform-deploy/overlays/pve-test/wave-a/jianshen-runtime.yml:710–837`。

## 先启隔离连接器，再观察实际 peer

- `TenantIngressProperties:18–25` 将可信 CIDR 缺省设为空列表，无非空校验。`TenantIngressPeerPolicy:9–19` 对空列表返回拒绝，解析也拒绝 /0。`TenantIngressContextFilter:47–70` 在 tenant connector 上先核对实际 socket 和 peer，再执行头部、身份和租约路由。空列表下实际连接能进 Tomcat 并返回 403 `TENANT_INGRESS_UNTRUSTED`。旧 servlet connector 保留旧 Host 和普通请求路径，并拒绝新 Host、任一保留入口头、合成探测 grant、预加载控制路径及候选配置保留路径。
- 五个 stable 既有 startup/readiness/liveness 原样保留在 9090 或现有命名 management 端口。天枢 worker 现有 exec 探针继续使用。旧候选 renderer 把 startupProbe 换成 18129，会把旧服务可用性挂到首次新租约和新网络。禁用这项替换。`server.forward-headers-strategy=NONE` 必须显式生效，connector 会拒绝 RemoteIpValve。现配置里天枢、守柄、瑶光已有 NONE，剑身、玉衡需核实有效历史配置并回归真实旧 Host、协议感知、重定向及 SERVICE；玉衡保留旧 HTTPS edge 和 8443。
- 观察态在最高优先级 `SPRING_APPLICATION_JSON` 保留既有配置并加入 `trusted-peer-cidrs: []`。Spring Boot 的 `SpringApplicationJsonEnvironmentPostProcessor.extract` 保留空聚合值，`IndexedElementsBinder` 首来源绑定整份集合后停止。普通最终发布参数仍须非空、规范、经观测复核。现 Phase 4B `render.py:94–96` 统一拒绝空列表，只有独立观察态可以按字段放宽。Cilium 渲染不生成空 `fromCIDR` 项。
- 每个 Service 只选择对应 stable 的实际 app label + `release: stable`，只指向 18128；现 Service 选择器和端口继续服务旧域。PVE 现共享 NetworkPolicy 允许受信任命名空间的 Pod 访问所有端口，18128 的 port-specific allow/deny 均继续匹配同一 stable，并显式拒绝普通 Pod 与非 ingress 内建身份。18129/18443 按精确 publisher Namespace、ServiceAccount 和 app 选择，保留其他 namespace Pod/world 的覆盖拒绝。Cilium 对已识别节点身份默认不以 `fromCIDR` 匹配，须按真实本机及远程节点身份面核验。[Cilium Layer 3 Policy](https://docs.cilium.io/en/stable/security/policy/layer3/)
- 仅在已审核的实际 Gateway/Envoy 观察路径发送无凭据、无业务副作用的探测，并保留四元组和响应。默认业务 Route 不启用，玉衡独立新 publisher 保持暂停。允许临时 Tomcat access log 短窗，配置见下。对照每个目标 Pod 的 socket/SYN capture 确认目的 18128，关联访问日志的真实 peer 和 403。`%{peer}a` 直接调用 `Request.getPeerAddr()`，`%I` 为 Coyote worker thread 名并辅佐识别独立 connector。`%{local}p` 调用 `Request.getServerPort()`，会受 Host 处理影响，不能当作实际 socket local port。日志无路径、头、Token 或请求体。策略拒断则检查网络拒绝证据，不扩大允许范围。没有已批准且同实际 Gateway placement 的路径时保留关闭态，不能用普通 Pod 直连或 port-forward 代替真实 Gateway peer。
- 18129 由独立 JDK `HttpsServer` 提供。用 `status.podIP` 绑定 Pod IP，`metadata.uid` 用作 `instance-id`，进程启动 epoch 由 poller 追加。用既有受信任观察侧在目标容器 netns 对准 18129 连接执行 `ss -Hnt state established '( sport = :18129 )'`，或窄时窗只采目的端口的 SYN/flow 元数据，关联真实受约束 client。对真实 kubelet peer 取证时须有维护窗批准的实际 probe 路径和源/Pod 日程，如另一个与旧 Service 隔离的临时 Pod 的 kubelet HTTPS probe，且可审计到实际源。普通 `curl` 只能证明执行该调用的精确来源。HTTPS kubelet probe 跳过证书校验，私有 TLS/SAN 使用精确 SNI/Host 和 CA 独立回验。[Kubernetes Probes](https://kubernetes.io/docs/concepts/workloads/pods/probes/)
- 按各副本和节点覆盖范围将已测 peer 固定为 /32 或 /128；后续预定位置无法覆盖时停在无新业务流量。若 18129 继续不作为 kubelet 探针，保留默认不许节点进入控制端。若单独接纳实测 kubelet，先验证 Cilium 的有效节点判定、精确源和非授权路径拒绝。最终重启及全套探测均属于独立获批维护窗。

以下为观察态的运行配置形状，具体接收端、证书 SAN、绑定由保护参数和真实 Secret 提供。不能用这个片段覆盖原运行配置。

```yaml
server:
  forward-headers-strategy: NONE
  tomcat:
    accesslog:
      enabled: true
      directory: /tmp/tenant-peer-audit
      prefix: tenant-peer
      suffix: .log
      rotate: false
      buffered: false
      request-attributes-enabled: false
      pattern: '%{peer}a %I %s'
spring:
  ssl:
    bundle:
      pem:
        tenant-control:
          keystore:
            certificate: file:/etc/stellar/tenant-control-tls/tls.crt
            private-key: file:/etc/stellar/tenant-control-tls/tls.key
egon:
  cola:
    platform:
      tianquan:
        shoubing:
          tenant-ingress:
            enabled: true
            receiver: <TIANSHU|SHOUBING|JIANSHEN|YUHENG|YAOGUANG>
            trusted-peer-cidrs: []
            instance-id: ${TENANT_ENTRY_POD_UID}
            control:
              enabled: <after-required-binding-readback>
              bind-address: ${TENANT_ENTRY_POD_IP}
              host: <per-app-fixed-private-DNS-SAN>
              ssl-bundle: tenant-control
```

源认证和依赖要求如下。

- 启用 18129 必须具备固定 TLS bundle、有效 lease source、精确 `control.publisher` 的 context、issuer、app-id、client-id、source-biz-code、source-app-code、environment、control-tenant-id。接收资源为各应用既有 IdP resource。`TenantIngressPreloadControlEndpoint:110–168` 的 exact startup GET 只接受私有 Host 并以新鲜 FULL lease 返回 204，无有效 lease 时 503；ACK POST 另有 `service:tenant-ingress:ack` 和绑定身份校验。18129 应用本身没有 peer CIDR filter，隔离依附有效网络边界。无合法租约来源时先让四个非天枢只绑定 18128 并维持 18129 关闭。
- 天枢唯一启用开关也为 `egon.cola.platform.tianquan.shoubing.tenant-ingress.enabled`，共享开关会立即启用本地拓扑守卫和 PRIMARY 租约。必须先完成 12→15 持久化链、现 control owner 注册及 `egon.cola.component.tianshu.tenant-ingress.environment=test`。核读 `control-owner-identity-tenant-id`（源码缺省 `119667689788309504`），按经注册的精确 client ID 填 `callers`、`publisher-callers`，并绑定真实 issuer/resource-uri/app-id/source-biz-code/source-app-code。properties 要求 publisher apps 恰为 portal、tianquan-jianshen、yuheng、tianshu、tianquan-shoubing。基线资料 `DdcTenantIngressConfiguration:44–117`、`DdcTenantIngressProperties:23–101`。
- 其余四个通过各自受保护的 `feed-url/feed-registration-id/feed-credential-issuer/feed-control-tenant-id/feed-audience` 取租约。`HttpTenantIngressSnapshotLeaseSource:30–59` 要求精确旧 SERVICE issuer、TENANT context 和 `service:tenant-ingress:snapshot`。端点走 HTTPS，或源码唯一允许的现有 `http://tianshu-admin-http-stable.stellar-platform-test.svc.cluster.local:18080/internal/v1/tenant-ingress/snapshot-leases:resolve`，不引入新数据库连接配置。
- 仅 tianshu-admin-stable 加 18443 private authority TLS sidecar 和同 stable selector 的 authority Service。固定私有 SAN 为 `tianshu-tenant-route-authority.stellar-platform-test.svc.cluster.local`。Sidecar 只允许 exact POST `/internal/v1/tenant-ingress/route-publications:resolve` 与 `/internal/v1/tenant-ingress/route-publications:report`，代理回环 18080。精确私有 Host 要求应显式匹配 FQDN 或 `:18443` 形式，NGINX `default_server + server_name` 自身不限制 Host。独立发布者持严格 TLS 和短时 SERVICE scope，后端继续验 legacy 颁发者、源与授权。`render.py:232–280`。

## Persistence 与角色变更矩阵

- 守柄、剑身、天枢按先恢复件验证、再正式库同一停写点迁移执行。本轮升级不新增这三者 PG host、库、用户或数据源。守柄原 OAuth 引用仍有效，需升级 OAuth 和 Outbox route history；剑身原 IAM 拓扑不变，新增 index；天枢必须将两份 namespaced 运行 `tianshu-runtime-persistence` ConfigMap 同步至最终拓扑，保留 `stellar-platform-test` 和 `stellar-system-test` 两个生成器。
- tianshu-admin-stable、tianshu-config、tianshu-observer、tianshu-config-publisher 均核对至同一个新天枢镜像及匹配的持久历史。`DdcConfigWorkerApplicationConfiguration:173–176,249–252,354–355` 在两个 worker 模式均引入数据库就绪校验，不受 tenant ingress 开关影响。Config 角色保留独立 Service；observer/publisher 命令和 exec 探针保留。四角色无旧 worker 可混读完成升级的历史。现 `TIANSHU_ARTIFACT_DIGEST` 在 stable 和零副本 canary 用 JAR SHA，三个活跃其他角色使用 OCI digest 的 hex，保持各自语义。只在正式切换获批且两 owner 目标、短时 SERVICE 绑定就绪时启用 publisher 的 `egon.cola.component.tianshu.tenant-ingress.provisioning.enabled`。
- 瑶光 worker 运行同一 servlet JAR，旧 `STELLAR_PERMISSION_ARTIFACT_DIGEST` 也与同一生产者绑定。先暂停其工作，再用新镜像和真实 JAR SHA 复配，并保持 `release: worker`、原探针/worker 策略和 S3 访问，恢复前核对新规则。零副本 canary 关闭，不进入新 Service。瑶光与玉衡在本轮无受管 PG 拓扑变更；保持现有 persistence 成员、PG、S3/Redis 和运行身份。
- 玉衡原普通 `yuheng-publisher` 是已有 PG 驱动 worker，维护窗暂停后按原角色恢复。原普通 publisher 无授权 JAR SHA 配置，`YUHENG_PERSISTENCE_EXPECTED_SCHEMA_SHA256` 是既有数据库 schema 校验值。若经审核统一其 Admin 镜像，同原两处引用换镜像，保留该字段、现有 profile、PG 和发布策略。新 `tenant-entry-publisher` 复用新 Admin 镜像，走 `TenantIngressPublisherApplication` 独立非 Web CLI，只装配发布 client 和校验，无 PG/DataSource，正式前保持暂停。玉衡 MCP 及其他独立 Java 角色保持精确现有制品和 cohort。
- 推荐保留镜像 `sha256:` 与授权 JAR SHA 字段的区别。剑身、守柄、天枢 Admin 和瑶光所需 producer JAR SHA 使用 B1 release receipt 的 `jarSha256`，玉衡是 `wave-b/java.yaml:185` 的扁平 `SPRING_APPLICATION_JSON` runtime.artifact-digest。升级同 app 容器所用初始化副本镜像须逐一核对来源，角色自己的 init 模式和参数保持。

## Hooks 与维护窗顺序

只读快照显示共享和 A/B/C 的 Argo Application 均指向 dev，selfHeal 开启、prune=false，新源会重新协调。A 禁止推送会触发 live 部署或 hooks 的内容；批准 B2 后需冻结关联协调器、HPA、有明确停流控制和锁，再推进 hook-free 目标。不可假设删除源引用会删除既有 Job 或停止已运行的 Job。由获批窗口核实每个 Job 的 UID 与状态。`platform-deploy/overlays/pve-test/argocd/stellar-test.yaml:85–180`。

| Wave | 当前 hook 与实际操作 | 最小处置 |
|---|---|---|
| A | `tianshu-migrate.yaml` 原镜像 `initialize --target-config /etc/stellar/migration/tianshu-persistence.yaml` 写天枢 managed DDL 和 Outbox。 `permission-migrations.yaml` 原守柄 `migrate-only --connection-file …` 运行 Flyway、OAuth 和 Outbox，缺 `--upgrade-tenant-ingress-owner`。原剑身 `migrate-only` 运行 Flyway、IAM managed DDL、Outbox。第三个 `jianshen-iam-runtime-grants` 在 `jianshen_owner` 下执行 schema、表和五函数 GRANT。 | 仅移除活动两个 resource 引用及 hook-only `tianshu-migration-config`、`shoubing-migration-target` generator，保留历史文件和 runtime generators。 |
| B | `migration.yaml` 固定旧玉衡镜像 `migrate-only`，挂 `wave-b-migration-config`，managed DDL 与 Outbox。 | 撤出活动执行路径，保留历史文件和 runtime config。 |
| C | `migration.yaml` 混合旧 `yaoguang-migrate` 和 `tianji-migrate`，后者内含 process、agent 各自 `migrate-only`。旧 `yaoguang-runtime-grants.yaml` 在 `yaoguang_owner` 下检查 owner 后写 GRANT。 | 禁止全量同步重新执行这些写库 hook。可将历史天玑迁移保持单独受控入口，保留其现运行物。若选择按资源推进，复核实际机制不执行 hooks，并保持后续全量自动同步冻结，直至 hook-free 源可接管。 |

1. 记录实际旧制品、JAR/manifest、每 scope active cursor 和完整成员、历史/owner、HPA/EndpointSlice、锁、在途请求和 Outbox 序号。验证可共同恢复的停写点、WAL/LSN、对象与密钥版本，恢复件上重放全部迁移。暂停客户请求、新工单与有写副作用的 dispatch/重放，排空遗留在途操作。从所有相关 Service 后端移除旧进程并核对不存在旧 Pod、worker 或并行推进者。
2. 独立获批窗口运行同一 B1 密封镜像。守柄 `migrate-only --connection-file <owner-only> --upgrade-tenant-ingress-owner`，剑身 `migrate-only`，天枢按 `upgrade-tenant-ingress`、`upgrade-tenant-ingress-management`、`initialize`、`validate` 共四条，逐阶段使用真实保护拓扑 YAML 及同一目标。天枢最后的 `validate` 使用 Outbox initializer 的 `autoInitializeDdl=false` 和只读校验，适合独立验证 Job。`DdcPersistenceMigrationCli:281–303`、`OutboxManagedDdlInitializer:105–139`。原位替换旧守柄/剑身 Job 的镜像和参数无法实现只读。运行进程继续禁用自动 DDL。
3. 用确切 FULL manifest 走既有受控 `diff → sync → status`，采用已审查固定 SDK 工具，禁止用 `LOCAL_UNCOMMITTED` 锁执行在线 CLI。读取实际 producer/active revision，固定一个 operation UUID，只有审阅 delta、权限、现有 no-expansion 和冲突后才提交。授权身份按既有 B0/owner 窗口模式临时恢复现有精确 client/resource grant，SQL source ref 限本次真实源码 SHA。登记 READY 后读取不可变版本、manifest/policy digest。任何权限扩展须具体单独审阅，不用通用 expansion 放开。
4. 以一致的新镜像和真实 JAR 摘要启动，剑身 `catalog-runtime.bindings` 一起更新准确的 per-producer version、JAR、policy、manifest。既有 Jianshen bootstrap SERVICE 键在 `jianshen-runtime.yml:671–688`，含 plan/register/status/qualify/activate/descriptor；`PermissionExecutionGuard:137–157` 仍要求 verified SERVICE、scope、准确 catalog tenant，故可在 activate 前使用，无需改变业务授权。新旧 active artifact 不能同时满足普通 USER/SERVICE 的同一绑定检查，维护期保持客户端停流。
5. 实际核对执行中 OCI digest、JAR、FULL manifest、挂载的 policy、依赖和 readiness 后，对每个 scope 由现有受控部署身份调用 `POST /internal/v1/permission-catalogs/deployment-qualifications`。请求携带真实 pipeline/build/sourceRef/commit/deploymentId 和 artifact、manifest、policy digest；readiness 要求 componentsReady、dependenciesReady、policyLoaded 及同三 digest，checkedAt 在服务器 DB 时间过去 300 秒以内；服务器资格最多 900 秒且受 OAuth 过期约束。如果采用 GitLab adapter，还需真实独立成功部署 pipeline、保护的部署 job 官方证据及有效期不超过 600 秒的证明。B1 构建和被取消的 native pipeline 不能充当部署证明。已封存剑身 .gitlab-ci.yml 只包含 java-service 模板，未声明这组受控 job，锁为 LOCAL_UNCOMMITTED，targets 为空。若采用 GitLab adapter，外部 buildId 可被 Python adapter 原样比较，但执行前须建立同 producer 仓、同精确受保护分支提交的真实独立部署 job、成功 pipeline、归档证明和固定 SDK/targets。当前可走既有受控 operator 和服务端 API，保留真实外部 buildId。既有受控 operator 模式见 `platform-deploy/docs/operations/pve-test-page-loading-followup-release.md:40–62`。
6. 使用同 scope 的完整有效 producer/qualification 向量和实际 `expectedActiveRevision`、唯一 operation UUID 调用 `POST /api/v1/permission-catalogs/activations`。玉衡 `81000004` 现另一 Java 成员 `yuheng-mcp-java`，其制品及有效资格要保留；其他 frontend/multi-producer 成员以活动描述符为准。超时查原 UUID 和不可变记录，不靠新 UUID 强写。逐 scope 核对生效描述符、运行配置、JAR 和 Pod，等待旧策略缓存读回收敛后测试普通 USER、旧 OAuth/OIDC 与 SERVICE 正负例。确认新旧后端交集为空后，恢复旧 Service 请求和工作流，再走独立新入口放行。
7. 成功或中止都撤销短期来源、目录能力和临时发布凭据，验证原运行身份未改。后置失败仍保留流量冻结。恢复旧版本要先恢复兼容的三库历史/Outbox 检查点和精确运行配置，再以真实旧制品和完整资格向量完成受控 CAS，或评估获批的前滚。旧镜像不能直接搭配已变更的 schema 指纹。

旧请求、真实 socket peer、实际 TLS 和身份、DB DDL/audit、生产者资格与完整 active 集合、B2 reconcile 暂停及切流，均需在批准环境执行后取证。此报告只能支持配置方案、计划与后续验证，未形成运行验收。
