# Full 运行监控基线（v2.3.9 / auditor3 / task-78，2026-12-04）

- 监控人：**auditor3（持续角色 task-78）**；只读、未跑 GPU、未启动 full。
- 时间：2026-12-04 01:52（Asia/Shanghai）。
- 启动记录：`projects/project2-posttrain/reports/FULL_LAUNCH_20261204.md`（01:47 CST）：launch tag `rl-v23.9=52badc0`；gate source tag `rl-v23.8=7bfe04f`；gate artifacts commit `22cead7`；server PID 1060586；log `/workspace/logs/rl_full/run_rl_full_v239.log`；out `/workspace/outputs/rl_full`。
- 本地快照：HEAD `9cbff17`（`docs(rl): record v2.3.9 full launch`）；tag 已核 `rl-v23.8→7bfe04f`、`rl-v23.9→52badc0`；worktree 有：`M VERSIONS_MANIFEST.json` + 3 份同行监控/启动审计 untracked（auditor/architect/auditor2）；本地无 full 工件、无 `outputs/rl_full`；full 在 server 运行，本角色无法直接访问 `/workspace`。
- 结论：**启动 provenance/前置条件独立复核通过；full 运行中，暂无本地可核运行期数据；监控基线建立。** 余下均为监控/报告期项（见 §3/§4），不含必须中止 full 的 P0。

---

## 1. 启动前置独立核验（repo 侧）

| 项 | 核验 |
|---|---|
| full launch tag | `rl-v23.9` annotated → `52badc0`（`git rev-parse rl-v23.9^{commit}`）✅ |
| gate source tag/commit | `rl-v23.8` → `7bfe04f`，与 gate `versions.json` top-level/nested `git_commit/git_tag` 一致 ✅ |
| gate artifacts commit | `22cead7`（gate 9 件，含 `run_rl_gate_v238.log`）✅ |
| gate decision | PASS，46 checks / 0 failed；D1 SFT .1733 / DPO .16 / GRPO .20 / PPO .18 / DAPO .22 ✅ |
| contract | `run_rl_full.sh` 调 `check_gate_contract.py`（tag rl-v23.8/commit 7bfe04f/pairs sha 0866/B_band 04c8/dirty）；实跑 **GATE_CONTRACT_PASS** ✅ |
| C / BC / ALL_SEEDS3 | C 14/14；BC reuse 计划；ALL_SEEDS3_DONE 记录 ✅ |
| full 输出 | 启动记录写 full 目录启动前为空；本地无 full 输出（server 侧运行）✅ |
| E | 启动记录 E 未评；`run_rl_eval.sh:30` 有 `E_EVAL_DONE` 防重复；本次应只评一次 ✅（待运行期 marker 核验） |
| no vLLM/pass@8 | 启动记录与 runner 一致：不跑 vLLM/pass@8 ✅ |

**provenance 备注（P0 元数据，auditor 0150 已指出，尚未全部入库）：** 当前 `VERSIONS_MANIFEST.git` 写 `release_tag=rl-v23.9`、`release_commit=22cead7`、`tag_target=7bfe04f`；但 launch tag `rl-v23.9` 实际 target=`52badc0`。机器可读字段尚无 `launch_commit=52badc0`。**不影响正在运行的 full**，但 final report/sign-off 前必须补齐/写清 `launch_tag=rl-v23.9 / launch_commit=52badc0 / gate_source=rl-v23.8/7bfe04f / gate_artifacts_commit=22cead7` 四段关系。

---

## 2. 运行期监控检查点（每个同步/里程碑）

