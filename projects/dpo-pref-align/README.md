# 项目 2 设计 v0.3：DPO 直接偏好优化 —— 偏好数据构造 × LoRA 结构 × 长度偏置

> ⚠️ **2026-11-27 起被《项目 2.0 设计 v0.5》取代**（`docs/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.md`）。按学生技术边界 C1：**R-DPO/CPO-NLL/DPO+NLL 等变体不实现**；本文件仅保留"偏好数据构造 + 标准 DPO 细节"作参考，执行以 v0.5 为准。

> 状态：**设计稿 v0.3，已按设计复审 R1–R3 修订，待最终复审**（闭环规则见 `TEAM.md`）
> 审计记录：`reviews/audit_20261126-2130_project2_dpo_design.md`（v0.1 不通过，B1–B11）；`reviews/audit_20261126-2134_project2_dpo_design_round2.md`（v0.2 不通过，R1–R3，本版回应见 §8.1）
> 底座：Qwen3-0.6B-Base；策略起点：项目 1 的 A1 SFT 适配器（LoRA r16，GSM8K 53.68/52.54）
> 算力：本机 RTX 5070 12G（DPO 无 rollout，显存/时间远低于 GRPO）
> 目标：数据构造 + 偏好优化 + PEFT 结构 + 失效分析；与项目 1 组成「SFT → 偏好对齐」两阶段叙事。

---

## 0. 一句话与方向变更

在项目 1 的 SFT 模型上，用**拒绝采样 + 规则标注**构造偏好数据，跑通 **DPO**，回答：偏好数据怎么造、β/参考模型怎么选、LoRA 结构如何影响对齐、以及 DPO 的"chosen 概率下降/长度偏置"失效模式怎么处理。

### 0.1 方向变更决策（用户指令，2026-11-26）

- 用户明确要求：**项目 2 围绕 DPO 直接偏好优化，不使用 GRPO**。
- 因此本设计取代此前的 GRPO × LoRA 方案。原 GRPO 相关内容仅在以下文档中作为历史参考保留并标注 **superseded**：
  `docs/大模型后训练实习项目路线图.md`（项目 2 节）、顶层 `README.md`、`TEAM.md`、`对话上下文.md`、项目 1 `README.md`、`docs/评测指标与评测任务构建.md` 中的 GRPO 评测扩展段。
- 理由（详见 §1）：DPO 在 12G 本地、无 RL 基础设施、复用用户已有 PEFT/数据结构的能力约束下，工程风险与算力成本显著更低，且"偏好数据构造 + 失效分析"本身是后训练岗位的核心工作。

## 1. DPO vs GRPO（选型依据）

| 维度 | DPO（本项目） | GRPO（原方案） |
|---|---|---|
| 数据 | 离线偏好对 (prompt, chosen, rejected) | prompt + 在线 rollout + 显式 reward |
| 目标 | 偏好分类（BT 隐式 reward），无采样 | PPO-clip 策略梯度 + 组内优势 + KL |
| 显存/时间 | 4 次前向/对，12G 够，单组 0.5–2h | rollout 主导，24G 起，单组 45min+ |
| 工程风险 | 低（无生成引擎/RL 稳定性） | 高（熵坍缩、reward hacking、长度膨胀、rank collapse） |
| 与已有知识 | 复用偏好数据构造 + PEFT/LoRA + 评测 | 需新学 RL 算法 + rollout 工程 |
| 上限 | 受偏好数据分布限制（offline） | 可在线探索、可验证任务更强 |

## 2. 研究问题（RQ）

