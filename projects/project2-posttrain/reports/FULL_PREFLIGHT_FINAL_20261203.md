# Full Preflight Final（2026-12-03，v2.3.6；2026-12-04 v2.3.8 gate PASS 收口）

> **当前状态（2026-12-04 文档维护）**：**v2.3.8 gate PASS（46 checks / 0 failed）已收口**；canonical `reports/gate/` **9 件已入库**（decision/summary/versions/B_band_manifest/四方法 record/`run_rl_gate_v238.log`）；`VERSIONS_MANIFEST.status=full_running`（gate 段=gate_pass，含 `full` 块）；`runs_index` 已追加 v2.3.8 gate run 与 full_launch 条目；gate/full-launch sign-off 均已通过；**full 运行中（2026-12-04 01:47 启动，PID 1060586，结果未出）**。
> 版本映射：gate source tag **`rl-v23.8` = `7bfe04f`**；gate artifacts commit **`22cead7`**；release/full tag **`rl-v23.9` = `52badc0`**。
> 本文 §1–§9 保留 **v2.3.6 时点**内容（`checks=40`、`decision=PASS`、`VERSIONS：PARTIAL` 等均为历史，不再代表当前状态）；v2.3.8 当前状态见 **§10**。v2.3.7 gate FAIL 与首次 FAIL 原始证据保留：`reviews/gate_v237_fail_20261203/`、`reviews/gate_fail_20261203/`（日志均已入库、未覆盖）。
> 预算：§8 的 **61–79（不含 gate）/65–85（含 gate）GPU h** 为 canonical；`reports/BUDGET_FREEZE.md` 为唯一冻结口径；current v2.3 §12 旧表 86–114→69–91 为历史未砍上界，不引用。

> 结论：**v2.3.8 gate PASS（46/0）→ full 已启动运行中（01:47，PID 1060586）；结果未出，最终结论待 full 完成。**

## 1. Gate PASS 证据（v2.3.6 时点快照，历史；当前 v2.3.8 见 §10）

已从服务器回传并入库：

```text
reports/gate/gate_decision.json      PASS
reports/gate/gate_summary.json
reports/gate/versions.json
reports/gate/B_band_manifest.json    rows=481
reports/gate/dpo_06b_gate_train_record.json
reports/gate/grpo_06b_gate_train_record.json
reports/gate/ppo_06b_gate_train_record.json
reports/gate/dapo_06b_gate_train_record.json
reports/gate/run_rl_gate.log
```

gate：

```text
decision=PASS
checks=40
failed=0
```

`results/runs/runs_index.json` 已创建，记录 gate PASS。

## 2. C dev 证据（已归档）

```text
reports/evidence/d1_qwen17b_lora_r16_seed44_C.json
reports/evidence/C_AFTER_GATE_DONE.txt
reports/evidence/C_after_gate.log
```

C：

```text
n=300
pass@1=13.33%
format=52.67%
verify_timeouts=0
```

D1 1.7B C dev 两个 seed 均为 13.33%；C 14/14。

`reports/figures/sft_3seed/sft_3seed_metrics.json` 已更新，不再写 missing seed44。

## 3. DPO 分布 P0（已修）

DPO full 改为：

```text
pairs = data/processed/dpo_pairs_06b_band.jsonl
rows = 503
sha256 = 086627fad89bcca89095099158c44ac4f0ae316e7803188e2af6be4adc86f9d5
```

来源：

```text
B 全量 2655 pairs 中，按 B_band 的 481 prompts 过滤
```

这样 DPO / PPO / GRPO / DAPO 的 full 主比较都使用 B_band prompt 分布。

- DPO 30% SFT replay 仍保留，报告中注明“DPO 配方含 replay”；
- DPO best vs PPO/GRPO final 作为 P1 说明；
- DPO gate 结果仍用旧 B 全量 pairs，仅历史 gate，不用于 full 主比较。

## 4. 路径统一

已修：

