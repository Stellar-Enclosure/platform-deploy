# Phase 0 同源存储排查

范围：`web-sdk/packages`、`portal/src`、`tianquan-jianshen-web/src`、`yuheng-web/src`、`tianshu-web/src`；另核对守柄服务端 Cookie 和 Wujie 实际运行模型。测试夹具中的存储调用不算产品状态，但作为后续回归依据。结论为当前源码/锁文件/已有发布记录的静态核查，未启动浏览器验收。

## 1. 结论和必需处理

**当前不能标记“同源无互相覆盖”PASS。** 发现两个具体问题：

- **S01 / PKCE：阻止首个同源发布。** 现四应用常规导航都使用 `stellar.public-oauth.v1.tenant-a`。改成同Host后同一顶层标签页共享 sessionStorage，登录写入/退出删除会影响另一应用的待完成事务。固定新的不同 registrationId（portal/jianshen/yuheng/tianshu-path-v1），旧Host保留原ID。无需新增前端租户分支，精确回调与服务端 client 登记同步调整。
- **S02 / i18n：需最小 SDK 隔离修复。** 条目内容按完整权限绑定隔离，但 lease、清理和24条配额为同源共享命名空间。任一 SDK client invalidate/clear 会清其他应用翻译缓存，额外冷请求和迟到写入失效。未发现因此读取其他租户/身份数据，仍不满足“互不覆盖/互相清理”的要求。用户已明确批准 Phase 1 按本修复合同处理，不能扩展为其他 SDK 重构。

S02 修复合同：保持现有公开读取格式和60秒上限；v2存储命名空间由 `[issuer,identityTenantId,subject,catalogScopeKey]` 的哈希确定（catalogScope含app/environment等），lease、条目枚举/淘汰/clear必须使用同scope；失效只清当前身份scope。Portal统一SSO退出显式清当前已验证身份所拥有的全部私有scope；配置变更/角色变更清相关scope；旧v1私有条目首次迁移清理一次，绝不迁移Token。无身份时不得全局逐前缀删除其他客户端的当前scope。新增scope metadata不含Token/正文，必须在退出同步移除，过期租约阻止在途结果回写。不得把失效函数默认行为保留为清全域，再宣称已隔离。最小API/实现改动与正式包版本在 Phase 1 开始时据源码确定并接受专项审查。

语言偏好刻意共享、同一业务对象恢复信息刻意复用不是授权泄漏；如下表单独声明。两个不同租户Host仍由浏览器Origin隔离，同一Host的不同路径不提供安全沙箱。

## 2. 使用点清单

以下源码路径相对工作区根；同一文件中的所有读取/写入/枚举/删除均归入该行。

| ID | 使用点/证据 | 存储、键与边界 | 生命周期/退出 | 结论 |
| --- | --- | --- | --- | --- |
| S01 | `web-sdk/packages/stellar-enclosure-web-shared/src/auth/gatewayAuthClient.ts:93,109,129-133,316-338,500-518` | sessionStorage `stellar.public-oauth.v1.<registration.id>`；仅键id，payload有registration binding、redirectUri、state/nonce/verifier、returnTo和5min期限 | 普通登录写；消费、过期、失败删；clear枚举自身配置ID删除；popup/iframe事务在内存 | BLOCKED until registration IDs独立；payload严格校验仍在，不是跨租户Token互换 |
| S02 | `web-sdk/packages/stellar-enclosure-web-shared/src/i18n/pageI18nSessionCache.ts:4-15,21-40,43-96`；`.../auth/gatewayAuthClient.ts:123-133` | sessionStorage `stellar:page-i18n:v1:lease`及前缀+SHA256(permissionBindingKey,pageCode,locale)；60秒/80KiB/24项；permissionBindingKey含issuer、subject、tenant/app scope、角色/权限版本 | 任意client invalidate/clear删除整个前缀；新lease阻止旧在途写入；全域配额可能淘汰别app | BLOCKED for完全无互扰；修v2 scope lease/clear/quota，保持权限新鲜度 |
| S03 | `portal/src/bridge/tianshuLocale.ts:1,25-32,63-75,86-106` | localStorage `stellar.portal.tianshu.locale`；Origin范围语言偏好，无凭据 | 启动读，成功切语言后写；退出保留 | intentional shared preference；不扩成授权/身份事实 |
| S04 | `tianshu-web/src/i18n/AdminI18nProvider.tsx:16-23,146-157`；`.../portalLocale.ts:1-15` | localStorage `tianshu.admin.locale`；优先读Portal bridge；Wujie实际用宿主Origin | 成功加载语言包后写；退出保留；与Portal键不同 | 不覆盖S03；嵌入语言联动和同Origin standalone偏好共享为预期 |
| S05 | `tianquan-jianshen-web/src/features/registration/activationIntent.ts:9-37`；`ManifestVersionsPage.tsx:22-58,86-94` | sessionStorage `egon.permission-activation.`+encoded JSON([issuer,subject,catalogScopeKey])；值为operationId/修订/恢复信息，不含Token | 提交前存，明确结果后删除，UNKNOWN保留；退出不删；不自动执行，需已认证手工查/重试 | 同一身份同scope恢复为同一业务意图；新issuer不自动读取旧记录。迁移前处理UNKNOWN或用服务端历史；不得全量删恢复记录 |
| S06 | `portal/src/auth/portalAuth.ts:59`、`portalApplications.ts:27`、工作台provider；剑身/玉衡AuthContext与QueryClient | 内存，Portal key issuer\|subject\|tenantId及epoch，资源/权限缓存带授权上下文；Token在SDK ResourceSession内存 | 换身份/退出invalidate，Wujie teardown按session/app移除；无自动跨标签页共享 | 不是WebStorage碰撞；Phase4验迟到请求、旧实例、查询失效 |
| S07 | `yuheng-web/src` 持久调用排查 | 无应用自有local/session/cookie操作；消费SDK S01/S02 | SDK以及React Query失效 | 受S01/S02整改影响；不能因为本仓无setItem就标整体PASS |
| S08 | `tianshu-web/src/i18n/AdminI18nProvider.tsx:84`、`web-sdk/.../permissions/permissionSnapshotCache.ts:18` | 消费S02；内存权限cache按epoch与完整binding隔离 | 授权/身份变化时失效；不持久化权限集合 | 保持fresh授权检查，不借本方案添加长期权限缓存 |
| S09 | `tianquan-shoubing-service/.../oauth/service/impl/OAuthBrowserInteractionComponent.java:60,120-158,326,409-456` | `__Host-idp-binding`；`__Host-idp-{authn,interaction,csrf,portal-logout,logged-out}-<issuerHash16>`；host-only/Path=/Secure/HttpOnly/SameSite=Lax | binding8h退出保留；交互CSRF5min；authn按事实；退出提示1min读后清；logout清realm前四项并服务端撤销 | 同租户authHost跨app共享是SSO；不同租户authHost不可Domain扩域；旧issuer/cookie保持原宿主并行 |
| S10 | `web-sdk/.../api/httpClient.ts:57-79`、`auth/gatewayAuthClient.ts:403-425,433-440,543-615` | 普通API/token/JWKS不带Cookie；统一logout include；授权postMessage类型固定`stellar.public-oauth.code.v1` | 校验窗口/Origin/state/issuer；只回传一次 | 消息不是跨tab退出总线；不得宣称所有standalone旧tab立即清空UI，后续API须因撤销失败 |

