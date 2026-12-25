# Metaspace 观测前置缺证，尚未开启新 B2 T0

2026-12-05 11:12–11:31 UTC 完成现场只读核对。当前状态是 `HOLD_OBSERVABILITY_GAP`。本次未调整现场 JVM 参数、未滚动服务、未开新业务维护窗，最终 Spec 尚不能判为 PASS。

## Metaspace 与类加载核查

| 组件 | 当前 Ready | 已有重启 | 实际上限 | 实测与判断 |
|---|---:|---:|---:|---|
| tianshu-config | 2/2 | 两副本各 1 次历史重启，本次未增加 | 160 MiB，Xmx384m，900Mi request / 1Gi limit | 两次历史退出明确为 Metaspace OOM；当前没有可用的 Metaspace、类加载指标，暂不能区分基线紧张与持续增长。 |
| tianshu-admin-stable | 4/4 | 0 | 已为 256 MiB，Xmx384m，768Mi request / 1Gi limit | 无需重复调整到 256m；当前也缺 JVM 内存、类加载指标。 |
| tianshu-observer | 1/1 | 0 | 128 MiB，Xmx256m，512Mi request / 768Mi limit | 两次直接读取约 105.830→105.842 MiB，间隔约 12.6 分钟，仅增长 12 KiB；committed 不变。这个短期内存观测未显示紧迫上限问题，仍缺类加载指标。 |

7 个 JVM 的实际 Prometheus 管理端点均通过短时、受控 port-forward 读取，HTTP 200。Config/Admin 的业务指标存在，但没有 JVM memory/classes/GC 指标；这不是把无采样曲线当成零。Observer 的独立 worker 注册了内存指标，没有注册类加载指标。

封存 JAR 的依赖包含 JVM binders。两个 Config 的实际启动日志显示 `prometheusMeterRegistry` 在 `meterRegistryPostProcessor` 创建期间过早实例化，紧接着出现 `idpMeterRegistrySupplier`；对应封存 Starter 的 Supplier 创建路径提前调用 `ObjectProvider.getObject()`，与丢失 JVM 指标绑定一致。这个证据解释指标缺失，不构成 Metaspace 泄漏根因判定。本轮不修改业务代码或重封镜像。

已验证其他现成只读入口：实际 JRE 缺少 jcmd/jstat 程序及 jdk.jcmd/jdk.attach 模块；没有可读 PerfData 文件或对应映射；Config/Admin `/actuator/metrics` 为 401。未放宽管理端点权限，未注入代理、开启 JMX 或强制 GC。

11:31 UTC 的 cgroup 直接读回显示 Config 两副本 memory.current 约 700.9 / 722.7 MiB，距 1Gi 上限分别有 323.1 / 301.3 MiB；Admin 四副本余量约 295–404 MiB，Observer 余量约 266 MiB。各 `/tmp` 当前用量不足 5 KiB。上述是容器与临时目录容量，不能替代 Metaspace 或类加载趋势，诊断执行前仍须重新实测。

## Config 候选变更预检

实际 API 的 Server Dry-Run 已通过。JSON Patch 对 UID、resourceVersion、完整原 spec 做三个 test，只替换 `JAVA_TOOL_OPTIONS` 中 `MaxMetaspaceSize=160m` 为 `256m`。实际读回仍是旧 spec，代次不变。

- 1 个字段变化；镜像、Xmx384m、900Mi request、1Gi limit、两副本、现有零 surge 策略不变。
- 受保护 Dry-Run 回执 SHA-256：`98dc4a93eff0fd701eb087f35d75bf42912f017074abaa528fbfd637c9cda8e2`。
- 这不是现场 rollout PASS。执行前必须重新采集 UID/RV/完整 spec，不能复用当前 RV 直接提交。

## 现场保全核对

11:25 UTC 的独立只读核对通过：8 组核心服务和 AuthAssets 共 18 个已登记 Pod Ready，实际服务端点及在运行 JAR 与既有封存证据一致；Config 的历史重启原样记录。旧 7 域名首页及静态健康共 14 项全部 HTTP 200、证书及主机名验证通过。

4 个 Argo Application 仍暂停，17 个 HPA 的冻结规格未变；Gateway 仍保留原 7 个精确 HTTPS listener；旧 Route、Service、DNS、TLS 与受保护配置保持。3 个派发角色仍为零。没有新数据库连接凭据或 QA 主体凭据产生；本轮未执行数据库操作。所有临时 port-forward 和本轮 SSH master 均按进程归属关闭。

## 续接点

建议补签 [最小原生诊断方案](diagnostic-attach-proposal.md)，取得 Config 自身的有效趋势，再按原批准条件决定是否执行 160→256m。原三阶段上线、旧入口下线、GitOps 恢复的授权与顺序继续保留；当前未越过前置闸门，也未声称新备份、T01–T09、旧入口下线或 Argo 收敛已完成。

原始完整响应、运行态清单、二进制和日志仅保存在工作区外 0700 目录，文件 0600。公开的 [观测摘要](observations.json) 只包含脱敏结果与原件摘要。
