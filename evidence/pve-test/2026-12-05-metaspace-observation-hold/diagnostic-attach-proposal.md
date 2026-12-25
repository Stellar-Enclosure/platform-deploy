# 最小原生 JVM 诊断补签单

## 请求批准的动作

为取得实际 Config、Admin 和 Observer 的 Metaspace 与类数量趋势，在当前 application 容器的 `/tmp` 临时传入同版本 Temurin 25.0.5.1+2 原生诊断工具，仅对已核验的 JVM PID 执行以下两条读取命令，每个 JVM 4 轮、约 60 秒间隔。Config 调整后的新 Pod 如需同等观测，复用相同工具与边界。

```sh
env JAVA_TOOL_OPTIONS= JDK_JAVA_OPTIONS= _JAVA_OPTIONS= \
  "$VERIFIED_TOOL/bin/jcmd" -J-Xms8m -J-Xmx32m -J-XX:MaxMetaspaceSize=48m \
  -J-XX:+UseSerialGC -J-XX:-UsePerfData -J-Dsun.tools.attach.attachTimeout=5000 \
  "$VERIFIED_PID" VM.metaspace basic scale=1

env JAVA_TOOL_OPTIONS= JDK_JAVA_OPTIONS= _JAVA_OPTIONS= \
  "$VERIFIED_TOOL/bin/jcmd" -J-Xms8m -J-Xmx32m -J-XX:MaxMetaspaceSize=48m \
  -J-XX:+UseSerialGC -J-XX:-UsePerfData -J-Dsun.tools.attach.attachTimeout=5000 \
  "$VERIFIED_PID" VM.classloader_stats
```

命令固定 PID，绝不对所有 JVM 执行。工具只读 metaspace 统计和类加载器表；第一条 basic 摘要无需 safepoint，第二条会产生短暂诊断 safepoint。首次原生 Attach 可能创建瞬时 `.attach_pid` 标记、发送诊断信号，并使目标 HotSpot 启动 Attach Listener 和同 UID 的 Unix socket。监听线程与 socket 可能保留到该 JVM 退出，所以它超出了纯管理 GET/已有文件读取；本执行人将此视为需要补签的额外动作。它不开放远程端口。

## 已备妥的工具

工具由官方 Linux x64 JMODS 在本地 jlink 生成，含原生 jcmd 所需模块；不包含业务代码，不改变任何已封存应用镜像。

| 项目 | 已核验值 |
|---|---|
| 版本 | Eclipse Temurin 25.0.5.1+2，匹配现有 JRE |
| 官方 JMODS SHA-256 | `dc3ddb2debedd571473622a77e847dc6627959e7031f0a8ff17ad88b8f4f7f20` |
| 官方完整 JDK 归档 SHA-256 | `760f91b22c3efc9bd1b64ff950598231be82928cc807e30691a0e7a2995a62c0` |
| 最小工具归档 SHA-256 | `05b0b6bedad487a7c9014aaf3285b70f09167dcf223ac42a996d78580e45aab6` |
| 工具归档大小 | 22,564,346 bytes，约 21.5 MiB |
| 展开后大小 | 44,403,559 bytes，约 42.3 MiB |
| 架构 | 已在本地核验 ELF Linux x86-64；现场传入前再核 Pod 节点架构 |
| 当前状态 | 仅在本地备妥，未传入现场、未 Attach |

Config 的 `/tmp` emptyDir 限额 128Mi，完整 JDK 展开约 302 MiB，故不使用完整 JDK。传入前核对该 Pod 的实际临时目录用量、文件系统空闲、cgroup 内存使用与上限，保留工具展开及归档清理余量。诊断子进程串行运行；不新增 Pod、容器、requests、持久配置或 PG 连接池。诊断子进程的堆和 Metaspace 上限不修改业务 JVM。容量不足即停。

## 核验、判读与清理

1. 每次绑定明确 expectedContext/API/CA/kube-system UID、Deployment UID/代次/完整 spec SHA、Pod UID、容器 ID、启动时间、restartCount、镜像、资源及 `/proc/PID/stat` startTicks。任何新异常立即保全现场。
2. 工具及每个传输片段校验 SHA-256，权限只给原 JVM UID。读取输出仅保留在工作区外 0600；公开报告只投影内存、类数、时间和关联摘要。
3. 按 used/committed/实际上限及同 JVM 的类加载器枚举趋势判读。该类计数口径不同于 Micrometer `jvm_classes_loaded_classes`，必须保留原名。两条命令均不提供 GC 次数；缺测不填零，不强制 Full GC。
4. 不运行 heap dump、JFR 启动、JMX 启用、agent 加载、VM.set_flag、日志配置或 GC 命令。保留 SYSTEM、认证、审计、目录和网络安全边界。
5. 诊断后仅删除本次上传的工具、归档和客户端临时文件。目标 JVM 的原生监听线程/socket 由 HotSpot 管理，不能通过删除 socket 假称已完全回滚。原生诊断回执纳入最终维护窗审计。
6. 取得支持基线紧张的实际短周期证据后，继续既有 Config 单参数 CAS、滚动与新 Pod 稳定观测；通过后才记录新 B2 T0。若见持续快速类增长或其他非预期异常，立即停步。

本机隔离 JVM 已验证 4 轮两命令、缺 Attach 模块的目标 JRE 场景及解析器 5/5 用例。Linux 工具未在现场执行，本机用量不作为现场内存承诺。[Oracle JDK 25 jcmd 原生文档](https://docs.oracle.com/en/java/javase/25/docs/specs/man/jcmd.html)与 [Temurin 官方版本资产](https://github.com/adoptium/temurin25-binaries/releases/expanded_assets/jdk-25.0.5.1%2B2)可核对命令与来源。

**批准本单后，续接既有调参及三阶段授权；不需要重新确认此前已批准事项。**
