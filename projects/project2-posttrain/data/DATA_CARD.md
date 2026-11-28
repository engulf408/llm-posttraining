# DATA_CARD — 项目 2.0 P0（2026-11-28）

> 状态：**P0 功能验证版；正式实验数据未齐**。
> 重要：`OT3`/`DeepMath`/`GSM-Symbolic`/`LiveMathBench` 因 HF 网络/限流未落盘；当前 A/B/G/H 使用 **GSM8K functional fallback**，**只能用于 P0 管线验证，不能用于 P1 主实验**。正式 P1 前必须重新下载并重建 A–H。

## 1. 数据来源与状态

| 数据 | repo id | license | revision | 状态 |
|---|---|---|---|---|
| GSM8K | `openai/gsm8k`（main） | MIT | `740312add88f781978c0658806c59bc2815b9866`（HF cache） | ✅ 已缓存/可用 |
| MATH-500 | `HuggingFaceH4/MATH-500` | MIT（P0 以卡片复核） | `6e4ed1a2a79af7d8630a6b768ec859cb5af4d3be`（HF cache） | ✅ 已缓存/可用 |
| OpenThoughts3-1.2M | `open-thoughts/OpenThoughts3-1.2M` | Apache-2.0 | P0 待 pin | ⛔ 网络/限流未下载（P0 blocker） |
| DeepMath-103K | `zwhe99/DeepMath-103K` | MIT | P0 待 pin | ⛔ 未下载（P0 blocker） |
| GSM-Symbolic | `apple/GSM-Symbolic` | CC-BY-NC-ND-4.0 | P0 待 pin | ⛔ 未下载（P0 blocker） |
| LiveMathBench | `opencompass/LiveMathBench` | Apache-2.0 | P0 待 pin | ⛔ 未下载（P0 blocker） |
| PPL 语料 | `wikimedia/wikipedia`（zh） | CC-BY-SA | P0 待 pin | ⛔ 未下载（F 组为空） |

## 2. 原始文件 hash（P0 本地实际文件）

| 文件 | 行数 | bytes | sha256 |
|---|---|---|---|
| `gsm8k_train.jsonl` | 7473 | 4,798,330 | `db4c451a81d79ddb61db9affd034b7c3bf38852c133b8f3e8150676d8b26d8db` |
| `gsm8k_test.jsonl` | 1319 | 857,674 | `61e3149837e5a093642baf455e5aa1576f19fecaeb23cdcb0e452840dc62b1ae` |
| `math500_test.jsonl` | 500 | 460,450 | `cf97f219c3cf6df8a5df81d126741532fd3be66c9b9062ddac77b1b5b62313df` |

## 3. 切分（A–H）

`scripts/build_splits.py`，seed=42，题级 hash = sha256(规范化题干+gold/answer)；A–H 两两交集=0（脚本断言通过）。

| 组 | 行数 | 当前来源（fallback） | 设计目标来源 |
|---|---|---|---|
| A | 3000 | GSM8K train fallback | OT3 math 10–15k |
| B | 773 | GSM8K train fallback | DeepMath 1k（+N1 候选池） |
| C | 300 | GSM8K train held-out | selection dev 300 |
| D | 300 | GSM8K train held-out | RLHF dev 300 |
| E | 1819 | GSM8K test + MATH-500 | GSM8K/MATH-500/GSM-Symbolic/LiveMathBench |
| F | 0 | 未下载 | 公开中文语料 2000 段 |
| G | 200 | GSM8K train fallback | OT3 tuning 200 |
| H | 150 | GSM8K train fallback | DeepMath tuning 150 |

- **G 不进训练；H 不进训练/N1/评测**；E 只用于最终评测。
- 当前 fallback 下 A/B/G/H 同源，**不能用于正式实验**；正式重建必须用 `scripts/download_data.py --only all` 成功后再跑 `build_splits.py`。

## 4. A6/A6′ token 预算

| 项 | 值 |
|---|---|
| A6 | GSM8K fallback 2000 条，**361,369 tokens**（Qwen3 tokenizer） |
| A6′ | **BLOCKED**：缺 OT3，无法做同 token 子采样 |
| 要求 | 正式 P1 时 A6/A6′ 差 ≤1%，P0 已写脚本接口 |

## 5. 过滤/统计

- GSM8K：保留 `####` 可抽 gold 的行；无 invalid。
- MATH-500：保留 `problem/solution/answer`。
- 长度/难度/格式统计：见 `data/processed/split_report.json`；P0 fallback 统计不作为正式结论。
- 13-gram 污染检查：P0 脚本待补（`scripts/check_contamination.py`，P0 后段）。

## 6. 已知 blocker（必须在 P1 前关闭）

1. OT3/DeepMath 未下载（HF 直连超时；mirror 出现 429 限流/DLL 错误）→ A/B/G/H 仍是 fallback；
2. A6′ 未生成；
3. F/PPL 为空；
4. GSM-Symbolic/LiveMathBench 未下载；
5. revision/license 需 P0 成功下载后 pin 到实际 commit；
6. 13-gram 污染检查与最终 DATA_CARD 需在正式数据上重跑。
