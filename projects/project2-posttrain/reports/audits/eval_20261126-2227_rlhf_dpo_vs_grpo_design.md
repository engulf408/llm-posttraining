# 评估报告（设计审计）：RLHF 对比 DPO vs GRPO v0.1（2026-11-26 22:27）

- 审计人：审核智能体（纯设计评审 + 项目 1 实测吞吐独立核算，未跑 GPU）
- 审计对象：`docs/RLHF对比_DPO_vs_GRPO_v0.1.md`（90 行；工作区 untracked，行号按当前版本）
- 上游资产：项目 1（两轮审计通过）、项目 2 DPO 设计 v0.3（设计审计通过）、方案 v3（B 增量，终审通过）
- 用户新要求：RLHF 部分 **DPO + GRPO 对比**（此前"只用 DPO、不用 GRPO"）——本设计是新增臂，不推翻已有设计 ✓
- 独立核算：`reviews/_rlhf_compare_budget_out.txt`（本报告引用的 token/小时/零方差数字）

---

## 0. 结论

**不通过（设计稿 v0.1 需修订；方向本身"有条件值得做"）**：对比思路（同 SFT 起点/同题池/同规则 reward、
等样本/等算力两档）方向正确、价值高，且"先 0.6B 跑通再决定 1.7B"的止损意识在；但当前协议**不可执行/不完全公平**：
① 等样本 1M token 与 300 步自相矛盾（按 batch 8×G=8×avg_len 150–250 估算，300 步 = **2.5–4.9M** 生成 token，
1M token 只够 **61–122 步**）；② GRPO 的 dynamic sampling/pass-rate 过滤会让两臂 prompt 分布不同，且 A1 的
zero-variance 实测预期仅 **≈0.9%**（P(all correct)=0.5368⁸≈0.69%、P(all wrong)≈0.21%），"60% 阈值"不会触发；
③ 缺 continued-SFT/BC、GRPO-no-KL、DPO 迭代等归因对照；④ R1 12–20h 装不下"2 seeds×2 臂×2 协议"，
pass@k 评测（GSM8K pass@8≈2.1M token≈1.6h/checkpoint/臂）未计入 12–15h 评测行；⑤ W3–W4 从零手写 GRPO
+ 两臂 × 两协议 + 1.7B，在"每日有效时间有限 + 5–6 周投递"下风险过高，止损粒度不够。
**替代/砍法**见 §5（0.6B 单协议 + BC 对照 + 1.7B GRPO 默认取消 → 48–68h、¥≤140、W4 完成），据此可"有条件通过"。

**四维评分（1–5）**：设计合理性 **2**、落地价值 **4**、简历适配 **3**、公开认可度 **3**（详见 §4）。
**总评：值得做，但有条件**——收窄到 0.6B 单协议 + 补齐公平性对照后可做；当前 v0.1 直接执行不建议。

> task-7 保持 in_progress；Lead 按 §3 改出 v0.2 后复审，通过后再开始 P0 实现（P0 仍先做 DPO 单测/数据 pipeline）。

---

## 1. 公平性分析（用户指定重点 1）

**成立的部分**：同起点（0.6B=A1；1.7B=同一 SFT checkpoint）✓；同题池（GSM8K train 1k prompts，不含 dev/test）✓；
同规则 reward（严格 `####` 数字判对错，不引入额外 RM）✓；DPO/GRPO 都可用同一 ref（冻结 SFT）✓。

**不成立/缺失的部分**：
1. **等样本口径不可执行（`v0.1:30` vs `:45`）**：设计写"D PO 8 samples/prompt×1k ≈1M 生成 token"、"GRPO G=8×1k
   prompt×若干轮按采样预算截断"，同时 R1 行写"GRPO 300 步、batch 8 prompt/step"。独立核算：batch 8 prompt/step ×
   G=8 × avg_len 150–250 token = 9.6k–16k token/step → 300 步 = **2.5–4.9M** 生成 token，不是 1M；反推 1M token
   ≈ **61–122 步**（1000 prompts ×8 条覆盖一轮约 1.2–2.4M token）。必须把"等样本"落到明确步数/轮次表。
