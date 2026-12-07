# results/raw/ —— 服务器原始结果（不入库）

> 本目录**只保留本说明**，不存放文件。服务器原始评测输出（`eval_*.json`、`.preds.jsonl`、PPL 原始文件、judge 缓存等）**不随公开仓库分发**。

## 为什么不全量回传

1. **仓库体积**：65+ 个 eval/preds 文件（其中 preds 单文件到 MB 级），公开仓库不宜携带；
2. **许可/边界**：benchmark 输出（GSM8K/MATH-500/GSM-Symbolic/LiveMathBench 的题目与模型输出）受各自数据集许可约束，不适合随仓库再分发；
3. **可审计性已由聚合层保证**：`../aggregated/` 的 `FINAL_ALL_RESULTS.json`、`P1_P5_summary.md`、`final_summary.json` 覆盖所有主表数字，重算脚本与报告在 `../../reports/`。

## 原始件在哪里

| 内容 | 位置 | 状态 |
|---|---|---|
| 服务器回传原始件（A1 adapter/评测、A100 关键 eval、final summary） | `../../artifacts/server/`（gitignored） | 本地保留，不入库 |
| 服务器端原始目录 | Compshare 实例 `/workspace/results`、`/workspace/outputs`（实例已关停） | 已停止，属外部保存 |
| 入库的聚合证据 | `../aggregated/` | ✅ |

## 如何复核报告数字

1. 打开 `../aggregated/FINAL_ALL_RESULTS.json`（主表精选汇总；0.6B 全量数字见 `../aggregated/final_summary.json`）或 `../aggregated/P1_P5_summary.md`（表格）；
2. 对照 `../../reports/FINAL_RESULTS_20261130.md` 的结论/边界；
3. 需要原始口径/复算方法时，见 `../../reports/P0_verifier.md`（verifier）与 `../../reports/evidence/BUGS_AND_LESSONS.md`（评测坑与修法）。
4. 若确实需要 raw preds：从 `../../artifacts/MANIFEST.md` 追溯来源，或在服务器上按 `README.md`/`reports/INDEX.md` 的复现路径重跑（需 GPU，当前不计划）。
