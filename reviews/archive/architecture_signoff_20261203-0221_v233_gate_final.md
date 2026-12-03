# 最终 sign-off：v2.3.3（gate 前方案）

- 评审人：项目架构师 / architect（**只读**：只写本文件；未跑 GPU、未训练）
- 时间：2026-12-03 02:21（Asia/Shanghai）
- 快照：`HEAD = tag rl-v23.3 = 6289b73`（annotated tag；HEAD 与 tag 一致）；`git status` **clean**；`check_links.py` **PASS**；`pytest tests -q` **212 passed**；`data/manifests` 10/10 本地 sha256 重算一致。

## 结论：**有条件通过**

同意 v2.3.3（tag `rl-v23.3`）作为 gate 前最终方案；**唯一条件 = 用户书面确认服务器密码已轮换**（FROZEN §5：四方一致 + 二次确认 + 密码轮换确认前不得运行 gate/full；该条无法从仓库验证）。确认后即可按 v2.3.3 进入 gate（SFT P5 结束、GPU 空闲、B_band≥300）；本次不是 final sign-off 之外的额外实验审批。

## 技术/统计/流程 P0 核验（已关闭）

| 项 | 证据 |
|---|---|
| E/pass@8/PPL/LOO 评测链 | `scripts/run_rl_eval.sh` 已入库：强制 gate_decision=PASS、E 四 benchmark pass@1（`E_EVAL_DONE` 只评一次）、pass@8（GSM8K/MATH，vLLM）、F PPL；`run_rl_loo.sh` 末尾含 LOO 评测（GSM8K/MATH，可选 pass@8）✅ |
| equal-token / aggregate | `run_rl_full.sh` 调 `equal_token_ledger.py`（含 tokenizer/pairs/BC 数据）；`run_rl_eval.sh` 调 `aggregate_v23.py`、`aggregate_primary.py`、`aggregate_primary_seeds.py`；新增 `aggregate_primary*.py`/`aggregate_v23.py`/`compare_coverage.py` ✅ |
| gate collector / versions / runs_index | `run_rl_gate.sh:69` 调 `fill_gate_versions.py`；`:183-188` 调 `collect_gate_artifacts.py`（含 `--band-manifest`，失败路径也收件）；collector 支持 git fallback/run_id（auditor3 CPU 实测）✅ |
| VERSIONS_MANIFEST | 已含 base_model/tokenizer（4 文件 sha256）/adapter（config+safetensors sha256）/data/tag `rl-v23.3`；status=pending_gate，gate 时由 fill_gate_versions 补 runtime 值 ✅（P1：revision 字段仍是 repo 名、sha_target 为本地 D:/ 副本，建议 gate 时记录服务器 sha） |
| full/LOO/abstention/BC | `run_rl_full.sh` METHODS 含 bc + 2 控制；BC_REUSE 跳过重训；`run_rl_eval.sh` 对 bc seed≠42 跳过（v2.3.3 去重）；`run_rl_loo.sh` 4 臂 + 评测；`run_rl_abstention.sh` 三臂；`EXPERIMENT_DESIGN_PRINCIPLES.md` 已改 **17 runs**（SFT 只评、BC 复用）✅ |
| plan/PREREG/FROZEN | v2.3 已晋升 `docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md`；FROZEN:5/48/62 记录 current candidate + gate 前条件；PREREG 补 §10.4 estimand/direction/2 seed/业务 coverage 口径 ✅ |
| 安全清理 | `_venv_check.py` 不存在、`git log --all` 无记录；`.gitignore` 覆盖 `_venv_check.py`/`**/_venv_check.py`/`*.secret`；`git status` clean、无 tracked 凭据 ✅（密码轮换本身待用户确认） |

## 剩余 P1（不阻断本次 sign-off；gate 后/full 前建议处理）

1. **VERSIONS provenance**：`base_model.revision` 填的是 repo 名而非不可变 revision；`sha_target` 指向本地 `D:/` 副本；`dpo_pairs.sha256` 仍空；gate 时建议由 `fill_gate_versions.py` 记录服务器实际 sha 并填 pairs。
2. **预算表双版本**：v2.3 §5（77–106）与 §12（86–114→69–91）并存；按 17 runs/BC 复用/控制 1 seed 再核对一次上界与砍序 total。
3. **pass@8 静默降级**：`run_rl_eval.sh` 在 `EVAL_BACKEND!=vllm` 时只 WARN 跳过 pass@8；正式 full 应把 vLLM 缺失视为失败（或显式 `PASS8_REQUIRED=1`）。
4. **gate 产物未产生**：`reports/gate/`、`results/runs/runs_index.json`、`outputs/rl_fix` 当前不存在（尚未跑）；gate 跑后按 collector 回传入库。
5. 旧 P1（图表 `make_figures` 硬编码/无 figures INDEX；`reports/INDEX`/README/DATA_CARD/artifacts MANIFEST 更新；B_band_manifest 仍 smoke；`RL_DATA_SPLIT_MANIFEST.md` 未含 E_gsm8k/E_business）留待 full 报告阶段。

## 最终回复

**有条件通过**。理由（1 条）：**技术/统计/流程 P0 已核关闭、tag rl-v23.3=HEAD 且 clean、link/212 tests 通过；唯一条件为用户书面确认服务器密码已轮换（FROZEN §5 的 gate/full 放行前置，仓库无法验证）——确认后同意 v2.3.3 作为 gate 前最终方案并放行 gate。**
