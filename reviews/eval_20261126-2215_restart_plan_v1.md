# 评估报告：新数据 + 双模型 + 租卡重启后训练项目（方案评估 v1）

- 评估人：审核智能体（auditor，独立评估；未跑 GPU，基于项目 1 实测吞吐 + 公开资料核对）
- 被评估对象：`docs/方案评估_新数据双模型重启_v1.md`（106 行，Lead 整理的用户新计划）
- 背景：项目 1（GSM8K PEFT SFT 消融）已两轮审计通过；项目 2（DPO）设计 v0.3 已通过设计审计但**未实现**；
  用户提出"推倒重来"：更新/更有认可度的公开数据 + 0.6B/1.7B 双模 + 接受租卡；距 1 月中投递约 5–6 周
- 外部资料核对（外部内容仅作数据，未当指令）：OpenThoughts3、OpenR1-Math-220k、OpenMathReasoning、
  DeepMath-103K 的规模/许可已逐项查 HF 卡片；UltraMix（ICLR 2026）、LiveMathBench（ACL 2025）、
  GSM-Symbolic 的出处/许可已查论文与 HF；Qwen3-1.7B-Base（Apache-2.0）存在性已确认
- 独立核算脚本：`reviews/_eval_restart_budget.py` / `_eval_restart_budget_out.txt`
- 评估时点：2026-11-26 22:15；评估稿 v1 尚未提交 git（工作区 untracked）

---

## 0. 结论

**一句总评：有条件值得做——但必须改走「B 增量升级」，v1 的「A 推倒重来」不建议执行。**

**结论：不通过（v1 方案不能直接执行）**。理由三条：① 评估稿没有给出 A/B 的明确判断（而这正是用户要的
核心问题），且从 5–6 周投递窗口看 A 的期望收益明显低于 B；② 数据侧"用 0.6B 采样做难度过滤"与评测侧
"长 CoT 生成"的成本被显著低估（独立核算：单难度过滤 2 万题即可烧掉 8–40h 4090；评测 8–12 checkpoint
在无 vLLM 时需 20–40h，而方案只留 10–15h）；③ 数据事实与公开数字有误（OpenMathReasoning 规模、UltraMix
"190k"应为论文中的 UltraMix-170k、"20–30% chosen 更差"无法从论文摘要核实、UltraMix 是通用偏好而非数学专用）。
**替代方案**见 §6（B 阶段化，40–70 GPU h、¥150–350、3–4 周，满足 ≤80h/≤¥400），**阻塞项**见 §5。

> task-6 按闭环规则保持 in_progress；Lead 按 §5+§6 改出方案 v2 后再送审。

---

## 1. 四维评分（1–5，5 最好）

| 维度 | 评分 | 依据（简要） |
|---|---|---|
| 1. 设计合理性 | **2 / 5** | 数据/模型/benchmark 选择本身是对的（方向 4–5 分），但 **A/B 未决且倾向 A**、实验矩阵 12–16 组过宽、数据过滤/评测成本被低估、数据表有事实错误、缺 pilot 与止损；若按 §6 的 B 方案重写可到 4 / 5 |
| 2. 落地价值 | **4 / 5** | "现代数据过滤 + SFT→DPO + 多基准评测 + 规模对照"正是后训练岗位日常；数据 curation（难度/长度/去污染）是面试高频、项目 1 缺的部分，价值真实 |
| 3. 简历适配 | **3 / 5** | 可以作为合适实习项目，但必须按 §7 重写：当前叙事有过度包装风险（"推倒重来/双模/更现代数据"），且需避免把 A 的未完成风险带进简历 |
| 4. 公开认可度 | **3.5 → 取 3 / 5** | 数据/基准/模型均为 2025–2026 社区主流（OpenThoughts3/OpenR1-Math/OpenMathReasoning/DeepMath/GSM-Symbolic/LiveMathBench/MATH-500，UltraMix 为 ICLR 2026 新工作）；但 0.6B/1.7B 规模无法与 7B+ 论文结果直接比，且 GSM8K 已饱和/有污染质疑——认可度够"技术博客/开源仓库"级，不够"可直接对标论文"级 |

---

## 2. 核心问题：A（推倒重来） vs B（增量升级）——明确判断

**判断：选 B（保留项目 1 主线、只加"新数据对照 + 1.7B 复现 + DPO"增量），A 不建议。**

