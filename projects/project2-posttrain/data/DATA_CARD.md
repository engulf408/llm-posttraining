# DATA_CARD — 项目 2.0 P0 数据管线

> 状态：**P0 完成（2026-11-28）**。全部数据已真实下载/过滤/切分；LiveMathBench En 200 通过官方 ModelScope 镜像补齐；无 fallback、无伪造行。
> 生成链路：`scripts/download_data.py` → `scripts/build_splits.py`；seed=42；所有产物可由下方命令复现。
> 设计依据：`docs/design/current/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.3.md` §2/§3，
> `docs/design/current/项目2.0_PlanB3c_逻辑驱动_100h_v2.md` §3.1，`项目2.0_PlanB3c_调参协议_v4.md` §2.2。

---

## 1. 数据来源、license、revision pin

所有 revision 均通过 `https://hf-mirror.com` 的 HF API 复核：`revision_live == revision_pin`（2026-11-28）。

| 角色      | repo_id                            | 用途                     | license                                          | revision pin（HF commit）                            | 状态                                                        |
| ------- | ---------------------------------- | ---------------------- | ------------------------------------------------ | -------------------------------------------------- | --------------------------------------------------------- |
| SFT 主池  | `open-thoughts/OpenThoughts3-1.2M` | OT3 math 子集 → A/G/A6′  | Apache-2.0                                       | `61bcf9d4eb38b30295efc2021227a63cc5bb34c8`         | ✅ 3 个 math shard                                          |
| RLHF 主池 | `zwhe99/DeepMath-103K`             | B/C/D/H                | MIT                                              | `5cf055d1fe3d7a2eb19719ac020211469736ae44`         | ✅ 2 个 shard                                               |
| RLHF 兜底 | `EleutherAI/hendrycks_math`        | D 的 100 题 + B 不足时兜底    | MIT                                              | `21a5633873b6a120296cce3e2df9d5550074f4a3`         | ✅ 7 科 MATH train                                          |
| SFT 对照  | `openai/gsm8k`（main）               | A6；GSM8K test → E      | MIT                                              | `740312add88f781978c0658806c59bc2815b9866`         | ✅ train 7473 / test 1319                                  |
| 主评测     | `HuggingFaceH4/MATH-500`           | E                      | 数据集卡未标 license；上游 MATH 为 MIT（P0 待补官方 LICENSE 复核） | `6e4ed1a2a79af7d8630a6b768ec859cb5af4d3be`         | ✅ 500                                                     |
| 主评测     | `apple/GSM-Symbolic`               | E（main 500 子集，seed 42） | CC-BY-NC-ND-4.0（仅评测）                             | `93b5b3758d9d9841ffe81d6cd2ae2b030685b078`         | ✅ 5000→500                                                |
| 主评测     | `opencompass/LiveMathBench`        | E（En 200）              | CC-BY-4.0（仅评测；ModelScope 官方镜像）                   | `ea05b95ab431f3ef3900ce86f864451cf5bcd699`（HF pin） | ✅ 200（202412 En 140 + 202505/all_en 100，去重后 seed42 取 200） |
| PPL     | `wikimedia/wikipedia`（20231101.zh） | F                      | CC-BY-SA-3.0（以数据集卡为准）                            | `b04c8d1ceb2f5cd4588862100d08de323dccfbaa`         | ✅ 2000 段                                                  |

补充说明：

- 设计文档写的 `hendrycks/competition_math` 在 mirror 上返回 **403 Access disabled**；改用同源、可访问、MIT 的 `EleutherAI/hendrycks_math`（MATH train 七个学科），已在 DATA_CARD 和报告中记录，不改变 MATH train 的语义。
- `MATH-500` 的 HF 卡片没有 `license:` 字段；P0 不臆造 license，按上游 `hendrycks/competition_math` 的 MIT 记录为“待官方复核”。
- `LiveMathBench` HF repo 为 `gated=auto`（403）；P0 使用**官方 ModelScope 镜像** `opencompass/LiveMathBench`（license CC-BY-4.0，仅评测），取 202412 英文 5 文件（140）+ 202505/all_en（100），去重后 seed42 抽样 200；E=2519。来源记录见 `data/raw/livemathbench_source.json`。

