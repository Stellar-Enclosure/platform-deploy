# 租户入口 Phase 3 交付记录

Phase 3 源码与隔离验证交付完成；最终交付判定见 [独立契约审查](final-spec-audit.md)。范围为用户批准的源码开发、本机依赖和隔离 PostgreSQL。未操作 pve-test 数据库，未推送、发布后端 Maven/镜像、部署或切流，未提前实现 Phase 4 HTTPRoute 发布器。

[精确提交与文件](repository-delivery.json) · [测试执行记录](test-results.json) · [脱敏结果摘要](validation-summary.log) · [保留证明](preservation.json) · [Phase 4 升级/备份/发布前置清单](phase4-prerequisites.md)

## 各仓库交付

| 仓库 | 结果 |
| --- | --- |
| 天枢 `tianshu-service` | 受控 scope 和 READ/WRITE/PUBLISH、固定 Schema 安全 YAML、专用草稿/预览/回滚/发布/重试、永久意图和不可变 desired/步骤、同 PRIMARY Outbox、实际 Publisher 装配与逐租户任务投影、控制 owner 一致及1000保留快照容量。 |
| 守柄 `tianquan-shoubing-service` | 真实 create/adopt owner、ACTIVE 主体和成员、域名 HUMAN issuer 与每应用 PUBLIC client、固定 caller/scopes 与原工单回执；准确 CLIENTS 应用证明；已有库双 history 受管升级。 |
| 剑身 `tianquan-jianshen-service` | 验证 owner 后，在目标租户/应用的合格 ACTIVE catalog 上初始化限定 PUBLIC/LOW 模板。adopt 保持既有授权，成功回执不重授已撤销角色；请求绑定准确应用集合。 |
| 本仓 `platform-deploy` | 同步已批准的 Phase 3 契约说明、独立审查、执行回执和 Phase 4 手册。旧 overlay、四前端与候选未变。 |

| 仓库 | 最终本地 HEAD | 本阶段提交数 |
| --- | --- | --- |
| `tianshu-service` | `81a26ab7283c7bbc067b9d1c12f540b75b9a3614` | 15 |
| `tianquan-shoubing-service` | `9f5c928bc03f8d5ab1399546eb8d4d46a14dac00` | 5 |
| `tianquan-jianshen-service` | `cbde18d1ff61b2850be5dcd8605cf121db1ff5fe` | 3 |

每个实现步骤和纠正步骤分别本地提交，完整 SHA、原始基线与精确路径以 `repository-delivery.json` 为准。守柄共享 Starter 未再改动，本机沿用的 jar SHA-256 为 `043f57f2a1a608230dedc327c692d4d2653a0075ff4a9969b13413adf6c391b4`。本阶段没有将其发布到远端 Maven。

## T08 与故障验证

| 验收项 | 已执行的证据 |
| --- | --- |
| 省略任意已有项 | 实际发布服务返回409，比较配置、历史、意图、desired、步骤、快照、任务、审计与 Outbox 完整持久行集，无外部执行或新写入。 |
| 停用与回滚 | 显式停用递增 fence，真实 PRIMARY feed 拒绝旧 SERVING R；回滚只建草稿，另行发布得到更高 R，不恢复旧 fence。 |
| 并发与永久归属 | 实际 PG 唯一约束验证 code/Host/authHost 与跨控制数据归属冲突；原工单重复执行保持同一真实身份，不自动 adopt。 |
| 事务原子性 | 对首次接受的第二条 Outbox、retry Outbox、PREPARED hint 分别注入真实 PostgreSQL INSERT 拒绝。各自本地事务完整回滚，之前成功的 owner 回执保留。 |
| 部分失败与显式 retry | 真实两个 code 顺序包含健康项先完成。仅当前 FAILED desired 可推进 attempt；失败步骤在同事务重置，成功回执复用；旧 attempt、旧 head 与迟到回调不推进现行状态。 |
| 权限旁路 | 普通配置权限不能通过列表分页、详情/历史、缓存、Facade、重放、元数据解绑或 native rollout 路径碰受控文档。独立 producer 产出3个专用权限，登记不自动授予。 |
| 跨 owner 应用集合 | 守柄要求同工单 IDENTITY 与 CLIENTS 均成功且集合完全相等。缺少 CLIENTS、缺应用字段、子集或不同应用拒绝，剑身不会取得授权证明。 |
| 备用控制 owner 与容量 | 真实配置绑定、安全链、PRIMARY 验证备用 owner；保留旧 fence/撤销行达到1000时新增被拒，精确同 R 重放和只有停用的文档仍可执行。 |
| 原有 SERVICE | owner fixture 保留原 SERVICE 凭据、资源与 grant；原 canonical Realm/storageIssuer/AAD 和 SERVICE 协议不替换。真实旧部署的换票与调用在 Phase 4 再复测。 |

