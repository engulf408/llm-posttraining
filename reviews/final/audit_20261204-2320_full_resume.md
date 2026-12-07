# Full 挂死与 resume 审计（task-75，2026-12-04 23:20）

- 审核人：审核智能体 auditor（只读；未跑 GPU）
- 对象：commit 3881179、`run_rl_full_resume.sh`、`reviews/full_monitoring/20261204_2312_hang/`、FULL_LAUNCH/VERSIONS/runs_index
- 结论：**事故处理合理，PPO s43 已 invalid，resume 只补缺失 s43 arms；无新 P0**。剩余为 provenance/status 元数据 P1（先不影响运行中的 resume）。

## 0. 已核

- **PPO s43 挂死**：partial log 312 行，step312 最后 `reward0/eos0/trunc1/KL .636`；按 PREREG，EOS=0 连续≥10 首次 **step93**，KL>0.2 单步首次 **step118**（snapshot 里 KL 连续窗口 159→168 是后段），step312 挂死；原 full/PID1060586 已 kill，raw/partial/full log 已保存。
- **PPO s43 状态**：incomplete + implementation unstable/invalid，diagnostic only，排除 primary/secondary/CI；与 PPO s42 一致。
- **Resume 脚本**：`run_rl_full_resume.sh` 只跑 `grpo 43 / grpo_kl0 43 / dapo 43`，跳过 PPO；之后 ledger 用 `dpo_pairs_06b_band.jsonl`（503）；再 `run_rl_eval.sh`，METHODS 显式排除 PPO（sft/bc/dpo/grpo/grpo_kl0/grpo_ds_control/dapo）；E marker 只一次。
- **Gate contract**：当前 gate artifacts 对 tag rl-v23.8/commit 7bfe04f/band pairs/B_band 跑 contract = **PASS**。
- **已完成 arms**：DAPO s42（250步，reward .44756，eos_last20 .975，KL0）、GRPO s42（completed）、DPO s42/s43（pairs=503，s43 best .2533）、PPO s42 invalid；PPO s43 invalid。
- full 未完成；E 未评；本地 `outputs/rl_full` 仍空（server 运行）。

## 1. P1：状态/工件元数据过期（无需重启）

1. **VERSIONS.full / full_launch 仍写旧 PID 1060586 和旧 log**：
   - `full.pid=1060586`、`full_launch.pid=1060586`、`full_launch.log=/workspace/logs/rl_full/run_rl_full_v239.log`；
   - `full.status=running_resume`、`resume_pid=1334678` 已记录，但旧的 full.pid/log 没有替换/标注“killed/resume”。
   - 期望：full_launch 增加 `status=resume_running`、`resume_pid=1334678`、`resume_log=…run_rl_full_resume_v239.log`；保留原 PID 为 `killed_pid` 历史。
2. **runs_index 的 PPO s43 仍写 `status=running (degraded/invalid snapshot)`、snapshot_steps=167、last_kl .2874**；
   - 实际已 kill：partial log 312 行、last step312、KL .636、eos0/trunc1；应改 `status=killed/hung/incomplete/invalid`，加 `partial_steps=312`、`partial_log=reviews/full_monitoring/20261204_2312_hang/...`、`original_pid=1060586`/`kill time`。
3. **Resume 的 full_launch/resume run_id** 已有 `full_resume_v239_20261204-2312`（PID1334678/log/out），但 E/ledger 完成后需回填 E marker、ledger path、resume status=completed。
4. **Ledger**：resume 脚本用 band 503 计算；`bc_data` 仍是旧 `bc_06b.jsonl`（BC reuse），报告需说明 BC 数据生成成本来源，或按 reuse 处理，不要把它当当前 run 的重新生成成本。
5. PPO s43 的 deviation 记录应以 **EOS step93 / KL step118** 为首次触发，step312 为挂死/终止点；不要写“step312 才开始退化”。

## 2. 结论

- **事故处理/PPO 隔离/resume 逻辑：通过（无新 P0）**。
- PPO s43 仍 invalid；resume 只补 GRPO/KL0/DAPO s43 + band ledger + E once，方向正确；gate contract PASS。
- **P1 元数据先修（不重启）**：VERSIONS full/full_launch 的旧 PID/log、runs_index PPO s43 状态、resume 完成状态/ledger/E marker；修完再更新 final report。
- full 未完成、E 未评；不写 DAPO 显著。
- task-75 保持 in_progress；未跑 GPU。
