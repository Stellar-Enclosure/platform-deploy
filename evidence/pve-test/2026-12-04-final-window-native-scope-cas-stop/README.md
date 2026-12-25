# 本窗阶段一原生 Owner CAS 停步回执

本窗未完成收官，最终 Spec 判定为 **NOT PASS / 运行态验收未完成**。阶段二与三均未进入。以下时间统一使用 UTC。原有十个正式镜像继续复用，未修改业务代码、未构建或重封镜像、未推送 GitOps 最终声明。

## 时间与结果

- T0：2026-12-04 13:30:10.806111；+120 为 15:30:10.806111，+180 为 16:30:10.806111，硬结束 17:30:10.806111。
- 备份门槛于 **14:08:38.192251** 通过，距 T0 38分27秒。三库当窗新备份经 storage02／原生 PG verify-full TLS 通道，独立身份从 S3 读回 **9/9** 文件并重算 SHA-256。
- 第一项原生 Fix 于 15:29:44.328972 开始；15:30:30 观察到非零返回后停止所有后续业务写操作，距 T0 **2小时00分19秒**。15:31 左右将本地窗口锁为 `WINDOW_ACTIVE_OBSERVE_ONLY`，随后只读取证。
- 三库仅 validate，保持 **守柄3／剑身2／天枢15**；本窗没有重跑任何 DDL。

备份逐文件完整校验见 [backup-SHA256SUMS](backup-SHA256SUMS)。manifest 本身 SHA-256：`d54ef0a5a18d201b48b7eb81be1e13754f27f4a33fe2e4a9dc2a85311d266904`。

| 数据库 | dump SHA-256 | 拓扑指纹 |
| --- | --- | --- |
| 守柄 | `d1cadb3d9ef07619a0d84b58f97a5b6c4d38b984423b440626a37fba4b8391f5` | `08c863d9ebe66bed824dd9b790b664503ebff7f370477e79e76c8a66f52e60c6` |
| 剑身 | `f5dbd187bd522b95191b384b0768a2f12bd0a7745becfa9e4abbded628078f0b` | `2dcb565ffa8b851ac39fe3f318b5f0201ea034654bd1fa5e4c06c71f097b2859` |
| 天枢 | `02d377fc79a0db9353dd62d86992b0703f4a379065ff3ac9f2c61db946cc48a1` | `aeb2c515fe3d6e4794b4d8bac8224e9c3c323b83957c23217953fe981743e999` |

## 已落地与现场健康

守柄2、Config2、剑身3、天枢4、Observer1、瑶光2与 AuthAssets2 已按封存镜像完成实际 Ready／运行执行体／原 Service 读回。玉衡继续保留此前受审的两个现有副本。AuthAssets 为 `sha256:adfe4a5b31955d188acf4590fd9f4a440b2bc7248478931690b753a2f7cb51af`，两个新 Pod 位于 worker01／worker02。守柄仍使用 `sha256:5237da42b2ca41c4ca35dddcd7ed520b2cc282e88683151f4d5f0470a717e6b4`。

停步后 **15:33:19.593487** 的只读守护复核通过：七组本窗恢复对象的原 UID／Pod／Service／JAR、原有四 App／17 HPA 与 Gateway／Route／TLS／持久化配置未出现意外漂移；旧七入口 **14/14 HTTPS／静态探针通过**。这不代替旧 HUMAN 5/5 或旧 SERVICE 功能回归。

仍为零的三个普通派发角色：`tianshu-config-publisher`、`yuheng-publisher`、`yaoguang-worker`。尚未签收其目录与运行依赖，所以未恢复。

原生 catalog 八组临时 actor 已开启；九条长期 ingress grant 已安装，两笔均有原生回执。剑身十八条目录 grant 只读计划已生成，**尚未执行 open**。控制五 scope／十一 READY、资格与 ACTIVE 也尚未升级。

AuthAssets 复核时，计入原候选四前端、独立发布器与 Ti TLS sidecar 的最窄预计余量为 worker01 **525.121 MiB**，PG 总预算 **122／191**。停步后 **15:44:00** 的新 PRIMARY 只读采样为 **35／191**（runtime34、ops1、migrate0、other0，不含采样连接），没有超预算。额外 Jian 私有 HTTPS sidecar 尚未部署，若纳入后续方案仍需更新逐节点核算。最新节点声明资源装箱见 [capacity-pool.json](capacity-pool.json)，这是 requests 口径，不是物理 RSS。

| 应用节点 | 当前 CPU余量(m) | 当前内存余量(MiB) | 原候选全部恢复后 CPU余量(m) | 原候选全部恢复后内存余量(MiB) |
| --- | ---: | ---: | ---: | ---: |
| infra01 | 4560 | 1203.121 | 4540 | 1139.121 |
| infra02 | 4575 | 1587.105 | 4375 | 1139.105 |
| worker01 | 3205 | 1389.121 | 3085 | 525.121 |
| worker02 | 2870 | 1511.109 | 2600 | 623.109 |

## 确切停步原因

原生 helper 返回 `B2_OWNER_SCOPE_STOP CLIENT_SCOPE_OR_CAS_DRIFT`，第一项天枢客户端 scope 增补未获得原生 `done` 成功回执。失败 Job、输入 Secret、非零退出与原 operation/write-once 标记保留，**不重放该操作**。

这次卡点在执行编排：Owner 计划把正常运行中的 client 行版本冻结成跨步骤静态基线。后台 SERVICE 签票会通过原生 client fence 和 grant fence 各推进一次行版本，计划在执行前失鲜。精确只读账本已把全部版本增量对齐：

