# 第一步目录治理盘点（2026-12-03）

盘点时间为重构开始前；仅统计工作区文件逻辑字节，不包含 Git 历史。未执行任何在线校验、归档上传或清理。

## 证据目录体积

| 原目录 | 文件数 | 未跟踪文件数 | 字节 | MiB |
| --- | ---: | ---: | ---: | ---: |
| `evidence/2026-11-29-portal-profile-sso` | 16 | 0 | 1,076,874 | 1.027 |
| `evidence/pve-test/2026-11-28-step6` | 9 | 0 | 223,964 | 0.214 |
| `evidence/pve-test/2026-11-29-jianshen-catalog-v6` | 1 | 0 | 5,384 | 0.005 |
| `evidence/pve-test/2026-11-30-page-loading` | 22 | 0 | 261,676 | 0.250 |
| `evidence/pve-test/2026-11-30-tianshu-i18n` | 11 | 0 | 45,686 | 0.044 |
| `evidence/pve-test/2026-12-01-database-recovery` | 4 | 4 | 18,953 | 0.018 |
| `evidence/pve-test/2026-12-01-idle-requests` | 39 | 0 | 339,345 | 0.324 |
| `evidence/pve-test/2026-12-02-shoubing-retention-release` | 2 | 2 | 12,715 | 0.012 |
| `evidence/pve-test/2026-12-02-tenant-ingress-phase1` | 66 | 66 | 3,075,554 | 2.933 |
| `evidence/pve-test/2026-12-02-tenant-ingress-phase2` | 57 | 0 | 2,672,119 | 2.548 |
| `evidence/pve-test/2026-12-02-tenant-ingress-phase3` | 11 | 0 | 259,912 | 0.248 |
| `evidence/pve-test/2026-12-02-tenant-ingress-phase4a` | 14 | 0 | 918,733 | 0.876 |
| `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix` | 1 | 1 | 11,674 | 0.011 |
| `evidence/pve-test/2026-12-03-tenant-ingress-phase4b1` | 25 | 0 | 741,034 | 0.707 |
| `evidence/pve-test/2026-12-03-tenant-ingress-phase4b15` | 29 | 0 | 308,594 | 0.294 |
| `evidence/pve-test/2026-12-03-tenant-ingress-phase4b2` | 16 | 0 | 86,657 | 0.083 |

合计 323 文件，10,058,874 字节。迁移后脚本体积会下降；上表作为迁移前清单保留。

## 二进制文件（全部保留）

二进制后缀扫描：png/jpg/jpeg/gif/webp/ico/tgz/gz/zip/tar/pdf/woff/woff2/mp4/mp3；8 个文件，共 2,903,141 字节（约 2.77 MiB），其中 4 个已跟踪截图、4 个未跟踪包。当前体积有限，主要目的是防止后续增长。

| 文件 | 字节 | Git 状态 | SHA-256 |
| --- | ---: | --- | --- |
| `evidence/2026-11-29-portal-profile-sso/logout-login-toast.png` | 734,996 | 已跟踪 | `2796231c3bda3ce204398fb89a3ce7e3c38141be63147c3a1b286d8758fdd75a` |
| `evidence/2026-11-29-portal-profile-sso/profile-before-upload.png` | 73,934 | 已跟踪 | `cd9d603359e5344fdf38aa32590e78c4caf0e379949eb8c4574a006cb616afa8` |
| `evidence/2026-11-29-portal-profile-sso/profile-with-ceph-avatar.png` | 80,704 | 已跟踪 | `41b4628e954246e3960068d88f1036e55591b98ba3f97cf1ae5f68b6b0214b65` |
| `evidence/2026-11-29-portal-profile-sso/resumed-with-tabs.png` | 98,520 | 已跟踪 | `e3b8d932f8d23e69ddf0182733b77187022bca1051a076c0e0f10804e0ec14e1` |
| `evidence/pve-test/2026-12-02-tenant-ingress-phase1/nexus-packages/npm-public-stellar-enclosure-tianquan-jianshen-react-sdk-0.1.4.tgz` | 31,334 | 未跟踪 | `d21b9da12555c214ce433e61866cc6c862177518997c4a28071e7eaeba6b532b` |
| `evidence/pve-test/2026-12-02-tenant-ingress-phase1/nexus-packages/npm-public-stellar-enclosure-web-shared-0.1.10.tgz` | 926,173 | 未跟踪 | `ab47d3d6555c60c3a6d915d687815f9752da32cb51185dff6b2169f21745f45d` |
| `evidence/pve-test/2026-12-02-tenant-ingress-phase1/packages/stellar-enclosure-stellar-enclosure-tianquan-jianshen-react-sdk-0.1.4.tgz` | 31,319 | 未跟踪 | `0fc887dcadfe8d4fedbd7c0a4d8d640846483dba988e63cdeb865a27d6fe01ca` |
| `evidence/pve-test/2026-12-02-tenant-ingress-phase1/packages/stellar-enclosure-stellar-enclosure-web-shared-0.1.10.tgz` | 926,161 | 未跟踪 | `1e2f1691cbc8442f569effec2b91a10fc53bec6d11557fdbf7903b9186272d28` |

## 未跟踪资产与处理

初始 `git status --porcelain --untracked-files=all` 共 76 个未跟踪文件，分布如下。原有唯一已修改的跟踪文件是 4B-Fix Plan，本次保持其初始字节，不覆盖用户修改。

