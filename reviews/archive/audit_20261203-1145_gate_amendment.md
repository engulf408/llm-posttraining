# Gate 判据修订 v2.3.5 评审（task-67，2026-12-03 11:45）

- 审核人：审核智能体 auditor（只读；未跑 GPU）
- 对象：`reports/GATE_CRITERIA_AMENDMENT_20261203.md`、`reviews/gate_fail_diagnosis_20261203.md`、gate FAIL 记录、`scripts/eval_c_after_gate.sh`、`src/check_gate.py`、`configs/server/tuning/rl_fix/dpo_06b_gate.yaml`
- 结论：**不通过（当前不允许重跑 gate/C）**。修订的“方向”多数合理，但 **修订未落到代码/配置/commit**，直接重跑会重复同样的 FAIL；且 C 重跑仍会 timeout。

## 0. 结论

- **不允许现在重跑 gate/C。**
- 必须先把修订落到 3 处代码/配置，并把修订与 FAIL 证据冻结在 clean commit/tag 上，再“一次”重跑。
- 修订概念本身（DPO dev 截断修复、KL/clipfrac 下限转诊断、PPO 不要求 gate 超 SFT）**可接受**，但需按下面的条件执行；否则属于“看结果后放宽阈值”。

## 1. P0（阻塞重跑）

### P0-1 DPO dev 256→512 未落地
- `configs/server/tuning/rl_fix/dpo_06b_gate.yaml:22` 仍是 `dev_max_new_tokens: 256`；修订 §2.1 要求 512。
- 当前 git status 无该文件改动；重跑 DPO 仍会在 256 截断，`best_dev_acc` 继续被低估。
- 期望：改 512；DPO best 用 512 dev 重选；重跑 gate 的 DPO dev 检查；D1 正式 eval 仍 512。

### P0-2 check_gate 的 KL/clipfrac 下限仍是硬失败
- `scripts/check_gate.py:62,63` GRPO `kl range`/`clipfrac range` 仍含 `>=0.001`/`>=0.02`；`:71,72` PPO 同。
- 修订 §2.2 要求：保留上界/`reward>0.1`/EOS/NaN，`KL>=0.001`、`clipfrac>=0.02` 改为诊断。
- 当前代码未改；重跑仍会在同两项 FAIL。
- 期望：删除/降级两个下限为 diagnostic，保留上界；记录 D1/reward 等学习信号；报告写明“低 KL/clipfrac 不作为未学习证据”。

### P0-3 C 补测脚本仍是 batch=1/timeout=3600
- `scripts/eval_c_after_gate.sh:20-25` 仍 `--batch-size 1`、`timeout 3600`；注释还写“batch=1 降低再次卡住概率”。
- 修订 §2.4 要求 `batch_size=4`（OOM 回退 2）、`timeout=7200`；当前不满足，C 300 题会再次 ~2.1h 超时。
- 期望：改为 batch4/7200（OOM 回退 2）；保留 `--verify-timeout 10`；重跑 C。

### P0-4 修订未冻结/FAIL 证据未归档
- `git status` 中 `reports/GATE_CRITERIA_AMENDMENT_20261203.md`、`reviews/gate_fail_diagnosis_20261203.md`、`scripts/eval_c_after_gate.sh` 均未跟踪；工作区还 `M EXPERIMENT_DESIGN_PRINCIPLES.md`、`M run_rl_full.sh`。当前没有 clean commit/tag 承载修订。
- 修订 §3 要求“团队四方确认 → 保留 FAIL 证据到 `reviews/gate_fail_20261203/` → 清旧 gate 输出 → 重跑一次”；当前缺 `reviews/gate_fail_20261203/`（只有诊断文档），且未 commit/tag。
- 影响：在脏工作区重跑，`versions.json.git_dirty>0`，且无法证明修订在重跑前冻结；违反“不能看到结果后放宽阈值”。
- 期望：先 commit 修订+脚本+诊断+FAIL 原始 evidence，打 tag；四方确认记录；再清旧 gate 输出，只重跑一次。

