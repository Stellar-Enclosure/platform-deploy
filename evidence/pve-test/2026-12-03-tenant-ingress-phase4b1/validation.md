# 验证结果与证据边界

| 层次 | 执行内容 | 结论/限制 |
| --- | --- | --- |
| 候选修复 | 新 Namespace 安全标签断言先失败；补 renderer 后既有离线 suite 5/5通过 | 保护 restricted/v1.35 与 Stage13 opt-in；有界修复提交 `b3ac1e2` |
| 正式 Maven 库 | 守柄290、剑身185、天枢255、玉衡22、RPC Adapter31，共783项正式单测通过；新版本POM/JAR从hosted/group双端回读 | 不覆盖旧release；所有消费者使用正式Nexus解析 |
| 首次诊断失败 | 初始独立预检的 `HttpExecutionGrantClientTest.timeout_cancels_the_inflight_exchange_and_preserves_unknown_outcome` 在40ms夹具后观察 `pending.isCancelled()` 为false，1/290失败 | 同源码/依赖的正式干净 `clean deploy` 重跑290/290通过，未改测试、未跳过正式库单测。保留原始失败与成功日志摘要，不把所有尝试表述为一次全绿 |
| 五个 Admin | 从最终内部GitLab完整SHA，以各自空Nexus缓存单模块 `clean verify`，`permission-producer`、testCompile、FULL权限产物验证和JAR内依赖摘要 | **沿用原受保护制品流程的 `-DskipTests`，本轮不执行Admin测试方法**；783仅是上述共享库单测。4A已批准的本地运行测试和本轮编译/封存各自保留，不称真实部署验收 |
| 四前端 | Node24正式package-lock，SDK0.1.11/React0.1.5，五份全新Nexus安装；四仓类型检查、固定路径和回调Chromium夹具、Portal头像7测试 | 验证本地路径/PKCE/资源夹具；不代表真实集群登录或T01–T09通过 |
| Harbor | 固定linux/amd64基础digest、OCI源码/路径标签、库/FULL清单或dist文件集；独立pull-only身份回读manifest/config/layer和digest | 证明正式封存字节和来源；未部署候选Pod，未做集群实际拉取/启动 |
| 原生 CI | Portal274、守柄284实际Runner Pod因worker内存requests不足Pending；本轮作业均通过GitLab取消并读回终态，其他封存push跳过CI | 没有声称原生Runner完成构建；实际制品来源是已记录的集群外锁定工具链，不改Runner/Pod请求 |
| Server Dry-Run | 真正renderer生成的00/10/20/30/50共54对象，strict server dry-run 48接受、6仅NS缺失；9应用Deployment模板接受 | 使用明示的结构夹具，未确认peer/Secret/身份不能当环境实测；Namespace dry-run不为后续请求创建持久依赖 |
| VAP | 完整11条validation（含6条frozen route CEL）与Binding通过API创建校验，dry-run status为`{}` | 未安装策略，异步typeChecking告警和实际Route允许/拒绝尚未执行 |
| Gateway CAS | 真实fresh基线的正常追加dry-run接受；篡改UID或RV被拒；离线重跑只test，无重复append | 返回的临时generation不落库；七旧listener和整个Gateway JSON前后相同；新TLS Secret未存在 |
| 数据库 | 三PRIMARY及runtime/migrate身份、历史/checksum/物理对象/拓扑独立重算、连接点位与预算，只读事务回滚 | 没有本轮备份、真实恢复件迁移或负载测试；已发现历史前任和连接上限硬门槛 |
| S3 | 严格CA/SAN的TLS、应用HEAD/匿名拒绝、owner版本/策略/lifecycle只读核对、Ceph健康和storage02现有443边界 | 未上传/删除对象、修改策略、防火墙或DNS；候选源路径与跨租户读写待B2 T06 |

真实执行参数缺少网络实测、主体/名称签收、Secret和维护窗口时，完整00–60 renderer应当拒绝。结构预检与已封存digest为后续审查输入，不能取代这些门槛。60是天枢私有业务desired，不是Kubernetes对象，本轮没有提交。
