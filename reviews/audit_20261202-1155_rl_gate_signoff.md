# 最终复审：v2.2 gate/final sign-off（task-41，2026-12-02 11:55）

- 审核人：审核智能体 auditor（只读；只写 `reviews/`；未改代码）
- 对象：`e82a4ab`/`7cf01bf`/`bf3557b`，`scripts/run_rl_gate.sh`、`scripts/check_gate.py`、`scripts/equal_token_ledger.py`、`scripts/aggregate_stats.py`、`src/train_grpo.py`、`configs/server/tuning/rl_fix/*`、FROZEN/current v2.2、manifests
- 复跑：`pytest tests -q` → **212 passed**；DAPO A2 real smoke 正在跑（日志到 step 10/20，未见最终 train_record）
- 结论：**有条件通过（设计/实现接近 gate-ready），但 gate 暂不放行，final sign-off 不做**——还有 2 个 gate 判据 P0（会导致 gate 必失败/误判）和 1 个 smoke 证据未完成。

## 0. 已关闭的上轮 P0

- ✅ `run_rl_gate.sh:154-168` 增加 DAPO full 训练 + D1 eval + `make_gate_summary` + `check_gate`；gate 步骤为 DPO/GRPO/PPO/DAPO。
- ✅ `FROZEN.md:3-5,40-45` 已更新：v2.2 晋升 current、C1 授权记录、final sign-off 前不启动正式 gate。
- ✅ D1/D2/K12/E_business manifests 存在；D1/D2/K12 与 E 交集 0；D1/D2/K12/E_business 有 hash/seed；`DATA_CARD` 仍可再同步（P1）。
- ✅ DAPO full/LOO 配置存在（`dapo_06b_full.yaml`、`dapo_06b_loo_no_*.yaml`）；`train_grpo` 有 DS fill、batch_filled_rate、token-level、overlong、KL=0。
- ✅ `check_gate.py` 已接 required records/evals 与 DAPO；`run_rl_gate.sh` 失败会 exit。
- ✅ 预注册 primary/MDE/CI/判定/失败条件已在 `PREREGISTRATION_RL_20261202.md`；`versions.json` 有 git/adapter/pairs hash。
- ✅ `equal_token_ledger.py` 骨架已加；`aggregate_stats.py` 题级 bootstrap 已有。

## 1. 仍阻塞 gate 的 P0

### P0-1 [check_gate 读不到 DAPO token-level 字段 → DAPO gate 必 FAIL]
- `scripts/check_gate.py:80` 要求 `d.get("dapo_token_level") is True`，但 `src/train_grpo.py:293-306` 的最终 `train_record.json` **没有写入 `dapo_token_level`**（只写 `batch_filled_rate`, `zero_var_all_mean`, etc.）；`dapo_token_level` 只在 train_log 行里（`:278`），`make_gate_summary` 只读 `train_record.json`。
- 影响：DAPO 即使训练正常，`gate_decision` 也会因该 check 失败；gate 必 FAIL，final sign-off 不可能。
- 期望：在 `train_grpo` 最终 record 增加 `dapo_token_level`（及 `dapo_overlong_shaping`/`dapo_dynamic_sampling`），或 `check_gate` 从 train_log/ first row 读取；并加一个最小 gate_summary 单测。

### P0-2 [PPO EV 被当硬失败，漏掉 value-loss 替代条件]
- `scripts/check_gate.py:69-71` 把 `ppo:ev_diagnostic` 作为 `all(checks)` 的失败项；EV<-1 即 FAIL。预注册/计划写的是 **“value loss↓≥30% 或 EV>-1（诊断）”**（`PREREGISTRATION_RL_20261202.md:64`，`EXPERIMENT_PLAN_FINAL:109`），且明确“EV 只诊断，不作硬失败”。
- 影响：随机 value head 的 PPO smoke EV=-8.14；正式 gate 若 EV 仍<-1，会被误判失败，即使 value loss 已降≥30%。
- 期望：`check_gate` 实现 **OR**：`value_loss` 首/末降≥30% 或 `EV>-1`；EV 单独标记 diagnostic，不参与 hard fail；补最小 mock 测试。