## 2. 判据修订本身是否合规

- **DPO dev 截断修复**：✅ 合理。256→512 是评测口径 bug 修复，不是放宽模型能力；same best adapter 在 512 下 0.2133 vs 256 dev 0.0867，证据自洽。
- **KL/clipfrac 下限转诊断**：⚠️ 有条件可接受。
  - 低 KL/clipfrac 确实不等于没学；上界/NaN/reward/EOS 保留；GRPO D1 0.22>SFT 0.173 支持“在学”。
  - 但这是 **看到 FAIL 后的判据修订**：必须 (a) 在重跑前冻结修订；(b) 保留原始 FAIL 和诊断；(c) 只重跑一次、不得挑结果；(d) 报告同时列原始与修订后的检查，不能只报 PASS。
  - 不应把“KL 低”直接当“没学”；也不应把“低 KL”当“方法有效”；full 主表另判。
- **PPO 不要求 gate 超 SFT**：⚠️ 有条件可接受。
  - gate 目的只是链路/稳定性；PPO D1 0.12<SFT 0.173，不能在 gate 写成“PPO 已学会/优于 SFT”，只能写“gate 链路通过，PPO 学习信号弱，full 作为 baseline”。
  - `check_gate` 不应把 PPO 的 D1 与 SFT 比成硬失败（当前也没有），但报告必须单列。
- **C batch4/timeout7200**：✅ 方向合理（300×~25s/4 ≈ 2h），但脚本未改（P0-3）。
- **一次重跑不挑结果**：✅ 原则正确；但当前没有可执行的冻结/证据归档（P0-4），需要补。

## 3. P1（重跑前建议，不单独阻塞）

1. **FAIL 证据目录**：修订 §3 要求 `reviews/gate_fail_20261203/`；当前只有 `reviews/gate_fail_diagnosis_20261203.md`。期望把原始 `gate_summary.json`/`gate_decision.json`/各 train_record 副本归档，标注 `gate_fail_YYYY...`。
2. **修订记录版本**：GATE_CRITERIA_AMENDMENT 需写“v2.3.5 / commit / tag / 四方确认人 / 时间 / 原始 FAIL 摘要”，并进入 `reports/INDEX.md`。
3. **重跑脚本**：建议一个 `scripts/rerun_gate_v235.sh`，固定清旧输出、调用 run_rl_gate、仅一次、记录 FAIL 证据；避免人工误操作/多次重跑。
4. **C 重跑顺序**：修订写“gate PASS → 补 C dev”；但 C 是 SFT 表，也可 gate 前独立补；需明确 C 不参与 gate 判据、不阻塞 gate（当前任务描述说 C batch4/timeout7200，可能被误解为 gate 前置）。建议先补 C（不占 gate GPU）或 gate 后补，写清。
5. **旧 gate 输出清理**：修订要求“清旧 gate 输出（保留 FAIL 证据）”；当前没有清理脚本/目录；建议 `archive_gate_fail.py`。
6. **报告口径**：重跑后报告需列“原始 FAIL → 修订 → 新 PASS/FAIL”的对照，不能只列新结果；PPO 低 D1 单独说明。

## 4. 是否允许重跑 gate/C

**当前不允许。** 最小放行条件：
1. 改 `dpo_06b_gate.yaml:22` 512；
2. 改 `check_gate.py` KL/clipfrac 下限为 diagnostic（保留上界）；
3. 改 `eval_c_after_gate.sh` batch4/timeout7200（OOM 回退2）；
4. 归档 FAIL 原始证据 + commit/tag + 四方确认修订；
5. 只重跑一次 gate，按修订判定；C 独立补测/不阻塞 gate。

满足 1–4 后，**允许按修订重跑 gate/C**；不允许在脏工作区或多次重跑挑结果。