2. **等算力口径模糊（`:31`）**："各给相同 GPU 小时（如 6h/臂）"未说明是否包含 **DPO 的离线数据生成**（采样 8k 条
   约 2–4h 本地/1–2h 4090）与评测。若 GRPO 计 rollout 而 DPO 不计数据生成，则对 DPO 有利、结论失真。
   建议预注册两种口径并分开报告：(a) **端到端等算力**（数据生成+训练，不含评测）；(b) **训练期等算力**（数据已给）。
3. **prompt 集/难度过滤不对称（`:27` vs `:32`）**：两臂名义同 1k prompts，但 GRPO 在 zero-var>60% 时用
   DAPO dynamic sampling 丢组、或按 SFT pass_rate 0.2–0.8 过滤 prompt（dev 200 统计）；DPO 臂的 pair 构造没有
   同样的 band 过滤 → 实际 prompt 分布不同，"同题池"名存实亡。若过滤，**两臂必须用同一过滤后 prompt 集**，
   并报告过滤前后两套结果。
4. **KL/偏离未对齐报告**：GRPO 有显式 KL（k3, 0.02）；DPO 的 KL 隐含在 β=0.1 与离线数据中。公平比较应报告
   **两臂的 KL(πθ‖πref) 或其代理**（如 dev prompts 上采样 log-ratio 均值）、两者在相同 KL 预算下的 pass@1，
   否则 β 与 KL 系数无法等价，结论易被面试官质疑。
5. **缺关键对照（用户问题 1）**：
   - **continued SFT / BC-on-correct**：两臂都从 SFT 起点多训了若干步；没有"同 prompt、同生成长度、只用正确样本做
     CE"的对照，无法把"online RL 的增益"与"多训/多看好数据"分开——这是本设计最大的归因缺口（DPO v0.3 已有
     E0b，这里必须补一个共用 BC 臂）。
   - **GRPO 无 KL**：可选消融（1 组）——验证 KL 项对稳定性/长度的影响；成本小、面试可讲。
   - **DPO 迭代/刷新（on-policy DPO）**：至少讨论或 1 组小规模（用 GRPO rollout 的数据重训 DPO），否则
     "DPO vs GRPO" 实际是"离线 vs 在线 + 数据量 + 优化目标"多变量混合。
6. **reward 语义**：同为"答案正确性"，但 DPO 用**离线 pair 的相对偏好**（且 format-matched 只保留双 `####` 样本），
   GRPO 用**在线 0/1 绝对 reward**（格式错误也拿 0）；两臂对"格式错误/无 ####"样本的处理不对称，需在数据/奖励
   规则里显式对齐（如两臂都用"严格 #### 且答案对=1，否则 0"，并报告格式错误率）。

---

## 2. 方法正确性（用户指定重点 2）

- **GRPO 超参基本合理**：G=8、PPO-clip 0.2、KL k3 系数 0.02、lr 1e-5（与 §1 的 5e-6~2e-5 一致）、300 步、batch 8
  prompt/step，均属常见范围 ✓。**但缺实现规格**：rollout 的 max_new_tokens/温度/top_p、clip 是 token 级还是序列级、
  KL k3 的具体公式、reward 对格式错误的处理、1.7B rollout 的批大小/KV 显存（估算：28 层×8 KV heads×128 dim×
  bf16，64 seq×512 token ≈ **3.5GB** KV，不含 3.4GB 权重与训练激活 → 24G 需 batch 1–4 prompt/step 或 vLLM）。
- **DPO 超参**：β=0.1、ref=冻结 SFT 与 v0.3 一致 ✓；但 lr/epochs/pairs/早停等需明确"沿用 v0.3 配置"，且等算力臂
  允许的额外 epochs 要预注册（避免 DPO 用剩余算力多训）。
