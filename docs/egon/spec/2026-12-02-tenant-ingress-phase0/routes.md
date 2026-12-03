# PVE Test 租户路径入口路由

[租户 HTTPRoute 模板](httproute.template.yaml) · [Gateway、Service、ReferenceGrant 与 Cilium 策略模板](gateway-prerequisites.template.yaml)

## Gateway 与路由发布

- `stellar-web-test/stellar-test-gw` 继续绑定 `172.22.92.202`。原有七个 HTTPS 443 精确 Listener、证书 `stellar-test-tls`、旧 HTTPRoute 和 `*.test.stellar.k8s.internal.egon.top` 内部 SERVICE issuer 按现有配置运行。在同一个 Gateway 增加 `tenant-entry-https`，以独立内部 CA 叶证书 Secret `stellar-test-tenant-entry-tls` 终结 `*.stellar.k8s.internal.egon.top` 的 TLS。通配证书只覆盖一级新域名，`test1.stellar…` 与 `auth-test1.stellar…` 命中它，原有两个标签的测试服务域名继续由各自精确 Listener 服务。平台管理员在既有 Gateway 声明中以 Listener 名合并附件片段，并核对地址、证书和原有 Listener。 [现有 Gateway 交付边界](../../../history/pve-test-bootstrap/PROMPTS-PVE-TEST.md)
- `stellar-tenant-entry-test` 专供发布器写入租户 `HTTPRoute`。新 Listener 通过不可变的 Namespace 名标签 `kubernetes.io/metadata.name` 只接受该 Namespace 的 `HTTPRoute`。每个 Route 绑定 `stellar-web-test/stellar-test-gw` 的 `tenant-entry-https`，`hostnames` 只列该 Route 对应的完整主机名。发布器只拥有该 Namespace 下发布所需的 `HTTPRoute` 权限。平台管理员在入场校验中限制 Route 的父引用、精确域名、固定 Service 集合、端口以及三个强制 `set` 头。旧 Route Namespace 和应用 ServiceAccount 不获得新 Route 写入权限。
- 发布器从已校验的 `ReleaseRevision` 读取 `${TENANT_CODE}` 和两个十进制字符串 `${TENANT_ID}`、`${REVISION}`。租户码须为 3–32 个小写 DNS label 字符，以小写字母开头，连字符前后都有字母或数字，并拒绝 Schema 保留值及 `auth-` 前缀。应用 Host 为 `<租户码>.stellar.k8s.internal.egon.top`，登录 Host 为 `auth-<租户码>.stellar.k8s.internal.egon.top`。四应用完整模板为每租户保留六个固定名称。更新时对原名称替换 revision 相关字段，允许控制器逐 Route 收敛，避免同一主机名同时存在两套同优先级 Route。若显式停用单个应用，仍挂载的受保护路由按入口校验合约答复。应用关闭栅栏生效后撤下该应用 Route 和两处对应的 Wujie popup 规则，后续访问由根拒绝端点返回 404。若整租户停用，栅栏生效后撤下该租户精确 Route，回收顺序以主契约为准。
- 每个转发规则覆盖 `X-Stellar-Tenant-Id`、`X-Stellar-App-Code`、`X-Stellar-Entry-Revision`，保留原 `Host`。业务连接器按实际请求 Host、应用码、租户与修订号选择固定发布快照，并结合请求路径与真实认证主体执行授权。Portal 的三个后端分流保留 `portal` 应用码。应用 Host 的兜底拒绝使用 `portal`，登录 Host 的兜底拒绝使用 `tianquan-shoubing`。拒绝端点统一返回不带租户信息的 404，响应禁止缓存。不匹配任何精确租户 Host 的请求由 Gateway 返回未命中响应。

## 应用 Host

