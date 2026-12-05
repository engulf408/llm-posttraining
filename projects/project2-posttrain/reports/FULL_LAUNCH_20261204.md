# Full 启动记录（2026-12-04）

## 启动状态

```text
launch_time：2026-12-04 01:47 CST
launch_tag：rl-v23.9 = 52badc0
gate_source_tag：rl-v23.8 = 7bfe04f
gate_artifacts_commit：22cead7
gate_decision：PASS，46 checks / 0 failed
gate_out：/workspace/outputs/rl_fix
full_out：/workspace/outputs/rl_full
server_full_pid：1060586
server_log：/workspace/logs/rl_full/run_rl_full_v239.log
```

## 启动前置校验

```text
check_gate_contract：GATE_CONTRACT_PASS
ALL_SEEDS3_DONE：OK
C_EVAL：OK（14/14）
BC adapter：OK（复用 /workspace/outputs/p3_bc_06b）
gate decision：PASS
full artifact 目录：启动前为空
```

## 方法/seed

```text
主方法：2 seed（42/43）
控制臂：1 seed（42）
BC：复用旧 adapter
DPO / PPO / GRPO / DAPO：同 B_band
E：只评一次
DAPO LOO：4 arms × 1 seed
```

## 预算

```text
full package（不含 gate）：61–79 GPU h
含 gate：65–85 GPU h
cap：100 GPU h
```

## 边界

```text
不跑 vLLM
不跑 pass@8
gate PASS 只证明链路，不证明 DAPO 显著
DAPO .22 vs GRPO .20 只是初步信号
```

## 当前

```text
full：运行中
E：未评
最终结论：待 full 完成
```


## 协议偏离记录（2026-12-04 06:30）

```text
PPO seed42 的 PREREG §7 触发点：reward=0 连续≥10 窗口 159→168（起始159/触发168）；EOS=0 连续≥10 窗口 161→170（起始161/触发170）；KL>0.2 为单步条件，首次 step64=0.2294，step90 峰值3.1387
PREREG §7 停止规则：reward 恒0 或 EOS=0 连续≥10步、KL>0.2 应停止
实际：full 编排未在 PPO 中途单独终止，继续到 500 步；按最终 500 步计，最早 KL 触发 step64 后约436步；reward/EOS 触发点后约330–332步（截至439快照约271–279步）。raw log 439 行，见 reviews/full_monitoring/20261204_0625/ppo_s42_train_log.jsonl
```

处理：

```text
PPO full 结果全部标记 implementation unstable / degenerate
不进 primary/secondary 方法结论
不算 PPO CI/排名
不写 PPO 方法失败/有效
E 若评 PPO 仅 appendix，标 invalid
```

原因：

```text
run_rl_full.sh 为整进程顺序编排，无法只终止/跳过单个 PPO arm；
停止整进程会丢失已完成 DPO 并影响 primary。
```

后续：

```text
PPO seed43 若按编排继续，只作 diagnostic，不替换/挑选 seed
full 完成后单独做 PPO 长跑诊断
```


## PPO seed43 事前决定（2026-12-04 06:35）

```text
决定：PPO seed43 若被编排执行，只作 diagnostic
不替换 PPO seed42
不参与 PPO CI/排名/方法结论
不用于挑选 seed
若预算紧，优先保证 primary GRPO/DAPO/LOO
```

原因：

```text
run_rl_full.sh 为顺序编排，无法在运行中只跳过单个 arm；
中途改脚本/杀子进程会触发 set -e 并中断后续 primary。
```

记录：

```text
PPO s42/s43 均标记 implementation unstable/degenerate
E 的 PPO 结果只作 appendix
```


## PPO 告警 raw evidence（2026-12-04 06:25）

```text
reviews/full_monitoring/20261204_0625/ppo_s42_train_log.jsonl
reviews/full_monitoring/20261204_0625/dpo_s42_train_record.json
reviews/full_monitoring/20261204_0625/run_rl_full_v239.log
```

用途：

```text
PPO seed42 step→reward/eos/trunc/KL/length 原始记录
DPO seed42 train_record
full runner log snapshot
供 auditor/auditor3 独立复算
```


## P0 修正（2026-12-04 06:45，07:00 统一口径）

```text
reward=0 连续≥10：窗口 159→168（start 159 / trigger 168）
EOS=0 连续≥10：窗口 161→170（start 161 / trigger 170）
KL>0.2：单步条件，首次 step64=0.2294；step90 峰值 3.1387
注意：187 不是 PREREG §7 触发点；187 只是旧“连续10步窗口”的第10步表述，已废弃。
按最终 500 步：KL 触发后约436步；reward/EOS 触发后约330–332步
```

equal-token ledger P0：

```text
run_rl_full.sh 旧快照仍用 dpo_pairs_06b.jsonl（2655）
DPO full 实际用 dpo_pairs_06b_band.jsonl（503）
-> full 结束后必须用 band pairs 重算 ledger，并注明 DPO 用 503
```

PPO seed43：

```text
编排无法只跳过；若随 full 跑满 500，记录额外 protocol deviation
PPO s43 仍只作 diagnostic，不进统计
```


## PPO s42 收尾/GRPO 启动（2026-12-04 06:57）

```text
PPO s42 正常退出，日志出现 ppo s42 -> /workspace/outputs/rl_full/ppo_06b_full_s42
PPO train_record 已落盘
GRPO s42 已启动（train_grpo.py）
runner 连续性确认
```

PPO final：

