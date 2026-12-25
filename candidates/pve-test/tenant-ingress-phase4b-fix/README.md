# `pve-test` Phase 4B-Fix 候选与预检

本目录叠加此前已审的 [B1.5 stable 复用渲染](../tenant-ingress-phase4b15/README.md)。原五个后端 stable 和原 Service 端口继续使用，独立增加四种静态前端及一个玉衡 publisher。守柄与剑身使用同进程 18443，复用五个当前 Pod 和原池。资源规划每 Pod 追加 20m／64Mi。剑身固定 infra02、worker01、worker02，守柄固定两个 worker，静态 Pod 由硬反亲和分布到 infra02／worker02。

`10` 增加两个 Cilium 18443 规则，只有允许的 namespace＋ServiceAccount＋应用＋stable＋候选标记才能进入。`21` 增加两份 18443 专用 ClusterIP。入口工作负载沿用现有 18128/18129 和 PEM bundle，旧端口只保留原职责。`20` 和 `promotions/` 共同含 stable 与兼容角色，`40` 只使用 JSON Patch CAS，`60` 是业务输入。渲染结果没有 Secret 对象。

## 保护参数与阶段

复制 [参数模板](parameters.template.json) 到工作区外的实际 0700 目录，文件 0600。填入确切 context、真实封存镜像引用与预计 artifact SHA、业务与 Secret **引用名称**。原生主体和生产者回执也只存在于保护输入或结果目录。运行凭据、证书私钥和 bearer 存既有 Secret 投影，禁止放入 `SPRING_APPLICATION_JSON` 或提交渲染输出。

| `provisioningPhase` | 输入与投影 |
| --- | --- |
| `STRUCTURAL_ONLY` | `catalogGateExpiresAt` 与 `catalogProfile` 均空。允许结构夹具主体，显式关闭天枢 provisioning。可对实际 digest 做 API admission 预检。 |
| `WAITING_CATALOG` | 两个不同的专用 ACTIVE 初始主体，当前窗口内的绝对 UTC 截止，`catalogProfile` 空。天枢 Admin 与 ConfigPublisher 都读取 `[test1,test2]` 白名单与同一截止，先停在 CREATE 同工单的 CLIENTS 成功后。 |
| `AUTHORIZATION_READY` | 相同截止和主体，完整四目标 scope 的真正 ACTIVE readback 与六套 READY／资格，正式策略摘要。剑身只装两个既有 PUBLIC/LOW 基础模板与两个 `SKIP_DEFAULT_ROLE`，天枢 Admin、ConfigPublisher 同步读回完整模板策略摘要再继续。 |

`fix.legacyPermissionReadTimeout` 固定 `12s`。只在 `stellar-platform-test/tianshu-admin-stable` 的 `application` 投影 `egon.cola.platform.tianquan.jianshen.authorization.current-permission-read-timeout=12s`。它只覆盖已有 `GET /api/v1/authorization/effective-permissions` 的目标快照，保留其他入口原 5 秒预算。Tian ConfigPublisher、服务 worker 和停用 canary 不注入此参数。启动目标读取后，本地 12 秒上限包括 SERVICE 取票和完整 HTTP 接收。过期取消等待且零自动重试。远端原 15 秒处理与事务独立存在。

保护输入的 `maintenance.artifactsRef`、十个镜像 digest 与五份运行 JAR 的 SHA-256 必须逐项匹配本轮封存回执。此次只重封守柄 Admin，九份复用制品的记录与旧基线逐字段核对，本轮来源统一标为 `reused`。`62-fix-review.json` 输出守柄、剑身、天枢三个 Admin 的镜像、JAR、源码和 FULL 制品摘要。生产者版本和资格留空，维护窗按各 scope 的实际登记与资格回执填入。 [本轮封存回执](../../../evidence/pve-test/2026-12-04-shoubing-mapper-bootfix/artifacts.json) · [旧封存基线](../../../evidence/pve-test/2026-12-03-legacy-permission-snapshot-fix/artifacts.json)

恢复守柄时使用独立的 `LEGACY_ONLY` A/B/C Git wave，保留旧探针、原 Service、旧 Route 和冻结值。先使用正式封存的守柄镜像及对应 JAR 摘要启动旧通路，阶段内关闭候选连接器、owner 18443 和开通流程。后续根据控制目录和凭据的真实回执按本目录阶段投影。

真正的 target readback 每项包含 binding、tenantId、独立 scopeId、实际 revision、descriptor SHA-256 和逐 producer 的真实注册版本、READY receipt SHA-256、qualificationId 与资格回执 SHA-256。先验平台目录的授权模板仅对处于同一已签收实际 active head 的同应用两个目标有效。如果运行得到不同活动 revision，需要停步解决，禁止填统一推测值。完成以后使用 `profile_digest(templates)` 对完整 canonical v2 策略计算，再实读两个运行端同一 SHA。固定测试向量只是离线协议对照。

