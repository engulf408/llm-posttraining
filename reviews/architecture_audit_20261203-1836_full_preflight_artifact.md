# 最终 Full Preflight / 工件审计（task-71）

- 审计人：项目架构师 / architect（**只读**：只写本文件；未跑 GPU、未启动 full）
- 时间：2026-12-03 18:36（Asia/Shanghai）
- 快照：`HEAD = 82b5c41`（`docs(rl): remove vllm from RL full scope, defer pass@8`）；**HEAD 无 tag**（最后 tag `rl-v23.5` → 2f416f4）；工作区 **dirty**：`M scripts/eval_c_after_gate.sh` + 5 个 untracked reviews；`check_links.py` **PASS**；`pytest tests -q` **212 passed**。
- 依据：`reports/FULL_PREFLIGHT_20261203.md`、`reviews/gate_fail_20261203/`、`data/manifests/`、`reports/VERSIONS_MANIFEST.json`、full configs/scripts、`reports/SFT_3SEED_RESULTS.md`。

## 结论：**NOT READY**（full 启动前；技术配置基本就绪，工件/授权未闭环）

`FULL_PREFLIGHT_20261203.md` 自述“技术 READY，final sign-off BLOCKED”。独立核对后：**不得启动 full**——gate PASS 工件、C 证据、VERSIONS/数据 provenance、clean tag、final sign-off 均未闭环（见 P0）。已确认 full **未启动**（本地无 `outputs/rl_fix`/`rl_full`，preflight 亦声明）。

## 已验证通过（技术项）

| 项 | 结果 |
|---|---|
| full configs | `bc/dpo/ppo/grpo/dapo_06b_full.yaml` 存在；DPO pairs+D1、PPO/GRPO/DAPO 全 B_band；控制 `grpo_kl0`/`grpo_ds_control` 存在 ✅ |
| seed/2 seed 规则 | `run_rl_full.sh` `SEEDS="42 43"`；控制臂仅 seed42；BC_REUSE=1 跳过重训；17-run 口径与 PRINCIPLES 一致 ✅ |
| no-vLLM / no-pass@8 | `run_rl_eval.sh`/`run_rl_loo.sh` 已删 vLLM/pass@8 分支；PREREG §10.6/current v2.3 §17 已明确“本次 full 不跑 pass@8、后续补，不宣称已完成”；预算扣减 ✅ |
| E marker guard | `run_rl_eval.sh` 有 `E_EVAL_DONE` 防二次评测（gate PASS 后才可运行） ✅ |
| full guard | `run_rl_full.sh` 有 `ALL_SEEDS3_DONE` + C 文件 guard；`start_full_after_c.sh` 同时检查 C 与 `gate_decision=PASS` ✅ |
| 本地数据行数 | D1 150/D2 150/K12 200/E_business 500/E 2519/E_gsm8k 1319/E_math500 500/E_gsmsymbolic 500/E_livemathbench 200/F 2000/B 5000 ✅ |

## P0（full 启动前必须关闭）

