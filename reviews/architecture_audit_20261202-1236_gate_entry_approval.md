# Gate-entry 审批：v2.2 clean tag → 0.6B gate

- 审批人：项目架构师 / architect（task-46；**只读**：只写本文件，未改代码/设计/数据、未跑 GPU）
- 审批时间：2026-12-02 12:36（Asia/Shanghai）
- 对象：`HEAD = 1c576ee`（`test(rl): DAPO full B_band smoke and gate record fields`）+ 正在落地的 gate-entry 修正（工作区 5 M：FROZEN、current v2.2、FINAL_PLAN、PREREG、check_gate；另有 2 份其他评审报告 untracked）
- 上一轮：`reviews/architecture_audit_20261202-1153_rl_gate_final_recheck.md`
- 本地验证（只读/CPU）：`pytest tests -q` → **212 passed**；`check_links.py` → **PASS**；manifest/B_band 本地 hash 复核通过。

## 0. 结论

**当前不允许 clean tag → gate（也不允许现在跑 0.6B gate）。** 修完 §2 的 4 个最小 P0、提交成 clean commit + tag 后**即可在 SFT P5 结束、GPU 空闲、B_band≥300 时开 gate**；gate PASS 后再做 final sign-off（本次不是 final sign-off）。

- 已核通过的部分：DAPO full 20 步 B_band smoke（机制链路）✅；`check_gate` 已能读 DAPO token-level/overlong/batch_fill 字段、PPO EV 已改为 value-loss 或 EV ✅；gate 脚本含 DAPO 步骤 + summary + check_gate（失败 exit 1）✅；manifests（full sha256/rows/generator/seed/intersections/server_block）✅；FROZEN 已把流程改为 gate-entry → gate → PASS → final sign-off/full ✅（正在落地）；repo 在 `1c576ee` 时 clean、link PASS ✅。
- 仍缺：**gate 判据的 no-op/漂移**（GRPO/DAPO NaN 检查读不到字段、DAPO clipfrac 标"诊断"但仍是硬门、DPO `acc>=0.5` 未预注册）；**B_band 只有本地 smoke manifest，gate 不生成 server B_band manifest**；**冻结流程未留痕**（原地改 current 违反 FROZEN §3.1；FROZEN 已提前写"已获 gate-entry 条件批准"；PREREG 的 clipfrac 修正无 changelog）；**clean tag 尚未创建**（当前 worktree 仍有未提交修正 + untracked 报告）。

## 1. 已验证通过（gate-entry 技术条件）

### 1.1 DAPO full B_band smoke（`reports/DAPO_FULL_SMOKE.md`，20 步）

| 项 | smoke 值 | 判定 |
|---|---:|---|
| steps / batch_filled_rate | 20 / 1.000 | ✅ |
| reward_mean / zero_var_all_mean | 0.3603 / 0.0000 | ✅ |
| last_eos_rate / last_trunc_rate | 0.75 / 0.25 | ✅ |
| last_kl | 0.0 | ✅ |
| last_clipfrac | 0.000586 | ⚠️ 远低于旧 0.02（本轮修正中） |
| overlong_penalized_total / overlong_eos_penalized_total | 118 / 71 | ✅ 带 EOS 也生效（v2.2 §6 要求） |
| dapo_dynamic_sampling / dapo_overlong_shaping / dapo_token_level | true / true / true | ✅ |
| D1 eval（A2 起点） | n=150、pass@1=0.1733、verify_timeouts=0 | ✅ |

- smoke 证据文件存在：`outputs/rl_smoke/dapo_a2_band/{train_record,train_log}.jsonl`、`..._D1.json`；报告明确"不替代正式 gate、B_band 32<300、20 步只验证机制"✅。
- 结论：DAPO full **机制链路已本地验证**（非正式 gate 结果）。

### 1.2 check_gate / gate 脚本

