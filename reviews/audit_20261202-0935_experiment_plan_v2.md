# 实验方案 V2 技术可行性/公平性评审（task-30，2026-12-02）

- 审核人：审核智能体 auditor（只读；未改任何项目文件；未跑 GPU）
- 对象：`projects/project2-posttrain/reports/EXPERIMENT_PLAN_V2.md`（172 行）
- 对照：当前冻结设计 `docs/design/current/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.3.md` §0 C1，
  `docs/design/current/项目2.0_PlanB3c_逻辑驱动_100h_v2.md`，现有代码状态（commit `2b05593`）
- 结论先行：**不通过（当前不能按 V2 直接开跑；3 个 P0 必须先修）**。方案方向（同起点/同 B/E/同 verifier、
  离线 vs 在线分开报告算力、0.6B 先行、D dev 选阈值）是对的，但 **DAPO 与当前 C1 学生边界直接冲突**、
  **完全没有预算/止损**、**risk-coverage 的 confidence 定义会用 gold verifier 造成泄漏且代码不存在**。

---

## 0. 结论

**不通过**。必须修：
1. **P0-1 C1 冲突**：当前冻结设计 C1 明确禁 DAPO/dynamic sampling；V2 却把 DAPO 四机制当主创新方法，且全文未提 C1。必须先拿到用户对 C1 的**书面放宽**并更新 `docs/design/current` 版本，或删掉 DAPO/dynamic sampling（只保留 DPO/PPO/GRPO 标准形式）。
2. **P0-2 无预算/止损**：V2 无 GPU 小时、wall-clock、成本、Tier-1/砍法；按现有 B3c 预算（DPO/GRPO/PPO/BC 约 14–16h/1 seed）扩展为 5 方法 ×2 seeds ×250 步 + DAPO 5 路消融 + risk-coverage k=8 ×E/D + 1.7B 4 方法，**单张 4090 远超可用预算**；不先给预算和分阶段砍法，gate 后必然失控。
3. **P0-3 risk-coverage 的 confidence 不可部署/有 gold 泄漏**：V2 §4 Stage4 写“self-consistency / verifier 一致率 = confidence”，但现有 `reward_verifier`/`eval_verifier` 都需要 gold；用 gold 判对错做 confidence 是**离线评测泄漏**，部署时不可用；且全仓库**没有 risk/coverage/abstain/confidence 代码**。需定义无需 gold 的 confidence（如 k=8 多数答案频率/格式+自一致性），并实现阈值 τ、coverage/selective accuracy/wrong-accept/review 指标。

---

## 1. 通过/合理项

- **同起点/同数据/同评测**：V2 §3 明确所有方法从 A2 SFT adapter、同 B prompt、同 verifier、同 E test；✅。
- **业务定位谨慎**：§1 明确 public-data proxy、不声称真实课堂；✅ 不过度声明。
- **旧结果处理**：§7 承认 DPO/PPO 旧结果不可用、在线/离线算力不可直接对齐；✅。
- **0.6B 先行**：§4 Stage1/2 先 0.6B gate 再 full，1.7B 只选 D1/DPO/GRPO/DAPO；方向合理（预算另说）。
- **risk-coverage 数据切分原则**：D dev 选阈值、E test 只报告；原则正确（confidence 与实现见 P0-3）。
- **“不宣称新算法/SOTA”**：§6 已写；✅。

---

## 2. P0 必须修（按优先级）

### P0-1 [约束] DAPO/dynamic sampling 与 C1 学生边界冲突

- 位置：`EXPERIMENT_PLAN_V2.md:5,41-49,96-105`（DAPO 四机制、主创新）；冻结设计
  `docs/design/current/项目2.0设计…v0.5.3.md:13` C1 明文“禁：**DAPO/dynamic sampling**、…自研 loss/RL 变体”；
  B3c v2 `:109` 也写“训练中不做 dynamic sampling”。
