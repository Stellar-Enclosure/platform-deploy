# 脱敏参数与B2生成输入

私有目录 `/Users/mario/.codex/private/tenant-ingress-phase4b15-20261203T013415Z` 为0700；参数、凭据和渲染件0600。`parameters.proposed.json` 只作用户映射/计划审核，`PENDING-B2-NATIVE-RECEIPT:`字段明确未取得运行回执，不得作为发布执行单。原B1参数保留历史，不能用旧schema部署。

| 参数 | 状态 | 当前值/后续来源 |
| --- | --- | --- |
| expectedContext/API/clusterUID | 已实测 | kubernetes-admin@pveprod-07-04；api.k8s.internal.egon.top；d0273516-a649-4372-8292-01e7b69f9b79 |
| Gateway UID/RV/class/VIP/旧listeners | 已实测 | 0ad14d04-48bb-4c60-9fa7-2d6940e189c2 /1685867/cnpl-internal/172.22.92.202/7；B2 fresh刷新CAS |
| 四Argo源/同步行为 | 已实测 | dev自动selfHeal，prune=false；shared保持，A/B/C受控hook-free演进 |
| 十images与五artifactDigest | 已封存 | artifacts.json；backend-bindings.json中JAR/FULL/policy各自精确摘要，不混OCI |
| 17HPA实际副本与节点requests | 已实测 | capacity.md；B2 fresh变更即重算 |
| 两ACTIVE主体建议 | 待用户映射确认 | test1→S-0b92135b0b87；test2→S-545b45d36f48；显示名同code；原始subject仅私有 |
| DNS记录 | 现NXDOMAIN，待B2签收创建 | 4exact A，VIP172.22.92.202，TTL60；未选择whole-zone覆盖 |
| Gateway TLS/五18129 TLS/authority TLS | CA已核验，叶Secret待B2签发 | 共7份新TLS Secret；固定SAN、原root CA，旧七份证书保持 |
| 18128实际socket peer | 未启动不可实测 | 现为空trusted真实拒绝；B2Gateway+同Podsocket配对后按最窄实际值入MEASURED |
| 18129来源与身份 | 策略/源码已审，运行实测待B2 | 仅专用publisher selector，固定SAN及SERVICE caller；无NodeCIDR/kubelet grant |
| S3边界 | B1实测沿用 | storage02 172.22.92.107/32，tenant scope/owner partition独立；B2快照与读回回执待取得 |
| 天枢最终persistence | 已离线验证 | 5新route，SHA2344817d…；三条SQL与前任指纹见persistence-proof.md |
| Pub/feed OAuth与credentials | 当前0匹配grant，待确认后原生建立 | 精确最小scope见确认单；tenant issuer、client/resource/version均原生回执；凭据不Git |
| 目录5scope/11producer版本与资格 | 基线已采，B2动态生成 | 6新+5保留，全11fresh；复用18grant CAS；新版本ID非猜测 |
| databaseWindow/backupReadback/s3Window/identityGrant refs | 待B2实际执行回执 | 新备份读回、精确恢复、逐owner迁移、IAM readback成功后替换PENDING标志；从不假填完成 |

这张表清零的是决策和来源不明项；运行时回执必须在B2真的执行后生成。确认单同时授权必要动作，不能把未执行结果宣称已通过。