## 3. Wujie与过渡部署

- `portal/package-lock.json`固定Wujie 2.1.0；`portal/src/lifecycle/WujieChild.tsx:388-398,414,452-470`使用宿主Origin空白页及明确resourceContext；依赖`wujie/esm/iframe.js:676-714,955-991`采用srcdoc/宿主真实URL。虚拟子应用location或instanceName不是Storage隔离边界。
- localStorage同Origin跨标签页共享；sessionStorage同Origin、同顶层标签页内iframe共享。直接独立打开不同标签页的sessionStorage通常分开，不能用其通过结果替代Wujie同tab测试。
- 旧`portal.test…`、`jianshen.test…`等是不同Origin；与新`test1…`并行不会自动共享存储，不迁移旧Token/PKCE。若同Host临时有root/prefix两代，registration ID还须包含代际；普通导航本轮固定`*-path-v1`，旧root保持`tenant-a`。
- 范围源码扫描未发现自有 IndexedDB、Service Worker、CacheStorage、cookieStore、document.cookie 写读，亦未发现 BroadcastChannel/StorageEvent 跨tab退出监听。Cookie另外按服务端代码检查，未将无JS cookie误认为无cookie。
- 有意共享的偏好不按tenantId追加键：tenant已由Host隔离；不同用户使用同浏览器偏好是保留行为。无用户资料/私有翻译正文写入localStorage。

## 4. 依赖证据与后继验证

四个npm锁均指 shared SDK 0.1.9且integrity相同，发布归档 `platform-deploy/evidence/pve-test/2026-12-01-idle-requests/sdk-nexus.json` 的gitHead为`ea97edf94db388062989813af4a046b5283c77e3`。本机四个node_modules仍为0.1.8；玉衡存在旧bun.lock(0.1.0)。Phase1必须正式npm lock安装，不能把当前node_modules/dist当作线上0.1.9的运行证据。若发布整改SDK，四消费者统一正式版本/完整性校验。

Phase1最小测试矩阵：

1. 同一个top-level Origin的四应用各写PKCE；A消费/退出不删B事务；旧root代际并行；popup/iframe内存事务保留原窗口校验。
2. i18n A/B不同完整权限scope；A刷新/Token失效不清B；全局退出仅清该身份全部scope；切用户/租户/角色时无旧数据命中；迟到响应不能回写；跨scope quota不淘汰B。
3. S03/S04故意共享偏好保留；Wujie换语言和独立页同源行为符合约定。
4. S05 UNKNOWN结果在旧入口保留，新issuer不自动重放；恢复重试仍验证目标scope/revision。
5. 登录/退出后Auth Cookie的Host、Path、SameSite属性；新旧authHost不共Cookie；已过期/已撤销Token的旧standalone tab下一请求拒绝。
6. Storage不可用、满额、损坏、清空降级正常请求；不写Token/权限到storage。

当前判定：**审计已完成；S01/S02是待整改与验收门槛，尚未获得运行PASS。** S01通过配置处理；S02已获用户批准纳入Phase1的最小SDK改动，不在Phase0实现。
