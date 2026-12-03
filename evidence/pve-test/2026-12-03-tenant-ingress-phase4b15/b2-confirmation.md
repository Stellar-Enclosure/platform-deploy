# Phase 4B-2 一次放行确认单

**当前状态：待用户逐项确认，尚未获准执行B2。** 本单采用B1.5封存的十镜像、稳定后端复用清单和当前只读基线。用户可直接回复 `1确认，2确认，…，8确认`。除第1项约定的立即窗口外不需要再填自由文本；明确修改任一项时只调整相应范围。新的授权仅在确认后生效，当前不执行任何一项。

| 项 | 回复“确认”将批准的具体范围 |
| --- | --- |
| 1 | 确认以收到全部确认后完成fresh预检的时刻为T0，开启最长4小时的受控测试环境维护窗。接受旧API、登录/权限/配置写与相关worker/dispatch的协调暂停。T0+120分钟仍未完成本次备份独立读回与精确版本隔离恢复/迁移演练，则不执行现场DDL；T0+180分钟停止引入新阶段，保留至少60分钟判定、已批准恢复或安全停步。恢复超出窗口或未知状态时保持停写并报告，不盲目开流。 |
| 2 | 确认先由原App owner暂停四个Application自动同步与自愈，A/B/C使用原同名Application切换到审阅后已发布的无迁移Hook完整wave，shared源路径不变；17个HPA固定到capacity表的当前副本数。先将剑身一个stable Pod迁出infra01至worker01，剑身保持3副本、排除infra01；再升级5stable及兼容角色，maxSurge0并等待旧池释放。新增仅4静态各2副本+1无PG独立publisher，维护窗98+24/191，不自动解冻到稳态133。旧精确域名Route和原Service目的保持。 |
| 3 | 确认按现BIND完整区增补4条A：test1、test2、auth-test1、auth-test2.stellar.k8s.internal.egon.top →172.22.92.202，TTL60；保存旧区、校验SHA/serial、named-checkzone后原子安装/rndc reload，并固化完整记录以防后续Ansible覆盖。签发7份叶TLS Secret：Gateway通配SAN、5个固定18129 service SAN、1个authority SAN；现CA私钥留admin，叶密钥仅保护渠道。保留七个旧记录/旧证书；Gateway只用UID/RV/class/原7listener CAS追加独立通配listener。 |
| 4 | 确认仅为本次隔离恢复启用本机已安装Docker Desktop，授权这一限定例外；拉取固定PG18.7/pgvector0.8.7镜像和封存的守柄/剑身/天枢Admin镜像。PG使用network none且不映射端口，迁移容器仅共享该PG的隔离netns回环，TLS verify-full。保存共同停写点的新三库备份、角色/ACL、Outbox、LSN/timeline及S3关联，完成独立读回、三库真实恢复及全部迁移演练后才进入现场DDL。临时容器/凭据按回执清理，原备份保留。 |
| 5 | 确认按守柄OAuth2→3/Outbox指纹升级、剑身IAM1→2、天枢12→13→14→15→validate串行维护。每步用固定镜像及最终persistence文件、实际PRIMARY/OID/owner，核对精确历史/SQL/拓扑指纹；异常按允许断点接续。批准升级天枢Admin及Config/Publisher/Observer、保持canary0，瑶光worker与新Admin配对；普通玉衡publisher保留原镜像、只暂停/恢复dispatch。需要降回旧二进制时使用本次共同恢复点联合恢复，禁止仅回拨单库或删改history。 |
| 6 | 确认按原生owner安全接口恢复/轮转本轮所需专用发布身份，既有18条剑身目录grant只按ID/版本CAS；对6新producer版本+5不变siblings取得全部11张真实fresh资格、完整集合激活和读回，真实注册版本/READY/短期资格由运行回执生成，不假定version+1。另明确批准为新控制面创建最小专用SERVICE client/source及9条OAuth grants：publisher对5接收资源仅ack，天枢/守柄额外probe，天枢authority额外route-read/route-report；4接收端feed对天枢仅snapshot。保留原目标audience/issuer；4feed使用各自新appId/source/registration，接收端旧本地appId仅作上下文，天枢caller guard采用真实JWT新tuple，不扩旧业务client scope；Secret只保护投影；如轮转既有身份则generation单调增加不回退，原状态恢复指ACTIVE/能力/scope/grant，临时目录发布权按原状态撤回，新入口必需的长期最小身份按回执保留。 |
| 7 | 确认建议映射：test1（显示名test1）→S-0b92135b0b87；test2（显示名test2）→S-545b45d36f48。两者实测不同ACTIVE、未锁定、有可用密码/历史登录、无需强制改密。原始initialAdminSubject只在工作区外0600执行单。天枢操作最终使用原生新建回执生成的真实tenant/client/source/allowlist ID，不编造ID、不改旧租户归属。 |
| 8 | 确认BOOTSTRAP_DENY启动：18128 trustedPeerCidrs=[]，18129仅专用publisher网络身份、固定TLS SAN/认证；保持旧probe和老端口拒三头。先原生PREPARED+18129真实ACK，再由publisher自身authority/permit挂受控Route；18128首探预期403用于实际socket证据；实读PRIMARY状态，PUBLISHING继续对账，只有真实FAILED才原生retry，不手改状态。受控真实Gateway请求仅记录peer/connectorworker/status，与同Pod netns socket/SYN证据配对，按接收端冻结实测最窄CIDR后重新渲染和dry-run，绝不按猜测放宽Node/全PodCIDR。测量阶段新测试Host的8080静态资源可能可访问，空CIDR只关闭动态口，不声称隔离所有HTTP；仅测本轮两个新租户/四Host。完成全Pod ACK/lease、authority/policy绑定、T01–T09双租户及旧域名回归后才允许新入口用户流量；任一跨租户/伪头/旧口/直连绕过反例失败则保持关闭。 |

执行顺序、触发门槛与回退见 [b2-runbook.md](b2-runbook.md)。这八项确认覆盖本单具体动作，不能解释为可改旧精确Route目的、扩大网络CIDR、略过恢复/资格验证或在未知状态强制继续。
