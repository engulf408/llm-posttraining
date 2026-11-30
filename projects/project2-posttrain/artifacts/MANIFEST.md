# 服务器/本地产物清单（project2-posttrain/artifacts/MANIFEST.md）

> 用途：记录**未入库**的服务器产物与**已入库的等价证据**，保证"公开仓库小、审计证据全、原始件可追溯"。
> 路径说明：下文未写全路径的 `artifacts/…`、`results/aggregated/…` 均相对项目根 `projects/project2-posttrain/`。
> 目录约定：`artifacts/server/` = 服务器回传原始件（**gitignored，不入库**）；`artifacts/local/` = 本地小结果（入库）；`results/aggregated/` = 入库的聚合证据。
> 更新：2026-11-30（整改阶段 2）。服务器 IP/账号/密钥路径均已从当前文件脱敏；历史 commit 不改写。

## 1. 服务器回传（`artifacts/server/`，不入库，约 50.5MB）

| 子目录 | 文件 | 大小 | 说明 |
|---|---|---:|---|
| `server/a1/` | `eval_a1_C.json`、`eval_a1_C.preds.jsonl` | 517KB / 504KB | P0/P1 阶段 A1 在 C 组（selection dev）的评测原始输出 |
| `server/a1/a1_lora_r16/` | `adapter_model.safetensors` | 40.4MB | A1 LoRA 适配器（后续 0.6B DPO/GRPO 冷启动起点） |
| | `adapter_config.json`、`tokenizer.json`(11.4MB)、`tokenizer_config.json`、`chat_template.jinja`、`README.md`、`train_record.json` | — | 适配器配套文件 |
| `server/a100/` | `a100_p4_grpo_17b_gsm8k.json` | 1,389,705B | **A100 1.7B GRPO 的 GSM8K 评测原始 json**（已入库副本见 §2） |
| | `a100_p4_grpo_17b_math500.json` | 612,397B | **A100 1.7B GRPO 的 MATH-500 评测原始 json**（已入库副本见 §2） |
| | `train_record.json` | 274B | A100 GRPO 训练记录（steps/seconds/reward/peak） |
| | `A100_EVAL_DONE` | 0B | 运行完成 marker |
| `server/d1/` | （空） | — | 1.7B SFT 的服务器产物未回传（checkpoint 仅服务器；结果汇总在 `results/aggregated/`） |
| `server/final/` | `summary.json` | 29,222B | P1–P5 聚合 summary（入库副本 = `results/aggregated/final_summary.json`） |
| | `P1_P5_summary.md` | 6,923B | P1–P5 聚合表（入库副本 = `results/aggregated/P1_P5_summary.md`） |
| | `ALL_4090_EXPERIMENTS_DONE` | 319B | 4090 全部实验完成 marker |

> 这些文件是 Compshare 实例关闭前回传到本地的原始件；**不提交 git**（`.gitignore` 已覆盖 `projects/*/artifacts/server/`）。实例已关停，原始 `/workspace` 目录不再可访问。

## 2. 入库的等价证据（`results/aggregated/`，✅ 提交）

| 文件 | 对应原始件 | 说明 |
|---|---|---|
| `results/aggregated/FINAL_ALL_RESULTS.json` | 人工从 summary + A100 eval 汇总 | 全部主表数字（机读），报告结论的直接来源 |
| `results/aggregated/final_summary.json` | `artifacts/server/final/summary.json`（逐字节相同） | P1–P5 聚合 summary 入库副本 |
| `results/aggregated/P1_P5_summary.md` | `artifacts/server/final/P1_P5_summary.md`（逐字节相同） | P1–P5 聚合表入库副本 |
| `results/aggregated/tuning_plan.json` | 本地 `results/tuning_plan.json` | 调参网格/预算计划 |
| `results/aggregated/a100/a100_grpo_17b_train_record.json` | `artifacts/server/a100/train_record.json` | A100 GRPO 训练记录 |
| `results/aggregated/a100/a100_grpo_17b_gsm8k.json` | `artifacts/server/a100/a100_p4_grpo_17b_gsm8k.json` | A100 GRPO GSM8K 评测（入库副本，键 JSON） |
| `results/aggregated/a100/a100_grpo_17b_math500.json` | `artifacts/server/a100/a100_p4_grpo_17b_math500.json` | A100 GRPO MATH-500 评测（入库副本，键 JSON） |

> 入库选择依据（Lead 决策）：**原始 preds/大 JSON 不全量入库**（体积 + benchmark 输出许可/复现边界）；只保留 aggregated metrics + A100 关键 JSON + P1_P5_summary + manifest（本文件）。
> **实际保留范围（2026-11-30 核实）**：`artifacts/server/` 只含 §1 列出的回传件（A1 C-dev 评测 + adapter、A100 关键 eval、final summary/marker）；0.6B 其余 65+ 条 P5 eval/ppl 原始文件**未回传**（Compshare 实例已关停）。其数字已进 `results/aggregated/P1_P5_summary.md` 与 `final_summary.json`；`FINAL_ALL_RESULTS.json` 是主表精选汇总（非全量）。

## 3. 本地小结果（`artifacts/local/`，✅ 提交）

| 文件 | 来源 | 说明 |
|---|---|---|
| `artifacts/local/local_debug_a1_train_record.json` | 本地 5070 12G 1-step SFT 调试（原 `outputs/local_debug_a1/train_record.json`） | 证明本地调试链路可用（非实验结果） |

> 本地大件（完整 tokenizer 副本等）留在 `outputs/`（gitignored），不提交。

## 4. 复现/追溯路径

1. 报告数字 → `results/aggregated/FINAL_ALL_RESULTS.json` / `P1_P5_summary.md`；
2. 需要原始 eval 口径 → 本文件 §1 的 `artifacts/server/` 本地文件（不随仓库分发）；
3. 需要重跑 → 按 `../README.md` §4 + `../reports/INDEX.md` 的复现说明（需 GPU；当前不计划）；
4. 任何新增服务器产物：先回传到 `artifacts/server/`（gitignored），再把**等价轻量证据**加入 `results/aggregated/`，并更新本 MANIFEST。
