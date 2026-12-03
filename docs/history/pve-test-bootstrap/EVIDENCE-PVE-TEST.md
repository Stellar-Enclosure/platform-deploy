# pveprod 测试环境 Step 6 实测证据

生成时间：2026-11-28T00:19:52.785533-04:00（America/Puerto_Rico）；所有实测记录中的时间为 UTC。

**终态判定：PARTIAL。39 Pod 稳态、采集可达性、Trace/日志关联、大盘、告警通道、Pod 级 HA 与隔离已实测；原生 JVM/Hikari 全实例指标覆盖仍未完成，不能签为全量可观测 PASS。**

本记录以用户最终 Step 6 指令与冻结的 `PLAN-PVE-TEST.md` §3.13–3.14 为准。冻结计划未修改。取消的自动 USER 登录/Owner prepare/双快照与额度再分配均未恢复。历史 +24 已在旧授权阶段执行，历史用量 6、余 18 冻结；本轮新增补给、GetTenantMembership 调用均为 0。

## 1. HTTPS 与运维入口

| 入口 | URL | admin 严格内部 CA 实测 |
| --- | --- | --- |
| portal | https://portal.test.stellar.k8s.internal.egon.top/ | `/`、`/config.js` 均 200；无重定向、未关闭 TLS 校验 |
| tianshu | https://tianshu.test.stellar.k8s.internal.egon.top/ | `/`、`/config.js` 均 200；无重定向、未关闭 TLS 校验 |
| shoubing | https://shoubing.test.stellar.k8s.internal.egon.top/ | `/`、`/config.js` 均 200；无重定向、未关闭 TLS 校验 |
| jianshen | https://jianshen.test.stellar.k8s.internal.egon.top/ | `/`、`/config.js` 均 200；无重定向、未关闭 TLS 校验 |
| yuheng | https://yuheng.test.stellar.k8s.internal.egon.top/ | `/`、`/config.js` 均 200；无重定向、未关闭 TLS 校验 |
| yaoguang | https://yaoguang.test.stellar.k8s.internal.egon.top/ | `/`、`/config.js` 均 200；无重定向、未关闭 TLS 校验 |
| tianji | https://tianji.test.stellar.k8s.internal.egon.top/ | `/`、`/config.js` 均 200；无重定向、未关闭 TLS 校验 |

