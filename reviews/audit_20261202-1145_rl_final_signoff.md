# v2.2 数据/评测/消融 + DAPO full 最终复审（task-38，2026-12-02 11:45）

- 审核人：审核智能体 auditor（只读；只写 `reviews/`；未改代码）
- 对象：`reports/EXPERIMENT_PLAN_FINAL_20261202.md`、`reports/PREREGISTRATION_RL_20261202.md`、`docs/design/项目2.0_v2.1_业务与DAPO_20261202.md` §11、`src/train_grpo.py`、`src/dapo.py`、`scripts/aggregate_stats.py`、`scripts/eval_risk_coverage.py`、`scripts/run_rl_gate.sh`、`configs/server/tuning/rl_fix/*`
- 独立核对：`pytest tests -q` → **212 passed**；D1/D2=150/150、K12=200、D1/D2/K12 与 E 交集 0；DAPO full smoke（2-step no-DS，KL=0、overlong 生效）；DAPO 20-step no-DS smoke
- 结论：**有条件通过（方案/数据/实现层面），但 final sign-off 暂不放行**——gate 脚本仍缺 DAPO full 且未执行 gate 判据；C1/FROZEN 未晋升；doc/prereg 互相矛盾。修 P0 后可开 gate，gate 通过后再 sign-off。

## 0. 上轮 P0 关闭情况

| 上轮 P0 | 状态 |
|---|---|
| D1/D2 接入、D2 泄漏 | ✅ `dpo_06b_gate.yaml:6` 已改 `D1.jsonl`；D1 只选型/早停，D2/K12 只阈值/对照；D1/D2=150/150、D1∩D2=0、D1/D2 与 A/B/C/E 交集 0（本地 manifest 核过） |
| 预注册 primary/MDE/CI/判定 | ✅ `PREREGISTRATION_RL_20261202.md` 已有 primary=pass@1、业务 primary=K12 coverage、MDE 1.5/2.0pp、paired bootstrap、失败/停止条件、判定规则；`aggregate_stats.py` 有题级 bootstrap |
| pass@8/equal-token/消融 | ⚠️ 部分：pass@8 代码存在（`scripts/eval_vllm.py:27`），但**新 5 方法矩阵/BC/DAPO/LOO 未接入**；**无 equal-token ledger 实现**；DAPO LOO 仍不一致 |
| DAPO full | ⚠️ 代码四机制已写入（DS fill、token-level total-token、overlong soft、KL=0），但**README 仍写未完成**，且 gate 未跑 DAPO；不能宣称“已验证完整” |
| gate 脚本/versions/gate_summary | ⚠️ D1/versions/gate_summary 有修，但 **`run_rl_gate.sh` 根本没有 DAPO full 步骤**，`make_gate_summary.py` 对 DAPO 缺失静默；**gate 无判据验收逻辑** |

## 1. P0（final sign-off / gate 前必须关闭）

### P0-1 [gate 脚本缺 DAPO full，gate_summary 静默漏] 
- `scripts/run_rl_gate.sh:2` 注释与主体只有 preflight→band→A2 baseline→DPO→GRPO→PPO（`:106-150`），**没有 DAPO full 的 train/eval**；而 `EXPERIMENT_PLAN_FINAL:101-116` 的 gate 明确包含 DAPO full，`make_gate_summary.py:18-21` 虽列 `dapo_06b_gate`/`dapo_D`，但缺失 `missing.evals` 列表只查 a2/dpo/grpo/ppo（`:35-38`），**DAPO 缺失不会报错**。
- 影响：gate 无法验证 DAPO full 的 DS 填 batch、token-level total-token、overlong、KL=0；gate_summary 会以“通过”外观留下未测 DAPO；最终 sign-off 可被虚假证据污染。
- 期望：在 `run_rl_gate.sh` 中加 DAPO full 训练 + D1 评测 + gate 判据；`make_gate_summary.py` 把 `dapo_06b_gate`/`dapo_D` 纳入 required 并缺失即 fail；`versions.json` 加 git commit/tokenizer hash/data manifest hash。

