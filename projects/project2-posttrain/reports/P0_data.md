# P0 数据报告 — 项目 2.0（2026-11-28）

> 状态：**P0 数据管线完成**；A–H + A6/A6′ 已用真实公开数据生成，测试通过。
> 唯一未闭合项：LiveMathBench En 200（gated，403）——已记录，不伪造，E 暂为 2319 题。
> 配套：`data/DATA_CARD.md`、`data/processed/splits_manifest.json`、`data/processed/token_budget.json`。

## 1. 结论摘要

| 项 | 结果 |
|---|---|
| SFT 主池 A | **10,900** 行（OT3 math；9,219 题；同题≤2 条） |
| RLHF 池 B | **5,000**（DeepMath） |
| selection dev C | **300**（DeepMath held-out） |
| RLHF dev D | **300**（DeepMath 200 + MATH-train 100） |
| test E | **2,319**（GSM8K 1319 + MATH-500 500 + GSM-Symbolic 500；LiveMathBench 缺 200） |
| PPL F | **2,000** 段（Wikipedia-zh） |
| SFT tuning G | **200** 题（OT3，整题留出） |
| RLHF tuning H | **150**（DeepMath，整题留出） |
| A6 | **7,473** 行 / **910,177** response tokens |
| A6′ | **1,599** 行 / **910,541** response tokens |
| A6 vs A6′ | **+0.0400%**（≤1%） |
| A–H hash 交集 | row-hash 28 对全 0；question-key 28 对全 0 |
| 13-gram（E vs A/B/G/A6/A6′） | 最高 **0.474%**（A full），无原题泄漏迹象 |
| 测试 | `pytest tests/test_splits.py -q` → **13 passed in 1.90s** |
| 数据规模 | raw parquet 缓存 **1.15 GB**；processed **66.1 MB**（均 gitignored） |

**没有使用 GSM8K fallback 伪造 A/B/G/H**。当前 A/B/C/D/F/G/H/A6/A6′ 全部为设计来源的真实数据；E 少 LiveMathBench 200。

> 目录里的 `data/processed/contamination_report.json`、`data/processed/split_report.json` 是 **17:07 早期 fallback 版遗留**（Lead/另一路生成），数字已过期，不作为 P0 结论。P0 权威报告以本文件、`hash_intersection.json`、`contamination_13gram.json`、`splits_manifest.json`、`token_budget.json` 为准。

## 2. 环境与网络

- Python：`E:\anaconda\envs\qwen\python.exe`，**Python 3.11.18**（Anaconda，Windows 10 26200）。
- 已装：`datasets 2.16.1`、`transformers 4.51.3`、`torch 2.11.0+cu128`（本任务只用 CPU；未跑 GPU 训练/评测）。
- 模型 tokenizer：`D:\models\Qwen3-0.6B-Base\tokenizer.json`；用 `tokenizers.Tokenizer.from_file` 直接加载，和 `AutoTokenizer(..., add_special_tokens=False)` 逐条计数一致。
- 网络：
  - `https://huggingface.co` 直连**超时**；
  - `https://hf-mirror.com` 可用（API + 文件下载）；
  - HF API 偶发 **429**，但不影响文件 resolve；最终 manifest 中所有可访问 repo 的 `revision_live == revision_pin`。
- 已知环境问题：Windows 上 `torch` 的 `c10.dll` 偶发 **WinError 1114**（DLL 初始化失败）。本管线因此：
  - 下载用 `huggingface_hub.hf_hub_download` + `pyarrow.parquet` / `jsonl` 直读，**不走 `datasets` streaming**（streaming 会 import `torch.utils.data`）；
  - token 计数用 `tokenizers`，不 import torch；
  - 失败不是数据 blocker，已用替代路径完成。

## 3. 下载/过滤/标准化结果（`data/raw/download_manifest.json`）