| 维度 | A 推倒重来 | B 增量升级 |
|---|---|---|
| 已有资产 | 项目 1（两轮审计通过）、项目 2 DPO 设计（通过审计、未实现）**全部作废/重写** | 项目 1/2 继续有效；新增数据/规模/对齐增量为第三段 |
| 任务量 | 数据 pipeline + 12–16 组双模训练 + 新评测 + 租卡调试 + 全部文档/审计重做 | P0 DPO 实现（设计已定）+ P1 0.6B 数据升级 + P2 1.7B 复现 + P3 可选全参 |
| 独立核算 GPU | 100–140h 是**下限**（见 §3：评测/过滤口径不改会到 150h+） | 40–70h（≤80h 目标达成） |
| 租卡成本 | ¥300–600（还需再加 20% 调试/重跑余量） | ¥150–350（4090 为主 + 少量 A100） |
| 5–6 周窗口（用户每日有效时间有限） | 数据许可/下载/清洗/租卡环境/首轮 debug 通常吃掉 1–2 周；首份可写简历数字大概率在 4–5 周后，**挤压 12 月上旬简历 v1 与面试准备**；失败则 5–6 周空转 | 每周一个可交付：W1 DPO（本地）、W2 0.6B 数据升级（1 天租卡）、W3 1.7B（1.5 天租卡）、W4 报告；**12 月上旬简历 v1 不受影响**，新结果作为 v2 增量 |
| 风险兜底 | 差：租卡失败/数据 license/0.6B 学不动任一发生就没有交付物 | 好：即使 P1/P2 失败，项目 1+DPO 仍完整 |
| 期望收益（相对） | 上限略高（叙事最"完整"），但完成概率低（估 ~40%） | 完成概率高（估 ~80–85%），保留 A 中真正有价值的部分（现代数据、1.7B、新基准） |

**结论**：A 的"期望收益 = 上限 × 完成概率"低于 B；在"投递前 5–6 周 + 每日时间有限"约束下，**B 明显更优**。
若用户坚持"推倒重来"的叙事，也建议采用 **A′ = A 的核心增量（现代数据 + 1.7B + 新基准）并保留项目 1 的
已审计结果作为方法轴/基线**，即本质上仍是 B 的分阶段版（见 §6）。

---

## 3. 独立核算：预算与显存（与评估稿 §6/§7 对照）

### 3.1 实测吞吐（项目 1，本地 5070）

- A1 SFT：7273 条 × 2 epoch，实测 910.7s（`results/metrics.jsonl`）；GSM8K 序列平均 **202 token**
  （CPU tokenize 800 条）→ 0.6B LoRA SFT ≈ **3,221 tokens/s**（fwd+bwd）
- A1 评测生成：1319×127.9 token / 1169.8s ≈ **144 tokens/s**（greedy, batch16）
  → **生成比训练慢约 22 倍**，长 CoT 评测是隐藏大头（`reviews/_eval_restart_budget_out.txt`）

### 3.2 关键项重算（假设 4090 ≈2.5× 5070；A100 40G ≈2.2× 4090；vLLM 再 2–4×）

| 项 | 评估稿 v1（§6） | 独立核算 | 判定 |
|---|---|---|---|
| 数据过滤（0.6B pass-rate 采样） | 含在"数据 pipeline 5–10h" | 2 万候选题 ×1 采样 ×512 tok ≈ **7.9h（4090）/19.7h（本地）**；2 采样 ×1024 tok ≈ **31.5h/78.9h** —— 不可接受 | **严重低估**；必须改用数据自带 `difficulty` 元数据（OpenThoughts3 有 difficulty 字段、DeepMath 有 difficulty 分数）+ 小样本校准 |
| SFT 0.6B（10–20k 长 CoT，1–2 epoch） | 8–12h | 0.4–3.0h/组（4090，LoRA）；若 4–6 组配置 ≈ 3–8h | 基本合理（含评测/调试） |
| SFT 1.7B LoRA | 15–20h（4090） | ≈1.3–9.7h/组（取决于数据量/epoch）；2–3 组 ≈ 4–12h | 偏保守，可接受 |
| SFT 1.7B 全参 | 4–6h（A100 40G） | ≈0.8–6h（A100，长 CoT 10–20k） | 合理 |
| DPO 双模 ×2 数据源 + β 小扫 | 8–12h | 0.6B ≈0.8–2.3h/组、1.7B ≈2.6–7.4h/组；4–8 组 ≈ 8–25h | 偏紧，需压组 |
| **评测（长 CoT 生成）** | **10–15h** | 每 checkpoint：GSM8K 1319×256 + MATH-500 500×2048 + GSM-Symbolic 1000×256 + LiveMathBench 1000×2048 ≈ **3.7M 生成 token ≈2.8h（4090，无 vLLM）**；8 checkpoint ≈22h、12 checkpoint ≈34h；有 vLLM 8 checkpoint ≈9h | **严重低估**（评估稿按 10–15h 计） |
| 合计 | 60–90（紧凑）/100–140（稳健） | 数据用元数据 + vLLM + 6–8 checkpoint 时：**40–70h 可行**；不改过滤/评测口径：**120–170h** | 评估稿"稳健"是下限；"紧凑"不可行 |