- **RQ1（数据）**：A1 自采样 + 规则标注的偏好对，能让 DPO 学到什么？数据量、格式匹配、长度平衡如何影响 pair accuracy 与下游准确率？
- **RQ2（β/ref）**：β ∈ {0.05, 0.1, 0.5} 如何影响 margin、长度、遗忘与过优化？ref=A1 vs ref=base 有何区别？
- **RQ3（LoRA 结构）**：DPO 阶段 rank（16/64）与放置（all-linear/MLP-only）是否延续项目 1 的"rank 饱和、MLP 关键"结论？DPO 对结构是否更敏感？
- **RQ4（失效模式）**：是否出现 chosen logprob 下降、长度膨胀/长度偏好、偏好对过拟合？R-DPO（长度正则）与 DPO+NLL（chosen NLL 项）能否缓解？
- **RQ5（与项目 1 衔接）**：DPO 后 GSM8K pass@1、格式错误率、通用 ppl 相对 SFT 如何变化？"偏好对齐 vs 任务能力"是否冲突？

## 3. 实验设计

### 3.1 模型、初始化与参考模型

- 基座：`D:/models/Qwen3-0.6B-Base`（本地）
- 策略：base + 从 A1 适配器初始化的 **可训练 LoRA**（`outputs/a1_lora_r16_all`）
- 参考：**冻结的 A1**；实现推荐 **离线预计算 ref log-prob**（只加载一次 ref，算完即卸载；按本项目预计 2–4k 对，预算按 3–5k 上限 ×2 序列约 10–15 分钟，与 §3.7 的 0.2–0.5h 一致），训练时只加载 policy → 省 ~1.2GB 显存与约 1/3 时间。若不做预计算，则用"base 共享 + 双 LoRA adapter（policy 可训练、ref 冻结）"，不要加载两份 base。
- 对照：ref=base 一组（E5），用于看"KL 锚点"变化。

### 3.2 偏好数据构造（v0.3，含数据有效性控制）

**Prompt 划分（关键修正）**

| 用途 | 来源 | 规模 | 说明 |
|---|---|---|---|
| 训练 prompt | GSM8K train（除去项目 1 dev） | 1–2k 题（先 1k） | A1 训练过这些题（SFT→DPO 同分布是正常设定） |
| dev prompt（主评测） | 项目 1 `data/processed/dev.jsonl` 的 200 题 | 200 | **A1 从未训练**（项目 1 划出的 dev），避免乐观偏差 |
| test prompt | 项目 1 `test.jsonl` 1319 | — | **永不参与采样/选参**，只用于最终 GSM8K 评测 |

**采样**：A1 对每题采样 k=8（T=0.8、top_p=0.95、max_new_tokens 512）。训练 1k×8=8k 条、dev 200×8=1.6k 条，采样成本约 2–4 GPU 小时。

**标注与配对（修正 B1：format-matched）**

- 用**更严格的抽取器**（`extract_answer_strict`：只接受行尾/输出末尾的 `#### 数字`，避免项目 1 已知的 `#### N. 标题` 假阳性）判正确性；
- **chosen 与 rejected 都要求含 `####`（format-matched）**，否则该对不进入主数据；格式错误样本单独成层，只做"格式层"分析，不进主表；
- 同一题内 correct × incorrect 组成偏好对，每题最多 M=4 对；去重；
- 人工抽检 20–50 对，确认抽取/配对正确。

**数据落盘（修正 B4：必须保留 raw）**

`data/raw_samples.jsonl` 每条：`{prompt_id, prompt, sample_idx, response, correct, answer, has_format, n_tokens, seed, temperature, top_p, k, model_version, timestamp}`；
偏好对由 raw 可**重放生成**（配对脚本独立），支持 E3 长度平衡/数据量、E4 变体复用，无需重新采样。

**统计与偏差报告**：pair 数、每题 pass_rate 分布、chosen/rejected 长度分布与差值（长度偏差量化）、格式错误率、难度分层（按 pass_rate 分层）、13-gram 污染检查（prompt vs test，复用项目 1 脚本）。

**规模估计**：按 A1 pass@1≈54%，k=8 时每题约 4 正 4 负；训练 1k 题预计 **2–4k 对（预算按 3–5k 上限）**；dev 200 题约 600–800 对（pair accuracy 的 SE≈1.8%）。

### 3.3 实验矩阵（v0.3，缩减到 ≤11 个训练配置）