### P0-2 [gate 没有判据验收，只有产物汇总]
- `run_rl_gate.sh` 训练后只跑 D1 pass@1 并调用 `make_gate_summary.py`；**没有检查** reward>0.1、pre-filter zero_var<0.35、EOS>0.05、KL∈[0.001,0.1]、clipfrac∈[0.02,0.5]、DPO best vs SFT−2、PPO value loss/EV、DAPO DS 实际填 batch、token-level 非 sample-level。`make_gate_summary.py` 也只是 `read_json` 汇总，不判 pass/fail。
- 影响：`gate_summary.json` 不是 gate 决策文件；最终 sign-off 不能据此判断“gate 通过”。
- 期望：新增 `scripts/check_gate.py`（或 make_gate_summary 内置）按 PREREG §4/§6 输出每方法 `passed/failed` + `failed_reasons`；任何 required 缺失/NaN/阈值失败即 exit 1；gate_summary 写 `gate_decision: pass/fail`。

### P0-3 [C1/FROZEN 未晋升，final sign-off 无依据]
- `EXPERIMENT_PLAN_FINAL:3` 状态“方案定稿草案，待最终 sign-off 后按 FROZEN §4 晋升 current”；`FROZEN.md:4,44` 仍“实验已完成、不计划新实验、不得训练”；current C1 仍禁 DAPO。
- 影响：即使 code/gate 修好，当前 FROZEN 语义下不能合法跑 gate/最终 sign-off；v2.2 只是草案。
- 期望：本轮 sign-off 前完成旧 current→archive、v2.2 晋升 current、更新 FROZEN/INDEX、记录用户 2026-12-02 授权；或在 gate 前明确 gate 是“预实验”不写 current。

### P0-4 [doc/prereg 互相矛盾，导致 sign-off 不可复现]
- `configs/server/tuning/rl_fix/README.md:45-49` 明确“DAPO full 尚未实现，不得标完整”；`EXPERIMENT_PLAN_FINAL:201` 却写“DAPO full 四机制已实现”；`PREREGISTRATION:85` 写 DAPO LOO 只做 DS/overlong 两臂，`EXPERIMENT_PLAN_FINAL:137` 写 4 臂 LOO；`eval_risk_coverage.py:10,163` help 仍写 D2 校准，而 final plan 用 K12_calib。
- 影响：不同团队读不同文件，gate/LOO/risk 的执行与 sign-off 依据不一致。
- 期望：冻结一版最终事实：README、EXPERIMENT_PLAN_FINAL、PREREG 三处对齐 DAPO full 实现状态/LOO 臂数/risk calib 路径；删除 README 的“未实现”或把代码回退标记；PREREG 与 plan 的 LOO 臂数一致。

## 2. P1（final full/sign-off 前必须；gate 可先做）

