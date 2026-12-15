# platform-deploy 可复用工具

新脚本与单元测试统一放在 `tools/` / `tools/tests/`，禁止再把新实现直接写进 `evidence/`。候选与历史目录可保留有调用方的极薄兼容入口；历史证据不保存新的工具副本。所有公开工具提供 `--help`，Python 使用 snake_case 文件名。

以下命令从 `platform-deploy` 仓根运行。工具的部分功能会修改本地输出、更新其他前端工作区，或只读访问 Nexus；这些功能列在表中。本次治理只运行帮助、语法、单测和离线渲染/契约检查，未调用 Nexus、更新真实前端依赖或启动浏览器/Nginx。

| 工具 | 输入与用途 | 输出 / 副作用 | 调用方式 |
| --- | --- | --- | --- |
| `render_tenant_ingress.py` | `entry-web` 的镜像 JSON；`phase4b` / `phase4b15` 的受保护参数及可选 Gateway 基线 | 新候选 YAML / 受保护输出目录；只调用本地 Kustomize | `python3 tools/render_tenant_ingress.py <profile> --help` |
| `verify_delivery.py` | `--phase phase3\|phase4a`、历史 baseline；`--check all\|preservation\|contracts` 选择检查项 | JSON 回执，默认新临时目录；`--output-dir` 指定落点 | `python3 tools/verify_delivery.py --phase phase3 --check contracts --output-dir /tmp/pd-delivery` |
| `collect_dist.py` | `--phase 1\|2 --workdir <隔离构建根>`，browser 回执、正式锁与四应用 dist；`--evidence-dir` 可指定新的证据目录 | 复制已校验 dist 到前端 `.generated/tenant-ingress-phaseN/dist`，所选目录写回执/构建摘要；默认仍为历史阶段目录，不构建 | `python3 tools/collect_dist.py --help` |
| `nexus_sdk.py` | `--phase 1\|2 <SDK完整commit>`；认证读取既有 owner-only `~/.cnpl-secrets/nexus-reader.password` | 只读 HTTPS 核对 hosted/public 元数据、tarball 和完整性；stdout JSON，验证后的包保存到 `--save-dir` 或阶段专用 `/tmp/stellar-tenant-phaseN-nexus-<SHA前缀>` | `python3 tools/nexus_sdk.py --help` |
| `update_formal_dependencies.py` | phase、已验证 Nexus 回执和 SDK toolchain lock；可指定 `--workspace` | 先验证四应用，再改其 package/lock/toolchain；没有发布、下载或 Git 操作 | `python3 tools/update_formal_dependencies.py --help` |
| `verify_frontend.mjs` | phase、四应用 dist map、既有 Playwright 与 Chrome；兼容 `STELLAR_PHASE<N>_*` 环境变量 | 本地 Chromium OAuth/API 夹具，stdout JSON 或 `--output FILE`；Phase 1/2 验收矩阵独立保留 | `node tools/verify_frontend.mjs --help` |
| `verify_sdk_frames.mjs` | `--checkout <已安装正式SDK的隔离消费者>`、Playwright/Chrome | 本地 Vite/Chromium 同源双 iframe 夹具，stdout JSON 或 `--output FILE`，退出清理临时目录 | `node tools/verify_sdk_frames.mjs --help` |
| `verify_candidates.py` | 可指定 platform-deploy、Phase 1 baseline、`--output` | 离线候选名称/selector/镜像与旧 overlay 检查，JSON 回执 | `python3 tools/verify_candidates.py --help` |
| `verify_candidate_nginx.py` | 候选 Nginx ConfigMap 模板，可用 `--template` 指定 | 本机 Nginx 临时端口/假资产检查，stdout JSON；退出停止进程 | `python3 tools/verify_candidate_nginx.py --help` |
| `verify_routes.py` | `--workspace`、固定 CRD schemas 与 Phase 0 模板、`--output` | 离线路由匹配/CRD 形状检查，JSON 回执；不调用 API Server | `python3 tools/verify_routes.py --output /tmp/pd-routes.json` |
| `verify_preservation.py` | Phase 2 baseline、Phase 1 dist/证据、`--workspace`、`--output` | 严格历史哈希与 HEAD 检查，JSON 回执 | `python3 tools/verify_preservation.py --help` |
| `verify_contract.mjs` | 工作区中的冻结契约与反例，`--workspace`、`--output` | 本地 Schema/语义验证 JSON；复用现有 Ajv | `node tools/verify_contract.mjs --help` |
| `check_links.py` | 一个或多个 Markdown 文件/目录 | 检查相对文件/目录目标存在性；stdout 报告，断链时非零退出；不访问远端、不检查锚点 | `python3 tools/check_links.py README.md docs/runbooks docs/specs` |

