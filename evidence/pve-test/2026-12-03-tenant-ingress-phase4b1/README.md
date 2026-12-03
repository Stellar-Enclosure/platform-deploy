# Phase 4B-1 停步报告

**状态：B1_STOP，B2_NOT_READY。** 已按用户选择A完成只读环境采集、内部源码推送、五件新Maven库与九个要求的镜像封存、最终正式digest结构预检。真实执行参数尚缺环境实测和人工签收，完整执行renderer按门槛拒绝；没有把结构夹具当成正式可部署清单。备份、DDL、部署、Gateway/DNS变更和T01–T09仍未放行。

采集开始于2026-12-03 00:09 UTC（用户本地日期12月2日）。`pve-test`为已核验物理集群 `kubernetes-admin@pveprod-07-04` 的应用overlay；API、CA与kube-system UID均显式guard。参数与原件在工作区外 `/Users/mario/.codex/private/tenant-ingress-phase4b1-20261203T000909Z`，目录0700、参数/采集材料0600。Git只存脱敏回执；真实subject、密码、SERVICE凭据和私钥不入Git。

## 四项交付

| 交付 | 结果与入口 |
| --- | --- |
| 填参确认 | [完整脱敏参数确认表](parameter-confirmation.md)；受保护 `parameters.json` 已写真实context、VIP、S3端点、九digest和拟用引用；未确认项仍为null/空列表，`parameter-status.json` 为 executionReady=false |
| 余量/拓扑 | [节点/Argo/网络风险](capacity-and-risk.md)、[三库历史与指纹](database-assessment.md)、[机器环境基线](environment-baseline.json) |
| 正式制品与预检 | [九镜像完整SHA/digest及五Maven坐标](artifacts.md)、[完整机器清单](artifacts.json)、[最终九digest Server Dry-Run](sealed-images-dry-run.json) |
| B2维护窗 | [总体精确检查单](maintenance-checklist.md)和[数据库逐步维护单](database-maintenance-checklist.md)，包含恢复件、新备份独立读回、12→13→14→15、配套旧stable升级与双租户T01–T09 |

## 实测结果和当前阻塞

| 项 | 采回结果 | B2影响 |
| --- | --- | --- |
| 调度 | 19Pod需5780m/10048MiB；四eligible节点仅余15140m/4898.457MiB；天枢必选反亲和排除所有四节点 | 资源与调度方案未闭合，不能开始候选rollout；各1副本加publisher仍超聚合内存 |
| PG池 | 现普通预算191，点位业务33；候选新增40上限；天枢26→34>角色32；全HPA加候选160→200>191 | 需签收物理池、副本/HPA和运维预留方案；不能以点位空闲代签并发能力 |
| 三库历史 | 守柄OAuth2→3且owner/Outbox升指纹；剑身IAM1→2且指纹不变；天枢现场12清单前缀/fresh baseline后9行 | 天枢先 `upgrade-tenant-ingress`，再management、initialize、validate；必须先在真实恢复件验证；B1没有执行任何迁移 |
| Gateway/Argo | UID/RV/class、七旧HTTPS listener与Route已冻；四App仅跟旧overlay、无Gateway tracking；四渲染完全相同，唯一dev hook为Argo | 当前配置不会因候选推送部署候选或覆盖Gateway；B2仍须owner签收声明来源并fresh CAS |
| DNS/TLS与peer | 四新Host NXDOMAIN；旧证书仅七旧exact SAN；18128/18129无实际socket peer证据 | 证书、Secret、私有来源测量、SERVICE投影、Kube audience/RBAC与VIP路径待受限验证 |
| 初始主体 | 两个不同ACTIVE、未锁、有登录历史、有效密码且无需改密，原件已保护 | test1/test2归属、名称、测试授权及allowlist待业务/身份owner签收 |
| S3 | storage02:443严格CA/SAN TLS1.3；bucket版本开启/10GiB quota/2当前对象/无lifecycle；app HEAD200、匿名403 | 原443边界不变；新备份读回/恢复、候选源路径和跨租户隔离待B2 |
| 额外AuthAssets | 冻结Route的JS/CSS仍用旧守柄Web `a4725468…`；真实资产在新`/login`仅保留原生CSRF fallback，旧数字路径增强UI正常 | 已批准修复 `d31f62a3b6cac838bba8b47f35d751f1145853ce` 仍本地；第五前端制品需另放行，stable镜像更新需B2。不能将本轮九镜像齐全视为T04通过，见[精确待构建清单](auth-assets-gap.md) |