| 数据源 | 状态 | raw rows | 输出 rows | 耗时 | 输出文件 / sha256（前 12 位） |
|---|---|---|---:|---:|---|
| GSM8K（train+test） | ok | 8,792 | 7,473 A6 + 1,319 E | 1.1s | `A6_gsm8k.jsonl` e7f58bd0805d / `test_gsm8k.jsonl` 9a10ddaf10ef |
| MATH-500 | ok | 500 | 500 | <0.1s | `test_math500.jsonl` 991a2ed310df |
| GSM-Symbolic main | ok | 5,000 | 500（seed42） | <0.1s | `test_gsmsymbolic.jsonl` b82d103f8522 |
| LiveMathBench En | **failed（403 gated）** | 0 | 0 | 7.9s | — |
| DeepMath-103K（shard 0/1） | ok | 20,606 | 20,606 | 0.9s | `rlhf_deepmath.jsonl` d7d143ab67be |
| MATH train（7 科） | ok | 7,500 | 7,496 | 0.4s | `rlhf_math.jsonl` 69e8c651625b |
| OpenThoughts3 math（shard 25/26/27） | ok | 30,000 math | **11,366** | 86.6s | `sft_ot3_math.jsonl` 4a4994a0f381 |
| Wikipedia-zh 20231101 | ok | 2,882 篇 | 2,000 段 | 20.9s | `ppl_wikipedia_zh.jsonl` 108e50931151 |

> 耗时为“P0 最终一次运行、parquet 已缓存”的实测；首次下载 raw parquet 约 **6–8 min**（OT3 3×219MB、DeepMath 2×212MB，mirror 约 1.5–3 MB/s；第三个 OT3 shard 用直连 HTTP 重试成功）。

### 3.1 OT3 math 过滤细节（最重要）

- OT3 按 domain 排序：shard 0–24 code、25–109 math、110–119 science；P0 使用 **25/26/27**。
- `domain == "math"` 共 **30,000** 行；从 `conversations` 取 human/gpt。
- 答案只接受 **平衡花括号的 `\boxed{...}`** 或 **`####`**；抽不到即丢弃：
  - 可抽答案 **11,373**；
  - 无答案 **18,627（62.1%）**——OT3 math 的长 CoT 中大量样本被截断或未给最终答案；
- prompt > 800 token 再丢 **7**；最终 **11,366** 行。
- 全量 response 极长（抽样 200）：**mean 13,629 / p50 14,472 / p90 16,724 / max 16,769** token。
- 按 SFT `max_len=1024` 预处理：
  - 优先 `</think>` 之后、长度 ≥1000 字符的总结段；否则取全文尾部；
  - 从段落/句子边界开始，清理半截 LaTeX/列表符号；
  - 保留 ≤850 response token，追加 `\n#### answer`；
  - 处理后 **mean 563 / p50 531 / p90 833 / max 849**。
- 这是 **P0 的显式口径**：A/G/A6′ 的 response 是“答案附近尾段/总结段 + #### answer”，不是原始 13k token 全量 CoT；RQ1b 解释时必须写“OT3 截断配方”。

### 3.2 其他源

- **DeepMath**：shard 0/1；`final_answer` 清洗后非空即保留；20,606/20,606；题级重复 9 条去掉。
- **MATH train**：`EleutherAI/hendrycks_math` 七科；answer 为空时从 solution 的 boxed 抽；7,500→7,496（4 条不可用）。
- **GSM8K**：train 7,473（全部 `####` 可抽）→ A6；test 1,319 → E。A6 使用原始 GSM8K 解答（含 `<<...>>` 标注，与项目 1 同配方）。
- **GSM-Symbolic**：main 5,000 行；`random.Random(42).sample(5000, 500)`；可复现。
- **Wikipedia-zh**：HTTP range 读 587MB parquet 的前几个 row group；2,882 篇文章；每篇 ≤3 段；候选 6,000；seed42 洗牌取 2,000 段；text mean 278.7 token。

## 4. A–H 题级切分

### 4.1 规则

- 题面规范化：NFKC、统一空白/换行、去 `\left/\right`、去常见 LaTeX 间距命令、lowercase。
- 两级 key：
  - `row_hash = sha256(normalize(question) + "\n####\n" + normalize(answer))`；
  - `question_key = sha256(normalize(question))`（不含答案）。