## 2. 统一 schema 与 prompt 模板

prompt 一律使用项目 1 的模板（`projects/sft-peft-lab/src/utils.py`）：

```text
问题：{question}
请逐步推理，并在最后一行以 #### 给出最终答案。
答案：
```

标准化 JSONL：

| 类型 | 字段 |
|---|---|
| SFT（A/G/A6/A6′） | `{id, source, prompt, response, answer, group}` |
| RLHF/prompt（B/C/D/E/H） | `{id, source, prompt, answer, group}` |
| PPL（F） | `{id, source, text, group}` |

- `response` 统一以 `\n#### {answer}` 结尾；`prompt` 已包含模板。
- `group`：raw 阶段为角色（sft/rlhf/test/ppl），processed 阶段为 A–H/A6/A6P。
- `answer` 是 gold；SFT 的 answer 只来自 OT3 boxed/`####` 或 GSM8K `####`，不做猜测。

## 3. 过滤规则与原始行数

### 3.1 OpenThoughts3 math（SFT）

- OT3 按 domain 排序：shard **0–24 = code，25–109 = math，110–119 = science**；P0 使用 **shard 25/26/27**。
- 只保留 `domain == "math"`；从 `conversations` 取 human 题干 + 最后一条 gpt 回答。
- **答案只从 `\boxed{...}`（平衡花括号）或 `#### ...` 抽取**；抽不到即丢弃（不猜）。
- 原始 math 行 **30,000**；可抽答案 **11,373**；提示词 > 800 token 丢弃 **7**；最终 **11,366** 行。
- 全量 OT3 math 回答极长：抽样 200 条，full response token **mean 13,629 / p50 14,472 / p90 16,724 / max 16,769**。
- 按 SFT `max_len=1024` 预处理器：取答案附近的尾段（优先 `</think>` 后的总结段；否则全文尾部），去半截 LaTeX/列表符号，保留 ≤850 response token，再追加 `#### answer`。处理后 response **mean 563 / p50 531 / p90 833 / max 849**。
- 因此 A/G/A6′ 的 response 是**截断/摘要后的 CoT**，不是 13k token 全量 CoT；这是 P0 明确记录的口径限制（不是静默截断）。

### 3.2 DeepMath-103K（RLHF）

- shard 0/1；保留 `question` 非空、`final_answer` 清洗后非空且 ≤200 字符。
- 原始 **20,606**；有效 **20,606**；去重题 **9**。answer mean 3.45 token。
- gold 来自数据集 `final_answer`（设计 §2.4 的“数据集验证答案”优先级最高）。

### 3.3 MATH train（RLHF 兜底 / D 组 100 题）

- `EleutherAI/hendrycks_math` 七科 train parquet；answer 优先 `answer` 字段，空则从 `solution` 的 `\boxed` 抽。
- 原始 **7,500**；有效 **7,496**（4 条 answer 为空/不可清洗）。

### 3.4 GSM8K（A6 + E）

- train **7,473** 条全部进 A6（`####` gold 可抽）；test **1,319** 条进 E。
- A6 response 使用原始 GSM8K 解答（含 `<<...>>` 计算标注，与项目 1 `prepare_gsm8k.py` 同配方）；response **mean 121.8 / p50 111 / p90 195 / max 453**。

### 3.5 评测集

| benchmark | 原始 | 进入 E | 规则 |
|---|---:|---:|---|
| GSM8K test | 1319 | 1319 | `####` gold 可抽 |
| MATH-500 | 500 | 500 | `answer`；空则从 `solution` 的 boxed 抽 |
| GSM-Symbolic main | 5000 | 500 | `random.Random(42).sample(5000, 500)`，可复现 |
| LiveMathBench En | ModelScope 官方镜像 | 200 | 202412 En + 202505/all_en，去重 seed42 |
| **E 合计** | — | **2519** | 全部到位 |

