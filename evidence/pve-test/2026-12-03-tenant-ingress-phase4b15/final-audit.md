# B1.5 最终规范和门槛审计

审计基线：B1 e07800d4be7e412243b7900cd7d27061b43bb5af；1.5意图1789ee3、v6计划c8a3a77、保护推广fbd6af1；Step1 04a4560e9575dda9bc0cef705f6d6c0b95fa7c81；副本纠正4a85b76448444de543a67894f6ae61715ee57fa1。Step2为包含本文件的独立证据提交，提交后以git log和路径清单核验，避免自引用SHA。AuthAssets独立仓库d31f62a3b6cac838bba8b47f35d751f1145853ce。

有效规范：Accepted的1.5用户修订、冻结Phase0主契约及Phase4A控制协议；1.5只替换后端部署拓扑，不改变三头/Host/Route/旧SERVICE、权威/ACK/lease协议。1.5的交付判据与B2运行验收分别列明。

| 要求 | 实现与证据 | 状态 | 运行边界 |
| --- | --- | --- | --- |
| PLAN-REQ-001 五stable复用 | stable_receivers/原selector+新Pod marker；21 entry Services；5新测试 | Satisfied | 实际rollout待B2 |
| PLAN-REQ-002 原Argo安全演进 | 新candidate只生成hook-free完整A/B/C；四活跃根git diff e078为空；3 App CAS dry-run | Satisfied | 新路径发布及controller同步待B2 |
| PLAN-REQ-003 peer真实拒绝与隔离 | BOOTSTRAP_DENY空CIDR、保留旧probe；18129专用publisher，无NodeCIDR；Boot实际Binder审计 | Satisfied | Gateway+socket观测/MEASURED/正反例待B2 |
| PLAN-REQ-004 第十制品 | d31内部dev；Node24/Nexus/14tests/typecheck/Chromium；pull-only39文件一致，digest adfe4a5b… | Satisfied | pve-test新旧登录路径回归待B2 |
| PLAN-REQ-005 节点装箱 | 实读requests+Jian迁移+HPA窗口，768Mi增量，最小余429.121Mi；capacity/packing | Satisfied | RSS及真实调度/故障峰值待B2 |
| PLAN-REQ-005 PG预算 | 17HPA冻结98+24/191；5cap审阅133+24/191，各runtime32；database-budget | Satisfied | 终止旧池释放与live度量待B2 |
| PLAN-REQ-005 两主体映射 | 两不同ACTIVE/可登录，私有建议参数；公开只留两个哈希标签 | Satisfied | 用户确认后原生tenant/身份建立待B2 |
| PLAN-REQ-005 三库路径 | PRIMARY/OID/历史实读；最终Tian51routes用封存JAR验证07db→7a885→aeb2，SQL逐SHA | Satisfied | 新备份/真实隔离恢复/DDL待B2 |
| PLAN-REQ-005 DNS/TLS/授权门槛 | rootCA/zone实读，4A+7TLS；新OAuth0，11fresh资格+18grant CAS写明 | Satisfied | 创建/签发/资格回执待B2 |
| PLAN-REQ-006 不执行现场变更 | dry-run28+42/6，前后UID/spec/Gatewayhash一致，48新对象全缺席；无DB写/DDL | Satisfied | 保留授权停步 |
| 原Phase0/4A T01–T09及原入口兼容运行 | 已有源码/离线检查，B2合并执行单 | Runtime unverified | 不把dry-run/本机Chromium当pve-test集成验收 |

## 本轮实际验证

- 新 stable renderer套件5项、旧4B套件5项，最终4a85b7后再次运行均OK；test-first RED记录在cluster code audit，GREEN包括不变selectors/probes、拒绝mode/摘要/输入、17HPA/无hook及副本4/3。
- 全部四原活跃source树相对e078无差异；生成review保留逐render SHA。仅新增candidate/evidence/Plan/Spec及旧candidate README现行入口提示；三份既有未跟踪历史证据未stage。
- server dry-run严格对象预检和CAS正反例见dry-run.md/json。最后副本声明纠正后的实际update spec与先前API已接受请求完全相同，仅离线等价复验，无额外环境调用。
- protected输入0700/0600、输出0600、无真实subject或凭据进Git；五JAR SHA与十OCI SHA独立校对，64hex YAML保持string。新辅助/收据只在外部保护目录。
- Plan strict、diff whitespace、JSON解析、public索引校验、精确path staged/commit/remote SHA均在封存时记录。新B2输入仍以PENDING标识缺运行回执，不能作为已执行证明。

## 最终逐项Manual Check（独立复核）

