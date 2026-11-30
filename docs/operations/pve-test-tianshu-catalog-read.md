# pve-test 天枢语言目录读取授权

天枢语言包使用目录 `81000001`，租户 `119667689788309504`，业务作用域 `xingyuan/default/test/tianshu`。测试库备库已核对五个 scope 实体均启用，剑身已激活版本 2，其中 `tianshu-java` 生产者版本为 2。天枢已有对应来源和导入回执，来源含 1456 个词条，尚无该目录的激活投影。首次读取需要向剑身获取版本 2 的描述符。

审批对象仅为天枢现有运行身份 `stellar-test-tianshu-service-tenant-a` 对该目录和生产者的 `READ_DESCRIPTOR`。手秉 OAuth scope 是 `tianquan-jianshen:permission-catalog:read`，受众是 `https://jianshen.test.stellar.k8s.internal.egon.top/api`。现有运行身份和剑身 Resource grant 均为 ACTIVE，尚缺该 scope。独立的发布 SERVICE 账号已禁用，发布授权保持现状。

## 手秉授权

使用具备 OAuth 客户端读取、编辑和 Resource 授权权限的测试环境管理员。以下路径基于 `https://shoubing.test.stellar.k8s.internal.egon.top/api/v1/tianquan-shoubing`，客户端所属 realm 是 `tenant:119667689788309504`。审批记录留存客户端、Resource grant 和 Resource 的当前版本与 scope 集合。

1. 查询 `GET /clients?realm=tenant:119667689788309504`，按 `clientId=stellar-test-tianshu-service-tenant-a` 精确取一条 ACTIVE、CONFIDENTIAL、SERVICE 记录，确认 `appId=tianshu`。查询 `GET /clients/stellar-test-tianshu-service-tenant-a/resources?realm=tenant:119667689788309504`，确认 `stellar-test-jianshen` 的 ACTIVE `CLIENT_CREDENTIALS` grant。查询 `GET /resource-servers/stellar-test-jianshen`，确认 Resource URI 与上文相同，状态为 ACTIVE（现场版本为 1）。
2. 若客户端尚缺所需 scope，调用 `PATCH /clients/stellar-test-tianshu-service-tenant-a?realm=tenant:119667689788309504`。用刚查询到的 `version` 填入 `expectedVersion`。以下是已核对的字段和更新值，其中 `expectedVersion` 示例必须用实际读回值替换。保留客户端现有属性。如果读取的 scope 集合出现额外变更，重新核对后再更新。

   ```json
   {
     "clientName": "Stellar Test tianshu-service-tenant-a",
     "status": "ACTIVE",
     "accessTokenTtlSeconds": 300,
     "refreshTokenTtlSeconds": 0,
     "expectedVersion": 10197,
     "allowedScopes": [
       "service:authorization:policy",
       "service:authorization:snapshot",
       "tianquan-jianshen:permission-catalog:read",
       "tianquan-shoubing:audit:append",
       "tianquan-shoubing:security-state:resolve"
     ]
   }
   ```

   客户端 scope 的更新会使该 SERVICE 身份的旧 token 失效。复测依赖它的鉴权快照、策略读取和审计写入，确认服务已重新取 token。手秉会检查客户端版本，发生版本冲突时重新读取并核对 scope 差异。
3. 若 Resource grant 尚缺所需 scope，调用 `PUT /clients/stellar-test-tianshu-service-tenant-a/resources/stellar-test-jianshen?realm=tenant:119667689788309504`。以下 `expectedResourceVersion`、`expectedGrantVersion` 为现场读取值，实际操作以当前回读为准。

   ```json
   {
     "grantType": "CLIENT_CREDENTIALS",
     "tenantId": "119667689788309504",
     "expectedResourceVersion": 1,
     "expectedGrantVersion": 0,
     "allowedScopes": [
       "service:authorization:policy",
       "service:authorization:snapshot",
       "tianquan-jianshen:permission-catalog:read"
     ]
   }
   ```

4. 重新读取客户端与 Resource grant。确认两处均只增加这一项 scope，两个原有剑身运行 scope 仍然存在。重复执行时跳过已经符合预期的更新。

## 剑身目录授权

当前 B0 仅用于首次初始化，不能为已有激活版本的目录补 grant。当前源码未提供更新这一张 grant 表的常规管理 API。由剑身数据库所有者按已审批的测试变更单执行配套 SQL。变更单记录操作者、所有者分配的唯一 grant ID、执行前事实和回读结果。

```bash
psql -X -v action=grant -v grant_id="$approved_grant_id" -v change_actor="$approved_actor" \
  -f docs/operations/pve-test-tianshu-catalog-read.sql
```

使用操作方受保护的现有连接参数。SQL 核对测试主库名称与 OID、ACTIVE 目录与启用的生产者，锁定目录后为确切 issuer、clientId 和受众写入唯一授权。使用同一个 grant ID 重跑时只回读。已有不同内容或已撤销的授权会中止。回读应显示 `capabilities=["READ_DESCRIPTOR"]`、`allowed_source_refs=[]`、`allow_permission_expansion=false`、`enabled=true`。授权对读取目录描述符生效，客户端仍需同时通过手秉认证与 OAuth scope 检查。

## 生效与回退

目录读取还需要集群管理方应用同目录的 `pve-test-tianshu-catalog-ingress.yaml`。这条 Cilium 策略仅允许
`stellar-platform-test` 中使用 `tianshu-admin` ServiceAccount、带有该应用标签的 Pod，经 Gateway 443
向鉴身域名发送指定目录的描述符 GET。其它域名、方法和路径不在该策略的允许范围。
它与现有集群入口策略并存，不扩大 Argo CD 的集群资源管理权限。回退时仅删除该同名策略。
天枢两个 Admin Deployment 将此域名定向到现有 Gateway ClusterIP `192.168.20.108`，保留原始
HTTPS URI、SNI 与 CA 校验；本次已核对 Gateway Service UID `35af9b6e-92cc-40ba-be1e-f5cef7e8230a`。

先落剑身的有限 grant，再配置手秉两层 allowlist，最后发布测试环境运行配置与镜像。Argo CD 应用 `stellar-test-wave-a` 追踪内网 GitLab 的 `dev`。确认预期提交已同步、PreSync Job 完成、剑身与天枢相关副本 Ready。

- 未认证访问剑身的新描述符路由应返回 401 JSON。若仍返回 200 HTML，检查新路由是否生效。
- 以现有登录会话和当前权限快照绑定的目录版本请求 `common` 包，中英文各次均应返回 HTTP 200 和相应 locale 的非空 messages。刷新后在 `tianshu_test` 查询 `public.ddc_catalog_activation_projection_t0`，同一 tenant/scope/version 应只有一条记录。未登录的 admin bundle 仍应返回 401。此次后续 SQL 修复经[单独批准的制品发布](pve-test-tianshu-tenant-cte-fix-release.md)激活了版本 `3`，当前页面由权限快照自动选择版本 `3`；原问题 URL 中的版本 `2` 是历史版本参数。

撤销时先用相同 grant ID 将该条剑身授权停用，再用最新 CAS 版本从手秉既有 Resource grant 和客户端各移除新增的 OAuth scope，并回读剩余集合。

```bash
psql -X -v action=revoke -v grant_id="$approved_grant_id" -v change_actor="$approved_actor" \
  -f docs/operations/pve-test-tianshu-catalog-read.sql
```