```text
eval_c_after_gate.sh
  GATE_DECISION 默认改为 /workspace/outputs/rl_fix/gate_decision.json

run_rl_full/eval/loo/abstention/start_full
  默认 GATE_DECISION 均为 /workspace/outputs/rl_fix/gate_decision.json
```

不再存在 `rl_fix_v235` 与 `rl_fix` 混用。

## 5. VERSIONS / provenance

已回填：

```text
B_band rows=481 sha=04c8...
DPO band pairs rows=503 sha=0866...
A2 adapter sha=380f...
BC adapter sha=fa1c...
```

`reports/VERSIONS_MANIFEST.json`：

```text
status=full_preflight_ready_pending_signoff
tag planned=rl-v23.6
```

commit 待 clean commit 后填。

## 6. Full 范围

```text
vLLM：不使用
pass@8：本次 full 不执行，后续单独补
训练/评测：全部 HF
```

## 7. 数据 / adapter / 配置

已核：

```text
B_band 481
DPO band pairs 503
D1/D2 150/150
K12_calib 200
E_business 500
E 四 benchmark 1319/500/500/200
F PPL 2000
A2 adapter 存在
BC adapter 存在
full configs 存在
```

## 8. 仍剩余

### P0：final sign-off / 用户启动授权

技术侧已 READY；full 仍未启动。

### P0：clean versioned tag

当前工作区仍有未提交改动；full 必须：

```text
commit
-> worktree clean
-> tag rl-v23.6
-> 从 clean tag 启动
```

### P1

- C 脚本头部注释仍写 batch=1（实际 batch4）；
- `run_rl_full` 的 temp config/save_dir 尚未 dry-run；
- 预算统一为：

```text
full package（不含 gate）约 61–79 GPU h
含 gate 约 65–85 GPU h
```

- DAPO 四机制只可写“已实现”，不可写“四机制均有效”；
- DPO/PPO/GRPO 的 replay/best/PPO 500/dropout 等 P1 在 full 报告中说明。

## 9. 结论（v2.3.6 时点，历史；当前 v2.3.8 见 §10）

```text
技术数据：READY
gate PASS 证据：ARCHIVED
C 14/14 证据：ARCHIVED
DPO 分布 P0：FIXED
路径：UNIFIED
VERSIONS：PARTIAL（commit pending）        ← v2.3.6 时点，已过时
clean tag：PENDING                          ← v2.3.6 时点，已过时
final sign-off：PENDING                     ← v2.3.6 时点，已过时
full：NOT STARTED
```


## 10. 当前状态（2026-12-04，v2.3.8 gate PASS；full 运行中）

```text
gate：PASS，46 checks / 0 failed（v2.3.6 旧 PASS=40 checks，仅历史）
canonical：reports/gate/ 9 件（decision/summary/versions/B_band_manifest/4 records/run_rl_gate_v238.log）
版本映射：gate source rl-v23.8=7bfe04f；gate artifacts 22cead7；release/full tag rl-v23.9=52badc0
VERSIONS：status=full_running（gate 段=gate_pass；full 块 status=running）；gate run_id=gate_gate_s42_7bfe04f_20261204-0112
runs_index：已追加 gate_gate_s42_7bfe04f_20261204-0112（PASS/46/0/tag/commit）与 full_launch_v239_52badc0_20261204-0147（kind=full_launch，status=running）；旧 2f416f4 条目为历史；full 结果字段待完成后补
D1（n=150）：SFT .1733 / DPO .16 / GRPO .20 / PPO .18 / DAPO .22（仅链路+初步信号，不构成方法结论）
sign-off：auditor 0148 通过 / auditor2 final 通过 / auditor3 0150 通过 / architect 0155 通过（技术/工件侧）；用户已授权
full：运行中（2026-12-04 01:47 启动；PID 1060586；out=/workspace/outputs/rl_full；log=/workspace/logs/rl_full/run_rl_full_v239.log）；结果未出
预算：reports/BUDGET_FREEZE.md（61–79 / 65–85 / cap100）
```