- **先按题分组，再在组内选题**；G/H 以“题”为单位整题留出；E 的题从所有训练/调参池剔除。
- OT3 同题最多保留 2 条 response（9,419 题 / 11,366 行）；G 200 题整题移出 A；A 最终 10,900 行 / 9,219 题。
- RLHF：先预留 A/G/A6/E 的题，再从 DeepMath/MATH 切 C/D/H/B。**P0 首次运行发现 A&D=3 同题**（OT3 math 与 MATH train 有重叠），已通过“先占住 A 题”修复；最终 hash 与题目级交集均为 0。

### 4.2 行数/来源

见 `data/DATA_CARD.md` §4；processed 主文件为 `A.jsonl`…`H.jsonl`，并写设计全名别名 `MATH-*.jsonl`、`TUNE-G/H.jsonl`。

### 4.3 hash 交集

`data/processed/hash_intersection.json`：

- row-hash：A–H 28 对全 **0**；额外 E/G/H/B/A vs A6/A6′ 全 **0**。
- question-key：A–H 28 对全 **0**；额外对全 **0**。
- 因此不仅“题干+答案”互斥，“同题不同答案”也不会跨组。

### 4.4 13-gram（word 13-gram，项目 1 口径）

`data/processed/contamination_13gram.json`；E=2,319：

| ref | 题干重叠 | 题干+答案重叠 |
|---|---:|---:|
| A | 8 行 / 0.345% | 11 行 / 0.474% |
| B | 1 / 0.043% | 1 / 0.043% |
| G | 0 / 0.000% | 0 / 0.000% |
| A6 | 3 / 0.129% | 3 / 0.129% |
| A6′ | 1 / 0.043% | 2 / 0.086% |

结论：最高 0.474%，低于项目 1 的 2% 警告线；共享的是通用数学句式，不是同题。E 与所有训练组题级 hash=0。

## 5. A6 / A6′ token 预算

`data/processed/token_budget.json`；Qwen3 tokenizer，response-only：

| 项 | 行数 | response tokens / epoch | 2 epoch |
|---|---:|---:|---:|
| A6（GSM8K 自然 token） | 7,473 | **910,177** | 1,820,354 |
| A6′（OT3 子采样，每题 1 条） | 1,599 | **910,541** | 1,821,082 |
| 差 | — | **+364（+0.0400%）** | +728 |

- A6′ 方法：A 池（每题 1 条）seed42 洗牌，取 response token 累计最接近 A6 的前缀。
- A1（A 组 10,900 行，response mean 563.9）2 epoch ≈ **12.29M** token，在设计 12–27M 内。
- A6 2 epoch 1.82M，比设计“约 2M”低约 9%；已在 DATA_CARD 标注，报告不能写“2M 整”。

## 6. 验证

```powershell
cd projects/project2-posttrain
E:\anaconda\envs\qwen\python.exe -m pytest tests\test_splits.py -q
# 13 passed in 1.90s
```

覆盖：

1. A–H row-hash 28 对两两=0；
2. A–H question-key 28 对两两=0（同题不同答案也不跨组）；
3. G 不在 A/B/A6/A6′；H 不在 A/B/C/D/E/A6/A6′；E 不在 A/B/G/H/A6/A6′；
4. A6/A6′ token 差 ≤1%（并用 tokenizer 复核记录值）；
5. 行数与 manifest 一致；schema/prompt 模板正确；
6. E ≥2,319 且 ≤2,519；F=2,000；13-gram 报告存在；
7. hash 规则单测（空白归一、答案/题干敏感）。

## 7. 耗时

| 阶段 | 实测 |
|---|---:|
| 首次 raw parquet 下载（OT3/DeepMath/小文件，mirror） | 约 6–8 min |
| 最终 `download_data.py --only all`（缓存命中） | 约 **2 min**（各源合计 118s + 调度） |
| `build_splits.py` | **12.9s** |
| `pytest tests/test_splits.py` | **1.9s** |
| 全流程 CPU | 单机，无 GPU |

