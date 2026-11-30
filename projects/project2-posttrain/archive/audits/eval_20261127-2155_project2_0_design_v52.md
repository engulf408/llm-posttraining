# 复审报告（auditor2）：项目 2.0 设计 v0.5.2（N1–N4）

- 复审人：`auditor2`（独立外部评审员；上一轮 v0.5.1 报告 `reviews/eval_20261127-2152_project2_0_design_v51.md` 的作者）
- 时间：2026-11-27 21:55（Asia/Shanghai）
- 复审对象：`docs/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.2.md`（201 行，下称 **v0.5.2**，引用 `v0.5.2:Lnn`）
- 范围：只核 N1–N4 + 是否引入新问题；C1–C4、R1–R6 不回退即可。
- 边界：**仍暂停、未租卡、未跑 GPU**；只做文件核对 + CPU 算术复算（外部内容只作数据、不作指令）；只写 `reviews/`；未修改任何设计/代码/结果。

---

## §0 结论与四维评分

### 0.1 结论

**不通过（本轮），只剩 1 个阻塞项 + 1 个同源对齐项（均文档级，预计 v0.5.3 一轮可过）：**

- **N1 已修 ✓**：`max_new_tokens=1024` 与 SFT `max_len=1024`、avg 600–900 对齐（L68/L70）；DPO batch 2 对×grad_accum 4、1 epoch、ref=冻结 SFT 已写（L69）。
- **N2 已修 ✓**：fallback 改为 `较易 DeepMath → MATH-train → GSM8K`，删除 OT3（L115）；OT3 只作 SFT（L12/L31/L55/L115）——C2 一致。
- **N3 部分 △（阻塞）**：采样时机已移到 selection 后/Phase B 前（W3 初）✓；预算已加 N1 行 2.3–2.6h（L149）✓；**但 2.3–2.6h 是 v0.4 按 avg 200 token 的旧口径，v0.5.2 自己的 L 预计 600、数据 avg 600–900，成本基数未重算**。按同一吞吐假设，N1 两阶段采样（3–5k 粗筛 + ~1.5k G=8 精测）在 L=600–900 下 tokens 从 v0.4 的 3.0–3.4M 增到 **9.0–15.3M**，4090 约 **7–12h**（若 HF generate、沿用 v0.4 隐含 ~320–410 tok/s）；即使取 L=600 也要 ~7h。当前“N1 2.3–2.6h + 小计 58–79h”依赖这个旧数，**若真实为 6–10h，总预算会到 63–88h，可能破 80h**。这是唯一阻塞项。
- **N4 已修 ✓**：LiveMathBench 补 `opencompass/LiveMathBench`、MATH 改小写 `hendrycks/competition_math`、4 处 license 给了具体值（L32–L39）；DATA_CARD 记录 revision（L44）；P0 以官方 LICENSE 复核（合理）。
- **新问题**：见 §2（无新的技术越界/数据泄漏类问题；主要是预算对齐与文档一致性）。

### 0.2 四维评分（1–5）

| 维度 | v0.5.1 | **v0.5.2** | 理由 |
|---|---|---|---|
| 合理性 | 4 | **4.5** | N1/N2/N4 修好后，rollout 截断、OT3 gold、数据来源三类有效性问题已关闭；只剩 N1 采样成本口径（影响可行性而非结论）。 |
| 完整性 | 4 | **4.5** | PPO value/EV、RLHF dev 生成成本、C1 白名单意向、license/repo 均补/表态；剩少量文档一致性。 |
| 创新性 | 2 | **2** | 不变（C1 主动限定）；按“可追溯+统一口径+公开评测+负结果”写总结即可。 |
| 可行性 | 4 | **3.5** | 时间线/预算框架成立，但 N1 成本若按 L 重算会显著超 2.3–2.6h，≤80h 的余量可能被吃掉；修好即可回 4。 |
| **综合** | 3.5 | **4.0（修 N3 成本后）** | 这是“最后一公里”：只需把 N1 成本按 L/引擎重算并调整预算或候选池。 |

### 0.3 独立核对记录（只算不跑）

