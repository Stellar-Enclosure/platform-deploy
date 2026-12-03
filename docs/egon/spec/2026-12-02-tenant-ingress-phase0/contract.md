# 租户域名与应用子路径 — Phase 0 技术契约

| 字段 | 冻结值 |
| --- | --- |
| Document | tenant-ingress-phase0-v1 |
| Created | 2026-12-01 21:52 America/Los_Angeles（附件目录日期采用 UTC） |
| Updated | 2026-12-03 UTC（Phase 4B-1 授权与停步状态；技术契约保持冻结） |
| Status | Approved — Phase 1–4A 交付已批准；当前放行 Phase 4B-1（A：只读采集、内部源码/制品封存及 Server Dry-Run），Phase 4B-2 未授权 |
| Amendment | phase2-compat-v1：2026-12-02，SDK origin-only issuer、两个精确 standalone 入口、天枢 SPA apps 与 Portal 头像新旧入口；实现澄清包含下述委派权限、内部 feed 传输和严格审计失败语义 |
| 授权边界 | Phase 0 契约；不写业务实现、不构建发布应用、不改集群或数据库；每个 Phase 完成须用户确认后才能继续 |
| 后继阶段 | Phase 4B-1 按[执行计划](../../plans/2026-12-03-00-09-tenant-ingress-phase4b1.md)采集并停步；真实备份、迁移、部署、Gateway/DNS 变更、双租户 T01–T09 留待 Phase 4B-2 单独放行 |
| 关联设计 | 工作区 `docs/egon/spec/2026-11-18-07-18-cilium-mesh-gateway-oauth-platform.md`；本聊天已接受的单层租户 Host + 应用路径方案 |
| 格式边界 | 按用户指定的精简 Phase 0 契约交付；不将其表述为完整业务实现 Spec/Plan，也不提前编写全库 DDL 或跨阶段代码 |

## 1. 已锁定决策

1. **登录 A**：用户本轮已明确允许极小修改 `tianquan-shoubing-web/src/auth/TenantLoginPage.tsx`，支持新 `/login`，保留 React 体验。仅在 Phase 2 实施；旧数字路径仍有效。不是取消路径校验：仅接受本轮已验证上下文的 canonical `/login` 或原数字路径，form action 必须与页面路径及 Realm 一致，CSRF/交互绑定保持。
2. **唯一公开配置提供者为 `tianshu-admin`**。不新增独立 bootstrap 服务，不让守柄/玉衡各生成不同格式的 config。天枢多副本仅从已验证的本地不可变入口快照输出，语义见 §4。
3. **固定路径构建**：portal `/portal/`、剑身 `/jianshen/`、玉衡 `/yuheng/`、天枢 `/tianshu/`。四份应用制品各构建一次，跨全部租户复用。Phase 1 使用已有 `VITE_BASE_PATH`；不把反向代理改写当作旧根构建可原样使用的证明。
4. **应用 Host**：`<code>.stellar.k8s.internal.egon.top`；**认证 Host**：`auth-<code>.stellar.k8s.internal.egon.top`。`code` 限 3–32 字符的小写 DNS slug；不截断守柄旧租户编码，adopt 使用独立入口 code 引用既有租户 ID。
5. 新 Human issuer 为认证 Host 的 HTTPS origin，无 `/tenants/{id}`；旧 SERVICE issuer、旧客户端和旧 `*.test.stellar.k8s.internal.egon.top` 路由按原契约并行保留。入口启停不隐式停用身份租户或旧 SERVICE 信任。
6. 网关三个保留头均用 `set`：`X-Stellar-Tenant-Id`、`X-Stellar-App-Code`、`X-Stellar-Entry-Revision`。第三个头固定配置修订，防止多副本各自用“最新”版本解释同一请求。
7. YAML 删除已有项返回 409；停用必须显式 `enabled:false`。任何这类操作都不删除租户、业务数据库、用户或历史事实。
8. 同源审计发现两个待处理项，详见 [storage-audit.md](storage-audit.md)：PKCE key 冲突以每应用 registrationId 解决；i18n 全局清理/全局配额还需最小共享 SDK 隔离修复。**目前不签发“已不存在状态互相覆盖”的运行结论**。用户已明确批准该 SDK 最小修复纳入 Phase 1；仅实施此修复及固定路径构建/候选静态清单，完成后仍须停步，不提前上线同源路由。

## 1.1 Phase 2 已批准的兼容修订