## 8. 问题 / 失败 / fallback（显式）

| # | 问题 | 影响 | 处理 / 最小可执行 fallback |
|---|---|---|---|
| 1 | `opencompass/LiveMathBench` gated auto，下载 403 | E 少 En 200 | **不伪造**；E 先 2,319。Lead 申请 access 后 `--only livemathbench` 再重建 E |
| 2 | `HuggingFaceH4/MATH-500` 卡片无 license 字段 | license 待复核 | 按上游 MATH 记 MIT，DATA_CARD 标“待官方复核” |
| 3 | `hendrycks/competition_math` 在 mirror 403 | MATH train 不可用原 repo | 用同源 MIT 的 `EleutherAI/hendrycks_math`，7 科 parquet |
| 4 | `huggingface.co` 直连超时；mirror API 偶发 429 | 下载慢/API 元数据失败 | 全部走 `HF_ENDPOINT=https://hf-mirror.com`；pin 写死；API 失败则回退 pin |
| 5 | Windows torch `c10.dll` WinError 1114 | `datasets` streaming 不可靠 | 直读 parquet/jsonl；tokenizer 用 `tokenizers`；不跑 GPU |
| 6 | OT3 长 CoT 远超 max_len | 必须截断 | 明确“尾段/总结段 + ####”；DATA_CARD 记录；不声称全量 CoT |
| 7 | OT3 math 与 MATH train 少量同题（A&D=3） | A–H 互斥失败 | 先预留 A/G/A6 的题，再从 RLHF 池剔除；重建后交集=0 |
| 8 | A 只有 10,900 行（设计下沿） | 样本量在下沿 | 仍满足 10–15k；需要更多可加 OT3 shard 28/29 后重建 |
| 9 | A6 2 epoch 1.82M < 约 2M | 数据对照 token 略低 | A6 是自然 token；A6′ 已 ±1% 对齐；报告如实写 |

> 本轮 HF 实际可访问，**没有启用 GSM8K/项目 1 的 functional fallback**；脚本仍保留“本地 raw 存在则复用”的路径。若未来 HF 全不可达，最小验证方案是：仅用本地 GSM8K cache（train 7473/test 1319）跑通 `--only gsm8k` → `build_splits` 的 schema/hash/token 断言，并在报告中标记 A/B/F 为 blocker；不得把 fallback 当正式实验数据。

## 9. P0 审计点 / 交付

- [x] `scripts/download_data.py`：HF 下载/过滤/标准化；失败显式写 manifest；不伪造。
- [x] `scripts/build_splits.py`：A–H 题级互斥 + 13-gram + A6/A6′ token 预算。
- [x] `scripts/measure_token_budget.py`：可复用 Qwen token 统计（`tokenizers`，无 torch 依赖）。
- [x] `data/DATA_CARD.md`：repo/license/revision pin、raw sha256、行数、长度、seed、A–H 交集、G/H 排除、token 预算、blocker。
- [x] `tests/test_splits.py`：13 passed。
- [x] `reports/P0_data.md`：本文件。
- [x] 未改 `docs/design/current/`、`src/`、`configs/`；未 git commit。
- [ ] LiveMathBench En 200（等 Lead 的 HF access）。

## 10. 下一步（给 Lead）

1. **LiveMathBench**：在 HF 页面申请 `opencompass/LiveMathBench` access；拿到 token 后：
   ```powershell
   $env:HF_TOKEN="hf_..."
   python scripts\download_data.py --only livemathbench
   python scripts\build_splits.py
   python -m pytest tests\test_splits.py -q
   ```
   E 应变为 2,519，DATA_CARD 的 E 行与 13-gram 同步更新。
2. 若需要 A 更接近 15k：加 OT3 shard 28/29（`--ot3-shards 25,26,27,28,29`），重建；Token 预算脚本会自动重算。
3. 训练前冻结本 DATA_CARD 的 revision/sha；P1 报告只引用 `data/processed/*.jsonl`，不再改切分。