| 路径 | 初始文件数 | 本次处理 |
| --- | ---: | --- |
| `candidates/pve-test/tenant-ingress-phase4b-fix/` | 3 | 原样保留，等待 owner 确认 |
| `evidence/pve-test/2026-12-01-database-recovery/` | 4 | 仅将已完成 diff/调用方核查的扩盘脚本原样迁回 infra-sre；3 份 JSON 保留 |
| `evidence/pve-test/2026-12-02-shoubing-retention-release/` | 2 | 原样保留，等待 owner 确认 |
| `evidence/pve-test/2026-12-02-tenant-ingress-phase1/` | 66 | 原样保留，等待 owner 确认 |
| `evidence/pve-test/2026-12-03-tenant-ingress-phase4b-fix/` | 1 | 原样保留，等待 owner 确认 |

Phase 1 的 7 个脚本属于未跟踪现场，工具已提供统一入口，但本步保留旧副本；需要用户确认资产归属、封存方式和旧命令退场后再删除。4B-Fix 候选与证据属于活跃维护窗，不列为可清理对象。

## staging 引用结论

`environments/staging/` 有 5 个跟踪文件：`id-pools.json`、`kustomization.yaml`、`network-inventory.json`、`release-set.lock.json`、`workload-bindings.json`。release lock 明确 `status=unregistered`，其 kustomization 引用的 `platform.yaml` / `workloads.yaml` 当前不存在，只应作为旧 private render 输入。

仍有明确文档引用：

- `docs/operations/workload-rollout.md:3,9`：旧 staging 输入与 release lock。
- `docs/operations/staging-runbook.md:9,52,87,124`：旧 Cilium values、证据和命令。
- 工作区 `docs/egon/plan/2026-11-18-09-27-cilium-cloud-native-migration.md`：历史创建与依赖关系。

当前根 kustomization 和 `overlays/pve-test/argocd/stellar-test.yaml` 没有引用 staging；Argo Application source path 仍指向 shared / wave-a / wave-b / wave-c。但“没有生效拓扑引用”不足以证明“没有流程依赖”，本步保留整个目录。需要 owner 先决定旧 staging 流程退役，再修订 runbook/历史引用，最后归档或删除。

## 链接检查边界

重构前全仓库 Markdown 相对文件链接扫描已存在 5 处缺失目标，本步未修改这些文档：

| 文档 | 初始行 | 缺失目标 |
| --- | ---: | --- |
| `docs/decisions/service-address-guard-evidence.md` | 12 | `../../experiments/service-address-guard/README.md` |
| `docs/evidence/README.md` | 39 | `../../scripts/evidence/acceptance_contract.py` |
| `docs/migration/cutover-runbook.md` | 43 | `../../scripts/checks/check_cutover_gate.py` |
| `docs/operations/staging-runbook.md` | 66 | `../../experiments/service-address-guard/README.md` |
| `docs/operations/staging-runbook.md` | 80 | `../../scripts/evidence/original_destination.py` |

上述旧工具/实验目录当前未发现，不能凭本次文档搬迁恢复其可执行性。改动文档应无新增断链；检查仅验证相对文件/目录目标存在，不访问远端、不证明命令可执行或现场就绪。

## 外置归档建议与人工确认命令

推荐使用现有受控对象存储或内部制品库，按 `platform-deploy/evidence/<环境>/<日期>/<窗口>/` 存放原始截图、SDK tarball 和构建 dist；Git 仅留脱敏验收摘要、对象 URI、版本号、字节数和 SHA-256 清单。历史 JSON 与已有哈希不改写；以新的 `archive-manifest.json` 补充映射。先上传新副本，独立读回校验，确认留存/访问权限和维护窗依赖，再清理本地旧副本。Git LFS 也需要服务与留存策略，本步不引入，不重写 Git 历史。

以下只是人工审核后可用的候选命令，**本次没有执行**。从 `platform-deploy` 仓根运行，所有 `$ARCHIVE_ROOT` 路径先由 owner 设置并核实：

```sh
# staging：仅在旧流程确认退役、相对链接修订并审核后归档
# mkdir -p docs/history/retired-staging
# git mv environments/staging docs/history/retired-staging/inputs

# 已跟踪截图：外部读回和哈希匹配后才取消 Git 跟踪；本地文件可保留
# git rm --cached -- evidence/2026-11-29-portal-profile-sso/*.png

# 未跟踪 Phase 1 tarball：先逐个复制到已核准的外置位置并比对
# cp -p evidence/pve-test/2026-12-02-tenant-ingress-phase1/packages/*.tgz "$ARCHIVE_ROOT/phase1/packages/"
# cp -p evidence/pve-test/2026-12-02-tenant-ingress-phase1/nexus-packages/*.tgz "$ARCHIVE_ROOT/phase1/nexus-packages/"
# shasum -a 256 "$ARCHIVE_ROOT"/phase1/{packages,nexus-packages}/*.tgz
# 仅当与上表全部匹配并经 owner 确认后，按明确文件名 rm；不要 git clean -fd

# 其他未跟踪目录：先审阅，决定纳入 Git 的脱敏摘要与外置原始材料
# git status --short --untracked-files=all -- evidence/pve-test/2026-12-02-shoubing-retention-release/
# git status --short --untracked-files=all -- evidence/pve-test/2026-12-02-tenant-ingress-phase1/
```

4B-Fix/B2 活跃候选、promotions 和证据排除在清理建议之外。Phase 1 历史脚本被 README 和 `artifact-hashes.json` 明确引用，只有在原始字节外置封存、工具替代和调用方迁移通过审核后才按逐文件列表删除；不建议对任何未跟踪目录直接 `rm -rf`。

验收期间另观察到 Fix 现场新增 `reused-images.json`（15,056 字节）、`owner-grant-plan.md`、`b2-confirmation.md`，候选新增 `preview.py`、`OwnerScopeCommand.java`，并发更新 `render.py` / `test_render.py`。它们不属于本次重构产出，均保留；上表记录初始盘点，不对新增材料作运行验收背书。详细边界见[变更报告](changes.md)。
