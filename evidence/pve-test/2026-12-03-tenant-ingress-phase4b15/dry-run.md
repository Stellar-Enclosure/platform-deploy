# B1.5 Server Dry-Run 预检

使用guard后的真实目标API、显式kubeconfig/context与 `--dry-run=server`，不创建Namespace或任何持久对象。预检输入含真实10镜像、真实JAR摘要、真实17HPA计数与空peer拒绝态；当时tenant/维护回执是有标记的结构夹具，仅用于模板/API形状，不代表获批业务身份或备份完成。新的真实主体**建议**保护参数已单独生成并标记待批，仍不可直接发布。

| 检查 | 实际结果 | 证明边界 |
| --- | --- | --- |
| 已有Deployment更新 | 11/11接受 | 包含5stable、Tian3system+停止canary、瑶光worker、AuthAssets |
| 已有HPA更新 | 17/17接受 | min=max维护冻结，fresh RV；6次初始状态更新竞态取新RV后重试成功 |
| 新建对象 | 42/48接受 | 6个拒绝均因stellar-tenant-entry-test尚不存在；没有意外拒绝 |
| VAP CEL及Binding | 包含在接受的对象内 | API接受表达式/对象形状；尚未安装并执行实际admission正反例 |
| Gateway JSON Patch CAS | 正确快照接受；坏UID、坏RV均拒绝 | 仅dry-run，不改变7旧listener |
| 原A/B/C Argo source path CAS | 3/3接受 | 只验证API结构，不证明尚未发布路径或controller实际同步 |
| 全量前后比较 | 25 Deployment、17HPA、25Service、8Route、4App的UID/spec完全一致；Gateway完整JSON一致 | 48新对象仍全部不存在，专用Namespace/TLS Secret仍不存在 |

新candidate提交04a4560之后，4a85b7把Tian/剑身Deployment声明数从旧源2/2明确为4/3。使用已记录live spec和同一投影函数离线证明实际两个更新spec与通过dry-run的请求完全相同；其它14渲染文件字节不变，没有重新发环境请求。完整机器摘要、前后hash和保护回执索引见 [dry-run.json](dry-run.json)。

`60-desired-tenants.yaml`不是Kubernetes对象，不向API提交。Gateway fragment也不作整体apply，仅JSONPatch CAS。新Namespace的dry-run不会使随后的namespaced对象看见它；因此六项依赖预检必须在B2获批创建该Namespace后，**正式部署之前**重新server dry-run。B2所有输入/Secret/SAN/身份回执齐全后还须重跑权限、admission、证书引用及实际controller验收，不能将本表当T01–T09完成。