- SDK 权限快照校验在原有 canonical HTTPS URI 外，增加无尾斜杠的 canonical HTTPS origin（`URL.origin === 原值`）；禁止借此归一化 JWT `iss`、授权响应 `iss`、权限绑定或将不同字符串视为同 issuer。旧带路径 issuer 保持原精确语义。
- HTTPRoute 仅为 `/jianshen/auth/standalone/jianshen-path-v1`、`/yuheng/auth/standalone/yuheng-path-v1` 增加 GET/HEAD 精确例外，`/auth` 泛拒绝不变。新 Host 移除 `/tianshu/apps` Java 别名；其 GET/HEAD 由 SPA 接收，真正 API 仍为 `/tianshu/api/v1/tianshu/apps`。旧 Host 路由保持。
- 新 Portal 头像接口回执为 `https://<tenantHost>/portal/api/v1/portal/files/avatar/<id>`；Host 只从 verified ingress snapshot 读取。旧入口继续原 URL。Portal 消费端只识别当前受控同源新/旧路径，逆映射逻辑 `/api/...` 后由现有 SDK authority 附 Bearer；不向旧跨 Host URL 发送新 Token，不跨身份租户自动复用旧文件 ID。
- 瑶光新 HUMAN issuer/Portal audience 来自相同固定入口上下文；保持 USER、单 audience 和 `portal:entry` 约束，先签名验证、再入口元组 guard、再现有权威撤销。头像继续进入既有安装数据域，所有持有者查询合取 verified identityTenantId、subject 和 fileId；普通管理持久化不受影响。
- Phase 2 所需历史 authority 由明确预配置的同 Realm 旧 SERVICE→新 HUMAN 精确委派支持，分别校验 target issuer/resource/public client 和真实 SERVICE caller/source resource/app；撤销、审计 fingerprint 与旧路径校验继续执行。新 HUMAN Host 不发行 SERVICE token，也不从入口 Header/feed 任意地址创建控制身份。
- 普通 API 的 RBAC 权限快照同样分离 SERVICE 调用方与 USER issuer：每个原 SERVICE binding 可声明有限的 `delegated-users[{issuer,resource,client-id}]`，只接受同一身份租户的精确 USER 元组。返回权限快照保留实际验签的 USER issuer；业务侧继续校验其与当前 USER issuer 相等。旧 SERVICE issuer、receiver-resource、来源和权限目录资格不变，不因新入口删除撤销或审计校验。
- Phase 2 只实现入口快照的读取、租约及必要受管 schema；测试用预置绑定/客户/授权事实。正式 YAML writer、租户/client 开通、Outbox 业务事件和 K8s 路由发布仍在 Phase 3/4。空表/未配置安全拒绝，旧 readiness/管理通道不因新入口材料未就绪被摘除。

## 2. 路由、部署及公开协议

规范性附件：[routes.md](routes.md)、[httproute.template.yaml](httproute.template.yaml)、[gateway-prerequisites.template.yaml](gateway-prerequisites.template.yaml)。模板是精确的目标清单，不是已部署配置。变量只允许 `${TENANT_CODE}`、`${TENANT_ID}`、`${REVISION}`；字符串 ID 不转 JS Number。

| 外部路径/应用 | 内部 appCode | registrationId | API base |
| --- | --- | --- | --- |
| `/portal/` | `portal` | `portal-path-v1` | `https://<host>/portal` |
| `/jianshen/` | `tianquan-jianshen` | `jianshen-path-v1` | `https://<host>/jianshen` |
| `/yuheng/` | `yuheng` | `yuheng-path-v1` | `https://<host>/yuheng` |
| `/tianshu/` | `tianshu` | `tianshu-path-v1` | `https://<host>/tianshu` |
| `auth-<code>…` 认证协议 | `tianquan-shoubing` | 不创建业务 SPA registration | 对外认证 Host |

`/<app>/config.js` 精确规则优先；API 优先于 SPA fallback；页面/资源回源去掉一层应用前缀；普通回调直达对应 SPA，保留浏览器可见前缀。`/`、`/protal`、`/protal/` 以及无尾斜杠应用入口只对 GET/HEAD 做同源 302，保留 query。非 GET/HEAD 入口别名返回 404，不重定向提交请求。

两个 standalone 精确路径同普通回调一样回源对应 SPA；`/tianshu/apps` 在新 Host 只作 SPA 深链。

Portal 三项 API 保留分项后端：`/portal/api/v1/portal/applications` → 剑身，`/portal/api/v1/portal/profile` → 守柄，`/portal/api/v1/portal/files/avatar[/…]` → 瑶光。它们的路由应用身份仍是 `portal`，目标后端按 Portal 自己的 audience 校验，不强行等于后端自身默认 audience。

根 `/api`、`/config.js`、`/assets`、未知应用和新 auth Host 的 `/tenants/*` 一律不落默认应用。HTTPRoute 的根拒绝处理器固定返回 404。未知 Host 没有默认后端；通配监听器可握手并不表示该 Host 已被注册。

不得使用 Referer、Cookie “当前 app”或调用方自报 Header 选择后端。Wujie 设置 `no-referrer`，不同标签页可以同时调用不同应用。路径按完整片段匹配，`/portalXYZ` 不匹配 `/portal`；拒绝编码斜杠/反斜杠、点段、重复编码绕过，不对 OAuth query 二次解码或拼接。

### 2.1 OAuth、Wujie 与登录 A

