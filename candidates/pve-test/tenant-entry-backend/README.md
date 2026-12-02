# Phase 2 后端候选接入说明

当前只有源码、隔离验证及候选配置，未引用到任何现有 overlay，未部署应用，未开通租户或发布 Route。Phase 1 前端与静态候选保持待审。

## 固定接入

所有消费进程使用 `egon.cola.platform.tianquan.shoubing.tenant-ingress`。`enabled` 默认 false；显式启用时设置 `receiver`（SHOUBING/JIANSHEN/YUHENG/TIANSHU/YAOGUANG）、`server.forward-headers-strategy=NONE`、`trusted-peer-cidrs` 和 `instance-id=<Pod UID>:<startup UUID>`。CIDR 必须从实际 Cilium/Envoy socket peer 测得并限定，空列表拒绝流量，不能填全网放行。各 Admin 的首个 Engine Valve 捕获实际 Connector 对象、原始 Host 和 socket peer；不能以转发头代替物理来源。

18128 是新增 HTTP connector；旧内部/管理端口保持。旧端口的保留头或新 Host 仍拒绝，即使开关关闭。Cilium 隔离、Service/EndpointSlice、网关来源、原始 Host 和副本预加载的联合验证留在 Phase 4。

远程 feed 的 `feed-url`、`feed-registration-id`、`feed-credential-issuer`、`feed-control-tenant-id`、`feed-audience` 只来自受保护部署配置。继续使用既有控制身份 `119667689788309504` 和旧 SERVICE issuer/凭据。HTTPS 可用；本环境唯一 HTTP 例外为 `http://tianshu-admin-http-stable.stellar-platform-test.svc.cluster.local:18080/internal/v1/tenant-ingress/snapshot-leases:resolve`，不得改成泛 `.svc` 例外或自动跟随重定向。凭据不能进入公开 config.js 或证据文件。

天枢本地 Source 从 PRIMARY 读取；`egon.cola.component.tianshu.tenant-ingress.environment` 与 `callers.<client-id>.{issuer,resource-uri,app-id,source-biz-code,source-app-code,apps}` 精确绑定 SERVICE 调用者。该 feed 不新增公开 Route。5 秒对账不依赖通知，15 秒租约从本地发起调用的 monotonic 时刻计时，3 秒调用预算。

## HUMAN 与旧 SERVICE 并行

守柄 `egon.tianquan-shoubing.oauth.human-issuer.bindings[].{tenant-id,issuer,clients[]}` 中的 client 包含 `app-code/client-id/resource/redirect-uris`，必须与既有 ACTIVE Realm 和数据库 PUBLIC USER 客户端的完整回调集合一致。`oauth.portal-sessions[].issuer` 与 `foreign-user-authority.bindings[].target-issuer` 明确新 HUMAN 目标；原 `issuer` 仍代表真实旧 SERVICE 调用者。配置默认空，不隐式开通账号或客户端。

剑身现有 `egon.tianquan-jianshen.catalog-runtime.bindings[]` SERVICE binding 的 `delegated-users[].{issuer,resource,client-id}` 只增加同一身份租户的有限 USER 绑定。`receiver-resource`、SERVICE issuer、caller/source、producer/catalog/digest qualification 保持原值。`expected-resource` 表示 USER audience，须与新应用 `https://<host>/<app>/api` 精确对应。返回权限快照保留验签 USER issuer，RBAC filter 的 issuer 连续性检查保留。identity authority binding 同时声明旧调用来源与 HUMAN target tuple，不能仅改一个 issuer 值。

瑶光新头像地址为 `https://<verified-host>/portal/api/v1/portal/files/avatar/<uuid>`，查询同时限制业务租户、identity tenant、subject 和 file ID。旧入口保留旧 URL。Portal 使用同源认证 Blob 请求并释放 object URL。

## 天枢受管迁移与回退

[tianshu-persistence.candidate.yaml](tianshu-persistence.candidate.yaml) 从原配置逐字复制，仅新增 `ddc_tenant_ingress_binding`、`ddc_tenant_ingress_snapshot` 两条 `STANDARD_TENANT_ID` 路由。未添加开通写入器、业务 Outbox 发布或 Route 控制器。

未来先以有效候选拓扑运行 `DdcPersistenceMigrationCli upgrade-tenant-ingress --target-config <受保护配置>`，核验 13 份脚本、两张表及 `public.ddl_history` / `egon_outbox.ddl_history` 原子拓扑指纹，再启动对应 Admin/Worker。即使入口关闭，新二进制仍要求该 schema。共享库进程需协调升级，旧拓扑二进制在指纹升级后不能直接冷启动回退；回退须匹配二进制、拓扑和受管历史，不能逆向删除已应用 DDL。

独立 `/actuator/info` 的 `tenantIngress.ready/instanceId/preloaded` 投影用于新入口检查，不替换旧 readiness。发布侧 Pod ACK、EndpointSlice 对账和启动门控由 Phase 4 实现，当前不能从该投影断言集群已可切流。

进入 Phase 3 前需确定有效部署元组、数据分区和协调升级窗口；本说明不构成执行线上 DDL、变更 Service/Route 或切流的授权。
