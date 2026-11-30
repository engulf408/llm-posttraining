# 评估报告（复审）：项目 2.0 设计 v0.2（2026-11-27 21:05）

- 复审人：审核智能体（设计/数字核对，未跑 GPU；用户已要求暂停实验/租卡，本报告只做设计审计）
- 复审对象：`docs/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.2.md`（142 行；工作区 untracked）
- 范围：**只核 v0.1 的 E1–E10 + 是否引入新问题 + Lead 提出的 5 个判断问题**
- 上游：项目 1（两轮审过）、DPO v0.3（审过）、RLHF v0.2（审过）、方案 v3（终审通过）

---

## 0. 结论

**不通过（v0.2 基本达标，剩 3 个中等 + 3 个低阻塞项，预计一轮可过）**。E1–E10 全部落实、方向与收窄后的 S 方案
合理；但仍有 3 个会直接影响 Phase B 有效性/预算口径的问题需修：
① **RLHF 1k prompt 的难度与 zero-variance 未预注册**——新数据（OT3/DeepMath，难）上 SFT 通过率可能偏低，
G=8 全错组比例可能高，GRPO/PPO 信号弱甚至训不动（这是 Phase B 最大未知数）；
② **RLHF dev 150 太窄**（SE≈4.1%），用于"dev pass@1 最高"选 checkpoint 会选到幸运点，建议 ≥300 题或改为
"固定预算末步"为主、dev 只用于 gate；
③ **新数据 reward 的可验证性规范缺失**（OT3 `\boxed{}`/DeepMath `final_answer`/非数值题），需 per-dataset extractor +
verifier 覆盖率门槛，否则规则 reward 带噪。
另预算表把"评测 12–15h"漏出合计（36–49→实际 **46–62h×1.2=55–74h**，仍 ≤80h）、数据五路切分/存储/PPO gate 数值化/
A6 token-match 语义几处小修。
**四维评分**：设计合理性 **4/5**、落地价值 **4/5**、简历适配 **3/5**、公开认可度 **3/5**；
**总评：值得做（有条件）**——修掉 N1–N3 即可通过并开始 P0 本地数据/单测，等用户开算力再租卡。

> task-8 保持 in_progress；v0.3 送审后只核 N1–N6 + 是否引入新问题。

---

## 1. E1–E10 逐项核验（全部落实 ✓）

| # | 问题 | v0.2 修订 | 核验 |
|---|---|---|---|
| E1 | selection 200/winner's curse/MATH-500 泄漏 | §1/§3：300 题（SE≈2.9）+ 配对 McNemar/paired bootstrap；删 MATH-500 tie-break；先移除再切分+跨库去重+13-gram/语义；selection 数字只附录 | ✅ 方向正确；300+paired 对"选工程最优"够用（见 §3-N1 备注） |
| E2 | Phase B 用 GSM8K、缺 dev/选点 | §1/§4：主线改新数据 1k prompt（OT3/DeepMath 可验证）+ RLHF dev 150 + 预注册选点（dev pass@1 最高、同分取早 step、禁用 test）；GSM8K 作附录 | ✅ 与"新数据主线"一致；防 test 泄漏的规则成立（但 dev 噪声见 N2、难度见 N1） |
| E3 | PPO 稀疏 reward/实现/gate | §4：共享 backbone + scalar value head；DPO/GRPO 先跑；100 步 gate 数值（value loss↓≥30%、EV≥0.10、reward 不降、熵>0.5×初始、长度<2×SFT、pass@1 不崩）；失败降级负结果 | ✅ 现实可行（EV≥0.10 对 0/1 reward 可达）；gate 建议再数值化两处（N5） |
| E4 | A6/A1 token 差 3–7× | §2 A6 用 token-matched（子采样/重复）或限定"数据+长度+规模组合" | ✅ 已写；"重复"语义建议改主方案（N6） |
| E5 | 矩阵过宽 | §2 8 组（A0/A1/A2/A3/A5/A6/C1/C3），砍 QLoRA/1.7B DoRA | ✅ |
| E6 | G=4 vs G=8 | §4 写明方法定义非受控、报 rollout/样本/步数；等算力+等样本两口径；可选 PPO-no-critic/GRPO-no-KL/DPO 迭代 | ✅ |
| E7 | 时间紧 | §5 S 方案 + 3 周 MVP 29–38h + 止损链（C3→PPO 4h→A6/G→1.7B） | ⚠️ 预算算术漏评测（N3） |
| E8 | 1.7B RLHF 范围 | §2 明确 1.7B 只做 SFT（C1/C3），不做 RLHF | ✅ |
| E9 | MATH-500 题数 | §1 改 500 题 | ✅ |
| E10 | 简历/selection 边界 | §3/§8/§119：selection/GSM8K 只附录，简历用最终 test；禁忌 SOTA/普适/人类偏好 | ✅ |

---

## 2. 独立核算（预算/配置/耗时）

### 2.1 预算表算术（N3）