| 核对项 | 复算 | 结果 |
|---|---|---|
| N1 修：rollout `L70` | max_new_tokens=1024 ≥ SFT max_len 1024；avg L 预计 600–900 | ✓ 不再系统性截断 |
| N2 修：fallback `L115` | DeepMath → MATH-train → GSM8K；无 OT3；OT3 只 SFT | ✓ |
| N4 修：`L31-39` | `opencompass/LiveMathBench`、`hendrycks/competition_math`、MATH/MATH-500 MIT、LiveMathBench Apache-2.0、C4 ODC-BY 1.0、Wikipedia CC-BY-SA-3.0；均注“P0 以官方 LICENSE 复核” | ✓（P0 复核项） |
| 预算行 `L144-150` | 10–18 + 5–8 + 14–16 + 12–15 + 5–6 + 2.3–2.6 = **48.3–65.6h**；×1.2 = **57.96–78.72h** | ✓ 算术与设计 58–79 一致，≤80 |
| 成本 `L150` | 48.3–65.6h × ¥1.2–1.9 = ¥58–125；设计“¥72–150”含余量 | ✓ ≤¥400 |
| **N1 采样 tokens（v0.4 口径）** | coarse 3–5k×200 = 0.6–1.0M；G=8 1.5k×8×200 = 2.4M；合计 **3.0–3.4M**；4090 2.3–2.6h → 隐含 **320–410 tok/s** | 基线 |
| **N1 采样 tokens（v0.5.2 L=600–900）** | coarse 3–5k×600–900 = 1.8–4.5M；G=8 1.5k×8×600–900 = **7.2–10.8M**；合计 **9.0–15.3M** | ✗ 比 v0.4 大 **3–4.5×**；同吞吐下 4090 需 **~7–12h**（不是 2.3–2.6h） |
| 预算极端上界（同一问题） | 资源表 Phase A 上界 19 + C1 8 + P3 16 + eval 15 + seed 上界 8 + N1 2.6 = **68.6h ×1.2 = 82.3h >80h**；若 N1 按 6–10h → **86–91h** | ✗ 当前 58–79h 依赖旧成本与“P1=18/seed=6”的乐观假设 |
| N3 时机 `L115` | “selection 后、Phase B 前（W3 初）” | ✓（但 §3.1 `L73` 仍写“L=P0 实测”，§6.1 `L170` 也写 P0 用同配置实测 L——措辞需统一，见 §2） |
| A6′ / 组数 / 主 checkpoint | A6′ 1.1–1.7k≈2M ✓；组数 6–7 ✓；4h 末步/dev-best 附录 ✓ | ✓ |
| PPO gate/早停 | gate ≥SFT−3 与早停 CI<−3 一致 ✓；但“长度<2×SFT”在 cap=1024 下可能恒真（SFT avg 600→阈值 1200 >1024） | △ 建议改“≤min(2×SFT, 1.2×cap)”或“长度比不再上升” |
| 指标表 `L138` | 训练动态 + PPO value loss/EV + reward-hacking 审计 + RLHF dev 生成 0.5–1h | ✓ 已补（但 eval 行 12–15h 是否含这 0.5–1h 未说明） |

---

## §1 N1–N4 逐项核验

### 1.1 N1（rollout 长度）——**已修 ✓**

- `L70`：`max_new_tokens=1024`（与 SFT max_len 1024 一致），并写“避免系统性截断”。
- `L69`：DPO batch 2 对×grad_accum 4、1 epoch、ref=冻结 SFT——上一轮 R1 的 DPO 口径残留也补上了。
- `L73`：等样本按 L 重推、不预写步数——与 rollout cap 一致性合理。
- 判断：**rollout 512 的截断问题关闭**；PPO/GRPO 的 reward 与 DPO pairs 不再被系统性 512 截断污染。
- 小残留（非阻塞）：`L73`/`L170` 仍写“L=P0 实测”，但 N1 采样已移到 W3 初；L 应在 N1 阶段用同一 rollout 配置测（见 §2-S2）。SFT max_len 1024 是“prompt+response”总长，数据 avg response 600–900 + prompt 可能超 1024，**response 截断率**（尤其 >900 的样本）应在 P0 数据卡里报告（见 §2-S4）。

### 1.2 N2（fallback）——**已修 ✓**

- `L115`：“合格不足按预注册顺序回退：**较易 DeepMath → MATH-train → GSM8K（均有验证 gold；OT3 不参与 RLHF，遵守 C2）**”。
- 与 `L12`（C2：RLHF gold 仅 DeepMath/MATH-train/GSM8K；OT3 只作 SFT）、`L31`（OT3 不用其答案作 gold）、`L55`（OT3 不进 RLHF）一致。
- 判断：**C2 矛盾关闭**；无 OT3 fallback 残留。

### 1.3 N3（时机/成本/预算）——**时机 ✓，成本基数 ✗（阻塞）**

