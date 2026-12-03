# B2 合并维护执行顺序

本文件为可审核执行合同，当前未执行。T0取全部确认后fresh预检通过时间；4小时上限、120/180分钟门槛见确认单。每个阶段开始/结束、执行身份、Git/镜像/输入SHA、API UID/RV/数据库OID、退出值及只读回读均写本轮受保护执行单，不把密钥或主体放Git。

## 0. 防误操作与冻结

每个会话显式校验expectedContext `kubernetes-admin@pveprod-07-04`、API `https://api.k8s.internal.egon.top:6443`、集群UID `d0273516-a649-4372-8292-01e7b69f9b79` 和CA。只通过已验证 `ssh -J ProdPVE92 pve-admin`；不要改本机路由/VPN。fresh对照节点requests、角色连接、三库历史、Gateway UID/RV/class/七旧listener、四Argo Apps和旧Service/Route。任何关键漂移先停步重算，不能直接复用旧CAS。

保存四Apps完整JSON和原自动同步状态，由同一owner CAS暂停automated/selfHeal，验证停止恢复旧Pod；没有ApplicationSet。shared保持 `overlays/pve-test/shared`；A/B/C的旧路径保持历史不改，推广路径从本轮保护渲染件去除所有Secret及真实主体/凭据后审查并发布到Git，先核对远端SHA及Argo render，再CAS改原同名App的source.path（必要时固定已审revision），不能建立第二App竞争同一资源。

full-wave生成件**没有**原A的tianshu/shoubing/jianshen迁移及runtime-grants Hook、原B的yuheng-migrate、原C的yaoguang/tianji迁移与runtime-grants Hook；migrate配置亦移除。不对旧路径执行带这些Hook的full sync。新Namespace/Secret/Service/CNP/RBAC/VAP/authority/publisher作为独立清单管理，Gateway继续由原独立owner管理。原A中的6兼容角色、B玉衡、C瑶光及worker和旧AuthAssets Deployment的镜像/配置由其原App维护。原有Replicas ignore不能当维护锁，需17HPA窗口min=max读回。