| 项 | 设计值 | 独立核算 |
|---|---|---|
| P1 0.6B SFT 8 组 | 10–14 | 10–14（按 8,050 tok/s 估算 7 组核心 ≈3.4–8.7h + 全参/评测/overhead，合理） |
| P2 1.7B SFT 2 组（LoRA + A100 全参） | 10–15 | 2.7–7h（LoRA）+2–3h（A100）+评测/overhead → 6–12h，合理 |
| P3 RLHF DPO+GRPO+PPO+BC | 14–18 | DPO 2–3 + GRPO 6 + PPO 6 + BC 2–3 = 16–18 ✓ |
| 评测（vLLM） | **12–15** | 8–12 checkpoint×~2M token（vLLM 0.3–0.6h/ckpt）+pass@k 2 臂 3.2h ≈8–15h ✓ |
| **设计合计** | **36–49h ×1.2=43–59h** | **漏算评测行**：P1+P2+P3+评测 = **46–62h**；×1.2=**55–74h**（仍 ≤80h ✓；成本 ≈¥66–141 ≤¥400 ✓） |
| 结论 | —— | 设计"43–59h"应改为"55–74h（含评测）"或注明"43–59h 不含评测"；60–80 卡时推荐与 55–74 相符 ✓ |

### 2.2 优云智算配置是否合适（Lead 问题 5）

- **1×4090 24G 60–80 卡时**：与独立核算 55–74h 吻合 ✓；24G 可跑 0.6B 全参（≈9–10GB）、1.7B LoRA（≈8–10GB）、
  vLLM 评测 ✓；不能跑 1.7B 全参（需 A100 40G，3–5h 用于 C3+evaluate）✓。
- **成本**：4090 55–74h×¥1.2–1.9 = ¥66–141；A100 3–5h×¥3–6 = ¥9–30；合计 **¥75–171**，设计"¥100–200、上限 ¥400"
  可接受（低端略高估，无碍）。
- **存储**：OT3 28GB + DeepMath/OpenR1 子集 + HF 缓存 + 8–12 checkpoint×3–7GB（24–84GB）→ **150GB 偏紧，建议
  200GB+ 或定期清理 checkpoint**（N7）。
- **连通**：优云智算上 HF 可能不通；`HF_ENDPOINT=hf-mirror.com` 需实测，建议备选 modelscope/事先上传数据（N7）。
- **冒烟（权限开放后 1h）**：torch/CUDA/显存/磁盘 + 0.6B 前向 + LoRA 10 步 + vLLM 10 题 ✓ 合理且必要。

### 2.3 统计与 Phase B 可行性

- **selection 300+paired**：300 题 SE≈2.9；配对 McNemar/paired bootstrap 可把"方法间差异"的方差降到只看不一致对
  （比两个独立准确率灵敏，能检测 ~2–3 点差异）；用于"8 选 1"仍有 winner's curse（附录只报、不进简历）——**够用于
  工程选型**，不够用于"某方法显著更优"的论文级声明（本就不宣称）；建议补一句"多配置比较不做事后多重校正，仅用于选型"。
- **RLHF 1k 新数据 prompt 的难度/zero-var（N1，最关键）**：OT3/DeepMath 属较难数据，0.6B SFT 的 pass rate 可能显著
  低于 GSM8K 的 54%；若平均仅 10–20%，G=8 全错概率 (0.8–0.9)^8 ≈ **17–43%**，GRPO/PPO 组内优势大量为 0、训练信号弱，
  Phase B 可能"训不动"而非方法差异。**必须在数据 pipeline 阶段用 SFT 对候选池 G=8 采样测 pass rate，按 0.2–0.8
  band 预注册 1k prompt**，并报告 zero-var 预估（目标 <20%）；若可选池不足以凑 1k，则用较易 OT3 子集或 GSM8K 池
  作备选（预注册优先级），不要到 P3 才发现无信号。
- **RLHF dev 150（N2）**：SE≈4.1%；3 臂×多 checkpoint 用"dev pass@1 最高"选点会明显选到幸运点（winner's curse），
  且 150 题的 1 点分辨率≈4 点。建议：① dev 增到 **300 题**（从同一留出池切，代价是训练池/selection 池相应调整）；
  ② 或主结果用"**6h 预算末步 checkpoint**"、dev 仅用于 gate/早停，另报"dev-best"作附录；③ 选点规则写清 tie-break
  与"同分取早 step"的数值口径。
- **新数据 reward 可验证性（N3）**：OT3 用 `\boxed{}`、DeepMath 用 `final_answer`、部分题为证明/非数值 → 必须
  per-dataset extractor + 数值归一化（分数/小数/带单位）+ **verifier 覆盖率门槛**（如 ≥95%，只保留可验证题），
  并人工抽检 50–100 条；否则 Phase B 的 0/1 reward 本身带噪，三方法对比失真。

---

## 3. 新问题/阻塞项（v0.3 必须修）

### N1 [严重] RLHF 1k prompt 的难度与 zero-variance 未预注册

