# Tenant ingress Phase 2 交付与验收记录

验证日期：2026-12-02，展示时区 America/Puerto_Rico。范围是用户明确批准的 Phase 2，依据消息 `msg_01a235ab-d64f-77d2-8650-4f5658c0857f`。Phase 1 已批准。Phase 3/4 尚未获得实施授权。

Phase 2 源码及隔离验证已交付；完整环境验收仍有待验证项。最终 Spec 结论为 **PARTIAL — Spec requirements are unmet or unverified**，原因是表中明确列出的真实代理、网络和运行环境证据尚未执行。不能把源码/单测/本地浏览器与 PostgreSQL 夹具等同线上切流通过。

## 有效契约、计划与修订

- [contract.md](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase0/contract.md)、[routes.md](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase0/routes.md)、[httproute.template.yaml](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase0/httproute.template.yaml)，修订 `tenant-ingress-phase0-v1 + phase2-compat-v1`。
- [集成计划，模板版本 6](../../../docs/egon/plans/2026-12-02-04-18-tenant-ingress-phase2-integration.md)、[公共 Starter 执行记录](../../../../tianquan-shoubing-service/docs/egon/plans/2026-12-02-04-15-tenant-ingress-phase2-core.md)、[剑身委派补充](../../../../tianquan-jianshen-service/docs/egon/plan/2026-12-02-tenant-ingress-phase2-rbac-proof.md)。
- 用户指定的三项修订全部纳入：origin-only canonical HTTPS issuer；剑身/玉衡两个精确 GET/HEAD standalone 入口，保留 `/auth` 泛拒绝；新 Host `/tianshu/apps` 归 SPA，真实 API 保持 `/tianshu/api/v1/tianshu/apps`；头像新 `/portal` 前缀和同身份租户隔离。源码中实际天枢 API 调用走 `/api/v1/tianshu/apps`，未发现需要新 Host 旧 Java 别名的真实消费者。旧 Host 原 overlay 未改。
- 实现澄清：旧 SERVICE 调用与新 HUMAN USER proof 采用有限精确委派，权限快照保留真实 USER issuer；feed 只增加既有精确内网 HTTP Service 的例外；严格审计确认失败保留 `503 OAUTH_AUDIT_DELIVERY_UNAVAILABLE`。这些修订保持原身份、撤销和审计边界。

## 仓库交付与提交边界

精确提交路径、父提交和剩余状态记录在 [repository-delivery.json](repository-delivery.json)。后端和登录 A 按仓库本地提交；SDK 按批准的受控流程发布到内部 GitLab/Nexus。其他后端未推送。