- 新 issuer：`https://auth-<code>.stellar.k8s.internal.egon.top`。Discovery、authorize/token/JWKS、回调 `iss`、服务端生成的 login/consent/logout/password-change 链接一致。
- 普通回调精确登记 `https://<host>/<app>/auth/oidc/callback/<registrationId>`；子应用 popup 精确登记 `…/<app>/auth/oidc/popup/<registrationId>`。不得先登记旧根回调再重定向普通 completeRedirect。
- Wujie 已有子应用协议构造根 `/auth/oidc/child-popup/{platformKey}/{registrationId}`。保留三个精确白名单根入口，302 到 `/portal/auth/oidc/child-popup/…`；query 原样保留，固定同源目标，不接受 `redirect` 参数。`Cache-Control:no-store`、`Referrer-Policy:no-referrer`，日志不记录 code/state/完整 query。接收器验证原窗口、Origin、state、issuer，换票仍使用原事务登记 URI；Phase 4 必须验证 popup/iframe 两种流。
- Wujie 中构造的 `/auth/oidc/child-callback/…` 仅为当前内存协议的 redirect 标识，发布器不因此公开未实现的 callback 页面。若执行路径实际要求浏览器加载它，验收失败并回到本契约修订，不能静默兜 Portal 首页。
- 每应用独立 client/audience；SSO 共享认证 Host 的 host-only Cookie。保留现有 JWT/数据库交互状态，不引入 HttpSession/BFF Cookie 替换现有认证模式。
- 新绑定的 issuer/client/精确回调一旦 ACTIVE，普通内容发布不得改变它们；改动走显式兼容迁移。入口修订 R 不能固定整个跨 HTTP OAuth 流；旧流程的信任/回调至少保留至既有 interaction、Token、SSO/签名轮转及撤销事实要求的最长窗口，绝不仅按 5 分钟授权码期限删除。
- 登录 A 的新增测试：新 `/login` 可正常挂载并提交；旧 `/tenants/{id}/login` 继续可用；任意第三路径、跨 Realm form action、缺 CSRF/篡改上下文均拒绝。只改 `TenantLoginPage.tsx` 的必要校验及其测试，后端控制器负责提供正确 canonical context。

### 2.2 过渡规则

旧 exact listener/Route、旧静态运行配置、旧 callbacks 与 SERVICE issuer 保持。新通配 listener 与它们并行；旧 Host 走旧身份策略，新 Host 走本契约。新 Host 的未知/缺头请求不能退回旧策略。老端口收到新 Host 或保留入口头也不能当普通内网调用接受。

迁移既有租户时，同一业务租户可有旧 SERVICE issuer 与新浏览器 issuer 两个显式信任绑定，但共享其身份/membership/revocation 权威；不是向当前“每 partition 一个 Realm”表盲插第二条。守柄 issuer 绑定与 Portal session 绑定必须支持明确的旧/新元组，保留旧客户端的 issuer 原值，不能重签成新值。签名密钥保留期限由既有 Token/SSO 最大寿命和轮转策略决定。

Phase 1 新路径镜像必须作为并行候选部署，旧根路径 Deployment 保持旧镜像；不得将全局 `VITE_BASE_PATH` 制品直接滚动覆盖旧根域名服务。候选静态 Service 用于新路由的最终名称必须与模板一致；Phase 1 创建并验证这些入口，不切旧流量。

## 3. 统一入口校验协议

**专用传输边界**：新配置/API/OIDC 请求进入现有后端进程新增的 HTTP connector `18128`，走专用 `*-tenant-entry` ClusterIP Service；普通内部端口和现管理端口保持。网关不直接暴露 `/internal/v1/*` 或 Actuator。专用 connector 只放行已批准的 Cilium ingress 网络来源；Route Admission/ReferenceGrant 固定允许后端和端口。Cilium 的共享 ingress identity 自身不能证明某个租户或 listener。

拟在已有 `tianquan-shoubing-starter` 提供公共入口组件，沿用它现有 JWT 信任能力，不新增一套全局 Tenant ThreadLocal。三个行为边界：

| 时点 | 责任 |
| --- | --- |
| 最早 Servlet 边界、Forwarded 处理前 | 捕获本地端口、原始 HTTP Host/:authority、实际来源；只接受 443 的已登记 canonical Host；不信任客户端 `Forwarded`/`X-Forwarded-Host`/`X-Forwarded-Prefix` 选租户 |
| JWT 验证前 | `TenantIngressContextFilter` 在 18128 上读取单值头、验证 Host/R 的本地快照及租约，建立 request attribute；允许公开 config/OIDC 入口进入相应认证链；此时不得用未验 JWT 的 claim 选分片 |
| 既有 IdP JWT 验证后、RBAC 快照/业务 TenantContext 前 | `TenantIngressPrincipalGuard` 校验已验证 principal 的 tenant/issuer/audience 与该 request snapshot 的允许集合，随后才运行现有授权及数据租户映射 |

`TENANT_ID` 是守柄身份租户 canonical 正十进制字符串，1–19 位且 ≤ PostgreSQL signed BIGINT；`APP_CODE` 是 §2 固定枚举；`REVISION` 是 1–19 位正整数且 ≤ signed BIGINT。禁止空白、逗号合并、多值、控制字符或 `%` 编码。格式不正确 400；合法但与 Host/app/verified principal 不符 403；不能静默忽略。

