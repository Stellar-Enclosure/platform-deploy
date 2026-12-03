# Phase 4B-1.5 用户批准的拓扑修订

| Field | Value |
| --- | --- |
| Status | Accepted |
| Revision | 用户本轮 stable 复用与第十镜像决策，2026-12-02 America/Puerto_Rico |

本修订落实用户本轮明确决策：五后端复用升级后的stable，取消五组独立并行backend Deployment；新增四静态应用与一个独立publisher。冻结Host、Route、三头、旧SERVICE兼容、18128网关来源与18129私有TLS/认证/来源边界、权威回执和租约协议保持。原4A独立backend候选为历史基线，1.5之后按本修订推广。

入口Service通过原app/release=stable及新增入口标记选择已升级Pod；原stable selector/旧Service/Route保持。稳定生命周期探针继续验证旧健康，18129首次fresh不能阻塞旧业务；所有新Pod仍须逐实例ACK/lease和真实Gateway探测才能发布新入口。

现有Argo source不在本阶段改变。B2仅由原App owner把同名App推进到已封存的无历史迁移hooks路径，独立Namespace/Secret/CNP/RBAC/VAP/Service/authority和publisher按维护顺序管理。阶段1.5只有只读环境、源码/制品和server dry-run；备份、写库、DDL、正式资源与DNS动作仍待B2单独签收。

未知peer不以合成值填成实测。BOOTSTRAP_DENY的18128空trusted CIDR为真实fail-closed配置，源观察只记录socket/worker/状态，不记录URL、查询、Header或身份。18129保持专用publisher最小来源；旧probe不依赖18129。B2按真实Gateway请求与同Pod socket证据配对后冻结CIDR与身份策略，未完成不放新用户流量。

新旧FULL manifest不能在单一active catalog pointer上假定同时有效。B2签收范围包括暂停受影响业务/dispatch、保留旧工单/外部检查点、受控bootstrap注册/资格/完整producer选择、协调版本切换与旧入口复验。不得伪造pipeline、grant、READY或恢复回执换取绿色状态。