- **零方差处理有偏差风险**：A1（GSM8K 54%）下 P(all correct, G=8)≈**0.69%**、P(all wrong)≈**0.21%**，
  zero-variance ≈**0.9%**；1.7B（若 60–70%）约 **1.7–5.8%**。因此 **"若 >60% 才启用 dynamic sampling" 的触发条件
  基本不会发生**，这个风险描述与阈值需重写；若改用 pass_rate 0.2–0.8 过滤，则引入**选择偏差 + 两臂分布不一致**
  （见 §1-3），且 dev 200 估 per-prompt pass rate 的噪声大（G=8 时 SE≈0.15–0.18）。建议：先实测 zero-var 比例与
  per-prompt pass_rate（本地/4090 便宜），若要做过滤，**两臂共用同一过滤集**并报告过滤前后；DAPO sampling 仅作
  可选消融并记录被丢弃组分布。
- **缺失记录**：entropy、KL 曲线、clip fraction、grad norm、reward 方差、长度分布（设计 §4 已列大部分 ✓，
  但"稳定性/NaN/长度膨胀"判据需给阈值与早停规则）。
- **DPO 与 GRPO 的 ref 必须同一个 SFT**：设计写了 ✓（1.7B 需明确是 P2 LoRA 还是 P3 全参 checkpoint，见 §3-G7）。

---

## 3. 阻塞项（必须修，文件:行 + 期望）

### G1 [严重] 等样本/等算力协议不可执行、口径不明确

- 位置：`v0.1:30-31`、`:45-46`、`:48`。
- 现象：1M token 与 300 步矛盾（核算见 §1-1：300 步 = 2.5–4.9M token；1M ≈61–122 步）；等算力未说明是否含 DPO
  数据生成与评测；R1 12–20h 与 R2 10–18h 未拆到"每臂/每协议/每 seed"。
- 期望：给一张**可执行预算表**（协议 × 臂 × 训练步/轮 × unique generated tokens × 训练 tokens/updates ×
  GPU h × 是否含数据生成/评测），并预注册：
  - 等样本 = **unique generated tokens**（两臂各 1.0–1.2M；GRPO≈100 步 @batch8×G=8×len≈150 需注明）；
  - 等算力 = **端到端 GPU h（数据生成+训练，不含评测）**，如 6h/臂；DPO 的数据生成 1–2h 必须计入（否则对 GRPO 不公）；
  - 评测（pass@1/pass@k）单独计时、两臂相同。

### G2 [严重] prompt 集与过滤不对称 + zero-variance 阈值错误

- 位置：`:27`、`:32`、`:78`。
- 现象：GRPO 的动态采样/0.2–0.8 pass_rate 过滤 vs DPO 无过滤 → 分布不同；A1 54% 时 zero-var≈0.9%，60% 阈值不触发；
  dev 200 估计 per-prompt pass rate 噪声大。
- 期望：两臂固定同一 1k prompt 全集；若要过滤，**同一 band 同时用于两臂**，报告过滤前后；先实测 zero-var
  （预期 ~1%，1.7B ~2–6%），把 dynamic sampling 写成"可选消融"，记录被丢弃组的难度分布；删掉/改正 60% 阈值。

### G3 [严重] 关键归因对照缺失

- 位置：`:38-48`（矩阵）、`:86`（设计自问）。
- 期望：至少新增 **BC/continued-SFT 对照**（0.6B，同 1k prompt、同生成长度/正确样本、同预算，约 2–3h），
  否则无法归因 online RL vs 额外训练/数据；把 **GRPO-no-KL** 列 1 组可选消融；对 **DPO 迭代/refresh** 至少在
  讨论中说明（若预算允许做 1 组小规模）。

### G4 [中] GRPO/DPO 实现规格与显存预算不足