- 缺保留头或不可信通道：403 `TENANT_INGRESS_UNTRUSTED`。
- 未知/明确停用 Host：404 `TENANT_INGRESS_NOT_FOUND`；已禁用 app：403 `TENANT_INGRESS_APP_DISABLED`。
- 跨租户、错 issuer/audience/app：403 `TENANT_INGRESS_IDENTITY_MISMATCH`；缺/无效 Bearer 保持 401。
- 请求修订未就绪、材料校验失败或租约到期：503 `TENANT_INGRESS_SNAPSHOT_UNAVAILABLE`，`Retry-After:1`，不查 DB 兜底、不选 latest。
- API 错误沿用各服务既有错误封装，以上 code 及 status 固定；公开 JS 错误响应为 `throw new Error("TENANT_INGRESS_...");`，不是可缓存空配置或返回 HTML。所有失败均 `no-store`，不输出内部租户资料。

一请求一次捕获完整不可变快照；不得中途拿另一版本的 Host、配置或允许 issuer。捕获后传递到业务阶段，完成/异常必须清理线程上下文；异步逻辑显式传递，不继承无验证的 Header。

撤掉已禁用应用的 Route 后，外部请求在网关拒绝路径返回404；上述403针对旧数据面仍将请求送入应用、应用已知该 app 被停用的情况。两种状态都必须拒绝，不承诺撤路由后仍能拿到应用层错误码。

旧流量由精确旧 Host/传输身份白名单识别，新入口头在老端口一律拒绝。内部 SERVICE 调用按既有已认证主体处理，不能在普通端口自带 Host/Header 进入匿名 config 接口。防旁路通过网络策略 + 专用 connector + Route 准入 + 应用校验共同验证，不能仅检查 `X-Forwarded-For`。

## 4. 动态 config.js 与多副本一致性

### 4.1 单一接口与内容

| 接口 | 约定 |
| --- | --- |
| 浏览器 | `GET/HEAD https://<host>/{portal|jianshen|yuheng|tianshu}/config.js` |
| 单一承接方 | `stellar-platform-test/tianshu-admin-tenant-entry:18128`；同一 tianshu-admin 多副本 |
| 网关回源 | `GET/HEAD /internal/public/tenant-ingress/config/{portal|jianshen|yuheng|tianshu}.js`，无查询参数，禁止用 query/body 传 tenant |
| 输入 | 原始 Host + 强制覆盖的 tenant/app/R；app path 与 header 的映射必须一致 |
| 输出 | `window.__STELLAR_CONFIG__ = Object.freeze(<服务器安全序列化 JSON>);`；精确结构见 `config-snapshots.example.json` |
| 响应 | 200，`application/javascript; charset=utf-8`，`Cache-Control:no-store`，`X-Content-Type-Options:nosniff`，`Referrer-Policy:no-referrer`，`Vary:Host`，可带 `X-Stellar-Entry-Revision` / digest 供拨测 |
| HEAD | 同状态/响应头，无 body；不设置 Cookie，不依赖用户已登录 |

公开内容限 OAuth 公共注册、公开 URI、展示/应用绑定和现有 permission namespace/environment。无 Secret、私钥、Token、用户数据、内部 Service DNS 或权限集合。JSON 中 `< > & U+2028 U+2029` 安全转义；名称绝不作为可执行片段拼接。新配置缺失时抛错，禁止返回旧构建环境 OAuth fallback。

样例包含四应用完整消费形状；样例 ID 和 scopes 是 fixture，开通时由受信应用模板和已发布权限目录生成准确 scopes，不允许 YAML 自填扩权。create 的资源 URI 固定 `https://<host>/<app-path>/api`；adopt 可保留既有逻辑 resource URI，API base 与 audience 不要求同一 URL，但必须由固定模板及授权事实明确绑定。新 client 使用新 issuer，既有 SERVICE client 不变。

Portal 的 `childBindings/portalManifest` 只列本次启用且已授权的四应用子集；URL 含结尾 `/`，Wujie 加载禁止依赖跳转。玉衡本轮 `workspaces.yuheng` 为必须项；不自动开通额外 yaoguang/mcp-runtime/tianshu workspace，旧入口已有能力不受影响，如需在新入口启用它们，必须扩展路由/API base/audience 合同后验收，不能转发到未限定根 `/api`。

### 4.2 快照拥有者、同步与栅栏

权威数据为天枢平台控制分区的持久化入口绑定与不可变发布：`(environment,host,revision,digest)`。digest = UTF-8、固定序列化规则的发布 manifest SHA-256，包含路径/app/tenant/允许 issuer/audience、公开 config 字节及启用状态。一个 revision 的内容不能覆盖更新；任何变更均生成更高 revision。

