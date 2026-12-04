# Phase 4B-2 停步报告（UTC 2026-12-04）

**本窗因守柄正式镜像实际启动失败停步，未完成上线，Spec 为 BLOCKED。旧动态 API／SERVICE 尚在维护暂停。** 原七域名、TLS、静态入口、Route 和 Service 目的保持；旧入口尚未达到上线后的动态回归门槛。

T0 为 **01:35:27Z**，正式停步 **02:39:27Z**，执行到停步约 **64 分钟**。随后只读取证、整理本地文件并清理临时凭据，没有继续部署、目录激活或租户开通。四 Argo 自动同步暂停、17 HPA 冻结不变；没有提交 Argo 同步操作。详见 [维护回执](maintenance.json)。

## 已完成与实际停止点

1. fresh expectedContext/API/CA/集群 UID、旧 Gateway/七 HTTPS、四 App、17 HPA、10 镜像 manifest/config 和 PRIMARY/容量基线通过。剑身原镜像 infra01 副本迁至 worker02，旧 SERVICE 在迁移前后各有一次真实 200。共同停写后 8 个目标的 15 个旧 Pod 全部退出，三库活动与 Outbox 两采样通过。
2. 三库当窗备份与独立保存侧逐文件 SHA-256 读回于 **02:11:13Z（T0+35分46秒）** 完成；9 项全匹配。没有本机 Docker 或恢复演练。归档位于 `s3://cnpl-10-pg-test/tenant-ingress-b2/phase4b2-rerun-20261204T013527Z/`，本窗新归档与原代际保留。完整摘要见 [备份读回](backup-readback.json)。
3. 守柄 OAuth 2→3、剑身 IAM 1→2、天枢 12→13→14→15 及最终 validate 全部通过。停步后再次 PRIMARY / verify-full / READ ONLY 逐行核验成功，见 [最终 SQL 历史与拓扑](database-history.json)。CLI 未观察到 COMMIT_UNKNOWN。剑身物理校验器原误把两个 `ON public.rbac3_audit_log` 的索引查到 `jianshen_iam`，保留失败证据后修正本地索引 schema 推导，完成整套真实只读校验；未重复该 CLI。
4. 新增两份天枢持久化 ConfigMap 与迁移输入同 SHA；三个 wave App 的 source 指向已推送并读回的完整无 Hook revision `55e6747f7ab97a761ab199f7a6186945bc9c6781`，shared 原位。8 个已停写模板已更新且保持 0；Ti 12s 仅在 stable。7 份真实 TLS Secret 和 4 个精确 DNS A 完成创建与读回，见 [基础设施回执](infrastructure.json)。原七 DNS、TLS 与 Gateway 保留。
5. 守柄按新模板从 0→2 启动。两 Pod 实际 imageID 为签收的 `5ee77be5…`，init 成功，主容器反复 exit 1，0/2 Ready，触发停步。两个日志均为 **MAPPER_XML_CONTRACT_MISSING**。真实封存 JAR 已加载两个新增 DAO 的 XML，但继承接口要求的 3 个映射各缺一份，共 6 项。根因、测试漏检原因和最小修复建议见 [blockers.md](blockers.md)、[实际错误](startup-failure.json) 与 [五个正式 JAR 扫描](mapper-scan.json)。没有关闭校验器、修改旧镜像或重启下一后端。

## 三库备份 SHA-256

| 数据库 dump | SHA-256 |
| --- | --- |
| tianquan_shoubing_test.dump | `c5a2440043fc9af0706768f813db8f5e12ae8b25da99acd6a77596d55f48a86d` |
| tianquan_jianshen_test.dump | `c92dc9e43d499e5a43e16d2a1d7d0d884470d4a00a67b92edacdd600eb85f1a2` |
| tianshu_test.dump | `94b389402e404720fdd5cd1bb07d6ec4380aee8ff9e791641bfc87c7c13f07f8` |

## 当前现场与未执行项

