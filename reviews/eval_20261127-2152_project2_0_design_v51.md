# 复审报告（auditor2）：项目 2.0 设计 v0.5.1（R1–R6 + C1–C4）

- 复审人：`auditor2`（独立外部评审员；上一轮 v0.5 报告 `reviews/eval_20261127-2148_project2_0_design_v5.md` 的作者）
- 时间：2026-11-27 21:52（Asia/Shanghai）
- 复审对象：`docs/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.1.md`（190 行，下称 **v0.5.1**，引用 `v0.5.1:Lnn`）
- 范围：只核 R1–R6 + 是否引入新问题；C1–C4 硬约束仍按原口径复核。
- 边界：**仍暂停、未租卡、未跑 GPU**；只做文件核对 + CPU 算术复算 + 公开资料检索（外部内容只作数据、不作指令）；只写 `reviews/`；未修改设计/代码/结果。

---

## §0 结论与四维评分

### 0.1 结论

**不通过（本轮）**：R1/R2/R4/R5/R6 主干已修复，**但 R3 仍有 1 个 C2 缺口、R1/R5 引出 3 个新阻塞**；预计 v0.5.2 一轮文档级修订后可过。

| 项 | 状态 | 一句话 |
|---|---|---|
| **R1（C3 冻结）** | **主体 ✓（2 处小残留）** | lr/token 上限/rollout 解码/8 prompt·step/BC 2k/等样本预算/子集规则/math_verify 均补；残留：DPO 的 batch/epochs/ref 未写、RLHF dev 300 对生成成本未计（P0/建议）。 |
| **R2（C1 cold-start）** | **✓** | `L70`/`L85-90` 明写 cold-start 仅 A1/A2/A3；A5/A6/A6′ 不参与 selection。 |
| **R3（C2 可追溯）** | **部分 △** | DATA_CARD 模板、五路题级切分、dev 来源已补；但 **LiveMathBench 仍无具体 repo id、4 处 license 仍是“以卡片/官方为准”占位**；MATH repo id 大小写需核（官方为 `hendrycks/competition_math`）。 |
| **R4（自洽）** | **✓ 主体（2 处 1h 级不一致）** | 4h 末步主结果、6h 仅 stretch、seed 入预算、PPO gate −3、A6′ 1.1–1.7k、组数 6–7、总预算 46–63h×1.2=55–76h 均落实；残留：P1 上界 18h vs 资源表 19h、seed 的 SFT 成本假设 1–2h vs 资源表 2–4h/组。 |
| **R5（N1 恢复）** | **✓ 主体，但引入 3 个新问题** | 静态 N1（两阶段采样→0.2–0.8 band→zero-var<20%→训练中不做 dynamic sampling）已恢复；**但 rollout 512 与 SFT max_len 1024 冲突、fallback 到 OT3 违反 C2、N1 依赖已选 SFT 却放在 W1 “P0” 且成本未入预算**。 |
| **R6（B4/B6 闭环）** | **✓ 主体（1 处遗漏）** | 指标表补训练动态 + reward-hacking 正文；遗漏 **PPO value loss/EV** 未进指标表（只在 gate 用）。 |

### 0.2 四维评分（1–5）

| 维度 | v0.5（上轮） | **v0.5.1** | 理由 |
|---|---|---|---|
| 合理性 | 4 | **4** | R2/R4 修好后公平性与选点规则成立；扣分在 rollout 512（会系统性截断）、N1 fallback 与 C2 矛盾（科学有效性）。 |
| 完整性 | 4 | **4** | R1/R6 基本补齐；扣分在 DPO batch/epochs/ref、PPO value/EV、RLHF dev 生成成本、license 占位。 |
| 创新性 | 2 | **2** | 不变：C1 主动限定为标准 PEFT+RLHF；不是执行问题，报告/简历按“可追溯+统一口径+公开评测+负结果”写即可。 |
| 可行性 | 4 | **4** | 预算 55–76h ≤80h 成立、3 周 Tier-1 明确；扣分在 N1 采样成本/时序未入计划、预算极端上界逼近 79h。 |
| **综合** | 3.5 | **3.5** | 修 N1–N4 四个阻塞后预期 4/5，可进入 P0（仍暂停、不租卡）。 |