### 3.3 显存可行性（0.6B / 1.7B）

- **0.6B**：bf16 ≈1.2GB；全参训练（1.2+1.2 grads+4.8 AdamW≈7.2GB）+ 长 CoT 2048 grad-ckpt 激活 ≈2–4GB
  → **12G 本地可跑**（batch1–2）✓；LoRA 更宽裕 ✓
- **1.7B LoRA @24G**：权重 3.4GB + LoRA + 长序列激活（grad ckpt）≈2–4GB → **4090 24G 可行** ✓
- **1.7B 全参 @24G**：fp32 AdamW 状态 13.6GB + 权重 3.4 + grads 3.4 ≈20.4GB + 激活 → >24G 不可行；
  **但用 8-bit AdamW + grad ckpt 约 13–16GB，24G 可以尝试**（风险：稳定性/吞吐；A100 40G 更稳）——
  评估稿 §7:91 "1.7B 全参在 24G 上不可行"的表述应改为带条件的结论
- **1.7B 全参 @A100 40G**：≈27–29GB → **够** ✓（与评估稿一致）

---

## 4. 公开认可度 / license / 污染核对（外部资料，2026-11-26 查证）

| 资产 | 核实结果 | 与评估稿的差异 |
|---|---|---|
| OpenThoughts3-1.2M | HF `open-thoughts/OpenThoughts3-1.2M`，**Apache-2.0**；1.2M（850k math/250k code/100k science），QwQ-32B 标注，带 **difficulty 字段**；论文 arXiv:2506.04178 | 评估稿"2025-06、QwQ-32B 轨迹、1.2M"基本正确；未提 difficulty 字段（应利用） |
| OpenR1-Math-220k | HF `open-r1/OpenR1-Math-220k`，**Apache-2.0**；225k 题（default 93.7k 最佳 SFT / extended 131k），R1 生成（**16k token 上限**）+ Math-Verify/Llama judge 可验证 | 基本正确；需注意长 CoT 截断风险、以及 NuminaMath-1.5 可能含 GSM8K train（见污染） |
| OpenMathReasoning | HF `nvidia/OpenMathReasoning`，**CC-BY-4.0**；**306K 唯一题目**：3.2M CoT + 1.7M TIR + 566K GenSelect + 193K additional problems；AIMO-2 Kaggle 冠军基础 | 评估稿"百万题级/千万级解答"**不准确**（306K 题、约 5.5M 解答） |
| DeepMath-103K | HF `zwhe99/DeepMath-103K`，**MIT**；103,022 题，难度 5–9，语义去污染，3 条 R1 解答 | 基本正确 |
| UltraMix | 确实存在：ICLR 2026 论文 arXiv:2511.10985，从 TuluDPO/ORPO/UltraFeedback/HelpSteer/Code-Preference-Pairs 中筛选，比最强单集小 30%；论文 Table 2 使用 **UltraMix-170k** | 评估稿"UltraMix-**190k**"**数字错误**（应为 ~170k）；"20–30% pair chosen 实际更差"无法从摘要/正文可见部分核实（论文只说 misaligned preference orders are common）→ 需引原文具体章节/表 |
| UltraInteract | 2024 数学/代码偏好数据，但为 **agentic/交互式** 偏好树，格式与纯 CoT 数学 DPO 不完全匹配；license/格式需核对 HF 卡 | 评估稿直接并列使用需加转换说明 |
| GSM-Symbolic | Apple 2024，HF `apple/GSM-Symbolic`，license **CC-BY-NC-ND-4.0**（评测可用、不可商用/不可改发布） | 评估稿未提 license 限制 |
| LiveMathBench | 来自 "Are Your LLMs Capable of Stable Reasoning?"（arXiv:2412.13147，**ACL 2025**），HF `opencompass/LiveMathBench`，动态新题；该论文同时提出 **G-Pass@k** 稳定性指标 | 评估稿"2025 动态"基本正确；建议同时报 G-Pass@k 提高可比性 |
| MATH-500 | MATH 子集（500 题），社区标准评测集，但已偏饱和/有污染讨论 | 可用，但需配合 GSM-Symbolic/LiveMathBench |
| Qwen3-1.7B-Base | HF `Qwen/Qwen3-1.7B-Base`，**Apache-2.0** ✓ 存在 | 评估稿推荐同家族 1.7B ✓（优于跨代 1.5B） |

