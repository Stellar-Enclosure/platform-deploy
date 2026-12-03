# Phase 4B-1.5 stable 拓扑收敛与 B2 前置计划

| Field | Value |
| --- | --- |
| Status | Executing |
| Authorization | 用户批准 stable 复用、四静态前端与一个独立发布器、第十守柄Web镜像；允许只读环境/Server Dry-Run，不授权pve-test写库/DDL或正式集群变更/切流 |
| Baseline | platform-deploy e07800d4be7e412243b7900cd7d27061b43bb5af；后端与九镜像沿用B1封存；AuthAssets d31f62a3b6cac838bba8b47f35d751f1145853ce |
| Effective Specs | [主契约](../spec/2026-12-02-tenant-ingress-phase0/contract.md)、[4A控制协议](../spec/2026-12-02-tenant-ingress-phase4a/contract.md)、本次用户stable拓扑决策与[1.5修订](../spec/2026-12-03-tenant-ingress-phase4b15/contract.md) |

## 要求与边界

1. 五后端复用升级stable；原selector、旧Service/Route与旧端口保持，独立tenant-entry Service只选升级后带显式标记的stable Pod，不增加10个后端Pod。四static保留各2副本，独立无DB发布器0待放行后1。
2. 天枢authority新增sidecar必须计入现有4Pod；旧startup/readiness/liveness保留，18129不得取代旧startup造成首次feed循环。新增端口仍独立TLS/认证/网络；旧口拒三个保留头与控制路径。
3. 实测阶段显式BOOTSTRAP_DENY：18128 trusted CIDR为空即全部拒绝，保留peer-only审计；未测不填写文档CIDR或0/0。18129只允许专用publisher身份，不新增盲目的Node/CIDR允许；稳定探针仍走旧口。最终来源需B2真实Gateway/receiver socket证据后收紧。
4. 现有四Argo App自动同步dev，因此本阶段不得改其现source根或推送任何会被现App渲染到的变更。推广资源放未引用candidate路径，B2同名App在冻结协调后受控换source，禁止新增竞争App。
5. 合并维护必须摘除A/B/C历史active PreSync迁移/grant hooks，历史文件不删除；真实三库与授权步骤按签收维护单串行，不能让全wave sync重跑旧DDL。权限active pointer为每scope/producer唯一，须维护窗协调新旧实例和新catalog资格，不能宣称两代FULL可原样混跑。

## 步骤、文件与责任

| Step | 拥有路径/动作 | 门槛 |
| --- | --- | --- |
| 1 AuthAssets | tianquan-shoubing-web已有d31提交内部推送；全新Nexus构建、FULL与新旧路径/CSRF验证、Harbor独立回读 | 第10镜像与全SHA，保留SDK0.1.9/root路径；不部署 |
| 2 stable渲染 | 新建 `candidates/pve-test/tenant-ingress-phase4b15/{render.py,test_render.py,parameters.template.json,README.md}`；优先复用4B纯函数/冻结CNP；不改变旧4B renderer默认语义 | RED→GREEN验证无新增backend Deployment、stable selector不变、旧probe不变、入口marker、TLS/网络端口deny与publishers隔离 |
| 3 Argo推广 | 同目录 `promotions/wave-{a,b,c}/{kustomization.yaml,resources.yaml}` 或等效可复现产物；新renderer输出旧source的hook-free整波资源，替换已核stable/辅助image/配置、HPA与placement；shared源不变 | 现有四source产物严格不变；promotion无Job/hook、无Secret正文；无旧Route/Service更改；同名App受控路径CAS预案 |
| 4 停步材料 | 新 `evidence/pve-test/2026-12-03-tenant-ingress-phase4b15/`、本计划和修订契约 | 逐节点/PG两张表、10digest、真实server预检、单次可签收B2执行单、所有未证实项准确分类 |

## 已选择的最小配置与待核输入

- 剑身required nodeAffinity两条OR分支均追加hostname NotIn infra01，保留pod硬反亲和与0surge/1unavailable；HPA max3，保留当前三副本，先迁旧infra01副本再部署天枢sidecar。
- 现有Hikari池不改、角色限额不改；HPA上限再收敛：tianshu-config3、model-access-service2、mcp-access-service2、tianji-agent-api2。结合剑身max3，PG峰值133，24普通运维联合预留后157/191，余34；需非Deployment客户端联合预算和fresh guard。
- static新增Pod与publisher有完整装箱；全HPA扩张/维护滚动上界须另核，不能把当前装箱冒充全上界。
- stable/promotions补齐Tian Admin+Config+Config Publisher+Observer、Yaoguang worker、已有Yuheng ordinary publisher必要兼容镜像/拓扑；canary保持0且不参与入口。artifactDigest按每角色既有语义配对真实新FULL/JAR/OCI，禁止猜值。

## 验证与提交

先运行新增stable语义断言确认RED，再实现最小转换并运行新旧离线suite。所有真实资源update/patch预检带server dry-run和fresh context/API/UID；新对象用strict create dry-run；不存在NS的依赖失败单列，不创建真实依赖消除它们。控制Secret和两主体原件只在工作区外0700/0600。

每Step先检查精确diff/新文件与秘密字节，再path-limited提交。仅内部GitLab。最终单独审查全部要求、17 Manual Checks与10 Literal Rules，非Java规则逐行N/A并注明范围，Rule11保留结构；记录源码/配置实现已验证与真实B2运行验收未执行的边界。