- 守柄 Deployment 为 2 副本、0 Ready，保留失败重启现场。剑身、天枢 stable 与计划暂停的 config/observer/publisher/worker 仍为 0；canary 为 0。8 个冷启动模板包含最终镜像，但不能当作 Ready。四 Argo 自动同步仍暂停；wave-a 为 Degraded、无同步 operation。完整状态见 [cluster-stop.json](cluster-stop.json)。
- 25 个原 Service、8 个原 Route 的 UID/spec 没变；Gateway UID/RV/class/spec 与原 7 listener 没变，未追加通配。17 HPA UID/spec 原样。停步后旧七域名静态/TLS **14/14**，见 [真实只读回执](legacy-static.json)。这不代表旧动态 API／SERVICE 已恢复。
- 专用 Namespace 尚未创建，所以六发布器对象后置 server dry-run、VAP 实装与运行反例均未运行；四 path 前端与独立 publisher 未部署。9 个可操作对象的精确 template CAS server dry-run 通过，8 个零副本模板 CAS 实装通过；完整 wave SSA 预检的维护副本/字段归属冲突被保留，**未用 force-conflicts，未整波同步**。两个后续 stable 还须真实 drain 后再作各自预检。
- 控制 FULL/READY/资格/ACTIVE、9 条新 grant、18 条目录 grant CAS、两 client/三 owner scope 增补均未执行。旧 HUMAN 一冷四热 0/5，未原生登录或打开 E2E 明文源。test1/test2 CREATE、临时主体和 ADOPT 样本创建数均 0，T01–T09 两租户全部未运行，见 [验收矩阵](acceptance.md)。18128/18129 未启用，实际 socket peer CIDR **未测量**，未放宽网络。
- [10 镜像封存清单](artifacts.json)沿用已签的两新八复用。此次只实际启动了守柄目标镜像；其余不以模板更新冒充上线。当前守柄制品有真实启动缺陷，不能作为已通过制品继续投用。

## 下一轮前置与恢复建议

优先先离线修复守柄两 DAO 的模型契约：绑定保留精确读取/claim/tenant+version CAS；不可变操作回执使用显式追加，不开放 UPDATE、软删或硬删，不改 DDL、校验器或权限。只重新封存守柄 Admin，受改 Maven 模块用新不可变坐标，其余 9 个镜像摘要复用。用真实生产启动校验器验证修复前失败、修复后正常启动，并补齐事务/租户/冲突/复放负向；其他 4 后端的同类 Mapper 扫描为零缺失，完整 Boot 仍需验证。

另已在本地暴露并修复原生 Owner 工具的 effective-owner `pg_stat_ssl` 可见性误判；同一物理连接只读验证 PRIMARY/TLS 后恢复原 owner，明文连接及错误 OID 拒绝。该工具没有在现场执行，也未改变本窗三个 Admin 镜像。下轮必须复核工具回执与最终执行字节，不能用外围 TLS 证明替代 native guard。

当前三库已是 **3 / 2 / 15**，后续新窗必须以该状态做 fresh 基线、新三库备份及独立读回，已完成迁移只 validate，禁止再次当作 2 / 1 / 12 执行升级。没有联合恢复就不能把旧二进制直接拉起。若选择恢复旧动态服务，必须按已约定的三库共同备份与对应旧发布整体恢复方案另行确定操作；本窗按明确停步要求保留现场，没有自动回拨。

在守柄修复、控制目录与旧 HUMAN 5/5 闸门通过前，不恢复 Argo/HPA、不切流或下线旧入口。通过后仍需完成双租户全量实测，才可决定 Spec 是否 PASS。

## 清理与证据

无 T04 主体、ADOPT 样本、HUMAN 会话或头像对象需清理；历史主体和密码未改。两次维护前 SERVICE 烟测的明文与票已由原 trap 清理。本轮本地 PG passfile、守柄 DB password/KEK 投影 3 件已删除并确认不存在；本机 relay 和专用 SSH master 已关闭。七张叶的临时私钥 staging 已按 TemporaryDirectory 清理，正式 Secret 保留。原凭据源、CA、数据库备份和恢复证据保持，真实敏感日志仍在工作区外 0700/0600。见 [cleanup.json](cleanup.json)。