- 天枢写 desired + 发布材料 + Outbox 在同一物理数据库事务；调用守柄、剑身、K8s 在事务外。其他服务不跨库共享这张表。
- 天枢 每副本后台同步器从 PRIMARY 读取；其余后端的同步器通过服务认证的天枢内部 feed 读取。每 5 秒批量 head/lease 校验；Outbox→现有通知通道仅用于提前唤醒，不能把 Redis PubSub 当权威或交付保证。丢事件靠后台对账恢复。
- 内部 feed 契约：`POST /internal/v1/tenant-ingress/snapshot-leases:resolve`（现内部 SERVICE-only 链；不挂公网路由）。请求 `instanceId,known[{host,revision,digest,fence}]`，最多1000条（按Host/修订计数，不能误用100个租户的上限）；回应 `issuedAt,expiresAt,entries[{host,revision,digest,fence,state,material?}]`，缺 digest 时附完整材料。实例只可拉部署 allowlist 中 environment/apps；既有控制身份 issuer 保持，不从待开通 tenant 获取控制凭据。
- feed URL 只来自部署配置，支持固定 HTTPS 目标。PVE Test 现有天枢内部 Service 未启用 TLS，额外只接受精确地址 `http://tianshu-admin-http-stable.stellar-platform-test.svc.cluster.local:18080/internal/v1/tenant-ingress/snapshot-leases:resolve`；不扩展为任意 `.svc`、端口、路径、重定向或 HTTPS 降级规则。此例外依赖既有内部网络边界与 SERVICE 认证，后续环境须验证实际网络策略。
- feed 身份或 scope 拒绝仍遵守既有严格审计：交付确认失败返回 `503 OAUTH_AUDIT_DELIVERY_UNAVAILABLE`，不能谎报已确认的 401/403。材料、版本及租约不可用继续返回 `503 TENANT_INGRESS_SNAPSHOT_UNAVAILABLE`；两者都 `no-store` 且不能用于续租。
- 材料验摘要后装入本地只读 map，并原子替换索引；持久化文件只作重启加速，**不能自续租**。热 config 请求不查 DB/K8s、不远程拉取缺失 R。业务 JWT 撤销与 RBAC 原有权威检查仍保留，不承诺业务全链零 DB。
- 预加载 ACK 绑定 Pod UID、进程启动 epoch、host/R/digest。发布器只在所需 config/API/auth 副本均 ACK 且 readiness 满足时修改新 HTTPRoute 到 R。新启动/滚动副本也必须加载当前及网关仍允许旧修订再就绪；每次发布持续对账实际 EndpointSlice，不能只看一次副本数。
- 每次续租由 PRIMARY 检查单调 fence、状态、revision。有效期 15 秒；实例截止时间不晚于**本地发起本次请求的 monotonic 时间 +15秒**，绝不从响应到达时间重计。过期迟到响应丢弃，较旧 fence 不覆盖新 fence。主库不可达时租约最终过期，副本拒绝受影响入口，保留独立管理通道。
- **一致性承诺**：同 Host/app/R 的所有成功响应使用相同租户和配置字节；缺材料/租约的副本返回503，绝不返回另一版或默认租户。网关滚动传播期间旧/新 R 可并行存在；不承诺分布式系统在同一时刻全局切换。正常更新只允许同租户兼容内容，禁止 Host 从 A 原地换绑 B。
- 停用先主库 CAS fence 递增并停止对全部旧 R 续租。已知停用的副本立刻拒绝并 ACK；未确认副本等最后已签发租约截止（最长15秒+批次完成裕量），随后撤路由。新请求停止接纳后才能报任务成功；已接纳的长请求/事务不冒充被瞬时取消，按已有事务与 Token 撤销语义处理并记录在途结果。
- 回滚生成更高 R，不能把当前版本号倒退或恢复旧 fence。常规版本保留兼容窗口；失效材料不因旧事件重新启用。停止进程、丢通知、迟到响应、乱序版本、控制面断连、新副本启动均为 Phase 2/4 故障注入项。

feed 的精确载体约定：请求为 `{ "instanceId":"<podUid>:<startupUuid>", "known":[{"host":"test1.stellar.k8s.internal.egon.top","revision":"1","digest":"<64 lowercase hex>","fence":"1"}] }`；空 `known` 表示首次同步，由已认证工作负载的固定 environment/app allowlist 返回当前所需入口，不能自行跨环境列举。响应为 `{ "issuedAt":"<UTC ISO8601 Z>", "expiresAt":"<UTC ISO8601 Z>", "entries":[{"host":"…","revision":"1","digest":"…","fence":"1","state":"SERVING","material":null}] }`。`state` 仅 `PREPARED/SERVING/REVOKED`，PREPARED只预加载不准服务，REVOKED无有效租约且立刻删服务许可；首次或摘要不同时 `material` 是包含 `identityTenantId,host,authHost,revision,apps,configs,issuerBindings` 的完整规范化 JSON 对象。material字段不能只是从浏览器返回的公开config推导：还包含内部固定路由与audience校验集合。digest按对象键递归字典序、固定顺序apps数组、无空白UTF-8 JSON计算；所有ID/修订为字符串，不含浮点数或不确定日期格式。权限为部署固定控制身份的 `service:tenant-ingress:snapshot`，普通用户Token不能调用。400拒绝格式/超限，401无效身份，403超allowlist，503权威主库不可确认；成功200且`no-store`。feed必须一次返回该实例allowlist下全部所需修订及撤销结果；候选发布若将所需条目推到1000条以上则拒绝并提示先完成旧修订排空，禁止截断后当成完整同步。后台调用3秒总预算，5秒周期带抖动，失败不得自续租；同时只能有一个在途同步，慢批次不得无限排队。

