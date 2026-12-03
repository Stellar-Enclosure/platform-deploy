# Phase 4B-Fix 最小闭合方案（已批准）

| Field | Value |
| --- | --- |
| Status | Accepted |
| Revision | 用户本轮批准原方案 SHA-256 a67732d97a6fe4810ecde20035c13559e47bc70f4a8540c4a833c17a09f49928 及四项验收边界 |
| Related Plans | [执行计划](../egon/plans/2026-12-03-01-15-tenant-ingress-phase4b-fix.md) |

建议组合：**显式跳过 Portal／剑身默认角色 + 天枢／玉衡各一个基础角色 + 保留 CREATE 并增加正常的目录准备闸门 + 守柄／剑身同 JVM 独立18443 TLS**。修改四个仓库，重封三个 Admin 镜像；不新增数据库版本、共享组件或依赖，不重建前端。

本轮只完成源码／封存 FULL 核对、集群 GET 和现有 Prometheus HTTPS 查询。四个 Argo App 仍暂停且无同步操作，17个 HPA 的 min/max/current/desired 保持原冻结值。本方案没有执行任何集群、SQL、身份、授权或证书写入；代码未修改。

用户已明确调整后续 `pve-test` 环境政策：**三库备份完成，独立读回的文件 SHA-256 全部匹配，即满足 DDL 升级前置条件；不再依赖或启动本机 Docker Desktop，不再要求本机隔离恢复演练。** 原 B2 封存报告保留历史事实，不回写为恢复演练通过。未来仍使用该维护窗的新共同停写点备份，并保留精确 PRIMARY／OID／owner／历史指纹校验及漂移、COMMIT_UNKNOWN、Gateway CAS／旧入口异常停步纪律。

## 1. 默认角色：显式跳过，权限保护保持

| 应用 | 建议策略／最小 permissionCodes | 结果与边界 |
| --- | --- | --- |
| Portal | `SKIP_DEFAULT_ROLE` | 保留完整身份／客户端开通；Portal认证继续要求 `portal:entry` 与真实 tenant／issuer／audience，无虚构 IAM 权限或空角色 |
| 剑身 | `SKIP_DEFAULT_ROLE` | 不创建默认角色，不自动出现剑身管理磁贴；普通测试用户访问受保护 IAM 应拒绝。四应用注册与控制面仍保留 |
| 天枢 | 基础角色 `TIANSHU_READ` | 封存22个合法定义中，工作台 bootstrap 必需的最小一项；保留 `PUBLIC/LOW/non-privileged`。包含已有“保存本人列表显示选项”能力，不能称严格零写 |
| 玉衡 | 基础角色 `yuheng:read` | 封存16个定义中最小启动／列表能力；不授管理写、LLM／MCP／路由发布权限。现有 draft validate POST 是只读事务 |

跳过由剑身 owner 的环境配置显式列出，首批仅允许 Portal／剑身；调用方或浏览器不能自由选择。缺省仍执行现有模板规则，缺模板／空权限继续拒绝，skip与模板同时配置拒绝。`SYSTEM_`、`SERVICE_`、`RBAC3_` 及现有全部禁用前缀不变。

内部授权阶段增加版本化策略摘要与逐应用结果：`SKIP_DEFAULT_ROLE`、`INITIALIZED`、重放原结果；ADOPT仍为`PRESERVED`。完整四应用集合不能省略。跳过不写 role／grant／assignment／active-root或权限版本，不计入 initializedApplications，但将明确策略版本和结果保存在现有审计JSON。天枢严格校验结果及摘要；同命令同键重放原回执，策略变更不能借重试补授已跳过／已撤回的权限。旧回执形状保持精确兼容；守柄 IDENTITY／CLIENTS 请求摘要不改变。

天枢与玉衡还要在守柄 USER 客户端 approved OAuth scopes 中分别配置 `TIANSHU_READ`／`yuheng:read`，保留必要 `openid/profile/<app>:entry`。OAuth scope与IAM角色必须分别到位，不能互相冒充。

证据：[模板保护](../../../tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/domain/AuthorizationProvisionProperties.java)、[现有默认角色事务](../../../tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/provisioning/service/AuthorizationProvisionService.java)、[天枢严格回执codec](../../../tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressOwnerReceiptCodec.java)、[天枢本人列表选项](../../../tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/controller/list/DdcListTemplateController.java)。

## 2. 推荐 CREATE + 受控目录准备闸门

