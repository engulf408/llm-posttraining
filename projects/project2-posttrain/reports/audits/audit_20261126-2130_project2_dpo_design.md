# 审计报告：项目 2 DPO 设计稿 v0.1 设计审计（2026-11-26 21:30）

- 审计人：审核智能体（auditor，独立核对；未跑 GPU，无实现代码可读，纯设计评审 + 项目 1 实测数据反推）
- 审计对象：`projects/dpo-pref-align/README.md`（v0.1，148 行）；约束：RTX 5070 12G、3–4 周、复用项目 1（SFT A1 = 53.68/52.54；1319 题 SE≈1.4 点、2 seeds）
- 参考：项目 1 的 `results/`（eval_metrics/ppl 原始文件）、`docs/评测指标与评测任务构建.md`、`docs/大模型后训练实习项目路线图.md`、顶层 README/TEAM/对话上下文
- 外部依据：R-DPO（Park et al., 2024, arXiv:2403.19159，α=0.01）与 CPO（Xu et al., ICML 2024, arXiv:2401.08417，uniform-ref + BC/NLL 正则）的损失定义
- 结论口径：按 TEAM.md 闭环规则，设计审计只有「通过 / 不通过」；不通过需列可验证阻塞项（文件:行 + 期望），修订后再审

---

## 0. 结论

**不通过（设计稿需修订后复审）**：DPO 方向选择、A1 冷启动 + ref 对照、规则标注偏好数据、四层评测与风险意识都合理，设计**框架可通过**；但存在 **11 项必须在写代码前定稿的阻塞项**：偏好数据的格式/长度混淆未控制（主指标 pair acc 可能被伪信号撑高）、dev 偏好对与训练同分布（乐观偏差）、原始采样未落盘（E3/E4 无法重配对）、E2 结构实验初始化不可比、R-DPO/CPO-NLL 只有名字没有公式与依据、主指标定义/统计（tie、聚类 bootstrap、解释边界）不完整、缺"继续 SFT/BC"关键对照、时间/显存预算明显乐观（实测反推 25–58 GPU 小时 vs 设计"2–3 个工作日"）、缺预注册判定标准、用户"项目 2 改为 DPO、明确不用 GRPO"的方向变更尚未传播到路线图等 6 份文档。

> 修订后复审通过前，task-5（实现）不应开工。

---

## 1. 设计亮点（先确认可保留的部分）

1. **方向与约束匹配**：DPO 离线、无 rollout，12G 本机 3–4 周可完成；确实比 GRPO 更适合当前约束（`README.md:14-25`）。
2. **冷启动与参考模型设计合理**：policy 从 A1 继续训练 LoRA、ref=冻结 A1 是标准做法；另设 ref=base 对照（`:40-41`、`:68`）。
3. **数据可验证**：用规则判对错构造 (chosen, rejected)，不引入 LLM judge，明确"不宣称人类偏好胜率"（`:48`、`:93`）。
4. **评测分层意识好**：偏好层/能力层/遗忘/行为/效率五层（`:85-93`），并计划复用项目 1 的 `eval_gsm8k.py`/`eval_ppl.py` 与统计口径（`:92`、`:131`）。
5. **风险表已覆盖主要失效**（chosen logprob 下降、长度膨胀、12G、无 judge）并给了 Plan B 雏形（`:122-131`）。

---

## 2. 阻塞项（必须在上实现前修订；文件:行 + 期望）

### B1 [严重] 主指标 pair acc 的「格式混淆」未控制

- 现象：`README.md:50-53` 的过滤只要求 chosen 含 `####` 且答案正确、rejected 答案错误；**未要求 rejected 也含 `####`**。A1 的错误回答里格式错误占比可能与正确回答差异很大（项目 1：A1 格式错误率 1.9%，但错误样本中的格式错误比例更高），DPO 可能只学会"输出 `####`"而不是"选对推理"，pair acc 被格式信号撑高。
- 期望：§3.2 明确区分两类 pair：**format-matched（chosen/rejected 均含 `####`，作主数据）**与 format-unmatched（仅作失效分析）；§3.5 主指标在 format-matched 子集上报告，并给出按格式是否匹配分层的 pair acc；数据统计报告须含 chosen/rejected 的 `####` 出现率。

### B2 [严重] 长度偏差只"统计/报告"、未进入主指标控制