### 3.6 Wikipedia-zh（PPL）

- 用 **HTTP range** 只读 `20231101.zh/train-00000-of-00006.parquet` 的前几个 row group，不下载 587MB 整片。
- 文章 2,882 篇；每篇最多取 3 段（段长 200–2000 字符、CJK 比例 ≥0.25、过滤表格/文件行）；候选 6,000 段；`random.Random(42)` 洗牌后取 **2,000** 段。
- text token mean 278.7 / p50 212 / p90 467 / max 1736；总 557,367 token。

## 4. A–H 切分（seed=42）

题级分组：先按**规范化题干**去重/分组，再在组内选题；`row_hash = sha256(normalize(question) + "\n####\n" + normalize(answer))`，`question_key = sha256(normalize(question))`。两者都断言两两=0。

| 组 | 行数 | 来源（P0 实际） | 唯一题数 | 备注 |
|---|---:|---|---:|---|
| A | **10,900** | OT3 math | 9,219 | 题级去重；同题最多 2 条；剔除 G 题 + E 题 |
| B | **5,000** | DeepMath | 5,000 | 3–5k 目标取上界；C/D/H/A 题已先排除 |
| C | **300** | DeepMath held-out | 300 | selection dev；与 B/D/H/A 题级互斥 |
| D | **300** | DeepMath 200 + MATH-train 100 | 300 | RLHF dev；与 B/C/H/A 互斥 |
| E | **2,519** | GSM8K test + MATH-500 + GSM-Symbolic 500 + LiveMathBench En 200 | 2,519 | 只评测；绝不进训练 |
| F | **2,000** | Wikipedia-zh | 2,000 | PPL held-out |
| G | **200** | OT3 math | 200 | SFT tuning 200 **题**；不进任何训练 |
| H | **150** | DeepMath | 150 | RLHF tuning 150；不进训练/N1/评测 |
| A6 | **7,473** | GSM8K train | 7,473 | SFT 数据对照（自然 token） |
| A6′ | **1,599** | A 池子采样（每题 1 条） | 1,599 | response token 对齐 A6（±1%） |

处理细节（可复现）：

- OT3 可抽答案 11,373；题级去重后 9,419 题 / 11,366 行；留 G 200 题（整题移出 A）后 A 池 10,900 行（9,219 题）。
- **A 与 RLHF 池的题级保留**：OT3 math 与 MATH-train 有少量同题；P0 先占住 A/G/A6 的题，再从 DeepMath/MATH 剔除，避免出现最初的 `A&D=3`。这是 P0 发现并修复的真实问题。
- C = 300 DeepMath；D = 200 DeepMath + 100 MATH；H = 150 DeepMath；B = 5,000 DeepMath（MATH 未用于 B，因 DeepMath 充足；MATH 只作兜底）。
- 所有组都保持题级互斥，不只是 question+answer hash 互斥；`hash_intersection.json` 同时记录两者。

### 4.1 hash 交集报告

`data/processed/hash_intersection.json`：

- A–H **28 对**：`pairs` 全 0；`nonzero_pairs = {}`；
- A–H **题目级 28 对**：`question_pairs` 全 0；`question_nonzero_pairs = {}`；
- 额外断言（**E/G/H/B vs A6/A6′**）：`extra_pairs` / `question_extra_pairs` 全 0；`A6 vs A6′ = 0`（GSM8K vs OT3）。
- **A6′ 是 A 的子采样臂（设计内派生），不是独立数据组**：`A ∩ A6′ = 1599`，这是预期行为，不是泄漏；泄漏判定用 `E/G/H/B vs A6/A6′`。A–H 八组仍两两=0。
- 关键额外断言：`E vs A/B/G/H/A6/A6′ = 0`；`G vs A/B/A6/A6′ = 0`；`H vs A/B/C/D/E/A6/A6′ = 0`。