Outbox事件冻结为 `tianshu.tenant-ingress.v1`：`{eventId,schemaVersion:1,environment:"test",bindingCode,desiredRevision,occurredAt}`，ID/修订字符串，时间UTC Z。事件只是提示，消费方凭控制身份重读权威当前版本；以eventId幂等，不能用事件内容直接授权或续租。事件在天枢对应平台物理PRIMARY和业务修改同事务入现有Transactional Outbox；沿用技术重试/死信/告警，无需额外业务状态机。ACK通过现有发布任务内部回执扩展携带`instanceId,host,revision,digest`，不公开浏览器API，候选缺ACK时任务保持PUBLISHING/FAILED而非假SUCCESS。

## 5. 天枢受控 scope 与 YAML Schema

| 字段 | pve-test 固定值 |
| --- | --- |
| controlOwnerIdentityTenantId / dataTenantId | 字符串 `119667689788309504` / 既有受控映射 |
| bizCode | `xingyuan` |
| namespaceCode | `platform-tenant-ingress` |
| env | `test` |
| appCode | `tenant-ingress` |
| resourceName / format | `application.yml` / `YAML` |

这里的 tenant ID 只作为管理文档归属，绝不是未知用户/Host 的默认租户。天枢 Web 自己的授权 catalog 仍为 `xingyuan/tianshu`。Phase 3 受控创建新的配置 app/namespace/可见绑定；专用权限 `TIANSHU_TENANT_INGRESS_READ/WRITE/PUBLISH` 由原权限发布流程登记且显式授予，普通配置 WRITE/PUBLISH 不足。对保留 scope 的列表分页前过滤，详情、预览、保存、发布、回滚、删除、重试及任务查询都检查完整 scope + verified controlOwner + 专用权限。删除保留文档本身拒绝。

规范：[tenant-ingress.schema.json](tenant-ingress.schema.json)，Draft-07、全层 `additionalProperties:false`；[YAML 样例](tenant-ingress.example.yaml) 与 [JSON 等价样例](tenant-ingress.example.json)。每项字段均 required（provisioning 分支除外），不接收任意 issuer/backendRef/header/path/namespace/Secret。

结构 Schema 之外必须执行以下事务语义校验，不能假装 JSON Schema 可读取历史数据：

1. code 唯一、Host 唯一；`hostname == code + '.' + domainSuffix`，派生 `auth-<code>` 并统一检查两种 Host 的全局唯一性和保留项。禁止已有 `auth-*` 编码造成交叉冲突；域名小写、无端口/尾点/URL/通配符。规范化碰撞报409，不默默修改。
2. code 最长32，是本入口 profile 限制；守柄本身支持更长编码，adopt 不截断或重命名它。`identityTenantId` 字符串 ≤ BIGINT；测试 test1/test2 必须对应两个不同身份租户，不能仅两个 Host 指同一个 ID 假装多租户验收。
3. create 禁止自带 ID，`initialAdminSubject` 必须是既有 ACTIVE、经过平台操作者授权的身份。create 重试复用持久工单 ID/结果；碰到非本工单创建的同码租户返回409，不能悄悄 adopt。
4. adopt 按 ID 读取守柄验证存在与可用状态，保留它的名称/成员/管理员，不重置权限。入口 code 可与旧身份 code 不同，但一经绑定不可原地变更 identityTenantId。普通新租户不使用全平台管理员角色，按目标租户/应用初始化限定角色模板。
5. 以锁定的上一笔**已接受 desired revision**检查所有旧项，包括 pending/disabled；新 YAML 省略任何旧项在事务前返回409 `TENANT_INGRESS_EXPLICIT_DISABLE_REQUIRED`，desired/Route/DB 不变。显式 `enabled:false` 只停本环境入口，不关其他环境或旧 SERVICE。
6. code/host/身份绑定不能就地换租户；本 v1 不支持任意域名更名。同域新旧迁移另建受控绑定与修订，旧记录保留。移除 applications 的某项视为显式应用入口停用，不能删除其业务数据、客户端或原授权。
7. `enabled:true` 仅为期望值；身份/成员先完成 ACTIVE，再初始化剑身，入口仍 PENDING。DNS/TLS/Route/OIDC真实探测通过后 task 才 SUCCESS。create 首次禁止 enabled:false，避免产生无用途初始化；已有项可停用。
8. YAML ≤256KiB、tenants ≤100，拒绝多文档、重复 key、合并 key、自定义 tag、循环/扩张 alias；最多20层嵌套。样例 fixture subject 必须换真实受控身份。所有跨服务结果按 changeId+code+step 持久幂等；retry 只允许当前失败 desired版本。

操作及回执保留天枢现有 `/configs` 与 `/publish-tasks` UI DTO。专用后端分支贯穿 preview/save/publish/rollback/retry，不走原普通配置的“只更新 Deployment 就成功”路径。回滚只生成草稿，需再次发布；多个租户的部分失败保留逐项回执，整任务只在全部目标达到期望时 SUCCESS，不隐式回滚已成功创建的身份。

### 5.1 Phase 3 已授权的实现澄清

用户已批准 Phase 2 的隔离验证达标，并明确 Phase 3 只写源码、本机依赖和隔离 PostgreSQL；不操作 pve-test 数据库、不发布后端 Maven/镜像、不部署或切流。初始管理员 subject、真实 Realm/client/audience、控制调用者与网络元组由受保护配置注入，只有本节冻结的控制 scope 和 Schema 属于固定协议。