> **执行分期（2026-11-26，W1 本地最小交付）**：W1 只实现 **E0 + E1（β 3 档）+ 单测**（约 8–15h 本地）；E0b/E2/E3/E4/E5 标注 **W2 后穿插**，不阻塞 P3 的 0.6B/1.7B 租卡实验（见 `docs/方案评估_新数据双模型重启_v3.md` §4）。

| 组 | 变量 | 训练配置数 | 评测 |
|---|---|---|---|
| E0 | SFT（A1），不训练 | 0 | dev pairs + GSM8K + ppl（基线） |
| E0b | **继续 SFT/BC on chosen**（同 pairs、同步数、无 ref） | 1 | 用来把"DPO 效应"与"多训 800 步"分开 |
| E1 | DPO β ∈ {0.05, 0.1, 0.5} | 3 | dev pairs 全量；GSM8K 只测 β=0.1 |
| E2 | LoRA r64（A1 零填充扩展 + **alpha=128**，保持 alpha/r=2.0）/ r16 MLP-only（取 A1 的 MLP 子集） | 3（含 r16 基线复用 E1 β=0.1） | 每组先测 E0'（各自结构初始化）基线，结论报"相对各自 init 的 Δ" |
| E3 | 数据量 1k vs 全量（预计 2–4k pairs）；长度平衡**只做评测分层**，不混入数据组 | 1–2 | dev pairs（含 length-matched 子集） |
| E4 | R-DPO / DPO+NLL（β=0.1 固定） | 2 | dev pairs + Δlogp/长度 |
| E5 | ref=base（β=0.1） | 1 | dev pairs + Δlogp；**报告 ref=base 的初始 pair acc（≠50%，因 ref 不同初始 margin 非零）** |

> 说明：E2 的 r16 all-linear 即 E1 β=0.1，不重复训练；总训练配置 ≈ 1(E0b)+3(E1)+2(E2 新增)+1–2(E3)+2(E4)+1(E5) = **10–11 组**；另加 lr 小扫（500 对×200 步，3 组，可复用）。

### 3.4 训练配置

| 项 | 值 |
|---|---|
| DPO loss | `L_DPO = -E[log σ(β·Δ)]`，`Δ = log(πθ(yw|x)/πref(yw|x)) − log(πθ(yl|x)/πref(yl|x))` |
| R-DPO | `L = -log σ(β·Δ + α·(|yw| − |yl|))`，α≈0.01（Park et al., 2024 长度正则；α 小扫 {0.005, 0.01, 0.02}） |
| DPO+NLL | `L = L_DPO + λ·NLL_chosen`（NLL 在 response token 上平均，λ=0.1；λ 小扫 {0.05, 0.1, 0.2}）。注意：CPO 原文（Xu et al., 2024）是 uniform-reference + BC 正则，此处只借用"NLL 项"，命名上写作 **DPO+NLL**，不混称 CPO |
| β | 0.1 默认；E1 扫 0.05/0.1/0.5 |
| lr | {5e-5, 1e-4, 3e-4}（LoRA DPO，500 对 × 200 步小扫） |
| batch | 2–4 对 × grad_accum 4–8 |
| max_len | 768（prompt 512 + 回答） |
| epochs | 1 + dev pair acc 早停（连续 2 次 eval 不升则停） |
| seeds | 主配置 42；关键配置（E0b、E1 β=0.1、E4 各一）补 seed 43 |
| 记录 | loss、margin、chosen/rejected `Δlogp`、长度、显存、时长、ref 预计算耗时 |

**logprob 计算口径（实现时固定）**：只在 **response token** 上求和/平均（prompt token 用 mask 排除，与项目 1 的 response-only 一致）；超长时**优先截断 prompt**，保证 chosen/rejected 的 response 完整；长度一律按 response token 计；chosen/rejected 使用同一截断规则。

### 3.5 评测协议（含指标定义修正 B7）

