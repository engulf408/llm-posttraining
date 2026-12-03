# PPO EOS=0 诊断 / v2.3.8 aggregate EOS 修订：auditor3 独立交叉确认

- 角色：**auditor3 / task-78（持续角色）**；只读、未跑 GPU、未启动 full、未重跑 gate/C
- 时间：2026-12-03 22:38（Asia/Shanghai）
- 快照：HEAD `8e3bc8f`（`docs: sync gate canonical state and continuous baselines`）；tag `rl-v23.7` = `9d1bec6`；**v2.3.7 gate 重跑 FAIL（仅 PPO last-step EOS；本地尚无 FAIL 工件）**；v2.3.8 EOS 修订为**未提交草稿**（`GATE_CRITERIA_AMENDMENT_V238.md` + `check_gate.py`/`train_ppo.py` M）；full 未启动。
- 已读：`reviews/final/ppo_eos_diagnosis_20261203.md`、auditor2 会签 `ppo_eos_diagnosis_countersign_20261203.md`、auditor `audit_20261203-2235_ppo_eos_review.md`、`GATE_CRITERIA_AMENDMENT_V238.md`、`check_gate.py`/`train_ppo.py` diff、v2.3.7 相关文档与本地 smoke 证据。
- 结论：**有条件通过**（诊断成立、aggregate EOS 方向正确且不降阈值）；但**按当前草稿直接冻结/重跑仍不通过**，须先关闭 §3 的 P0 条件。

---

## 1. 诊断是否成立：**成立**（独立验证）

### 1.1 直接机械原因：`last_eos_rate` 只取最后一个 step 的 4 条 rollout

- `check_gate.py:72`（修订前）PPO 硬判据：
  ```text
  ppo:eos>0.05  ←  p["last_eos_rate"] > 0.05
  ```
- `train_ppo.py`：`rec["eos_rate"] = sum(eos_flags)/len(eos_flags)`；最终 `"last_eos_rate": recs[-1]["eos_rate"]`（`:275,307`）。
- PPO 配置 `batch_prompts=1`、`group_size=4`（`ppo_06b_full/gate.yaml`）→ 每 step 恰 4 条 rollout；因此 last-step 判据样本数 n=4。
- 统计上：
  - 真实 EOS 概率 p=0.5 时，4 条全截断概率 `0.5^4 = 6.25%`（诊断写 6.25% ✅）；
  - p=0.1 时，4 条全不 EOS 概率 `0.9^4 = 65.61%`（诊断/会签写 65.6% ✅）；
  - 同一 n=4 判据在 p=0.05 附近也有很高误判/误过，确认 **last-step EOS 不是稳定判据**。
- 本地独立旁证：`outputs/rl_smoke/grpo/train_record.json` `last_eos_rate=0.0`、`ppo/train_record.json` `last_eos_rate=0.0` 而其他 smoke 有 0.5/0.75，说明 last-step 0 是常见噪声，不是配置错误。

### 1.2 PPO 不是“完全没学”，但确实弱/截断偏高

- 诊断报告给 D1：SFT 0.1733、DPO 0.2067、GRPO 0.2333、**PPO 0.1667**、DAPO 0.1933；PPO format 0.4933；最后 5 step trunc 0.5–1.0、avg_len≈410–512。
- **但 v2.3.7 gate FAIL 工件（decision/summary/versions/四 records/run log）本地仓库不存在**（`reports/gate/` 为空；只有 v2.3.6 旧 PASS 的 archive），上述数字无法从仓库独立复核；诊断本身也只是“最后 5 步”摘录，未给 40 步总 `eos_count_total/samples_total`。→ **P0 evidence（§3-1）**。
- 结论边界：即使修订后 gate PASS，也只能写“PPO 是弱 baseline/链路通过、截断偏高”，不能写“PPO 有效/优于 SFT”（D1 0.1667 < SFT 0.1733）。

---

## 2. 修订方向是否合理：**方向合理；但草稿尚不能直接冻结**

### 2.1 合理点