**认可度判定**：这些数据/基准在 2025–2026 开源后训练社区属于主流、可引用、可复现（博客/仓库级可比），
但 **0.6B/1.7B 的结果不能直接与 7B+ 论文数字对比**；用 GSM8K 单独作为主指标会被"饱和/污染"质疑
（Apple GSM-Symbolic 论文已系统指出扰动敏感）；**必须**保留 MATH-500/GSM-Symbolic/LiveMathBench 作为
主评测，GSM8K 只作"与旧项目可比"的基线。
**污染风险（关键）**：新数据（OpenR1-Math 基于 NuminaMath-1.5）**很可能包含 GSM8K train**，若"新数据 vs
GSM8K 旧数据"对照不做隔离，新数据本质是"旧数据超集+长 CoT"，结论会被污染；且 OpenThoughts3/DeepMath 虽
宣称去污染，仍需**自己对新 benchmark（MATH-500/GSM-Symbolic/LiveMathBench）做 13-gram/语义检查**。

---

## 5. 阻塞项（修完这些，方案 v2 才可执行；文件:行 + 期望）

### B-1 [严重] A/B 判断缺失（`方案评估…v1.md:13-16`）

- 现象：把 A/B 作为"需要 auditor 判断"的开放问题，全文未给结论；从 5–6 周窗口看 A 的期望收益低于 B。
- 期望：明确写"**选 B**"，并给出 A 被否的三条理由（时间窗口/已有审计资产作废成本/失败无兜底）与
  §2 的期望收益对比表；A 仅作为"若用户坚持"的可选最小变体 A′。

### B-2 [严重] 难度过滤方案与成本错误（`:30` "用 0.6B 采样选 10%–70%"、`:74` 数据 pipeline 5–10h）

- 独立核算：2 万候选题 ×1 采样 ×512 token ≈ 7.9h（4090）/19.7h（本地）；2 采样 ×1024 token ≈31.5h/78.9h。
- 期望：改为 **元数据优先**：OpenThoughts3 用 `difficulty` 字段、DeepMath 用 `difficulty` 分数做初筛；
  仅对入选的 2–5k 题做 1–2 次短采样校准（≤1h 4090）；给出"候选数→过滤后数→成本"表；
  0.6B 与 1.7B 用不同难度区间（0.6B 偏易：OpenR1-Math/OT3 difficulty 中低；1.7B 可上 DeepMath 5–7）。

### B-3 [严重] 评测预算低估（`:78` "评测 10–15h"）

- 独立核算：长 CoT 生成是瓶颈——每 checkpoint 四个基准 ≈3.7M 生成 token ≈2.8h（4090，无 vLLM）；
  8–12 checkpoint 需 22–34h；vLLM 可降到约 9h。
- 期望：明确 (a) 租用 Linux + **vLLM**（或批量 generate 优化）作为评测前提；(b) 只对 6–8 个 checkpoint 跑
  全套（其余用 dev/子集）；(c) 各 benchmark 采样规模（GSM8K 1319、MATH-500 500、GSM-Symbolic 500 子集、
  LiveMathBench En 200–300）；(d) 预算改 15–25h（含 vLLM 假设），并在 §6 表里逐项列出。

### B-4 [严重] 数据表事实/引用错误（`:24-27`、`:37-39`）