- 现象：`README.md:53` 只计划统计长度偏差；`README.md:87` 主指标 pair acc 在全部 pair 上计算。A1 的错误回答通常更长（啰嗦/重复），DPO 会学到"短=好"，pair acc 与"长度变短"可能互为因果，无法区分"偏好学习"与"长度偏好"。
- 期望：§3.5 增加 **length-matched 子集 pair acc**（|len(chosen)−len(rejected)| 小于阈值，如 ≤20% 分位）作为与全量并列的主指标；报告全量/format-matched/length-matched 三层结果；E3 的长度平衡采样（`:66`）保留为数据侧控制，但不能替代评测侧分层。

### B3 [严重] dev 偏好对与训练同分布，且 A1 训练过这些 prompt → 乐观偏差

- 现象：`README.md:55` 从 GSM8K train 的 prompt 里切 6k/1k；但 A1 的 SFT 训练集就是这 7273 条 prompt（项目 1 `train.jsonl`，dev 200 已被剥离）。dev 对与训练对来自同一批"模型见过的题"，pair acc 会高估泛化。
- 期望：主 dev 偏好对改用**项目 1 的 `data/processed/dev.jsonl` 200 条 prompt**（A1 从未训练过；200×k=8≈1600 samples，约 800 pairs，SE≈1.8%，成本约 30 分钟采样）；`train.jsonl` 内的 1k 只作为 "in-dist dev" 对照并标注；**test 1319 的 prompt 永不参与采样/选参**，只做最终 GSM8K 评测（`:55` 需同步改写）。

### B4 [严重] 原始采样未落盘，E3/E4 需重复 8–15 小时采样

- 现象：`README.md:46-57` 只规划输出 `pairs.jsonl`；而 E3 要"长度平衡采样 vs 原始"（`:66`）、E4 要变体数据，都必须从 raw 样本重新配对；若只存 pair，需重新采样，直接吃掉 W1 全部预算。
- 期望：§3.2/§4 规定先落盘 **raw samples**：`prompt_id, question, sample_text, pred, gold, correct, n_tokens, has_format, pass_rate(k), sampling_seed, T, top_p, k`；pairs 由 raw 可重放生成（含配对策略 seed/规则），并保存数据 hash/版本。

### B5 [严重] E2「LoRA 结构」实验的初始化不可比

- 现象：`README.md:40-41` policy 从 A1（r16 all-linear）初始化，而 E2（`:65`）要做 r64 all / r16 MLP-only。① **r16→r64 形状不兼容**，无法直接加载；② MLP-only 从 all-linear A1 里砍掉 attention 适配器后，**初始模型 ≠ A1**（任务能力已不同）；③ LoRA α 约定若不调整（A1=alpha32/r16→scaling 2.0；r64 若沿用 alpha32 → scaling 0.5，初始函数都变了）。设计未给任何处理。
- 期望：§3.1 写明 (a) r64 用 A1 r16 **零填充扩展**为 r64 且 **alpha 同步到 128**（保持 alpha/r=2.0；或明确用 rsLoRA），保证初始函数与 A1 等价；(b) MLP-only 用 A1 的 MLP 适配器子集初始化；(c) 每个结构组必须先测各自的 **E0'（结构初始化基线：pair acc/GSM8K/ppl）**，结论用"相对各自 init 的 Δ"与绝对值双报告。

### B6 [中] R-DPO / CPO-NLL 只有名字，没有公式、符号和超参依据

- 现象：`README.md:67` 只写"R-DPO（长度正则）/ CPO-NLL（加 chosen 的 NLL 项）"；`:76` 只给 DPO 公式（该公式本身正确）。R-DPO 的正则项符号/α、CPO 的 NLL 归一化/λ 都未定义，实现时容易写错方向。
- 期望：§3.4 补全并标注参考：
  - DPO：`L=-logσ(β·Δ)`，`Δ=log[πθ(yw)/πref(yw)]−log[πθ(yl)/πref(yl)]`，logprob 只对 response token 求和（prompt mask），写清 max_len/截断规则；
  - R-DPO：`L=-logσ(β·Δ + α(|yw|−|yl|))`，α≈0.01（Park et al. 2024）；说明 α 的符号含义与是否小扫 {0.01, 0.05}；
  - CPO-NLL：`L = L_DPO + λ·NLL_chosen`，`NLL_chosen=-mean(logπθ(yw|x))`（response token 平均），λ=0.1 需给依据或小扫 {0.1,0.5}；注明"CPO 原文用 uniform ref（ref 项抵消）+ BC 正则，本设计是 DPO+BC 的实用变体"，不要混称。

