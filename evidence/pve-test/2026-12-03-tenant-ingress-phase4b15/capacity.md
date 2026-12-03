# B1.5 节点与 PG 维护窗预算

**结论：批准的维护窗配置具备容量。** 这是按实读 requests、固定17 HPA副本、剑身迁出infra01以及发布器infra02 pin计算的结果；还没有应用。峰值实际RSS/故障演练、终止中旧池和首次socket行为须在B2观察。不得解释为原HPA全部扩到max都能调度。

只读采样 UTC 2026-12-03 01:35–01:40（America/Puerto_Rico 2026-12-02 21:35–21:40）。`packing.json` 保留节点allocatable、已申请资源、约束与可行解枚举。单位MiB及mCPU；余量为allocatable减requests。

| 节点 | 调整前内存余量 MiB | 新拓扑后的内存余量 MiB | 新拓扑后的 CPU余量 m | 剩余Pod槽 |
| --- | ---: | ---: | ---: | ---: |
| infra01 | 23.121 | 983.121 | 2720 | 78 |
| infra02 | 1619.105 | 1171.105 | 4375 | 66 |
| worker01 | 1517.121 | 429.121 | 3095 | 85 |
| worker02 | 1739.109 | 1547.109 | 4610 | 74 |

装箱步骤先把一个剑身stable Pod从infra01迁往worker01，维持3副本、3个不同hostname和硬反亲和；两个required nodeAffinity OR分支均排除infra01，HPA窗口固定3且后续上限3。再给四个天枢Admin各增加64Mi/20m authority TLS sidecar，共256Mi。四个静态Deployment各2Pod、每Pod32Mi/20m，共256Mi；可行解每应用infra02/worker02各1。独立publisher为256Mi/100m、固定infra02、初始replicas0，按最终1计入预算。新增总量768Mi，后端进程净增0。

静态实际调度须读回；该模型的更偏斜可行解最低仍301.121Mi。若四个静态同时各surge1并放infra01，该节点仍余855.121Mi。原后端maxSurge=0/maxUnavailable=1（瑶光50%在2副本时为1），先等旧Pod真实退出再启新Pod；天枢不能凭Recreate绕过最终节点容量。

## PG 连接上界

PRIMARY PostgreSQL18.7，实例200槽减reserved6及superuser3，普通额度191。现场37连接含1采集连接，业务/ops实际36。表中物理池上限由18个Deployment/7份实挂Hikari配置采回，minimumIdle=0。四静态和独立publisher新增PG池均0。

| runtime | 采样实际连接 | B2冻结窗口池上限 | 角色上限 | 窗口角色余量 | 后续稳态审阅池上限 | 稳态角色余量 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| shoubing | 6 | 8 | 32 | 24 | 16 | 16 |
| jianshen | 8 | 12 | 32 | 20 | 12 | 20 |
| tianshu | 8 | 26 | 32 | 6 | 29 | 3 |
| yuheng | 9 | 22 | 32 | 10 | 30 | 2 |
| yaoguang | 1 | 11 | 32 | 21 | 19 | 13 |
| tianji | 3 | 19 | 32 | 13 | 27 | 5 |
| 合计 | 35（另app_ops1） | 98 | 六角色各32 | 各角色均满足 | 133 | 各角色均满足 |

| 实例普通槽预算 | 应用池 | 串行migrate预留 | app_ops预留 | 其它普通连接联合上限 | 合计/额度 | 余量 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 本次17 HPA冻结窗口 | 98 | 6 | 6 | 12 | 122/191 | 69 |
| 后续五cap稳态审阅 | 133 | 6 | 6 | 12 | 157/191 | 34 |

五项稳态cap：剑身3、tianshu-config3、model-access-service2、mcp-access-service2、tianji-agent-api2。**不会随本次验收自动解冻**，其全max节点装箱需另审。旧四cap草案137已被该133方案取代。

窗口17 HPA的min=max：

| namespace | HPA及冻结副本数 |
| --- | --- |
| stellar-permission-test | tianquan-jianshen=3；tianquan-shoubing-stable=2 |
| stellar-platform-test | tianshu-admin-stable=4；yuheng-admin=2 |
| stellar-system-test | tianshu-config=2 |
| stellar-apps-test | model-access-service=2；mcp-access-service=2；tianji-agent-api=2；tianji-process-api=2；yaoguang-stable=2 |
| stellar-web-test | portal-web=2；tianji-web=2；tianquan-jianshen-web=2；tianquan-shoubing-web=2；tianshu-web=2；yaoguang-web=2；yuheng-web=2 |

旁路app_runtime/app_migrate当前0，但登录限额160/10并非预算保证；B2须冻结非本次调用，或把其并发计入12联合上限。三个owner迁移串行，禁止旧/新同角色连接池未计重叠，天枢独立operation-log池保持关闭。任一实际配置/副本/节点requests变化触发重新计算与停步。