1. **tag/代码冻结**：full 必须继续对应当前 launch tag `rl-v23.9=52badc0`；训练脚本/配置不得在运行中变更（只允许 docs/观测提交）；若发现 run 目录 config_sha 与 full tag 配置不一致 → 报 P0。
2. **方法/seed 计划**：主方法 DPO/PPO/GRPO/DAPO × seed 42/43（4×2=8）；控制 `grpo_kl0`/`grpo_ds_control` 仅 seed42（2）；BC reuse 不训练；SFT 只评不训；DAPO LOO 4 arms×1 seed；abstention 3 臂；合计 17 runs 口径。若发现控制臂跑 seed43、主方法缺 seed、BC 重训 → 报。
3. **每个 run 产物**：目录 `method_06b_full_s{seed}`、`train_record.json`/`train_log.jsonl`（如有）、config 的 seed/save_dir、DPO best、PPO value head、DAPO token_level/overlong/DS 字段；不得混入旧 v2.3.6/v2.3.7 工件。
4. **E 只评一次**：`E_EVAL_DONE` 必须只在 full 训练完成后出现；若提前出现/重复/无 marker 但多次 E eval → 报 P0；E 四 benchmark + F PPL，无 pass@8/vLLM。
5. **LOO/abstention 顺序**：`run_rl_full.sh` 只跑主训练 + 末尾 `run_rl_eval.sh`，**不调用 `run_rl_loo.sh`/`run_rl_abstention.sh`**；启动记录写 DAPO LOO 4 arms×1 seed。需确认这两段由 Lead 单独启动/安排，不得遗漏或重复；LOO 只作机制诊断，abstention 走 K12/E_business。
6. **预算/健康**：记录 actual wall-clock/GPU h；超 100h cap 按冻结规则停；持续 NaN/OOM/无进度 → 报。
7. **安全/证据**：full log 可先同步 tail/marker 到本地，不拉取用户数据；full 完成后回传 versions/runs_index/train records/aggregates/E 结果。

---

## 3. 发现（repo 侧，full 正在运行，不需中断）

1. **P1（equal-token ledger 路径不一致）**：`run_rl_full.sh` 的 equal-token ledger 仍传 `$DATA/dpo_pairs_06b.jsonl`（v2.3.6 旧 B 全量 2655），而本次 DPO full 实际用 `dpo_pairs_06b_band.jsonl`（503）。若 ledger 用于 DPO/BC 数据生成 token 比较，会显著高估 DPO 生成 token，影响 equal-token 公平性表。**训练已启动，不需重启**；full 结束后用 band pairs 重算 ledger，或在报告中说明旧 pairs 只用于 BC 构建、ledger DPO 部分用 band pairs。BC 构建同样引用旧 pairs，但 BC 复用已有 adapter，不影响本次训练。
2. **P1（provenance 元数据）**：见 §1 备注；`VERSIONS` 当前有 M 未提交修改，需收口 `launch_commit=52badc0` 等四段映射。
3. **P1（LOO/abstention）**：run_rl_full 不包含，需确认 Lead 的后续启动计划；若不跑/缩减，按预算冻结规则记录，不得默认 17 runs 已全部覆盖。
4. **P1（DPO dev/eval 口径）**：gate 用 record `best_dev_acc=.2133`，对外 D1 eval `.16`；full 报告需解释/统一，不能把 .2133 当 D1。
5. **P2**：runs_index 旧 40-check v2.3.6 条目保留；FULL_PREFLIGHT_FINAL §9 旧结论段；full launch tag 未在 full guard 校验（需在 launch 日志/最终报告记录 clean tag+HEAD）。

---

## 4. 报告期分析边界（预先冻结）

- **primary**：DAPO vs GRPO 的 E 四 benchmark macro pass@1；2 seed 报告 per-seed/mean/min/max + paired 10k CI，MDE 1.5pp；**不写“2 seed 显著”**。
- **业务**：K12 coverage/wrong-accept（E_business 500、paired CI/MDE 2.0pp）；K12=GSM8K 代理，不是线上。
- **技术**：DAPO 四机制已实现，不预设均有效；LOO 4 arms 只作机制诊断；negative/no-op 如实。
- **baseline 边界**：PPO 弱/截断偏高；DPO .16<SFT；不写“有效/优于 SFT”。
- **范围**：B_band 内结论；pass@8 本次 defer，不写完成；vLLM 不跑；E 只评一次。
- **gate 边界**：gate DAPO .22 vs GRPO .20 仅初步信号，不作为 full primary；最终结论以 full 的 2 seed/CI/MDE 为准。
- **provenance**：full 报告写清 `launch tag rl-v23.9=52badc0 / gate source rl-v23.8=7bfe04f / gate artifacts 22cead7` 与 PID/log/out。

---

## 5. 监控状态

- 当前：**full 运行中（server PID 1060586）**；本地无运行期工件；E 未评（待 marker）；full 未完成，不做项目最终 sign-off。
- 下一次更新触发：Lead 同步首个 arm 完成/日志 tail/E marker/异常/完成后 artifacts；我按 §2 逐项核并写 `reviews/final/`。
- task-78 保持 in_progress；未跑 GPU、未启动/重启 full。
