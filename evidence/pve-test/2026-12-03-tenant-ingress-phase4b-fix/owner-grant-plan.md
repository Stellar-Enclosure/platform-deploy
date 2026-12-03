# 原生 owner 授权增补

本轮 Fix 只编译和离线验证。下一维护窗经用户重新放行后，在 IdP 业务和 dispatch 暂停期依次运行。三个 owner scope 连接到 18443 私网 HTTPS。既有 token audience 保持原域名语义。

| 现有 actor → 既有 ACTIVE 目标 grant | 唯一新增 scope | 既有 ACTIVE client scopes | 目标 grant scopes |
| --- | --- | --- | --- |
| 天枢 Admin／ConfigPublisher → 守柄 | `service:tenant-ingress:identity-provision` | 天枢 5→7，含下一条 | 2→3 |
| 天枢 ConfigPublisher → 剑身 | `service:tenant-ingress:authorization-execute` | 同一 client | 3→4 |
| 剑身 → 守柄 | `service:tenant-ingress:identity-verify` | 剑身 10→11 | 3→4 |

固定两次 client scope 更新与三次资源 grant 更新。所有既有 scope、issuer、Source、audience、凭据代次、目标 Resource、应用及状态保持。原发出的 SERVICE 票会由原生 client 更新撤销。使用原凭据重取，逐边验证精确签名 caller、issuer、audience、scope、source，并回归各旧 scope、玉衡误用、错误受众、旧端口与跨租户拒绝。撤回 scope 时同样需要换领 token。

## 执行件

1. 将 [OwnerScopeCommand.java](../../../candidates/pve-test/tenant-ingress-phase4b-fix/OwnerScopeCommand.java) 对当窗确切守柄 Admin 可执行 JAR 解包出的 `BOOT-INF/classes` 和 `BOOT-INF/lib/*` 编译为独立工具，用该可执行 JAR 的 Boot `PropertiesLauncher` 加载 `-Dloader.path=<工具类目录>` 以及 `-Dloader.main=top.egon.cola.platform.tianquan.shoubing.admin.support.bootstrap.OwnerScopeCommand`。校验两份制品 SHA，使用已批准的原生 owner 工具运行身份。
2. 将 [命令样式](../../../candidates/pve-test/tenant-ingress-phase4b-fix/owner-command.template.json) 在工作区外真实 0700 目录填为 `command.json`，文件 0600。由保护读回核对当前 PRIMARY 数据库 OID、原生服务 Realm／issuer、两实际客户端和三个 grant 的行 ID、scope、版本、代次与两 Source／管理者。现成原生 guard 的 `connection.json`、私钥和连接凭据在执行时才存在，留在保护目录。独立 `plan <目录>` 离线给出固定矩阵和命令 SHA，明确签收后才运行 `execute <目录> <步骤> <SHA>`。
3. ADD 顺序 `tianshu` → `jianshen` → `tianshu-shoubing` → `tianshu-jianshen` → `jianshen-shoubing`。每次只执行一行，读取前序回执、实际完整矩阵、TLS PRIMARY 与版本 CAS，单行提交后获取实际新版本并再读回全矩阵。原生 grant 每项自行提交。留存每步独立开始与完成回执，禁止把五步视为单事务。
4. 数据漂移、开始无完成、提交状态不明、任一原生读回或旧票回归失败时停止后续步骤，冻结原有暂停，保存只读确证。已经完整完成的授权若需撤回，签收新的 `RESTORE` 命令，输入已读到的当下版本及准确旧 scopes，按相反顺序恢复并重新取票。只部分提交的情况保全并逐行原生对账，未形成精确回执前不重试或覆盖。

## 另行开通的有限目标租户边

上表不承担 B1.5 九条发布／feed 权限或两个新租户的目录准备。等真实 ID 取得后，每个 scope 在首次 register 前签收其 canonical TENANT SERVICE 与 CLIENTS HUMAN issuer／realmKey、DDC tenant-registry、META 源导入与读证明。精确列来源应用、作用域及 audience；仅剑身到天枢使用 `TIANSHU_CATALOG_READ`，业务证明只供天枢／玉衡必要目标。目标 `test1,test2 × {tianshu,yuheng}` 共四 scope、六 producer READY 和资格。旧控制 Scope、十一完整成员及旧 OAuth 边按原授权维持。借用控制租户签名、给 USER 发 catalog-read 或复制资格即停止。