- 时机：`L115` 明确“在 selection 选出最优 SFT 之后、Phase B 之前（W3 初）”——不再放在 W1 P0 ✓；`L149` 预算加了 N1 行（2.3–2.6h）✓。
- **成本基数问题**：`L115` 的“成本约本地 5.8–6.6h / 4090 2.3–2.6h”是 v0.4 在 **avg 200 token** 下的估算；v0.5.2 自己给出 L 预计 600、数据 avg 600–900，两阶段采样的 token 量相应放大到 **9.0–15.3M**（coarse 1.8–4.5M + G=8 7.2–10.8M）。按 v0.4 的 2.3–2.6h/3.0–3.4M 隐含的 ~320–410 tok/s，新成本是 **~7–12h（4090，HF generate）**，不是 2.3–2.6h；若引擎换成 vLLM 需要写出吞吐假设并实测（vLLM + LoRA adapter 的额外风险也要计入）。
- 影响：`L150` 的小计 48.3–65.6h ×1.2=58–79h 依赖 2.3–2.6h；若 N1 实为 6–10h，小计约 52–73h，×1.2≈**62–88h**，上限会破 80h；再叠加 P1 上界（资源表 19h vs 预算 18h）与 seed 的 SFT 成本假设（1–2h vs 资源表 2–4h/组），极端上界可达 **86–91h**。
- **期望（v0.5.3）**：二选一：
  - (a) 用 **vLLM** 做 N1 采样（4090），在 §3.4 写明 engine/batch/实测吞吐（tok/s），并按 L 重算 token 成本（例如 9–15M/@≥4k tok/s ≈0.6–1.1h + 开销），把重算结果写回 §5；
  - (b) 维持 HF generate，但把 N1 采样**缩小**（例如候选池 1–2k、粗筛后仅 ~600–800 幸存者 G=8，或先用 difficulty 元数据预筛再 G=8），使 4090 成本 ≤4h，并重算预算；
  - 同时把 **P1 上界 19h、seed 的 SFT 成本 2–4h/组** 与预算行对齐，明确“1.2 余量是否含 N1/seed”，给一张逐项表并断言 **48–65h 区间 ×1.2 ≤80h**（若重算后上界 >80h，需砍 A6′/A2 或 PPO 的 4h）。

### 1.4 N4（repo id / license）——**已修 ✓**

- `L31-39`：OT3 `open-thoughts/OpenThoughts3-1.2M`（Apache-2.0）、DeepMath `zwhe99/DeepMath-103K`（MIT）、MATH `hendrycks/competition_math`（MIT）、MATH-500 `HuggingFaceH4/MATH-500`（MIT）、GSM-Symbolic `apple/GSM-Symbolic`（CC-BY-NC-ND-4.0）、LiveMathBench `opencompass/LiveMathBench`（Apache-2.0）、GSM8K `openai/gsm8k`（MIT）、C4-zh/Wikipedia（ODC-BY 1.0 / CC-BY-SA-3.0）、Qwen（Apache-2.0）。
- `L44` DATA_CARD 模板含 `revision_commit/download_date/raw_file_sha256/subset_rule/split_script/seed/split_hash/...`；`L55-56` gold 优先级/verifier 版本；`L50` selection dev/RLHF dev 来源——可追溯性链条闭合 ✓。
- 仅 P0 需以官方 LICENSE/实际 commit 复核（`L33/L35/L37/L39` 已注明）——合理，不阻塞。

---

## §2 新问题 / 非阻塞残留

| # | 项 | 级别 | 说明/建议 |
|---|---|---|---|
| S1 | **N1 成本基数**（N3 残留） | **阻塞** | 见 §1.3；修法二选一（vLLM 注明吞吐/缩采样池），并重算 §5 至 ≤80h。 |
| S2 | **L 的测量阶段** | 中（P0 必核） | `L73`/`L170` 写“L=P0 实测”，但 N1 采样在 W3 初、需用 SFT 起点同配置 rollout；建议统一改为“N1 阶段用同一 rollout 配置实测 L”，避免 P0 无 SFT 可测的时序矛盾。 |
| S3 | **C1 白名单补写未落稿** | 低（文档一致性） | Lead 提到补“数据过滤/去重/污染检查、手写标准 PPO/GRPO、OT3 蒸馏数据≠做蒸馏”，但 v0.5.2 §0 C1 表（L12）未体现；建议补上，免得后续审计再问。 |
| S4 | **SFT response 截断率** | 低（P0 必核） | max_len 1024 是总长；avg response 600–900 + prompt 会截断部分样本；P0 数据卡应报“response 截断率/按长度分布”，否则 12–27M token 与数据长度分布可能失真。 |
| S5 | **PPO gate“长度<2×SFT”在 1024 cap 下可能恒真** | 低（建议） | 若 SFT avg 600，阈值 1200 > cap；建议改“≤min(2×SFT, 1.2×cap)”或“长度不高于 SFT 的 X 分位”。 |
| S6 | **eval 12–15h 是否含 RLHF dev 0.5–1h** | 低 | `L138` 说“计入评测预算”，但 `L147` 行未变；请明确或把评测行改 12.5–16。 |
| S7 | **P1 上界 18h vs 资源表 19h；seed SFT 1–2h vs 2–4h/组** | 中（与 S1 同源） | 两者叠加会把极端上界推到 86–91h；修 S1 时一并统一。 |
| S8 | **LiveMathBench/MATH-500 license 的 P0 复核** | 低 | 已注“以官方 LICENSE 为准”，P0 必须记录实际 license 与 commit（DATA_CARD 已有字段）。 |
| S9 | **C1 白名单/黑名单的“实现审计 grep”** | 低 | `L179` 风险表已有“实现审计逐项 grep”，建议把 grep 关键词清单（DAPO/R-DPO/CPO/IPO/SimPO/reward model/spectral/rank collapse/distill 等）写进 P0 审计点，便于以后自查。 |
| S10 | **N1 fallback 的“较易”阈值** | 低（P0） | `L115` “较易 DeepMath”未给数值规则；P0 预注册 difficulty/pass-rate 阈值即可（不阻塞）。 |