### B7 [中] 主指标定义与统计不完整（tie、聚类相关、解释边界）

- 现象：`README.md:87` 定义 pair acc = P(r(x,yw)>r(x,yl))，但初始 policy=ref 时**所有 margin=0 → tie 率 100%**（`:145` 自己也提了但没给方案）；`README.md:92` 只说"2 seeds/SE≈1.4"——但 pair 按 prompt 聚类（同题多个 pair 相关），不能按 pair 独立算 CI；且 pair acc 与 DPO 训练目标同构（都在优化这个排序），**不能当作"对齐质量/人类偏好"的证据**，只能当"自采样分布内的可验证偏好排序能力"。
- 期望：§3.5 明确：(a) E0 用 tie=0.5 的 pair acc 或"win rate 排除 tie + 报告 tie 率"两种口径并列；(b) CI 用 **prompt 级 cluster bootstrap**（例如 200 个 prompt 重采样）而非 pair 独立；(c) E0 vs DPO 用配对检验（pair 级 McNemar 或 prompt 级 bootstrap 差值 CI）；(d) 写清 pair acc 的解释边界与 N/MDE（如 dev≈800 pairs → SE≈1.8%，最小可检测提升约 3.5–4 点）；(e) 加报 mean margin ± std 与 log-ratio Δ（不乘 β）便于横向比较。

### B8 [中] 缺关键对照：无法把"DPO 效应"与"额外训练/数据"分开

- 现象：`README.md:61-68` 的实验矩阵有 E0（不训练）、E1–E5，但**没有"同数据、同步数、same LoRA 的继续 SFT/BC（只对 chosen 做 CE）"对照**。DPO 相比 E0 的任何提升都可能来自"多训了 800 步 + 见了 2 万条好样本"，而不是偏好目标本身。
- 期望：§3.3 增加 **E0b：continued-SFT/BC-on-chosen**（同 pairs、同 token 预算/步数，只对 chosen 做 response-only CE；或直接在 A1 上继续 SFT chosen 1 epoch），作为核心对照；可选加 label-shuffled DPO（把 chosen/rejected 随机交换 50%）作为数据信号 sanity check。简历结论必须用 E0b 区分归因。

### B9 [中] 12G 可行性与时间预算明显乐观（需重算并砍组）

- 现象：`README.md:70` 称"每组训练 10–25 分钟 + 评测…预计 2–3 个工作日 GPU 时间"，`README.md:42` 估显存 5–7GB；但按项目 1 实测反推（`results/eval_a1.json` 1169.8s/1319 题 = **0.887 s/prompt**；`results/metrics.jsonl` A1 910.7s/454 步 = **2.006 s/SFT step**）：
  - 采样：k=8 × 7273 prompts = 58,184 条（≈150–200 token/条）≈ **12–22 GPU 小时**（batch 16 保守，batch 32 约 8–12h）；dev 200×8 另约 30–40 分钟；
  - DPO 训练：每个优化步 ≈ 2.7–5.4s（policy 2×序列 fwd+bwd + ref 前向；或离线预计算 ref 后 ≈ 2×），20k pairs × 1 epoch / 16–32 pairs·step = 625–1250 步 → **0.5–3.7 小时/组**，13–15 组 ≈ 7–30 小时；
  - GSM8K test 每次 ≈ 20 分钟；dev pair eval ≈ 2–3 分钟；ppl ≈ 2 分钟；全量评测 ≈ 5–6 小时；
  - 合计 ≈ **25–58 GPU 小时 ≈ 3–7 个 8 小时工作日**（若按 24h/日约 1–2.5 天——请明确口径），显著超过"2–3 个工作日"的表述。
- 期望：§3.3/§5 给出**逐项 GPU 小时预算表**与砍组清单，建议：总组数 ≤ **10–11**（把 β 压到 3 档 0.05/0.1/0.5；E3 压到 2 组；E2 压到 3 组；E4 2 组；E5 1 组；加 E0b 1 组）；采样 k=6 或只对 4–5k prompts 采样（配对期望已足够）；epochs 从 1 起，dev pair acc 不升即停；**GSM8K test 只对 5–7 个关键配置跑**，其余用 dev 200（3 分钟/次）；ref 实现见建议 S1（离线预计算 ref log-prob，训练只加载 policy，可省 ~1.2GB 与约 1/3 时间）。