除模板中展开的值，还需 B2 根据实际原生回执写入以下运行投影。SDK 客户端密钥保持既有保护引用，issuer 和 audience 沿用原逻辑域名。

| 组件 | Spring 配置和原生来源 |
| --- | --- |
| 守柄 | `egon.tianquan-shoubing.tenant-ingress-identity.environments[]` 的 `environment=test`、`domain-suffix`、两 `initial-admin-subjects`、`provisioning-callers`（天枢现 client）、`verification-callers`（剑身现 client）和四份 `applications`。caller 按真实 `issuer/client-id/app-id/source-business/source-application/source-resource/scope-context`。四应用均保留 `openid/profile/<app>:entry`，只有天枢和玉衡额外授对应基础 scope。 |
| 天枢 Admin／ConfigPublisher | `egon.cola.component.tianshu.tenant-ingress.provisioning` 之 `identity-endpoint.*` 和 `authorization-endpoint.*` 在渲染的直连 18443 URL 下，实际填 `registration-id/app-id/issuer/audience/context/tenant-id`。填 `portal-environment/permission-namespace/permission-environment/workbenches` 的签收绑定。天枢 Admin 用原接收端 Secret，ConfigPublisher 用 `tianshu-tenant-entry-config-publisher-runtime`。 |
| 剑身 | `egon.tianquan-jianshen.tenant-ingress-provisioning.environments.test.caller` 核对 `issuer/client-id/app-id/resource-uri/context/tenant-id`。`authority` 的 origin 为守柄 Owner Service HTTPS，另用实际 `token-issuer/registration-id/app-id/resource-uri/context/tenant-id`。AUTHORIZATION_READY 时装载同一 `test` 环境的审核模板和两个显式 skip。 |

## 调用

从只包含经过审阅的 B1.5 基线与当前 Fix 文件的干净 Git 树运行。使用同一 `python3`、PyYAML 和 jsonschema 环境。

```sh
python3 candidates/pve-test/tenant-ingress-phase4b-fix/test_render.py
python3 candidates/pve-test/tenant-ingress-phase4b-fix/test_owner_plan.py /absolute/protected/shoubing/BOOT-INF
python3 candidates/pve-test/tenant-ingress-phase4b-fix/render.py --parameters /absolute/protected/parameters.json --output-dir /absolute/protected/fix-candidate
python3 candidates/pve-test/tenant-ingress-phase4b-fix/preview.py --server-dry-run --parameters /absolute/protected/structural.json --output-dir /absolute/protected/fix-preview
```

`preview.py` 先核对 pve-test context、API、CA SHA、kube-system UID、旧七路由、四 App 暂停且无正在执行的同步和 17 HPA 冻结。它只读取已存在对象，对 Deployment 提交保留 selectors／replicas 与真实 resourceVersion 的严格 `replace --dry-run=server`，对新对象提交严格 `create --dry-run=server`，Gateway 提交有效及错误 UID／RV 的三份 CAS。受保护前后快照中不包含 Secret 读取。`preview-report.json` 是供公开记录的无参数凭据摘要。VAP 的 server admission 属对象/API 结构检验，真实安装的异步 CEL typeChecking 与 admission 反例留待 B2。缺新 Namespace 的六项精确对象在窗口真实创建该 Namespace 以后先补做 server dry-run，再落实持久变更。

后续 rollout 与原生 owner 入口见 [新维护窗放行单](../../../evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/b2-confirmation.md) 和 [原生授权增补](../../../evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/owner-grant-plan.md)。

## Stage 1 控制入口例外

保护参数的 `fix.controlEntry` 缺省或为 `null` 时使用两租户配置。经本窗复核已有 ACTIVE 控制身份 `119667689788309504` 与其控制目录 scope `81000001`、确认 `control` 的绑定／客户端／路由尚未建立后，使用这两个实际值分别填写 `identityTenantId` 和 `catalogScopeId`。初次发布使用渲染出的 `60-three-tenant-desired.yaml`，一个工单包含 `test1`、`test2` 的两条 CREATE 和 `control` 的一条 ADOPT。ADOPT 只启用 Portal 和天枢，沿用既有控制身份和权限，不需要初始主体。此后完整期望文档保留永久 `control` 条目。两个 QA 的同工单目录闸门、四目标 scope 和六份资格证据继续使用原流程。

