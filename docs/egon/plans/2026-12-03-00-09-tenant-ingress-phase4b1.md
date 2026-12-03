# Phase 4B-1 环境采集、正式制品封存与 Server Dry-Run

| Field | Value |
| --- | --- |
| Status | B1_STOP — authorized source/artifact sealing and possible checks delivered; B2 blocked by measured gates and unsigned inputs |
| Authorization | 用户批准 Phase 4A；Phase 4B-1 选择 A，允许精确提交、内部 GitLab 推送及 Maven/Harbor 封存 |
| Baseline Revision | platform-deploy c2b463925047813e2691a8b3808d096314bc6a91 |
| Started | 2026-12-03 00:09 UTC（用户本地日期 2026-12-02） |
| Effective requirements | 用户 Phase 4B-1 请求；[主契约](../spec/2026-12-02-tenant-ingress-phase0/contract.md)、[4A 协议](../spec/2026-12-02-tenant-ingress-phase4a/contract.md)、[依赖与迁移前置手册](../../../evidence/pve-test/2026-12-02-tenant-ingress-phase3/phase4-prerequisites.md) |

## 授权和完成条件

只读采集实际集群、Gateway/Argo、三库 PRIMARY/DDL/Outbox、身份主体、网络/DNS/TLS/S3、节点和连接池。受保护参数和原件存工作区外 0700 目录，文件 0600。真实凭据、subject、连接配置不得进入 Git。

按已审源码依赖顺序封存内部制品，记录最终源码 SHA、正式解析依赖、FULL 权限清单和 Harbor digest。允许修复构建/归档所需的最小 CI 接线，旧 GAV 不可覆盖。原生 CI 若受集群容量阻塞，记录实际失败或 Pending；可从已推送精确 SHA，使用隔离缓存、正式 Nexus 和锁定工具链在既有集群外构建通道封存，报告必须明确其非 Runner 来源。

禁止 pve-test 数据库写入/DDL、非 dry-run 的 Kubernetes apply/patch/scale、候选 Pod/Namespace 创建、Gateway/DNS 改动、旧精确 Route/Service/Deployment 修改与切流。自动流水线只能构建制品，推送前核对 hooks、CI、GitOps 渲染和跟踪范围。完成四项停步报告后等待单独的 Phase 4B-2 放行。

## 步骤与证据

| Step | 文件和责任边界 | 验证与完成门槛 |
| --- | --- | --- |
| 1 基线 | 工作区外 `parameters.json`、`cluster-*`、`database-*`、`root-s3-*` 原件；本仓新增脱敏 B1 evidence | 显式 context、API、CA 与 kube-system UID guard；只读连接并验证 read_only；区分实测、推断和待决 |
| 2 发布接线 | 四前端批准路径及最小 `.gitlab-ci.yml`；五后端必要新坐标/消费者、`ci-templates` opt-in；各仓独立精确提交 | frontend scope 回执逐文件列界；保留 Portal 设计文件/其他 docs、Parent 脏工作；真实 Nexus 回读；四个 base 为 `/portal/`、`/jianshen/`、`/yuheng/`、`/tianshu/`；记录完整 SHA/digest |
| 3 候选预检 | `candidates/pve-test/tenant-ingress-phase4b/{render.py,test_render.py,README.md}`；只补实测暴露的必要模板问题 | 新 namespace 继承已实测测试环境安全标签；针对性 RED→GREEN；00–50 逐对象 server dry-run、40 JSON Patch CAS；60 为私有业务文档不提交 API |
| 4 停步交付 | B1 evidence 参数表、容量/历史差值、制品表、dry-run 回执与 B2 检查单；关联前置手册 | 缺失 Secret、socket peer、DNS/证书、容量、历史前任均显式阻塞，不以合成值伪称环境通过 |

## 执行修订

- 四前端现有模板经 npm 读取 `VITE_BASE_PATH`，Dockerfile 复制 dist。固定路径通过显式构建输入传递，归档输入、dist 引用验证和完整 OCI revision，保持普通 root 构建默认值。
- 正式 CI 原模板只执行 package，须为本轮封存 opt-in 增加 verify/FULL 权限产物归档；玉衡仅本轮 Admin 镜像。共享模板由后端发布 owner 独占，四前端独立最小 override。
- 2026-12-03 实测：现有测试 namespace 使用 restricted/v1.35 及 Stage13 business-workload opt-in。原候选 00 缺少四个安全标签，因此先增加测试，再补 renderer；不修改共享旧 namespace 或准入策略。
- 实测容量与天枢必选反亲和使候选不可调度；原生 Runner 请求也可能不能调度。保留请求量/约束，B1 不以缩容、扩容或削弱约束排除阻塞。
- 实测天枢 PRIMARY 历史早于前置手册的 13 项前任。B2 必须按真实 fresh baseline 和 CLI 精确前置验证补入 Phase 2 升级，不能直接执行 13→14→15 路径。
- 最终九digest全部封存并用于结构预检：54对象48接受、6因新NS不存在；真正执行参数仍拒绝未填dnsZoneRef等项。结构夹具60只在私有目录，未提交业务API。
- 追加只读依赖核对发现冻结auth Route复用的旧守柄Web资产未含已批准d31修复。保持四前端发布范围，不推第五仓；[额外AuthAssets待构建与行为证据](../../../evidence/pve-test/2026-12-03-tenant-ingress-phase4b1/auth-assets-gap.md)纳入B2门槛。

## 逐文件变更和验证

1. `test_render.py` 增加 00 的四个安全标签断言，先运行单项，保存缺失标签的失败证据。
2. `render.py::render_bundle` 为新独立 namespace 合并已实测安全标签；保留来自冻结模板的其他 metadata。
3. `README.md` 更新阶段授权和 dry-run 与正式安装的边界，关联本轮实测阻塞和停步 evidence。
4. B1 evidence 保存可复核的脱敏表格和机器回执，所有原始受保护文件只引用路径/摘要。核对无 Secret/subject 原件，精确 stage，检查 staged diff 后提交并仅推内部 remote。

验证使用既有离线 PyYAML/jsonschema 环境和 candidate unittest；真实预检使用受保护参数，逐条显式 context 和 `--dry-run=server`。未安装的 Namespace/策略不造成持久依赖：关联失败如实记录，CEL 类型告警/status 和策略运行拒绝验收留待 B2 正式安装后执行。

## 停步验收

[B1停步报告与四项交付](../../../evidence/pve-test/2026-12-03-tenant-ingress-phase4b1/README.md)已记录九个完整源码SHA/digest、五件新Maven坐标、783库测试、五Admin测试执行边界、前端和本地5项候选回归、正式9digest服务器预检、真实参数拒绝、最终旧资源保护及B2精确检查单。没有执行任何B2写操作。