### 4.2 13-gram 污染检查（word 13-gram，项目 1 口径）

`data/processed/contamination_13gram.json`（E=2519 题；ref = A/B/G/A6/A6′）：

| ref | 题干重叠行 | 题干比例 | 题干+答案重叠行 | full 比例 |
|---|---:|---:|---:|---:|
| A（OT3） | 9 | 0.357% | 13 | 0.516% |
| B（DeepMath） | 1 | 0.040% | 1 | 0.040% |
| G（OT3 tune） | 0 | 0.000% | 0 | 0.000% |
| A6（GSM8K） | 3 | 0.119% | 3 | 0.119% |
| A6′（OT3） | 1 | 0.040% | 2 | 0.079% |

- 口径：`re.findall(r"[a-z0-9]+", text.lower())` 后取 13-gram 集合；题干与“题干+answer/response”两档。
- 结论：最高 0.516%（A full），远低于项目 1 的 2% 警告线；共享 n-gram 主要是通用数学句式，不是原题泄漏。E 与所有训练/调参组题级 hash 均为 0。

## 5. G/H 排除声明

- **G（TUNE-G，200 题）**：从 OT3 SFT 池按题留出；不进入 A/B/C/D/H/A6/A6′ 任何训练，只用于 SFT lr 选择（3 配置，G 上 greedy pass@1 + 格式错误率）。G 的题在 A 中整题移除。
- **H（TUNE-H，150 prompt）**：从 DeepMath 按题留出；不进入 A/B/C/D/E/A6/A6′，不进入 N1 候选池，不用于主表/评测；只用于 DPO/GRPO/PPO 的 lr 选择（H×k=2）。
- **E（MATH-TEST，2,519）**：只用于最终评测；不从 test 选点、不调参、不进训练。
- 代码断言在 `tests/test_splits.py`；`hash_intersection.json` 同时保存 row-hash 与 question-key 两级报告。

## 6. A6 / A6′ token 预算（Qwen3 tokenizer）

`data/processed/token_budget.json`；计数口径：**SFT response-only loss 的 response token**，2 epoch 乘 2；tokenizer 为 `D:\models\Qwen3-0.6B-Base\tokenizer.json`（`tokenizers.Tokenizer.from_file`，与 `AutoTokenizer(..., add_special_tokens=False)` 逐条一致）。

| 项 | 行数 | response tokens / epoch | 2 epoch 训练 token |
|---|---:|---:|---:|
| A6（GSM8K 自然 token） | 7,473 | **910,177** | **1,820,354** |
| A6′（OT3 子采样） | 1,599 | **910,541** | **1,821,082** |
| 差异 | — | **+364（+0.0400%）** | +728 |

- A6′ 方法：A 池（每题 1 条）按 seed 42 洗牌，取 response token 累计最接近 A6 的前缀（closest prefix），误差 **0.04% ≤ 1%**。
- A6 是“GSM8K 自然 token”，**不重复到 A1 的 12–27M**；A1（A 组 10,900 行）2 epoch 训练 token ≈ **12.29M**（6,146,328×2），在资源表 12–27M 内。
- A6/A6′ 的 prompt token 均值分别为 78.65 / 97.81；A6 不截断。

## 7. 长度分布（processed，token）

完整数据见 `data/processed/split_stats.json`；下表为 P0 摘要（prompt / response 或 answer）。

