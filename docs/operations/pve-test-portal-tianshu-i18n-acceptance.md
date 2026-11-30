# Portal / 天枢多语言测试环境验收

2026-11-30 已完成本次发布与真实登录验收。运行配置提交为 `8c7b00a93ec721efff8b79724da315256a3c9429`，GitOps 为 `Synced/Healthy`，天枢前端两个副本运行固定镜像摘要 `8fd891688e4bd2c2f60534dc0f03b47aa24bb27ab6d15166bd189aa41e2d50da`。

## 交付行为

- 天枢的会话检查和编辑器加载使用内容区 loading。实际进入天枢时可切回 Portal 首页，再通过原页签返回；会话检查期间也可打开顶部用户菜单。
- 修正目录逻辑命名空间、目录读取配置及受限路由，补齐仅限目录 `81000001 / tianshu-java` 的运行只读授权。修正租户拦截器改写 CTE 后缺少 `tenant_id` 的 SQL 故障。目录已按原生制品资格和 CAS 流程激活版本 `3`，页面由权限快照自动使用此版本。
- Portal 用户菜单已有“个人资料 / 语言 / 退出登录”，语言支持简体中文和 English。只接入天枢；其他业务应用保持现有语言行为。
- 修复权限快照提前续期后翻译加载器仍沿用旧截止时间的问题。共享包正式版本为 `0.1.7`；同一权限上下文续期时保留译文和页面，真正过期或切换身份仍使旧译文失效。

## 证据

真实页面先显示中文，再切英文，跨过首次权限快照约 120 秒的旧截止时间后英文仍正常，随后再次切中文成功。业务域筛选输入 `locale-check-unsaved` 在切换中保留，验收结束已重置，没有保存业务数据。中英文标题、命名空间/环境/应用提示、查询/重置和服务总数均已通过页面状态核对。

- [浏览器验收](../../evidence/pve-test/2026-11-30-tianshu-i18n/browser-acceptance.json)：隔离浏览器、原有测试账号、真实控件操作和页面显示。
- [运行状态与请求](../../evidence/pve-test/2026-11-30-tianshu-i18n/runtime-final.json)：GitOps、副本镜像、bootstrap/bundle/权限请求 HTTP 200，以及发布后授权状态。
- [正式前端制品](../../evidence/pve-test/2026-11-30-tianshu-i18n/frontend-renewal-release.json)：SDK CI `248`、天枢前端 CI `249`、Nexus 和 Harbor 双读。
- [后端激活](../../evidence/pve-test/2026-11-30-tianshu-i18n/backend-activation.json)与[临时授权关闭](../../evidence/pve-test/2026-11-30-tianshu-i18n/publisher-window.json)：后端 `d62b180`，目录与生产者版本均为 `3`；四个发布客户端、两个专用资源和两个 OAuth 授权均已禁用，临时明文与 Job/Secret 已清理。运行身份仅保留批准的目录读取权限。

验证结果：Portal 82 项测试、天枢前端 274 项测试、共享 web 包 140 项测试通过；共享 SDK 另有 62 项 React SDK 与 153 项权限工具测试通过。后端 42 项定向测试通过，包含 5 项实际 PostgreSQL 测试，并验证 TenantLine → ShardingSphere → PostgreSQL 查询链路。类型检查、18 个语言目录/76 个源码文件检查、正式包与测试包 83 个构建文件逐字节比较、Kustomize 渲染和镜像锁一致性检查均通过。

## 独立的既有缺口

服务注册列表的数据接口仍因测试环境 Kubernetes 观测清单为零条而返回 `TIANSHU_SERVICE_OBSERVATION_UNAVAILABLE`（503）。现有激活 Manifest 还缺少 13 个 `observation.*` 文案，页面可见其中两个原始 key。本次未新增观测绑定或注册这些额外文案元数据；详情已保留在上述运行和浏览器证据中。

HTTP 访问日志不记录 query 和响应内容，因此日志用于核实路径与状态；中英文实际显示由浏览器核实。最初问题 URL 的版本 `2` 是历史版本，本次验收使用当前快照绑定的版本 `3`。