- Grafana：[Stellar-Enclosure Test](https://grafana.k8s.internal.egon.top/d/stage12-stellar-test/)。
- Argo CD：https://argocd.k8s.internal.egon.top/ （Project `stellar-test`）。
- Prometheus：https://prometheus.k8s.internal.egon.top/；Loki/Tempo 通过 Grafana 已配置的数据源访问。
- 入口、SERVICE 反例和成功证据：[delivery.json](../../../evidence/pve-test/2026-11-28-step6/delivery.json)。本轮并未声称重新完成浏览器 USER 功能验收或本机 VPN 全链路验收。

## 2. 验收与剩余缺口

| 项目 | 结果 | 证据 / 边界 |
| --- | --- | --- |
| 业务稳态 | PASS：39/39 Ready；手秉 2；所有双副本跨节点，storage/cp 零业务 Pod | `2026-11-28T04:06:51.141159+00:00`；[health.json](../../../evidence/pve-test/2026-11-28-step6/health.json) |
| Argo CD | PASS：shared / wave-a / wave-b / wave-c 均 Synced/Healthy | 最后配置修订 `7fcef8d712622ca3642fc5f651f7d3cebea939b5`；证据归档提交仅增加文档/快照 |
| Actuator 抓取 | PASS：25/25 后端目标 up=1，保留 namespace/pod/app/node | [metrics.json](../../../evidence/pve-test/2026-11-28-step6/metrics.json) |
| Stage12 既有目标 | PASS：原 157 个目标完全对应，150 up / 7 个既有 down；无新增采集回归 | 旧 7 down 为 3 scheduler、3 controller-manager、infra02 cAdvisor；没有将旧故障抹掉 |
| P99 / 大盘 | PASS（注明数据源）：19 面板持久化，15 条 PromQL 查询均有有效数；P99 覆盖 9 个在线服务 | 优先 Micrometer，缺失时用完整采样 Tempo HTTP SERVER 秒级 histogram；RPC/CLIENT/已命名 Actuator 排除，阈值 1s/3m 不变 |
| 原生 JVM/Hikari 全实例覆盖 | **PARTIAL：heap/thread 5/25，Hikari 1/25；不能记为已补齐** | 仅玉衡 publisher 已有池级 meter；GC pause counter 观测到 3/25，未出现 counter 也不能直接视为无 GC。剑身已证实早期 Registry 漏过 Boot 初始化；其他缺失需分别核查 |
| Trace / Service Graph | PASS（真实认证反例链路），非 USER 成功业务链路验收 | 见下节真实 CLIENT/SERVER 配对，未合成服务端 Span、未共享身份或消费会员额度 |
| Loki trace_id 关联 | PASS：canonical metadata 与原始 camelCase JSON 相符，Tempo 200 且可反查日志 | 原始 JSON 字节不改，未把 trace_id 变成高基数流标签 |
| Telegram | PASS：一次告警触发及恢复，发送成功计数 +2、失败 +0；原测试表达式恢复 | 实测为 Telegram API 接受；没有声称用户已阅读通知 |
| HA / HPA / 隔离 | PASS：5,340/5,340 HTTP 200，0 5xx / 0 异常；HPA 与 Argo 共存；data-prod TCP 反例命中 POLICY_DENY | 不把 Pod 级演练扩大为宿主机或 SSD 故障域 HA |
| Ceph | **HEALTH_WARN**：3 OSD BlueStore slow-ops 告警仍在；88 PG active+clean、3/3 up/in | 不重启 OSD、不 mute、不清零计数；采样窗口 slow counters 增量 0 |

完整 JVM/Hikari 修复是未完成项。已验证的初始化恢复候选保留为诊断证据，36 个临时源代码候选路径已删除/恢复，没有将候选或未发布代码算作交付。进一步修复需逐服务接入、测试、内网 CI 重建、真实 JAR 声明与原生资格更新；天枢 `81000001` 的 2 个有限发布上下文和 2 个 source-manager 授权已在前阶段撤销，不能偷偷复用或恢复取消的 Owner/USER/额度流程。

## 3. 最终 16 个业务镜像与 Trivy

下表 manifest digest 与 Harbor 响应及 CI image-reference 一致；只读 k8s-pull robot 对每个摘要均 HTTP 200。Trivy `Success` 表示扫描完成，**不表示零漏洞**。

| 镜像 | 源 dev commit | Pipeline | 完整不可变 imageRef | Critical / High |
| --- | --- | ---: | --- | ---: |
| portal-web | `ce249f5ff52d4a378f29490a2e690cedf6a86bd8` | 97 | `harbor.k8s.internal.egon.top/stellar-enclosure/portal-web@sha256:d7f0ee8e0e9f9f0a69443bc9c9819eca8d6b7d1925df9c6b2560dfb0dc0b8ef7` | 0 / 0 |
| tianquan-jianshen-admin | `657b66a4aa3f253e5e7ca40c8d59ca2bfbcdf2a0` | 154 | `harbor.k8s.internal.egon.top/stellar-enclosure/tianquan-jianshen-admin@sha256:bd582e217cce61eefeee2eb233a71a32dff95e78e7a9471f7fbf500948f466ad` | 0 / 3 |
| tianquan-jianshen-web | `18be27a6c8765a819e1d2fe6f55619753f4ba0ee` | 102 | `harbor.k8s.internal.egon.top/stellar-enclosure/tianquan-jianshen-web@sha256:2ea81f1192e4f0f488e63f2a393c758f426e57e0f1cdf143e526bdeb1052e8fb` | 0 / 0 |
| tianquan-shoubing-admin | `29631ba1483616b8fa35770dc88679ded3e57058` | 152 | `harbor.k8s.internal.egon.top/stellar-enclosure/tianquan-shoubing-admin@sha256:527fac17904c3335719e1d92579f7f6208ee6a6a31f453867fd7e8089857d1dd` | 1 / 4 |
| tianquan-shoubing-web | `65bf6863011590bfbf79d7bb3f578247cb196ec2` | 99 | `harbor.k8s.internal.egon.top/stellar-enclosure/tianquan-shoubing-web@sha256:35ef64fef6dc09799b2dcdbd58b1567274f0ee4dc1a30e05fbbf660ba4704fed` | 0 / 0 |
| tianshu-admin | `252cc3fd6a69b3377a3600de1e9607d3b21fcd59` | 119 | `harbor.k8s.internal.egon.top/stellar-enclosure/tianshu-admin@sha256:58ade929f35b3691e04149d640ad0d3006fe21a856d5f04e5717c090e92cd76f` | 0 / 3 |
| tianshu-web | `609b1b7994505c84cfc8fe087cbc2d25f93eadfd` | 98 | `harbor.k8s.internal.egon.top/stellar-enclosure/tianshu-web@sha256:8db8c121f14108a5beeae393c68a77d0d4e2ddde1248a0c8e5de7d8f46574311` | 0 / 0 |
| mcp-access-service | `cf17f867693c8412295f8f58304c24bd20d785e7` | 123 | `harbor.k8s.internal.egon.top/stellar-enclosure/mcp-access-service@sha256:908d479e53d68e4ee937b9ee732713e377a1f1bfb09504eca897bf4aa0652fcc` | 0 / 3 |
| model-access-service | `cf17f867693c8412295f8f58304c24bd20d785e7` | 123 | `harbor.k8s.internal.egon.top/stellar-enclosure/model-access-service@sha256:fd02de38a62d4efac31c749634044521c94264f7db7bc2cb4f65c563fbf76259` | 0 / 3 |
| yuheng-admin | `735fe0c3dc284983e0dadcffebc46227c9d679b0` | 146 | `harbor.k8s.internal.egon.top/stellar-enclosure/yuheng-admin@sha256:31bdfa9862342a169ab7f6f54ff932b65e14376edcf67772f4c835ba742f1af3` | 0 / 6 |
| yuheng-web | `95e947fa9d5dcafd704798717eaf2a30550725c5` | 124 | `harbor.k8s.internal.egon.top/stellar-enclosure/yuheng-web@sha256:a303892789b45c1e5b3dc24a2d6e69eb202b53d2c466649768e28304fd185bde` | 0 / 6 |
| tianji-agent-server | `593b8e2c1d2056eb932513462344cc2eba867dbc` | 134 | `harbor.k8s.internal.egon.top/stellar-enclosure/tianji-agent-server@sha256:bde34169b3cab3d05ed97a3b33eff4bb65896f5f4bd35607c3968a5a15a5842b` | 1 / 5 |
| tianji-process-server | `593b8e2c1d2056eb932513462344cc2eba867dbc` | 134 | `harbor.k8s.internal.egon.top/stellar-enclosure/tianji-process-server@sha256:89d73becac70cb3f3746ea08740636b2b9a0fe5cee15ec28390aa0225b6e310a` | 0 / 3 |
| tianji-web | `945c392f676d2816fbe68a36787a4f67a250df79` | 136 | `harbor.k8s.internal.egon.top/stellar-enclosure/tianji-web@sha256:a53028363ba905273f213ddb689ed056318de2cab83a8cdabbde696535a44bed` | 0 / 6 |
| yaoguang-admin | `f0ba9cb1f1a71d16af8cb9c9971137728cad75c4` | 133 | `harbor.k8s.internal.egon.top/stellar-enclosure/yaoguang-admin@sha256:c855f7bf479bdea369dca21bac65d79785bfb8cd260c9784ee9655ec044a0dfe` | 1 / 6 |
| yaoguang-web | `60d7fbd5e385e1568945141bb556a6dd5a1ab1c8` | 127 | `harbor.k8s.internal.egon.top/stellar-enclosure/yaoguang-web@sha256:088aefa4f98722734d88ce64f1d743b3aabb3687d5e9302343e01cb2c41460c1` | 0 / 6 |

合计 Critical **3** / High **54**。逐镜像扫描时间、总数、fixable 与拉取验证：[harbor-images.json](../../../evidence/pve-test/2026-11-28-step6/harbor-images.json)。未进行未经授权的依赖升级或 CVE 静默。

本轮重建并采用：手秉 Pipeline 152、剑身 Pipeline 154、玉衡 Admin/Pub Pipeline 146。其他镜像保持锁定版本。三个源仓仅推 `pve-gitlab/dev`。玉衡原生 catalog `81000004` 激活版本 1→2，新 Admin producer 1→2，另 3 producer 不变；FULL 非 artifact 语义、policy/metadata digest 均未改变，扩展开关全程 false。实际服务 JAR、所有服务副本、Deployment UID/generation/GitOps revision 均用于原生资格核验。

## 4. 全量 39 Pod 分布与资源

实测时间 `2026-11-28T04:06:51.141159+00:00`。

| Namespace | Pod | Node | Ready | 重启计数 |
| --- | --- | --- | --- | ---: |
| stellar-apps-test | mcp-access-service-65db8c6445-hd8sh | worker01 | true | 0 |
| stellar-apps-test | mcp-access-service-65db8c6445-nmkks | worker02 | true | 0 |
| stellar-apps-test | model-access-service-74f6f9958f-frw2n | infra02 | true | 0 |
| stellar-apps-test | model-access-service-74f6f9958f-gz9gz | worker01 | true | 0 |
| stellar-apps-test | tianji-agent-api-797949f894-lch8m | worker01 | true | 0 |
| stellar-apps-test | tianji-agent-api-797949f894-vf948 | worker02 | true | 0 |
| stellar-apps-test | tianji-flowable-worker-78bf8d94bf-n2lkv | worker01 | true | 0 |
| stellar-apps-test | tianji-process-api-5d4bd7696f-2d5sv | infra01 | true | 0 |
| stellar-apps-test | tianji-process-api-5d4bd7696f-gs6n5 | worker02 | true | 0 |
| stellar-apps-test | yaoguang-stable-7fd649f485-wkrwx | worker01 | true | 0 |
| stellar-apps-test | yaoguang-stable-7fd649f485-zzxwd | infra02 | true | 0 |
| stellar-apps-test | yaoguang-worker-f558b9f6d-w5s2k | worker01 | true | 0 |
| stellar-permission-test | tianquan-jianshen-6c959848f8-gdhbg | infra01 | true | 0 |
| stellar-permission-test | tianquan-jianshen-6c959848f8-tlcmq | worker02 | true | 0 |
| stellar-permission-test | tianquan-shoubing-stable-56b4c98b48-bftsw | infra01 | true | 0 |
| stellar-permission-test | tianquan-shoubing-stable-56b4c98b48-dx9lf | infra02 | true | 1 |
| stellar-platform-test | tianshu-admin-stable-59b9d89757-9bjb6 | worker01 | true | 0 |
| stellar-platform-test | tianshu-admin-stable-59b9d89757-sc96v | worker02 | true | 0 |
| stellar-platform-test | yuheng-admin-574bc5f7b7-d77qj | worker01 | true | 0 |
| stellar-platform-test | yuheng-admin-574bc5f7b7-hmnkl | infra02 | true | 0 |
| stellar-system-test | tianshu-config-764d64669b-gs894 | infra02 | true | 0 |
| stellar-system-test | tianshu-config-764d64669b-zgxbb | infra01 | true | 0 |
| stellar-system-test | tianshu-config-publisher-789fb77f6-vl2hk | worker02 | true | 0 |
| stellar-system-test | tianshu-observer-56476b5546-7x65r | worker02 | true | 2 |
| stellar-system-test | yuheng-publisher-78849ccf5f-c59bl | worker02 | true | 0 |
| stellar-web-test | portal-web-cdc9f4dd-44mps | worker01 | true | 7 |
| stellar-web-test | portal-web-cdc9f4dd-cdl5h | worker02 | true | 7 |
| stellar-web-test | tianji-web-6f679cc89d-48dgj | infra02 | true | 0 |
| stellar-web-test | tianji-web-6f679cc89d-zgzzt | infra01 | true | 0 |
| stellar-web-test | tianquan-jianshen-web-c8b9f9fc8-khsr9 | worker01 | true | 7 |
| stellar-web-test | tianquan-jianshen-web-c8b9f9fc8-zt64b | worker02 | true | 7 |
| stellar-web-test | tianquan-shoubing-web-6c5f579cdd-9gvlz | worker02 | true | 7 |
| stellar-web-test | tianquan-shoubing-web-6c5f579cdd-swbkj | worker01 | true | 7 |
| stellar-web-test | tianshu-web-65f4cb466b-m4td5 | worker01 | true | 7 |
| stellar-web-test | tianshu-web-65f4cb466b-qgf4n | worker02 | true | 7 |
| stellar-web-test | yaoguang-web-68fdd7d894-mltwc | worker01 | true | 0 |
| stellar-web-test | yaoguang-web-68fdd7d894-pf2lz | worker02 | true | 0 |
| stellar-web-test | yuheng-web-67b599874-lv9hh | worker01 | true | 0 |
| stellar-web-test | yuheng-web-67b599874-mjbjr | infra02 | true | 0 |

按节点汇总：worker01=14；worker02=13；infra01=5；infra02=7。

```text
NAME       CPU(cores)   CPU(%)   MEMORY(bytes)   MEMORY(%)
infra01    2603m        34%      5274Mi          63%
infra02    3778m        50%      6118Mi          73%
worker01   322m         4%       6920Mi          56%
worker02   750m         10%      8254Mi          67%
```

pg-test：总连接 **50**；client backend **39**，排除诊断连接 **38**；业务 active（排除诊断）**0**。连接数含 PostgreSQL 后台进程的总数与业务客户端数分开报告。

## 5. 可观测与实际告警

四个 Java 命名空间增量 Pod 发现仅匹配 management-port=9090 和声明的 9090 端口。只读 pods RBAC、Alloy→9090 及四命名空间→4317/4318 CNP 为 additive，原有 control/workload 进程和自愈范围保留。RabbitMQ `stellar-test` 独立 job 避免扩大既有自愈选择器。

Loki node Alloy 仅为四个测试命名空间提取原始 `traceId`/`spanId` 为 structured metadata `trace_id`/`span_id`；全 10 个既有观测 agent 顺序滚动，位置/WAL hostPath、资源安全上下文和非星垣日志保持。Grafana Derived Field 同时匹配两种字段，Tempo→Loki 反查保留旧 baseline 查询。

真实 RPC 反例 trace：`973219c474575a13de141ef981a6031d`。客户端 `stellar-observability-probe`，服务端 `tianquan-shoubing-admin`；SERVER parentSpanId 等于 CLIENT spanId；两个 Span 均记真实 gRPC `UNAUTHENTICATED(16)`。实际经过 GAMMA，原生认证在业务 handler / quota 前拒绝；不是剑身成功 USER 调用。先前冷连接探测在原 1500ms RPC deadline 内失败；第二个探测先建立连接再发一次相同 deadline 的请求，未改生产超时、重试、认证或额度。所有临时 Job/SA/CM/CNP 已按 UID 删除。

P99 当前真实告警（没有压低阈值或静默）：
- `StellarTestHTTPP99High`，app=`tianquan-shoubing`，state=`firing`，value=`2.02752e+00`，activeAt=`2026-11-28T04:01:01.574210247Z`。
- `StellarTestHTTPP99High`，app=`tianshu-admin`，state=`firing`，value=`2.00704e+00`，activeAt=`2026-11-28T04:01:01.574210247Z`。

7 条 Stellar 规则均 health=ok；firing 表示实测延迟越过配置阈值，不能等同于规则故障或虚报“性能全部通过”。SERVICE 复测 3 个接口均 200，但本轮实测延迟约为摇光 11.57s、Agent 7.48s、Process 4.67s，后续需专门分析，未放宽任何生产 deadline。

Tempo 因实际内存接近旧上限导致重启/就绪抖动，受控升级到 release revision 3：request 768Mi / limit 1Gi / GOMEMLIMIT 768MiB；镜像、探针、安全设置与原 PVC UID `cd3f254d-d412-4416-9243-2ccffa6066f3` 保持。

查询、trace、Loki、告警与 Telegram 时间线：[observability.json](../../../evidence/pve-test/2026-11-28-step6/observability.json)。

## 6. HA、HPA、安全反例

- Ti stable 与手秉 stable 均完成按 UID/PDB 驱逐 1 Pod、滚动更新；PDB minAvailable=1，preStop=8s。4 并发、无 retry、无 redirect、严格 CA 的 1,335.47 秒窗口共 5,340 次探测，全部 200、0 5xx、0 异常、0 非法 JSON。探测对象为天枢公开 bundle 与手秉 discovery；不把它替代所有写业务无损证明。
- HPA min=3 时真实出现 3 Ready 且 Argo Synced/Healthy；经 GitOps 恢复 min=2 后因 JVM 内存固定开销，控制器没有自然缩回 2，随后执行 UID 保护的 scale=2 恢复稳态。没有声称自动缩容已发生，没有改变 80%/70% 阈值与 max=4；Argo 未强行回滚 replicas。
- 同一既有测试 Pod 到 pg-test:5432 成功、到 `pg-app-rw.data-prod.svc.cluster.local:5432` TCP 超时，并由 Hubble 确认 `DROPPED/POLICY_DENY`。未连接数据生产库认证、未发送 SQL 或修改 data-prod。
- 5 NS 环境/业务/PSA restricted v1.35 标签通过；3 个 Stage13 CEL policy 与 6 个 binding 的 UID/完整 spec hash 不变，failurePolicy=Fail/Deny，零例外。AppProject 目的地只含 5 测试 NS，数据底座无 Argo 接管。
- 原始驱逐/HPA/网络证据：[ha-isolation.json](../../../evidence/pve-test/2026-11-28-step6/ha-isolation.json)，安全与权限：[security.json](../../../evidence/pve-test/2026-11-28-step6/security.json)。

## 7. Ceph 与物理 SSD

- Ceph 3/3 OSD up/in，88 PG active+clean；唯一 health check 为 `BLUESTORE_SLOW_OP_ALERT`（osd.0/.1/.2），没有 mute。21 秒采样内 BlueStore/tracked slow counter 增量 0；OSD commit/apply 约 1ms，不把短采样解释为历史告警已消除。
- 三个 storage VM 的 QEMU 非旋转块设备：两轮 10s 的写 await 0.174–0.230ms、util 6.39–9.76%，没有积压队列饱和证据。
- 已额外只读核查 PVE 物理 SSD `/dev/sda`，Micron `MTFDDAK960TCB`：SMART PASSED、23°C，通电 36,752h；重映射计数 1，pending/uncorrectable/CRC 均 0；寿命字段 normalized=99/raw=1，保留原值而非猜测厂商编码。
- PVE SSD 两轮 10s：写 await 0.221–0.260ms，util 11.64–12.10%，队列均值 0.529–0.621，采样末 in-flight=0。序列号未归档。
- 这些 VM 共享 PVE 宿主机/物理盘，Ceph 三副本不构成三个独立物理盘故障域。本轮没有做 OSD/宿主机/SSD 故障演练，也未重启 OSD。
- 详细只读采样：[storage.json](../../../evidence/pve-test/2026-11-28-step6/storage.json)。

## 8. 交付、清理和人工测试边界

- 工作区内 21 个仓库根工作树（20 个业务/辅助仓加 `.github` 元仓）归档前均干净；main 与前阶段审计一致，所有 `.git/config` 的修改时间早于本次任务，未出现凭据配置。`infra-sre` 为本地非 Git 目录，仅 Stage12 的授权增量修改，未推送任何远端。`dba` 未部署、未推送；业务 origin 未推送。其他既有会话的外部 worktree 保留，没有冒充已逐个审计或清理。
- 3 个临时 Project Access Token（28/29/30）已经 GitLab 原生 RevokeService 撤销，严格 CA 的 `/api/v4/user` 全返回 401，admin 明文副本已删除；保留原有长期 GitOps/集群凭据，不误撤销。3 个复测 SERVICE token 由原生 revoke 接口接受（200），未落盘。
- 临时 Maven reader settings、.npmrc、truststore、CA 副本、临时操作/采样 harness 和本轮转发在最终归档/推送后清理；最终清理回执随外部证据包保存。Native catalog 幂等/审计台账保留 0600，台账不保存本轮签发 Token。
- 取消的测试 USER 在本轮开始的只读核查中为 DISABLED v7、membership DISABLED v3、0 SSO/authorization；本轮未登录或改动该 USER，也未恢复其临时策略/Owner 上下文。

留待用户人工功能测试：

1. 浏览器真实 USER 登录、天玑 Agent `/api` 与 Process `/process-identity` 双资源换票和剑身 USER 权限快照；本轮没有宣称该项通过。
2. 7 SPA 的实际页面、按钮/字段权限、跨租户拒绝、PKCE/回调/刷新/注销与会话生命周期。
3. 摇光向量检索/知识写入、天玑 Agent/Flowable 完整业务、玉衡配置发布及 LLM/MCP 外部 provider；现有禁公网出口与 disabled provider 边界不放宽。
4. 原生 JVM/Hikari 全实例覆盖修复后的逐 Pod 复验，以及真实 P99 高延迟的单独性能调查；不得只看 dashboard 有数或 inactive 告警便签全覆盖。

## 9. 配置与验证来源

- 冻结计划 SHA256：`1b825b3ebc2b7514872b41e8c3b4188ee0905d5a723ab4d4bb0bb27c6b5f2bf4`。规范来源为最终用户 Step6 指令与计划 §3.13–3.14，未声称存在另一份未提供的正式 Spec。
- Java 聚焦验证：剑身 9、手秉 9、玉衡 24 个测试；实际 golden CI 154 / 152 / 146 全绿。没有引入依赖版本变更，所有发布来自 CI 真实 JAR 与 pinned OCI。
- Alloy collection 14 tests、dashboard 13 tests；promtool 71 rules syntax PASS，Stellar unit PASS（含真实 HTTP Span fallback 与 RPC 排除）；Alertmanager 路由 9 个正反例 PASS；执行 skill 资源检查 15 Markdown / 19 resources PASS。
- 操作性冻结计划与最新用户指令为本轮运维验收基线；不把编码计划结构格式检查、静态测试或候选修复替代运行门禁。
- Stage12 可重渲染的本地源码保留 `--stellar-test` 开关，重新生成完整 workload/cluster 配置须与原 `--platform --pg --velero` 一起使用；原 control profile 不追加发现。源文件清单与 SHA256 随外部归档保存，未将 infra-sre 推送任何公网。

## 10. Literal Rules 与 Manual Checks 独立复核

| Rule | Applicability | 状态 | Diff/路径与检查证据 |
| --- | --- | --- | --- |
| 1 | Applicable | PASS | 新增类型为 Configuration、Interceptor、Endpoint 及对应 Test；没有新普通业务载体。 三个最终 CI 编译成功，9/9/24 个聚焦测试通过。 |
| 2 | Applicable | PASS | 观测装饰器保留原生 metadata、Bearer、角色、请求体与截止时间；未新增业务层输入。 非法 native metadata/凭据、失败/取消、角色隔离及只读工厂行为测试；真实认证拒绝反例。 |
| 3 | Not applicable | N/A | 没有新实体、普通 POJO、record、持久化枚举或 Converter。InfoContributor 复用框架投影。 审阅三仓最终 Java diff；没有新增模型转换路径。 |
| 4 | Applicable | PASS | 所有新 Spring 配置/Bean 具稳定名称；依赖由有 Qualifier 的 Bean 工厂参数传入；启动事实日志使用 Slf4j。 工厂装配、默认关闭、敏感 sentinel 不外泄测试。手工构造的 SDK Interceptor 不属于 Spring 构造注入。 |
| 5 | Applicable | PASS | JDK、既有 Spring/Micrometer/OpenTelemetry/Hikari API；没有新增工具依赖。 三仓 POM/锁定依赖不变；包级导入和原生工厂复用检查。 |
| 6 | Applicable | PASS | 使用 Boot Info/Jackson 与原生 Micrometer scrape；不引入 JSON 框架、业务枚举编码或新 JWT 字段。 白名单 InfoContributor 测试；Token、URL、数据源参数不进入观测导出。 |
| 7 | Applicable | PASS | 新增接入开关默认 false；publisher 端点仅匹配既有 NON_WEB/publisher/合法角色。 配置开关和角色组合测试；不修改各业务 application profile 的原有权限语义。 |
| 9 | Applicable | PASS | 使用 gRPC Interceptor 装饰器、Spring BeanPostProcessor 与原生 Hikari tracker；没有新增复杂业务流程。 上下文关闭、只结束一次、原始返回 Map/异常不变及关闭路径测试。 |
| 10 | Applicable | PASS | 时延、Trace 时间与测试 Duration 使用既有 java.time/SDK；不改生产 deadline、TTL 或采样以外的时间门禁。 CallOptions/deadline 原样保留测试；P99 使用秒单位并保持 1 秒/3 分钟。 |
| 11 | Applicable | PASS | 保持既有模块/三层边界和 Egon 原生 JDBC 角色守卫、Outbox、CQE；没有 schema/唯一键/DDL 修改。 工厂仅附加供应商指标 tracker，不 unwrap、不反射读取受保护数据源、不新建连接；Native 制品更新 policy/metadata 摘要不变。 |

| Manual Check | Applicability | 状态 | 证据 / finding / action |
| --- | --- | --- | --- |
| MC-ARCH-001 | Applicable | PASS | 应用级接入保持原有包/模块；Stage12 仍由运维受控应用，Argo 不接管数据底座。 |
| MC-REUSE-001 | Applicable | PASS | 复用既有 Boot/SDK/Hikari、原生资格/激活接口与锁定 CI 配方；未复制基础库或发布新 Maven 版本。 |
| MC-DEP-001 | Applicable | PASS | 最终三仓 POM/公共库坐标、镜像 Dockerfile 源守卫不变。 |
| MC-NAME-001 | Applicable | PASS | 行为类型命名与角色一致；没有新模糊 POJO。 |
| MC-VALID-001 | Applicable | PASS | 身份/metadata/权限/DDL 校验未移除；非法凭据实际在 handler/额度前拒绝。 |
| MC-MODEL-001 | Not applicable | N/A | 没有新增业务模型、实体继承或 Lombok 构建目标。 |
| MC-CONVERT-001 | Not applicable | N/A | 没有新增跨层模型/JSON 转换；框架 Info 投影使用既有处理链。 |
| MC-LOG-001 | Applicable | PASS | 日志/Span 仅导出方法、状态、白名单配置事实；真实凭据扫描单独执行。 |
| MC-BEAN-001 | Applicable | PASS | 稳定 Bean 名、Qualifier、默认关闭和现有角色生命周期；无构造/字段注入改造。 |
| MC-UTIL-001 | Applicable | PASS | 仅原生 JDK 与既有框架/供应商接入 API；无新工具依赖。 |
| MC-JSON-001 | Applicable | PASS | Boot/Jackson/原始 logstash JSON 保留；Loki 仅增加 structured metadata 别名。 |
| MC-TIME-001 | Applicable | PASS | 生产时间预算不变；真实 Span 秒级 histogram 和告警边界单测通过；证据统一 UTC，生成时间另标用户时区。 |
| MC-CONFIG-001 | Applicable | PASS | 5 NS、16 私有 digest、CA/PSA/CEL/AppProject 边界与原有 Stage12 157 目标保持。 |
| MC-PATTERN-001 | Applicable | PASS | 装饰器/原生策略/工厂接入保持原业务；没有新增业务条件决策链。 |
| MC-SCOPE-001 | Applicable | PASS | 仅 private dev；infra Stage12 本地改动/受控应用；无公网 push、DataProd/dba 部署或 OSD 重启。 |
| MC-TEST-001 | Applicable | FAIL | 运行门禁多数已通过，但 JVM heap/thread 仅 5/25、Hikari 仅 1/25 有原始 meter，不能将单测或大盘有数替代全实例覆盖。 |
| MC-BLOCKER-001 | Applicable | FAIL | 保留并公开原生指标覆盖缺口及真实 P99 告警；整体不能签全量 PASS。后续需受控源代码修复、重建及真实制品资格更新，不能复用已撤销的天枢发布上下文或恢复已取消 USER/额度流程。 |

完整可机读审计：[audit.json](../../../evidence/pve-test/2026-11-28-step6/audit.json)。源码检查通过不覆盖未完成的运行可观测要求，MC-TEST-001 / MC-BLOCKER-001 保留 FAIL，终态整体判定 **PARTIAL**。

2026-11-29 Portal 头像部署前只读核查：`business-files` 私有桶 HEAD 200，应用身份允许对象读写；既有探测 Pod `10.244.3.63` 到 RGW `172.22.92.107:443` 的连接在 storage02 实际显示节点源 `172.22.92.104`，且该主机已有 `443/tcp` 放行，瑶光两个 stable Pod 的连接超时对应现有 Cilium 无 RGW 出口许可，本次只增补瑶光 stable 的精确 RGW 出口策略，不改主机防火墙。
