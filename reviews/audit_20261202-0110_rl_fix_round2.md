# RL 修复复审 round2（task-28，2026-12-02 01:10）

- 审核人：审核智能体 auditor（只读；未改任何项目文件；未跑 GPU；CPU `pytest` 可跑）
- 对象：当前未提交工作区的 RL 修复（`rl_utils.py`、`train_grpo.py`、`train_ppo.py`、`train_dpo.py`、`run_rl_gate.sh`、`rl_fix/*.yaml`、`RL_FIX_PLAN.md`）
- 复跑：`pytest tests -q` → **208 passed**；本地 smoke 产物 `outputs/rl_smoke/{grpo,ppo,dpo,dpo_dev}/`；SFT 定稿文件仅空行 diff、`configs/server/phase_a` clean

## 0. 结论

**允许开 server gate（P0 已清零；剩余 P1 属 gate 判据校准/操作前置，不阻塞先跑诊断 gate）。**
- P0-1（实际 sampled token logprob、不人工补 EOS）已修：`rl_utils.trim_generated_ids` + `sequence_logps_from_ids`，GRPO/PPO 均改为 `prompt_ids + new_ids`；本地 smoke GRPO/PPO `eos_rate=0.0, trunc_rate=1.0`，证明没有再造 EOS。
- P1 修复已核：DPO pairs 路径统一、`run_rl_gate.sh` preflight（A/B/D/pairs/adapter/ALL_SEEDS3_DONE/SFT 进程/B_band kept≥300）；DPO `best_path/best_step` 并实际触发早停（本地 `dpo_dev`：2 steps、patience=1、best_step=1、best_dev_acc=0.25）；gate 判据数值化、PPO 加 EV、max_new_tokens=512、trunc_rate 日志。
- **剩余 P1**：① PPO EV 判据校准（随机 value head smoke EV=-8.1，40 步 gate 不宜把 EV≥0.10 当硬失败）；② DPO 最终仍保存 final 覆盖 save_dir，gate/下游必须显式用 `best_path`；③ `run_rl_gate.sh` 对已存在 B_band 只查行数，不校验 band/zero-var/adapter 版本；④ DPO gate 前需先算 SFT baseline（dev pass@1）才能用“≥SFT−2.0”判据。

## 1. P0：已清零

| 检查 | 结果 |
|---|---|
| 实际 token logprob（P0-1） | ✅ `rl_utils.py:86-117` `trim_generated_ids` 只保留到真实 EOS；`sequence_logps_from_ids` 直接用 prompt_ids+response_ids；`train_grpo.py:121-145`、`train_ppo.py:163-183` 不再 decode 后重 tokenize |
| 不人工补 EOS | ✅ `trim_generated_ids` 无 EOS 时原样返回；smoke `last_eos_rate=0.0, last_trunc_rate=1.0`（GRPO/PPO）证明未补 EOS |
| reward/logprob 同序列 | ✅ reward 只对 `kept` 文本 verify，logprob 用同一 `kept` ids；`train_ppo.py:166-174`、`train_grpo.py:122-129` |
| SFT 边界 | ✅ `src/train_sft.py` 仅空行 diff（pre-existing）；`SFTDataset` 未改；`configs/server/phase_a` clean |

## 2. 剩余 P1（不阻塞诊断 gate，但开跑前/判读时需处理）

1. **P1-A PPO EV 判据校准**：`train_ppo.py:258-265` 已记 EV；本地 smoke `last_explained_var=-8.14`（随机 value head）。`RL_FIX_PLAN.md:128` 的“EV≥0.10”在 40 步、batch=1×G4 下大概率不可达，会把“实现正确但 value head 未学”误判为失败。建议 gate 先以 `value_loss 下降≥30%` 或 `EV>−1`（诊断）判 PPO，不把 EV≥0.10 当硬失败；full run 前再预训练 value head/放宽。
2. **P1-B DPO best 使用**：`train_dpo.py:215-216` 保存 `best/`，`:228-229` 仍把 final 写入 `save_dir`；`train_record` 已记 `best_path/best_step`。`run_rl_gate.sh:85` 提示 best，但 gate 没有 DPO 评估脚本；下游必须显式用 `best/`，否则会评 final（早停时较差）。
3. **P1-C gate preflight 的 B_band 校验**：`run_rl_gate.sh:46-52` 只要已有 B_band 行数≥300 就 skip，不校验其 band/zero-var/生成 adapter；若旧文件来自 A1/A3 或旧数据，会静默用于 A2 gate。建议首次 gate 强制重建 B_band（或记录 adapter/hash 校验），并检查 `band_stats.json` 的 band∈[0.2,0.8]、zero-var<20%。
4. **P1-D DPO gate baseline**：`RL_FIX_PLAN.md:126` 判据要“dev pass@1 ≥ SFT−2.0”，但 gate 未先度量 A2 SFT 在 D.jsonl 的 pass@1；需在 DPO gate 前用同一 dev/eval verifier 算 baseline，否则判据无参照。
5. **P1-E（小）**：`run_rl_gate.sh` 仍用 `pgrep -f 'run_all_seeds3|run_seeds3_server|post_eval_a6'`；若服务器实际进程名不同，主要靠 `ALL_SEEDS3_DONE` 兜底，需确认真实 marker/进程；`PY` 默认 py312 需与服务器 env 一致。

## 3. P2（可后修）

- 208 tests 中仍只有 `tests/test_rl_utils.py` 的 CPU 单测，没有 train loop/gate 集成测试；smoke 为 1-step/32 token，不能说明学习效果。
- `dpo_06b_gate.yaml:22` `dev_max_new_tokens=256`；D 题较长，建议与 gate 512 对齐或记录截断。
- `RL_FIX_PLAN.md` 已无“dev 早停跑通”旧声明，当前写“已真触发（2 steps/patience=1/best_step=1）”，与本地 `dpo_dev/train_record.json` 一致 ✓。
- 工作区旧 dirty（`train_sft.py` 空行、`debug_a1.yaml`、DATA_CARD、download_data、sample_pairs）不是本轮 RL 改动，提交时勿混入。
- `run_rl_gate.sh` 尚无机器可读的 `gate_summary.json`/自动 pass/fail；可后补。

## 4. 允许 gate 的第一步（建议顺序）

**不要直接 `bash scripts/run_rl_gate.sh` 全跑**；先在服务器做 **不训练的 preflight + B_band 校验**：
1. 确认 `/workspace/ALL_SEEDS3_DONE` 存在，且 `pgrep` 无 SFT 队列/后置评测进程；
2. 确认 `A.jsonl/B.jsonl/D.jsonl/dpo_pairs_06b.jsonl`、A2 adapter 存在；
3. 强制重建/校验 B_band（A2 adapter、B.jsonl、N1=8、band 0.2–0.8），确认 kept≥300、band_stats 的 zero-var<20%；
4. 先算 A2 SFT 在 D.jsonl 的 dev pass@1 baseline；
5. 再跑 DPO gate（用 best_path 评估）、GRPO gate、PPO gate；PPO EV 仅作诊断，gate 硬判据先看 reward/EOS/KL/clipfrac/value_loss 趋势。
以上通过后再开 full 250 步/多 seed。

**最终：允许进入 server gate（P0 清零；P1-A～D 先做/判读时处理；第一步先 preflight+B_band+baseline，不直接全跑）。**