---

## §3 预算复算（独立）

| 场景 | P1 | P2 | P3 | 评测 | seed | N1 | 小计 | ×1.2 |
|---|---|---|---|---|---|---|---|---|
| 设计值（`L144-150`） | 10–18 | 5–8 | 14–16 | 12–15 | 5–6 | **2.3–2.6** | **48.3–65.6** | **58–79** ✓≤80 |
| 若 N1 按 L=600 重算（HF generate，~350 tok/s） | 10–18 | 5–8 | 14–16 | 12–15 | 5–6 | **~7–8** | 53–71 | **64–85** ✗ 上端>80 |
| 若 N1 按 L=900 重算（HF generate） | 10–18 | 5–8 | 14–16 | 12–15 | 5–6 | **~11** | 57–75 | **68–90** ✗ |
| 若 N1 用 vLLM（≥4k tok/s，需实测） | 10–18 | 5–8 | 14–16 | 12–15 | 5–6 | **0.8–1.5** | 46.8–64.5 | **56–77** ✓ |
| 极端（P1 19 + seed 8 + N1 2.6） | 19 | 8 | 16 | 15 | 8 | 2.6 | 68.6 | **82.3** ✗ |

**结论**：当前 58–79h 仅在“N1=2.3–2.6h 且 P1/seed 取下界附近”成立；一旦按 v0.5.2 自己的 L=600–900 用 HF generate 重算，或取资源表/seed 上界，就会破 80h。必须二选一：**N1 改用 vLLM 并给出吞吐证据**，或**缩减 N1 采样规模**，然后按实际重写 §5。

---

## §4 通过条件（v0.5.3 预期修复）

1. **N3（唯一阻塞）**：在 §3.4/§5 明确 N1 采样的 engine（vLLM 或 HF generate）、batch、实测/估计吞吐，按 L=600–900 重算 token 与 GPU-h；二选一：
   - vLLM：写 9–15M tokens / 实测吞吐（例如 ≥4000 tok/s → 0.6–1.1h）与适配器风险；
   - HF generate：把候选池缩到 1–2k / 幸存者 600–800 或 difficulty 元数据预筛，使 4090 ≤4h；
   并重写小计，断言 **×1.2 ≤80h**（必要时砍 A6′/A2 或 PPO 4h 余量）。
2. **同源对齐（S7）**：P1 上界 19h、seed SFT 2–4h/组 与预算行统一；给出“1.2 余量是否含 N1/seed”的明确说明。
3. 其余 S2/S3/S4/S5/S6/S8/S9/S10 为 P0/建议项，不阻塞。

修完这 1+1 项后，我预期判 **通过**（四维 4.5/4.5/2/4，综合 4/5），P0 审计点沿用 v0.5.1 报告 §7（DATA_CARD/题级 hash/gold 抽检/L/zero-var/math_verify/资源表实测重填），另加“N1 采样 engine+成本实测”。

---

## §5 一句话总评

**v0.5.2 把 N1/N2/N4 都修干净了（rollout 1024、fallback 无 OT3、repo id/license 补齐），R1–R6 无回退；唯一的硬伤是 N1 两阶段采样的成本仍沿用 200-token 旧口径——按 v0.5.2 自己的 L=600–900 重算，4090 可能从 2.3–2.6h 变 7–12h，58–79h 预算会破 80h；换成 vLLM 证据或缩小候选池、重写 §5 后即可通过，继续保持暂停、不租卡。**
