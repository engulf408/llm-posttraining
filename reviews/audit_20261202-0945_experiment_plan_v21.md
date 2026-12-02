# v2.1 实验设计复审（task-31，2026-12-02 09:45）

- 审核人：审核智能体 auditor（只读，未改文件；未跑 GPU）
- 对象：`docs/design/项目2.0_v2.1_业务与DAPO_20261202.md`（221 行；**不是 current 冻结文件**）
- 对照：`docs/design/FROZEN.md`（冻结声明/变更流程）、`docs/design/current/项目2.0设计…v0.5.3.md` C1、现有代码（commit 2b05593）
- 结论：**有条件通过（设计方向/上轮 P0 已基本补上；仍有 1 个 C1 流程前置 + 4 个 P1 必须先修，才可开 0.6B gate）**

## 0. 总结

- **上一轮 P0 已修**：DAPO 四机制白名单（用户 2026-12-02 授权）、D1/D2 150/150、no-gold confidence、abstention SFT/GRPO/DAPO 基线、DAPO LOO + DS 控制、equal generated-token 主口径、Tier-1 80–103h 与砍序、token-level 可能 no-op 诚实说明，均已写入。
- **但当前不能直接开 0.6B gate**：v2.1 未晋升 `current/`，`FROZEN.md` 仍是旧冻结状态且旧 C1 明文禁 DAPO；同时 gate 判据仍无数值阈值、DAPO/risk 代码尚未实现、预算上限 103>100 且 full 训练预算偏低。修完 P1-1~P1-4 后才允许开 gate。

## 1. C1 变更是否可接受

**可接受（有条件）**：`v2.1:9-13` 记录用户 2026-12-02 授权；`:89-97` 新白名单只加 DAPO 标准四机制、不做自研 loss/不训练 RM；方向清楚。

**阻塞项 P1-1（文件流程，gate 前置）**：
- `docs/design/项目2.0_v2.1…:3,15-16` 明确“未进入 current，不修改冻结文件；复审通过后按 FROZEN §4 晋升”。
- 但 `docs/design/FROZEN.md:3-4` 仍写“实验已完成、当前不计划新实验”，`:11-14` 的 current C1（v0.5.3 `:13`）仍明文禁 DAPO/dynamic sampling。
- 期望：本轮审计通过后、**开 gate 前**按 FROZEN §4：旧 current 移入 archive、v2.1 晋升 current、更新 FROZEN 权威表/日期/变更记录与 `reviews/INDEX.md`，并把“用户 2026-12-02 授权”写入 FROZEN；否则 gate 在 FROZEN 语义下仍属“未授权 DAPO/新实验”。

## 2. D1/D2、no-gold confidence、abstention、LOO/DS 控制

- ✅ D1/D2=150/150（`v2.1:72-85`）：D1 只 RL 选型/早停，D2 只阈值，E 只报告；题级互斥；D2 150 题 CI 大已诚实写；可接受。
- ✅ no-gold confidence（`:164-169`）：多数答案频率 / format rate / answer entropy，不再用 verifier gold 做 confidence；D2 用 gold 计算 risk 来选 τ 属于**校准标签**，不是部署泄漏（E 只报）。
- ✅ abstention 基线（`:59,168`）：SFT/GRPO/DAPO 都有，不会只给主方法加业务层。
- ✅ DAPO LOO + DS 控制（`:149-160,210`）：LOO 4 臂 + “GRPO + 同 prompt 过滤/同 token 控制”；方向正确。
- ⚠️ P1-5（见 §4）：confidence 三信号如何合成一个分数、τ 是每方法独立选还是统一选、format/parse-fail 的 coverage 处理未写；D2 150 题选 τ 的 CI/ECE 需预注册。

## 3. P0/P1：C1/预算/泄漏/实现

### P1-1 [流程/C1 前置，gate 前必须关闭] 见 §1

### P1-2 [gate 判据仍非数值] 允许 gate 前必须补

- 位置：`v2.1:129-139` Gate 条件仍只有“reward 非恒 0 / zero-var 下降 / EOS/trunc 正常 / KL/clipfrac 不爆 / 无 NaN”，**没有阈值/统计定义**；只有 `gate_summary.json` 落盘要求。
- 期望：直接引用 `reports/RL_FIX_PLAN.md:114-130` 的数值口径（GRPO：reward>0.1、zero_var<0.35、EOS>0.05、KL∈[0.001,0.1]、clipfrac∈[0.02,0.5]；PPO EV 只诊断、value loss↓≥30%；DPO best/dev 基线；B_band kept≥300），并规定 gate_summary 字段；否则无法判断“通过/失败”。

