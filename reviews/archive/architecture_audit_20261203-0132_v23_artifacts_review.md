# v2.3 零 GPU 修订：工件复审（task-59）

- 审查人：项目架构师 / architect（**只读**：只写本文件，未改代码/配置/数据、未跑 GPU）
- 时间：2026-12-03 01:32（Asia/Shanghai）
- 快照：`HEAD = 187c9fc`（`docs(rl): v2.3 zero-GPU completeness revision`）；tag `rl-v22-gate = 89dbd88`（v2.3 是 addendum，未打新 tag）；工作区 4 个 untracked（2 个 Obsidian 文档 + 2 份评审报告）。
- 本地验证（CPU）：`pytest tests -q` = **212 passed**；`check_links.py` = **PASS**；`data/manifests` 10/10 split 的本地 sha256 重算**全部匹配**；未运行任何 GPU。

## 0. 结论

**有条件通过（对"进入二次评估"：P0 = 0）**；**允许进入二次评估**（仅评审/工件核对，不跑 gate/full）。

- v2.3 已补：RQ1–RQ4、PPO/GRPO/DAPO full 全用 B_band、GRPO+KL=0、GRPO+DS control、full/LOO/abstention runner 草案、gate collector、`VERSIONS_MANIFEST` 模板、`.gitignore` 凭据规则；数据 manifest 仍完整可审计。
- **但 full/gate 仍不允许**：v2.3 §6/§9 要求补齐的 **E/pass@8/PPL 执行链、equal-token/aggregate、plan/PREREG 同步、VERSIONS/collector 接线、BC full** 仍是阻塞项（§2 的 P0-F；二次评估后、gate/full 前必须关闭）。二次评估可带着这些清单进行；关闭 + 二次评估通过后才允许 gate/full。

## 1. 已核通过（v2.3 P0 关闭项）

| 项 | 核验 |
|---|---|
| data/manifests | 10/10 split 本地 sha256/rows 与 `RL_SPLIT_MANIFEST.json` 一致；D1_D2/K12/E_business manifest 与交集齐；server_block 有 server sha256（此前已核与本地 canonical 序列化一致）✅ |
| full 数据口径 | `ppo_06b_full.yaml`/`grpo_06b_full.yaml`/`dapo_06b_full.yaml` 的 `data` 均为 `B_band.jsonl`；`dpo_06b_full.yaml` 用 `dpo_pairs_06b.jsonl` + `dev_data: D1.jsonl` ✅ |
| 控制配置 | `grpo_06b_kl0.yaml`（B_band、G=8、KL=0、250 步）、`grpo_06b_ds_control.yaml`（B_band、G=8、KL=0.02、clip=0.2、DS=true、overlong/token-level=false）✅ |
| RQ/方法矩阵 | `EXPERIMENT_PLAN_V2_3_REVISION.md` §1 RQ1–RQ4 + §3 方法矩阵（SFT/BC/DPO/PPO/GRPO/KL0/DS control/DAPO full/LOO/abstention）✅（但未同步 PREREG/plan，见 P0-F3） |
| runner 草案 | `run_rl_full.sh`、`run_rl_loo.sh`、`run_rl_abstention.sh` 已入库（标注未执行）；abstention 调 `eval_risk_coverage.py`（K12→E_business）✅ |
| gate collector | `collect_gate_artifacts.py` 可拷 `versions/gate_summary/gate_decision/band_stats` 到 `reports/gate/` 并追加 `results/runs/runs_index.json` ✅（未接线，见 P0-F3/P1-1） |
| 安全清理 | `_venv_check.py` 已从工作区删除、`git log --all` 无该文件（从未入库）；`.gitignore` 新增 `_venv_check.py`/`**/_venv_check.py`/`*.secret`；`git grep cpod-` tracked 文件为空 ✅（密码轮换无法从仓库验证，见 P1） |
| 测试/链接 | 212 passed；link PASS ✅ |

## 2. P0-F（二次评估可继续，但 **gate/full 前必须关闭**）

