# 租户入口 Phase 4A 交付

日期：2026-12-02，展示时区 America/Puerto_Rico。用户已批准 Phase 3，本阶段只授权源码、本机依赖和隔离验证。Phase 4A 的实现和要求的隔离验证已完成；真实 pve-test、数据库维护、后端发布、Gateway/Cilium、双租户浏览器和 S3 验收属于尚未放行的 Phase 4B。

最终有效基线：[入口契约 §2/4.2/6/7](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase0/contract.md)、[4A 实施附录](../../../docs/egon/spec/2026-12-02-tenant-ingress-phase4a/contract.md)。后者将用户已授权的 ACK、候选探测、真实回执和容量退役要求落实为内部协议，不表示用户单独审阅过每个新增实现字段。

## 本地交付与提交

完整 SHA、父基线和每个提交的精确路径见 [repository-delivery.json](repository-delivery.json)。所有提交均在本地 dev，未推送。

| 仓库与完成范围 | 本地提交 | 验证 |
| --- | --- | --- |
| 守柄 Starter：私有 TLS 18129、实际进程 ACK、startup、仅 SERVICE 的 PREPARED 候选探测 | `cde90a7bb232de5aa2d4e29ac828aea099b49ee3` | 66 项，零失败/错误/跳过；[归档日志](shoubing-validation.log) |
| 天枢：PRIMARY resolve/report、全部目标原子 SUCCESS、OBSERVE 退化、历史排空/退役、旧 known 恢复、受管 SQL 尾版本 | `7bc5889537e79f9c3d4bacd7a4aeb77667c44539`、`765a7a9493e179cac2d43e9572b20674edd5d21a` | PostgreSQL 18.3 与 HTTP/DDL 等 85 项，零失败/错误/跳过；[归档日志](tianshu-validation.log) |
| 玉衡：固定模板和受限 K8s 能力、EndpointSlice、真实 TLS 取证、SERVICE 权威、持续对账/双重排空/完整回执、独立非 Web 入口 | 最终实现 `4d0a1713875b77d356e231688d88eba67e01a75c`；前序 10 个实现及纠正提交逐项列在索引 | 最终合并 18 类 152 项，零失败/错误/跳过；[归档日志](yuheng-validation.log) |
| platform-deploy：独立候选、准入/RBAC、18120 受限双向 TOKEN 通道、Gateway 单 listener CAS、参数与执行表 | `12afbfc5ee99850100a72a93400dfc369b897a6a`、`f285516ce2b55beefb8a3a3aa6dc5d3976910270`；本目录与契约元数据随本次独立文档提交 | 4 组离线候选验证和本机 Nginx TLS；[执行记录](../../../docs/egon/plans/2026-12-02-11-42-tenant-ingress-phase4b-preparation.md) |

玉衡的独立进程仅由首参数精确匹配 `tenant-entry-publisher` 启动，加载受保护的独立配置，创建有界调度/探测资源。普通 Admin、旧 URL 发布器、旧配置 profiles 及其业务能力保持原行为。发布器没有数据库、迁移、普通 Outbox dispatcher 或通用 URL 写入角色。

## 验证覆盖与边界

- **固定模板**：实际 Java 输出 36 条 Route，覆盖 8 种启用应用组合；整租户停用为 0 条。缺省子应用同时移除自身 Route 和 entry/Portal 的 popup 规则。结果通过锁定官方 Gateway API CRD 形状校验。最终缺失位置仍按六个稳定名称提供历史证据。
- **防重放和 ACK**：每次副作用重新读取当前 head，固定 revision/fence 与 UID/resourceVersion CAS；旧 query、旧 attempt、旧 fence、迟到写和未知提交不能重开。实际 Service/EndpointSlice/Pod/主容器库存前后相等，初始及最终两轮 ACK 按物理 Pod 合并，最终 `podUid:startupUuid` 完全相同且请求剩余租约仍有效。100 目标与没有通知时的实际周期补偿均已执行。
- **真实探测与回执**：本机真实 HTTPS 验证 CA/SAN、直连地址、Nonce、完整安全 JS、Discovery/JWKS 和停用 404；DNS 集合使用确定性夹具。普通 PREPARED 请求继续拒绝。只在全目标证据通过后由天枢同一 PRIMARY 事务推进 SERVING/SUCCESS，故障注入会整笔回滚。探测或确定的所有权冲突保存逐项失败；缺 ACK 阻断附着并保留 PUBLISHING；FAILED 只能经现 UI 显式 retry 增加 attempt。
- **历史和停用**：使用已提交撤销事实，本地 monotonic 18 秒与 PRIMARY `issuedAt >= drainNotBefore` 两道门槛；重启重等。entry/Portal 的移除应用更新同样受约束；新 ACK 缺失时可独立撤销已排空的旧子 Route。物理 REVOKED 的兼容旧版本跨新发布仍能补齐排空起点。退役前重查真实六槽，不将外部对象、读取失败或空集合当成无引用证明。
- **证据时效**：每个 history 副作用重取六槽；所有报告都在最后权威读取后执行明确的本地新鲜度门禁。最终 ACK 不会被末次权威读取耗尽，旧 Route 观测也不会重盖当前时间，已解除的冲突不会被旧证据写成永久失败。
- **保留证明**：[preservation.json](preservation.json) 记录起始 823 份文件零变化、四前端 HEAD/status 与原 dist 全部保持、冻结 Schema/模板保持、原 Maven Starter 保持原摘要。本阶段未改剑身、瑶光、web-sdk 或四前端源码。四前端和 Phase 1 候选仍按用户要求保持未提交。