- 修的是**估计粒度**，不是阈值：`ppo:eos_last20 > 0.05`，阈值仍 0.05，未降为 0；
- last-20 = 20 step × 4 = **80 条 rollout**（远多于 4），显著降低 last-step 假失败；符合 auditor2 会签“最后 K 步聚合、K=10–20，不用全 40 step mean”的要求（当前用 K=20，最大边界）；
- 保留 `last_eos_rate`/`trunc_rate_last20` 为诊断，不隐藏截断问题；
- 保留 reward/no_nan/KL/clipfrac/value-or-EV 等其他判据；重跑纪律写明保留 FAIL、只重跑一次完整四方法、禁止只跑 PPO 拼接、PASS 后才 final sign-off/full；
- 代码实现与草稿一致：`train_ppo` 新增 `eos_count_total/samples_total/eos_rate_mean/eos_rate_last20/trunc_rate_last20`；`check_gate` 改为 `ppo:eos_last20>0.05` + 两条 diagnostic；`rec` 已有 `"samples": len(samples)`（`:278`），`_weighted_last_k` 按 samples 加权，逻辑可用。

### 2.2 但当前草稿有 5 个 P0（不关闭则不放行）

1. **FAIL 证据与“last20 是否会 PASS”未先验证（P0-1）**
   - v2.3.7 gate FAIL 的原始工件未入库；诊断没有给出 40 步总 `eos_count_total/samples_total/last20`。
   - 必须在改判据/重跑前：归档 FAIL 工件（decision/summary/versions/4 records/run log，建议 `reviews/gate_fail_v237_20261203/` 或 `reports/archive/`）；从 v2.3.7 PPO `train_log.jsonl` 独立算出 `eos_rate_last20`，报告“按新判据会是 PASS 还是 FAIL”。否则无法证明这次修订能解决该 FAIL，重跑可能再次 FAIL。
2. **对称性问题：只改 PPO、GRPO/DAPO 仍是 last-step EOS（P0-2）**
   - `check_gate.py` 现有 `grpo:eos>0.05`（`:61`）与 `dapo:eos>0.05`（`:87`）都仍用 `last_eos_rate`；同一噪声机理对 G=8 的 GRPO/DAPO 同样存在（p=0.1 时 8 条全不 EOS 概率 43%；p=0.05 时 66%）。
   - 仅因 PPO 这次 FAIL 就只改 PPO，是把“看到结果后改口径”集中到失败方法上，gate 判据变成方法不对称。必须在 v2.3.8 amendment 中二选一并**冻结前**写清：
     - ① 将 last20 aggregate EOS 同阈值应用于 GRPO/PPO/DAPO 全部在线方法；或
     - ② 明确只改 PPO 的统计理由（PPO G=4，n=4 last-step；GRPO/DAPO G=8），并接受 GRPO/DAPO 仍用 last-step（在 PREREG/FROZEN 记录不对称）。
3. **§4 “PPO 仍失败→不阻塞 DAPO/GRPO” 目前不是可执行的 gate 决策（P0-3）**
   - 草稿 §4 写“PPO 标为 gate 不稳定 baseline；不阻塞 DAPO/GRPO 主实验；full 如实报告”。这实质把 gate 从“四方法全 PASS”改成“PPO 可 diagnostic”——是 **gate 语义变更**。
   - 但 `check_gate` 仍会在 PPO 失败时输出整体 FAIL；`run_rl_full.sh` 仍要求 `gate_decision=PASS` + contract；按当前实现若 last20 仍 ≤0.05，gate FAIL、full 仍被挡，草稿 §4 无法执行。
   - 必须在重跑前预注册机械规则：PPO 失败时 `gate_decision` 是 PASS（PPO diagnostic）还是 FAIL？full guard 如何处理？谁签最终例外？若仍 FAIL，full 是否不走、或走单独书面例外；**不得等重跑失败后再决定**。这是 auditor 2235 也点到的 P0。
4. **gate→full contract 的 tag/commit 默认未随 v2.3.8 更新（P0-4）**
   - 当前 `run_rl_gate.sh` 默认 `GATE_TAG=rl-v23.7`、`GATE_COMMIT=9d1bec6`（afef893）；`run_rl_full.sh` contract 期望默认 `rl-v23.7/9d1bec6`。
   - v2.3.8 修订计划打 new tag（草稿 §3 “计划 rl-v23.8”）；若 gate 重跑在 rl-v23.8 上写入 `GATE_TAG=rl-v23.8/新 commit`，**full contract 默认仍期望 rl-v23.7/9d1bec6 → 新 PASS 会被 full guard 拒绝**。
   - 必须在重跑前更新两处默认（或改为从 gate versions 读取/显式 env），并用合成 rl-v23.8 versions 跑一次 contract 测试；否则重跑 PASS 也无法启动 full。