| # | P0-F | 证据 | 最小补齐 |
|---|---|---|---|
| P0-F1 | **E / pass@8 / PPL / LOO 评测执行链缺失** | `run_rl_full.sh:45` 写"见 run_rl_eval.sh 草案"，但 `scripts/run_rl_eval.sh` 不存在；`run_rl_full.sh` 只训练、无 E/ pass@8/PPL；`run_rl_loo.sh` 只训 4 臂、无 LOO 评测；无任何 v2.3 pass@8 runner | 新增 `scripts/run_rl_eval.sh`：E 四 benchmark pass@1（只评一次）、pass@8（GSM8K/MATH-500，n=8/T=0.8/top_p=0.95）、F 组 PPL；补 LOO 评测（GSM8K/MATH）+ pass@8 覆盖 5 主方法 + BC + LOO；产物写 `results/runs/<run_id>/` |
| P0-F2 | **equal-token / aggregate_stats 未接入** | `equal_token_ledger.py` 自述 PPO token 缺失、DPO/BC 仅 tokenizer 估计；`aggregate_stats.py` 只接受 `preds` 算 pass@1，不支持 pass@8/coverage/多 seed；两个脚本均未被任何 runner 调用 | train_ppo 记录 generated tokens；ledger 汇总 online+offline+DAPO dropped；扩展/新增 aggregate：pass@1/pass@8/coverage、paired 95% CI、MDE、多 seed；在 full/LOO/abstention/eval runner 中调用 |
| P0-F3 | **权威文档未同步 v2.3 + VERSIONS/collector 未接线** | `187c9fc` 只新增 revision doc 与脚本/模板；`EXPERIMENT_PLAN_FINAL_20261202.md`/`PREREGISTRATION_RL_20261202.md`/`docs/design/current/v2.2` 未含 v2.3 的 RQ/全 B_band/DS control/KL0；`VERSIONS_MANIFEST.json` 仍 `status=pending_gate`、`git.commit=89dbd88`（旧）、adapter/tokenizer/base revision/pairs sha 全 null，且无任何脚本读取；`collect_gate_artifacts.py` 未被 `run_rl_gate.sh` 调用；`collect` 的 run_id 是 `gate_<ts>`（不符合 v2.3 §6 `<method>_<stage>_s<seed>_<git7>_<timestamp>`），且不拷 `B_band_manifest.json` | 将 v2.3 并入/追加到 plan/PREREG/FROZEN（或明确 v2.3 为唯一执行依据）；VERSIONS 填 base repo/revision、tokenizer sha、adapter sha、pairs sha、SFT config/commit/tag，gate 时由 collector 填运行时值；`run_rl_gate.sh` 末尾调用 collector；run_id 按 v2.3 schema；collector 增 B_band_manifest + gate 结果 hash |
| P0-F4 | **full 方法矩阵缺 BC + 预算超出未给 cut 后 total** | `run_rl_full.sh:13` `METHODS="dpo ppo grpo dapo"` 无 BC；无 `bc_06b_full.yaml`；v2.3 §3 主矩阵含 BC；§5 小计 77–106 > cap100，砍序已写但无"砍后 total"验证 | 加 BC full config/训练入口（B chosen、LoRA r16 等）、METHODS 含 bc；在 revision/报告写砍序后 total（LOO 4→2 等）≤100 的核算 |

## 3. P1（二次评估后、full 前/报告前）

