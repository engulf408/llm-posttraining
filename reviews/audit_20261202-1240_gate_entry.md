# Gate-entry 审批（v2.2，task-44，2026-12-02 12:40）

- 审核人：审核智能体 auditor（只读；只写 `reviews/`）
- 对象：`1c576ee` + `reports/DAPO_FULL_SMOKE.md`、`scripts/check_gate.py`、`scripts/run_rl_gate.sh`、`src/train_grpo.py`、`src/train_ppo.py`、`docs/design/FROZEN.md`
- 复跑：`pytest tests -q` → **212 passed**；DAPO full B_band smoke 20/20 完成
- 结论：**技术 gate-entry 通过；流程 gate-entry 暂不允许直接跑**——FROZEN 仍写“final sign-off 前不得启动正式 0.6B gate”，与“gate-entry 审批、final sign-off 在 gate PASS 后”的顺序冲突。只需先改 FROZEN 这一处（最小 P0），即可在 SFT P5 结束后跑 gate；本次不是 final sign-off。

## 0. 已验证的 gate-entry 技术项

### DAPO full smoke（B_band，20/20）
- `outputs/rl_smoke/dapo_a2_band/train_record.json`：
  - `steps=20`、`reward_mean=0.3603`、`zero_var_all_mean=0.0`、`batch_filled_rate=1.0`；
  - `last_eos_rate=0.75`、`last_trunc_rate=0.25`、`last_kl=0.0`、`last_clipfrac≈0.000586`；
  - `overlong_penalized_total=118`、`overlong_eos_penalized_total=71`；
  - `dapo_dynamic_sampling=true`、`dapo_overlong_shaping=true`、`dapo_token_level=true`。
- `train_log.jsonl` 20/20：每步 `batch_filled=true`、`dapo_token_level=true`、`kl=0`，带 EOS 的 overlong 也计数（71），DS 丢弃/attempts 有记录；未出现 NaN。
- D1 eval（A2 起点/同 adapter）：`n=150, pass@1=0.1733, format_rate=0.7133, verify_timeouts=0`。
- 报告明确限定：B_band 本地仅 32 题、20 步只验证机制，不替代正式 gate（`DAPO_FULL_SMOKE.md:46-51`）；正式 gate 必须 B_band≥300、40–50 步、D1。

### check_gate 修复
- `check_gate.py:81-89` DAPO 现在检查 `reward>0.10`、`zero_var_all<0.35`、EOS、clipfrac、`batch_filled_rate>=0.9`、`dapo_token_level`、`dapo_overlong_shaping`、`kl=0`、NaN。
- `train_grpo.py:303-322` 最终 `train_record` 已写 `batch_filled_rate`、`dapo_token_level`、`dapo_overlong_shaping`、`overlong_eos_penalized_total`，不再读不到字段。
- `check_gate.py:73-77` PPO 改为 `value_loss_reduction>=0.3` **或** `EV>-1`；`train_ppo.py:311` 已写 `value_loss_reduction`，EV 仅 diagnostic。
- `run_rl_gate.sh:154-168` 已有 DAPO full train+D1 eval+summary+check_gate。
- **212 tests passed**；git working tree clean；DAPO smoke 证据与报告数字一致。

## 1. 最小 P0（gate-entry 流程）

**P0-1 FROZEN 与本次 gate-entry 顺序冲突**
- `docs/design/FROZEN.md:4`：“团队 final sign-off 尚未完成，sign-off 前不启动正式 gate/训练”；
- `docs/design/FROZEN.md:46`：“final sign-off 前不得启动正式 0.6B gate / full / 1.7B 训练”。
- 但本次审批明确是 **gate-entry 审批，不是 final sign-off**；final sign-off 要在 gate PASS 后。当前文本下，按 FROZEN 不能合法开 gate。
- 期望：先改 FROZEN 的两处（以及 §5 变更记录）为：
  **gate-entry approval → 0.6B gate → gate PASS → final sign-off/full**；
  或由用户/architect 给同义书面例外。改完后 gate 即可在 SFT P5 结束后跑。

## 2. 不阻塞 gate-entry 的 P1（full/final sign-off 前）

1. **check_gate 与 PREREG 的 DPO 判据不完全一致**：`check_gate.py:54-55` 增加 `margin_last20>0` 与 `acc_last20>=0.5`，PREREG 只写“margin/acc 非退化”；acc≥0.5 可能误杀合法 DPO gate。建议改成“相对首步不退化/在阈值内”，或同步 PREREG。
2. **mock gate 目前是 FAIL**：`outputs/rl_smoke/mock_gate_decision.json` 的 evals 是空 dict（`dpo_best_D={}` 等），check_gate 判 eval 缺失；真实 gate 会写 eval，但建议补一个 evals 非空的端到端 mock 测试，确保 `gate_decision=PASS` 路径可复现。
3. **equal-token ledger 仍不完整**：`equal_token_ledger.py:6,73` 备注 PPO 无 token 字段；`train_ppo.py` 无 generated tokens，DPO/BC 仍靠 `--tokenizer` 估计。gate 不阻塞，但 full/最终结论的主口径需要补。
4. **pass@8 矩阵/aggregate_stats**：旧 runner 仍只覆盖 selected_sft/DPO/GRPO/PPO；BC/DAPO/LOO 未接；`aggregate_stats.py` 只支持 preds/pass@1、多 seed/vLLM results 不支持。gate 不阻塞，full/sign-off 前补。
5. **DAPO LOO/README/预算**：README 未列 LOO 表；预算 80–103>cap100 的 cut 后 total 仍需证明；2 seed 只有 1 df，结论只能探索。
6. **DATA_CARD** 可再补 D1/D2/K12/E_business（manifest 已有）；`run_rl_gate.sh` header/steps 仍写 5 步而实际 6 步（P2）。

## 3. 结论

- **gate-entry 技术条件：通过**（DAPO full smoke、check_gate 字段/PPO EV/DAPO 判据、212 tests、repo clean 均已核；DAPO full 可称“机制已本地验证”，不是正式 gate 结果）。
- **是否允许 SFT P5 结束后跑 0.6B gate：暂不允许直接跑；最小 P0 只有一个——先修 FROZEN 的 gate/sign-off 顺序。** 修完后**允许**在 SFT P5 结束、GPU 空闲、B_band≥300 时按 v2.2 跑 0.6B gate（DPO/PPO/GRPO/DAPO）。
- **final sign-off：不在本次**；按用户定义，需 gate PASS 后另行审批。
