PVE dev 门户改造交付记录

入口：https://portal.test.stellar.k8s.internal.egon.top/ 。个人资料：`/profile`。
本项目的 PVE dev 使用现有 `pve-test` overlay。本次运行配置提交为 `170cba5978073ad3d4883773d0cc2ba1c0846588`，共享 Web SDK 为 `0.1.6`。

- 统一退出：菜单只有一个“退出登录”。原生退出 POST 返回 204，直接进入租户登录表单并短暂显示“已退出登录”。退出前八个资源均返回 200；退出后同一批尚未过期的令牌全部返回 401。见 `browser-logout-proof.json` 和 `logout-login-toast.png`。
- 个人资料与头像：真实页面上传 201、资料保存 200、私有文件读回 200，刷新后头像正常显示；原图、元数据和 Ceph S3 对象 SHA-256 一致。文件由瑶光管理，位于私有 `business-files` 桶，记录所属用户与租户。见 `browser-result.json`、`storage-proof.json`、`profile-with-ceph-avatar.png`。
- 门户内访问：六个第一方应用使用同一用户身份，无需手工授权。浏览器实际暂停 283 秒，八个已签名令牌全部过期后自动恢复，首个资料保存请求 200，未保存输入、七个页签和六个原有业务实例保留。见 `browser-renewal-proof.json`、`resumed-with-tabs.png`。

浏览器测试完成后已还原受控账号的原资料，并退出登录。临时发布身份、凭据、Job 与输入 Secret 均已清理；长期头像存储凭据继续由 Kubernetes Secret 引用。部署、权限发布、镜像摘要和原业务授权数据完整性见 `deployment-result.json`。`deployment-result-c35.json` 是较早部署的历史快照。

仍有一项运行观察未解决：并发核查期间，权限快照查询出现慢请求及偶发 503。剑身内部快照成功请求观测到平均 3.292 秒、最大 9.4 秒，部分调用方总预算为 5 秒；随后逐项访问八个资源均成功。未发现数据库锁等待、节点资源耗尽或持续队列堆积。该内部耗时与负载的关系尚未细分，本轮未改剑身 Java 镜像或调大超时。相关脱敏记录为 `runtime-*-diagnostic.json`、`runtime-http-metrics.json`，不将其表述为已修复或环境完全无错误。

头像表迁移 `20261129_001` 已执行，回退镜像时需保留兼容该迁移的版本；本次未执行数据库回退或删除已上传原图。
