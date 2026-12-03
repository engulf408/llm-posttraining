# Full 启动审计记录（2026-12-04 01:47）

- 审计人：`auditor2`（只读；未跑 GPU）
- 启动：full **已启动**，PID 1060586，输出 `/workspace/outputs/rl_full`
- 版本：full tag `rl-v23.9` = `52badc0`；gate source tag `rl-v23.8` = `7bfe04f`
- 结论：**启动记录可接受，当前无 P0；持续审计结果/结论边界。**

## 1. Provenance 核对

| 项 | 值 | 判断 |
|---|---|---|
| Full tag | `rl-v23.9` → `52badc0` | ✅ clean tag |
| Gate source tag | `rl-v23.8` → `7bfe04f` | ✅ 与 gate `versions.json.git_commit` 一致 |
| Gate artifacts | `reports/gate/` 9 件已入库（decision/summary/versions/4 records/log/B_band_manifest） | ✅ |
| DPO full pairs | `dpo_pairs_06b_band.jsonl` 503，sha 0866… | ✅ 与 gate/contract 一致 |
| B_band | 481，sha 04c8… | ✅ |
| C dev | 14/14，C JSON/marker/log | ✅ |
| Gate contract | `run_rl_full.sh` 调 `check_gate_contract.py`（PASS + tag/commit + pairs/B_band sha + dirty guard） | ✅ |
| Full 代码与 gate 差异 | `7bfe04f..52badc0` 仅 scripts/docs/gate artifacts；训练代码未见改动 | ✅ 但 full 报告需记录两 tag |

## 2. 启动纪律

- full 从 clean `rl-v23.9` 启动；gate source `rl-v23.8` 固定；
- E 只评一次；本次不跑 vLLM/pass@8；
- 预算冻结 61–79h（含 gate 65–85h），cap 100h；
- 主方法 2 seed、控制 1 seed、BC 复用、DPO B_band、PPO/GRPO/DAPO B_band——按冻结口径。

## 3. 持续审计检查点

### 训练中
1. 每完成一个 `method_06b_full_s{seed}`，核对 config（seed/adapter/data/步数）与冻结值；不得中途改 gate 判据/PREREG。
2. 核对 seed 计划：主方法 42/43；控制 `grpo_kl0`/`grpo_ds_control` 仅 42；BC 复用不训练。
3. 记录 actual generated tokens/rollout tokens/DPO 数据生成 token；DAPO dropped token；预算累计。
4. 监控 OOM/NaN/提前退出；不因单臂失败静默重启。

### E 评测（唯一一次）
5. full 完成后才评 E；检查 `E_EVAL_DONE`/marker，防止重复；不跑 pass@8/vLLM。
6. 主指标：**DAPO vs GRPO pass@1（benchmark-macro）**；D1 gate 数字（DAPO .22 vs GRPO .20）**不得当 primary**。
7. 2 seed 只报 per-seed/mean/min/max + paired CI/MDE；不写“2 seed 显著”。
8. DPO .16/PPO .18 只作弱 baseline/链路信号，不写“有效/优于 SFT”。

### LOO/abstention
9. LOO 4 臂 ×1 seed（预算紧 2 臂）；DAPO LOO 只作机制诊断，不写四机制全部有效。
10. abstention SFT/GRPO/DAPO；K12/E_business；threshold D2/K12；E_business 不当全量 E。

### 报告
11. 结论边界：gate 只是初步信号；DAPO .22 vs GRPO .20 不显著；不写 SOTA/人类偏好对齐/PHF；K12 是 GSM8K proxy；RLVR final-answer reward。
12. provenance：full tag rl-v23.9/52badc0 + gate source rl-v23.8/7bfe04f + PID/out + gate artifacts；预算 actual。

## 4. 当前判断

**启动审计通过；无 P0。** 等 full 训练/E 产物回传后继续按 §3 做结果审计；若出现中途改口径、E 重复、gate 数字当 primary、控制 seed 错配，升级为 P0。
