# 守柄 Mapper 启动修复与 B2 续接

状态：源码、隔离验证、正式单镜封存及守柄定向 Server Dry-Run 通过。本次B2续接因首库备份API传输重置停步，现场恢复与T01–T09未执行，最终Spec不是PASS。见[B2停步报告](b2-stop.md)。

守柄源码 `d06ddbc9922fc32b793bfad94b7da012386167b7`，Admin Maven `0.0.3`，唯一新镜像 `sha256:5237da42b2ca41c4ca35dddcd7ed520b2cc282e88683151f4d5f0470a717e6b4`。其余九镜及共享依赖保持原封存。

两个 DAO 改为显式原生 Mapper；XML 保留精确读取、分区与版本 CAS、只追加回执、所有生产启动和 SQL 校验。定向 15/15、完整 875 通过/17 个既有条件跳过、独立 PostgreSQL 18.3 全守卫 1/1 通过。生产 SmartInitializingSingleton 在旧守柄真实复现六项契约失败；正式修复守柄、原封存剑身/天枢均通过。19 数据库资源及356内嵌库逐字节不变。

[十镜清单](artifacts.json)、[独立制品读回](artifact-readback.json)、[生产启动契约](production-contract.json)、[Server Dry-Run](dry-run.json)。

以现场 3/2/15 新备份、独立完整 SHA 读回和只读 validate 续接；已完成 DDL、DNS、TLS不重复执行。本机 Docker 演练不在闸门内。保持四 App 暂停、17 HPA 冻结、旧七入口与 Service，旧 HUMAN 5/5 硬门槛通过后才开通新租户。完整 Spec 审计留待真实 T01–T09 与清理回执。