- 影响：若按 V2 实现 DAPO，直接违反用户此前硬约束；实现审计会判超纲；也不能只在 plan 里默认放宽。
- 期望：二选一并写清：
  - (a) 用户**书面同意**放宽 C1（记录在案），更新 `docs/design/current` C1 白名单/版本（新增 DAPO 四机制、dynamic sampling、overlong reward shaping 的允许范围），再重审；
  - (b) 不越 C1：删 DAPO/dynamic sampling，保留 SFT/BC/DPO/PPO/GRPO + risk-coverage；创新点改为“同协议对比 + risk-coverage 业务评测”，不再把 DAPO 当主方法。

### P0-2 [预算] 方案无 GPU h/wall-clock/成本/止损，当前规模不可执行

- 位置：V2 全文无预算章节（grep `预算|GPU|小时|成本|¥|timeline` 仅 `:92` “等 generated-token 预算”与 `:168` 提问，无数字）；
  B3c 冻结预算约 56–78h（1 seed，DPO/GRPO/PPO/BC）；V2 新增 DAPO + 五路消融 + 2 seed + risk-coverage k=8 ×E/D + 1.7B。
- 影响：0.6B 5 方法×2 seed×250 步 + DAPO 5 变体×2 seed + 1.7B 4 方法×2 seed + k=8 评测，保守估计远超 150–250 GPU h；
  单张 4090（用户已开）无法在投递窗口内完成；没有 Tier-1/砍法，gate 通过后也会失控。
- 期望：加“预算与止损”章节：每方法每 seed 的 GPU h/生成 token/wall-clock；给出 **Tier-1（必做）/Tier-2（余量）/Tier-3（砍）** 配置与门禁；
  明确 1.7B 在何预算/何时才做；与现有 B3c 预算对账（若新增 DAPO/risk-coverage，需从原预算中砍哪些）。

### P0-3 [业务/泄漏] risk-coverage confidence 必须无 gold、需实现；D dev 选阈值与 RL 选型需隔离

- 位置：V2 `:110-113`；现有 `src/reward_verifier.py`、`src/eval_verifier.py` 的 `verify(pred,gold)` 都需 gold；
  全仓库 grep `risk|coverage|selective|abstain|confidence|threshold` = **NONE**。
- 影响：用 gold 判对错做 confidence = 泄漏；E test 上的覆盖率不可信；且无代码、无阈值/指标实现。
- 期望：
  1. 定义**部署可用 confidence**：k=8 自采样多数答案频率（modal frequency）、答案可解析/格式正确、答案熵（或 self-consistency 一致率）；**禁止用 gold**；
  2. 写清 coverage（accepted/total）、selective accuracy（accepted 中正确率）、wrong-accept rate（accepted 中错误占比）、review rate；
  3. 阈值 τ 在 D dev 上按目标 risk 选（如 wrong-accept≤2% 或 selective accuracy≥x），E test 只报曲线；**D dev 若同时用于 RL early-stop/选型，需切分 D dev 为 RL-dev / threshold-dev**，否则阈值选择偏差；
  4. 实现 `risk_coverage.py`/eval 脚本；k=8 × E(2519)/D(300) 的 token/时间计入预算。

---

## 3. P1（不阻塞文档评审，但开跑前必须定）

1. **公平比较的“主预算”未定**：V2 `:58` 只“报告 generated tokens/步数/wall-clock”，`:92` 又说“250 步或等 generated-token 预算”，两者冲突/未选主口径。建议预注册：
   - 主口径 **equal generated-token budget**（含 DPO/BC 的离线数据生成 token + PPO/GRPO/DAPO rollout token，DAPO dynamic sampling 丢弃的 group 也要计入）；
   - 副口径 equal wall-clock/GPU h；
   - 报告每个方法实际步数、unique prompts、G 值（PPO G=4、GRPO/DAPO G=8）。