| 路径 | 真正需要的动作 | 判断 |
| --- | --- | --- |
| 先建租户／目录／角色，再 ADOPT | 原生租户／会员、目标目录、合法目标租户管理员或新受限owner命令、PUBLIC/LOW角色／分配／激活；ADOPT仍校验身份并注册四应用USER客户端，授权阶段只PRESERVED | 现无已证明的目标IAM管理员。现成B1会建 privileged MANAGEMENT/CRITICAL角色，不等价，不能拿来省步骤 |
| CREATE全自动初始化目录 | 新增跨守柄、天枢META、剑身B0和资格／激活的自动编排及恢复语义 | 对两个测试租户改动过大 |
| **CREATE + 正向目录准备闸门** | 原生取真实ID；暂停于CLIENTS成功、AUTHORIZATION前；受控准备真实目录；同工单继续原默认角色事务 | **推荐**。沿用PUBLIC/LOW原子赋权，不引入SYSTEM目标管理员，也不靠故意失败取得ID |

建议流程：

1. 原 `IDENTITY → attach真实identityTenantId → CLIENTS`，保存真实回执，入口仍为BOOTSTRAP_DENY。
2. 现有步骤账本写 `CATALOG_GATE=PENDING`，工单仍`PUBLISHING`，`platformEvidence.phase=WAITING_CATALOG`。技术Outbox事件正常确认，业务工单明确等待；不循环占租约、不写FAILED、不提前PREPARED。
3. 操作员以真实租户ID走现有受限B0／META初始化。**首次register前**，先在实际派发Pod装载目标canonical issuer／SERVICE registration及精确`permission.metadata.bindings`，天枢tenant-registry与META行的租户落点对齐；缺binding会不可重试失败，不能等READY后才补。再 `register → source-import → READY → qualification → 完整成员activation CAS → descriptor读回`，用真实producer版本和摘要装载业务runtime bindings。canonical SERVICE与CLIENTS真实HUMAN issuer均显式受信且realmKey一致；沿用旧天枢固定HTTPS源导入Route，不等新wildcard打通。
4. 复用现有、由 `TIANSHU_TENANT_INGRESS_PUBLISH` 保护的任务retry操作，增加**仅限当前CREATE等待闸门**的继续分支：同changeId／revision／attempt，锁head/task版本；每个待继续的tenant code完成自己的gate并同事务入队自己的唯一确定性续跑事件，不能一个事件漏掉另一租户。原FAILED重试不变。重复继续按当前head及原gate回执返回原结果，过期／非当前／非gate状态409无写。
5. 剑身仍实读目标ACTIVE目录／资格／revision，验证守柄身份与客户端回执后创建天枢／玉衡正常基础角色和准入，再进入PREPARED。操作员提交的“已准备”不能代替权威校验。

现有step表可容纳该名字／状态；复用审计JSON、账本、Outbox及权限，无需新DDL、新公共owner端点或共享Outbox状态。实现需覆盖存下gate后崩溃、重复续跑、过期事件、CAS冲突和COMMIT_UNKNOWN，不能只在worker中return后丢失后续工作。

**目标范围建议收敛为四个业务scope**：`test1/test2 × {tianshu,yuheng}`。Portal无IAM目录；剑身不做默认正向IAM工作台，但保留其静态workbench元数据及真实CLIENTS回执供PREPARED材料校验。基础Wujie所需producer建议 Tian Java各1、Yu Admin Java+Yu Web各2，合计6份目标专属READY／资格。封存 Web 的资源和权限引用闭包已匹配这些Java producer；发布前仍跑完整图校验。玉衡Web资格必须证明实际新`yuheng-web-path`固定镜像／FULL／Ready，不能借旧根路径Web资格。新目标不启用MCP／LLM分支，旧控制租户玉衡四成员不动。若要求新租户也保留MCP／LLM全成员，则改为10份资格，角色仍不授其权限。

每个目标scope独立B0／激活／资格，复用合法全局应用ID及DDC公开ID，不能复制控制scope／token／qualification。首次FULL差异由限定scope／producer／sourceRef的独立激活actor签收；临时扩展和发布权完成后撤回，不授给普通用户。