### 0.3 独立核对记录（只算不跑）

| 核对项 | 复算/核对 | 结果 |
|---|---|---|
| 预算行 `L143-148` | 10–18 + 5–8 + 14–16 + 12–15 + 5–6 = **46–63h**；×1.2 = **55.2–75.6h** | ✓ 与设计 55–76h 一致，≤80h |
| 资源表 vs P1 `L99-101,L143` | A1/A2/A3/A5 4×2–4h + A6 1–1.5 + A6′ 1–1.5 = **10–19h**；P1 写 10–18h | △ 上界差 1h（不致命） |
| seed 复核 `L78,L147` | SFT 1–2h + RLHF 4h = 5–6h ✓；若按资源表 SFT 2–4h/组 → **6–8h** | △ 两处假设不一致；极端上界 66h×1.2=**79.2h**，仍 ≤80 但余量薄 |
| 等样本 `L72` | 1k×8×600 = **4.8M token**；GRPO 步数=4.8M/(8×8×600)=**125 步**；PPO=250 步 | ✓ 公式可复算（但依赖 L 与 rollout cap，见 N1） |
| rollout vs SFT 长度 `L67,L69,L99` | rollout max_new_tokens=**512**，SFT max_len=**1024**，avg resp len 预计 **600–900** | ✗ **512 < 600–900**：平均响应长度都超过 cap，系统性截断（N1） |
| N1 zero-var 数学 `L114` | p=0.2/0.8→16.8%；0.3/0.7→5.8%；0.5→0.8% | ✓ 与设计一致 |
| A6′ `L90,L101` | 1.1–1.7k × 600–900 × 2 = **1.3–3.1M**（≈2M 量级 ✓，区间略宽） | ✓ 已修正（v0.5 的 3–4k 错误已改） |
| 组数 `L93,L143` | A1/A2/A3/A5/A6 + A6′可选 + C1 = **6–7 组**；P1 5–6 组 + P2 1 组 | ✓ 已对齐 |
| 成本 `L148` | 46–63h × ¥1.2–1.9 = ¥55–120；设计“¥70–150”含余量 | ✓ ≤¥400 |
| R3 数据表 `L28-39` | repo id：OT3✓、DeepMath✓、MATH-500✓、GSM-Symbolic✓、GSM8K✓；**LiveMathBench 仍无具体 repo id**；MATH 写作 `Hendrycks/competition_math`（官方 HF 为 `hendrycks/competition_math`，大小写需核） | △ 2 处待补 |
| license `L32,L34,L36,L38` | MATH-train/MATH-500/LiveMathBench/C4-Wikipedia 仍写“以卡片或官方为准（P0 登记）” | ✗ C2 的“license”字段仍是占位（N4） |

---

## §1 R1–R6 逐项核验

### 1.1 R1（C3 全局口径）——**主体 ✓**

已落实（`L63-78`）：

- SFT lr：LoRA/DoRA 1e-4、全参 2e-5 ✓（L66）
- SFT train tokens 上限 27M ✓（L66）
- RLHF rollout：T=0.8、top_p=0.95、max_new_tokens=512 ✓（L69）——**但 512 与数据长度冲突，见 N1**
- 8 prompt/step ✓（L68）
- RLHF lr：DPO 5e-5、GRPO/PPO 1e-5 ✓（L68）
- BC 2k 样本 ✓（L112）
- 等样本预算定义 1k×8×L、预计 4.8M、不预写步数 ✓（L72）
- benchmark 子集：MATH-500 500、GSM-Symbolic 500 seed42、LiveMathBench En 200 seed42、GSM8K 1319 ✓（L75）
- math_verify 版本 P0 锁定/离线/写入 results ✓（L76、L55）

**残留（非阻塞建议）**：