| 组 | 行数 | prompt mean / p50 / max | response 或 answer mean / p50 / max |
|---|---:|---|---|
| A | 10,900 | 96.0 / 85 / 795 | response 563.9 / 532 / 849 |
| B | 5,000 | 91.0 / 80 / 681 | answer 3.45 / 2 / 73 |
| C | 300 | 89.8 / 79 / 272 | answer 3.26 / 2 / 37 |
| D | 300 | 96.7 / 80 / **1673** | answer 3.93 / 2 / 60 |
| E | 2,519 | 83.3 / 76 / 810 | answer 2.79 / 2 / 32 |
| F | 2,000 | — | text 278.7 / 212 / 1736 |
| G | 200 | 99.3 / 88 / 404 | answer 4.38 / 2 / 49 |
| H | 150 | 92.9 / 83 / 278 | answer 3.13 / 2 / 12 |
| A6 | 7,473 | 78.7 / 75 / 231 | response 121.8 / 111 / 453 |
| A6′ | 1,599 | 97.8 / 87 / 680 | response 569.4 / 541 / 848 |

- D 的 1673-token prompt 来自 MATH 长题；RLHF rollout 的模型上下文足够（Qwen3 base 4096），但若 D 用于短上下文评测需显式截断并记录。
- A 的 prompt 过滤上限 800；A6/A6′/E 的 prompt 均 ≤1024（E max 810）。
- A 有 **93/10,900（0.85%）**、A6′ 有 **14/1,599（0.88%）** 行 `prompt+response > 1024`；按设计 §3.1，训练时截断 prompt（保留 response 答案行），不在数据层再丢样本。A 的 prompt+response mean 659.9 / p99 1015 / max 1546；A6 全部 ≤1024。

## 8. 文件与 SHA256

### 8.1 raw 标准化文件（`data/raw/`，gitignored）

| 文件 | 行数 | bytes | sha256 |
|---|---:|---:|---|
| `sft_ot3_math.jsonl` | 11,366 | 25,400,159 | `4a4994a0f3817e1420b8a006af58dab65d57e2b9a82054fa3ace269d7bc7f785` |
| `rlhf_deepmath.jsonl` | 20,606 | 8,279,389 | `d7d143ab67be5c6a85cc471f76ff9787049e1d76924be1d2052d489a62ab1820` |
| `rlhf_math.jsonl` | 7,496 | 3,160,601 | `69e8c651625b58b643c16c6873468b15e89584ae377a136fcc2fc4c775fee296` |
| `A6_gsm8k.jsonl` | 7,473 | 5,449,685 | `e7f58bd0805d3dc70240d45f9a50d07cd0e2bb1f5d1ea4522ca756d225117998` |
| `test_gsm8k.jsonl` | 1,319 | 563,611 | `9a10ddaf10ef049d1f1b541fc30b562f84a28f8538246e53db9b9a07e71f6ba5` |
| `test_math500.jsonl` | 500 | 193,065 | `991a2ed310df27ec9a4fa0e8b2e7dbe1c45008ec29a9e6a2065e8af55c6f5459` |
| `test_gsmsymbolic.jsonl` | 500 | 219,577 | `b82d103f85227c32d6341c2e8cb2b17fc26e4d52de246a89901f02ec337434a8` |
| `test_livemathbench.jsonl` | 200 | 103,592 | `785dbf2e2c3c943abf21c613de7fd83515b7ac2f16bcda7b12839b382b227455` |
| `ppl_wikipedia_zh.jsonl` | 2,000 | 2,037,077 | `108e50931151b9f445bbd3fde3cfc954d4ab53ce5cee7f55e96476bab608ed6f` |

raw parquet 缓存 `data/raw/hf/` 约 **1.15 GB**（OT3 3 shards、DeepMath 2 shards、MATH 7 科、GSM8K、MATH-500、GSM-Symbolic），不入库。

### 8.2 processed 文件（`data/processed/`，gitignored；设计全名别名）

| A–H | 主文件 | 设计全名别名 | 行数 |
|---|---|---|---:|
| A | `A.jsonl` | `MATH-TRAIN.jsonl` | 10,900 |
| B | `B.jsonl` | `MATH-RLHF-TRAIN.jsonl` | 5,000 |
| C | `C.jsonl` | `MATH-SELDEV.jsonl` | 300 |
| D | `D.jsonl` | `MATH-RLHFDEV.jsonl` | 300 |
| E | `E.jsonl` | `MATH-TEST.jsonl` | 2,519 |
| F | `F.jsonl` | `MATH-PPL.jsonl` | 2,000 |
| G | `G.jsonl` | `TUNE-G.jsonl` | 200 |
| H | `H.jsonl` | `TUNE-H.jsonl` | 150 |
| A6 | `A6.jsonl` | — | 7,473 |
| A6′ | `A6p.jsonl` | — | 1,599 |