- 位置：`:19`、`:45`、`:52`。
- 期望：补参数表——rollout max_new_tokens/温度/top_p、clip token/sequence、KL k3 公式、reward 格式错误处理、
  batch/rollout 批大小、grad ckpt；1.7B rollout 显存表（KV≈3.5GB/64 seq×512 tok + 权重 3.4GB + 训练激活，
  24G 需 batch 1–4 prompt/step 或 vLLM）；DPO 明确"沿用 v0.3 配置"（β=0.1、lr、epochs、pair 数）。

### G5 [中] 预算/统计冲突：R1 装不下 2 seeds×2 臂×2 协议；pass@k 评测未计入

- 位置：`:45-48`、`:62`、`:47`。
- 现象：§4 写"主配置 2 seeds（0.6B 的 DPO/GRPO 各一）"——若 2 seeds × 2 臂 × 2 协议，仅 0.6B GRPO 就要 4×3–6h
  = 12–24h，已超 R1 的 12–20h；pass@k（GSM8K pass@8：1319×8≈1.06万次生成≈2.1M token≈**1.6h/checkpoint/臂**，
  4090）未计入评测 12–15h；总 52–81h×1.2=62–97h 与方案 v3 承诺的 **≤80h** 冲突。
- 期望：明确 seed 数（建议 1 seed 主对比 + 关键差异 2 seeds 或 bootstrap 配对提示）；给含 pass@k 的评测小时表
  （建议 pass@k 只在 0.6B 两臂各 1–2 个最终 checkpoint 上跑）；把 62–97h 标为"相对 v3 ≤80h 的放宽上限（需用户确认）"，
  或按 §5 砍到 ≤80h。

### G6 [中] W3–W4 工程/时间风险与止损粒度

- 位置：`:45-46`、`:51`、`:82`。
- 现象：从零手写 GRPO（rollout/组优势/clip/KL）+ 两臂 × 两协议 + 1.7B 全塞 W3–W4，用户每日有效时间有限；
  止损仅"训不稳→降 KL/缩 G/写失败分析/砍 1.7B GRPO"，没有"GRPO 未按期跑通"的自动降级条件。
- 期望：GRPO 实现前置到 W2 末（与 P1 并行），W3 末设 **100 步 gate**（loss/reward/zero-var/KL/长度正常）；
  未过则自动降级为"只做 0.6B 等算力单协议 + GRPO 失败分析"；**1.7B GRPO 默认取消**（仅在 0.6B 对比按期完成且
  有余量时触发）；W3–W4 时间表按"每周 ≤X 小时租用+实现"写。

### G7 [低] 1.7B 起点 artifact/训练方式不明

- 位置：`:9`、`:26`。
- 现象：写"1.7B 用 P3 训出的 SFT checkpoint"，但 v3 中 P2=1.7B LoRA SFT、P3=1.7B 全参（可选/默认取消）；
  DPO/GRPO 在 1.7B 上继续 LoRA 还是全参、ref 定义、是否 merge 未写。
- 期望：写明 checkpoint 路径（P2 或 P3）、训练方式（LoRA/全参）、ref=同一 SFT、eval 合并方式。

### G8 [低] 结论边界与 pass@k 定义

- 位置：`:58`、`:66-71`。
- 期望：pass@k 写清 k/温度/采样数（如 k=4/8，T=0.8，n=k 次采样）；补"不写 RLHF 方法普遍结论/DPO 等价 RLHF"；
  统计段写清 2 seeds 的承担对象与 CI 方法（prompt 级 cluster bootstrap）；结论限定 0.6B/GSM8K/规则 reward/单卡。

---

## 4. 四维评分与判断