`tenant_ingress/` 是共享渲染实现，`_frontend_profiles.py` 统一维护两阶段 SDK 版本与目录，不作为独立 CLI。Phase 2 的固定 CRD `schemas/` 保持原位，既有 runbook 与测试仍引用它。

## 兼容性与历史重放

`candidates/pve-test/tenant-entry-web/render.py`、4B / B1.5 的 `render.py` 和 `test_render.py` 保留为薄 wrapper。4B-Fix 通过 `runpy` 取得的 `CORE`、`WORKSPACE`、`TEST_CORE` 等接口继续可用；本次重构未编辑 Fix 的候选文件，工作期间现场另有并发变更，见[变更报告](../docs/history/platform-deploy-step1/changes.md)。wrapper 与统一 CLI 具有相同参数、默认资源路径和输出语义。

Phase 3 / 4A 的 `verify-delivery.py` 保留薄 wrapper，以兼容旧调用；新的日常入口为 `tools/verify_delivery.py`。Phase 1 的 7 个未跟踪历史脚本保留原样，待 owner 审核后退场。Phase 2 的调用已迁入统一工具，旧实现移除；见[完整文件映射](../docs/history/platform-deploy-step1/changes.md)。

历史 baseline JSON 包含旧脚本、README、候选的字节哈希。它们不因本次迁移而改写。在重构后的工作区运行历史 `preservation` 可能正确地报告漂移，不能把该结果当作拓扑变更或放宽哈希。`--frozen-contracts` 仅从已记录的**本地 Git revision**读取原 Phase 2 验证代码来重放旧契约检查，不替代当前树的保护检查，也不自动补齐缺失源码或制品。保留的交付 wrapper 默认采用该历史契约重放并保留旧输出目录行为；重放时应显式指定 `/tmp` 输出。

## 本地离线验证

入口历史测试使用本地 Git 提交 `db1b38b59aabbdb44b8c4e78b130d6a8ead70f2a`。该版本包含 Phase 4B-1.5 用例采用的副本数，保留了天权合并前的授柄、鉴身服务与旧命名空间。测试只从该提交提取 `shared` 和三个 `wave-*` 目录，在临时目录内运行当前渲染器与兼容入口。浅克隆需提前包含该提交，缺失时测试会失败并提示。测试不会联网拉取历史，日常渲染命令仍读取当前工作树。

`make check-kustomize` 独立检查当前 6 个入口。历史重放通过只能证明旧场景的渲染约束成立，当前集群发布仍需核对部署差异并验收实际路由。

使用既有缓存中的依赖，不增加项目依赖或下载：

```sh
UV_CACHE_DIR=/tmp/stellar-phase0-uv-cache uv run --no-project --offline \
  --with pyyaml==6.0.4 --with jsonschema==4.26.0 \
  python -m unittest discover -s tools/tests -p 'test_*.py'

UV_CACHE_DIR=/tmp/stellar-phase0-uv-cache uv run --no-project --offline \
  --with pyyaml==6.0.4 --with jsonschema==4.26.0 \
  python candidates/pve-test/tenant-ingress-phase4b/test_render.py
UV_CACHE_DIR=/tmp/stellar-phase0-uv-cache uv run --no-project --offline \
  --with pyyaml==6.0.4 --with jsonschema==4.26.0 \
  python candidates/pve-test/tenant-ingress-phase4b15/test_render.py
UV_CACHE_DIR=/tmp/stellar-phase0-uv-cache uv run --no-project --offline \
  --with pyyaml==6.0.4 --with jsonschema==4.26.0 \
  python candidates/pve-test/tenant-ingress-phase4b-fix/test_render.py
```

Python 测试覆盖正确与拒绝路径、参数 profile 差异、wrapper / Fix 导入兼容和本地交付检查。JavaScript 工具需要现有 Node 环境；浏览器验收还依赖既有安装与原始构建输入，本次不重新执行。离线 Schema/Kustomize/单测通过不等于集群、网络或业务维护窗验收。