以下路径均基于 `https://<租户码>.stellar.k8s.internal.egon.top`。`302` 只匹配 GET、HEAD，并保留原查询字符串。带请求体的方法不走跳转。根据 Gateway API，精确路径优先于前缀，更长的前缀优先。模板按这一优先级区分配置、回调、API、SPA 和拒绝路由，跨 Route 也没有相同的匹配条件。 [Gateway API 路径重定向和重写](https://gateway-api.sigs.k8s.io/guides/user-guides/http-redirect-rewrite/)

| 外部匹配 | 网关动作 | 目标 Service |
| --- | --- | --- |
| 精确 `/`、`/protal`、`/protal/` | 302 至 `/portal/` | — |
| 精确 `/portal`、`/jianshen`、`/yuheng`、`/tianshu` | 302 至对应尾斜杠入口 | — |
| 精确 `/<app>/config.js`，GET/HEAD | 完整重写至 `/internal/public/tenant-ingress/config/<app>.js` | `stellar-platform-test/tianshu-admin-tenant-entry:18128` |
| 精确 `/portal/api/v1/portal/applications` | 去掉 `/portal`，保留 Portal 应用码 | `stellar-permission-test/tianquan-jianshen-tenant-entry:18128` |
| 精确 `/portal/api/v1/portal/profile` | 去掉 `/portal`，保留 Portal 应用码 | `stellar-permission-test/tianquan-shoubing-tenant-entry:18128` |
| `/portal/api/v1/portal/files/avatar` 路径前缀 | 去掉 `/portal`，保留头像资源 ID、查询参数和请求方法 | `stellar-apps-test/yaoguang-tenant-entry:18128` |
| `/jianshen/api` 路径前缀 | 去掉 `/jianshen` | `stellar-permission-test/tianquan-jianshen-tenant-entry:18128` |
| `/yuheng/api` 路径前缀 | 去掉 `/yuheng` | `stellar-platform-test/yuheng-admin-tenant-entry:18128` |
| `/tianshu/api` 路径前缀 | 去掉 `/tianshu` | `stellar-platform-test/tianshu-admin-tenant-entry:18128` |
| 精确 `/auth/oidc/child-popup/<应用码>/<注册 ID>` 的三个发布路径 | 302 至 `/portal` 前缀下同路径，保留 `code`、`state` 或 OIDC 错误参数，响应 `no-store` 与 `no-referrer` | — |
| 已发布的 `/<app>/auth/oidc/callback/<注册 ID>`、`/<app>/auth/oidc/popup/<注册 ID>`、`/portal/auth/oidc/child-popup/<应用码>/<注册 ID>`，GET/HEAD | 保留浏览器地址，去掉最外层应用前缀后交给宿主 SPA | `stellar-web-test` 中对应的 Web Service，端口 `8080` |
| 精确 `/jianshen/auth/standalone/jianshen-path-v1`、`/yuheng/auth/standalone/yuheng-path-v1`，GET/HEAD | 去掉应用前缀；仅这两个已注册入口，其他 `/auth` 仍拒绝 | 对应 `*-web-path:8080` |
| `/<app>/` 下的 GET/HEAD 静态文件和 SPA 深链接 | 去掉最外层应用前缀后回源。Vite 的 `base`、路由 basename 与运行配置仍用公开应用前缀 | `portal-web-path`、`tianquan-jianshen-web-path`、`yuheng-web-path`、`tianshu-web-path`，端口 `8080` |
| 未知根路径、根 `/api`、未列入表中的 Portal API、每个应用下的保留控制路径和未发布回调 | 转发到固定 `/internal/public/tenant-ingress/reject`，返回 404 | `stellar-platform-test/tianshu-admin-tenant-entry:18128` |

`<app>` 可取 `portal`、`jianshen`、`yuheng`、`tianshu`。对应浏览器注册分别为 `portal-path-v1`、`jianshen-path-v1`、`yuheng-path-v1`、`tianshu-path-v1`，应用码分别为 `portal`、`tianquan-jianshen`、`yuheng`、`tianshu`。三条根 Wujie 兼容规则只允许 `tianquan-jianshen/jianshen-path-v1`、`yuheng/yuheng-path-v1`、`tianshu/tianshu-path-v1`。现有 Portal 路由实现了 `child-popup` 回传，此模板只公开该回调及三条已注册路径。普通授权回调由各自应用在本应用前缀消费。 [Portal 回调实现](../../../../../portal/src/app/router.tsx#L61)

Phase 2 已批准修订：新 Host 的 `/tianshu/apps` 是 SPA 页面，不再转发 Java。当前 Controller 是 `DdcAppController` 的 `/api/v1/tianshu/apps`，天枢前端真实请求同一 API 路径；源码扫描未发现根 `/apps` 后端消费者。旧 Host 的现有路由不改。两个 standalone 入口只按上表精确 ID 放行，其他 ID、尾斜杠、子路径与非 GET/HEAD 均拒绝。

Portal 头像上传/读取对外为 `/portal/api/v1/portal/files/avatar[/<id>]`。新入口回执由已验证请求的 tenant Host 生成 `https://<host>/portal/api/v1/portal/files/avatar/<id>`，旧入口继续返回旧形状。Portal 仅向当前受控同源路径携带 Bearer，先将应用前缀逆映射为逻辑 `/api/...` 交给 SDK，避免重复 `/portal`；旧跨 Host URL 不自动发送新 Token，也不自动跨身份租户复用文件 ID。瑶光固定安装数据域存储，读写额外核对 verified identityTenantId + subject + fileId，不从 Host/Header 选择物理库。

路径前缀按路径段匹配，例如 `/jianshen/apix` 不会作为 `/jianshen/api` 请求回源。应用 API 前缀交给对应业务服务处理未知子路径和错误方法，需保持 API 状态码及非 SPA 响应。`/<app>/internal`、`/<app>/actuator`、`/<app>/.well-known`、`/<app>/oauth2`、未批准的 `/<app>/auth` 和伪装为 `/<app>/config.js` 的子路径均先经过拒绝路由。`/internal/public/tenant-ingress/config/*` 和 `/internal/public/tenant-ingress/reject` 仅作为内部重写目的地，对外直接访问同样返回 404。发布前检查路径规范化和已知错误编码请求，防止 Envoy 与应用对路径边界的解释出现分歧。

配置只由天枢提供。天枢使用连接器校验后的外部 Host、应用码与 revision 读取对应快照，响应 `application/javascript; charset=utf-8`、`Cache-Control: no-store`、`X-Content-Type-Options: nosniff`、`Referrer-Policy: no-referrer` 和 `Vary: Host`。配置 URL 无查询参数。Gateway API 重写只改 path，承接端按配置接口校验并拒绝携带 query 的请求。脚本只包含本次发布批准的浏览器可见参数，不设置 Cookie，也不返回客户端 secret、服务凭证、私钥或后端地址。浏览器请求 API 时使用对应应用前缀。入口配置校验失败按主规格的错误合约返回，通过 HTML fallback 的状态码验收无效。 [现有应用入口与 Portal 后端](../../../../overlays/pve-test/wave-a/web.yaml) · [玉衡现有 API 入口](../../../../overlays/pve-test/wave-b/web.yaml) · [瑶光 Service](../../../../overlays/pve-test/wave-c/services.yaml)

## 登录 Host

SDK 权限快照接受无尾斜杠的 canonical HTTPS origin：`URL.origin === 原值`；原有 canonical 带路径 URI 继续有效。此许可不归一化 JWT `iss`、授权响应 `iss` 或权限绑定；值仍逐字精确比较。拒绝凭证、query/hash、非 HTTPS、authority 大小写/默认端口等被 URL 重写的非 canonical origin。

浏览器 HUMAN issuer 采用 `https://auth-<租户码>.stellar.k8s.internal.egon.top`，没有路径。守柄 Phase 2 根据独立 18128 连接器的受信入口上下文解析该 issuer，原样处理下表公开路径。登录和改密页面、表单 action、后续跳转及 discovery 均应使用该 Host 的公开路径，且保持会话 Cookie 为登录 Host 专有。原生数字租户路径和旧域 SERVICE issuer 继续在原入口处理。

| 公开路径 | 方法 | 目标 |
| --- | --- | --- |
| `/login`、`/logout`、`/password-change` | GET、HEAD、POST | `stellar-permission-test/tianquan-shoubing-tenant-entry:18128` |
| `/consent` | GET、HEAD | 同上，授权批准表单提交至 `/oauth2/authorize` |
| `/oauth2/authorize` | GET、POST | 守柄 18128 |
| `/oauth2/token` | POST、OPTIONS | 守柄 18128 |
| `/oauth2/revoke` | POST | 守柄 18128 |
| `/.well-known/openid-configuration`、`/.well-known/jwks.json`、`/userinfo` | GET、OPTIONS | 守柄 18128 |
| `/.well-known/oauth-authorization-server` | GET | 守柄 18128 |
| `/auth-assets/stellar-login.css`、`/auth-assets/stellar-login.js` | GET、HEAD | `stellar-web-test/tianquan-shoubing-web:8080` |
| 其他路径或方法 | 任何 | 天枢固定拒绝端点，返回无租户信息的 404 |

守柄按当前租户发布的应用 Origin 处理已开放端点的 CORS。登录 Host 只开放表内端点，旧数字租户路径、`/platform`、管理 API、Actuator 和 `/internal` 归入拒绝规则。现有 SAS 使用原生数字租户端点并通过 `egon_sso_logout_endpoint` 公告退出路径；Phase 2 适配 Host 解析及表内无租户路径协议。统一退出沿用 SDK 已调用的 `issuer + '/logout'` GET 获取 CSRF、POST 提交表单两阶段契约，保留 `Accept: application/json` 分支；不新增无调用方的 `/oauth2/portal-session/logout`。 [现有协议路径证据](../../../../../tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/src/main/java/top/egon/cola/platform/tianquan/shoubing/admin/permission/NativeProtocolPermissionMetadata.java) · [登录静态文件白名单](../../../../../tianquan-shoubing-web/nginx/default.conf)

## 运行前置条件与验证

Phase 1 建立四个并行 Web 候选 Deployment 和对应 `*-web-path:8080` ClusterIP Service。候选 Pod 使用 `app.kubernetes.io/name: <候选 Service 名>`、`stellar.io/entry-variant: tenant-path`，Cilium 单独放行 ingress 到候选 TCP 8080。Phase 1 验证候选制品、EndpointSlice、Vite base 和静态文件，原根路径 Deployment 继续服务旧精确域名。登录资产继续使用既有 `tianquan-shoubing-web:8080`。

每个动态目标 Service 使用当前稳定 Pod 选择器，新增独立 `18128/TCP` 集群内 HTTP 端口。Phase 2 先实现独立连接器和请求链校验，再确认这些 Service 的 EndpointSlice 指向已经打开新端口的就绪 Pod。本轮在 `release: stable` 的目标 Pod 打开连接器，其他版本保持该端口关闭。玉衡旧 `yuheng-admin:8080` 保留现有 HTTPS Service 和 `BackendTLSPolicy`，新 ClusterIP Service 只使用 18128 HTTP。四个 ReferenceGrant 各自只授权本 Namespace 的表内 Service 给租户 Route Namespace。三份 Cilium 策略新增来自 `reserved:ingress` 的 18128 TCP 许可。现有测试 Namespace 策略允许同组测试 Pod 访问各端口，附件在 18128 叠加针对带 Pod Namespace 标签的来源及列明的非 ingress 实体的 `ingressDeny`，利用 Cilium 拒绝优先级封闭直连。共享 ingress 身份须结合固定 Route 准入、专用 Namespace 写入限制及连接器请求校验。发布前审计所有叠加的 Namespace 和集群策略，并通过 Hubble 验证来源身份，检查主机本地流量的 Cilium 设置、内部 Pod 直连、旧 Listener 伪造头和旧端口旁路。 [现有测试网络基线](../../../../overlays/pve-test/shared/network.yaml) · [Cilium 拒绝策略](https://docs.cilium.io/en/stable/security/policy/deny/) · [既有跨 Namespace 许可](../../../../overlays/pve-test/shared/reference-grants.yaml) · [玉衡旧 Service 的 BackendTLSPolicy](../../../../overlays/pve-test/wave-b/admin-backend-tls.yaml)

| 场景 | 通过条件 |
| --- | --- |
| 正常链路 | 六条 HTTPRoute 各满足本代 `Accepted=True`、`ResolvedRefs=True`，新增 Listener `Accepted=True`、`Programmed=True`、TLS Secret 引用正常。访问租户根路径、配置、SPA 深链接、真实登录及 Portal 三个 API，核对目标 Service、请求头、最终 Host/issuer/redirect URI 和授权结果。 |
| 失败路径 | 未注册 Host、配置缺失、错误 revision、未知 Portal API、未知 OIDC ID、认证 Host 管理路径和错误方法分别返回合同内错误。向旧路由发送大小写混合、重复的三类入口头，从非授权 Pod 直连新 Pod/Service，尝试从其他 Namespace 挂载同一 Gateway，都不能绕过期望边界。 |
| 发布与流量边缘 | Apply 后等待控制器及数据面收敛，检查旧 Listener、旧 OAuth SERVICE token 与业务调用和此前相同。模拟 Config 已请求旧 revision 而部分 Route 已变更的窗口，服务从 Route revision 读取对应快照并按主规格收敛，避免根据当前候选版本误读跨版本配置。回滚以更高 revision 发布上一兼容配置内容，沿用稳定 Route 名，复测登录及真实 API。 |
| 重定向与预检 | 验证 GET/HEAD 302 的 `Location` 保留原查询编码且没有跨域和循环，包括 Wujie popup 的 `code/state/error`。确认四个已发布应用入口对应正确 Vite base，且 `OPTIONS` 和安全策略只允许注册的 app Host。 |

Phase 0 的附件用于离线渲染、静态路由矩阵和 API 结构检查。实际 Listener 共存、内部证书与信任链、Envoy 重定向与前缀重写行为、数据面收敛及 Cilium 实际流量策略由后续环境验收。Phase 1 的候选 Web 需要为 OAuth callback/popup 使用不含 query 的访问日志。Phase 4 同时核验 Gateway、Nginx 和应用日志，确保 OAuth `code`、`state`、完整查询串、Cookie 与 token 不入日志。 [现有 Portal Nginx 日志配置](../../../../../portal/nginx/default.conf)