### B10 [中] 缺预注册的成功/失败/权衡判定标准

- 现象：`README.md:126-127` 只说"DPO 后 GSM8K 下降→必要时加 CPO-NLL 或降 β/epoch"，没有可验收的判据；这会重演"结果出来后再解释"的过拟合叙事。
- 期望：§3.5/§6 加 pre-registered decision matrix（建议阈值）：
  - **成功**：held-out（dev 200 未见过 prompt）format-matched pair acc 相对 E0 提升 ≥ 某阈值（如 ≥60% 或 +5 点）且 prompt 聚类 bootstrap 95% CI 下界 >50%；GSM8K 非劣（Δ ≥ −1.4 点 ≈1 SE）；ppl ≤ +2%；
  - **部分成功/权衡**：pair acc↑ 但 GSM8K 掉 1.4–2.8 点，或 ppl +2%–+5% → 结论只写"对齐-能力权衡"，不写"提升"；
  - **失败**：pair acc 提升 <2 点或 GSM8K 掉 >2.8 点（>2 SE）或 ppl >+5% → 作为负结果+失效分析交付（仍可写简历，但换叙事）；
  - 失败时保留数据/曲线，不删结果。

### B11 [中] 用户"项目 2 改为 DPO、明确不用 GRPO"的方向变更未传播到文档

- 现象：设计稿 `README.md:25` 写"GRPO 留作后续（有 4090/A100 再做）"，与用户明确要求的"不用 GRPO"冲突；同时以下文档仍以 GRPO 为项目 2：`docs/大模型后训练实习项目路线图.md:16/96/131` 等 **21 处**；顶层 `README.md:37/45`；`TEAM.md:89`；`对话上下文.md:29/38/61`；`projects/sft-peft-lab/README.md:975`；`projects/sft-peft-lab/docs/评测指标与评测任务构建.md:3/295/302`。
- 期望：设计稿加 **§0.1 方向变更决策（2026-11-26，用户要求：项目 2 = DPO，不做 GRPO）**，把 `:25` 改为"GRPO 不在本项目范围（仅知识储备/不做交付）"；路线图加"项目 2 已改为 DPO，GRPO 章节为历史方案（superseded）"横幅或直接重写 §4；顶层 README/TEAM/对话上下文/项目 1 README 与评测文档同步改 DPO（或显式标注 superseded），并更新项目中文件名 `grpo-lora-lab` 的引用。

---

## 3. 建议项（非阻塞，修订时顺手采纳）

1. **S1 ref 实现方案（关键工程建议）**：不要在训练时加载两份 base——离线用冻结 A1 对全部 pairs **预计算 ref log-prob**（20k pairs×2 序列，约 10–15 分钟），训练时只加载 policy（省 ~1.2GB、约 1/3 时间、简化 DPO step）；dev 评测同样可缓存 ref log-prob。若坚持在线 ref，建议 base 共享 + 双 LoRA adapter（ref 冻结、policy 可训练），而不是两份 base。QLoRA ref 仅在 OOM 时启用，并注明与 bf16 ref 不等价。
2. **S2 判分器边界会影响偏好标签**：项目 1 已确认 `utils.extract_pred` 会把 `#### N. 标题` 里的 N 误当答案（实证 1/1319 假阳性）。偏好数据 pipeline 若直接复用它，chosen/rejected 标签会带同样噪声；建议偏好构造用更严格抽取（要求 `####` 后数字位于行尾/句末），统计歧义样本数，并人工抽检 20–50 对（非 LLM judge，可接受）。
3. **S3 超参**：lr 扫 {5e-5,1e-4,3e-4}（设计里 2e-5 对 LoRA DPO 偏低）；β 先 0.05/0.1/0.5（1.0 可后移）；epochs 1 + dev pair acc 早停；E3 数据量以 **prompt 数**（1k/3k/全量 6k）+ 固定 M=4 计，不要用 pair 数（pair 数随难度/长度波动）。
4. **S4 评测效率**：中间评测用 dev 200（~3 分钟/次）代替 GSM8K test；最终 test 只跑关键配置；DPO vs SFT 在 GSM8K 上用配对 McNemar；可选加 maj@8/pass@k 与输出重复率；长度分析统一在 greedy 与 T=0.8 两解码下报告。
5. **S5 可讲性/报告模板**：预定义 5 张图（pair acc / margin 分布 / 长度 / Δlogp / KL proxy 随 step）+ 数据偏差统计表（长度差、格式率、难度分层），直接服务报告与面试；修 RQ4 的 typo"**DIO** 典型病"→"DPO 典型病"（`README.md:32`）；§7"审计报告（2 轮闭环）"改为与实际一致的 4 个审计点（`README.md:135`）。
6. **S6 复用项目 1 基建细节**：明确 prompt 模板用 `utils.build_prompt`（训练/评测同源）、数据目录放 `projects/dpo-pref-align/data/`、metrics/eval 文件名规范、每实验 git commit + config tag、记录 seed/sampling config/判分器版本/数据 hash；沿用 `reviews/` 审计闭环。
7. **S7 许可/伦理**：§8.6 的待答项直接写清：GSM8K（MIT）、Qwen3-0.6B-Base（Apache-2.0），偏好数据由本地模型自生成、无人类受试者/PII；继续保留"不宣称人类偏好胜率"的表述。
8. **S8 E5 ref=base 的解释**：policy 初始为 A1、ref=base 时初始 margin>0（pair acc ≠50%），需在 E0 里报告 ref=base 下的初始 pair acc（它实际度量"A1 vs base"），与 ref=A1 的 50% tie 基线分开解释。