- `check_gate.py` 已含 DAPO：reward>0.10、zero_var_all<0.35、EOS、clipfrac、batch_filled_rate≥0.9、token_level、overlong_shaping、kl=0、NaN；PPO 已改为 `value_loss_reduction>=0.3 或 EV>-1`，EV 仅诊断；DPO 已加 margin/acc 检查。
- `train_grpo.py` final record 已写 `batch_filled_rate`/`dapo_dynamic_sampling`/`dapo_overlong_shaping`/`dapo_token_level`/`overlong_*_total`；`train_ppo.py` 已写 `reward_mean`/`nan_detected`/`value_loss_reduction`；`train_dpo.py` 已写 `nan_detected`。
- `run_rl_gate.sh`：DAPO gate 段 + `make_gate_summary` + `check_gate`（FAIL→`fail`）✅；versions 已含 git_commit/git_dirty/adapter_sha256/pairs_sha256/tokenizer/`data_sha256{D1,D2}`/config_sha✅（部分仍缺，见 §3）。
- `pytest` 212 passed；无 GPU 操作。

### 1.3 manifests / server block

- `data/manifests/` 5 个文件（RL_SPLIT/D1_D2/K12/E_business/B_band）已入库；本地 10/10 文件 sha256 与 manifest 一致 ✅。
- **server_block 的 sha256 与本地文件 raw bytes 不同，但已核为"同一批行的规范化序列化"**：把本地行按 `json.dumps(row, ensure_ascii=False)` 默认分隔符 + `\n` 重写后，5 个文件的 server sha256 **全部命中**（D1/D2/K12/E_gsm8k/E_business）；即 server/local **语义内容一致**，仅序列化字节不同。→ 这不再是阻塞，但需在 manifest/README 写明 canonical hash 与 server 序列化口径（见 §3 P1）。

## 2. 最小 P0（修完即允许 clean tag→gate）

| # | P0 | 证据 | 最小修复 |
|---|---|---|---|
| P0-1 | **GRPO/DAPO NaN 检查是 no-op** | `check_gate.py:64/89` 读 `nan_detected`；`train_grpo.py` final `train_record` **未写该字段**（只有 per-step log 有），默认 `False` → 永远 pass；train_ppo/train_dpo 已写 | `train_grpo.py` final rec 增加 `"nan_detected": any(bool(r.get("nan_detected")) for r in log_rows)`（或 loss/越界检查），并让 check_gate 的 grpo/dapo no_nan 真正读到 |
| P0-2 | **DAPO clipfrac 名为诊断、实为硬门；DPO acc 阈值未预注册** | PREREG/current v2.2 已改"DAPO clipfrac∈[0,0.5] 仅诊断"，但 `check_gate.py` 仍用 `add(...pass条件...)`——clipfrac>0.5 或 NaN 会直接 FAIL gate；`check_gate.py:55` 的 `acc_last20>=0.5` 不在 PREREG（PREREG 仅"margin/acc 非退化"） | clipfrac 改为 `checks.append({"pass": True, ...diagnostic})`（真正不参与硬失败），或将其登记为硬判据（二选一并同步 PREREG/current/plan）；`acc>=0.5` 或写进 PREREG，或改成"相对首步不退化" |
| P0-3 | **B_band 工件不闭环** | 已入库 `B_band_manifest.json` 是**本地 smoke**（32 行、limit=120、`B_band_local.jsonl`）；`run_rl_gate.sh` grep 无 `B_band_manifest`，gate 重建 server B_band（≥300）后不会写 manifest；`data/manifests/README.md` 仍写"待 gate 重建后补" | gate 脚本在 band 校验后写 `data/manifests/B_band_manifest.json`（server path/rows/sha256/limit/seed/model/adapter/git_commit），或 gate 后立即由 collector 生成并回传；README 说明 smoke manifest 与 gate manifest 区分 |
| P0-4 | **冻结流程/clean tag 留痕** | `FROZEN §3.1:42` 禁止原地修改 `docs/design/current/`，但 current v2.2 正被原地改（clipfrac 判据 + gate 表）；`FROZEN:4` 已提前写"已获 gate-entry 条件批准"（尚未批）；PREREG 的 clipfrac 修正无 changelog；`git status` 5 M + 2 untracked，tag 未创建 | ① 在 FROZEN §5 + PREREG 加变更记录（时间/原因："smoke 后、gate 前修正，未见 gate 结果"），并说明 current 原地修改的例外依据（用户/架构师授权，或按 §4 另出 v2.2.1/addendum）；② 等审批结论落定后再写 FROZEN"已获批准"；③ 提交全部修正、确认 `git status` clean + link PASS、`git tag rl-v22-gate` 后再跑 gate |