1. **Pair accuracy（主指标）**：dev held-out pairs 上 `P(r(x,yw) > r(x,yl))`，`r = β·log(πθ/πref)`；**tie 记 0.5**（初始化时 margin=0 → 50%）。附加 **win-rate**（不含 tie 的胜率）报告。
   - 统计：同一 prompt 多 pair 相关 → 用 **prompt 级 cluster bootstrap** 95% CI（1000 次重采样 prompt），不按 pair 独立；E0 vs DPO 用同 prompt 配对 bootstrap。
   - 最小可检测效应（MDE）：dev 约 600–800 pairs、SE≈1.8%，只宣称 CI 下界 >50% 的结论。
   - **语义边界**：pair acc 只反映"自采样分布内的排序能力"，不等于人类偏好/对齐质量；报告里明确写。
2. **长度匹配子集**：把 dev pairs 按 |len_w − len_l| 分桶，主表额外报 **长度匹配子集（差值在 25% 分位内）的 pair acc**，作为 B2 的修正项。
3. **能力层**：GSM8K test 1319 题 pass@1/格式错误率/长度（greedy，沿用项目 1 脚本）；**只对 E0、E0b、E1 β=0.1、E2/E4 的最优（按 dev pair acc 在评测前选定）5–6 个配置跑 test**，其余用 dev 200 题快速看趋势。
4. **泛化**：held-out 中文语料 ppl（沿用 `eval_ppl.py`）。
5. **失效分析**：chosen/rejected 的 `Δlogp`（相对 init）、长度分布、长度与隐式 reward 相关性、格式层错误率。
6. **效率**：训练时长/显存；推理侧 DPO 不增加开销（无 ref 推理）。
7. 统计口径沿用项目 1：1319 题 SE≈1.4；表述"未观察到显著差异（n=?, SE≈?）"。

### 3.6 预注册判定标准（修正 B10）

以 **E0（SFT/A1，ppl=20.405）** 为基线（注意 E0 本身相对基座 A0=19.970 已是 +2.18%，所以不能用 A0 当 ppl 判据）：
- **成功**：dev pair acc ≥ 55% 且 bootstrap CI 下界 >50%；GSM8K non-inferior（≥ 53.68 − 1.4 = 52.3）；ppl ≤ **20.81**（= E0 20.405 × 1.02；相对 A0 为 +4.2%）；
- **权衡**：pair acc 显著提升但 GSM8K 掉 1.4–2.8 点，或 ppl **20.81–21.43**（相对 E0 +2%~+5%）→ 报告"对齐-能力权衡"，不宣布"更好"；
- **失败/负结果**：pair acc <52%（CI 含 50%）、GSM8K 掉 >2.8 点、或 ppl **>21.43**（相对 E0 >+5%）→ 写负结果与失效分析（也是有效交付）。
每条结论必须带 n、CI、seed 数；不达标不写成"提升"。

### 3.7 算力预算（修正 B9）

按项目 1 实测吞吐（A1 evaluate 0.887 s/prompt；A1 SFT 2.006 s/step）估算：

| 项 | 估算 |
|---|---|
| 采样：训练 1k×8 + dev 200×8 = 9.6k 条 | 2–4 GPU h |
| ref log-prob 预计算（~2–4k pairs，预算按 3–5k 上限 ×2 序列） | 0.2–0.5 GPU h |
| DPO 训练 10–11 组（0.5–2.5 h/组） | 8–20 GPU h |
| GSM8K test 5–6 组 × 0.34 h | 2 GPU h |
| dev pairs + ppl 评测（13–15 次） | 1–2 GPU h |
| **合计（含 50% 余量）** | **约 20–40 GPU h ≈ 3–5 个 8h 工作日** |

若超预算的砍法顺序：E3 数据量（-1 组）→ E2 r64（-1）→ GSM8K test 再减 1 组 → 采样 k 从 8 降到 6。

## 4. 代码结构（v0.3）