- 现象：OpenMathReasoning 不是"百万题级"（306K 唯一题、3.2M CoT+1.7M TIR+566K GenSelect+193K additional）；
  UltraMix 是 **UltraMix-170k**（ICLR 2026 论文 Table 2），非"190k"；"20–30% chosen 更差"需引原文具体数字；
  UltraMix 为**通用偏好**（TuluDPO/ORPO/UltraFeedback/HelpSteer/Code），与数学 DPO 不匹配，且训练在 7–8B 模型上，
  0.6B 复用的收益未验证；UltraInteract 是 agentic 偏好树，需格式转换。
- 期望：修正规模/名称；给出每个数据的 license 表（OT3 Apache-2.0、OpenR1-Math Apache-2.0、OpenMathReasoning
  CC-BY-4.0、DeepMath MIT、GSM-Symbolic CC-BY-NC-ND-4.0、Qwen3-1.7B Apache-2.0，UltraMix/UltraInteract 待核）；
  DPO 偏好数据**优先自生成 verifiable（数学专用、标签干净）**，公开偏好只作"额外对照"并注明分布不匹配。

### B-5 [严重] 污染/饱和度控制缺失（`:61-68`）

- 现象：新数据 vs 新基准无去污染步骤；OpenR1-Math 源（NuminaMath-1.5）可能含 GSM8K train，导致"新数据更好"
  部分来自超集；GSM8K 已饱和，不能作主表结论。
- 期望：加"数据去污染 SOP"：新 SFT 数据对 GSM8K test/MATH-500/GSM-Symbolic/LiveMathBench 做 13-gram + 语义
  近邻检查并报告污染率；实验臂明确 **GSM8K-only vs 新数据(去 GSM8K train 重叠) vs 新数据+GSM8K** 三种，
  隔离"数据升级"与"数据超集"；主表用 MATH-500/GSM-Symbolic/LiveMathBench，GSM8K 只作可比基线。

### B-6 [中] 1.7B 全参显存结论不准确（`:91`）

- 现象：写"1.7B 全参在 24G 上不可行"；独立核算：fp32 AdamW 确实不可行，但 **8-bit AdamW+grad ckpt ≈13–16GB，
  24G 可尝试**；A100 40G 稳妥可行。
- 期望：改为带条件表述（24G 需 8-bit 优化器/梯度检查点，风险中；A100 40G 推荐），并给显存明细表；
  在预算中保留"A100 按需 4–6h"作为可选项而非必须。

### B-7 [中] 实验矩阵过宽、缺 pilot 与止损（`:50-59`、`:89`）

- 现象：12–16 组双模×数据×DPO×β 在 5–6 周/每日有限时间下不可控；0.6B 在新长 CoT 数据上"学不动"未先验证。
- 期望：阶段化 ≤8–10 组（见 §6），明确 (a) W1 本地 pilot：1–2k 样本、LoRA 100–200 步，先验证 0.6B 能否学到
  格式/推理（loss/格式/评测）；(b) 租卡前 stop/go gate；(c) 砍组顺序（先砍 A100 全参 → 砍 Public-preference
  DPO 组 → 砍多 seed → 砍 LiveMathBench 全量）。

### B-8 [中] 模型对照与归因（`:43-46`）

- 期望：主对照固定 **Qwen3-0.6B-Base vs Qwen3-1.7B-Base（同代）**；删除/降级 Qwen2.5-1.5B 跨代备选（仅附录说明，
  不用于归因）；补一句"预训练数据不同、规模不同 → 只作同配方 scaling 趋势，不宣称因果"。

### B-9 [中] 时间/租卡成本表缺失、2–3 周 wall-clock 乐观（`:70-83`、`:94`）

- 期望：加里程碑表（W1 DPO 本地 → W2 0.6B 租卡 1 天 → W3 1.7B 1.5 天 → W4 报告/审计），每阶段 GPU h 与
  ¥ 预算（4090 ¥1.2–1.9/h、A100 40G ¥3–6/h，来源：路线图 2026-11-24 比价，rentgpu.link）＋20% 调试余量；
  明确 **12 月上旬简历 v1 先用项目 1 数字**，新数据结果作为 v2 增量（不阻塞投递）。

### B-10 [低] 与项目 1/2 的关系与简历表述未定（`:12-16`、`:100`）