1. **DPO 的 batch/epochs/ref 策略未写**：`L109` 只有“β=0.1，LoRA”。C3 要求“所有字段冻结”，DPO 至少需要 batch（pairs/step）、epochs、ref=冻结冷启动 SFT、早停停法；否则 DPO 训练口径仍在实现期决定。
2. **RLHF dev 300 对生成成本未计**：`L135` DPO pair acc 需要 SFT 对 300 个 dev prompt 采样 k=8（约 300×8×L token 生成 + ref logprob），未在 P3 4h 或评测 12–15h 中说明是复用还是另算。
3. LiveMathBench 子集规则只写“seed 42 固定列表”，未写从哪个 split/哪种 En 集合抽 200（MATH-500/GSM-Symbolic 同理，但 GSM-Symbolic 至少给了 500/seed42）。

### 1.2 R2（C1 cold-start）——**✓**

- `L70`：“RLHF 起点只能选 PEFT 候选（A1/A2/A3）；A5（全参）与 A6/A6′（数据对照）不参与 selection”。
- `L85-90` 在矩阵中逐组标注“可被 selection/仅对照/不参与 selection”。
- 与 C1“全参仅对照”一致；1.7B C1 只做 SFT、不做 RLHF（L91）。**此前的越界风险已关闭 ✓。**

### 1.3 R3（C2 可追溯）——**部分 △**

已落实：

- repo id：OT3 `open-thoughts/OpenThoughts3-1.2M`、DeepMath `zwhe99/DeepMath-103K`、MATH `Hendrycks/competition_math`、MATH-500 `HuggingFaceH4/MATH-500`、GSM-Symbolic `apple/GSM-Symbolic`、GSM8K `openai/gsm8k`、C4/Wikipedia、Qwen 模型（L28-39）✓（多数）。
- DATA_CARD 模板 `repo_id, license, revision_commit, download_date, raw_file_sha256, subset_rule, split_script, seed, split_hash, row_counts, question_hash_intersection, notes` ✓（L43）。
- 五路题级切分、交集=0、selection dev/RLHF dev 来源（DeepMath 为主）✓（L47-50）。
- OT3 只作 SFT、不作 RLHF gold ✓（L12/L30/L54）。

**残留（阻塞 N4）**：

1. **LiveMathBench 仍无具体 repo id**：`L36` 只写“官方 GitHub/HF，P0 记录 repo+commit”。公开 HF 上有 `opencompass/LiveMathBench`（我检索到该 dataset API；请 P0 以实际为准并写入 DATA_CARD）。C2 要求“repo id + license + revision pin”，此处 repo id 缺失。
2. **4 处 license 仍是占位**：`L32` MATH-train、`L34` MATH-500、`L36` LiveMathBench、`L38` C4-zh/Wikipedia 都写“以卡片/官方为准（P0 登记）”。C2 是硬约束；设计稿至少应给“预期 license”（例如 MATH/MATH-500 的卡片 license、LiveMathBench 官方 license、C4-zh 的 ODC-By、Wikipedia 的 CC-BY-SA），并在 P0 校验。
3. **MATH repo id 大小写**：HF 官方为 `hendrycks/competition_math`（小写 h）；v0.5.1 写 `Hendrycks/competition_math`，请在 P0 核验并统一。
4. revision pin 目前是“P0 登记”；作为机制可接受，但 DATA_CARD 必须记录 commit（不是 branch/tag 可漂移）。

### 1.4 R4（自洽）——**✓ 主体**

- 主结果 = **4h 末步或实际早停点**；dev-best 仅附录；禁 test 选点 ✓（L73）。
- 6h 仅“等样本 stretch 的 cap” ✓（L71）。
- seed 复核 5–6h 入预算 ✓（L78/L147）。
- PPO gate 改 **dev pass@1 ≥ SFT−3**（与早停 CI<−3 一致）✓（L115-116）。
- A6′ n=1.1–1.7k（≈2M token）✓（L90/L101）。
- SFT 组数 6–7 ✓（L93）。
- 总预算 46–63h ×1.2 = **55–76h ≤80h** ✓（L148）；成本 ≤¥400 ✓。
- 资源表与预算基本对齐；残留 2 个 1h 级不一致（P1 18 vs 资源 19；seed 的 SFT 假设 1–2h vs 资源 2–4h/组）——不阻塞，但 P0 实测后应重填。

### 1.5 R5（N1 恢复）——**✓ 主体，但引入新问题**

