# 候选资产与退场

本目录用于活跃维护窗的参数模板、未生效拓扑与兼容入口；未被 Argo CD 监听，不能据此声称已经上线。可复用实现统一放在 [tools/](../tools/README.md)。

当前保留 `pve-test/tenant-ingress-phase4b-fix/`、`tenant-ingress-phase4b15/`、`tenant-ingress-phase4b/`、`tenant-entry-web/`、`tenant-entry-backend/`。后四者仍为 4B-Fix / B2 的依赖、基线或历史命令入口，本步不按“旧 phase”直接删除。渲染器 wrapper 也属于兼容契约。

窗口关闭后，由 owner 确认验收、回退和证据已封存，检查代码/文档调用链；再将需长期保留的候选及说明归档到 `docs/history/<日期>-<窗口>/`，或删除已无调用方的临时资产。移动前修复引用，保留 wrapper 直到调用方完成迁移；未跟踪资产须单独确认。
