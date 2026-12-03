# platform-deploy 第一步目录治理（2026-12-03）

本次仅本地目录与工具整理，没有远程 Git、Argo CD、数据库或线上集群操作；没有暂存或提交。原有用户修改的 4B-Fix Plan 保持重构前字节。完整[初始脚本清单](scripts.md)与[目录/二进制/未跟踪资产盘点](inventory.md)供审阅。

## 文件迁移与收敛

以下路径除 infra-sre 项外均相对 `platform-deploy/`。`phaseN/` 简写指 `evidence/pve-test/2026-12-02-tenant-ingress-phaseN/`。

| 原文件 | 新实现 / 位置 | 原路径处理 |
| --- | --- | --- |
| `PLAN-PVE-TEST.md` | `docs/history/pve-test-bootstrap/PLAN-PVE-TEST.md` | 移动；同目录互链保持可用 |
| `PROMPTS-PVE-TEST.md` | `docs/history/pve-test-bootstrap/PROMPTS-PVE-TEST.md` | 移动；历史绝对文档路径同步更新 |
| `EVIDENCE-PVE-TEST.md` | `docs/history/pve-test-bootstrap/EVIDENCE-PVE-TEST.md` | 移动；指向 evidence 的相对链接改为 `../../../evidence/` |
| `evidence/pve-test/2026-12-01-database-recovery/expand-osd-180-to-210.sh` | 工作区 `infra-sre/pveprod/ops/expand-osd-180-to-210.sh` | 原样迁移，原目录新增 README 指路，底座 ops 新增来源说明 |
| `candidates/pve-test/tenant-entry-web/render.py` | `tools/tenant_ingress/static.py`，统一 CLI profile `entry-web` | 保留薄 wrapper |
| `candidates/pve-test/tenant-ingress-phase4b/render.py` | `tools/tenant_ingress/phase4b.py`，统一 CLI profile `phase4b` | 保留薄 wrapper |
| `candidates/pve-test/tenant-ingress-phase4b15/render.py` | `tools/tenant_ingress/phase4b15.py`，统一 CLI profile `phase4b15` | 保留薄 wrapper |
| 4B / B1.5 的 `test_render.py` | `tools/tests/test_render_tenant_ingress_phase4b.py` / `test_render_tenant_ingress_phase4b15.py` | 保留测试 facade，支持 Fix 的 `runpy` 依赖 |
| `phase3/verify-delivery.py`、`phase4a/verify-delivery.py` | `tools/verify_delivery.py --phase phase3\|phase4a` | 保留两处薄 wrapper；各证据 README 指向 tools |
| `phase1/collect-dist.py`、`phase2/collect-dist.py` | `tools/collect_dist.py --phase 1\|2` | Phase 2 完整副本移除；未跟踪 Phase 1 保留 |
| `phase1/read-sdk-nexus.py`、`phase2/read-sdk-nexus.py` | `tools/nexus_sdk.py --phase 1\|2` | 同上 |
| `phase1/update-formal-dependencies.py`、`phase2/update-formal-dependencies.py` | `tools/update_formal_dependencies.py --phase 1\|2` | 同上 |
| `phase1/verify-dist-browser.mjs`、`phase2/verify-browser-dist.mjs` | `tools/verify_frontend.mjs --phase 1\|2` | 同上；保留阶段特有矩阵 |
| `phase1/verify-candidate-nginx.py` | `tools/verify_candidate_nginx.py` | 原文件未跟踪，保留待审 |
| `phase1/verify-candidates.py` | `tools/verify_candidates.py` | 同上 |
| `phase1/verify-sdk-frames.mjs` | `tools/verify_sdk_frames.mjs` | 同上；仍为 Phase 1 0.1.10 专用验收 |
| `phase2/verify-routes.py` | `tools/verify_routes.py` | 完整副本移除，README / 交付工具使用新 CLI |
| `phase2/verify-preservation.py` | `tools/verify_preservation.py` | 同上 |
| `phase2/verify-contract.cjs` | `tools/verify_contract.mjs` | 额外收敛的契约检查；原完整副本移除 |