其他产物：`splits_manifest.json`、`hash_intersection.json`、`contamination_13gram.json`、`split_stats.json`、`token_budget.json`。processed 总大小约 **66 MB**（gitignored）。

## 9. 已知问题 / blocker（P0 收口）

- **无数据 blocker**。LiveMathBench En 200 已通过官方 ModelScope 镜像补齐（HF gated 403 仅影响 HF 直下；不伪造）；E=2,519。
2. **MATH-500 license 未在数据集卡声明**：按上游 MATH 的 MIT 记录，P0 标记“待官方复核”；不用于商业用途。
3. **OT3 长 CoT 截断**：full response p50≈14.5k tokens，P0 按 SFT max_len=1024 截到 ≤850；A/G/A6′ 的 response 是“答案附近尾段/总结段 + #### answer”，不是全量 CoT。RQ1b 解释时必须写“OT3 截断配方”，不能写成原始全量 CoT。
4. **A 组只有 10,900 行**（设计 10–15k 下沿）：OT3 3 个 math shard 可抽答案 11,373；题级去重 + G 200 后 10,900。若需更高样本量，加 OT3 shard 28/29 后重建即可，脚本已参数化。
5. **A6/A6′ 2 epoch = 1.82M token**，低于设计资源表“约 2M”约 9%；A6 是自然 token 上限，A6′ 已严格 ±1% 对齐。报告不要写“2M 整”。
6. **HF API 429 / 直连超时**：下载走 `https://hf-mirror.com`；`revision_live` 在最终 manifest 中与实际 pin 一致。若未来 mirror 不可用，脚本会显式报错，不会产生伪造数据。
7. **Windows torch DLL 偶发 WinError 1114**：P0 计数用 `tokenizers.Tokenizer`，下载用 parquet/jsonl 直读，绕过 `datasets` streaming 的 `torch.utils.data` import；不需要 GPU。

## 10. 复现命令

```powershell
# 工作目录：projects/project2-posttrain
$env:HF_ENDPOINT = "https://hf-mirror.com"
E:\anaconda\envs\qwen\python.exe scripts\download_data.py --only all
E:\anaconda\envs\qwen\python.exe scripts\build_splits.py
E:\anaconda\envs\qwen\python.exe -m pytest tests\test_splits.py -q
```

固定 seed=42；A6′ 用 `closest prefix`，不在线调参。所有下载失败/降级都写入 `data/raw/download_manifest.json` 与 `reports/P0_data.md`。


## 统一命名（v3）

自 2026-12-06 起，文档统一使用 `D-<domain>-<role>-<token>`（token 无连字符）；物理文件名保留 A/B/C/D1/E 等 legacy 名。

唯一机器可读映射：`data/data_aliases.json`。说明：`docs/design/DATA_NAMING.md`；使用表：`reports/evidence/DATA_SPLIT_USAGE.md`。

关键派生：`A6P⊂A`、`B_band⊂B`、`DPO pairs derived from BBAND prompts（503 pairs，不是行子集）`、`D1/D2⊂D`、`E_*⊂E`、`E_business⊂E_gsm8k`（不是第二个 test）、`K12⊂A6`（对 A6 非 held-out，业务表排除 A6）。


## 13-gram 与业务重叠

- 污染检查：`data/processed/contamination_13gram.json`；A&E 9 个近重复低于警告线，不构成原题泄漏。
- K12⊂A6、E_business⊂E_gsm8k 的题级重叠见 `reports/evidence/RL_DATA_SPLIT_MANIFEST.md` 与 `data/data_aliases.json`。
