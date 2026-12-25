# Tenant ingress — Phase 1 交付回执

| 字段 | 值 |
| --- | --- |
| 阶段 | Phase 1：S02 最小修复、四应用固定路径构建、独立静态候选清单 |
| 状态 | Completed — 等待用户确认后才能进入 Phase 2 |
| 已批准契约 | [tenant-ingress-phase0-v1 / Approved](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase0/contract.md) |
| SDK 正式版本 | shared `0.1.10`；剑身 React SDK `0.1.4`（仅升级 shared 精确依赖） |
| SDK 源码提交 | [`7c7ace349a40903b41d3693360dbae1d872a6a7a`](https://gitlab.svc.internal.egon.top/stellar-enclosure/web-sdk/-/commit/7c7ace349a40903b41d3693360dbae1d872a6a7a) |
| 受保护发布 | [`web-sdk` dev pipeline 272](https://gitlab.svc.internal.egon.top/stellar-enclosure/web-sdk/-/pipelines/272)：成功 |
| 依赖来源 | 正式 Nexus npm-public HTTPS URL + 实际 SHA-512；四仓主工作区与隔离构建都执行干净 `npm ci` |
| 后继授权 | Phase 2–4 未开始；候选镜像构建/部署、旧入口切流和后端变更均未执行 |

## 1. 改动清单

### web-sdk

- `pageI18nSessionCache.ts` 将 lease、条目、清理与 24 条配额按 `[issuer, identityTenantId, subject, catalogScopeKey]` 哈希 scope 隔离。条目与写入租约均保持最多 60 秒。
- `pageI18n.ts` 在换身份、权限/角色变化、请求上下文失效和页面重新挂载时撤销相应 scope；普通失效不清除其他 scope。
- `gatewayAuthClient.ts` 在统一退出成功后，用此前已验证的主体同步清理其所有 scope；匿名调用没有全域删除权限。
- 公开接口 `clearPageI18nSessionCache(scope?: PageI18nSessionCacheScope): void`：无参保留调用兼容，行为为 no-op；需要明确 scope 才执行清理。既有四消费者没有未迁移的直接无参调用。
- 元数据包含 owner 定位信息、不可逆 binding 摘要、租约、序号及期限，不包含 Token、原始角色列表、权限集合或翻译正文。翻译条目仍使用现有缓存结构和大小上限。
- 新增/更新 cache、loader 和 OAuth 测试；清理旧 v1 缓存仅迁移一次。修复独立审查发现的旧 binding 哈希迟到、反向旋转新租约的竞态。
- shared/React SDK manifest、SDK workspace lock、内部发布脚本分别固定 `0.1.10` / `0.1.4`。

### 四个前端

| 仓库 | 固定构建 base | 构建改动 |
| --- | --- | --- |
| portal | `/portal/` | HTML 的 config/icon 绑定 `%BASE_URL%`；Vite 保留图标产出、取消根路径重复注入 |
| tianquan-jianshen-web | `/jianshen/` | 同上；移除 React SDK checkout 源码 alias，使用正式安装包；页头 Logo 显式使用 build base |
| yuheng-web | `/yuheng/` | 同上；新增仅注释的 `public/config.js` 构建占位；页头 Logo 使用 build base |
| tianshu-web | `/tianshu/` | 同上；页头 Logo 使用 build base |

四仓 `package.json` / `package-lock.json` 均升级 shared `0.1.10`；剑身额外升级 React SDK `0.1.4`。权限工具锁同步到上述 SDK 固定提交。正式锁只有根依赖声明及目标 SDK 条目变化，其余依赖版本、来源和完整性均保留。`yuheng-web/bun.lock` 未参与安装、构建或验收。

`VITE_BASE_PATH` 默认仍为 `/`，保留原根路径构建入口；本次完整构建验证的是四份固定路径候选。固定路径通过候选构建明确指定，子路径制品未用于旧根路径 Deployment。Portal 已有 `.gitignore`、`.superdesign/`、`docs/` 用户改动保留，未纳入本次改动。

### 并行静态候选

[候选说明及渲染命令](../../../candidates/pve-test/tenant-entry-web/README.md) · [清单](../../../candidates/pve-test/tenant-entry-web/web-path.template.yaml)

共 4 Deployment、4 ClusterIP Service、1 专用 Nginx ConfigMap、1 Cilium 静态入口许可，共 10 个对象。名称均为独立 `*-web-path`，selector 不与旧实例相交，现有 wave / 根 kustomization 不引用本目录。镜像必须另行构建为固定路径制品后填写真实不可变 Harbor digest，渲染器拒绝旧根镜像。

候选不挂载旧租户配置，静态 `config.js` 返回 `503/no-store`，等待 Phase 2 动态承接。Nginx 对 API 显式拒绝、SPA 深链返回 index，哈希资产使用 immutable 且不缓存 404。日志不记录查询串，避免回调 code/state 落入访问或错误日志。本阶段未构建候选镜像、未 apply 清单、未修改公开路由。

## 2. S02 专项验收

| 目标 | 结果 | 证据 |
| --- | --- | --- |
| app / env / namespace / tenant / issuer / subject 隔离 | PASS | cache 单测及同源 iframe |
| invalidate 只清当前 scope；重新挂载后仍正确撤销旧 binding | PASS | loader / cache / OAuth 回归 |
| 已验证身份的统一退出清多个 scope，保留另一用户与语言偏好 | PASS | OAuth 单测；真实 Chromium 双 iframe public SDK GET/POST logout 夹具 |
| 迟到哈希与 fetch 不能恢复已失效持久缓存，旧权限绑定不能旋转新 lease | PASS | 可控 SHA 次序回归、独立复现、Chromium 双 iframe |
| 同 binding 的多页并发继续共享有效租约，超时票据失效 | PASS | cache 并发/60 秒票据回归 |
| 24 条 quota 不跨 scope 淘汰；旧缓存迁移和损坏/满额/禁用存储降级 | PASS | cache / loader 回归 |

SDK 干净安装的全套检查：shared 179、React SDK 49、权限工具 153，共 **381 项通过**。其中 S02 相关三个文件 **90 项**通过；这些是上述总数的子集。类型检查、定向 ESLint 和 whitespace 检查通过。

- [完整 SDK 测试日志](sdk-full-test.log)
- [真实同源双 iframe 验证](sdk-frames-validation.json) / [可复现脚本](verify-sdk-frames.mjs)
- [23 项既有前端布局/路由测试](layout-validation.json)

双 iframe 测试使用正式 Nexus SDK 与本地签名/响应夹具，证明共享 sessionStorage 的清理与防迟到写边界。另一 iframe 既有内存请求仍可能完成，不能将持久缓存清理等同于所有独立页面立即清空 RAM UI。真实 Wujie 卸载、旧 Token 撤销及后续受保护请求的拒绝在后续阶段验收。

## 3. 正式发行、安装与 dist 证据

最初受控 tarball 仅用于隔离候选验证。发现现有 CI 拒绝 `file:` 来源后，未向正式四仓锁填入本地或虚构 URL；用户明确授权内部发行后，走原受保护 `dev` 流程发布并读回。正式锁全部使用真实 `npm-public` URL 和实际 SHA-512。

[GitLab 发行状态](sdk-ci.json) · [Nexus 双仓库及 tarball 核对](sdk-nexus.json) · [受控来源记录](sdk-package-receipt.json) · [包内容对比](nexus-payload-comparison.json)

hosted/public 的版本、gitHead、压缩包 SHA-512、包内 manifest 和 React 对 shared 的精确依赖均已验证。正式压缩包与本地受控压缩包的字节摘要略有不同，解包后的全部文件内容完全一致；正式锁采用实际 Nexus 摘要。

四仓主工作区及隔离构建均执行 Node 24 的干净 `npm ci --offline --ignore-scripts`，缓存预先用已下载且验证过的正式 Nexus tarball 填充，其他依赖严格使用原正式锁。没有使用旧 node_modules 或 bun 锁。隔离构建保持 source clean 和 `PINNED_COMMIT`，未推送四前端源码或触发其部署流水线。

[完整 dist 回执、锁摘要和文件摘要](dist-validation.json) · [严格 Chromium 静态路径检查](browser-validation.json)

| 应用 | config.js / 静态资源前缀 | callback | API 前缀 | 产物目录（仓库内，已忽略） |
| --- | --- | --- | --- | --- |
| Portal | `/portal/config.js`、`/portal/assets/` | `/portal/auth/oidc/callback/portal-path-v1` | `/portal/api/` | `portal/.generated/tenant-ingress-phase1/dist` |
| 剑身 | `/jianshen/config.js`、`/jianshen/assets/` | `/jianshen/auth/oidc/callback/jianshen-path-v1` | `/jianshen/api/` | `tianquan-jianshen-web/.generated/tenant-ingress-phase1/dist` |
| 玉衡 | `/yuheng/config.js`、`/yuheng/assets/` | `/yuheng/auth/oidc/callback/yuheng-path-v1` | `/yuheng/api/` | `yuheng-web/.generated/tenant-ingress-phase1/dist` |
| 天枢 | `/tianshu/config.js`、`/tianshu/assets/` | `/tianshu/auth/oidc/callback/tianshu-path-v1` | `/tianshu/api/` | `tianshu-web/.generated/tenant-ingress-phase1/dist` |

全部实际 index、favicon、JS/CSS 引用及 Router basename 已验证。3 个后台授权布局的 Logo 也实际载入并解码，未忽略错误根路径图片请求。四份 PKCE key 可同标签页并存，消费 Portal 只删自身事务。新产物没有旧 tenant ID / 旧 Portal 或守柄域名常量；四应用权限 policy/metadata 摘要与前一正式发行一致。各仓原根路径 dist 目录保留，候选副本按原 scanner 文件摘要逐项核对。

复现构建需固定 Node 24、正式 lock、干净 SDK 工具提交与已校验 contract JAR。为保持 producer clean，使用隔离源码 checkout，设置：

```sh
# 在各应用的干净候选 checkout 中，base 取上表对应值。
VITE_BASE_PATH=/portal/ \
PAC_SDK_DIR=/absolute/pinned-web-sdk \
PAC_TOOLCHAIN_LOCK="$PWD/permission-toolchain.lock.json" \
PAC_CONTRACT_ARTIFACT=/absolute/verified-permission-contract.jar \
PAC_BUILD_ID=tenant-path-phase1-rebuild \
npm run build
```

`dist-validation.json` 和 `artifacts/<repo>/` 保留本次精确源码提交、锁、命令日志、scanner 记录及 manifest；不依赖未记录的本地源码 alias。

## 4. 范围核对与 CI 调度过程

- 69 个既有 pve-test overlay 文件摘要保持基线，四个 Phase 2 后端仓库 HEAD/工作区状态保持基线。[离线边界检查](candidate-validation.json)
- [候选 Nginx 8 项本地检查](nginx-validation.json)：配置503/no-store、API拒绝、资源缓存与404、点文件、回调深链及查询串日志保护。
- GitLab Job 635 因 CI Pod 请求余量不足而调度超时，未进入 SDK 脚本。使用原生服务精确重试为637；仅将本次637和636临时CI Pod的build request由2Gi调为1536Mi（UID/resourceVersion保护，先服务端dry-run，limit6Gi/helper64Mi保持）。两个Pod完成后已清理，最终共享Runner仍为原2Gi/6Gi/64Mi。业务Pod和路由没有调整。[运行回执](ci-runtime-final.json)
- SDK 提交已按用户授权推送内部 GitLab；未向 npmjs 发布。四前端和候选清单保持未提交、未发布、未部署，供本阶段审核。

## 5. 进入 Phase 2 前需确认

1. **域名 issuer 的 SDK 校验兼容**：当前 OAuth client 接受无尾 `/` 的 origin issuer，但权限快照要求 `new URL(issuer).href === issuer`，会补 `/` 而拒绝此值。浏览器报告显式标记 `phase2ContractStatus: BLOCKED`。Phase 2 必须把这一最小兼容修复纳入边界，并保持 JWT `iss` 字符串精确比较；本阶段未扩展 S02。授权布局资产测试单独使用合法 path-issuer 夹具，没有把它充当 origin-only 契约成功证据。
2. **精确 standalone 路由**：剑身、玉衡已有 `/<app>/auth/standalone/<registrationId>`，当前批准模板会命中 `/auth` 拒绝规则。建议 Phase 2 契约修订时只增加两个固定注册 ID 的精确允许项。
3. **天枢 SPA `/apps` 冲突**：前端深链接是 `/tianshu/apps`，当前目标模板却将其发给 Java。API 实际为 `/tianshu/api/v1/tianshu/apps`。建议仅在新 Host 删除有冲突的旧别名转发，保留旧 Host 行为，并核查是否还有真实消费者。
4. **瑶光头像契约**：后端仍生成旧 Host 根 API 绝对 URL，并约束旧数字路径 issuer。Phase 2 要适配 Portal 新前缀的返回 URL/issuer 绑定，并保留旧入口兼容。
5. 真实动态配置、守柄 SSO/撤销、Wujie 生命周期、多副本、Cilium Header 与双租户安全负向不属于本阶段的运行验收。静态候选镜像与集群 readiness 也尚未验收。共享 Runner 请求基线未改变，后续发布仍可能遇到同类容量等待。

**Phase 1 到此停步，等待用户确认。上述后继项未实施，也不据本阶段回执直接切流。**
