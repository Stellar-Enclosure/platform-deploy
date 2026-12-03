# 资源余量与进入 B2 的风险

**当前不能部署并行候选。** 原模板仍保持原 requests、两个应用副本及调度约束，没有为了预检调整旧服务、Runner、HPA、池或节点。原生构建也确实遇到请求量调度阻塞，已保留 Pending 和本轮流水线取消回执；制品改经既有集群外工具链封存，不改变这个运行容量结论。

## 节点容量与装箱

采样为 2026-12-03 00:12 UTC；单位 CPU=m、内存=MiB。可调度条件来自候选实际 nodeSelector、taint 和必选反亲和，不能把其余 control/data/storage 节点的空闲直接加进来。

| 节点 | 已申请 CPU | CPU 请求余量 | 已申请内存 | 内存请求余量 | 瞬时内存用量 |
| --- | ---: | ---: | ---: | ---: | ---: |
| infra01 | 4960 | 2540 | 8268 | 23.121 | 5766.289 |
| infra02 | 2925 | 4575 | 6672 | 1619.105 | 5888.891 |
| worker01 | 4185 | 3315 | 10706 | 1517.121 | 8102.191 |
| worker02 | 2790 | 4710 | 10484 | 1739.109 | 8375.309 |
| 合计 | 14860 | 15140 | 36130 | **4898.457** | 28132.680 |

| 最终副本场景 | Pod 数 | CPU requests | 内存 requests | 判定 |
| --- | ---: | ---: | ---: | --- |
| 原九应用各2，publisher=0 | 18 | 5680 | 9792 | 聚合内存不足 |
| 原九应用各2，publisher=1 | 19 | 5780 | 10048 | 聚合内存不足，缺口5149.543MiB，尚未计滚动/故障预留 |
| 假设九应用各1，publisher=0 | 9 | 2840 | 4896 | 聚合只余2.457MiB，实际无装箱解 |
| 假设九应用各1，publisher=1 | 10 | 2940 | 5152 | 聚合仍不足 |

天枢候选继承针对 `app.kubernetes.io/name=tianshu-admin,release=stable` 的 hostname 必选反亲和。四个 eligible 节点各有一个旧天枢 Pod，因此即使资源足够，当前候选也没有节点。其余后端的放置余量也受同类约束限制。B2 前需要明确批准资源和候选调度方案，再重新按逐 Pod 而非仅聚合求解。B1 未自行削弱约束或扩容。

现有19个PDB和17个HPA不选择候选，新候选目前没有继承其可用性/扩缩容保障。原生Runner的2Gi+64Mi请求大于两worker各自余量，Portal与守柄首次构建Pod均实际 `Unschedulable/Insufficient memory`；低瞬时使用量不会改变scheduler按requests记账。

## 数据库连接预算

三次巡检各34连接，包含1巡检连接；普通槽位预算为200−6−3=191，点位业务观察33。五后端每组两个Pod、每Pod同一物理池4，新增40；前端和独立入口publisher新增0直接PG连接。天枢当前26→34超过角色32；全部既有HPA上限加候选时总预算160→200超过普通191，且未预留维护/作业。玉衡和天玑的已有HPA角色预算也可能超过32。

这些是配置上界与点位观察，未执行并发负载。最终runtime/persistence输入还须确认没有打开额外审计物理池。完整逐角色表、同库Outbox复用及建议预算公式见[数据库核对](database-assessment.md)和[数据库维护单](database-maintenance-checklist.md)。

## Argo、历史与旧入口

四个Argo Application仅监视 `dev` 的 shared/wave-a/wave-b/wave-c，自动selfHeal、prune=false、SSA；四份实际渲染在实同步版本与候选版本间逐字节相同。平台仓没有默认CI/alternate config，唯一dev push hook为现有Argo webhook，无其他active integration。Gateway不在App resources、没有Argo tracking，AppProject也不允许Gateway。按当前配置，候选源码推送不会自动部署候选，Argo不会回收新增listener。正式增加前仍须Gateway owner签收其外部bootstrap/声明来源，并fresh读回所有CAS字段。

七个旧HTTPS listener、七条旧Route、旧DNS和后端就绪端点均已采回；dry-run后Gateway完整JSON相同，54候选对象仍不存在。现有自动协调仍可能合法更新状态或副本，B2要用基线解释实际漂移。

三库DDL/Outbox、脚本checksum、实际物理拓扑已交叉核对。守柄缺一个尾脚本且fingerprint要提升；剑身缺一个索引脚本但fingerprint不变；天枢现场是12前缀/fresh baseline后9行，须12→13→14→15。旧严格历史校验的冷启动不能假定接受新指纹/尾脚本；配套更新的stable角色、共同恢复点和未知提交接续见数据库维护单。

## DNS、网络、身份与 S3

四个新host均NXDOMAIN，唯一旧TLS Secret只覆盖七旧exact域名和VIP。新wildcard证书、控制SAN/CA、publisher身份投影和Secret尚未准备。18128/18129没有实际socket peer；Hubble缓冲有界且快速周转，空样本不能推导允许/拒绝。Gateway的LB source ranges未列PodCIDR，集群内publisher→VIP路径需要实测，不能先宽化。

storage02实际监听172.22.92.107:443，S3严格CA/SAN TLS1.3通过，业务桶版本开启、10GiB quota、2当前对象，无lifecycle。应用HEAD成功、匿名403；owner只读API补证版本/策略，应用访问owner元数据API返回403符合现有权限边界。现有应用身份可访问整个bucket业务前缀，租户隔离由瑶光应用层控制，T06必须取得跨租户拒绝与真实对象读写证据。B1没有S3上传/删除或新备份。Ceph实测HEALTH_OK；备份的故障域和异地恢复能力必须单独签收，不能把同存储集群的版本控制当独立备份。

两个可用初始主体只完成只读资格检查，归属、显示名称、测试授权和候选allowlist待负责人确认。候选还复用现有业务/worker/Outbox运行能力；B2启动前须逐项核对producer开关、claim幂等及维护收敛，不能仅凭API健康或镜像存在认为并行运行无副作用。

另外，冻结auth Route的JS/CSS复用现stable守柄Web，现行镜像仍是旧 `a4725468…` 应用来源。真实镜像资产的Chromium夹具确认新`/login`只留下原生CSRF fallback，旧数字路径增强UI正常；本地已批准 `d31f62a3…` 两路径都增强。九个本轮镜像不替换该依赖，需另行封存第五前端并在B2明确放行现stable镜像更新。[只读来源、行为与待构建清单](auth-assets-gap.md)。这不表示原生登录必失败，也不构成T04已通过。

机器数据与来源摘要见[环境基线](environment-baseline.json)。全部容量与状态均为采样，开窗时需要fresh复核。
