# RL data manifests

由 `scripts/build_manifests.py` 生成；相对路径 + full sha256 + seed + generator + git commit。

- `RL_SPLIT_MANIFEST.json`：A/B/C/D/D1/D2/K12/E 的 rows/sha/交集
- `D1_D2_manifest.json`：D1/D2 选择/阈值分离
- `K12_manifest.json`：K12 校准（A6 已见，业务表排除 A6）
- `E_business_manifest.json`：E-GSM8K 固定 500 题业务子集
- `B_band_manifest.json`：当前为本地 smoke（32 行）；正式 gate 运行会由 `run_rl_gate.sh` 重写为 server B_band（≥300，sha/rows/limit/seed/model/adapter/commit）