日志只规范了行尾空白，原始文件位置和原始/归档 SHA-256 均保存在测试回执。原始命令、各测试类数量、RED 失败及制品摘要见 [test-results.json](test-results.json)。[最终 Spec 审计](final-spec-audit.md) 单独列出每项要求、17 个 Manual Check 与 10 条 Java Rule。

## Phase 4B 确认与执行入口

[执行候选与用户确认表](../../../candidates/pve-test/tenant-ingress-phase4b/README.md) 已给出 0→1 启动、受管 DDL 13→14→15、备份读回、失败/未知提交核对、撤销和联合恢复步骤。新参数模板默认空值并拒绝执行，实际秘密材料只放在受保护配置中。

| 需要用户/环境负责人确认 | 注入或验收内容 |
| --- | --- |
| 变更窗口和恢复 | 正式 context、维护起止/责任人，三库及 Outbox 的 PRIMARY/角色/历史，备份读回与恢复回执、LSN、RPO/RTO，S3 维护和对象版本 |
| 网络、DNS 与 TLS | 18128 实际 peer CIDR、18129 kubelet 来源、Gateway 批准地址、通配域名与各内部 SAN/CA/Secret；真实 Cilium 允许与拒绝 |
| SERVICE 与权限 | 控制 owner、issuer/client/app/source/env/context/audience、四固定 scope、投影版本；每组 registration+audience 的 TOKEN/POST/HTTP 18120 绑定，ACTIVE catalog 及限定授权 |
| 两个实际租户 | 两个不同 ACTIVE 的 initialAdminSubject、实际 identityTenantId、OAuth 回调/权限元组与测试员；不在 Git 填真实凭据或身份材料 |
| 制品与容量 | 源码全 SHA、正式版本和 JAR/镜像摘要，五后端/四静态/独立发布器容量及连接预算，保留旧制品 |
| Gateway 变更 | 实际 UID/resourceVersion/class、七个旧 listener 与旧精确 Route 基线、单 listener CAS、DNS 变更编号和 T01–T09 双租户验收 |

正式入口仍需既有 Phase 1 静态候选的受控交接。新检出时按其已审回执恢复该输入，不能用缺失输入或陈旧 node_modules 代替旧制品。

## 可复跑的本地检查和临时工具处置

交付验收已收敛到 [tools/verify_delivery.py](../../../tools/verify_delivery.py)。在 platform-deploy 仓根运行以下命令：

```sh
python3 tools/verify_delivery.py --phase phase4a
```

统一入口读取现有工作区、旧 dist、本机 Maven 和原离线缓存，默认在新临时目录生成回执，支持 `--output-dir`。历史 `verify-delivery.py` 命令保留为兼容入口，默认仍将回执写回本目录并从本地 Git 回放原 Phase 2 验证器。保留检查仍严格比对当前工作区和阶段基线，包含本次目录整理在内的后续改动会报告差异。Maven 验证使用独立副本，未覆盖主缓存的 Phase 3 Starter，也未上传新 GAV。

永久验证已收录为各仓的 JUnit、Route CRD 校验器、候选渲染测试和交付验收工具。Root 临时源码归档和一次性生成脚本在证据封存后删除；本轮没有遗留未决 `scripts/work/` 脚本。受控本机 Maven 缓存、最终 Starter/TianShu 封存制品及验证日志保留，供 4B 发布前再次核对。

**Phase 4A：源码与约定隔离验证完成。完整入口的最终 Spec 判定仍为 PARTIAL — Spec requirements are unmet or unverified：仅剩明确属于未授权 Phase 4B 的真实环境验收，不能以本机测试宣称上线通过。**