5. **修订未冻结 + 实现细节待核（P0-5）**
   - amendment/code 目前 untracked/M，无 commit/tag；必须先在 clean tree 冻结（PREREG/FROZEN/current 同步、版本记录、保留 FAIL、check_gate 检查数从 40 变 42 需同步 preflight/报告口径），再从 clean tag 重跑。
   - 代码建议：`eos_count_total` 目前用 `round(eos_rate*samples)` 反推，建议直接累计 per-step `sum(eos_flags)` 计数；补一个合成 log 的单测（K=20 加权、samples=4、缺失字段、阈值边界 0.05）；确认 `_weighted_last_k` 对不足 20 步的边界（gate 40 步足够，但单测覆盖）。
   - 重跑后报告必须同时列：“v2.3.7 原始 last-step FAIL → v2.3.8 aggregate 修订 → 新 PASS/FAIL”，并保留全部历史 FAIL；禁止只重跑 PPO/拼旧结果；不得在重跑后再改判据。

---

## 3. 放行条件（P0 清单，按顺序）

1. **归档 v2.3.7 FAIL 原始证据**（decision/summary/versions/四 records/run log；raw log 如因 `*.log` ignore 需 force-add 或明确记录），并从 PPO `train_log.jsonl` 复算 `eos_rate_last20`，报告实际值/是否 >0.05。
2. **冻结 v2.3.8 amendment**：K=20 加权公式、阈值 0.05 不变、last-step/trunc 诊断、对称性选择（全在线方法或 PPO-only 理由）、§4 若仍 FAIL 的机械决策/gate 语义/full 路径、检查数 40→42、PREREG/FROZEN/current 同步； commit/tag（如 `rl-v23.8`）。
3. **更新 gate→full contract 的 tag/commit 默认/派生**：`run_rl_gate` 与 `run_rl_full` 的 GATE_TAG/GATE_COMMIT_EXPECTED 指向 v2.3.8 实际 tag/commit；用合成 versions 测试 contract 能接受新 PASS、拒绝旧 v2.3.7/v2.3.6 PASS；VERSIONS/runs_index/gate versions 同步。
4. **只重跑一次完整四方法 gate**（DPO/PPO/GRPO/DAPO，clean tag，不部分重跑）；旧 PASS/FAIL 只归档；报告列完整序列；PASS 后 final sign-off/用户授权，再 full。
5. **结论边界**：PPO D1 0.1667 < SFT 0.1733、format 0.4933、trunc 高 → 只能写“PPO 弱 baseline/链路通过”，不得写“PPO 有效/优于 SFT”；不得写“EOS 已修复”；若最后20仍 ≤0.05，按预注册规则处理（不得事后放宽）。

---

## 4. 对同行会签的交叉核对

- **auditor2（会签）**：诊断/统计判断正确；“最后 K 步聚合而非全 40 步 mean”的要求正确，草稿采用 K=20 满足上限；其 P1（若仍 FAIL 标记 PPO unstable）在我的分类中是 **P0 语义变更**，必须在重跑前预注册，不能作为事后处理。
- **auditor（audit_20261203-2235）**：诊断成立、方向可接受、要求先冻结/保留 FAIL/只重跑一次，结论与我的“有条件通过”一致；我补充了它未展开的**对称性**与 **contract tag/commit 默认**两个 P0，以及“last20 实际值需先复算”。
- 我的独立结论：**有条件通过**——诊断通过、修订方向通过；**当前草稿/未冻结状态不通过**，关闭 §3 P0 后再重跑；full 仍未启动。

---

## 5. 限制

1. 只读；未跑 GPU/训练/gate；未启动 full；未重跑 PPO/gate。
2. 本地无 v2.3.7 gate FAIL 工件与 PPO train_log，诊断中的 D1/last5 数值无法独立复算（这正是 P0-1 要求归档的原因）；local smoke 只能旁证 last-step EOS 噪声。
3. 未独立运行 pytest（本机无 torch）；`check_gate.py`/`train_ppo.py` 修改为未提交工作区版本，语法可读但未运行。
4. 本报告只新增本文件；task-78 保持 in_progress。