还需**配置已有能力**，不是仅建四scope：两个目标租户各自的登记／META source-import SERVICE身份、剑身→天枢 `TIANSHU_CATALOG_READ`、天枢／玉衡→剑身业务proof调用，及相应registration、issuer、audience、DDC tenant-registry、逻辑目录caller、runtime bindings和USER信任。原九条feed／publisher授权和下节三条owner授权不包含这些目标租户边，不能宣称总共只需十二条授权。每条按实际source／target scope逐项生成有限清单，不给USER catalog-read，不复用控制租户签名票。

证据：[现有连续编排](../../../tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressProvisioningService.java)、[任务retry与事件栅栏](../../../tianshu-service/stellar-enclosure-tianshu-admin/src/main/java/top/egon/cola/component/tianshu/admin/service/ingress/DdcTenantIngressPublicationService.java)、[B1固定角色](../../../tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/bootstrap/repository/PermissionBootstrapRepository.java)、[目标source-import](../../../tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/registration/catalog/service/PermissionSourceImportClient.java)。

## 3. 三条owner授权与18443接线

| 真实调用边 | 在原ACTIVE target grant上作CAS并集 | 原SERVICE client scope并集 |
| --- | --- | --- |
| 天枢Admin／ConfigPublisher → 守柄 | `service:tenant-ingress:identity-provision` | 天枢添加此项 |
| 天枢ConfigPublisher → 剑身 | `service:tenant-ingress:authorization-execute` | 天枢再添加此项 |
| 剑身 → 守柄 | `service:tenant-ingress:identity-verify` | 剑身添加此项 |

仅此owner增补为**两次既有client scope更新 + 三次既有grant CAS更新**，新增Client／Source／Resource及grant行均为0；既有ID、issuer、audience、credential generation和旧scopes保留，版本执行前fresh读取。旧受限owner helper需补有限操作能力，或走已合法授权的原生管理接口，不直接SQL写授权。scope配置变更会撤销相应旧SERVICE票，须在下一维护窗计划暂停内执行并用原凭据重取、回归旧scope；撤回scope也不能恢复旧票。

**18443采用原JVM附加TLS connector**：守柄2Pod、剑身3Pod，沿用命名PEM bundle与现有Boot/Tomcat SSL定制能力；不启用全局`server.ssl`，不改旧主端口，不并入18129专用ACK连接器。新增两个私网ClusterIP Service，TLS在实际后端Pod终止，无跨Pod明文代理跳转。

- 守柄仅允许三个精确POST：`identity-provisions:validate / :execute / :verify`；剑身仅允许 `authorization-provisions:execute`，均在既有 `/internal/v1/tenant-ingress/` 下。
- Engine Valve按真实Connector对象、原始Host／URI、POST分流，拒绝query／编码别名／其他路径；专属handler或安全链再要求Connector身份，旧18120／18124／18128不能绕入owner调用。原Bearer验签、scope、issuer、audience、source及tenant验证全部保留。
- CNP按精确namespace+SA+app/stable角色限定18443来源，并以互补deny覆盖旧namespace全端口allow；不以粗放`cluster` deny误伤合法caller。不开放给world／host／remote-node或kubelet，不改旧probe、Route和Service目的。
- 服务证书SAN为两私网Service FQDN，复用原方案的两份control叶证书。TLS冷启、并发、错误SAN／身份／scope、旧端口别名绕过和对原SERVICE的影响必须实测。

### 只读重核容量与PG

Kubernetes样本为 **2026-12-03 04:56:43–45Z（Puerto Rico 00:56）**；PG实际抓取为04:59:44.249Z，查询04:59:57.521Z。证据见[只读容量回执](../../evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/readonly-capacity.json)。

当前剑身在infra01／infra02／worker01，原“迁至worker01”已不适用。下一窗建议先将infra01上的一个剑身Pod迁往worker02，保持3副本硬反亲和；守柄固定两worker，天枢每host一Pod，四静态应用各在infra02／worker02一Pod，publisher在infra02。以下包含原B1.5全部新增项及原天枢authority预算，18443另外按五Pod各+20m／64Mi保守预留：

| 节点 | 当前requests余量MiB | 完整候选＋18443后的余量MiB | CPU余量m | Pod位 |
| --- | ---: | ---: | ---: | ---: |
| infra01 | 147.121 | 1107.121 | 4520 | 78 |
| infra02 | 1619.105 | 1107.105 | 4355 | 66 |
| worker01 | 1261.121 | 1069.121 | 3155 | 87 |
| worker02 | 1871.109 | 527.109 | 2670 | 72 |

