# RL 数据划分/评测/消融一致性技术审查（task-35，2026-12-02 11:00）

- 审核人：审核智能体 auditor（只读；只写 `reviews/`；未改代码）
- 对象：v2.1 设计 §3/§5/§6/§11、`make_d1_d2.py`、`eval_bench.py`、`eval_vllm.py`、`eval_risk_coverage.py`、`aggregate_results.py`、现有 D1/D2 manifest、B/B_band/D/E 数据、gate 配置
- 独立核对：A/B/C/D/D1/D2/E 题级 hash 交集；`pytest` 212 passed；D1/D2 150/150；DAPO/risk smoke
- 结论：**不通过（当前不能保证可归因/前后一致结论；修 P0 后复审）**

## 0. 结论摘要

数据切分本身大体干净（D1/D2 与 A/B/C/E 无交集、D1∩D2=0），但**D1/D2 没有真正接入训练**：`dpo_06b_gate.yaml:6` 的 dev/early-stop 仍用 `D.jsonl`（包含 D2），而 D2 是 abstention 阈值校准集 → **模型选择用了阈值数据，risk-coverage 会乐观/泄漏**。同时，主评测的 pass@8 只覆盖旧 0.6B 四臂，未覆盖 BC/DAPO/DAPO LOO；CI/MDE 只有口头承诺、`aggregate_results.py` 没有实现；预注册的主/次终点、决策规则、失败条件缺失。**当前不允许基于该协议产出方法结论；P0 修完可复审。**

## 1. 数据划分与泄漏

**已核对 ✅**
- A=10900（unique 9219；A 内部有重复 prompt，非跨 split 泄漏但应在 DATA_CARD 说明）、B=5000、C=300、D=300、D1=150、D2=150、E=2519。
- D1/D2 是 D 的子集；D1∩D2=0；D1/D2 与 A/B/C/E 的题级 hash 交集=0（独立复算）；A/B/C/D/E 之间也无交叉（D-D1/D2 除外，预期）。
- C=SFT 选型、D1=RL 选型/早停、D2=abstention 阈值、E=最终报告，角色设计合理；E 不参与训练。
- `D1_D2_manifest.json` 有 150/150、交集 0、seed 42；但**manifest 未写入 DATA_CARD/splits_manifest/hash 报告**。

**P0-1 [实际配置仍用 D，D2 泄漏到模型选择]**
- `configs/server/tuning/rl_fix/dpo_06b_gate.yaml:6` `dev_data: …/D.jsonl`；D 包含 D1+D2，而 `eval_risk_coverage.py` 用 D2 选 τ（`:163,189`）。
- 结果：DPO 的 early-stop/best checkpoint 在 **D2** 上选，D2 又用于阈值校准；风险指标不是 held-out，且 D1/D2 分离名存实亡。
- 期望：RL 训练/早停只用 **D1**（`dev_data: …/D1.jsonl`），D2 只在 `eval_risk_coverage --calib` 使用；更新所有 RL 配置/脚本；gate 重跑时确认 `train_record` 的 dev 数据集是 D1。
- 附带：`D1/D2` 未写入 `data/DATA_CARD.md`（当前 `:106` 仍只写 D=300 RLHF dev）和 `splits_manifest`；补 manifest（源 D、seed、行 hash、D1/D2 与 A/B/C/E 交集=0）。

## 2. 评测口径一致性

**已实现 ✅**
- pass@1/format：`eval_bench.py`（greedy，`:11` 明确 pass@1；format_rate 字符串判定）。
- pass@8/pass@k：`eval_vllm.py:27` 有标准 `pass_at_k`，`--n-samples 8 --k 8`；`run_p3p4p5.py:156` 只跑 selected_sft/DPO/GRPO/PPO 四臂 GSM8K/MATH-500。
- PPL：`eval_ppl.py` 用 F；risk：`eval_risk_coverage.py` 有 coverage/selective/wrong-accept/review/ECE/bootstrap CI。
- no-gold confidence：p_top/format/entropy；D2 选 τ、E 只报；方向正确。

**P1-1 [pass@8 矩阵不完整/不一致]**
- v2.1 §6 主表要 pass@1/pass@8；但当前 pass@8 计划只覆盖 4 臂×2 benchmark，**BC/DAPO/DAPO LOO/abstention 没有 pass@8**；`aggregate_results.py` 只汇总 `pass@k` 字段，不保证同 E 同采样配置。
- 期望：明确主表所有方法（至少 5 主方法 + DAPO 消融）的 pass@8 覆盖范围；若 pass@8 只做 GSM8K/MATH-500 子集，在设计中写死“主表 pass@8 子集”，不要与 4 benchmark 的 pass@1 混报；统一 `n_samples=8, temperature=0.8, top_p=0.95, max_tokens=512`。

**P1-2 [主表 CI/MDE 缺失]**
- v2.1 `:147` 承诺 paired per-question CI/MDE，但 `scripts/aggregate_results.py` 只读 JSON、拼 summary（`:35,58`），无 bootstrap/paired CI/MDE/显著性；`eval_risk_coverage.py` 的 bootstrap 只服务 risk 指标。
- 期望：主表统一 E 题级配对 bootstrap（按 seed/题配对），报 mean、95% CI、MDE；预注册 primary=pass@1，secondary=pass@8/format/PPL/coverage；明确多重比较处理（至少 Holm/BH 或不宣称显著）。

