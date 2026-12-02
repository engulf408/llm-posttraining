# 外部复审 v2.2 最终 sign-off 检查（task-39）

- 审查人：`auditor2`（只读；只写本报告）
- 时间：2026-12-02 11:35（Asia/Shanghai）
- 对象：`reports/EXPERIMENT_PLAN_FINAL_20261202.md`、`reports/PREREGISTRATION_RL_20261202.md`、K12 manifest、`src/dapo.py`、`src/train_grpo.py`、`scripts/run_rl_gate.sh`、`scripts/make_gate_summary.py`、`scripts/aggregate_stats.py`、`configs/server/tuning/rl_fix/`
- 结论：**不通过（当前不能最终 sign-off）；不是设计层大问题，而是 DAPO gate/full 工件接线和版本一致性还差 P0。**

---

## 已确认修好的部分

- **K12_calib**：200 题，来自 GSM8K train（A6），E 交集 0；A6 已见，业务表已排除 A6；A2/BC/DPO/PPO/GRPO/DAPO 未训练 GSM8K——这个拆分口径成立。
- **预注册**：primary pass@1 / K12 coverage、MDE 1.5pp/2.0pp、paired bootstrap 10,000、E 只评一次、技术/业务冲突并列报告、E 不参与选型——已写清。
- **DAPO full 代码**：`train_grpo.py` 已实现 DS 填 batch、token-level total-token、overlong 软惩罚（带/不带 EOS）、clip-higher 0.2/0.28、`kl_coef=0.0` 配置；`dapo.py` overlong 已改为软惩罚；方向正确。
- **数据 manifest**：A/B/C/D/D1/D2/K12/E 行数 + sha256 + 交集表；D1/D2 150/150、K12&E=0。
- **预算**：73–94h pre，10% buffer 80–103h，cap 100h；砍序明确。

---

## 必须修项（P0，修完才能 sign-off）

1. **`run_rl_gate.sh` 没有 DAPO gate**
   - 脚本只有 DPO → GRPO → PPO（`[3/5]`–`[5/5]`），只读/写出 `dpo_06b_gate`、`grpo_06b_gate`、`ppo_06b_gate`；`dapo_06b_gate.yaml` 存在但没有被调用、没有 `dapo_D` 评测。
   - 必须加：DAPO full 40–50 步 → D1 eval → `dapo_D.json`；gate_summary 检查 DAPO；preflight 校验 `dapo_06b_gate` 配置/依赖。
   - 否则“DAPO gate/full 已跑”无法成立，sign-off 不成立。

2. **DAPO full / LOO 配置缺失**
   - 目前只有 `dapo_06b_gate.yaml`（40 步）；没有 `dapo_06b.yaml` full（250 步/2 seed）和 DAPO LOO 四臂（−DS/−clip-higher/−token-level/−overlong）配置/runner。
   - 必须补 full 与 LOO 配置；确保 `kl_coef=0.0`、`clip_low/high=0.2/0.28`、`dapo_token_level=true`、`dapo_dynamic_sampling=true`、`dapo_max_attempts`/overlong 参数；LOO 只改对应机制。
   - 否则 Stage3 消融无法执行，DAPO 适配/LOO 结论不成立。

3. **DAPO gate 的真实 smoke 未做**
   - 设计 §11.3 已写“DS 路径尚未验证真实可学习信号”，当前只有随机 adapter 全 zero-var 的 skip 逻辑。
   - 必须跑一次非随机 adapter 的 20–50 步 DAPO smoke：DS 实际填满 batch（记录 attempts/kept/dropped）、token-level 权重生效、overlong 带 EOS 也生效、KL=0 配置生效；否则 gate 只验证了“跳过”，不是 DAPO。

4. **版本/文档不一致**
   - `src/dapo.py` 头注释仍写“token-level 可能 no-op”，但 `train_grpo.py` 已实现 token-level total-token；
   - `configs/server/tuning/rl_fix/README.md` 仍写“完整 DAPO 四机制尚未实现前，不得标完整 DAPO”，但最终方案/代码已实现；
   - 必须统一：dapo.py docstring、README、final plan、design §11 一处为准；否则 sign-off 后读者/面试官会看到自相矛盾。

5. **gate summary / 统计工件**
   - `make_gate_summary.py` 的 `missing.evals` 漏了 `dapo_D`；`run_rl_gate.sh` 未生成 `dapo_D`；
   - `aggregate_stats.py` 只做题级 pass@1 配对 bootstrap；业务 coverage 的 MDE/CI 需在 `eval_risk_coverage` 或单独脚本里落盘，并在报告中引用；预注册 MDE 2.0pp 要能对上。
   - 必须让 gate_summary 包含 DAPO 四项（record/eval）和一致性检查。

6. **DAPO full 预算/砍序与工件对应**
   - 最终预算 80–103h 与 cap 100h 仍依赖“LOO 4 臂 ×1 seed”和完整 DAPO full；配置/runner 未落地前预算表不可执行。
   - 补 full/LOO 后按 gate 实测 step time 重算；若超 100，按预注册砍序（LOO 评测 → LOO 2 臂 → abstention 300 → 主 seed 不砍）。

---

## P1（不阻塞 gate，但影响最终质量）

- `dapo.py` 的 `dynamic_sample_keep` 是过滤 helper；DS fill batch 在 `train_grpo.py` 的 `while accepted < bs and attempts < dapo_max_attempts`；若 attempts 用完仍不足 bs，当前会继续用较少 group，需在日志/报告里标 **underfill**。
- `dapo.py` 文档、README 的“未实现/ no-op”表述要随实现更新。
- K12 业务表排除 A6 要写成脚本断言/报告脚注，不能只写在 manifest note。
- D1/D2 server 与 local manifest 的 sha256 同步；server 上传状态待确认。
- 2 seed 只有 1 df；MDE/CI 已预注册，最终报告要按预注册判定，不因 secondary 指标改主结论。
- DAPO LOO 4 臂 ×1 seed 只作诊断；不要写“四机制全部有效”。

---

## 结论

**不通过（当前不能最终 sign-off）**：设计与预注册已基本到位，K12/统计问题已修；剩下的是 **DAPO gate 未接入、full/LOO 配置缺失、DAPO 真实 smoke 未做、文档版本不一致**。这些修完（并跑通 DAPO gate）后，可以给“通过”并进入 0.6B gate/full；在修完前不允许 sign-off。