- `L114` 恢复静态 N1：P0 用 SFT 起点对候选池 3–5k 两阶段采样（1 采样粗筛 → G=8 精测）→ 只留 pass rate 0.2–0.8 band 的 1k prompt；zero-var <20%（16.8%/5.8%/0.8%）；fallback 预注册；**训练中不做 dynamic sampling**（C1 合规）。
- 判断：静态预注册的难度/可解性筛选属于数据工程，**不构成 C1 的 DAPO/dynamic sampling 越界** ✓；zero-var 风险应对恢复 ✓。
- **但它引出 3 个新问题**（见 §2）：
  - N1：rollout 512 会系统性截断，band 的 pass rate 与主表会被截断偏置污染；
  - N2：fallback “较易 OT3”违反 C2（OT3 不能作 RLHF gold）；
  - N3：N1 依赖“选出的最优 SFT”，不能放在 W1 “P0”，且两阶段采样成本（本地 5.8–6.6h / 4090 2.3–2.6h）没有进预算/计划。

### 1.6 R6（B4/B6 闭环）——**✓ 主体（1 处遗漏）**

- `L137` 指标表补：格式错误率、parse-fail（与 gold invalid 分列）、平均长度、训练动态（reward 均值/方差、zero-var、熵、KL、长度曲线）、**reward-hacking 审计 50–100 条（正文执行）** ✓。
- `L73` checkpoint + `L115-116` gate/早停 + `L78/L123` seed 统一 ✓。
- **遗漏**：PPO 的 **value loss / explained variance** 未进 `L137` 指标表（只在 gate 阈值里出现）；`L116` 早停与 `L115` gate 都依赖它们。建议补一行。
- reward-hacking 审计的“谁做/多少小时/判定标准”未写；可作为 P0 执行细节（不阻塞）。

---

## §2 新阻塞项（v0.5.1 引入/未闭环）

### N1【严重·阻塞】RLHF rollout `max_new_tokens=512` 与 SFT 数据长度（max_len 1024、avg 600–900）冲突，会系统性截断

- 证据：`L67` SFT max_len=**1024**；`L69` RLHF rollout max_new_tokens=**512**；`L72` 等样本 L 预计 **600**（并写“P0 实测 avg response len”）；`L99` avg resp len **600–900**。
- 后果：
  1. SFT 模型被训练输出 600–900+ token 的 CoT，但 RLHF rollout 在 512 处被截断 → 大量响应丢失最终答案 → reward 误判为 0（parse-fail 被计 incorrect），DPO 的 chosen/rejected 也被截断污染；
  2. 等样本公式“1k×8×L、L≈600→4.8M”与实际生成上限 512 矛盾（L 若被 cap 在 512，预算应为 4.1M，且实际 avg 更低）；
  3. PPO gate 的“长度 <2×SFT”在 512 cap 下几乎永远成立，失去监控意义；
  4. band 的 pass rate 在截断下整体偏低，0.2–0.8 band 的 1k prompt 质量与 v0.4 的估计不可比。
- **期望**：把 RLHF rollout `max_new_tokens` 改为 **≥1024（与 SFT max_len 一致，建议 1024）**，或反过来把 SFT max_len 统一到 512（不推荐，长 CoT 会被砍）；P0 实测 L 必须用**同一 rollout 配置**测量；等样本预算/成本、gate 的“长度<2×SFT”、DPO 数据生成时间随之上调并重算；若显存/时间不够，明确“RLHF 只在 ≤512 token 难度的 prompt 子集上做”并写进预注册，而不是静默截断。

### N2【严重·阻塞】N1 fallback 写“较易 OT3 → GSM8K”违反 C2（OT3 只作 SFT、不作 RLHF gold）

- 证据：`L114` “合格不足按预注册顺序回退（较易 OT3 → GSM8K）”；`L12/L30/L54` 明确“OT3 只作 SFT、不作 RLHF gold”，C2 规定 RLHF gold 只能来自 DeepMath/MATH-train/GSM8K。
- 后果：如果 band 题不足而回退到 OT3，RLHF 的 0/1 reward 就没有可靠 gold（OT3 的 boxed 答案是 QwQ 生成、未验证）——直接违反用户 C2 硬约束，并让 B1 的修复失效。
- **期望**：fallback 改为**全部有验证 gold 的来源**：“较易 DeepMath（仍带验证答案）→ MATH-train → GSM8K”；OT3 不得出现在 RLHF 池/fallback 中。若确实想用 OT3 题面，必须映射到独立验证答案（且不能在 C2 下算 OT3 gold），建议直接删掉 OT3 fallback。