统一渲染 CLI 为 `tools/render_tenant_ingress.py`；`tools/tenant_ingress/common.py` 抽取不可变镜像校验、固定 overlay 本地渲染与输入目录。Gateway 校验/补丁实现位于 `phase4b.py`，由 B1.5 复用。静态、并行后端与 stable promotion 的拓扑/profile 差异保留。新的静态 renderer 测试、前端 profile 测试与交付测试集中于 `tools/tests/`。

Phase 1 / 2 的 Nexus、依赖更新器主要差异是版本与 commit，合并到 `_frontend_profiles.py`。dist collector 保留 Phase 1 的浏览器 lock hash / 默认 icon 严格检查，Phase 2 保留日志尾空白规范化和 issuer 字段。浏览器共享 OAuth、路径、API 与跨应用事务检查，Phase 1 的受认证布局/SDK lock/issuer 阻塞矩阵仍只在该 profile 运行。没有把 SDK 0.1.10 双 iframe 专项误当作 Phase 2 全量验收。

交付检查共享 protected file SHA、四前端 HEAD/status、Phase 1 dist 验证。Phase 3 的 untracked 模式为 `all`，Phase 4A 为 `normal`，后者另核对冻结契约与原 Maven Starter SHA。新 CLI 的默认输出为新建临时目录；旧 wrapper 保留阶段、原证据落点和冻结契约重放默认值。只重放契约不能声称 preservation 通过。

OSD 源文件 SHA-256 为 `ba6e9c075c86957b4e5ed2e7e6fbf063670a5ab628fe758fdb6f4cc9e7518aad`，迁入后完全一致。与现有 `12-observability/storage/expand-osd-guest.sh` 的 diff 只有 4 个磁盘/LV 起止容量和 2 个 PV 空闲容量断言，从 120→180 GiB 场景改为 180→210 GiB。旧路径只出现在 Phase 3 历史 baseline 的 `git status` 文本中，未发现执行调用方，JSON 不改。

## 文档与证据边界

新增 `docs/runbooks/`、`docs/specs/` 索引和 `docs/README.md`；现有 operations / egon/spec / egon/plans 路径保留，避免扰动当前维护窗。Phase 0 routes.md 指向 bootstrap PROMPTS 的相对链接、infra-sre 观测 README 中的 EVIDENCE 路径同步更新。

仓库 README、tools README、candidates / promotions README 定义维护职责和退场条件。候选仍有 Fix / B2 依赖，promotions 仅有 B2，均不盲删。`.gitignore` 防护未来 raw/archive 与常见二进制证据，当前四个未跟踪 Phase 1 tarball 显式例外，已有跟踪截图不受影响。

历史证据 209 份 JSON 保持字节不变；Phase 1 的 7 个未跟踪脚本、所有二进制和另外的未跟踪证据保持原位。历史 baseline 中的脚本/README 哈希不改写，重构后严格历史 preservation 检查报告漂移属预期；需历史 checkout 和对应原制品才能完整重放。

## 验收记录

6 个 Kustomize 输出已重新导出到 `/tmp/pd-baseline/after/` 并逐一 `diff -u`，全部 **0 diff**：

| 渲染路径 | 结果 |
| --- | --- |
| `.` | 0 diff |
| `overlays/pve-test/argocd` | 0 diff |
| `overlays/pve-test/shared` | 0 diff |
| `overlays/pve-test/wave-a` | 0 diff |
| `overlays/pve-test/wave-b` | 0 diff |
| `overlays/pve-test/wave-c` | 0 diff |

统一单测命令：

```sh
UV_CACHE_DIR=/tmp/stellar-phase0-uv-cache PYTHONDONTWRITEBYTECODE=1 \
  uv run --no-project --offline --with pyyaml==6.0.4 --with jsonschema==4.26.0 \
  python -m unittest discover -s tools/tests -p 'test_*.py' -v
```

**21/21 通过**：渲染 12、前端 5、交付 4。另执行原路径 4B 测试 **5/5**、B1.5 测试 **5/5**（wrapper 重复运行的 10 项不作为新增独立测试计数）。初始 Fix 测试 **4/4**，随后现场并发增加测试；最终固定快照的 **7/7** 项分别在原始核心和重构后核心通过。使用初始合成参数的重构前/后 42 个输出文件名、内容和模式一致，覆盖静态/4B/B1.5/Fix。

