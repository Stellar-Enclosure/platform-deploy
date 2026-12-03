# Phase 4B-1.5 停步报告

**B1.5_STOP_WAIT_B2_CONFIRMATION。** 用户批准的stable复用已落实到独立candidate renderer，第十AuthAssets已正式封存，节点/PG预算在明确维护窗配置下满足。没有执行pve-test数据库写/DDL，没有正式apply/patch/scale，没有改DNS/Gateway/旧Route/Service，也没有启动本机Docker。

日期采用 America/Puerto_Rico 2026-12-02；目录名及机器回执使用 UTC 2026-12-03。当前只读结果不是B2运行验收。

- [逐节点装箱与PG预算](capacity.md)：0新增后端、8静态Pod+1独立publisher+四64Mi sidecar；先迁剑身Pod，再按17HPA冻结窗口运行；最小节点requests余429.121Mi，PG122/191余69。后续稳态PG157/191余34，不自动解冻。
- [完整十镜像与最终源码SHA](artifacts.md) / [机器清单](artifacts.json)：d31f62a3b6cac838bba8b47f35d751f1145853ce已推内部dev并封存AuthAssets `sha256:adfe4a5b31955d188acf4590fd9f4a440b2bc7248478931690b753a2f7cb51af`。新/login与旧数字路径离线/浏览器验证，39dist文件pull-only一致。B1九镜像字节沿用原正式封存证据。
- [Server Dry-Run](dry-run.md)：28现有更新接受；48新建对象42接受，6只因专用Namespace尚不存在返回NotFound；Gateway CAS正/反例及3Argo路径CAS均已预检。所有真实对象前后保持不变。未创建Namespace绕过依赖，也未把schema接受说成运行通过。
- [脱敏参数](parameters-redacted.md)、[最终持久化证明](persistence-proof.md)、[三库精确维护步骤](database-maintenance.md)：天枢12→13→14→15、守柄与剑身升级路径已核对；真实peer、备份/恢复、Secret、原生新ID/版本/资格回执在B2执行时生成。
- [B2一次放行确认单](b2-confirmation.md)：8项逐项回复“确认”即可按[合并执行顺序](b2-runbook.md)开始授权窗口。包括必要停写、17HPA/Argo锁、4DNS/7TLS、隔离Docker例外、三库维护、最小OAuth授权、两主体映射和T01–T09实测。

[本轮原生owner执行件](native-owner-preparation.md) 已编译并通过纯离线plan/负例/投影验证，源码/执行件仅在工作区外保护目录；实际Job、事务、取票待B2。新增9条OAuth grant是本次明确签收项：新publisher和4feed的对应grant实读0。目录原18grant不新增，但6替换+5保留producer全11旧proof已过期，需要fresh真实资格与完整scope CAS。旧新FULL单active pointer不能假定混跑有效，维护窗包含协调暂停和切换。

[最终规范与门槛审计](final-audit.md) 记录实现完成与B2尚未验证的边界；[封存索引](evidence-index.json) 和 [保护材料摘要](protected-receipts.json) 用于独立复算。当前自动同步四个旧source目录字节保持B1，不会因本轮candidate/docs推送触发升级。