```
projects/dpo-pref-align/
├── README.md                  ← 本设计稿 v0.3
├── data/
│   ├── sample_preferences.py  ← A1 采样 → raw_samples.jsonl（含全部元数据）
│   ├── build_pairs.py         ← raw → 偏好对（format-matched / 长度平衡 / 难度分层可重放）
│   └── check_pairs.py         ← 长度/格式/污染/人工抽检辅助
├── src/
│   ├── dpo_loss.py            ← DPO / R-DPO / DPO+NLL 手写 + 单测（policy=ref 时 loss=log2, margin=0）
│   ├── precompute_ref.py      ← 离线 ref log-prob
│   ├── dpo_train.py           ← 配置化（β、结构、变体、ref、seed），记录 margin/Δlogp/长度
│   ├── eval_dpo.py            ← pair acc（tie=0.5）/ win-rate / cluster bootstrap / 长度匹配子集
│   └── (复用项目 1 的 eval_gsm8k / eval_ppl / utils)
├── configs/                   ← e1_beta0.05.yaml 等
├── results/                   ← metrics.jsonl / eval_*.json / preds
└── reports/                   ← 报告 + 审计记录
```

## 5. 时间表（4 周，每批交付走审计闭环）

| 周 | 内容 | 交付物（审计点） |
|---|---|---|
| W1 | 数据 pipeline（采样→raw→pairs→统计）+ DPO loss 单测 + 冒烟（500 对×200 步）+ E0 基线 | 数据统计 + 单测 + 冒烟报告（审计点 1） |
| W2 | lr 小扫 + E1 β + E0b 对照 | 主表 v1（审计点 2） |
| W3 | E2 结构 + E3 数据 + E4 变体 + E5 ref 对照；失效分析 | 完整主表（审计点 3） |
| W4 | 报告/README/简历 bullet；闭环复审 | 终版报告（审计点 4，通过后定稿） |

## 6. 风险与 Plan B

| 风险 | 应对 |
|---|---|
| DPO 后 GSM8K 下降 | 预注册判定（§3.6）；主指标 pair acc；必要时更低 β/1 epoch/加 NLL 项；下降本身作为"对齐-能力冲突"结论 |
| chosen logprob 下降 / 长度膨胀 | 记录 Δlogp 与长度；R-DPO/DPO+NLL 对照；长度匹配子集；数据侧长度平衡采样 |
| 自采样偏差（难度/长度/格式） | format-matched 主数据、pass_rate 分层、raw 落盘可重放、人工抽检 20–50 对 |
| dev 乐观偏差 | dev 用项目 1 未训练的 200 题；test prompts 永不参与采样/选参 |
| 12G 显存 | ref 离线预计算（推荐）或 base 共享+双 LoRA；batch 2、max_len 640 兜底 |
| 无 LLM judge | 客观指标（pair acc/GSM8K/ppl/长度）；不宣称人类偏好胜率 |
| 结构初始化不可比 | r64 零填充+alpha=128（保 alpha/r=2.0）；MLP-only 取 A1 MLP 子集；每组先测 E0' 并报相对 init Δ |

## 7. 交付物与简历 bullet 草案

- 交付：偏好数据 pipeline（raw 可重放）、DPO/R-DPO/DPO+NLL 手写实现与单测、10–11 组实验、四层评测、主表、报告、README（逐块讲解）、**4 个审计点闭环（数据/主实验/完整表/终版）**。
- 简历 bullet（数字待填）：
  1. 基于 SFT 模型拒绝采样构造 `__` 条 format-matched 偏好对（raw 可重放），从零实现 DPO/R-DPO/DPO+NLL；dev pair accuracy `__%`（bootstrap 95% CI `__–__`），GSM8K pass@1 `__%→__%`。
  2. 消融 β（3 档）、参考模型（SFT vs base）、LoRA 结构与数据量，给出 12G 单卡 DPO 配置建议；报告长度匹配子集以排除长度混淆。
  3. 复现并分析 DPO 失效（chosen Δlogp `__`、长度膨胀 `__`），用长度正则/NLL 项缓解；给出偏好数据长度偏差量化证据。