### P0-3 [DAPO full 20-step smoke 未完成，DS fill 未闭环]
- `outputs/rl_smoke/dapo_a2_real_20.log` 当前只到 **step 10/20**（reward 0.025→0.150、zero_var_all 0→0.5、KL=0、dropped=1、attempts=2），无最终 `train_record.json`；gate 要求“DS 实际填 batch、token-level 非 sample-level、overlong 带 EOS 生效”，目前只看到 DS dropped/attempts，**未看到 batch_filled_rate、最终 record、DAPO D1 eval**。
- 影响：不能以现行 smoke 作为 gate 前置证据；final sign-off 无依据。
- 期望：完成后提供 `dapo_a2_real/train_record.json`（含 `batch_filled_rate=1.0`、`dapo_token_level=true`、`last_kl=0`、EOS/trunc、reward）、`train_log.jsonl`、D1 eval；确认 DS kept 分支和 overlong 生效。

## 2. P1（不阻塞 gate 启动，但阻塞 final full/sign-off）

1. **DAPO gate 阈值与预注册不一致**：`check_gate.py:75` 用 `reward>0.05`，预注册 `PREREGISTRATION:63` 是 `reward>0.10`；DAPO gate 也不检查 `KL`/NaN（PREREG 写 KL∈[0.001,0.1]）。应统一：DAPO KL=0 例外要写明，reward 恢复 >0.10 或先改预注册（不可开 gate 后改）。
2. **equal-token ledger 不完整**：`equal_token_ledger.py:6,73` 自认 PPO 无 token 字段；`train_ppo.py` 全文件无 `generated_tokens`/`generated_tokens_total`，只有 GRPO/DAPO 有。主口径 equal generated-token 仍无法对 PPO 记账；DPO/BC 离线 token 也依赖 `--tokenizer` 手动估计。期望：train_ppo 记录 per-step generated tokens；ledger 汇总 online+offline+dropped；gate/full 报告引用。
3. **pass@8 矩阵仍未接新方法**：`eval_vllm.py` 有标准 pass@k，但 `run_p3p4p5.py:156`/`run_p5_only.py:70` 只对 selected_sft/DPO/GRPO/PPO 跑 pass@8；BC/DAPO/DAPO LOO 未接；`aggregate_stats.py:1-19` 只支持 `preds`/pass@1，不能处理 pass@8/vLLM `results` 或多 seed。期望：补 BC/DAPO/LOO pass@8；aggregate_stats 支持 vLLM results/seed 聚合。
4. **DATA_CARD 没同步 D1/D2/K12/E_business**：`data/DATA_CARD.md:106` 仍只写 D=300 RLHF dev；manifest 有，但 DATA_CARD 未列角色/hash/交集。期望：补条目（C2 可追溯）。
5. **DAPO LOO 配置/预注册**：PREREG 现在写四臂（`:85`），final plan 写四臂（`:137`），配置有 `dapo_06b_loo_no_*`；但 README 未列 LOO 表；建议补 README 和 runner，避免“配置存在但没人跑”。
6. **run_rl_gate 注释**：header 还写 preflight→DPO→GRPO→PPO，步骤标 [1/5]…[5/5] 后又有 [6/6]；不影响执行，但 audit 时易误读（P2）。
7. **2 seed/预算**：80–103 cap100 的上界仍需 final plan 的 cut 后 total 证明；2 seed 1 df，结论只能探索（文档已承认）。

## 3. DAPO full 完整性

代码层面已具备：
- DS 过滤 + 继续采样（`train_grpo.py:104-163`），记录 generated/dropped tokens、attempts、batch_filled；
- clip-higher：`grpo.py` clip_low/high（0.2/0.28）；
- token-level total-token：`train_grpo.py:219,238`；
- overlong soft：`dapo.py:21-38`，带 EOS 也罚；
- KL=0：`dapo_06b_gate.yaml:14`；
- 但 **smoke 未完成**、`check_gate` 字段缺失、gate 未验证 DS kept 分支，因此 **不能称“已验证完整”**；final sign-off 前必须补 P0-3。

## 4. 结论

- **方案/实现：有条件通过**（上轮 P0 大部分关闭；gate 脚本已含 DAPO/check_gate/FROZEN）。
- **是否允许开 0.6B gate：暂不放行**；修 **P0-1（DAPO token_level 字段）** + **P0-2（PPO EV OR value-loss）** + 完成 **P0-3 DAPO full 20-step smoke** 后可开。
- **是否 final sign-off：不做**；gate 本身还要等 SFT P5 结束、DAPO smoke 完成、check_gate 修好；full 前再关 P1-1~P1-3（equal-token/pass@8/aggregate）。
- **工件**：报告 `reviews/audit_20261202-1155_rl_gate_signoff.md`；当前 gate 未正式跑，SFT P5 仍在服务器，不抢 GPU。
