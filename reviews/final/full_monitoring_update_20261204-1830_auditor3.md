# Full 监控更新：PPO s43 复现退化 / DAPO s42 / DPO s43（auditor3 / task-78，2026-12-04 18:30）

- 只读、未跑 GPU、未启动/重启 full；HEAD `122232a`（`docs(full): record DAPO s42/DPO s43 and PPO s43 deviation`）；launch tag `rl-v23.9=52badc0` / gate source `rl-v23.8=7bfe04f` 不变；full 未停/未重启；E 未评。
- 证据：`reviews/full_monitoring/20261204_1822/`（DAPO s42 record、DPO s43 record、PPO s43 snapshot 167 行、full log 59.8KB）；`reviews/full_monitoring/20261204_1022/`（GRPO s42/GRPO+KL0 s42 等）；runs_index/VERSIONS/FULL_LAUNCH 已更新。

## 1. PPO s43：复现退化，额外 deviation/invalid（已核）

PPO s43 snapshot：167 行（step1–167），无 NaN，elapsed 单调。

```text
step165: reward=0, eos=0, trunc=1, avg_len=512, KL=.2715, entropy=4.65, value_loss=.056
step167: reward=0, eos=0, trunc=1, avg_len=512, KL=.2874
last20: eos_mean=.025, trunc_mean=.975, KL_mean=.2368
EOS=0 连续≥10：窗口 84→93（start84/trigger93）
KL>0.2 单步首触发：step118
```

- 与 s42 一致：reward≈0、EOS 消失、全 512 截断、KL 升高 → **PPO 退化可在 seed43 复现**，支持“PPO full 实现/长跑不稳定”的 invalid 判定；不能据此写“PPO 方法失败/有效”。
- VERSIONS 已写 `PPO seed42 + seed43 triggered PREREG §7; both invalid; other arms unaffected`；runs_index PPO s43 `degraded/invalid`（extra deviation、diagnostic only）；FULL_LAUNCH 18:22 已记录。
- **P1 修正**：FULL_LAUNCH/VERSIONS 目前只写 s43“step165 eos0/trunc1/KL>0.27”，未写 s43 首次触发窗口/KL 首步；建议补 `EOS0 84→93（trigger93）；KL>0.2 首步118`，与 s42 同样精确记录（full 后 PPO s43 仍有 500 步收尾/record）。

## 2. DAPO s42：完成，记录通过

`dapo_s42_train_record.json`：

```text
steps=250；reward_mean=.44756；eos_rate_last20=.975；trunc_rate_last20=.025；last_kl=0
batch_filled_rate=1.0；dapo_dynamic_sampling/overlong_shaping/token_level=true
overlong_penalized_total=1129；overlong_eos_penalized_total=674；nan=false；seconds=8527.7
```

- 与 DAPO 机制预期一致，无 NaN；完成 250 步；DAPO s42 记录正常。
- 不等于 DAPO 显著/优于 GRPO；最终仍以 E primary 2 seed + paired CI/MDE 判断。

## 3. DPO s43：完成，记录通过

`dpo_s43_train_record.json`：steps=62（早停）、pairs=503（band）、best_dev_acc=.25333、best_step=50、dev_rows=150、sft_replay_rows=10900、nan=false、seconds=2818.9；`best_path` 存在。

- DPO s43 正常完成；与 DPO full 用 band pairs 一致；不写 DPO 方法有效/优于 SFT。

## 4. full 进度/连续性

- 20261204_1822 full log 已出现：dpo s42 →、ppo s42 →、grpo s42 →、grpo_kl0 s42 →、grpo_ds_control s42 →、dapo s42 →、dpo s43 →；当前 PPO s43 训练中；**full 未停/未重启**，E 未评。
- GRPO s42 record 已完成（eos_last20=.93125、trunc=.06875、reward=.455、KL=.00417），runs_index 已记录。
- 当前 seed42 主/控制臂已完成；seed43 已 DPO、正在 PPO；GRPO/DAPO s43 尚未开始。

## 5. P1（不阻断 full，报告/证据前）

1. **PPO s43 精确触发点**：补 `EOS0 84→93/trigger93；KL>0.2 首步118`；PPO s43 跑满 500 的 record/final log 需落盘并标 invalid/extra deviation；PPO E 仅 appendix invalid。
2. **证据入库不完整**：`grpo_kl0_s42_train_log/record` untracked；`grpo_ds_control_s42` 的 record/log 未出现在 `reviews/full_monitoring`（full log 已显示 transition，但缺版本化工件）；`reviews/full_monitoring/20261204_1022/run_rl_full_v239.log` 与 `_1822/run_rl_full_v239.log` 被 `*.log` ignore、未入库。请 force-add/sync tail 或明确决策。
3. **BC data/ledger**：BC 数据仍由旧 2655 pairs 构建；full 后 ledger 用 band 503 重算并确认 `--bc-data` 口径。
4. **DPO dev/eval**：DPO s42 best_dev .2133、s43 .2533 vs 外部 D1 eval 口径需统一解释；不得混用。
5. **PPO 根因**：seed42/43 都退化，仍标 provisional implementation-unstable/degenerate；full 后单独诊断，不重跑 500、不改 gate/primary。
6. E 未评/只评一次；GRPO/DAPO s43 + LOO/abstention 后续；预算 actual 更新；gate 22/20 不作 primary。

## 6. 判定

- **PPO s43 复现退化：确认；PPO s43 invalid/额外 deviation：成立。**
- **DAPO s42/DPO s43 记录：通过**；full 连续性/未重启：通过；无新 P0。
- PPO 仍不作为方法结论；E/DAPO/GRPO 主结论待 full；本角色未跑 GPU、未操作 full；task-78 保持 in_progress。