### P1-3 [实现缺失，gate 前必须实现+本地 smoke]

- 代码现状：`src/grpo.py:1` 明确“无 dynamic sampling/变体”；`:47-49` 只有对称 `1±clip`，无 clip-higher；无 overlong reward shaping；全仓库 grep `risk|coverage|selective|abstain|confidence|threshold` = **NONE**（无 risk-coverage 代码）。
- v2.1 只给设计（`:44-49,61-68,149-169`），未给实现计划/配置/测试；Tier-1 预算 `:183` 只留 5h“预检/失败重跑/分析”，**未计 DAPO 四机制与 risk-coverage 的开发/调试时间**。
- 期望：开 gate 前完成：dynamic sampling（过滤全对/全错 group，记录丢弃 group/额外 rollout token）、clip-higher（分离 clip_low/clip_high）、overlong reward shaping（阈值/公式/只作用 DAPO）、risk-coverage（confidence 合成、τ、coverage/selective/wrong-accept/review、ECE）；补单测 + 本地 1-step smoke + 预算/时间。

### P1-4 [预算算术/低估]

- 位置：`v2.1:175-187`：67–86h +20% = **80.4–103.2h**，但 `:187` Tier-1 上限 **100h**；上界 103.2>100，砍序虽给出但未证明砍后≤100。
- `:178` “full 训练：BC+DPO+PPO+GRPO+DAPO，2 seed =20–25h” 明显偏低：B3c 冻结预算 P3（DPO/GRPO/PPO+BC）**14–16h/1 seed**；加 DAPO 后 5 方法×2 seed 约 30–50h，不含 E 评测/LOO/abstention。
- 期望：按每方法每 seed 的 step/token/wall-clock 重算 full 训练；把 80–103 与 cap100 对齐（先砍 LOO 评测/abstention 或明确 cap 102→100）；补实现/调试人时与 wall-clock；给 gate 后“实测更新预算”的 stop/go。

### P1-5 [risk-coverage 细节]

- 位置：`:164-169`：三信号未写合成公式；τ 是每方法独立选还是全方法统一；format/parse-fail 时 coverage 如何计；D2 150 题选 τ 的 CI/ECE 未预注册。
- 期望：明确 confidence 公式（如 `c = w1*modal_freq + w2*format_ok + w3*normalized_entropy` 或先分别单信号曲线再合成）、τ 选择规则（每方法在 D2 上按目标 wrong-accept 选，E 只报曲线）、parse-fail 默认弃答/低置信、D2 bootstrap CI 与 ECE。

### 其余 P2（可后修）

- `v2.1:68` token-level no-op 的诚实说明足够；LOO 结果若 no-op 只作诊断，不作为创新贡献。
- 2 seed 只有 1 df，`:209` 已承认；结论不要强显著。
- 1.7B Tier-2 暂不启动，合理；后续预算另算。
- 业务 proxy/step-level 限制已写；继续保持“不宣称真实课堂/SOTA”。

## 4. 是否允许进入 0.6B gate

**当前不允许直接开跑；允许进入 gate 准备（实现/本地 smoke），gate 正式开跑需先关闭 P1-1~P1-4（P1-5 可随 gate 报告补齐）。**

**开 gate 前置顺序（建议）**：
1. 按 FROZEN §4 晋升 v2.1 为 current、更新 FROZEN/INDEX，记录用户 C1 授权（P1-1）。
2. 写死数值 gate 判据 + `gate_summary.json` 字段（P1-2）。
3. 实现 DAPO 四机制 + risk-coverage，补单测/本地 smoke；确认 token-level no-op 的 LOO 处理（P1-3）。
4. 重算预算：full 训练 5 方法×2 seed 至少按 B3c 14–16h/1 seed 的实测重估，保证 80–103 与 cap100 对齐（P1-4）。
5. 以上完成后：等 SFT 3-seed 队列结束 → 0.6B gate（40–50 步，DPO 用 best、B_band kept≥300、PPO EV 只诊断）→ gate 通过才 full/LOO/abstention。

**最终：有条件通过**（设计方向与上轮 P0 已修；C1 授权已记录但 current/FROZEN 未晋升；4 个 P1 完成前不允许开 0.6B gate）。
