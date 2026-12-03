# B1.5 最终 PG 预算

以 [capacity.md](capacity.md) 与 [database-budget.json](database-budget.json) 为本轮最终审阅值。原只读采集含四cap137的中间计算，在private中保留；公开最终版叠加剑身HPA3及17HPA窗口冻结，仍未正式修改环境。

窗口98+24=122/191，余69；后续五cap稳态133+24=157/191，余34。所有runtime角色各32，窗口及稳态均不超限。新的8静态Pod+1publisher无直接PG池；17HPA不自动解冻，旧池退出与非Deployment客户端联合12上限是实际准入条件。

详见三库维护步骤 [database-maintenance.md](database-maintenance.md)、拓扑离线证明 [persistence-proof.md](persistence-proof.md) 和只读目录现状 [catalog-baseline.md](catalog-baseline.md)。