| 仓库 / Step | 最终改动 | 状态与证据 |
| --- | --- | --- |
| web-sdk：origin issuer | canonical origin-only 权限快照校验，JWT iss 仍精确比较；shared 0.1.11，React SDK 0.1.5 | 提交 `6322918b6d8f633e963deafa42e1bb82f2827df3`；内部 dev 流水线 273 成功，392 项测试通过；[发行回执](sdk-package-receipt.json)、[独立 Nexus 回读](sdk-nexus.json)、[payload 比较](nexus-payload-comparison.json) |
| tianquan-shoubing-web：登录 A | 仅 TenantLoginPage 与测试，支持 `/login` 和精确旧数字 Realm 路径；action 必须当前页、CSRF 必填 | 11 项测试、typecheck、所改文件 lint、auth-assets 构建通过；本地提交 `d31f62a3b6cac838bba8b47f35d751f1145853ce` |
| tianquan-shoubing-service：Starter | 18128 前置上下文、不可变材料、5s 对账、15s monotonic 租约、3s 读取预算、验签后 guard、有限 authority 委派 | `92e283713ae4799c262c6777cb3cd9087b54db39`，44 路径，72 项通过；最终 JAR SHA-256 `043f57f2a1a608230dedc327c692d4d2653a0075ff4a9969b13413adf6c391b4` |
| tianquan-shoubing-service：Admin | origin issuer/原 Realm 并行，SAS 根协议、登录/同意/退出、Portal profile、精确 PUBLIC USER client 与 authority、原 AAD/密钥、18128 | [Admin 验证记录](../../../../tianquan-shoubing-service/docs/egon/phase2-shoubing-verification.md)，最终 115/115，加 38/38 关联复验；`ae4506413f065f313ac526a18c30e5014550f4cb`，41 路径；修复副本漏读撤销的主库确认与 Portal 按可信快照选择验签 Realm |
| tianquan-jianshen-service：RBAC | SERVICE tuple 与 HUMAN proof 分离，真实 RSA 验签、同 Realm、client/audience/tenant、撤销与审计；后台快照保留合法 issuer | `51aa9f771029c4e8f8f39c75c79cf316ff508ac9`，7 路径；最终 15 Starter + 54 Admin 通过，含下一行的 12 项 |
| tianquan-jianshen-service：Portal/connector | 已验证请求固定上下文进入目录；只列启用且有 issuer binding 的应用；保留原 facts/catalog 再检查；18128 原始连接事实 | 目录 8、security chain 2、connector 2 项均通过，包含于上述最终 69 项；本地提交 `09102b0fe1542cd401d32a2417ef40261d11461a` |
| tianshu-service | 单一公开 config.js、SERVICE-only feed、PRIMARY 同事务读取、范围先于限量、两永久技术表、受管升级、独立 info 状态 | `7c970dd4aee4ad3ff86894c2a895536b72729b7f`，27 路径；真实 PG 66 通过/2 历史跳过，最终 JAR 接入 8/8；[天枢记录](../../../../tianshu-service/docs/egon/phase2-tianshu-verification.md) |
| yuheng-service | 18128 原始连接适配、显式 NONE/拒 RemoteIpValve、保留原错误封装与 HEAD/no-store | 最终 JAR 上 3 项真实双连接器/拒绝配置/错误响应测试通过；本地提交 `d1df6150e51ba35241eb5cce69cb7cdbc55472c3` |
| yaoguang-service | Portal 前缀 URL、USER 绑定、tenant + identity tenant + subject + file ID 查询约束；旧 URL 保留 | `13c24c8f5b0870c2f4fb5353924b161c4fdc0b16`，15 路径，最终 JAR 上 10/10；[头像记录](../../../../yaoguang-service/docs/egon/phase2-avatar-verification.md) |
| portal | 精确新旧私有头像路径，认证 Blob 读取、异步取消和 URL 释放，跨源受保护地址显示占位 | 7 项测试、typecheck；与 Phase 1 修改一并留在主工作树待审 |
| portal / 剑身 / 玉衡 / 天枢四前端 | package、lock 与 permission toolchain 绑定真实 Nexus 0.1.11 / 0.1.5；保留 Phase 1 固定路径行为 | 四次 strict npm ci、PINNED_COMMIT 构建与浏览器成功；[dist 回执](dist-validation.json)。四仓主 HEAD 未变、未提交 |
| platform-deploy | 三份契约及校验元数据、Phase 2 证据、独立后端候选说明与持久化候选 | [后端候选说明](../../../candidates/pve-test/tenant-entry-backend/README.md)；未引用入旧 overlay、未 apply |

内部发行使用了 Phase 1 同样的临时 CI Pod 调度流程：638/639 的具体 UID/RV、dry-run 和 build request 从 2Gi 调至 1536Mi 的回执在相应 `ci-pod-*.json`。6Gi limit 和 helper 未变，两任务均成功且由 Runner 清理。没有改 Runner 全局或业务工作负载。 [流水线读回](sdk-ci-final.json)

## 核心验收矩阵