跨服务端口在天枢 T08 中为明确契约夹具；实际执行的是天枢的 Spring 服务、Egon MP、受管 DDL、PRIMARY LOCAL 事务、TransactionalOutbox、快照与租约。守柄另有真实 MP/PostgreSQL/RSA，剑身另有真实 PG 事务及同库 Outbox。不是跨进程环境验收。

专项结果按选择器分列，存在回归重叠，**不能相加当成独立用例总数**。主要证据包括：天枢 scope producer 81、Schema 72、管理持久化117、HTTPS/material19、编排查询31、worker39、实际工作流7；后续 owner/capacity 修正重跑33（含8项实际工作流）及15项固定码回归；守柄 owner180、升级40（10项实际PG）与应用证明10；剑身 owner54、证明13与固定码14。最后 Unicode 名称纠正：天枢36项、守柄15项通过，实际UTF8 PostgreSQL原文存取及201码点零写入拒绝已验证；结果在 `test-results.json` 单独列示。

真实集成发现并修正了历史 manifest 字段类型、重试步骤顺序、旧受管库拓扑指纹、应用集合证明、配置 owner 分叉及撤销快照漏计。冻结 Schema 的 name 限制按 Unicode 码点传播，名称文本及摘要保真，旧普通身份 HTTP DTO 和所有 SQL 仍保留。新代码使用显式固定协议码，原持久 bytes 与 caller fingerprint 不变。

不宣称全仓全量全绿。较广天枢权限 producer 的 SI FIELD 治理和旧权限总数断言，在独立旧基线亦失败；Phase 2 已报告守柄旧 schema 列表断言。当前入口专项与实际 artifact 校验另有通过证据，未将基线问题掩盖为本轮通过。

## 保留与复查

冻结620份源文件、候选与旧 overlay 的 SHA-256 全部相同；四个前端 HEAD 与未提交状态相同，Phase 1 dist 逐文件摘要保持。本次没有处理、覆盖或暂存这些保留工作。

静态验证已收敛到 [tools/verify_delivery.py](../../../tools/verify_delivery.py)。在工作区根目录运行以下命令：

```sh
python3 platform-deploy/tools/verify_delivery.py --phase phase3
```

统一入口只读保护输入，默认在新临时目录生成回执，支持 `--output-dir`。历史 `verify-delivery.py` 命令保留为兼容入口，默认仍将回执写回本目录并从本地 Git 回放原 Phase 2 验证器。保留检查仍严格比对当前工作区和阶段基线，后续改动会报告差异。复用现有 Node/uv/envsubst 和此前离线缓存的 jsonschema4.26.0/PyYAML6.0.4；没有网络、K8s、应用接口或数据库调用。冻结 Schema/语义29项、CRD形状与204条本地 HTTP 路由匹配通过。它们不证明真实 Envoy 或 Admission。

## Phase 4 门槛

[交接手册](phase4-prerequisites.md) 已给出三个服务的受管 DDL、先备份并读回验证后替换旧备份、维护停写、部分/未知提交恢复、匹配整套数据库/Outbox/拓扑/二进制的回退与精确后端依赖顺序。天枢新增 FK 对配置版本表取得 ShareRowExclusiveLock，真实维护窗须处理等待及长事务。守柄旧库使用已实测的显式 upgrade flag，不能拿普通 fresh migrate-only 当旧库升级。历史 SQL 不改、不手工倒退指纹。

实际 peer CIDR、初始管理员 subject、Realm/client/audience/caller、受保护 TLS 和 SERVICE 投影，以及新身份租户的权限目录资格由 Phase 4 注入。先确认适配器实际端点支持固定 HTTPS；现有 snapshot feed 的单一 HTTP 例外不会扩展到 owner 调用。

后续还需实现并验证固定 HTTPRoute 发布器、持续实例 ACK、真实 DNS/TLS/Cilium/Envoy、两租户 OIDC 与 popup/iframe、旧 SERVICE 和新旧入口、S3头像、租约断连/乱序/扩缩容。已撤销旧修订继续占保留容量，须在 ACK、排空及受管退役后释放。当前 PREPARED 和技术 Outbox SUCCEEDED 只表示本地步骤结果，业务任务保持 PUBLISHING/FAILED，不能提前写 SUCCESS。

最终文档门槛：21份当前规范Plan严格通过。两份历史简版原本各有40条结构错误，`81a26ab` 将其保留为兼容入口并补齐正式v6计划及原始实测附录，没有将当前格式通过追溯为过去已通过。独立审查21项要求、17项Manual Check及10项原编号规则均在本阶段边界内关闭。