> 修完 P0-1..P0-4 后：**允许**在 SFT P5 结束（`ALL_SEEDS3_DONE`）、GPU 空闲、server B_band≥300 时，按 `run_rl_gate.sh` 跑 DPO/PPO/GRPO/DAPO gate；gate PASS 后才 full / 1.7B / final sign-off。

## 3. P1（不阻塞 gate 启动，gate 后/final sign-off 前）

1. **versions 继续补全**：`data_sha256` 已含 D1/D2，建议补 B/B_band/E（gate 依赖 B→B_band）；补 `band_stats_sha256`、`run_id`（`$OUT` 固定，2 seed 会覆盖）；`git_commit/git_dirty` 在服务器无 `.git` 时会是 unknown/0，建议用 `GIT_COMMIT/GIT_DIRTY` 环境变量或提交文件兜底。
2. **gate 产物回传**：`reports/gate/{versions,gate_summary,gate_decision,band_stats}.json`、`results/runs/runs_index.json`、`reports/figures/INDEX.md` 仍不存在（v2.2 §11）；建议 gate 后增加 collector 脚本并入库。
3. **eval 命名**：`a2_sft_D.json/dpo_best_D.json/...` 实际评 D1，建议改 `*_D1.json` 并同步 check_gate/make_gate_summary 键。
4. **equal-token ledger / aggregate_stats / pass@8 / full+LOO runner** 仍未接入 runner（PREREG:111 工件）；gate 不阻塞，full/sign-off 前补。
5. **docs/索引**：`reports/INDEX.md`、root README/PROJECT_STRUCTURE、`reviews/INDEX.md`（仍 54 口径；审查时 12-02 报告未索引）、`data/README.md`/`DATA_CARD.md` 未登记 D1/D2/K12/E_business；`run_rl_gate.sh` header 仍写 5 步（实际 6）；v2.2 current 头部仍写"草案/待晋升"与 FROZEN 矛盾。
6. **server/local 规范化哈希**：在 manifest 或 README 记录 canonical sha256 与 server 序列化口径（本审批已用本地重算证明 5/5 语义一致；建议脚本化 `canonical_sha256` 字段，避免下次再对不上）。

## 4. 明确回答

1. **是否足够 clean tag→gate：当前不够**——`git status` 仍有 5 M（FROZEN/current v2.2/FINAL_PLAN/PREREG/check_gate）+ 2 份评审报告 untracked；tag 未创建；且 P0-1..P0-4 未闭环。修完并 commit/tag 后足够。
2. **是否允许 SFT P5 结束后跑 0.6B gate：当前不允许**；最小 P0 = P0-1（GRPO/DAPO NaN 真检查）+ P0-2（clipfrac 真诊断/DPO acc 阈值预注册）+ P0-3（server B_band manifest）+ P0-4（冻结修正留痕 + clean tag）。四项都是小修，修完**即允许**，无需再整体复审；只要在 gate 前给出：clean commit/tag 哈希、PREREG/FROZEN changelog、B_band manifest 生成/回传证据、`pytest` 通过。
3. **本次不是 final sign-off**；final sign-off 需 gate PASS 后另审；gate 失败按 PREREG 不进入 full，不用 full 反推 gate。

## 5. 说明

- 本报告只读；审查期间 Lead 正在落地 gate-entry 修正（worktree 变化），以上以 12:36 快照为准。
- 报告不加入 `reviews/INDEX.md`（索引更新本身是 P1；由 Lead 统一更新）。
