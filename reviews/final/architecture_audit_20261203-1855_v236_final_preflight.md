# v2.3.6 最终复审：Full Preflight P0 关闭确认（task-72）

- 复审人：项目架构师 / architect（**只读**：只写本文件；未跑 GPU、未启动 full）
- 时间：2026-12-03 18:55（Asia/Shanghai）
- 快照：`HEAD = tag rl-v23.6 = cb91386`（annotated；tag commit 与 HEAD 一致）；`git status`：仅 1 个 untracked 评审文件（`reviews/joint_review_20261203-1843_v236_preflight.md`，他方报告），代码/数据/配置相对 tag clean；`check_links.py` **PASS**；未启动 full（本地无 `outputs/rl_full`）。
- 依据：`reports/gate/`、`reports/evidence/`、`reports/VERSIONS_MANIFEST.json`、`results/runs/runs_index.json`、`reports/FULL_PREFLIGHT_FINAL_20261203.md`、`reviews/final_crosscheck_20261203-1838_auditor3.md`、`cur/PREREG`。

## 结论：**通过（技术/工件侧）**

v2.3.6 已关闭 auditor3 在 task-71 指出的技术/工件 P0；**剩余 P0 仅为流程外部项：final sign-off / 用户启动授权**（仓库无法代签）。技术侧可以进入 final sign-off；**full 仍未启动**，本审计也未启动。

## auditor3 P0 逐项核验

| #（auditor3 §2） | 状态 | 证据 |
|---|---|---|
| 1 gate PASS 工件入库 | ✅ | `reports/gate/` 9 文件齐全：decision/summary/versions/B_band_manifest/4 方法 train_record/log；`gate_decision.json` = **PASS，40 checks，0 failed**；`evals` 含 a2_sft_D/DPO/GRPO/PPO/DAPO（D1 n=150、pass@1 0.1733/0.1933/0.2133/0.2000/0.1933） |
| 2 gate 路径统一 | ✅ | `eval_c_after_gate.sh`、`run_rl_full/eval/loo/abstention.sh`、`start_full_after_c.sh` 默认均为 `/workspace/outputs/rl_fix/gate_decision.json`；grep 无 `rl_fix_v235` 残余 |
| 3 VERSIONS/provenance | ✅（主工件） | `VERSIONS_MANIFEST`：status=full_preflight_ready_pending_signoff；B_band 481/sha 04c8…；DPO band pairs 503/sha 0866…；A2 adapter 380f…；BC adapter fa1c…；tag rl-v23.6/commit ec555b8（**P1：tag commit 实为 cb91386，见下**） |
| 4 C 14/14 证据 | ✅ | `reports/evidence/`：C JSON（n=300、pass@1=13.33%、format=52.67%、verify_timeouts=0）、`C_AFTER_GATE_DONE.txt`、`C_after_gate.log`（exit=0）；`sft_3seed_metrics.json` note 已改为“C dev 14/14 complete”，C 表 D1 两 seed 均 13.33% |
| 5 clean tag | ✅ | `rl-v23.6` annotated → `cb91386`；代码/数据/配置 clean（仅他方评审 untracked）；tag 含全部 preflight 工件 |
| 6 DPO 分布 P0 | ✅ | `dpo_06b_full.yaml` pairs=`dpo_pairs_06b_band.jsonl`；VERSIONS rows=503/sha=0866…；PREREG §10.7/current v2.3 §18 记录“B_band 481 prompts 过滤、gate 旧 B 全量 pairs 仅历史证据”；PPO/GRPO/DAPO 仍 B_band |
| 7 PREREG §7 PPO D1 | ⚠️ 基本 | 新 gate PASS 的 PPO D1=0.2000 > SFT 0.1733，数值上不再触发“D1< SFT−3”；但 PREREG §7:104/current:72 原文未加“PPO baseline/ gate 诊断”说明（P1 文档项，不阻断） |
| 8 server-only 断言 | ⚠️ P1 | `FULL_PREFLIGHT_FINAL` 文本写 GPU 空闲/full 未启动；仓库仍无 `nvidia-smi`/ls/marker 证据（未跑 GPU 无法本地核；属 P1，建议 final sign-off 时由 Lead 背书或回传不含凭据的日志） |
| 9 final sign-off/用户授权 | ❌ 外部 P0 | 无 final sign-off 记录、无用户启动 full 授权记录；preflight 自述 PENDING。此为本轮唯一放行 P0，需用户/Lead 完成（不属于技术工件）。 |

## 其余剩余 P1（不阻断 final sign-off，full 报告/启动前建议处理）

1. **gate PASS 的 `reports/gate/versions.json` provenance 仍是旧值**：`git_commit="unknown"`、provenance `tag=rl-v23.4`（实际 gate 重跑 run_id 为 `gate_gate_s42_2f416f4_20261203-1652`，即 rl-v23.5）；如需报告引用 gate 版本，建议回填为 2f416f4/rl-v23.5，至少加 note。
2. **VERSIONS 的 commit/tag 不一致**：`VERSIONS_MANIFEST.git={commit:ec555b8,tag:rl-v23.6}`，而 tag `rl-v23.6` 指向 cb91386（cb91386 只改 VERSIONS 本身）；建议把 commit 改为 cb91386 或明确“source commit=ec555b8 / tag commit=cb91386”。
3. **`FULL_PREFLIGHT_FINAL` 自身结论段仍写 `VERSIONS：PARTIAL（commit pending）`、`clean tag：PENDING`**（实际已填/已 tag），需更新为与当前状态一致。
4. **预算表仍两套**：PREREG §10.6/current §18/FULL_PREFLIGHT_FINAL 统一为 61–79（不含 gate）/65–85（含 gate），但 current v2.3 §12 旧表仍 86–114→69–91；建议把旧表标“历史/未砍上界”，避免报告混用。
5. **B_band/DPO band pairs 文件本地不存在**（gitignored、server 生成）：VERSIONS 已记录 rows/sha，但本地无法独立复核 481/503 与 sha；建议 full 启动前在服务器确认 `sha256sum` 与 VERSIONS 一致（gate 的 B_band_manifest 已记录 481/sha 04c8…）。
6. 工作区有 1 个他方评审文件 untracked；tag 本身 clean，正式 full 从 tag 启动即可，但建议提交该报告保持 HEAD=tag 状态。
7. C 脚本头注释仍写“batch=1”，实际 batch4→2（P2）。
8. DPO/PPO/GRPO/DAPO 配方差异（replay/best/PPO 500/dropout 等）在 full 报告中单列；pass@8 已移出本次 full，不得写“已完成”。

## 直接回答

- **通过/有条件/不通过：通过（技术/工件侧）。**
- **auditor3 P0 是否关闭：1–6、8 已关闭；唯一未关闭为 P0-9 final sign-off/用户启动授权（外部流程）。**
- **是否可以 final sign-off：技术侧可以进入 final sign-off；final sign-off 与启动 full 由用户授权（本审计不代签）。**
- **full 是否启动：未启动；本审计未启动、未跑 GPU；在用户授权前不得启动。**