## 8. 对上一轮审计 B1–B11 的回应（本版修订点）

| # | 上一轮问题 | v0.2 修订 |
|---|---|---|
| B1 | chosen/rejected 格式不匹配 → 只学格式 | §3.2 format-matched 双 `####`；格式层单独分析；严格抽取器 |
| B2 | 长度偏差未进主指标 | §3.5 新增长度匹配子集 pair acc |
| B3 | dev 与训练同分布/乐观偏差 | dev 改用项目 1 dev.jsonl 200 题（A1 未训练）；test 永不参与 |
| B4 | 只存 pairs 无法重放 | §3.2/§4 raw_samples.jsonl 全字段 + build_pairs 可重放 |
| B5 | E2 结构初始化不可比 | §3.3/§6 r64 零填充+alpha scaling、MLP 子集、E0' 各自基线、报相对 Δ |
| B6 | R-DPO/CPO 只有名字 | §3.4 给出公式、α/λ 与小扫；改名 DPO+NLL 并说明与 CPO 原文区别 |
| B7 | pair acc 定义/统计不全 | §3.5 tie=0.5、win-rate、prompt 级 cluster bootstrap、MDE/SE、语义边界 |
| B8 | 缺"继续 SFT/BC"对照 | §3.3 E0b |
| B9 | 预算过于乐观 | §3.7 逐项预算 20–40 GPU h ≈ 3–5 工作日；组数缩减到 10–11；砍法顺序 |
| B10 | 缺预注册判定 | §3.6 成功/权衡/失败三档判定矩阵 |
| B11 | 方向变更未传播 | §0.1 决策 + 相关文档标注 superseded（路线图/顶层 README/TEAM/对话上下文/项目1 README/评测文档） |
| 建议 | ref 实现 | §3.1 推荐离线预计算 ref log-prob（省 1.2GB / 1/3 时间） |
| 建议 | 抽取器污染 | §3.2 严格抽取器 + 人工抽检 20–50 对 |
| 建议 | lr | §3.4 {5e-5,1e-4,3e-4} |
| 建议 | 旧 typo | 已修（正文无残留） |

### 8.1 复审 R1–R3 修订（v0.3）

| # | 复审阻塞项 | v0.3 修订 |
|---|---|---|
| R1 | ppl 判据对象错（写成相对 base=A0，而 E0/A1 本身 +2.18%） | §3.6 改为以 **E0（20.405）** 为基准：成功 ≤20.81、权衡 20.81–21.43、失败 >21.43，并注明 E0 相对 A0 +2.18% |
| R2 | 仍有 2 处把 GRPO 指标当项目 2 交付 | 项目 1 README §8 改为 DPO 指标（pass@k 标注"可选/非主指标"）；评测文档 §1.8 标题改"原 GRPO 要用；DPO 下为可选补充" |
| R3 | §3.1 的 pairs 规模与 §3.7 不一致（沿用了旧数据规模表述） | §3.1 改为"按本项目 3–5k 对 ×2 序列约 10–15 分钟（与 §3.7 的 0.2–0.5h 一致）" |
| 建议 | 旧 typo / 旧变体命名 / "2 轮审计" / E3 数据量档位 / r64 alpha / logprob mask / E5 初始 pair acc / test 选择规则 | 已逐项修：§2 RQ4、§3.3 E2/E3/E5、§3.4 DPO+NLL + logprob 口径、§3.5 test 选择规则、§7 改为 4 个审计点 |

## 9. 参考文献（实现时核对原文）

- DPO：Rafailov et al., *Direct Preference Optimization*, NeurIPS 2023
- R-DPO（长度正则）：Park et al., 2024
- CPO（uniform ref + BC 正则）：Xu et al., 2024（本项目只借用 NLL 项，命名 DPO+NLL）
- IPO：Azar et al., 2024；SimPO：Meng et al., 2024（备选，不在主实验）
- TRL DPO 实现（对照参考，不直接用）
