# 旧天枢权限快照修复的隔离验证

本报告记录源码实施和隔离证据。现场授权路径验收留在下一轮 B2。实施期间使用独立 Maven 缓存、回环 HTTP／TLS 和本地原生 PostgreSQL 18.3 临时实例。临时库、监听端口和明文夹具在验证后清理。

| 实施单元 | 已核源码提交 | 实际结果 |
| --- | --- | --- |
| 剑身 Starter | `0a2649fbf31eca77cd8ccbf1564cac7c3d59975e`，16 文件 | 干净构建 193/193，通过一条目标请求只加载一次、受信入口和请求内身份绑定、原有拒绝与审计、到期取消、完整慢响应体、丢连接与禁重试、TLS 信任与主机名、原 5 秒默认路径。 |
| 剑身 Admin | `7320e6b35418a8b9886f39d29721ba7ffb8877b9`，10 文件 | Full producer 627/627，原生授权快照 17/17、既有原生开通事务 1/1、ShardingSphere 5.5.3 路由 PostgreSQL 13/13。 |
| 天枢 Admin | `fee78522f1582b5f36c499795f9007af15835c32`，7 文件 | 管理用户、管理安全和操作日志定向 53/53。旧实现一条请求发出两次快照读取，此用例实测 RED；修复后每条新请求只读一次，撤权在下一独立请求生效，伪造租户 Header 在控制器之前拒绝。 |

真实 PostgreSQL 中批量本地应用资格 SQL 由 11 次减到 1 次，保留全租户角色图、继承、DSD、未来／过期／停用过滤、实时目录和原发布事务。两个并发快照均成功并同时占用数据库连接。隔离池上限 4，实测池满时第五次约 5.010 秒拒绝且没有发布，释放后恢复。ShardingSphere 5.5.3 的 routed 验证走一个带类型转换的 SQL 参数。既有 checkpoint fixture 修正为真实 Spring 事务边界，并保留 fence 断言；三个历史 routed fixture 错误在干净旧基线复现后，用原 IAM schema 和现有方法签名修正。