| Check ID | Applicability | Status | Evidence | Finding | Required action/exception |
| --- | --- | --- | --- | --- | --- |
| MC-ARCH-001 | Applicable | PASS | candidate render转换原stable身份，hook_free剔除历史DDL，原四根diff空 | 原应用/旧Service归属保持 | None |
| MC-REUSE-001 | Applicable | PASS | runpy复用4B纯函数、原Kustomize/JSON Patch；sealed backend不重构 | 不新增运行框架 | None |
| MC-DEP-001 | Applicable | PASS | Python离线PyYAML6.0.4/jsonschema4.26.0原pin；十制品字节固定 | 没有新依赖版本 | None |
| MC-NAME-001 | Not applicable | N/A | Git候选差异没有新增Java业务类型 | 1.5仅Python/文档与原前端已批准源码发布 | None |
| MC-VALID-001 | Applicable | PASS | shape/owner/mode/10images/JAR/17HPA/CIDR/scope反例及server严格预检 | fixture/建议/执行回执明确分开 | None |
| MC-MODEL-001 | Not applicable | N/A | 无JavaPO/DTO/VO更改 | 没有模型边界 | None |
| MC-CONVERT-001 | Not applicable | N/A | 无Java对象转换变更 | 无Converter新增 | None |
| MC-LOG-001 | Not applicable | N/A | 未改业务日志源码，socket观测写B2合同且禁敏感字段 | 未启实际采集 | None |
| MC-BEAN-001 | Not applicable | N/A | 无SpringBean或构造器diff | 原sealed运行件不变 | None |
| MC-UTIL-001 | Applicable | PASS | Pythonstdlib+既有yaml，复用core，运维owner沿封存Jackson/JDK与原生接口 | 没有生产工具栈重复 | None |
| MC-JSON-001 | Applicable | PASS | Python原生json读写清单，运维owner复用封存Jackson，既有Java协议保持 | OCI和JAR摘要分开，不引JSON实现 | None |
| MC-TIME-001 | Not applicable | N/A | 无业务时间建模变更；报告PR日期与UTC文件名标明 | 运行900s/300s租期沿现协议 | None |
| MC-CONFIG-001 | Applicable | PASS | 原Springprofiles字节不改；最高JSON明确空CIDR、旧健康探针，结构测试通过 | 不误以空集合回落旧配置 | None |
| MC-PATTERN-001 | Not applicable | N/A | 本轮无新增Java业务variation | 直接manifest转换适合该范围 | None |
| MC-SCOPE-001 | Applicable | PASS | exact commit paths/旧根diff为空/三历史证据保留 | 未扩环境权限 | None |
| MC-TEST-001 | Applicable | PASS | 最终5+5测试、28updates+42creates/6NS依赖、CAS反例、实际browser与pull回读 | 缺的运行证据均列B2 | None |
| MC-BLOCKER-001 | Applicable | PASS | 明确窗口容量、真实缺口和8项具体签收；没有隐去缺NS/过期资格/未恢复 | 1.5交付闭合，B2尚未授权 | None |

## 最终十条Literal Rule

| Rule | Applicability | Status | 最终差异与依据 |
| --- | --- | --- | --- |
| 1 | Not applicable | N/A | 无Java业务类型声明 |
| 2 | Not applicable | N/A | Java层交接保持封存，Python输入由独立边界检查 |
| 3 | Not applicable | N/A | 无POJO/Lombok/转换器改动 |
| 4 | Not applicable | N/A | 无业务Bean/日志/注入改动 |
| 5 | Not applicable | N/A | 无Java工具依赖新增，Python既有pin |
| 6 | Not applicable | N/A | 无JavaJSON边界改动，原Jackson保持 |
| 7 | Not applicable | N/A | 原Springprofiles不改；运行JSON结构已独立检查 |
| 9 | Not applicable | N/A | 无Java复杂业务建模变更 |
| 10 | Not applicable | N/A | 无Java业务时间/映射变更 |
| 11 | Applicable | PASS | 原三层/Egon持久化与Outbox封存字节不改，本轮仅部署拓扑和证据 |

新Python验证harness已进入永久test_render.py。受保护临时renderer/拓扑/SDK/浏览器/owner检查件作为本轮证据封存，未留入Git scripts/work；实际长期保留与清理范围写索引。本轮native-owner-preparation.json已列受限owner源码/JAR/driver/离线测试哈希，private README给精确plan/open/close和version守卫；没有复用旧硬编码3scope执行件。工具是隔离运维命令入口，内含不可变快照记录，未进入业务类/Bean/DTO模块；沿用封存Jackson与JDK/Instant、原生owner服务，无新增运行依赖。角色/Job准入/SQL提交、取票与真实资格均Runtime unverified，不在1.5假执行。

**1.5范围PASS，STOP等待B2确认。** B2的真实恢复、签发/身份、controller/peer与T01–T09为Runtime unverified，未经确认不执行；不存在静态通过替代运行验收的例外。