## 制品和验证结论

五个后端与四个fixed-base前端全部使用内部GitLab最终完整SHA、新Nexus缓存及既有受控集群外工具链构建。Harbor逐个以独立pull-only身份回读manifest/config/运行层，核FULL、JAR/依赖或dist文件集。原生Portal274与守柄284的Runner Pod均因worker内存requests不足Pending，本轮流水线已取消并读回终态；其他封存push跳过CI。没有改Runner或Pod资源，也没有启动Docker/Podman daemon。

五件新Maven库正式单测783项通过；五Admin遵循原制品CI的 `-DskipTests`，执行testCompile及FULL制品验证。四前端类型检查、Chromium固定路径/回调夹具、Portal头像7测试通过。候选namespace安全标签新增断言先RED，修复后离线5测试通过。守柄初始40ms取消夹具失败及正式290项重跑全过均保留，详见[验证边界](validation.md)。

## 最终 Server Dry-Run 与未执行项

最终渲染绑定已提交renderer `b3ac1e20f2de3f045271fbb394a604673b4190cc`，使用九个正式digest与真实Gateway基线；未确认peer、主体/名称和维护引用仍为明示夹具。00–60生成在0700/0600的私有 **structural-only** 目录，不能部署为真实运行配置。

| 分组 | server strict预检 |
| --- | --- |
| 00 | 1/1接受，新NS四安全标签有效 |
| 10 | 25/29接受；4个对象因新NS未存在NotFound |
| 20 | 12/12接受，含5后端Deployment模板 |
| 30 | 10/10接受，含4前端Deployment模板 |
| 50 | 0/2，publisher Deployment/CM因新NS未存在NotFound |
| 合计 | **48接受 / 6依赖缺失 / 0其它模板失败** |
| 40 | 正常JSON Patch CAS接受；篡改UID/RV拒绝；重复追加离线退化为test-only |
| 60 | 仅本地私有夹具文档，未提交Kubernetes或天枢业务API |

完整VAP的11条validation（含6条冻结Route CEL）与Binding通过API对象校验；dry-run `status={}`，不能证明异步类型告警为空或实际Route拒绝已执行。新NS的dry-run不会为后续请求创建真实依赖，因此保留6个NotFound，未通过实际创建NS来消除它们。实际Pod准入/调度/拉取/启动/网络/租约/双租户验收均留B2。

实际执行参数原样运行renderer，exit2拒绝 `dnsZoneRef requires a nonempty reviewed value`，未创建部分输出。[实际参数拒绝回执](actual-parameters-refusal.json)保留其SHA；不能补虚构窗口、subject或CIDR把它变为绿灯。

## 旧资源保护与停步

[最终读回](final-preservation.json)确认完整Gateway JSON（含managedFields）相同，仍七旧listeners；七旧精确Route、25Service、25Deployment的spec/UID均相同。最终跨NS列表额外列出的 `tianshu-app-list-internal` 创建于11月27日，是基线七公开Route范围之外的既有Service-parent路由，并非B1新增。逐项54候选对象均未持久化，新NS/VAP/Binding/TLS Secret仍不存在。

本阶段没有pve-test数据库写入/DDL、正式apply/patch/scale、候选部署、Gateway/DNS修改或切流。本轮临时发布凭据和SSH转发已清理，受保护参数、只读原件和封存回执保留。Portal原设计/文档、Parent及Components无关工作和既有未跟踪历史证据均保留。当前停在B1；上述门槛、额外AuthAssets制品范围与维护窗应在B2单独放行前签收。

[全文件SHA-256与受保护原件索引](evidence-index.json) · [13仓内部远端最终SHA读回](source-remote-verification.json) · [脱敏检查](redaction-check.json)。