隔离的天枢真实过滤器、租户、方法授权和控制器链，使用 1.5 秒模拟前置校验及 5.5 秒模拟快照响应，定向冷态 7.033 秒。独立回环 HTTP 实际延迟完整响应体，冷态 7.303 秒、热态 27 毫秒。后者相对两个独立的 15 秒外层基线有 7.697 秒余量。抽取原封存浏览器资产 `index-CmCVz7Yq.js` 得到原生 15 秒客户端默认值。直接实读 10/10 个运行 Envoy 中原 `/api` 的 stable 目标及省略 `timeout`，按 Envoy 协议为 15 秒上游响应默认值。`max_stream_duration=0s` 表示明确禁用独立的 HCM 最大流时长。 [Envoy HTTP route protocol](https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/route/v3/route_components.proto.html#envoy-v3-api-field-config-route-v3-routeaction-timeout)

目标消费者使用同一单调预算覆盖取票和完整响应，12 秒为上限，按实际已用时间和 2 秒审计预留缩短。卡住的本地准备通过最多四个无队列 worker 拒绝积压。保留最后的可信身份、issuer、proof、scope、绑定、资格、快照有效期和审计判定。消费者到期只取消本地等待／接收。原远端事务和目录请求仍按既有边界。已封存浏览器配置和隔离请求计时分别取证，完整实际浏览器和在役后端的冷／热 5/5 仍属于下一窗口。

## 正式 Starter 字节复验

正式干净 GitLab checkout 纳入根目录 `lombok.config`。与第一轮隔离包相比，148 个条目路径相同，144 个解压条目字节相同；四个现有 class 只多保留 11 个构造参数 `Qualifier` 注解，反汇编指令和签名一致。原 Bean 继续显式传参。正式 JAR SHA-256 `1a796a6da6d13059d3fe9b9b69b3489dfae0253f6f820281ba7466f5d4ae0657`，POM 字节与先测版本一致。

直接对正式 Starter 字节重跑 Starter 193/193、天枢定向 53/53、剑身 producer 627/627，均通过且无跳过。正式依赖的回环线路冷态 7.303 秒、热态 28 毫秒。剑身 17＋1＋13 项隔离 PostgreSQL 取证继续使用前表所列运行，四个 class 的构造注解不改变这些测试所验证的 SQL、授权与事务指令。天枢完整 APAC 差分保留此前同 profile 的独立基线记录。

## 天枢全套 APAC 差分

同置隔离环境和 `permission-producer` profile 下，旧基线 1,263 项，候选 1,264 项。两者均 7 项断言失败、1 项错误、13 项跳过。八项失败的测试、类型及规范化原因逐项匹配，新用例通过。全套仍有历史失败，改动覆盖的定向门通过。

| 原有失败归类 | 同一指纹数 | 具体缘由 |
| --- | ---: | --- |
| 分层 | 2 | 原 list 服务使用 mapper／持久模型；既有 DAO 不满足 Egon mapper 类型边界。 |
| 配置夹具 | 2 | YuHeng 参考凭据 profile 路径缺失；既有 MCP 示例缺天枢 tenant 属性。 |
| APAC 合约 | 2 | 原 ingress publication DTO 的 `reportId` 字段与导出不匹配；源标签数量旧期望 12，实数 25。 |
| 数据权限 | 1 | 历史 mapper tenant／生命周期约束拒绝既有 SQL shape。 |
| 清单声明 | 1 | 原 List OAuth scope 声明摘要与 pin 不符。 |

13 跳过为 12 项需独立开启的历史数据库夹具和 1 项依赖 Docker 的既有锁测试。此处记录的是同 profile 对照结果。本轮部署、原生回执、B2 数据库维护和双租户验收各有独立放行边界。

## 证据摘要

各源码单元按适用性完成 17 项手工审查及 10 条 literal rules。审查包含安全入口正负例、配置默认、原 FULL 生产者、持久层范围、日志脱敏和兼容性。以下 SHA-256 对应保存于工作区外的原始受保护收据。

| 证据 | SHA-256 |
| --- | --- |
| 剑身 Starter 源码单元审查 | `2d15b196b725826c251599cb95f2837606b4539881e26c3e94ca851191abbc91` |
| 剑身 Admin 源码单元审查 | `4f08ab608973abae068a34b527a81933fb7e78113592a37d3bc5f9b0303fe433` |
| 剑身 627 项 clean producer | `8a05b9d31c0572cf418f3c382154a384fd26830e6f8f87d39072199244eb754e` |
| 剑身 17 项原生 PostgreSQL | `32c505e9a866fcac4f7d687ee286d94ce407c5d004f12b27dc16ac4241bbb02d` |
| 剑身 1 项既有开通原生事务 | `43742fff8601c74b433f304933c78395cb64cef2edcbf5e5bd80958bcea325f0` |
| 剑身 13 项同驱动 routed 回归 | `2f508972d703393e35d1d06e158044a75523ce2ffb97569bf27ce551594f287d` |
| 天枢源码单元审查 | `cc0d7db99d6aaa70de1700d500d9c81ce9503f31c6ea02f0e6dc373d73da4363` |
| 天枢 APAC 完整差分 | `3b78641b225819a3db237b662a980c04bef52da732ce787b25a3b7bd9c7c79de` |
| 独立回环 HTTP 实时收据 | `36785ddb9a3ac650ad0b93e9db16f764b6145df9859224a7686595438f3e1aa1` |
| 已封存浏览器预算实读 | `4ae0cef7b394a7fe05d865d2a8c7369ed29c80c09e08b91edd1d095b98b2ee0f` |
| 10 个实际 Envoy 路由预算实读 | `1f8834d2e502ac128f1a5a9db961dfe35b4ecc41421ac07450461248e52dfe3e` |
| 正式 Starter 字节复验汇总 | `fbda926ba2424f0721a7ecda87925dbb2e4673a5516902bbcf77ef6054373c69` |
| 天枢正式 Starter 193＋53 明细 | `75ac22ad5bb5876ae513cc8f13d4c62085ea203b988e65bad26900d6caa8631e` |
| 正式字节回环线路时间 | `eba4ce491a214757cd1c038d8bcc21a5ee155867ed17430e4c781ab140a0e9e6` |
| 剑身正式依赖 627 项收据 | `eef030d309349786ba68febe2065d45b606e2ebce845a21bf1dbfcf8db575529` |