| # | P0 | 证据/缺口 | 最小补齐 |
|---|---|---|---|
| P0-1 | **gate PASS 不可审计** | 仅 `FULL_PREFLIGHT_20261203.md` 文字写“PASS（40 checks/0 failed，16:52）”；仓库无 PASS 的 `gate_decision.json/gate_summary.json/versions.json/B_band_manifest/四方法 train_record/run log`；`reports/gate/`、`results/runs/runs_index.json` 不存在（FAIL 已有归档，PASS 没有） | 从服务器 `RL_GATE_OUT`（如 `/workspace/outputs/rl_fix_v235`）collector 回传 PASS 工件并入库（建议 `reviews/gate_pass_20261203/` 或 `reports/gate/`），含 40 checks 明细与 git tag/versions；确认 collector 输出与 preflight 数字一致 |
| P0-2 | **VERSIONS/数据/adapter provenance 未闭环** | `VERSIONS_MANIFEST.json` 仍 `status=pending_gate`、`git.tag=rl-v23.4`、`git.commit=""`、`dpo_pairs.sha256=null`、base revision 仍是 repo 名/本地 `D:/` sha_target；`B_band_manifest.json` 仍是本地 smoke（32 行），preflight 宣称 server B_band=481；A2/BC adapter 仅 preflight 声明，仓库无 server sha | full 前用 gate collector/`fill_gate_versions.py` 回填：git commit/tag=当前 full tag；B_band 481 server sha/rows；dpo_pairs 2655 sha；A2/BC adapter sha256；base tokenizer 服务器 sha；manifest 入库 |
| P0-3 | **C 14/14 证据不足/自相矛盾** | `SFT_3SEED_RESULTS.md` 表显示 D1 seed44=13.33、C 14/14；但仓库无 `d1_qwen17b_lora_r16_seed44_C.json`/C marker/log；`sft_3seed_metrics.json` 的 note 仍写 “**C dev missing d1 seed44**”，与数值矛盾 | 提交 C 结果 JSON（或 server 回传副本）+ marker/log 到仓库；修正 metrics note；C 不参与 gate，但 full guard 依赖该文件 |
| P0-4 | **没有 clean versioned tag** | HEAD 82b5c41 未打 tag；工作区 dirty（M eval_c_after_gate.sh + untracked reviews，含本报告）；full 若在工作区跑，versions 会记录 dirty/无法追溯 | 提交全部 v2.3.6/preflight 改动与评审报告，确认 `git status` clean、link PASS，打 tag（如 `rl-v23.6` 或 `rl-v23.5-full`）；full 只从 clean tag 启动 |
| P0-5 | **final sign-off/启动授权缺失** | `FULL_PREFLIGHT` 自己写 final sign-off BLOCKED；无团队 final sign-off 记录、无用户启动 full 的授权记录 | 完成 final sign-off（auditor/auditor2/architect/auditor3 一致）+ 用户明确启动授权；记录到 reviews/FROZEN 后再 full |
| P0-6 | **server-only 断言无证据**（P1/P0 边界） | “GPU 空闲 1MiB/0%”“full 目录不存在”“E marker 未触发”均只有 preflight 文本，无 `nvidia-smi` 输出/ls 结果/marker 检查记录入库 | 服务器 preflight 日志或 marker/目录检查结果回传（注意不含凭据）；或由 Lead 在 final sign-off 中书面背书 |

## P1（不阻塞启动，但 full 报告/首次 run 前）

1. `sft_3seed_metrics.json` 的 note 与 C 表矛盾（P0-3 一并修）。
2. `eval_c_after_gate.sh` 头部注释仍写“batch=1 降低再次卡住概率”，实际 batch4→2；无功能影响，建议顺手改。
3. `VERSIONS_MANIFEST` 的 base revision 建议用不可变 HF commit；`sha_target` 明确“本地副本 vs 服务器 sha”。
4. `run_rl_full.sh` 使用 `sed` 改 config；建议 dry-run 验证 save_dir/seed 单独替换正确（P1）。
5. pass@8 已移出 full：full 报告/README 必须明确“本次不做 pass@8”，不得写成已完成；后续补时再报。
6. gate collector 的 `run_id`/`reports/gate` 归档路径与 full 输出目录（`Outputs/rl_full`）命名建议固定并写进 README。
7. full 预算按 gate 实测重算（preflight 给 61–79h）；执行时记录 actual tokens/steps/wall-clock，与砍序规则一致。

## 结论与放行条件

- **READY/NOT READY：NOT READY**（技术配置/数据本地项基本通过；工件、版本、C 证据、clean tag、final sign-off 未闭环）。
- **不得启动 full**：本次审计未启动 full，也未跑 GPU；在 P0-1..P0-5 关闭并完成 final sign-off/用户授权前，`run_rl_full.sh` 不应执行。
- 关闭 P0 后回填 VERSIONS/工件、从 clean tag 启动；启动后仍遵守“gate PASS→C→full”顺序与 17-run/2-seed 规则。