1. **pass@8 矩阵不完整**：`eval_vllm.py:27` 有标准 pass@k，但 `run_p3p4p5.py:156`/`run_p5_only.py:70` 只对 selected_sft/DPO/GRPO/PPO 四臂跑 GSM8K/MATH-500 pass@8；**BC/DAPO/DAPO LOO 未接入**。期望：加 BC/DAPO/LOO 的 pass@8 配置；主表明确 pass@1(4 benchmark) 与 pass@8(2 benchmark) 子集，不混报。
2. **equal-token ledger 未实现**：全仓 grep 只有 `train_grpo` 的 `generated_tokens_total`，没有聚合 DPO/BC 离线数据生成 token + 在线 rollout + DAPO 丢弃 token 的 ledger 脚本/文件；`PREREGISTRATION:110` 把 ledger 当工件。期望：实现 `scripts/build_token_ledger.py`，从 train_record/sample stats 汇总每臂 total/kept/dropped；full 报告写实际 token。
3. **DAPO DS fill 未强制**：`train_grpo.py:113` `while len(accepted)<bs and attempts<dapo_max_attempts`，4 次后可接受 underfilled batch；gate 要求“DS 实际填 batch”但没有断言/失败。期望：记录 `batch_filled`，gate 要求 `batch_filled=true`；若 max_attempts 耗尽要报 underfill 而不是继续。
4. **DAPO full smoke 不足**：现有 2-step no-DS smoke 验证 KL=0/overlong；DS full 只有“全 zero-var skip”的 1-step smoke，未验证“过滤后继续采样填 batch”的 kept 分支。期望：本地 2–5 step 带 B_band 且至少一个 non-zero-var group 的 DAPO full smoke，记录 dropped/kept/attempts/ledger。
5. **aggregate_stats 只支持 pass@1/eval_bench preds**：不能处理 `eval_vllm.py` 的 `results`/pass@8，也不能按 seed 聚合；`PREREG` 的 paired CI/MDE 在主表 pass@8/coverage 上不可复现。期望：扩展 `aggregate_stats.py` 支持 pass@1/pass@8/seed 聚合；或新增 pass@8 统计脚本。
6. **DATA_CARD/manifest 未完全同步**：`data/DATA_CARD.md:106` 仍只写 D=300 RLHF dev；D1/D2/K12 未进 DATA_CARD（manifest 有）；`K12_calib_manifest` 有但 DATA_CARD 未列。期望：补 D1/D2/K12 来源/seed/hash/角色/交集。
7. **预算 cap**：`EXPERIMENT_PLAN_FINAL:142-160` 80–103h 10% buffer，cap100，上界仍 >100；cut 序需证明砍后 ≤100（尤其 103→100 需至少砍 LOO 评测/臂）。期望：预算表加“cut 后 total”列。
8. **2 seed 统计**：`PREREG:50` 2 seed 只有 1 df；主表需报 seed 范围/CI，不要把 2 seed 当显著；已在文档承认，保持。

## 3. 数据/评测一致性核对

- ✅ D1/D2/K12：D1=150（RL 选型/早停）、D2=150（通用 dev，不做选择）、K12=200（abstention τ）；D1∩D2=0；D1/D2/K12 与 A/B/C/E 交集 0；K12 来自 GSM8K train，A6 业务表排除；E 只评一次。
- ✅ DPO `dev_data=D1.jsonl`；D2 不再进 DPO early stop；K12 只给 `eval_risk_coverage --calib`；risk script 已有 `threshold_feasible=false` fallback。
- ⚠️ `eval_risk_coverage.py` 的 help/arg 仍写 D2，需改为 K12；实际路径可传 K12，但易误用。
- ⚠️ `aggregate_stats.py` 的 `significant_at_mde` 逻辑正确（CI 不含 0 且 |Δ|≥MDE），但只支持 preds/pass@1；主表 pass@8/coverage 需另接。
- ✅ `eval_vllm.py` pass@k 标准；`eval_bench.py` pass@1/format；`eval_ppl.py` F；`eval_risk_coverage.py` no-gold confidence/ECE/CI。

## 4. DAPO full 完整性结论

**代码层面接近完整**：
- DS：过滤 group + 继续采样（`train_grpo.py:104-163`）；
- clip-higher：`grpo.py` clip_low/high，0.2/0.28；
- token-level total-token：`train_grpo.py:216,235`；
- overlong soft：`dapo.py:21-38`，带 EOS 也按长度罚；
- KL=0：`dapo_06b_gate.yaml:14`；KL=0.02 稳定性对照可在 config 另配。
**但不能称“已验证完整”**：README 仍写未实现；gate 未跑 DAPO；DS fill 不强制；DS full smoke 未覆盖 kept 分支；LOO 臂数与 PREREG 不一致。修 P0-1/P0-2 + P1-3/P1-4 后才能称 gate 验证。

## 5. 是否允许最终 sign-off

**暂不放行 final sign-off。** 条件：
1. 关闭 **P0-1~P0-4**（DAPO gate + gate decision + FROZEN/current + docs 对齐）；
2. P1-1~P1-4 在 full/sign-off 前关闭（pass@8 矩阵、ledger、DS fill、DAPO full smoke）；
3. 完成 0.6B gate（含 DAPO），按 PREREG 数值判据生成 `gate_decision=pass/fail`；
4. gate 通过后 full 2 seed + LOO + abstention，E 只评一次，按预注册 primary/CI/MDE 出结论。

**方案层面：有条件通过；最终 sign-off：不通过（当前证据链缺 DAPO gate/FROZEN/文档一致性）。**