| 项目 | 实现与隔离验证 | 最终要求状态 / 环境边界 |
| --- | --- | --- |
| T04 登录 A 并行 | 原生 POST action/currentPath/数字 Realm/CSRF，11 项；SAS 实际 Spring Security MockMvc 链覆盖新 origin Discovery/JWKS/login/PKCE/iss/token/UserInfo/SSO/改密/退出/撤销；旧 SERVICE client-credentials 及 Realm/权限元数据回归 | **Runtime unverified**：真实浏览器→Gateway→SAS、popup/iframe、真实 SSO 退出与环境旧 SERVICE 换票未执行 |
| T04 origin issuer 与普通 API | SDK origin-only 正反测试；真实 RSA USER proof→旧 SERVICE transport→新 HUMAN 权限快照，原 issuer 连续性校验仍保留；四正式 dist 在 Chromium 发出带 Bearer 的固定前缀 API | **Runtime unverified**：浏览器 issuer 和业务响应为本地拦截夹具，不能断言真实权限页面可用 |
| T05 连接器隔离 | Tomcat 实际双 socket 捕获 Connector 对象、raw Host、peer；18128 默认关闭；启用要求显式 NONE，拒 RemoteIpValve/端口冲突；公共 filter 在旧口拒保留头/新 Host | **Runtime unverified**：Cilium socket peer CIDR、node-local/绕过路径、真实网关与 Service/EndpointSlice 未测试 |
| T06 显式拒绝 | 原始 Host/三头重复或格式错误 400；未知/停用 Host 404；停用 app 403；跨租户/错误 issuer/audience/app 403；无效 Bearer 401；材料/版本/租约不可用 503。测试覆盖不回默认租户及 no-store/HEAD | 本地组件和真实签名检查 **Satisfied**；真实代理的三头覆盖、物理来源联合验证 **Runtime unverified** |
| T07 一致 JS | 两独立本地 store 的同 Host/R 输出逐字一致；缺 R/摘要错/过期 503，无 latest；config GET/HEAD 安全转义、无 Cookie/secret；实际公开读取依赖只读本地 map | 本机验证 **Satisfied**；真实多 Pod 与滚动副本 **Runtime unverified** |
| T07 故障注入 | 无通知仍 5s reconcile；主库不可确认/控制面失败不自续租；响应迟到按请求发起 monotonic +15s 截止；较旧 fence、乱序和旧 R 不复活；真实 MP/ShardingSphere/PG 验证 PRIMARY、范围与上限、升级重试 | 算法和隔离数据库 **Satisfied**；真实断网/EndpointSlice/preload ACK **Runtime unverified** |
| 头像双入口 | 新 URL 带 `/portal`，旧 URL 保留；不同 identity tenant 同 subject 返回 404 且不触发 S3；Portal 新旧 Blob 访问及清理测试 | 本地 **Satisfied**；真实数据库/S3/网关联合访问 **Runtime unverified** |
| Phase 1 保留 | [preservation.json](preservation.json)：54 份源/候选文件、69 份旧 overlay、四份 Phase 1 dist 全部 hash 一致，四前端 HEAD 未变 | **Satisfied** |
| Phase 3/4 红线 | 无 YAML 管控/租户/client/admin 开通写入、业务 Outbox 发布器或 K8s Route 发布器；无环境 DDL/Route/应用部署或切流 | **Satisfied** |

## 可复查命令和证据限制

保存的构建日志仅去掉终端行尾空白，原日志保留于隔离构建目录。全部使用实际工具退出状态检查，具体参数见各仓执行记录和 `parent-test-results.json`。最终公共 JAR 见上方 SHA，所有消费者已经针对该依赖编译/执行。

```sh
# 从 Stellar-Enclosure 根目录
node platform-deploy/tools/verify_contract.mjs --output /tmp/tenant-ingress-phase2-schema-validation.json
uv run --cache-dir /private/tmp/stellar-phase0-uv-cache --offline --with jsonschema==4.26.0 --with pyyaml==6.0.4 python platform-deploy/tools/verify_routes.py --output /tmp/tenant-ingress-phase2-route-validation.json
# 精确回放历史保留断言时，指向当时的工作区快照
python3 platform-deploy/tools/verify_preservation.py --workspace "$PHASE2_WORKSPACE_SNAPSHOT" --output /tmp/tenant-ingress-phase2-preservation.json
python3 .agents/skills/stellar-enclosure-coding-writing-plan/scripts/validate_plan.py --strict platform-deploy/docs/egon/plans/2026-12-02-04-18-tenant-ingress-phase2-integration.md
```

保留检查按原始 `baseline.json` 逐项核对，包含当时的候选渲染器文件。重构后的当前工作树仍可执行契约与路由检查，历史保留检查需要当时文件版本。

29 项 Schema/语义检查、204 个路由模型用例和 12 HTTPRoute 及相关 Gateway/Service/Grant/Cilium CRD 形状通过。离线 CRD 不等于 API Server admission/全部 CEL，HTTP 模型不等于 Envoy 观测。 [route-validation.json](route-validation.json) · [schema-validation.json](schema-validation.json)