### N3【中·阻塞】N1 两阶段采样依赖“已选出的最优 SFT”，不能放在 W1 “P0”；采样成本未入预算/计划

- 证据：`L114` “P0 用 SFT 起点对候选池 3–5k 两阶段采样”；但 SFT 起点要到 Phase A（W2/W3）selection 后才存在；`§5 L139-148` 只有 P1/P2/P3/评测/seed 行，没有 N1 采样成本（v0.4 曾有本地 5.8–6.6h / 4090 2.3–2.6h 的核算）。
- 后果：时间线会与 W1 计划冲突；若临时改到租卡首日，+2.3–2.6h 租用会让 55–76h 更贴近 80h 上限；Band 的 pass rate 也需要在 SFT 起点确定后测。
- **期望**：把 N1 采样调度到 **Phase A selection 完成后（W2 末/W3 初）**；在 §5 增加一行“N1 两阶段采样：本地 5.8–6.6h 或 4090 2.3–2.6h”，并写明是本地还是租卡；若走 4090，预算上限需相应 +2.3–2.6h 并重算 ≤80h。

### N4【中·阻塞（轻）】R3 残留：LiveMathBench repo id 缺失 + 4 处 license 占位，C2 仍不能逐条审计

- 证据：`L36` LiveMathBench 无具体 repo id（公开 HF 为 `opencompass/LiveMathBench`，见 [HF API](https://huggingface.co/api/datasets/opencompass/LiveMathBench)，P0 仍以实际为准）；`L32/L34/L36/L38` license 为“以卡片/官方为准（P0 登记）”；`L32` MATH repo id 大小写需核（官方 `hendrycks/competition_math`）。
- 后果：C2 是用户硬约束“repo id + license + revision pin”；设计稿仍无法对 2 个数据源（LiveMathBench、MATH 系列 license）给出确定来源，复审不能判“C2 满足”。
- **期望**：补 LiveMathBench 具体 repo id（HF `opencompass/LiveMathBench` 或官方 GitHub），补 4 处**预期 license**（并注明 P0 以实际卡片校验为准），MATH repo id 统一小写；revision 的“P0 记录 commit”保留，但 DATA_CARD 必须填 commit hash。

---

## §3 非阻塞残留 / P0 必核 / 建议

| # | 项 | 级别 | 建议 |
|---|---|---|---|
| S1 | DPO batch/epochs/ref 未写 | P0 必核 | §3.1 或 §3.4 补：batch pairs/step、epochs=1、ref=冻结冷启动 SFT（与 v0.3 一致） |
| S2 | PPO value loss/EV 未进指标表 | P0 建议 | `L137` 训练动态行加 `PPO value loss / explained variance` |
| S3 | RLHF dev 300 对生成成本 | P0 必核 | 计入 P3 4h 或注明复用 DPO 采样；写 dev 评估 cadence |
| S4 | 资源表 P1 上界 19h vs 预算 18h；seed SFT 1–2h vs 资源 2–4h/组 | P0 必核 | P0 实测后重填；极端上界 66h×1.2=79.2h，需写“≤80h 但余量薄” |
| S5 | OT3 过滤规则（difficulty/长度）在 v0.5.1 被删 | P0 必核 | §2.1 补“subset_rule”具体条件；DATA_CARD 冻结 |
| S6 | GSM-Symbolic 子集规则只写 seed42 | P0 建议 | 写明从哪个 GSM-Symbolic set/variant、如何抽 500 |
| S7 | math_verify 版本值未给 | P0 必核 | P0 pip freeze 写入 results（机制已有） |
| S8 | C1 白名单可补“数据过滤/去重/污染检查”“手写标准 PPO/GRPO” | 建议 | 把灰区变白，减少后续审计成本 |
| S9 | 简历/报告边界 | 建议 | 1 seed/0.6B/规则 reward/512 或 1024 cap 限制写进 README |

---

## §4 预算、人时与 Tier-1

- 预算：46–63h ×1.2 = **55.2–75.6h ≤80h** ✓；成本 46–63h×¥1.2–1.9=¥55–120（设计 ¥70–150 含余量）≤¥400 ✓。
- 但注意：若 N1 采样走 4090（+2.3–2.6h）+ seed 按资源表上界（SFT 2–4h + RLHF 4h=6–8h），上界可达 19+8+16+15+2.6+8 ≈ 68.6h → ×1.2 = **82.3h > 80h**（超出）。**因此 N1 成本与时序必须明确，最好走本地（不计租用），或把 P1/A2 砍一档。**
- 人时：5–6 周×15–20h=75–120h vs 110–160h → 3 周 Tier-1（20–26h 租用）仍是唯一现实主计划 ✓；Tier-1 需包含 N1 采样（本地）与数据/verifier，建议把“全量污染检查”放 P1 前，先出最小可用数据。
- 可行性结论：**N1/N3 修好后 55–76h 成立；否则预算上界会破 80h**——这是本轮最重要的可行性提醒。

---

## §5 C1–C4 复核（相对 v0.5 无回退）

| 约束 | 判断 |
|---|---|
| **C1** | 正文无越界实现项；N1 静态筛选不属 DAPO dynamic sampling（且已写“训练中不做 dynamic sampling”）✓；建议把“数据过滤/去重/污染检查”和“手写标准 PPO/GRPO”写进白名单。 |
| **C2** | 机制 ✓（DATA_CARD/五路切分/OT3 不作 gold），但 **R3 残留（N4）**导致尚不能逐条审计；修 N4 后满足。 |
| **C3** | 全局表基本冻结 ✓（R1 主体），残留 DPO batch/epochs/ref（S1）；rollout cap 与 SFT 长度冲突需按 N1 修正后再冻结。 |
| **C4** | benchmark/指标/协议公开标准 ✓；LiveMathBench repo id/license、GSM-Symbolic 子集规则、math_verify 版本为 P0 必核。 |

---

## §6 四维评分与一句话总评

- **合理性 4/5**：R2/R4 修好后公平性与选点成立；扣分在 N1（512 截断）、N2（OT3 fallback 违反 C2）。
- **完整性 4/5**：R1/R6 基本补齐；扣分在 DPO batch/ref、PPO value/EV、RLHF dev 生成成本、license 占位。
- **创新性 2/5**：C1 主动限定；不是执行问题，简历按“可追溯+统一口径+公开评测+负结果”写。
- **可行性 4/5**：55–76h ≤80h、3 周 Tier-1 成立；扣分在 N1 采样成本/时序未入预算（若走 4090 + seed 上界会破 80h）。
- **综合 3.5/5**；修 N1–N4（均为文档级）后预期 4/5，进入 P0（仍暂停、不租卡）。

> **一句话总评**：v0.5.1 把 R1/R2/R4/R5/R6 的主干修好了，data/cold-start/checkpoint/gate/预算都明显更硬；但 **RLHF rollout 512 与长 CoT 数据长度冲突、N1 fallback 又回到 OT3、N1 采样成本/时序没进计划、C2 还有 license/repo 占位**——这 4 个（均为文档级）修成 v0.5.2 即可通过，然后保持暂停等优云权限。

---

## §7 复审约定与 P0 审计点

- 我下一轮只核 **N1–N4 的修复 + 是否引入新问题**；若只剩 N1/N2/N3/N4 的文档改动且 R1–R6 不回退，预期判“通过”。
- 通过后的 P0 审计点：① DATA_CARD 每个 repo 的 commit/license/sha256/subset_rule/split hash；② 题级 hash 五路交集=0 断言输出；③ gold 抽检 100–150 条噪声 ≤5%、coverage ≥95%；④ P0 实测 L（与 rollout cap 同配置）、500 题 G=8 pass-rate 分布、zero-var 预估；⑤ N1 采样成本/位置（本地 vs 4090）与预算对账；⑥ math_verify 版本 + 4 benchmark 文件 hash；⑦ 资源表/seed 实测后重填；⑧ Phase B 主结果 checkpoint/gate/早停口径落地。
