# JWKS 受控刷新与阶段一续接停步

**JWKS 刷新通过；执行在守柄一次真实启动退出后按纪律停步。尚未进入阶段二/三，Spec 仍 BLOCKED。**

| 项 | 实际结果 |
| --- | --- |
| 10份身份Secret server dry-run | 10/10 PASS |
| UID/RV CAS及独立读回 | 10/10 PASS，仅jwks.json，新代2，其他凭据及各原owner不变 |
| 新公钥投影 | 来自新采原生PRIMARY公钥，SHA de03b591225c658e1a2434489470415d37ecbce108abc6b6cae9d3d6026f2f98，有效至2026-12-11T08:35:35Z |
| 数据库原生版本/配置下限 | 保持0/0，无DDL、无密钥旋转、无镜像重封 |
| 备份复用 | PASS；新只读physical/history/Outbox/无unlogged等及32条连续WAL证明满足启动前复用条件；原9/9独立SHA回执保留 |
| 守柄恢复 | CAS已接受；worker01第一容器exit1后自动重启，worker02无重启；后续实读2/2Ready，重启计数0/1稳定，JAR均f4237e70… |
| 当前安全状态 | 两已注册公开realm各有完整REALM状态，共49 live client，缺失/重复/启停不一致均0；nativeTrustVersion仍0 |
| 旧入口/冻结状态 | 静态TLS14/14；原Gateway/Route/DNS未动；4Argo暂停、17HPA未动；守柄4旧Service已精确指向两Ready UID |
| 后续执行 | Config、剑身、天枢及其他7冻结写入路径仍0；旧HUMAN5/5、双租户T01–T09、最窄CIDR均未执行；阶段二/三未开始 |

本次守柄首容器于2026-12-04T08:45:11Z退出，执行器于08:45:22.881056Z停步（客户端12月4日00:45:22 PST）。新旧两份STOP、首容器previous日志与真实CAS接受回执均保留。08:53:06Z只读复验两Ready，未再通过后续成功覆盖失败。

`OAUTH_SECURITY_RECOVERY_REPLICA_INCOMPLETE` 表示原生recovery fence未成功。源中该守卫要求realm行版本和完整client ID/version集合一致，即使generation已齐仍执行CAS。两副本近同时冷启动，随后同Pod自然重启成功，符合版本竞争；日志缺当时绑定值，不能确认具体失配谓词，也不能称安全状态曾丢失。没有关闭保护、手补状态或重新调用recovery。

[发布回执](jwks-publication.json) · [备份复用](backup-reuse.json) · [启动停步现场](runtime-stop.json) · [当前安全状态](security-state-readback.json) · [最小续接签收](next-continuation.md)