2. **DAPO 四机制实现**：
   - dynamic sampling：现有 `grpo.py:1` 明确无；需在 `train_grpo` 加“丢弃全对/全错 group”，并记录被丢 group/额外 rollout 成本；
   - clip-higher：`grpo.py:47-49` 只对称 `1±clip`，需加 `clip_low/clip_high`；
   - **token-level loss：现有 `grpo_loss` 已经是 token-level mask 归一化（`:51`），DAPO 的“token-level”在现有 GRPO 上可能无增量**；消融需先实现 sequence-level 基线，否则“+token-level”是 no-op；
   - overlong reward shaping：现有 reward 仅 correctness（`reward_verifier.verify`），需定义 overlong 阈值/惩罚公式并只作用于 DAPO 消融；必须说明不改变其他方法 reward。
3. **DAPO vs GRPO 公平性**：dynamic sampling 改变有效 prompt 分布（丢弃全对/全错），需与 GRPO 在同一**有效 prompt 分布**或同一 generated-token 预算下比较；否则“DAPO 更好”可能是 prompt 难度筛选。
4. **gate 判据**：V2 Stage1 `:77-83` 仍是“非恒0/下降/不爆/无NaN”模糊口径；应直接采用 `reports/RL_FIX_PLAN.md:114-130` 的数值判据（含 PPO EV 只作诊断、DPO best、B_band kept≥300、zero-var<0.35 等）。
5. **2 seed**：V2 `:60,91` 2 seed 起步；2 seeds 只有 1 df，不足以做 seed-level CI/显著性；可作探索，但结论必须写“2 seed、不做强显著声明”；DAPO/GRPO 若补 3 seed 需先给预算。
6. **1.7B**：V2 `:115-126` 只列 D1/DPO/GRPO/DAPO，无硬件/预算；1.7B GRPO/DAPO 需 A100 40G（B3c 已定 1.7B GRPO 用 A100），DAPO 1.7B 显存/步数需单独核算；建议 1.7B 先只做 D1/DPO/GRPO，DAPO 1.7B 仅在 0.6B DAPO 有正信号且余量时。
7. **离线/在线报告**：V2 已写不宣称等算力；但需在结果表里固定列：generated tokens（训练+数据生成）、训练步数、unique prompts、wall-clock/GPU h、每方法 G/rollout 配置；不要只报“训练步数”。

---

## 4. P2（可后修/文字）

- 业务 proxy caveat 已写；建议在标题/摘要也写“公开数据代理，不是生产验证”。
- 1.7B 与 0.6B 的适用边界需在结论中限定，不得跨规模外推。
- DAPO 若保留，不能写“主创新方法/论文方法适配”过度；建议写“DAPO-style 复现与消融”并明确非新算法。
- D dev 同时用于 RL 选型和 threshold 选型的问题（见 P0-3）需切分或交叉拟合。
- risk-coverage 的 k=8 × E(2519) 生成成本需写进预算；per-method 阈值选择需报告曲线而非单点。

---

## 5. 建议执行顺序（若 P0 修完）

1. **先定 C1**：用户书面确认 DAPO 例外并更新冻结设计；否则删 DAPO/dynamic sampling，保留 GRPO。
2. **写预算/止损**：以现有 B3c 56–78h 为基线，新增 DAPO/risk-coverage 从原预算里砍（如减 1.7B、减 seed、减 full 组），给 Tier-1/2/3。
3. **实现 + 单测**：DAPO 四机制（若允许）、risk-coverage confidence/τ/指标、BB_band/ gate 预检；本地 smoke。
4. **公平协议预注册**：equal generated-token（含离线数据生成）主口径 + equal wall-clock 副口径；G/步数/unique prompts 记录。
5. **0.6B gate**：DPO/PPO/GRPO/DAPO 40–50 步，用 `RL_FIX_PLAN` 数值判据 + DPO best + B_band kept≥300；gate 不过不上 full。
6. **0.6B full（2 seed）**：只跑 gate 通过的方法；DAPO 消融（add-one）只在 DAPO full 有信号后做。
7. **risk-coverage**：D dev 选 τ（与 RL-dev 切分），E test 一次报告；随后 1.7B 只选 D1/DPO/GRPO（DAPO 视 0.6B 信号与预算）。

**最终：不通过（3 个 P0：C1 冲突、无预算、risk-coverage confidence/实现）；修完 P0 + P1 预算/判据/实现后可复审转有条件通过。**
