# 有限补偿与实时 CAS 修正回执：新 B2 T0 前停步

**本次第1项有限补偿已完成；第2项 Owner 编排修正已实现并通过隔离验证；第3项三阶段上线尚未开始。最终 Spec 为 PARTIAL，不能签 PASS。**

新业务维护窗 T0 尚未记录。旧窗 T0／硬截止／STOP 和原审计保持原样。以下时间均为 UTC；本次有限补偿采用 2026-12-05 01:07:03 的独立授权，未回写或延长旧维护窗。

## 1. 八组临时 catalog 与失败现场收尾：已完成

- 沿原 operation `210ab66a-4f5a-40c9-a6d9-64729b8fcd09` 使用原封存守柄镜像、原生 Owner、事务／CAS 和原 open journal 执行 close。
- 原先4组 DISABLED 已恢复 DISABLED；原先4组 ACTIVE 保留原状态与 grant，按原生语义轮转临时凭据使本轮口令失效。八份本地 catalog 明文均已删除并核验不存在。
- 原生 close 回执 SHA-256：`6da55ec4f7540b40ec19f452ecb97578ff9c587b447f1b27fa5cc9ab8afc0b9e`。
- close 前后均通过同一固定 PRIMARY、OID17153、TLS verify-full／TLS1.3、只读事务核对原五个 ingress client 和九条 grant，行ID、凭据版本、scope、grant／audience版本及 ACTIVE 状态精确一致。九条长期 ingress 授权及其活动 marker 保留。
- 确认旧 Fix Job 已 Failed 且无 active 后，按原 Job／输入 Secret UID precondition 删除，读回两对象均不存在。
- 将 `b15-catalog-open`、`b15-catalog-close`、`fix-owner-add-tianshu` 三条已闭环 marker 原字节与 SHA 归档后，从活动 ledger 释放。旧 command、失败日志、Pod／Job物证、因果账本、操作号与审计未删除；旧批次不允许重播。
- 全部补偿完成时间：**2026-12-05 01:17:42.541703 UTC**。

[补偿完成回执](compensation-receipt.json) · [原件索引](evidence-index.json)

## 2. Owner 实时 CAS 与有界短重试：已实现、隔离通过

本次只修改独立运维 helper／Python 编排，不修改守柄／剑身／天枢业务代码、Starter、依赖或已封存十个业务镜像。没有发布新 Maven 坐标或重封镜像。

- 每步在原生 CAS 前，以新的 REPEATABLE READ 只读观察核验完整2个 client／3个 grant 前缀、scope、credentialVersion、source／manager、audience与安全投影，再采用实读 client version。
- 将同一快照的成功 SERVICE 签票审计作为版本增量证据。允许的版本进度为：anchor版本＋已完成自身 scope 步骤＋已完成自身 grant 的原生 client fence＋2×新增成功签票数。没有签票证据、配置变化、凭据／source／安全投影漂移或版本回退均拒绝。
- 仅对明确未提交、可由正常签票精确解释的原生 CAS 冲突，允许**初次尝试＋最多3次短重试**。退避100／200／300毫秒，每步以45秒与命令期限中更早者为再发起边界。
- native 已返回后的读回失败、提交未知、未识别异常均保留现场并停止，绝不重发。已有同 operation 的 `.done` 仅核验原回执。
- 顺序保持天枢 client → 剑身 client → 天枢至守柄 grant → 天枢至剑身 grant → 剑身至守柄 grant；仍为2个原 client、3个原 grant、0新增行，SYSTEM 与原事务／审计／Outbox 不变。

运维 helper SHA-256：`a54d051a7e94b995deaeec4fd2d5278d482f9ad9ac0f8d0a084b693100ac4176`。这是运维执行件，不是第11个业务镜像。

| 验证 | 结果 |
| --- | --- |
| Java隔离语义14项 | PASS |
| Python协议／基线／回执5项 | PASS |
| 正式 f423 守柄 fat JAR Boot Loader plan | PASS：2 client、3 grant、0新增行、最多4次CAS尝试 |
| pve-test上新scope增补 | 未执行，等待开窗前置通过 |

[验证结果](live-cas-verification.json) · [Java日志](java-semantics.log) · [Python日志](python-contracts.log) · [正式Boot计划](formal-boot-plan.log)

`operator-source/` 保存本次源码与测试的原字节供审查；它是源码存证，不能从这个证据目录直接执行。原执行目录为工作区外的 `catalog-prep/fix-owner-live-cas/`，使用其 ROOT.md 指定的新保护 case／新T0／新只读anchor／真实回执；不得套用旧过期许可。

## 3. 开新 T0 前的实际阻塞：Config 两次元空间 OOM