| 维度 | 评分 | 依据 |
|---|---|---|
| 设计合理性 | **2 / 5** | 方向对，但等样本/等算力不可执行、prompt 过滤不对称、zero-var 阈值错误、缺归因对照、预算与 seed 冲突；按 §5 收窄后可到 4 |
| 落地价值 | **4 / 5** | DPO vs GRPO 同起点对比是 RLHF/后训练岗位高频话题；手写 GRPO（rollout/优势/clip/KL）+ 稳定性分析能显著加分；比"只做 DPO"更有区分度 |
| 简历适配 | **3 / 5** | 可写，但必须按 §6 的界限写（等算力、CI、负结果也算）；当前设计有"方法全面对比"的过度包装风险 |
| 公开认可度 | **3 / 5** | DPO/GRPO/DAPO 都是 2024–2025 主流方法，对比话题被认可；但 0.6B/1.7B + GSM8K + 规则 reward 的结果外部可比性有限（博客/开源仓库级，非论文级），GSM8K 饱和需注明 |

**值得做吗（用户问题 4）**：**值得做，但有条件**——用户已明确要求同时做 DPO 与 GRPO，做成"同起点/同题池/
同 reward/等算力"的 0.6B 对比 + 失败分析，是简历加分项；但按当前 v0.1 的范围（双模×两协议×2 seeds）
不建议执行，应走 §5 的收窄版。

---

## 5. 替代/砍法建议（推荐执行，≤80h/≤¥250；满足 v3 原承诺）

| 方案 | 内容 | 新增租用 GPU h | 时间 | 风险 |
|---|---|---|---|---|
| **推荐（S）** | 0.6B only：DPO vs GRPO **单协议（等算力 6h/臂，含 DPO 数据生成）** + 等样本（1M token）作副表；加 **BC/continued-SFT 对照**（2–3h）；pass@k 只在两臂最终 checkpoint 跑；GRPO-no-KL 可选 1 组 | **R1′ 10–14h**（DPO 1–2 + GRPO 3–6×2协议≈6–12 + BC 2–3 + eval 3–4，压缩后约 10–14） | W3 GRPO 实现/100 步 pilot + W4 正式 0.6B + 报告；**1.7B GRPO 默认取消** | 低-中：总 v3 30–43 + 10–14 = **40–57h ×1.2=48–68h ≤80**、成本 ¥≤140 ✓ |
| 折中（M） | 0.6B 两协议 + 1.7B **DPO vs GRPO 只做等算力单协议、1 seed、pass@1** | R1 12–18 + R2 8–12 = 20–30h → v3 30–43 + 20–30 = 50–73h ×1.2=60–88h | W3–W4 很紧 | 中：略超 80h，需用户接受 ≤100h |
| 纯 DPO + 失败分析（保守） | 只做 DPO（v3 已通过）+ 用 1–2 天做 GRPO 100 步 pilot/失败分析（不承诺完整对比） | 2–4h | W3 内 | 低：保投递，但"对比"叙事弱 |

**必砍**：① 1.7B GRPO（默认砍，省 10–18h）；② 等样本/等算力两套都做且各 2 seeds（砍为 1 seed 主对比 + 关键
对照 2 seeds）；③ pass@k 全 checkpoint（只最终 2 个 checkpoint）；④ GRPO-no-KL 只在推荐方案可选；
⑤ 不加 MATH-500 全量到每臂（只最终 checkpoint）。

**时间重排（推荐）**：W1 P0（DPO 最小交付，本地）→ W2 P1（数据升级）+ GRPO 实现/100 步 pilot（本地 0.6B
12G 可跑；rollout 用 batch 4 prompt×G=8 或先 G=4）→ W3 R1′ 正式 0.6B 对比（租 1–1.5 天）→ W4 报告/审计；
W5 缓冲（1.7B GRPO/补充实验仅在有余量时）；**12 月上旬简历 v1 仍用项目 1 数字，不依赖本对比**。

---

## 6. 简历/叙事建议（用户问题 4）

- 项目名（若做 0.6B 对比）：**《Qwen3-0.6B 上 DPO 与 GRPO 的 RLHF 方法对比：同起点/同题池/同规则 reward 的等算力实验》**
  （不要写成"RLHF 全面对比/双模"）。