浏览器入口使用 `node platform-deploy/tools/verify_frontend.mjs --phase 2 --output /tmp/tenant-ingress-phase2-browser-validation.json`，`STELLAR_PHASE2_DIST_MAP` 指向四个隔离正式构建或四仓 `.generated/tenant-ingress-phase2/dist`，`STELLAR_PHASE2_PLAYWRIGHT_ROOT` 指向有 Playwright 的工作区，Chrome 为本机 Chrome。脚本本地生成 RSA 密钥和 token，验证 PKCE/ID Token/JWKS/iss；API 503 是主动夹具响应，不是线上错误。天枢公开登录文案用本地 bundle。该宿主 Chrome 对 Playwright 合成跨源 302 挂起，已以不含应用的最小实验复现；fixture 以授权页 `location.replace` 完成导航，真实 302 代理行为仍属环境验收。 [browser-validation.json](browser-validation.json)

SDK 全量首次运行有两项 UI 5 秒超时；在相同源码和超时阈值下限制并发 `--maxWorkers=2` 后通过。守柄 Admin 全量有一项基线已有失败：862 中 849 通过、12 跳过、1 失败（IdpStatelessSchemaContractTest 的旧 10 项清单断言实际 11），独立 `git archive f409315` 已复现。未改无关断言，未宣称全量全绿。天枢的 2 个跳过是历史专用升级环境开关未启用，本次 ingress PG/PRIMARY/升级均实际执行。

## Parent 最终 Manual Checks

适用范围为集成计划的 Portal URL、剑身目录/连接器、玉衡连接器/错误体、候选文件与证据；共享/OAuth/天枢/瑶光各自的全部逐项矩阵在链接的仓库记录中，不能由此表替代。所有 PASS 只确认本阶段获授权的源码与隔离检查，运行环境限制在验收矩阵单列。

| ID | 适用性 | 状态 | 具体证据与判定 | 遗留/所需动作 |
| --- | --- | --- | --- | --- |
| MC-ARCH-001 | Applicable | PASS | PortalDirectoryService/Endpoint 保留 Admin 原结构；Tomcat 适配在 Admin，不向 starter 添加容器依赖 | 无 |
| MC-REUSE-001 | Applicable | PASS | 复用 TenantIngressRequestContextVO、PrincipalGuard、既有 facts/catalog 和 Gateway 错误 VO | 无 |
| MC-DEP-001 | Applicable | PASS | 三后端 POM 无修改；前端仅升级批准的内部 SDK，正式 Nexus/锁已核验 | 无 |
| MC-NAME-001 | Applicable | PASS | 两 Configuration、PortalDirectoryService/Endpoint 按职责命名；无普通实体伪装 record | 无 |
| MC-VALID-001 | Applicable | PASS | 原始输入由共享边界校验；directory overload 校验可信 tenant/app/kind/audience 后才读 facts；URL helper 精确匹配原始字符串 | 无 |
| MC-MODEL-001 | Applicable | PASS | 传递已有不可变上下文；Service Lombok 注入；无可变新业务 DTO | 无 |
| MC-CONVERT-001 | N/A | N/A | 无新跨层数据 Converter，既有 ResultRecord/目录投影沿用 | 无 |
| MC-LOG-001 | Applicable | PASS | 新 Configuration、Endpoint、Service 使用 Slf4j；无 token/query/secret 日志新增 | 无 |
| MC-BEAN-001 | Applicable | PASS | 明确 Configuration/Bean/Service 名；Service RequiredArgsConstructor(onConstructor_ = Autowired)；Endpoint 为显式 new 的 filter，无 Spring 构造注入 | 无 |
| MC-UTIL-001 | Applicable | PASS | JDK、已有 Spring/Tomcat/Jackson；无通用依赖新增 | 无 |
| MC-JSON-001 | Applicable | PASS | Gateway 原 body writer 保留 code/message/timestamp/exposure VO，HEAD 空体；Jackson 栈未变 | 无 |
| MC-TIME-001 | Applicable | PASS | 既有 Instant 到期值和 UTC timestamp 保留；目录过期与前后事实检查测试通过 | 无 |
| MC-CONFIG-001 | Applicable | PASS | 默认关闭，明确 NONE，旧 profile/69 overlay 字节不变；候选 YAML 除两路由外对象一致 | 环境启用前确认真实 peer CIDR/credentials |
| MC-PATTERN-001 | Applicable | PASS | 共享 Source SPI、薄容器适配、既有 facts/catalog 再检查与单一纯错误体序列化 | 无 |
| MC-SCOPE-001 | Applicable | PASS | 精确路径提交；四前端与 Phase 1 候选保留；54+69 文件及 4 dist hash 检查通过 | 后续阶段另行批准 |
| MC-TEST-001 | Applicable | PASS | Portal 7+typecheck、剑身最终69中12项、玉衡3项；正式包四构建、浏览器；失败/跳过已逐一列明 | 真实环境项不由本地测试替代 |
| MC-BLOCKER-001 | Applicable | PASS | 获授权的本机实现检查无未解阻塞；上述环境证据未执行且最终Spec判定PARTIAL | 在后续授权阶段执行运行验收 |

