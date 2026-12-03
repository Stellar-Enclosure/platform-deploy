# 租户入口 Phase 4A 实施协议

| Field | Value |
| --- | --- |
| Document | tenant-ingress-phase4a-v1 |
| Status | Phase 4A delivery approved; implementation appendix retained as the accepted baseline |
| Created | 2026-12-02 11:25 America/Puerto_Rico |
| Primary Spec | [已批准入口契约 §2/4.2/6/7](../2026-12-02-tenant-ingress-phase0/contract.md) |
| Baseline | platform-deploy `56f3b51`；玉衡 `d1df615`；天枢 `81a26ab`；守柄 `9f5c928` |
| Authority | 用户已批准 Phase 3、升级及发布顺序，并明确授权 Phase 4A 源码、本机依赖和隔离验证。本文把该范围内原有 ACK、探测、回执和退役要求具体化；不表示用户已单独审阅本文各实现字段。 |
| Non-goals | 不访问 pve-test 数据库；不推送代码或后端包/镜像；不操作线上 Gateway/Cilium；不部署或切流。Phase 4B 另行放行。 |

## 1. 接入与固定边界

冻结 `tenant-ingress.schema.json`、`httproute.template.yaml`、公开 JS 和三头协议不变。Route 模板 SHA-256 是 `aefa460f8ca806bbb1ef307cea9d2563ea1587e9b8d5c055773a604739790cfb`。玉衡只渲染该 classpath 副本、固定服务和端口。每启用租户有 entry、portal、auth 和本次启用的三个子应用 Route，共3–6个稳定名称；全应用启用为6个，租户停用为0个。省略应用时同时移除其 root child-popup redirect、Portal popup forward 和应用 Route。身份租户与SERVICE客户端不因此删除。

Route namespace 默认 `stellar-tenant-entry-test`，可由受保护环境参数指定。模板的 Gateway、listener、Service/backendRef、Rewrite、三个强制 set 头保持批准值。不放宽普通 URL exposure compiler。专用 ServiceAccount、命名空间权限与准入的最终参数由4B清单约束。

受控标签为 `app.kubernetes.io/managed-by=yuheng-tenant-ingress`、`stellar.io/tenant-entry-environment`、`stellar.io/tenant-entry-binding`、`stellar.io/tenant-entry-identity`。注解为 `stellar.io/tenant-entry-revision`、`stellar.io/tenant-entry-fence`、`stellar.io/tenant-entry-digest`。任何同名外来对象、所有权不符或更高 revision/fence 对象拒绝覆盖。旧精确域名 Route 不进入本发布器的 scope。

新对象只可无 parentRefs 地创建。CREATE读回后、每次attach/update/delete前重新读取天枢 PRIMARY 当前权威；写入再用 UID/resourceVersion/现所有权/旧R/fence 的 JSON Patch test 或 DeleteOptions preconditions。未知提交必须读回。较新控制先撤销旧对象时，旧 UID/RV 写不能成功；更晚的旧 POST 最多留下无父对象，其后的新权威读拒绝 attach。resourceVersion 是不透明CAS值，不当版本数字排序。网络和数据库没有跨系统原子事务，安全由永久权威、无流量创建、逐写CAS及租约fail-closed共同保证。

## 2. 天枢权威与回执

两个内部 POST：`/internal/v1/tenant-ingress/route-publications:resolve`、`...:report`。不挂公网。沿用现精确SERVICE认证、撤销与严格审计，另设发布者的固定 issuer/resource/client/app/source/env/context/control-owner 及专用 read/report scopes。普通用户、snapshot-only client、18128和scope越界请求拒绝。无凭据值写入文档或日志。

### 2.1 Resolve

请求是严格空JSON对象。PRIMARY短一致事务返回：