只读预检发现两个 `tianshu-config` Pod 的 Deployment UID／generation／完整规格、镜像、节点和 Pod UID 集合均与已签收基线相同，但 application 容器各有一次新重启。

| Pod尾缀 | 上一进程退出UTC | 退出码／K8s原因 | previous日志确证 | 当前 |
| --- | --- | --- | --- | --- |
| xsvf9 | 2026-12-04 22:55:55 | 3／Error | `java.lang.OutOfMemoryError: Metaspace` | Ready，restartCount=1 |
| 49mmr | 2026-12-04 22:58:26 | 3／Error | `java.lang.OutOfMemoryError: Metaspace` | Ready，restartCount=1 |

当前配置仍为 `-Xmx384m`、`-XX:MaxMetaspaceSize=160m`、`-XX:+ExitOnOutOfMemoryError`；每Pod request900Mi、limit1Gi。本次未改任何 JVM 参数、资源规格、Pod、HPA 或镜像。

两原容器在退出前一小时的 working set 峰值约为 **632MiB／674MiB**，低于1Gi。Kubernetes 记录不是 `OOMKilled/137`；退出原文直接指向 JVM 的 Metaspace 上限。working set 不是 Metaspace 使用量，也不是所有 native memory 的严格上界。

真实 Prometheus 查询中，两Pod均有 `up` 和容器 working-set 历史，但 Metaspace used/committed/max、class loaded/unloaded、process-start 六组JVM指标在所查标签范围内均无样本。标准JDK路径也未发现现成 `jcmd`。**目前只能确证退出原因为 Metaspace OOM，不能据此宣称已定位类加载泄漏、碎片化或仅为固定上限不足。**

源码定向走查未发现 Config 请求入口逐次创建 ClassLoader／显式生成类；YAML／JSON mapper 是静态实例，Kubernetes客户端在构造阶段创建。故也不能把 OOM 前最后一笔普通 `/internal/v1/config/snapshot` 访问认定为根因。

原预检失败与后续分项原件均保留，没有把 current Ready 改成零重启或偷偷接受新异常。

[Config事件回执](config-metaspace-incident.json) · [内存观察边界](memory-context.json)

## 4. 保留的健康与安全边界

2026-12-05 **01:28:37 UTC** 分项实读：旧七入口14项HTTPS／静态探针全部200并通过CA／主机名验证，Gateway与旧Route Healthy；四App继续暂停、17 HPA保持冻结，原DNS／TLS／持久化ConfigMap一致。其余七组工作负载的规格／镜像／Pod集合及重启计数没有出现本次Config同类差异。

未创建专用Namespace、四个web-path或独立发布器，六项Namespace后置Dry-Run尚未执行；未追加通配listener，18128／18129没有本次实测最窄CIDR。旧七入口未删除，内部SERVICE链、18120 token Service、后端ClusterIP及 AuthAssets保留。未进入阶段二或三，未做最终GitOps提交推送／Zero Diff／Argo恢复。

新窗尚未开始，因此没有把上窗备份当作本窗新备份，也未新执行三库validate或DDL。目标历史仍按3／2／15在未来新窗重新validate，绝不重跑已完成DDL。旧HUMAN冷／热门槛本次0/5，双租户T01–T09、ADOPT、真实浏览器/Wujie/S3头像均未执行，不能签PASS。

没有创建QA主体或新HUMAN会话。八份临时catalog明文已销毁；五份长期ingress凭据仍在工作区外0700/0600目录等待后续受保护Secret投影，未误删。已关闭本次storage02备份读取SSH通道并删除本地 `pgpass`／`pg_service.conf`，本地控制socket不存在。

## 5. 继续前需要闭合的事项

当前新增阻塞是 **Config 元空间稳定性**。优先使用现有运行时只读诊断确认当前Metaspace占用、加载类／ClassLoader数量及是否持续增长；若证据支持固定上限不足，再评估仅调整Config专用上限并重算native内存余量。保持 `ExitOnOutOfMemoryError`、1Gi边界与PG连接预算，不以关闭故障保护、盲加内存或当前Ready替代修复证明。

本轮没有证据要求为Owner CAS重封业务镜像。三份保留静态前端的FULL已从原正式CI与原生ACTIVE逐字段互证；已批准标准允许FULL独立于静态OCI，不需要因“未内嵌FULL源文”重封。其当窗实际分发、策略绑定与依赖就绪证据仍需在真正资格阶段采集。

Config异常闭环后，继续使用本轮已授权的实时CAS与三阶段顺序：新T0 → 当窗备份9/9和validate → scopes/派发/FULL/资格/绑定与旧HUMAN5/5 → 新入口与全量双租户验收 → 旧入口下线 → GitOps/HPA安全收口与Argo恢复。禁止绕过Config预检或任何前序完整验收。