同进程TLS新增0Pod／0PG池，预算增100m／320Mi。64Mi是保守规划，不是已测TLS需求；实测支持32Mi时总增量160Mi、最小余量591.109Mi。旧五容器15分钟工作集峰值639.504–668.906Mi，非RSS且不代表新TLS压测。正式增加资源时，原1Gi相等的request／limit须同时更新；保留Xmx384Mi、metaspace和PG池，不出现request>limit。守柄CPU相等的request／limit也同步。各放置约束、旧Pod／池退出、HPA冻结是容量成立的前提，开窗再fresh对照。

| runtime | 实测连接 | 窗口池上限 | 角色限额基线 |
| --- | ---: | ---: | ---: |
| 守柄 | 7 | 8 | 32 |
| 剑身 | 8 | 12 | 32 |
| 天枢 | 9 | 26 | 32 |
| 玉衡 | 9 | 22 | 32 |
| 瑶光 | 1 | 11 | 32 |
| 天机 | 3 | 19 | 32 |

runtime实际37，另app_ops1、exporter1、复制2。普通槽实配`200−6−3=191`。窗口上界`98应用池+6串行迁移/owner准备+6 app_ops+12其他=122/191`，余69；未来五cap候选157/191余34，本次不解冻。角色限额32及池上限来自B1.5基线，实际连接、实例槽配置和冻结副本已fresh核实；执行前再读角色限额／实挂池配置，B0串行复用预留，不增常驻池。

## 4. 改动仓库、封存及验收拍板项

| 仓库 | 最小变更 | 需重封镜像 |
| --- | --- | --- |
| `tianquan-jianshen-service` | skip策略及逐应用回执／重放，18443 TLS与真实Connector安全边界、针对性测试 | `tianquan-jianshen-admin` |
| `tianshu-service` | 目录gate／确定性续跑及严格授权回执校验、测试 | `tianshu-admin`；Admin／Config／ConfigPublisher／Observer共用新digest |
| `tianquan-shoubing-service` | 18443 TLS与owner专属Connector边界、测试 | `tianquan-shoubing-admin` |
| `platform-deploy` | 候选渲染、两Service／CNP／TLS／资源与placement、四目标scope与身份配置、有限owner工具源码、更新下一窗政策和验收 | 无新镜像 |

其余七个已封存镜像复用原digest：玉衡／瑶光Admin、Portal／剑身／天枢／玉衡静态前端、守柄AuthAssets。独立publisher复用玉衡Admin。需验证新三镜像的source SHA／JAR／FULL／OCI digest及实际catalog producer版本，控制目录仍完整激活相应新版本，不能用旧资格。

以下验收边界需与方案一起拍板，避免上线时才再发现缺口：

1. **接受Portal／剑身无默认角色，剑身管理磁贴缺席且受保护业务拒绝；正向Wujie覆盖天枢／玉衡基础工作台。** 若要求剑身工作台正向可用，另加两剑身scope／binding及合法有限角色，不放宽SYSTEM保护，也不能仍声称只有四scope。
2. **T04账号推荐在实际创建前准备两个专用ACTIVE主体，并作为本轮两租户initialAdminSubject。** 其随机密码仅工作区外0600；CREATE自然赋予上述基础角色，验收后禁用撤销并删明文。此项需明确批准替换上一轮初始主体映射，原两主体不重置或禁用。若必须保留原映射，则先指定有合法目标IAM权的操作者为独立临时用户赋同样基础角色，不能假定存在或借B1提权。仅有守柄membership不足以验证Wujie。
3. 两主租户走CREATE不会自然覆盖T08的ADOPT正向分支；完整T08需批准一个临时未绑定ADOPT样本并签收范围／清理，不能原工单改mode，也不能把离线测试充作该项实测。

头像链继续使用瑶光已有的本租户Portal USER／`portal:entry`与tenant+subject+fileId校验，无第五目标IAM目录或新增头像scope。下一窗仍完成登录／退出／Wujie／S3／跨租户／伪头／socket实测收紧及旧七域名与真实旧SERVICE业务回归；未实测项目不升格PASS。方案批准后再修改代码、生成最终参数／有限授权清单、重封三镜像，按原维护纪律fresh检查后开启新窗口，使用该窗口新备份。上线前由原owner受控CAS采用已审Fix revision，只同步已核对的具体对象，自动同步与HPA维持锁定；不触发旧迁移Hook，不切流。当前四App／17HPA及其source均不改变。