```text
eos_rate_last20 = 0.0
trunc_rate_last20 = 1.0
last_kl ≈ 0.73
status = degraded/invalid
```


## 2026-12-04 10:22 进度

```text
DPO s42：完成
PPO s42：完成但 invalid
GRPO s42：完成（250步；eos_last20=.931；trunc_last20=.069；reward=.455；KL=.0042）
GRPO+KL0 s42：运行中 step135/250
DAPO s42：待跑
E：未评
```

预算/时长：启动约8.5h，仍按3–4天估算。


## 2026-12-04 18:22 进度

```text
DAPO s42：完成（250步；reward .4476；eos_last20 .975；trunc_last20 .025；KL 0；dynamic/overlong 生效）
DPO s43：完成（62步早停；best_dev .2533）
PPO s43：再次退化；首触发 EOS=0 连续≥10 窗口 84→93（trigger 93），KL>0.2 单步首步 118=0.3804；reward=0 连续10未出现；step165 是观察点，不是首触发
GRPO/DAPO s43：未开始
E：未评
```

PPO s43 触发额外 protocol deviation，仅 diagnostic/invalid。


## PPO s43 记录修正（2026-12-04 18:30）

```text
EOS=0 连续≥10：窗口 84→93，trigger step93
KL>0.2 单步：首次 step118=0.3804
reward=0 连续10：未出现（偶发 .25/.5）
step165：观察点，不是 PREREG 首触发
```

PPO s43 仍 invalid / diagnostic only；跑满500则记录额外 deviation；不参与统计。


## 2026-12-04 23:12 PPO s43 挂死 + resume

```text
PPO s43 last log step312 / 500
last write 11:39 UTC
detected 15:12 UTC (stale ~3h33m)
GPU 0% util, 11.5GB memory
full PID 1060586 / PPO PID 1264579 stayed alive but no progress
```

处理：

```text
kill PPO/full
保存 partial log + full log
resume runner: skip PPO, run GRPO s43 / KL0 s43 / DAPO s43
then band-503 ledger + E once (PPO excluded)
resume PID 1334678
```

PPO s43 结果：

```text
incomplete + implementation unstable/invalid
diagnostic only; exclude from all method conclusions
```


## Resume 元数据（2026-12-04 23:20）

```text
old full pid 1060586: killed after PPO s43 hang
resume pid 1334678
resume log: /workspace/logs/rl_full/run_rl_full_resume_v239.log
PPO s43: partial step312, killed/hung/incomplete/invalid
```


## KL0 s43 计划外记录（2026-12-04 23:20）

resume 脚本原计划包含 `grpo_kl0 43`，但冻结设计控制臂仅 seed42；`run_rl_eval.sh` 会跳过 control seed≠42，因此：

```text
KL0 s43 = 计划外 arm
不进 E / primary / secondary / 控制臂统计
仅 diagnostic；记录额外 protocol deviation
预算计入 actual GPU h
```

不停止 resume（for-loop 已解析，无法只跳过该 arm）；不重跑/不替换。

## Resume provenance

```text
launch tag rl-v23.9=52badc0
resume script commit 3881179
resume PID 1334678
resume log /workspace/logs/rl_full/run_rl_full_resume_v239.log
```


## Resume 证据与预算（2026-12-04 23:20）

```text
resume log: reviews/full_monitoring/20261204_2320_resume/run_rl_full_resume_v239.log
GRPO s43 snapshot: reviews/full_monitoring/20261204_2320_resume/grpo_s43_train_log_snapshot.jsonl
GRPO s43 step1-5 正常
approx actual GPU h: 21.8 (segment1 21.4 + resume 0.3; hang 3.55 计入 wall/预算)
```


## Ledger 口径（2026-12-04 23:30）

`equal_token_ledger.py` 默认扫描全部 run；KL0 s43 是计划外 arm，因此：

```text
full 报告的方法比较使用 filtered ledger：
  include: s42 主方法/控制臂 + s43 主方法（DPO/GRPO/DAPO）
  exclude: PPO s42/s43（invalid）、KL0 s43（unplanned diagnostic）
  baseline: SFT/BC
```

resume 自动生成的 ledger 只作 actual token/GPU 审计，不直接用于方法比较；full 结束后补跑 filtered ledger 并覆盖方法比较口径。


## 2026-12-05 06:22 训练完成/E 进行

```text
DAPO s43：完成（250步；reward .4549；eos_last20 .931；trunc .069；KL 0）
KL0 s43：完成（unplanned diagnostic；不进 E/统计）
E：run_rl_eval 已启动
  SFT s42 E_gsm8k 752/1319
E_EVAL_DONE：未生成
```

训练 arm 已完成；E 评测进行中。


## 2026-12-06 02:22 E 完成（primary 初步）

```text
E_EVAL_DONE 已生成
aggregate: 50 files
SFT .3965 / BC .3969 / DPO .4026 / GRPO .4062 / DS .4069 / KL0 .4063 / DAPO .4084
```

主比较（paired macro）：

```text
DAPO vs GRPO：
  seed42 -0.269pp
  seed43 -0.174pp
  2seed mean -0.222pp
  CI 均跨 0；未观察到显著差异

DAPO vs SFT：+1.28pp，CI [-0.32,+2.88]，不显著
GRPO vs SFT：+1.01pp，CI [-0.60,+2.65]，不显著
```

结论：

```text
DAPO 未显著优于 GRPO；不能写 DAPO 显著/优于 GRPO。
```

后续：LOO / abstention 运行中，完整 full 报告待所有分析。