先selective sync各HPA到窗口值，暂停写入口与producer/worker/dispatch，保留在途checkpoint。临时scale受影响Deployment到0必须先确认同名HPA不会将其拉回；Kubernetes v1.35的隐式维护模式要求目标实际replicas0且HPA min>0并实读ScalingActive=false，恢复时显式设置窗口副本数。依据[官方维护模式](https://v1-35.docs.kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/#implicit-maintenance-mode-deactivation)，不是仅改min/max就认为已停写。等待所有相关旧事务/旧池结束，避免滚动状态与实际池释放混淆。

## 1. 恢复点与预演（现场DDL硬门槛）

精确PG镜像 `harbor.k8s.internal.egon.top/bootstrap/pveprod-10/postgresql@sha256:864f6c9626b93c04f4cd2b684f95b0625b1ae54129ed4330f9f1b60f2ff8a629`。只有本轮批准后才启动Docker Desktop。使用原有CA owner签发限用途恢复TLS，PG container network none，三Java Admin迁移container依次share其network namespace，无宿主PG端口，先验证PG18.7/vector0.8.7及amd64支持。

在共同业务停写点导出三库及roles/ACL/owner、历史、Outbox，记录PRIMARY/LSN/timeline、现有WAL/归档状态和外部回执、S3对象版本。现场CNPG没有配置备份，本轮采用共同停写点的三库逻辑dump+roles/ACL联合恢复；LSN/timeline用于溯源，不据此声称有PITR或连续归档。新备份在批准的保护目录和独立备份保存侧分别复算校验，以独立备份身份取回读验。恢复完整三库/roles/ACL/extension，保持业务名和逻辑路由；只替换隔离连接地址/凭据，运行下节原封存Admin CLI全链；回验数据/历史/约束/指纹、兼容角色冷启，保留耗时。恢复/演练失败或120分钟截止未完成，不进现场DDL。具体工具、CA、BIND guard见[infrastructure-preflight.md](infrastructure-preflight.md)。不得把旧12月1日备份证明当本次恢复回执。

## 2. DNS / TLS / 身份前置

DNS只增四exact A，TTL60，共同VIP172.22.92.202。实际zone `internal.egon.top`，在用 `/var/named/internal.egon.top.zone`，本次基线serial2026112502及SHA在前置审计。备份完整区，增四行+递增serial，named-checkzone/diff/owner0640root:named/SELinux检查、原子替换及rndc reload，authority直接查四新七旧。基础Ansible默认声明缺现场七条旧记录，禁止直接覆盖整个zone；把完整合并记录纳入持久来源。回退用更高serial只删本次四行。

Gateway通配叶SAN `*.stellar.k8s.internal.egon.top`；五control叶SAN与保护参数相同；authority为 `tianshu-tenant-route-authority.stellar-platform-test.svc.cluster.local`。固定CA公有fingerprint `C0:99:72:60:F2:73:1D:09:17:93:41:C6:3E:3E:86:BF:87:5D:98:81:AE:3F:2A:A1:CF:7E:54:F6:2F:CB:78:43`。私钥不出owner保护目录，验证签链/用途/SAN/TTL/公私钥匹配；7新TLS Secret与trust/pull/runtime/service-credentials分别保护投影，七旧cert不替换。

当前五新OAuth scopes的grant为0。本节先准备命令、保护文件和权限清单，原生owner写及Secret有效投影在第3节三库迁移成功后、第4节角色启用前执行；不拿新sealed owner上下文对未升级的旧schema强行启动。以已有受控owner身份和真实原生接口准备publisher专用SERVICE平台/tenant配对与4feed client/source，保留既有目标audience，4feed使用各自全新source/appId/registration；receiver旧service-client.app-id保持作为本地上下文，Tian callers采用JWT新appId/source的真实tuple，具体最小scope见确认单。共9条有限OAuth grant。新Resource只用于真实新source，不能复制既有audience或滥用bootstrap CLI重建旧资源。凭据轮转generation单调增加，撤权恢复仅指原ACTIVE/能力/scope状态，不可宣称退回旧代；每个version及credential generation取原生回执、CAS与读回，平台client状态/旧业务scopes保持，projection使用tenant canonical issuer及准确registration绑定。

本轮已在保护目录封存可用的受限owner辅助JAR/Job driver/目录CAS生成器及投影工具，Java25对封存Shou JAR编译，真实Boot plan、拒绝输入与projection保留检查通过，见[native-owner-preparation.md](native-owner-preparation.md)。优先走本轮已审限定owner执行件；也可由实际具有原owner权限的登录USER走原生CRUD。不能直接运行硬编码旧三个scope的历史recover脚本。禁止凭空假定会话、凭旧grant拼Secret或直接SQL写业务授权表。本轮owner Job准入/真实角色/SQL事务/取票未在1.5执行；临时Job串行且创建前fresh核算停机腾出的requests，不与满载surge并行。若两条安全原生入口均无法取得回执，保持新控制面关闭并停步。

## 3. 三库合并维护

每库PRIMARY/TLSverifyfull/OID/owner与runtime/migrate角色核验，三owner串行。守柄`tianquan_shoubing_test` OID17153，剑身`tianquan_jianshen_test` OID17164，天枢`tianshu_test` OID16814。精确命令/断点判定见[database-maintenance.md](database-maintenance.md)，最终天枢保护YAML SHA `2344817db72bc24e1b87d5409eb9f561af97c671bbddeb42a6f14dec57e5e79e`。

| 顺序 | 原生操作 | 精确成功状态 |
| --- | --- | --- |
| 守柄 | sealed Admin `migrate-only --connection-file <0600> --upgrade-tenant-ingress-owner` | OAuth2→3，Outbox3；两份指纹cda11288…→08c863d9…；Flyway仍6 |
| 剑身 | sealed Admin `migrate-only`，受保护migrate环境 | IAM1→2，Outbox3，Flyway6；指纹2dcb565f…保持；两索引ready/valid |
| 天枢12→13 | DdcPersistenceMigrationCli `upgrade-tenant-ingress --target-config <0600>` | public9→10/Outbox3，指纹07db1917…→7a885eed… |
| 天枢13→14 | 同CLI `upgrade-tenant-ingress-management`同target | public10→11/Outbox3，指纹→aeb2c515… |
| 天枢14→15 | 同CLI `initialize`同target | public11→12/Outbox3，指纹aeb2c515…保持 |
| 天枢终验 | 同CLI `validate`同target | 完整清单15、两个历史/物理对象/约束精确匹配 |

两topology upgrade禁止宽化previous-route-fingerprints。运行与迁移从同一最终5逻辑route配置派生，Tian两个namespace的CM内容相同；原LOCAL/tianshu_0/slot0/bucket0/Outbox/Hikari2/3/4保持。只读历史“12”是manifest前缀，不是现public历史行数。

## 4. 逐角色升级与真实资格切换

先按第2节已审受限owner原生命令建立实际新身份/grants与credential投影，回读后填齐各guard tuple；再将剑身迁出infra01，保持原3host硬反亲和，升级五stable。新增入口marker只放Pod template，不改immutable selector/原Service/Route；tenant-entry与authority Service同时要求stable+新marker，混部期间不选旧Pod。保留旧9090健康探针；18129 first-fresh不得阻塞旧入口健康。每次旧Pod/池退出、新Pod真实Ready、角色池/节点余量与旧精确入口回验通过才进入下一项。

天枢system Config/Observer/ConfigPublisher使用同Admin镜像，但其artifact字段是OCI裸hex；TianAdmin/停止canary与其余后端使用JAR SHA，不能混用。瑶光worker同producer/JAR需配对升级；普通玉衡publisher保留旧镜像与配套schema，仅暂停/恢复。旧新FULL不是单active pointer可并存有效，期间停止业务和dispatch，经现有SERVICE bootstrap路径完成真实plans/register/status→READY→qualify→全成员activate CAS→descriptor读回后再恢复。

五catalog scope的全部11成员列[catalog-baseline.md](catalog-baseline.md)，其中6替换（5Java+新ShouWeb）+5保留；现11proof全过期，不能复用。复用18现有grant逐ID/version CAS到精确源码SHA，不创建目录grant。每个scope同actor具有**全成员**ACTIVATE，签发者QUALIFY授权保留到该scope激活后；READY/版本/凭据generation只取真实响应，不猜version+1。资格≤900秒且不越token过期，readiness≤300秒，按scope紧邻签发/提交，校验全部artifact/FULL/policy/sourceRef后提交。版本已激活且descriptor一致才按原状态撤临时目录权/关临时client/source，保存拒绝换票401回执。长期新feed/publisher最小OAuth权不随临时目录权误撤。

## 5. 实测socket、发布和验收

Bootstrap18128 trustedPeerCidrs=[]、startupPeerCidrs=[]；保留原稳定probe。既有18128显式deny隔离规则适配stable+marker，避免旧共享allport allow绕过；18129仅匹配独立publisher Pod身份，去除NodeCIDR grant。新listener/Route仅用于本轮受控测试，publisher0直到TLS/原生identity/authority与bootstrap必要输入全部就绪；首次受控Route挂接与预期失败拨测顺序见下文。

在各真实接收Pod开启只含 `%{peer}a %I %s` 的短时Tomcat日志，`%{peer}a`取socket peer；不使用可能受Host影响的`%{local}p`，不记URL/query/headers/token/subject。使用真实Gateway+固定SNI受控请求，配合同Pod netns ss/SYN目标18128与worker connector配对；18129用同Podnetns配对TLS控制请求和publisher身份，必要时短时最小捕获。Cilium/Hubble只作佐证。使用实际观测最窄来源CIDR（能/32则/32）及身份规则重新渲染MEASURED并dry-run；如果观察到managed-node peer但fromCIDR不能匹配，保持拒绝并修正精确endpoint身份方案，不能加全Node/PodCIDR凑通过。

首次拨测按真实原生顺序解环：先装VAP/权限边界及新TLS，再以fresh Gateway UID/RV/class/完整七listener CAS仅追加通配listener。测试Host只用于本轮受控验收，但静态8080已可能响应；不得把DNS缺席/18128拒绝说成全部HTTP隔离，不修改共享VIP防火墙或旧listener。创建真实双租户PREPARED和逐Pod18129鲜活ACK；该控制面不经过18128。publisher随后经authority及drain permit，以自己的SA无父CREATE/GET/新permit/CAS attach受控测试Route，**之后**才调用18128 PROBE。空trusted的应用403是预期观测点，不算正向通过；记录应用403与PRIMARY实读状态，只有有效FINALIZE才会FAILED，PUBLISHING由原生继续，只有task/head均真实FAILED才调用retry；不合成ACK/lease、不手建绕VAP的Route，也不手改状态。拿到真实peer后重新渲染MEASURED/dry-run，通过原生retry重新对账并取得正向PROBE/ACK/lease/authority/policy绑定和全端口反例。原生精确源码链另见bootstrap-sequence.md。

运行原冻结T01–T09用例及七旧域名/Service、旧数字登录与新/login回归，提供真正执行记录，不能将server dry-run当运行验收。T01–T09/反例任一失败，publisher停、入口不进入正常业务使用，保存原因和可重放checkpoint。

## 6. 停步和恢复

任何未知DDL提交状态先只读对账再按本轮允许断点前滚；禁止手工改历史。恢复旧二进制时联合恢复同一冻结点的三库/Outbox/ACL/拓扑、旧镜像配置及S3/外部回执，单库回拨或仅镜像回滚不构成恢复。出现本轮未批准外部副作用先对账并停步。

DNS回退精确四记录/更高serial，Gateway回退只删本轮新增listener且用完整当前CAS，独立入口对象按本轮UID清理，七旧Route/Service目的保持。原App自动同步只在新已审路径/真实状态一致且确认无旧Hook后恢复；HPA维持窗口冻结值，后续扩容另审。撤临时权限/凭据、记录保留的长期最小身份和lease，清理限定恢复容器和临时明文，保留独立恢复备份与所有回执。