create 的真实身份 ID 由守柄 owner 生成。接收事务同一物理 PRIMARY 原子写 desired revision、规范化且带 SHA-256 的不可变输入材料、发布任务及 frozen Outbox 提示事件。输入材料记录已接受意图和永久原始工单归属，不进入租约 feed。事务外 owner 步骤完成后，同一 desired/R 的短事务再封存 §4.2 完整 runtime manifest、其独立 digest、进展及相应提示事件；只写 PREPARED，绝不使用占位 ID、把原始 YAML 当完整快照或提前写 SERVING/SUCCESS。两种材料均不可覆盖；公开 config 和租约 digest 始终指完整 runtime manifest。

每个 code 第一次接受时持久保留 originChangeId 与原始定义。后续更高 R 通过原工单证明引用同一身份，可以追加应用，但不能按同码自动 adopt、改 identityTenantId、重命名 adopted 身份或修复已撤销的角色。新的 changeId+code+step 仍各自有不可变成功回执。初始工单尚未执行就被新 R 替代时，当前工单可按原始冻结输入完成原 owner 操作，再建立本次关联；旧任务自身不得推进当前 head。明确停用且尚未分配身份的入口只保存撤销/fence 事实，不为停用创建无用身份。

守柄 HUMAN audience 通过 owner 精确 USER alias 关联现有 ACTIVE 应用资源；现有资源唯一键、SERVICE 管理客户端、resource/source/grant 和 canonical Realm/storageIssuer/AAD 不变。绑定数据是身份 owner 的长期持久事实，入口短租约不创建身份信任。剑身只使用目标身份租户已合格且 ACTIVE 的权限目录与服务端限定模板，缺目录返回可恢复错误；不从控制租户继承资格、不授予平台管理员。此部署/权限目录先决条件在 Phase 4 发布顺序中列明。

授权 owner 的内部 `identity-provisions:verify` 请求同时携带准确 applications 集合；只有同一 change/code/R/requestDigest/identity、同一 caller/origin/commandDigest 的 IDENTITY 与 CLIENTS 均有不可变成功回执，且集合完全相等，才返回原有 VERIFIED 身份回执。缺 CLIENTS、缺集合、少项、多项或替换应用都拒绝；剑身在任何新角色写入前完成该证明。该请求扩展仅涉及尚未部署的 Phase 3 owner pair，两侧必须一起进入批准候选，旧已部署 SERVICE 令牌协议不变。

控制 owner 的固定默认值继续为本节表值；若受保护配置使用同一 `control-owner-identity-tenant-id` 覆盖，发布权限、worker、feed 凭据及 PRIMARY 租约读取必须解析同一个值。1000 条上限覆盖响应可能同时需要的有效与已知撤销修订，Phase 3 以全部未删除保留快照保守计数；新 R 接受及封存前检查，不能因 fence 递增把保留旧行从容量中扣掉。已有相同 R 的确定性重放和只有停用的文档不额外占快照；Phase 4 完成 ACK/排空与受管历史退役前不得越过上限，不在 Phase 3 新增 GC。

初始管理员准入名单约束原始 create；持久原工单的后续关联仍须同归属和 ACTIVE identity/membership。移除准入名单不隐式删除已有成员或角色；已有撤销使用现有 owner 权威和权限流程，成功幂等回执不会重新授予被撤销的角色。

保留现有 configs/publish-tasks DTO。任务以明确 TENANT_INGRESS discriminator 区别普通 workload rollout；每租户逐项回执投影复用既有 targets 的不透明绑定标识与原因字段，不伪造 Pod/Deployment 证据。外部开通完成只使本地材料 PREPARED、任务 PUBLISHING；Phase 4A 已实现独立实例 ACK、候选真实探测和天枢原子回执，源码与隔离证据见[交付记录](../../../../evidence/pve-test/2026-12-02-tenant-ingress-phase4a/README.md)，真实环境验收仍由未放行的 Phase 4B 完成。失败后仅当前 accepted desired 的任务可显式重试；成功的外部步骤不重复授予，未知提交使用同幂等键核对。

## 6. Phase 接口及停步门槛

| Phase | 允许交付 | 必须证明后才能报完成 |
| --- | --- | --- |
| 0 | 本文档、模板、Schema、存储审计、样例静态校验 | A已选；附件一致；审计缺陷明示；等待用户确认 |
| 1 | 固定 base 构建/并行部署适配，Yuheng config占位；经确认的 SDK缓存隔离修复及正式包 | 四应用实际 dist 路径、Router、回调、API base；正式npm lock与包来源；同源存储回归；旧根制品保持 |
| 2 | 守柄A登录/域名issuer、18128/入口校验、天枢动态配置与快照租约 | 精确R多副本；无hot DB/K8s；新旧issuer并行；缺/过期/伪造拒绝；公开JS无Secret |
| 3 | 控制scope、Schema、域名事实、租户/client/管理员开通、Outbox/重试 | 省略409、不删租户；权限隔离；外部失败可恢复；旧SERVICE保留 |
| 4A | 玉衡固定模板发布器、逐实例ACK、候选探测/回执、受管排空退役源码与隔离验证；4B执行清单 | 模板/CRD、乱序/旧fence、缺ACK、真实TLS夹具探测、天枢最终事务/重试、退役及保留证明；完成停步 |
| 4B | 获批后pve-test受控DDL、制品/候选部署、通配并行监听、DNS/TLS与双租户E2E | 两个真实租户全量正负验收；实际Envoy headers；任务和运行版本匹配；切流按批准步骤执行 |