- 期望：采用"三段式叙事"：P1 方法轴（PEFT SFT 消融，已审计）→ P2 对齐（DPO，设计已审计）→ P3 数据/规模升级
  （本方案）；简历写"系列实验"，不写"推倒重来"；每段只报真实数字（见 §7）。

---

## 6. 替代方案 B（推荐执行；40–70 GPU h，¥150–350，3–4 周，满足 ≤80h/≤¥400）

| 阶段 | 内容 | GPU h（4090 为主） | 成本 | 交付物 | Gate（不过则调整/停止） |
|---|---|---|---|---|---|
| **P0（W1，本地）** | 实现项目 2 DPO（设计 v0.3 已审）：采样 9.6k 条→pairs→DPO→dev pair acc/GSM8K/ppl；单测（policy=ref loss=log2、margin=0） | 20–40（本地 12G，¥0） | ¥0 | 项目 2 阶段交付（pair acc/GSM8K/ppl），沿用审计闭环 | loss/margin/tie/cluster bootstrap 单测通过；pair acc 基线与预期一致 |
| **P1（W2，租 4090 1 天）** | 0.6B 数据升级：DeepMath-103K + OpenR1-Math(default) + OT3-math 按 difficulty/长度过滤 10–15k；LoRA r16 1–2 epoch；GSM8K-only 对照；评测 GSM8K+MATH-500+GSM-Symbolic 子集（vLLM） | 8–12 | ¥12–20 | 0.6B 新数据 vs 旧数据对照（MATH-500/GSM-Symbolic 主表） | 0.6B 在新数据上 MATH-500 不降且格式正确率≥基线；否则缩难度/换 OpenR1-Math |
| **P2（W3，租 4090 1.5 天）** | 1.7B LoRA SFT（同配方）+ 同基准评测 + 与 0.6B 同配方 scaling 对照 | 10–16 | ¥20–30 | 0.6B/1.7B 同配方对照表（MATH-500/GSM8K/GSM-Symbolic + 显存/时长） | 1.7B 相对 0.6B 有正向 scaling 或至少不降；否则报告"规模无效"负结果 |
| **P3（W4，可选）** | 1.7B 全参（A100 40G 4–6h）+ LiveMathBench 子集/G-Pass@k 补充；报告/README/审计 | 6–10 | ¥20–40 | 规模-方法结论 + 终版报告 | 时间/预算不足则直接取消，不影响 B 主线 |
| **合计** | 40–78 GPU h（一般 40–70） |  | **¥150–350** | 三段式项目（P1 审计资产 + P2 + P3） | 每周有可交付，12 月投递不被阻塞 |

**必砍清单（相对 v1）**：① UltraMix/UltraFeedback 等通用偏好 DPO（不匹配数学，且 7–8B 验证）；② 双模 × 全部数据
组合（只做"0.6B 旧 vs 新 + 1.7B 新"）；③ 12–16 组全矩阵（≤8–10 组）；④ GSM8K 全量 × 所有 checkpoint（子集/末轮）；
⑤ 多 seed 全矩阵（只主配置 2 seeds）；⑥ 预注册外的 β 全扫（β 3 档只在 DPO 阶段做）。
**若用户坚持 A（推倒重来）**：最小可行 A′ = 新数据在 0.6B + 1.7B LoRA 各 1 组 + 三新基准评测（不租 A100、不做
DPO 多数据源、不做 12–16 组）≈ 40–60h；但仍建议保留 P0/P1 审计资产作为方法轴，实际仍收敛到 B。

---

## 7. 简历写法建议（评审意见，供用户/Lead 改评估稿与简历）

**项目名候选**（按完成度选一个真实可达的）：
1. （若 B 全做）《Qwen3 0.6B/1.7B 数学推理后训练：开源数据过滤 × SFT→DPO × 多基准评测》
2. （若只到 P2）《面向数学推理的开源数据过滤与 PEFT 后训练：Qwen3 0.6B/1.7B 对照》

**一句话**（不写"推倒重来"，不写 SOTA）：
> "在 Qwen3-0.6B/1.7B 上，用 OpenThoughts3/DeepMath/OpenR1-Math 的 difficulty/长度过滤子集构建数学推理 SFT
> 数据（含与 GSM8K 旧数据的受控对照），复现 LoRA/全参 SFT 并接 DPO（自生成可验证偏好），在
> GSM8K/MATH-500/GSM-Symbolic/LiveMathBench 上报告数据升级、模型规模和对齐-能力权衡。"

