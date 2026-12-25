# 数据库恢复历史证据

底座扩盘脚本已原样迁至 [`infra-sre/pveprod/ops/expand-osd-180-to-210.sh`](../../../../infra-sre/pveprod/ops/expand-osd-180-to-210.sh)，由底座目录维护。迁移前 SHA-256：`ba6e9c075c86957b4e5ed2e7e6fbf063670a5ab628fe758fdb6f4cc9e7518aad`。

旧位置仅在 Phase 3 `baseline.json` 的历史 `git status` 文本中出现，没有发现执行调用方；该历史 JSON 保持不变。`http-smoke.json`、`recovery.json`、`runtime.json` 保持原位。本次未执行扩盘脚本。