最终 Fix 测试快照 SHA-256 为 `330493f2232c1e3bce2bd719d63cbd4996afbe5437762df0a9b2433de94ce092`，仅复制到临时树对照，未编辑活跃源文件。现场中间测试版本曾按名称误取同名 PDB、按嵌套结构读取已展开的 Spring 属性；两种错误均在原核心和重构核心同现，现场后续已修正。最后的预览测试只对合成输入构造请求并判定结果，不执行预览 main 或发送请求。完整临时对照记录为 `/tmp/pd-fix-concurrent-notes.md`。

交付新工具与原入口以 `/tmp` 为输出完成契约回放：29 项 Schema/语义检查、12 HTTPRoute、204 路由匹配通过，新旧 JSON 除路由生成时间外一致。13 个公开工具 `--help`、全部 Python 编译/JS `node --check`、迁入脚本 `bash -n` 通过。

21 份本次改动/新建文档（含 infra-sre 的两份）的 **112 个相对文件目标，0 断链**。最后全仓库扫描 411 个目标，仅有盘点记录的 5 处旧断链，本次改动没有新增断链；现场并发新增文档的暂缺引用随后也已补齐。检查不访问远端、不验证锚点。`git diff --check` 通过；已检查工作区状态、diff stat，索引无暂存变更。

初始 149 个保护文件、209 份历史证据 JSON 的 SHA-256 均未变。初始 76 个未跟踪文件中 73 个原样原位，1 个是经核查后原样迁回 infra-sre 的 OSD 脚本；另外 2 个 Fix `render.py` / `test_render.py` 在本次工作期间被现场并发更新，本次重构未编辑它们。Fix 的参数模板初始哈希仍一致。

同期观察到的新文件包括下列路径，同样不属于本次重构产出，已保留：

- `candidates/pve-test/tenant-ingress-phase4b-fix/OwnerScopeCommand.java`
- `candidates/pve-test/tenant-ingress-phase4b-fix/preview.py`
- `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/reused-images.json`（15,056 字节）
- 同目录 `owner-grant-plan.md`、`b2-confirmation.md`

中间扫描时并发新增 Fix 文档引用的 `owner-command.template.json` 和 `b2-runbook.md` 尚未出现；现场随后已生成，最后扫描这两处链接均有效。由于现场仍在推进，全仓计数只代表扫描时点。保护目录结论为“全部初始成员一致，另有现场新增”，不能称为整个目录成员集合完全不变。额外的初始未跟踪候选也存在现场并发更新，未覆盖或回滚。

验证范围仅本地离线渲染、单元测试、源码/文件哈希、帮助与语法、相对文件目标检查，不替代线上运行验收。没有访问 Nexus、更新真实前端工作区依赖、启动浏览器/Nginx，也没有远程 Git 或集群操作。

## 保留原位的活跃资产

- `promotions/pve-test/tenant-ingress-phase4b2/`
- `docs/operations/tenant-ingress-phase4b-fix-proposal.md`
- `docs/egon/plans/2026-12-03-01-15-tenant-ingress-phase4b-fix.md`（含用户重构前已有修改）
- `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/`
- `evidence/pve-test/2026-12-03-tenant-ingress-phase4b15/`
- `evidence/pve-test/2026-12-03-tenant-ingress-phase4b2/`
- 额外保护初始未跟踪 `candidates/pve-test/tenant-ingress-phase4b-fix/`

根 `kustomization.yaml`、全部 `base/` 和 5 个指定 overlays 同样按初始内容校验。临时原始基线与哈希清单位于 `/tmp/pd-baseline/`，没有写进证据目录。

## 待人工确认

`environments/staging/` 仍有流程引用，不删除；二进制建议外置后独立读回，未跟踪 Phase 1 脚本和证据待 owner 审阅后再决定去留。[盘点](inventory.md)列出逐目录/逐文件清单、引用证据和注释掉的候选命令。没有运行任何清理命令。
