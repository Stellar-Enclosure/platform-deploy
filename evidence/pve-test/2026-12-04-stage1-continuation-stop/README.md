# 阶段一续接停步报告

**本轮未收官，Spec 为 BLOCKED。阶段二旧入口退役和阶段三 GitOps/Argo 恢复均未开始。**

## 维护窗与停步

原 T0：2026-12-04 07:24:02.706935 UTC。09:57:22 玉衡恢复通过。10:19:17.498062 UTC 在瑶光缩容前因自有 SSH ControlMaster 通道不可用停步，距 T0 175分14.8秒。无瑶光缩容请求。原10:24:02.706935 UTC新阶段截止不延长；自有明文投影及隧道于10:24:00.879542 UTC清理。

实际观察为 Mac 的本窗 control socket 已消失；受保护只读采集失败，另一只读查询超时。经既定 ProdPVE92 跳板成功重连，仅作只读健康复核、PG预算读回与自有传输/临时文件清理。**socket消失的直接原因未建立；没有证据据此判定数据库或集群故障。**

你已签收的守柄一次自然恢复异常原件保留；本次未用后续成功覆盖它。工具层另修复了共享PG角色误识别、显式null EndpointSlice、按文件名重放回执及OID序列化等误报，均未改业务镜像或降低现场安全守卫。原STOP均按位归档。允许的Observer软亲和落点改由实测worker01重新装箱签收，未改调度Spec。

## 备份、validate与JWKS

三库3/2/15的9/9独立SHA读回按你的条件复用；启动前原生历史/checksum/拓扑/Outbox实读及连续WAL审查通过。原manifest SHA-256为 `fae05fb032fa62298f158ea7065e0c5a904a6748ddbf24dde761a08a4cdb7f91`。仅validate，未重跑DDL，无本机Docker演练。备份复用证明只覆盖启动前时点，启动后的正常原生写入不计为零写入。

10份身份Secret的server dry-run、UID/RV CAS和独立读回均10/10 PASS，只改jwks.json；新generation=2，公钥投影SHA `de03b591225c658e1a2434489470415d37ecbce108abc6b6cae9d3d6026f2f98`，有效至2026-12-11 08:35:35 UTC。原生trustVersion与配置floor保持0/0，其他凭据和各原field owner保留。

三库原拓扑指纹：

| 库/历史 | 指纹 |
| --- | --- |
| 守柄3 | `08c863d9ebe66bed824dd9b790b664503ebff7f370477e79e76c8a66f52e60c6` |
| 剑身2 | `2dcb565ffa8b851ac39fe3f318b5f0201ea034654bd1fa5e4c06c71f097b2859` |
| 天枢15 | `aeb2c515fe3d6e4794b4d8bac8224e9c3c323b83957c23217953fe981743e999` |

## 停步后的真实运行态

10:21:41 UTC重新只读采回；各现有非零副本均Ready。守柄重启计数仍为已签收0/1，其余表列现有Pod为0；不能将0副本角色算为运行健康。

| 工作负载 | Ready/期望 |
| --- | --- |
| `tianquan-shoubing-stable` | 2/2 |
| `tianquan-jianshen` | 3/3 |
| `tianshu-admin-stable` | 4/4 |
| `tianshu-config` | 2/2 |
| `tianshu-config-publisher` | 0/0 |
| `tianshu-observer` | 1/1 |
| `yuheng-publisher` | 0/0 |
| `yaoguang-worker` | 0/0 |
| `yuheng-admin` | 2/2 |
| `yaoguang-stable` | 2/2 |
| `tianquan-shoubing-web` | 2/2 |

新守柄digest仍为 `sha256:5237da42b2ca41c4ca35dddcd7ed520b2cc282e88683151f4d5f0470a717e6b4`。剑身9f13cb24…、天枢9e410992…、玉衡080000d7…已运行；瑶光和守柄Web尚是原运行镜像，**没有宣称10个候选镜像均已上线**。本轮无代码推送、无重封镜像。完整已封存集合在[sealed-artifacts.json](sealed-artifacts.json)。

10:22:55 UTC，PG ordinary使用34/191（runtime33、ops1、migrate0、other0），未识别退役peer为0。静态全恢复模型为122/191、预算余69；该模型不是当前实际使用量。09:37实采/允许落点的最终内存预测最窄worker01余557.121Mi；未因未执行的旧静态下线虚增余量。

## 验收、旧入口与GitOps

[test1/test2 T01–T09](acceptance.md)均NOT RUN，旧HUMAN门槛0/5未执行，18128/18129未启用、CIDR未实测。控制目录升级、原3条owner scope变更、两个租户/ADOPT样本、专用Namespace/6项后置dry-run、4静态前端/独立发布器和Gateway通配listener均未进入实际变更。

10:21只读确认旧7HTTPS listener与Route仍在、Gateway/Routes健康、静态TLS探针14/14 HTTP200；旧DNS及内部SERVICE身份链未删改。4个Argo仍暂停、17个HPA仍冻结，没有自动同步恢复、没有HPA解冻、没有切流或旧入口下线。旧动态/API/SERVICE真实回归尚缺证据，不判通过。

## 清理与续接条件

本轮QA主体、ADOPT样本、HUMAN Token、QA临时Secret创建量均0；没有三条临时ingress业务权限增补。工作区外自有pgpass与pg_service.conf已删除、两级自有维护socket均确认不存在；原凭据源和完整备份保留。[清理回执](cleanup.json)。没有把未创建的账号写成已禁用/重置。

续窗应先取得新的T0及维护暂停边界，复核当前3/2/15、全部Pod/UID/重启、冻结状态、节点/PG/旧入口及JWKS有效期；由于后端已启动发生正常写入，原零新写入复用条件不再自动成立，应按新窗三库备份与独立逐文件SHA重新过闸，仅validate不重跑DDL。先完成瑶光兼容升级及AuthAssets，再依次控制OAuth/目录FULL资格绑定/三派发角色、旧HUMAN一冷四热、两个目标目录与真实浏览器T01–T09。阶段一全过及约定清理后才允许进入旧入口退役，之后再GitOps零漂移与Argo恢复。保留10已封存镜像，无需重封。

[窗口](window.json) · [运行态](runtime.json) · [PG预算](pg-budget.json) · [SHA清单](backup-SHA256SUMS) · [validate](database-validate.json) · [JWKS回执](jwks-publication.json) · [备份复用](backup-reuse.json) · [执行回执索引](action-receipts.json)