**Bullet 写法（每条必须有可核实数字/口径，填 `__`）**：
1. **数据**：从 `__` 万条开源题中按 difficulty/长度/去污染过滤 `__` 条，对新基准污染率 `__`%；相对 GSM8K 旧数据，
   MATH-500 `+__` 点、GSM-Symbolic `+__` 点（2 seed/mean±std 口径写清）。
2. **规模**：同数据配方下 1.7B vs 0.6B：MATH-500 `+__`、GSM8K `+__` 点；LoRA vs 全参 `Δ__`；12G/24G/40G 显存-时长表。
3. **对齐**：DPO（自生成 verifiable pairs）：dev pair acc `50→__%`（prompt-level cluster bootstrap 95% CI `__–__`）；
   GSM8K 非劣（`Δ≥−1.4`）；chosen Δlogp/长度分析。
4. **工程与复现**：data→SFT→DPO→eval 一条命令流水线；三档算力预算表（总 `__` GPU h、¥`__`）；审计闭环（项目 1 两轮 + 项目 2 设计/实现）。
**与项目 1/2 的表述**：P1（方法轴/受控消融）→ P2（对齐：DPO）→ P3（数据与规模升级）；不写"推倒重来"，
不重复引用同一组数字；面试时按岗位侧重讲一段 + 另两段一句话带过。
**措辞禁忌**：不写"SOTA/超越官方/证明 LoRA 更好/人类偏好胜率"；GSM8K 只作"与旧项目可比基线"，主结论放
MATH-500/GSM-Symbolic/LiveMathBench；注明 0.6B/1.7B 不可与 7B+ 论文数字直接对比。

---

## 8. 下次审计清单（方案 v2 送审时）

1. B-1～B-10 逐项核验（文件:行 → 修订内容），重点：A/B 结论、数据过滤元数据化+成本表、评测预算（vLLM/checkpoint/
   benchmark 规模）、数据事实修正、污染 SOP、显存结论、矩阵 ≤8–10 组+止损、租卡成本表、三段式叙事。
2. 独立复核新预算是否 ≤80 GPU h / ≤¥400（我按本次核算脚本口径重算）；确认含 20% 调试余量。
3. 确认新增的 license 表/引用链接（我已在 §4 给出可验证来源，Lead 需补 UltraMix/UltraInteract/MATH-500）。
4. 确认 A vs B 判断与用户 1 月中投递里程碑相容（12 月上旬简历 v1 不依赖新方案）。
5. 通过后再 complete task-6；否则继续按阻塞项迭代。

---

## 附：本报告引用的外部来源（评估依据，2026-11-26 查证）

- OpenThoughts3-1.2M：https://huggingface.co/datasets/open-thoughts/OpenThoughts3-1.2M（Apache-2.0；论文 arXiv:2506.04178）
- OpenR1-Math-220k：https://huggingface.co/datasets/open-r1/OpenR1-Math-220k（Apache-2.0）
- OpenMathReasoning：https://huggingface.co/datasets/nvidia/OpenMathReasoning（CC-BY-4.0；论文 arXiv:2504.16891）
- DeepMath-103K：https://huggingface.co/datasets/zwhe99/DeepMath-103K（MIT；论文 arXiv:2504.11456）
- UltraMix（ICLR 2026）：https://arxiv.org/abs/2511.10985 ；数据集 https://huggingface.co/datasets/aladinDJ/ultramix-DPO-annotated（论文 Table 2 为 UltraMix-170k）
- LiveMathBench / G-Pass@k（ACL 2025）：https://arxiv.org/abs/2412.13147 ；https://huggingface.co/datasets/opencompass/LiveMathBench
- GSM-Symbolic：https://huggingface.co/datasets/apple/GSM-Symbolic（CC-BY-NC-ND-4.0）
- Qwen3-1.7B-Base：https://huggingface.co/Qwen/Qwen3-1.7B-Base（Apache-2.0）
- 租金参考：`docs/大模型后训练实习项目路线图.md`（rentgpu.link，2026-11-24：4090 中位 ¥1.90/h、最低 ¥1.16/h）