Phase 4A的内部协议、必要的仅SERVICE候选探测和受管退役细节见[实施附录](../2026-12-02-tenant-ingress-phase4a/contract.md)。这不放宽固定模板、正常PREPARED拒绝或旧入口边界。

任何 Phase 结束都必须报告“改动清单、执行验证、遗留风险”，然后等待用户确认。不能把用户确认 Phase 0 解释为允许一次性跨阶段实现或切流。

## 7. 验证用例与边界

| ID | 必须验证的行为 | 阶段 |
| --- | --- | --- |
| T01 | 替换两套code/ID/R后模板符合实际Gateway API CRD；逐forward rule三个set头、无任意后端；旧route未改 | 0静态 /4服务端dry-run及运行 |
| T02 | `/`、`/protal`、无尾slash、assets、深链刷新、config四种格式、相同API转对服务；Wujie入口一次200 | 1/4 |
| T03 | 并发普通登录事务互不删除；完整同源storage矩阵；i18n A失效不清B、退出清已验证私有缓存并防迟到写入 | 1/4 |
| T04 | 新登录A与旧页均可用；完整redirect/iss/token一致；popup+iframe兼容、统一退出及旧SERVICE换票正常 | 2/4 |
| T05 | 世界/内网直连18128被拒；旧端口伪造头/Host被拒；真实Gateway覆盖客户端三头；重复/合并头400 | 2/4 |
| T06 | A Token到B Host、错app/aud/issuer、unknown Host、disabled入口均拒绝；不落默认tenant | 2/4 |
| T07 | 两副本同host/R/digest返回相同JS；一个缺R只503；断通知靠对账；断控制面租约到期；乱序不复活；新Pod栅栏 | 2/4 |
| T08 | YAML漏旧项409且无副作用；enabled:false完成前后边界；并发code/host冲突、create/adopt重试、权限旁路拒绝 | 3/4 |
| T09 | 旧SERVICE JWT及旧七域名/旧回调仍可用；新wildcard与oldexact并行，旧ReplicaSet无意外滚动 | 1–4 |

Phase 0 仅静态验证，不连接业务数据库、无写K8s、无真实登录/跨租户E2E。本阶段不能证明代理全部生效、网络隔离或运行性能。候选快照和校验的内存占用、15s租约容错负载须在后继验证，若需改变数值回到本契约修订。

## 8. 源码证据索引

路径均相对于 `/Users/mario/SelfProject/Stellar-Enclosure`，行号以本轮读源码为准：

- Portal路由/base与回调：`portal/src/app/App.tsx:15`、`portal/src/auth/portalAuth.ts:28`、`portal/src/app/router.tsx:61`；manifest与Wujie：`portal/src/manifest/loader.ts:82`、`portal/src/lifecycle/WujieChild.tsx:388`。
- SDK API前缀：`web-sdk/packages/stellar-enclosure-web-shared/src/auth/authRequestContext.ts:49`；PKCE和popup：`.../auth/gatewayAuthClient.ts:93,316,543`；i18n cache：`.../i18n/pageI18nSessionCache.ts:4`。
- 登录A当前限制：`tianquan-shoubing-web/src/auth/TenantLoginPage.tsx:15`；守柄表单/上下文：`tianquan-shoubing-service/.../oauth/controller/TenantLoginController.java:95`。
- 天枢配置/发布：`tianshu-web/src/pages/ConfigEditorDialog.tsx:93`、`.../PublishTasksPage.tsx:324`；`tianshu-service/.../security/tenancy/DdcTenantRegistry.java:25`；`.../service/publish/DdcPublishService.java:67`。
- 现Portal API：`platform-deploy/overlays/pve-test/wave-a/web.yaml:149`；服务：`.../shared/backend-services.yaml:35`。
- 现玉衡发布约束：`yuheng-service/.../exposure/service/GatewayKubernetesClient.java:329`，须扩固定profile，不能直接放宽普通URL发布。
- [Gateway API rewrite](https://gateway-api.sigs.k8s.io/guides/user-guides/http-redirect-rewrite/)、[Cilium header set](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/header/)、[TLS wildcard](https://www.rfc-editor.org/rfc/rfc9525.html#section-6.3)、[Web Storage Origin](https://html.spec.whatwg.org/multipage/webstorage.html#cross-directory-attacks)。

**审阅结论：Approved。用户已批准 Phase 1–3 交付，当前仅放行 Phase 4A 源码、本机依赖与隔离验证。Phase 4A 完成后停步汇报；Phase 4B 的环境数据库、发布、Gateway/Cilium和切流尚未授权。** 精确校验结果见 `validation.json`，同源待修项见 `storage-audit.md`。

执行回执：[Phase 1 交付与验证](../../../../evidence/pve-test/2026-12-02-tenant-ingress-phase1/README.md)。本链接只补充执行证据；已批准的路由/issuer 目标契约及 Phase 2 变更仍按阶段门禁审阅。