## Parent 十条 Java 字面规则

| Rule | 适用性 | 状态 | Diff / 验证证据 | 遗留/所需动作 |
| --- | --- | --- | --- | --- |
| 1 | Applicable | PASS | Configuration/Service/Endpoint 对应基础设施角色；未新增普通业务模型 | 无 |
| 2 | Applicable | PASS | raw transport、共享 filter、JWT guard 各管其边界；目录验证自己的 tuple；前端原字符串严格校验 | 无 |
| 3 | Applicable | PASS | Service Lombok；既有不可变 VO；无新实体/Converter | 无 |
| 4 | Applicable | PASS | 显式 Bean 名、Slf4j、Lombok Autowired 构造；Endpoint 显式构造由 Bean 方法提供 | 无 |
| 5 | Applicable | PASS | JDK 与既有 Spring/Tomcat/Jackson 类型，无新工具依赖 | 无 |
| 6 | Applicable | PASS | 原 Jackson/ResultRecord/GatewayAdminErrorVO；无持久化新 enum 或 ordinal | 无 |
| 7 | Applicable | PASS | 共享 default-off 属性；启用要求 NONE；旧环境文件保持字节一致 | 无 |
| 9 | Applicable | PASS | 复用共享 Source SPI 和容器适配策略；简单目录元组重载无额外框架 | 无 |
| 10 | Applicable | PASS | 继续 java.time.Instant 与原 credential 到期；没有 java.util 日期新增 | 无 |
| 11 | Applicable | PASS | 保持三层与组件方向；parent 无新持久化/业务 Event；天枢技术表及受管 DDL 在其原分层记录独立审查 | 无 |

## 进入 Phase 3 前的确认点

1. 后端本次仅本地 source commit，公共 Starter 0.0.1 仅安装到本机 Maven 并以 SHA 固定验证；未发布后端 Maven/镜像。后续需按依赖顺序受控构建、发布并重新绑定 deployment qualification/digest，不能让干净 CI 继续取旧同版本 JAR。确定各环境的 tenant/Realm、PUBLIC client/完整 callback、SERVICE caller/source、USER audience、delegated-users 和权限目录 artifact/policy/manifest digest。当前源码不会根据入口头开通这些事实。
2. 以天枢候选拓扑先完成受管升级再启动新 Admin/Worker；入口关闭也需要新 schema。两份历史拓扑指纹切换后旧二进制不能直接冷启动回滚，协调窗口和恢复方案必须确认。
3. Phase 3 只在获授权后增加 YAML 管控、desired/不可变发布材料与业务 Outbox 开通；当前没有写入器，因此没有可从生产自动续租的正式入口材料。
4. 真实 peer CIDR/Cilium/EndpointSlice、Pod 预加载 ACK、实际 HTTP 302、popup/iframe、双租户 DB/S3/真实 SERVICE 及权限页面由后续环境验收关闭。任何缺项均不得宣称已可切流。

## 验证脚本与临时材料归宿

Schema、路由、浏览器、dist 收集、保留检查、Nexus 回读及锁更新脚本已迁入 [tools](../../../tools/README.md)。本目录保留历史回执和固定 CRD schemas。发布/CI Pod 一次性变更脚本没有加入仓库，保存脱敏 JSON 回执。已删除上述本机一次性变更/生成脚本；隔离 checkout 是已完成构建的复查输入，不是常驻服务。所有自建 PostgreSQL 夹具已关闭。仓库 scripts/work 无本轮未确定归宿脚本。

SDK 本次已内部发布；其他应用没有部署，环境数据库未迁移，Route/旧 overlay 未修改。四前端 Phase 1/2 待审改动与旧构建产物保留。到此停在 Phase 2。
