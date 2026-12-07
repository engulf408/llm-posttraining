# Full 事故：PPO s43 挂死 + resume 独立核验（auditor3 / task-78，2026-12-04 23:15）

- 只读、未跑 GPU；当前 HEAD `3881179`（`fix(full): stop hung PPO s43 and resume missing s43 arms`）；launch tag `rl-v23.9=52badc0` / gate source `rl-v23.8=7bfe04f` 不变；原 full 已停止、resume PID 1334678 运行中；E 未评。
- 证据：`reviews/full_monitoring/20261204_2312_hang/ppo_s43_train_log_partial.jsonl`（312 行，tracked）；`run_rl_full_v239.log`（62.8KB，本地/`*.log` ignored）；`FULL_LAUNCH` 23:12 incident 段；VERSIONS `full.status=running_resume`/incident/resume_pid；runs_index `full_resume`；`scripts/run_rl_full_resume.sh`。

> **结论：有条件通过（PPO 挂死处理/PPO skip 合理；但 resume 含 1 个未预注册的 GRPO+KL0 s43 控制臂，属执行/协议 P0，需立即处理）。**
> PPO s43 证据支持 incomplete/hang + invalid，skip 正确；E 只评一次、PPO 排除。**但 resume 计划跑 GRPO s43 / GRPO+KL0 s43 / DAPO s43，其中 GRPO+KL0 s43 违反“控制臂仅 seed42”的冻结计划；且 `run_rl_eval.sh` 明确跳过 control seed≠42，故该臂训练后不会被 E 使用，纯属浪费且造成 KL0/DS 控制臂 seed 不对称。** 若 Lead 不取消/不记录为额外 deviation 并排除，则本事故处理**不通过**。

## 1. PPO s43 挂死证据（已核）

- partial log：**312 行，step1–312**；无 NaN；step312：reward 0、eos0、trunc1、avg_len512、KL=.6361、entropy=6.02、value_loss=.0233、elapsed=9890.1s；last20 eos .1625、KL .967。
- full log 最后 PPO 行 step310（tee 缓冲），之后无 step 输出；与“last write 11:39 UTC / detected 15:12 UTC → stale 3h33m”一致。
- 原 full PID 1060586 / PPO PID 1264579 alive but no progress；GPU 0% util/11.5GB；kill 后 resume PID 1334678；FULL_LAUNCH/VERSIONS/runs_index 均记录。
- 判定：**PPO s43 incomplete + hang/invalid**；不是“PPO 方法失败/有效”证据；PPO s42（退化）与 s43（挂死）均 invalid；E 排除 PPO（resume METHODS 不含 ppo），正确。

## 2. P0：resume 多跑 GRPO+KL0 s43（未预注册控制臂）

- `scripts/run_rl_full_resume.sh`：
  ```text
  for spec in "grpo 43" "grpo_kl0 43" "dapo 43"; ...
  METHODS="sft bc dpo grpo grpo_kl0 grpo_ds_control dapo" bash run_rl_eval.sh ...
  ```
- 冻结计划：控制臂 `grpo_kl0` / `grpo_ds_control` **仅 seed42**；resume 跑 `grpo_kl0 43` 违反 17-run/1-seed control 计划；
- `run_rl_eval.sh:48-49` 明确：`if CONTROLS contains method && seed !=42 → continue`，即 **KL0 s43 训练后不会被 E 评测**；
- 后果：多耗约 250 步 GRPO 训练（~? GPU h）；KL0 变成 2 seed、DS control 仍 1 seed，控制臂不对称；若报告用 KL0 s43 训练指标，属计划外；若不用，纯浪费。
- 处理（按优先级）：
  1. **在 KL0 s43 启动前取消/跳过该 arm**（当前 resume 先跑 GRPO s43，KL0 尚未开始；最干净是修改 resume 脚本/运行编排只跑 GRPO s43/DAPO s43，或单独 kill 到 KL0 前重新 resume）；
  2. 若无法跳过（脚本已进 KL0），必须 **记录额外 protocol deviation**、KL0 s43 标 diagnostic、**不进入 E/任何主/次分析**，run 数/预算更新；不得把它写成 17-run 计划的一部分；
  3. 不要用 KL0 s43 替换/补 seed42；DS control 仍只 seed42。

## 3. Resume/E-once/剩余风险

- resume 从 GRPO s43 开始（已完成 DPO s43/seed42 全部；PPO s43 skip）；SFT/BC reuse、E-once 保持不变；E 尚未评。
- **resume provenance**：`run_rl_full_resume.sh` 是 launch tag `rl-v23.9=52badc0` 之后 commit `3881179` 的新脚本；final 报告需记录 `full launch tag 52badc0 / resume commit 3881179 / resume PID 1334678`，不能把 resume 代码当作 launch tag 内容。
- **E/LOO/abstention**：resume 只跑 GRPO/KL0/DAPO s43 + ledger + E once；LOO/abstention 仍未启动，需后续按计划单独跑；E 只能评一次，PPO 不评。
- **证据**：`run_rl_full_v239.log`（2312_hang）被 `*.log` ignore、未入库；partial log 已 tracked；resume log `/workspace/logs/rl_full/run_rl_full_resume_v239.log` 需回传/force-add；GRPO/DAPO s43 record/日志完成后入库。
- **预算**：PPO s43 挂死 3h33m + KL0 s43 计划外 ~250 步；actual GPU h 更新；主方法 2 seed 不砍。

## 4. P1（不阻断，full 报告前）

1. PPO s43 partial/invalid 记录写入 runs_index/最终报告（incomplete/hang；不是方法结论）；PPO s42 退化 + s43 hang 都 invalid。
2. GRPO s43/DAPO s43 记录/训练 log/E 结果后续同步；E 只评一次。
3. BC data 仍旧 2655 pairs；resume ledger 已用 band 503，但 `--bc-data` 与 BC 构建仍需说明。
4. DPO dev .2133/.2533 vs D1 eval 口径；PPO 根因 provisional。
5. `grpo_ds_control_s42`/`grpo_kl0_s42` 证据入库状态（前一轮 P1）；full logs 入库。
6. DAPO s42/DPO s43/GRPO s42 记录已核通过（前一轮/本轮），无新问题。

## 5. 判定

- **PPO s43 挂死 → incomplete/invalid、skip：通过。**
- **resume 跑 GRPO/KL0/DAPO s43 + E once：在修复/记录 KL0 s43 问题后通过；当前按原脚本直接跑完则 P0（未预注册控制臂 + E 不用 + 浪费/不对称）。**
- 本角色未跑 GPU、未操作 full；task-78 保持 in_progress；等 resume 进度/GRPO s43 首条记录与 E 状态继续核。