DNS 只添加 `control.stellar.k8s.internal.egon.top` 与 `auth-control.stellar.k8s.internal.egon.top` 两条精确记录。更新既有路由 VAP 时保留资源版本 CAS、发布器账号、父 Gateway、三 Header 覆写、固定路径／后端及 revision／fence 规则。`control` 只接受 `entry`、`portal`、`tianshu`、`auth` 四种路由名和控制身份，未启用的剑身和玉衡子弹窗仍被拒绝。真实更新前做 exact VAP server dry-run，安装后核对 CEL type checking，再以发布器身份预检控制入口正例以及其它 slug、主机名、身份、子应用和伪造 Header 的拒绝。独立守卫仍要求证书覆盖两个精确主机名。

在工作区外，对守柄原生保护配置的 test 环境天枢 USER 应用模板调用 `project_control_runtime`。`openid`、`profile`、`tianshu:entry` 保持，业务 scope 精确为 `TIANSHU_READ`、`TIANSHU_WRITE`、`TIANSHU_PUBLISH`、`TIANSHU_CACHE`、`TIANSHU_I18N_READ`、`TIANSHU_AI_READ`、`TIANSHU_AI_WRITE`、`TIANSHU_SI_READ`、`TIANSHU_SI_WRITE`。这是 USER 委派上限，两个 QA 的天枢基础 RBAC 仍仅为 `TIANSHU_READ`。其它应用模板、旧 SERVICE issuer／client／grants 与 18120 路径沿用原值。候选清单只包含 Secret 引用，实际保护配置仍走原生校验、读回与受控发布。本窗新增的三条临时入口业务权限在验收后撤回并做读回。

## 复用的天枢 Admin FULL 权限制品

两个天枢生产者输入必须在 repository、commit、buildId 和 producer artifact version 上一致。原 Nexus Starter 0.0.2 的运行 JAR 已封存并继续嵌入 Admin，其所带旧编译 fragment 使用原 buildId、原 commit 和 artifact version 0.0.1。此前封存从**同一个已验证 GitLab commit** 的未变 Starter `src` 单独编译聚合材料，只有 `permission.producerArtifactVersion` 覆盖为最终 Admin 的 0.0.3，Starter POM 的默认仍沿用 parent version。此前构建只发布 Admin GAV，本轮直接复用该封存制品。

以下 `$release_checkout` 是正式 Admin 的干净 checkout，`$release_metadata_checkout` 是其同一 SHA 归档的上级 POM 和 Starter 工作目录，`$release_cache` 为 Nexus 唯一镜像源的 Maven 缓存。两次调用使用同一个 `$release_sha`、`$release_build_id` 和 `$release_timestamp`。全局及私有 Maven settings、HTTPS 代理和凭据在工作区外准备。发布前已独立执行测试，下面是正式制品构建阶段。

```sh
mvn -B -ntp -gs "$release_global_settings" -s "$release_settings" \
  "-Dmaven.repo.local=$release_cache" -Ppermission-producer \
  -f "$release_metadata_checkout/stellar-enclosure-tianshu-starter/pom.xml" \
  "-Dpermission.commit=$release_sha" "-Dpermission.buildId=$release_build_id" \
  "-Dproject.build.outputTimestamp=$release_timestamp" \
  -Dpermission.producerArtifactVersion=0.0.3 -DskipTests -DskipITs clean compile

mvn -B -ntp -gs "$release_global_settings" -s "$release_settings" \
  "-Dmaven.repo.local=$release_cache" -Ppermission-producer \
  -f "$release_checkout/stellar-enclosure-tianshu-admin/pom.xml" \
  "-Dpermission.commit=$release_sha" "-Dpermission.buildId=$release_build_id" \
  "-Dproject.build.outputTimestamp=$release_timestamp" \
  "-Dpermission.tianshuStarterArtifact=$release_metadata_checkout/stellar-enclosure-tianshu-starter/target/classes" \
  -DskipTests -DskipITs clean verify
```

两步骤之间，逐条比对新编译成员与原 Nexus Starter 的 class 及 resource 路径、内容。只有 JAR 包装生成的 `META-INF/MANIFEST.MF` 和该 Maven 坐标的 `META-INF/maven/top.egon/stellar-enclosure-tianshu-starter/{pom.xml,pom.properties}` 从包目录比对中剔除。两个 fragment 单独验证其原始与 canonical SHA、除 artifact 栏以外的完整语义相等。实际 FULL 收据的编译目录 `inputDigest` 独立重算，执行 JAR 内嵌的 Starter 则必须匹配 Nexus 原始 JAR SHA。制品回执记录两份实际摘要、源码子树与 POM SHA、配方脚本 SHA 和相关文件数量。