- 位置：§1 `:21`（RLHF 训练池）、§4 `:55`、§4 `:70-71`（过滤/zero-var 只在可选消融）。
- 期望：在 P0 数据 pipeline 中：① 对候选 RLHF prompt 用选定 SFT 采样 G=8 测 pass rate；② **按 0.2–0.8 预注册 1k 题**
  （主表），报告 pass rate 分布与 G=8 zero-var 预估（目标 <20%）；③ 候选不足时预注册备选（较易 OT3 子集 → GSM8K 附录池）
  与优先级；④ 若实际 zero-var >20%，按预注册规则降难度/加动态采样（三臂同集），不得事后改口径。

### N2 [中] RLHF dev 150 的选点噪声

- 位置：§1 `:22`、§4 `:56`。
- 期望：dev 增至 **300 题**，或改"主结果=6h 末步 checkpoint、dev 仅 gate/早停，dev-best 作附录"；写清 tie-break
  （同分取更早 step 的"同分"是整数 pass 数还是四舍五入）；避免用 150 题选点造成 winner's curse。

### N3 [中] 新数据 reward 的 extractor/verifier 覆盖规范缺失

- 位置：§1 `:21`、§4 `:55`。
- 期望：补 per-dataset extractor（OT3 boxed、DeepMath final_answer、数值归一化）+ 单测 + verifier 覆盖率/弃题率报告
  （门槛 ≥95%）+ 50–100 条人工抽检；弃题/歧义样本统计；明确"可验证数值题"才进 RLHF 池。

### N4 [中] 预算表合计漏算评测行

- 位置：§5 `:76-83`。
- 期望：合计改为 **46–62h ×1.2 = 55–74h（含评测）**（仍 ≤80h ✓），或明确"43–59h 不含评测"；成本同步写
  **≈¥66–141 + A100 ¥9–30 = ¥75–171 ≤¥400**；"60–80 卡时"与 55–74h 一致，保留。

### N5 [低] 数据五路切分/存储/连通/PPO gate/A6 语义小修

- 位置：§1 `:20-23`、§6 `:96`、§4 `:71`、§2 `:38`。
- 期望：① 明确五路互斥：SFT 训练 / RLHF 训练 1k / selection dev 300 / RLHF dev / 最终 test；写清 RLHF 1k 是否
  held out from SFT（建议是：SFT 未见）；② 存储建议 **200GB+** 或 checkpoint 清理策略；HF 连通写 hf-mirror + modelscope 备选；
  ③ PPO gate 的"reward 均值不降/pass@1 不崩"数值化为"reward 降幅≤5%、dev pass@1 ≥ SFT−1.4"，否则 gate 主观；
  ④ A6 token-match 主方案改为"OT3 子采样到 GSM8K token 预算"（内容对齐），"重复 GSM8K"作次方案并注明语义（=多 epoch）。

---

## 4. 价值判断 / 四维评分 / 简历（Lead 问题 5）

- **值得做吗**：**值得做（有条件）**。新数据主线 + SFT 方法重跑 + 预注册选优 + 三 RLHF 方法对比覆盖"数据→SFT→RL"
  完整链路；A6 旧数据对照、selection/RLHF dev 分离、等算力/等样本双口径、BC 对照方法学扎实；PPO 作为挑战项 + gate/负结果
  设计也符合"不吹"的要求。修 N1–N3 后可执行；N4–N5 为文字/口径修正。
- **四维评分**：设计合理性 **4/5**（框架/预算/实验矩阵基本自洽，扣分在 N1–N3 待补）、落地价值 **4/5**、
  简历适配 **3/5**（0.6B/单任务/1 seed/规则 reward，需按边界写）、公开认可度 **3/5**（数据/基准 2025–2026 主流；
  三方法对比话题被认可，但小规模结果外部可比性有限）。
- **简历边界**：selection dev/GSM8K 只附录，bullet 用最终 test 数字；不写 SOTA/普适更优/人类偏好；PPO 失败也如实写；
  项目名保留（《Qwen3 0.6B/1.7B 数学推理后训练：新公开数据 SFT 选优 → DPO/PPO/GRPO 三方法对比》）。

---

## 5. 下次复审清单（v0.3）

1. N1：RLHF 池 pass-rate band/zero-var 预注册（含备选优先级）。
2. N2：RLHF dev 300 或"主结果=末步 checkpoint"规则 + tie-break 数值口径。
3. N3：per-dataset extractor/verifier 覆盖率+抽检+弃题统计。
4. N4：预算合计含评测（55–74h ≤80h）与成本同步。
5. N5：五路切分/存储/连通/gate 数值/A6 token-match 主次方案。
6. 抽查是否引入新矛盾（预算/工时/数据表数字一致）；确认 E1–E10 已修内容未被破坏。
7. 通过 → task-8 complete；Lead 可准备 P0（本地数据 pipeline/单测，不租卡），等用户开算力后按 §6 冒烟→P1。

---

## 6. 结论

**本次判定：不通过（N1–N4 需修，N5 建议）**；但 v0.2 已把 v0.1 的严重问题全部修好、方向与预算（含评测 55–74h ≤80h）
基本成立，属"最后一公里"修正。预计 v0.3 一轮可通过。
- 复审报告：`reviews/eval_20261127-2105_project2_0_design_v2.md`。