- `issuedAt`：UTC Z的主库观察时间。
- `environment,changeId,revision,attempt,state,requestDigest`：当前已接收head及其不可变输入摘要。R/ID为正BIGINT字符串，attempt为正整数。没有head时这些head字段为空，targets为空。
- `targets[]`：`code,host,authHost,enabled,fence,applications,snapshot,prior`。applications保留冻结文档中的内部应用码，即使enabled=false仍至少含portal；停用表示休眠而不激活该清单。发布器身份比较保留原清单，只有固定Route渲染的effective应用集合在停用时投影为空。
- `snapshot`：为空或 `{revision,digest,state,material}`；material是完整固定规范JSON，绝不由公开JS推导。启用但owner尚未READY时不可切Route。停用且从未分配身份可无快照。
- `prior[]`：历史未退役的 `{revision,fence,digest,state,drainObservedAt,drainNotBefore}`，state按当前永久fence计算有效值。停用也返回足够的永久归属和历史，不能从feed省略推断删除。

主动有界轮询是修复丢通知的必需路径。事件仅是提示，载荷不能代替本查询；每次副作用前比较当前change/R/attempt/fence/material digest，旧事件、旧查询响应和迟到回执都不授权写入。

### 2.2 Report

输入严格JSON：`reportId,changeId,revision,attempt,observedAt,action,targets,history`。reportId是canonical UUID，observedAt UTC Z，动作是 `FINALIZE/OBSERVE/STOP_RENEWAL/RETIRE`。history为空或精确 `{code,host,revision,fence,digest}`。当前head、attempt和全作用域必须仍匹配。报告观察有界新鲜，未来漂移严格受限。

FINALIZE必须精确覆盖当前desired全部租户。每个target包括 `code,host,fence,digest,outcome,reasonCode,routes,services,probes`；outcome是PASSED/FAILED，停用无runtime时digest可空。实际证据不足不能用一个PASSED布尔值代替。

| Evidence | 精确字段和约束 |
| --- | --- |
| routes | 6个稳定名称的完整集合，每项 `name,present,uid,revision,fence,digest,resourceVersion,generation,observedGeneration`。缺对象除name/present外为空。需要存在的对象必须是本次R/fence/digest、精确模板、受控标签和父引用，指定Cilium controller对当前generation的Accepted/ResolvedRefs为True。 |
| services | 本次模板实际引用的18128接收方，每项 `service,serviceUid,resourceVersion,endpointSetDigest,readyInstanceIds,acks`。静态8080只须就绪，不伪造lease ACK。Portal即使未启用剑身UI也需要天枢、剑身、守柄、瑶光；启用玉衡再增加玉衡。 |
| acks | 每个就绪实际实例精确覆盖；字段 `nonce,instanceId,receiver,host,revision,digest,fence,remainingMillis,observedAt`。instanceId为实际Pod UID加本次进程UUID，不能取请求body组装；有新Pod或容器重启时重取证。remainingMillis须在发布器本地请求开始的单调预算内仍有效。 |
| probes | 每项 `kind,host,app,revision,digest,nonce,observedAt,outcome,statusCode,proofDigest`。kind集合为APP_DNS/APP_TLS/AUTH_DNS/AUTH_TLS/CONFIG/OIDC_DISCOVERY/OIDC_JWKS/DISABLED_APP/DISABLED_HOST/DISABLED_AUTH。proofDigest是对应实际DNS地址集、证书、body或keyset的SHA-256，不能代替真实拨测；CONFIG还与同一material生成的完整安全JS字节摘要相等。 |

先锁受控配置行，再锁当前任务、排序的intent和相关snapshot。核对当前已接受head、TENANT_INGRESS kind、原owner READY/DISABLED_LOCAL及每个目标的全证据。只有本次全部目标都通过，才在同一PRIMARY事务把精确候选快照置SERVING、desired和任务置SUCCESS并记录完成时间。任何故障注入导致整笔事务回滚。失败报告保存逐项原因并使当前desired/task FAILED；缺项或陈旧不能制造SUCCESS。

