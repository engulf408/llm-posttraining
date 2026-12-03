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