- bullet（每条必须有可核实口径）：
  1. 在同一 SFT 起点上实现 DPO（离线偏好，β 预注册）与手写 GRPO（G=8、组内归一化优势、PPO-clip 0.2、k3-KL 0.02），
     在**等算力 X GPU h**与**等样本 Y 生成 token**两档下对比 GSM8K pass@1/pass@4（T=0.8，n=k）；
  2. 实测 GRPO zero-variance 组 **__%**（预期 ~1%）、熵/KL/长度曲线；DPO chosen Δlogp **__**；BC 对照差 **__**；
  3. 结论：在本设定（0.6B/1.7B、GSM8K、规则 reward、单卡）下，**__**（给出数据效率/算力/稳定性三维选型建议）。
- 禁忌：不写"SOTA/GRPO 一定更好/DPO 等价 RLHF"；不写"通用结论"；pass@k 必须带 k/温度/采样数；负结果要如实写"未观察到显著差异"或"GRPO 在该设定下不稳"。
- 与项目 1/2/方案 v3 的关系：P1 方法轴 → P2 DPO 对齐 → P3 数据/规模升级 → **R 对比（本设计）**；
  简历按岗位选 2–3 段写，不重复同一组数字。

---

## 7. 下次复审清单（v0.2）

1. G1：等样本/等算力可执行表（步数/轮次、生成 token、训练 token/updates、GPU h、是否含数据生成/评测）。
2. G2：两臂同一 prompt set/过滤；zero-var 实测口径与阈值改正；dynamic sampling 降为可选消融。
3. G3：BC/continued-SFT 对照 + GRPO-no-KL（可选）+ DPO 迭代讨论。
4. G4：GRPO/DPO 参数表 + 1.7B rollout 显存/批大小 + v0.3 超参对照。
5. G5：seed/评测/pass@k 预算表；62–97h 与 ≤80h 的关系明确（放宽需用户确认或按 §5 砍）。
6. G6：W2 末 GRPO 实现前置 + W3 末 100 步 gate + 1.7B GRPO 默认取消/自动降级条件。
7. G7/G8：1.7B 起点 artifact/训练方式/ref；结论边界、pass@k 定义、统计承担。
8. 抽查是否引入新矛盾（预算数字在 §3/§4 一致）；确认不推翻项目 2 DPO v0.3 与方案 v3 已通过内容。

---

## 8. 独立核算附录（供 v0.2 引用）

| 项 | 数值 | 说明 |
|---|---|---|
| v3 默认租用（P3 取消） | 30–43h | 方案 v3 §6 |
| + R1 12–20 + R2 10–18 | **52–81h** → ×1.2 = **62–97h** | 与 v0.1 合计一致；超 v3 ≤80h 承诺 |
| 成本 | ¥74.9–184.7（62–97h × ¥1.2–1.9） | ≤¥250 ✓ |
| A1 zero-variance（G=8, pass@1=53.68%） | P(all correct)≈0.69% + P(all wrong)≈0.21% ≈ **0.9%** | "60% 阈值"不会触发 |
| GRPO 0.6B 生成 token/步 | 8 prompt ×G=8×len 150–250 ≈ 9.6k–16k | 300 步 = 2.5–4.9M；1M≈61–122 步 |
| GRPO 0.6B rollout 时间（4090，HF generate，360 tok/s） | 3–6h 量级（2.5–4.9M token） | 与设计 3–6h 基本吻合（未含训练/评测） |
| GRPO 1.7B rollout | 1.7B 生成约 0.6B 的 1/2.5–1/3 → 8–15h 量级 | 与设计一致；需 vLLM/小 batch |
| pass@8 评测（GSM8K 1319×8） | ≈2.1M token ≈1.6h/checkpoint/臂（4090） | 未计入 v0.1 的 12–15h 评测行 |
| 1.7B rollout KV cache（64 seq×512 tok，bf16） | ≈3.5GB（+权重 3.4GB+训练激活） | 24G 需 batch 1–4 prompt/step 或 vLLM |