成功回执按attempt存不可变步骤。精确重放幂等，等ID异内容409。现UI retry仅当前失败head，增加attempt并复用成功owner步骤，旧回执不能推进新尝试。持续对账发现已成功版本退化时，OBSERVE只允许较新的完整失败证据，将当前desired/task置FAILED并追加不可变观察记录，原成功历史保留；已SERVING快照不会倒退PREPARED。retry修复后可在同R、同真实身份上再次完成。旧owner在最终阶段不得覆盖Gate状态。

## 3. 逐副本预加载和启动

根据固定Service UID/selector、属于该Service的完整分页EndpointSlice及实际Pod状态枚举实例。验证Pod UID、主 `application` 容器ID/restartCount、地址、ready/terminating和Service端口。不得从Service负载均衡随机抽样替代逐Pod。对未ready但已运行实例可读取预加载状态；最终Route gate要求固定后台和静态服务均有就绪实例，且所需每个就绪receiver均ACK。门禁前后重读实例集合与主容器身份，变化即重新取证。

共享Starter新增默认关闭的私有TLS18129控制监听，使用受保护命名SSL bundle。仅两个固定路径：

- `POST /internal/v1/tenant-ingress/preload-acks:resolve`。严格输入 `{nonce,podUid,known:[{host,revision,digest,fence}]}`，最多1000条；nonce为UUID，host是canonical应用Host，拒绝重复/额外字段、非字符串ID、query和超限body。
- 返回 `{nonce,receiver,instanceId,remainingMillis,entries:[{host,revision,digest,fence,state}]}`。只投影真正原子安装、完整验证且未过单调租约的本地材料；缺项不返回phantom ACK，过期/未初始化503。REVOKED可确认，但不授服务许可。
- 固定 `GET /internal/v1/tenant-ingress/startup` 仅204/503，无材料。首次完整且fresh的空权威批次也可通过；磁盘缓存或尚未同步不通过。4B候选的startupProbe先门控新进程，旧readiness保持原语义。运行时断feed由每请求租约拒绝，不能为了新入口摘除独立旧管理通道。

ACK用各receiver现有Resource URI的 `service:tenant-ingress:ack`，复用完整SERVICE验签、数据库撤销及严格审计，再核对固定publisher context/caller。TLS客户端使用部署固定receiver DNS/CA，经受限resolver直连本次EndpointSlice Pod地址，仍严格验证DNS SAN，禁止任意HTTP/跳证书。Kubelet只取startup状态，不获取ACK。配置中 `instance-id`只注入Pod UID，startup UUID由进程生成，不能预填固定组合。

## 4. PREPARED的真实候选探测

问题依据：普通PREPARED按已批准契约必须返回503，若先标SERVING才能探测会违反用户本轮门槛。采用窄只读探测许可，保持原三态和普通拒绝语义。

仅真实18128、受信peer、原始Host、三个Cilium强制头都通过后，才校验专用 `service:tenant-ingress:probe` 的receiver Resource URI和固定已认证caller。只允许无query的GET：天枢原config.js handler、守柄Discovery与JWKS精确handler。login/token/userinfo/API没有此许可。

必需单值头：`Authorization: Bearer ...`、`X-Stellar-Entry-Probe` UUID、`X-Stellar-Entry-Probe-Digest` SHA-256、`X-Stellar-Entry-Probe-Expires` UTC Z且严格未来、最多5秒。候选只从当前fresh的原子快照捕获匹配host/R/digest，拒绝REVOKED/disabled。有界短期nonce防重放，不产生持久状态或续租。消费控制Bearer后由wrapper隐藏，避免SAS把它当用户Token。

成功响应回显 `X-Stellar-Entry-Probe-Nonce`、`X-Stellar-Entry-Revision`、`X-Stellar-Entry-Digest`。普通请求仍只用SERVING许可，未知/停用和缺材料继续fail-closed，既有JWT/业务权限链不变。