**P1-3 [risk τ 不可达时静默 fallback]**
- `eval_risk_coverage.py:134-135` 无可行 τ 时 `best = metrics(records, 1.0)`，返回 coverage=0；本地 `risk_smoke.json` 已出现 `chosen_threshold=1.0, accepted=0, coverage=0`。
- 期望：输出 `feasible=false`/`no_tau_at_target`，报告 target_risk 不可达；不要用 coverage=0 冒充有效阈值；D2=150 的 CI 一并报。

## 3. 消融与可归因性

**设计层 ✅**：SFT/BC/DPO/PPO/GRPO/DAPO 同 A2/B/E/verifier；PPO G=4、GRPO/DAPO G=8；DPO 低 lr/β/replay/早停；DAPO LOO 4 臂 + DS 控制；abstention SFT/GRPO/DAPO；equal generated-token 主口径；2 seed。

**P1-4 [DAPO LOO/DS 控制/abstention 只有设计，没有可执行配置]**
- 仓库 grep 无 DAPO LOO/DS 控制/abstention baseline 的 config/runner；只有 `train_grpo` 的 DAPO flags 和 `eval_risk_coverage.py` 单模型评测。
- 期望：补 `configs`/runner（至少 1 seed LOO 诊断、DS 同 prompt 过滤/同 token 控制、SFT/GRPO/DAPO + abstention 三臂）；预注册 LOO 的对照与统计口径。

**P1-5 [equal generated-token 记账不完整]**
- PPO/GRPO/DAPO 日志有 `generated_tokens`；但 DPO/BC 的离线数据生成 token 未汇总（`sample_pairs`/`build_bc_data` 只有 stats），DAPO DS 丢弃 group/跳过 step 的 token 未记入（`train_grpo.py:150-168` skip 分支无 `generated_tokens`/`dropped_tokens`）。
- 期望：统一 `generated_tokens_total`（DPO/BC 数据生成 + 在线 rollout + DAPO 丢弃）到 train_record/gate_summary；主表报告实际 token、optimizer steps、wall-clock。

**P2**：2 seed 只有 1 df（v2.1 已承认，结论不得强显著）；DAPO token-level no-op 诚实说明足够；DAPO LOO 只 1 seed 只能诊断。

## 4. 预注册/决策规则

**P0-2 [缺失]**：v2.1 只有 Stage/gate（`:120-170`），没有：
- 主终点/次终点层次（pass@1 vs pass@8 vs risk-coverage）；
- 方法优劣/弃答阈值的决策规则（如“DAPO 优于 GRPO”的效应量/MDE/CI 门槛）；
- 失败/停止条件（gate 之外：full 后仍 zero-var、EOS 0、KL 爆、DAPO 无提升时如何报告负结果）；
- 多重比较/多重 seed 口径。
**期望**：在 gate 前写一页预注册：primary=pass@1 on E（或明确 pass@8 为 primary）；secondary=pass@8/format/PPL/coverage/selective accuracy；最小效应量/MDE；失败条件；DAPO LOO 的判定规则（单机制 add-one 的效应方向/CI）；不允许事后改 primary。

## 5. C1/FROZEN 与 gate

- **P1-6 [流程]**：v2.1 仍未晋升 `current/`，`FROZEN.md:4,44` 仍写“实验已完成、不计划新实验”，current C1 仍禁 DAPO；设计 §11.1 也写“最终审计通过前不启动 gate”。**期望**：按 FROZEN §4 晋升 v2.1/更新 FROZEN/INDEX/用户授权后，再 gate。
- **P1-7 [预算 cut]**：v2.2 §11.5 88–113 > cap100，cut 序最多减约 6–7 raw，仍约 106>100；需更强 cut（LOO 4→2 臂/评测减半/用户同意 cap）才能执行。
- **P1-8 [gate DAPO zero-var]**：`train_grpo.py` DAPO 正常步 `zero_var` 用过滤后 `rew`（几乎恒 0），gate 的 zero_var<0.35 会平凡通过；需用 pre-filter `zero_var_all`。

## 6. 最小补充实验（按优先级）

1. **D1 修复后重跑 DPO gate/full 1 seed**：`dev_data=D1`，D2 只给 risk；验证 best_step/best_path 来自 D1、risk 的 τ 来自 D2、E 只评一次。
2. **pass@8 补全**：对 5 主方法 + DAPO LOO 中进入主表者，用 `eval_vllm.py --n-samples 8 --k 8` 在 E 的 GSM8K/MATH-500 评测；与 greedy pass@1 同 E/同 verifier；主表注明子集。
3. **主表 CI/MDE**：对 E 题级配对 bootstrap（同题、同 seed）报 95% CI/MDE；预注册 primary/secondary + 失败条件。
4. **equal-token 记账**：汇总 DPO/BC 数据生成 token、线上 rollout token、DAPO 丢弃 group token；gate_summary/主表统一列。
5. **DAPO LOO/DS/abstention 消融**：1 seed 诊断，先跑 `GRPO+DS 控制`、`DAPO-各机制`、`SFT/GRPO/DAPO+abstention`；确认 DS 改变 prompt 分布时可归因。
6. **数据治理**：D1/D2 写入 DATA_CARD/splits_manifest/hash 报告；补 D1/D2 与 A/B/C/E 的显式交集=0。
7. 以上完成后重跑 0.6B gate（DPO best、B_band kept≥300、PPO EV 诊断、DAPO zero_var pre-filter），再 full 2 seed。

**最终：不通过（P0-1 D2 泄漏到模型选择、P0-2 预注册/决策规则缺失、P1 评测/消融/记账不完整）；修 P0-1/P0-2 + 最小 1–3 后复审可转有条件通过。**