---

## 4. 下次审计清单（设计 v0.2 复审）

1. **B1–B11 逐项核验**：每条给"文件:行 → 修订后内容"；重点检查 §3.2/§3.3/§3.4/§3.5 是否已写入期望中的公式、过滤规则、分层指标与预算表。
2. **数据 pipeline 规格可执行性**：raw 字段、配对规则（M=4、配对 seed、去重）、format/length 过滤、dev=dev200 的用法、成本数字（采样/配对/评测）是否逐项可执行。
3. **实验矩阵与预算**：组数 ≤10–11、RQ→实验映射清晰、逐项 GPU 小时预算、砍组清单；确认 13–15 组已压缩或给出排期依据。
4. **指标与统计**：tie 口径、cluster bootstrap、McNemar、MDE、decision matrix 是否可验证；pair acc 解释边界是否写清。
5. **方向变更传播**：全库 grep `GRPO`（文档）应为 0 命中或已标注 superseded；设计稿 §0.1 决策记录存在；top README/TEAM/对话上下文/路线图/项目 1 README 与评测文档同步。
6. 全部通过后再通知 auditor 复审（仍走闭环），通过后 Lead 才能把 task-4 置 complete 并启动 task-5。

---

## 5. 附：本报告用到的实测依据（可复核）

| 依据 | 数值 | 来源 |
|---|---|---|
| A1 GSM8K 评测速度 | 1169.8 s / 1319 题 = **0.887 s/prompt** | `projects/sft-peft-lab/results/eval_a1.json` |
| A1 SFT 训练速度 | 910.7 s / 454 实际步 = **2.006 s/step** | `projects/sft-peft-lab/results/metrics.jsonl:1` |
| 采样量（k=8×7273） | 58,184 条 ≈ **12–22 GPU 小时**（batch 16–32） | 上述 0.887s/prompt × 8 × 7273 |
| 偏好对上限 | P(全错)=(1−0.5368)^8≈0.2%，≈99.8% prompt 可出对；M=4 → 6k prompts ≈ 2.3 万对 | A1=53.68/52.54 |
| 双 base 显存 | base safetensors 1.19GB ×2 = 2.4GB；logits 瞬时 0.9–1.9GB（batch 2 pairs）→ 5–8GB 可行但需明确 logprob 实现 | `D:/models/Qwen3-0.6B-Base/model.safetensors` |
| 总 GPU 预算 | 采样 8–22h + 训练 7–30h + 评测 5–6h ≈ **25–58 小时 ≈ 3–7 个 8h 工作日** | 上述逐项反推 |
| 项目 1 基线 | A1 = 53.68/52.54（均值 53.11，σ≈0.80）；test 1319 题 SE≈1.38；dev 200 未被 A1 训练过 | `results/main_table.md`、`data/processed/dev.jsonl` |