| client | 原计划版本 | 15:37:02 实读版本 | 成功原生 SERVICE 签票数 | 版本增量 |
| --- | ---: | ---: | ---: | ---: |
| 天枢 | 22992 | 23024 | 16 | +32 = 16×2 |
| 剑身 | 20586 | 20610 | 12 | +24 = 12×2 |

同次事务读回中，两客户端 scope、credentialVersion 保持原值；尝试后的 `CLIENT_CONFIGURATION_CHANGED` 成功审计为 **0**。更早的独立停步读回也确认三条 grant 的行 ID、版本和 scope 完全未变。**未观察到目标 scope 增补提交**，原生成功回执仍缺失，原尝试标记继续保留。封存 f423 JAR 内的 Mapper 与当前受审源码逐字节一致，该签票版本栅栏没有被放宽。

详见 [原生版本因果读回](native-client-version-causality.json) 和 [原件 SHA 索引](evidence-index.json)。这不是需要更换业务镜像的启动缺陷，也未发现凭据代次变化或未授权 scope 扩张。

采集工具遇到的三项模型错误另保留原始失败件：静态探针跨主机时钟毫秒偏差、Nginx 合法无 initContainerStatuses、历史 ref 与构建 SHA 被错误等值。均先停止、只读验证后按真实合同修正，未把失败样本改成成功。AuthAssets 调度到硬约束允许的 worker 后也经原容量模型重新实测装箱，未重复 CAS。

## 双租户 T01–T09

两个租户尚未创建，以下全部为**未执行／被阶段一前置阻断**，不能合并为 PASS。

| 用例 | 内容 | test1 | test2 |
| --- | --- | --- | --- |
| T01 | listener／Route／三头／固定后端 | 未执行 | 未执行 |
| T02 | 路径、深链、assets/config.js 与回源 | 未执行 | 未执行 |
| T03 | 双租户与双 tab 会话/storage 隔离 | 未执行 | 未执行 |
| T04 | React登录、Wujie、剑身 IAM 拒绝、S3头像、退出 | 未执行 | 未执行 |
| T05 | 18128／旧口／重复与伪造 Header 负向 | 未执行 | 未执行 |
| T06 | 跨租户／issuer/audience／业务越权 | 未执行 | 未执行 |
| T07 | ACK／epoch／租约／隔离故障与恢复 | 未执行 | 未执行 |
| T08 | 双 CREATE、WAITING_CATALOG 续跑、独立 ADOPT | 未执行 | 未执行 |
| T09 | 新旧并行与浏览器/API/SERVICE 全回归 | 未执行；仅旧静态/TLS14项通过 | 同左 |

旧 HUMAN 一冷四热门槛为 **0/5**，未发起登录和带副作用的权限 GET。新 `/login` 实际浏览器、头像、Wujie 与控制管理入口均不能声称验收通过。专用 Namespace、新发布器及四个 web-path 未创建，故六项 Namespace 后置 Dry-Run 尚未执行。通配 listener 未追加，18128/18129 尚无本窗实测最窄 CIDR。

## 阶段二、三与凭据

旧七 Route、七 listener、七 DNS 记录及旧根静态对象均保留；没有进入旧入口下线，未触碰内部 SERVICE 身份链、18120 token Service 或 AuthAssets。四个 Argo App 继续暂停，17 HPA 配置继续原冻结值。未提交最终 GitOps 状态，未做 Zero Diff，未恢复自动同步／自愈或 HPA；不能声称 Synced／Healthy 收官。

没有创建 QA 主体、ADOPT 样本、临时 HUMAN 会话、密码投影或跨阶段 QA Secret；相应清理为不适用。Owner 的八份临时 catalog 凭据与五份待接线 ingress 凭据在工作区外 0700／0600 保护，未输出正文或提交 Git。失败 Fix Job 与输入 Secret 按纪律保留。

**catalog 命令的 16:07:51 到期仅是操作许可窗口，不会自动禁用这八组 actor。** 当前仍需原生 close，不能用到期替代清理回执。按用户异常停步要求，已单独请求只做这项补偿收尾的确认；批准前不改 observe 状态、不绕过守卫、不执行额外数据库写入。九条长期 ingress grant 不属于该临时 close 的删除范围。原生 close Job 现已本地渲染并绑定原八 actor／operation／open journal，1个授权与11个拒绝用例离线通过；尚未签发现场许可或执行。

备份专用 storage02 SSH master 与本地29673通道已关闭；本窗本地 `pgpass`、`pg_service.conf` 已精确删除并确认不存在。未删除历史 E2E 源文件、未触碰原集群 Secret，详见 [cleanup-status.json](cleanup-status.json)。

## 最小续接方向

1. 先以原 UUID／command／open journal 原生关闭八组临时 catalog actor，取得实际回执后销毁其临时明文；失败 Fix Job 与其证据保留。
2. 修正 Owner 操作编排，保留所有身份、scope、credentialVersion、source 与严格 native CAS 校验，把会随签票推进的行版本在单步原生操作内新鲜读取并在事务边界使用；不对绝对版本放宽容差，不盲目重试原尝试，不改十个业务镜像。
3. 在下一次明确续接授权下重新只读核对当前现场并取当窗新三库备份9/9；本窗已有原生配置与正常业务写入，不能再以“零新写”理由复用旧归档。按原顺序补齐 scopes、FULL 与资格证据、派发角色和旧 HUMAN 5/5，再进入双租户。
4. 三份保留前端 FULL 已从原生 ACTIVE 与实际 OCI/build witness 完成互证，但运行策略与依赖资格仍需独立现场证据；不得把静态200/Ready或历史采集替代资格。全部 T01–T09 真正通过，才进入旧入口下线与 GitOps 收口。

本报告仅记录停步和已采证据，不授予任何新数据库、集群或切流操作权限。