1. **collector 接线细节**：除 gate 外，full/LOO/abstention 的 `versions/train_record` 未入 `results/runs/runs_index.json`；run_id 无 git7/seed；无每个 run 的 config/data sha。
2. **VERSIONS_MANIFEST 状态**：`status=pending_gate`/旧 commit 89dbd88；建议 revision 期间把 `status=template`、commit/tag 改为 null 或 187c9fc，gate 时填；`sft_commit=2b05593` 是否对应当前 A2 adapter 需确认。
3. **安全**：`_venv_check.py` 已删且从未入库 ✅；但 v2.3 §7 要求"必须轮换服务器密码"——请在报告/消息中确认已轮换（仓库无法验证）；工作区仍 2 个 untracked Obsidian 文档 + 2 份评审报告，gate/full 前恢复 clean。
4. **BC/LOO 预算**：BC full 训练/评测 GPU h、LOO 4→2 砍序后的总预算、DS control 2–4h 是否含评测，需在 revision/PREREG 明确。
5. **abstention**：`run_rl_abstention.sh` 默认 full s42 adapter，只有单 seed；主表若需 2 seed 业务数字，需明确 seed 聚合或标 exploratory；每方法 K12 τ 独立选取/CI 报告需在脚本/汇总中固定。
6. **LOO**：`run_rl_loo.sh` 1 seed 正确（v2.3 §3），但需显式写"1 seed、不做显著性"；补 LOO 评测与 pass@8 后归入 aggregate。
7. **文档/索引**：`reports/INDEX.md`（11-30）、root README/PROJECT_STRUCTURE、`data/README.md`/`DATA_CARD.md`、`artifacts/MANIFEST.md`、`reviews/INDEX.md`（54 口径/实际 root reviews 30+）需更新；FROZEN:4/current 仍 v2.2 状态。
8. **图表/表格可重算**（task-55 遗留）：`make_figures.py` 硬编码（:81/:193），无 `reports/figures/INDEX.md`；`aggregate_results.py` 写死 `/workspace`；full 报告前需改为读 `results/aggregated` + `make_tables.py`。
9. **gate 产物目录**：`reports/gate/`、`results/runs/` 当前尚不存在（collector 会在 gate 后创建）；mock PASS 证据仍在 gitignored `outputs/`，建议 gate 前把小证据入库。
10. **B_band/数据文档**：`B_band_manifest.json` 仍 smoke（32 行），gate 会重写；`RL_DATA_SPLIT_MANIFEST.md` 未含 E_gsm8k/E_business；`build_manifests.py` 不生成 server_block/无 `--check`。
11. **tag/HEAD**：tag `rl-v22-gate` 仍指 89dbd88，v2.3（187c9fc）未打 tag；v2.3 是 addendum，若 gate/full 需要"代码+方案"一致，gate 前应决定是否新建 tag 或在 tag 上 cherry-pick/说明。
12. **SFT P5**：仓库内无 `ALL_SEEDS3_DONE`/P5 完成证据，gate 前需服务器 marker 确认。

## 4. 直接回答

1. **v2.3 工件复审结论：有条件通过**（对"进入二次评估"：P0 = 0；v2.3 交付了 P0 级设计/草案/模板/配置，数据 manifest 完整，测试/link 通过）。
2. **是否允许进入二次评估：允许**——二次评估（task-60）可仅做评审/工件核对，不跑 gate/full；但二次评估必须把 §2 的 P0-F1..P0-F4 与 §3 P1 逐项核对并列为返回清单。
3. **是否允许 gate/full：不允许**——在 P0-F1..P0-F4 关闭、二次评估通过之前，按 v2.3 §8 不启动 gate/full/任何 RL 训练。
4. **安全**：工作区凭据文件已删除且从未入库、`.gitignore` 已覆盖；请确认服务器密码轮换（仓库无法验证）。
5. 本次未运行 GPU；只做 CPU 测试/link/文件核对。

## 5. 最小补齐顺序（建议）

1. P0-F1 E/pass@8/PPL/LOO eval runner → 2. P0-F2 equal-token/aggregate 扩展与接入 → 3. P0-F3 plan/PREREG/FROZEN 同步 + VERSIONS 填实 + collector 接线/run_id → 4. P0-F4 BC full + 预算 cut 后 total → 5. 二次评估（task-60）→ 6. clean commit/tag（v2.3）→ 7. gate（SFT P5 结束后）→ 8. full/LOO/abstention + 报告/图（P1）。

> 快照说明：v2.3 为 addendum；`HEAD=187c9fc` 与 tag `rl-v22-gate=89dbd88` 不同；本报告只读，未提交任何修改。