玉衡实际拨测必须经过配置批准的Gateway DNS地址和正常HTTPS Host/SNI/证书验证，无代理、无重定向或TLS降级。每个启用应用config响应必须是原精确安全JS字节、正确MIME/no-store/安全头、无Cookie、正确nonce/R/digest；Discovery校验准确issuer和固定authorize/token/JWKS端点，JWKS校验非空合法公钥且无私钥字段。不得用仅TCP可达、503或自己重新渲染本地配置充当HTTP成功。缺省/停用应用及停用Host探测真实拒绝，结合本次Route视图绑定目标；网关404不要求伪造不存在的R响应头。

## 5. 停用、旧版本排空和受管退役

停用/移除应用已由Phase3在PRIMARY递增永久fence，停止旧R续租。仅在重新读取已提交的撤销事实后开始排空观察，不能以事务内尚未提交的时间起算。天枢保存单向观察起点及18秒(15秒租约+3秒完成裕量)下界；玉衡还必须以本进程首次观察该已提交撤销的monotonic时间实际等待18秒，重启丢失本地起点则重新等待。这样wall clock跳变不会缩短撤Route门禁。

只有两个门槛都满足，才允许撤相应应用Route/popup或整个租户的6Route；之后读回、拒绝拨测和精确回执。停用且从未生成快照/租约的绑定无旧租约可排空，但仍验证永久fence及无路由。正常兼容升级先确认当前Route不引用旧R，再用STOP_RENEWAL终止该历史续租、观察已提交REVOKED并排空，最后RETIRE。

追加一条受管DDL尾版本，保留原SQL/hash、材料、唯一键、origin和身份事实。退役是单向生命周期标记，退出实时feed预算/1000保留计数，不删除租户或业务数据，当前R、未排空或仍被Route引用的R不可退役。旧实例known中引用已退役R时，按原应用作用域验证并安全省略或提供墓碑，绝不因清理让整个合法feed403，也不能再次授予旧材料。首次同步仅返回全部仍需要的版本，不能静默截断到1000条。

## 6. 验收、兼容和4B门槛

| ID | Phase4A要求 | 隔离证据 |
| --- | --- | --- |
| P4A-01 | 固定模板、8子集/整停用、旧URL能力不扩展 | 实际Java输出+锁定官方CRD形状；真实loopback TLS K8s接口 |
| P4A-02 | 旧R/fence/事件/未知写及并发不重开 | 决定性重排、UID/RV/高水位、当前权威和迟到CREATE/attach测试 |
| P4A-03 | 每副本/每进程ACK和启动门禁 | 真实TLS、缺项、重启、扩缩容、过期/迟到及before/after库存变化 |
| P4A-04 | 真DNS/TLS/config/OIDC/disabled探测闭环 | loopback TLS/DNS固定fixture、错误SAN/CA/nonce/body/issuer/JWKS/状态拒绝；普通PREPARED仍503 |
| P4A-05 | 全目标最终事务和现UI失败重试 | 实际天枢PRIMARY/MP、故障回滚、缺证据不成功、current成功、OBSERVE退化及旧attempt拒绝 |
| P4A-06 | 停续租、单调排空与容量退役 | 提交观察顺序、18秒之前拒绝/重启重等、真实PG退役与旧known恢复 |
| P4A-07 | 既有产物和旧入口保持 | 起始823份保护文件摘要、四前端HEAD/status/dist、旧overlay和历史SQL逐字节复算 |
| P4A-08 | 4B可执行准备和参数表 | 新独立候选包、source/dependency/DDL顺序、RBAC/admission和占位参数验证，零环境写入 |

真实pve-test、Gateway/Cilium/Envoy、多Pod运行、双真实租户SSO/退出/撤销、S3、维护窗、应用/制品发布均属4B，4A测试不得声明这些已经验收。4B参数来自受保护配置和用户确认，4A不硬编码真实subject、peer CIDR或凭据。
