# 最终外部复审 v2.2 sign-off（task-42）

- 审查人：`auditor2`（只读；只写本报告）
- 时间：2026-12-02 11:50（Asia/Shanghai）
- 对象：`docs/design/current/项目2.0_v2.2_完整实验方案_20261202.md`、FROZEN、PREREG、K12/E_business、DAPO full/LOO、`run_rl_gate.sh`、`check_gate.py`、`make_gate_summary.py`、`aggregate_stats.py`、`eval_risk_coverage.py`、DAPO A2 smoke 日志
- 结论：**有条件通过（暂不允许 final sign-off）**。设计/工件已基本闭环；但 **DAPO smoke 尚未完成且当前证据 EOS=0/trunc=1/batch_fill 失败，gate 判据与预注册还不一致**，必须先修并跑通 gate，才能 sign-off。

---

## §0 四维评分

| 维度 | 分数 | 理由 |
|---|---|---|
| 合理性 | **4/5** | K12/E_business/pre-reg/primary/MDE/CI/gate 设计已闭环；扣分在 gate 判据与预注册不一致、DAPO smoke 证据不成立。 |
| 完整性 | **4/5** | DAPO full/LOO 配置、gate 接线、check_gate、K12/E_business、FROZEN 已补；缺 DAPO 2 seed/LOO runner 和一版干净的 gate 证据。 |
| 创新性 | **2.5/5** | DAPO-style adaptation + LOO-4 + no-gold risk–coverage，工程/应用贡献，不是新算法；表述已收窄。 |
| 可行性 | **3.5/5** | 预算 80–103h cap100 可砍到 ≤100；但 DAPO smoke 的 EOS/underfill 和 gate 判据会直接影响 gate 能否通过。 |
| **综合** | **3.5/5** | **有条件通过；final sign-off 暂缓。** |

---

## §1 已确认修好的部分

- **v2.2 已进入 `current/`**，FROZEN 记录 C1 授权与“sign-off 前不启动正式 gate/训练”；流程正确。
- **K12_calib=200**：来自 GSM8K train，A6 已见故业务表排除 A6；A2/BC/DPO/PPO/GRPO/DAPO 未训练 GSM8K；K12 与 E 交集 0；E_business=500 固定子集；manifest/hash 齐。
- **预注册**：primary pass@1（E 四 benchmark）/ K12 coverage；MDE 1.5pp/2.0pp；paired bootstrap 10,000；E 只评一次；技术/业务冲突并列；判定规则写清。
- **DAPO full 代码/配置**：DS fill batch、token-level total-token、overlong soft（带/不带 EOS）、clip-higher 0.2/0.28、`kl_coef=0.0`；`dapo_06b_full.yaml` 与 4 个 LOO 配置已存在。
- **gate 接线**：`run_rl_gate.sh` 已加 `[6/6] DAPO full gate` + `dapo_D` eval + `check_gate.py`；`make_gate_summary.py` 已包含 DAPO record/eval（missing 列表也含 `dapo_D`）。
- **预算**：73–94 pre，10% buffer 80–103，cap100；LOO 4→2 可回落 ≤98；主方法 2 seed 不砍。

---

## §2 仍会推翻结论的 P0（必须修完才可 sign-off）

### P0-1 DAPO A2 smoke 证据不完整/不干净

- `outputs/rl_smoke/dapo_a2_real/train_record.json` 仍是 **steps=2**（旧 2-step run）；
- `train_log.jsonl` 同时包含旧 2-step run 和正在跑的 20-step run（append），当前最后只到 step 13；**没有 20 步最终 record**。
- smoke 配置用 `data: B.jsonl`（不是 gate 的 `B_band.jsonl`）、`max_new_tokens: 256`（gate 512），与 gate 条件不一致。
- 必须：用 `dapo_06b_gate.yaml` 的 B_band/512/seed42，**干净目录重跑 20–50 步**，产出唯一 `train_record.json`（steps=20/40）和 `train_log.jsonl`；旧 run 不要 append 混在一起。

### P0-2 smoke 显示 EOS=0 / trunc=1 / batch_fill 失败，gate 很可能不通过

- 当前 20-step run 日志：每一步 `eos_rate=0.0, trunc_rate=1.0`；gate 要求 `EOS>0.05`；
- step 7/8/12/13 `batch_filled=false`，`kept_groups=0`；gate 要求 `batch_filled_rate>=0.9`；
- 这是 `max_new_tokens=256` + B.jsonl 的结果，但即使换 512/B_band，也必须先验证 EOS/format 能过 gate；否则 DAPO full gate 直接 FAIL。
- 必须：修正生成/停止/格式配置或 gate 参数（不能为了过 gate 改判据），重跑；在 gate 前报告 `eos_rate`、`trunc_rate`、`batch_filled_rate`、`kept/dropped/attempts`。

### P0-3 gate 判据与预注册不一致

- `check_gate.py:75` DAPO `reward>0.05`，PREREG/EXPERIMENT_PLAN 写 **`reward>0.10`**；
- `check_gate.py` DAPO **没有 KL 检查**，但 PREREG 的 GRPO/DAPO 行写 **KL∈[0.001,0.1]**；DAPO full 设计是 **KL=0**，两者冲突；
- `check_gate.py` 没有 **overlong 带 EOS 也生效** 的检查，虽然最终方案要求 DAPO gate 验证；
- 必须统一：
  - DAPO reward 阈值改成与 PREREG 一致（>0.10，或明确 DAPO 单列 >0.05 并同步 PREREG）；
  - DAPO KL 例外写清（KL=0；用 approx_kl/无 KL 监控，不要套 GRPO 的 KL 区间）；
  - 加 overlong/EOS 有效性检查，或把检查放到 gate smoke 报告并让 check_gate 读取。

### P0-4 还没有一次“完整 gate PASS”的证据

- `run_rl_gate.sh` 已接 DAPO，但尚未看到 `gate_summary.json`/`gate_decision.json` 的 PASS；
- final sign-off 必须以 **DPO/PPO/GRPO/DAPO 四项 gate 全 PASS** 为前提；当前只有配置和代码，没有 gate 结果。
- 必须：DAPO smoke 通过后，按预注册跑完整 gate（4 方法 40–50 步），生成 gate_decision；失败方法不进入 full。

---

## §3 P1（不阻塞 gate，但影响最终质量）

1. **DAPO full 2 seed**：`dapo_06b_full.yaml` 只有 seed42；full 2 seed 需要 seed43 配置/runner，报告 seed 数一致。
2. **DAPO LOO runner**：4 个 LOO 配置已有，但没有看到批量 runner/汇总脚本；LOO 1 seed 诊断需要统一 eval/aggregate。
3. **batch_filled 统计**：`train_grpo.py` 在 attempts 用完仍不足 bs 时用较少 group；报告要标 `batch_filled_rate`/underfill，不能静默。
4. **业务 coverage MDE**：`eval_risk_coverage.py` 有 `--mde 0.02` 与 coverage CI，但需确认最终 gate/full 报告使用该 MDE；`aggregate_stats.py` 只做 pass@1。
5. **DAPO 2 seed/LOO 预算**：gate 后按实测 step time 重算；若 103h 上界，按预注册 LOO 4→2 臂砍到 ≤100；主 2 seed 不砍。
6. **文档一致性**：`dapo.py`/README 已更新为 full 实现，保留；`check_gate` 与 PREREG 修改后同步 README/最终方案。

---

## §4 是否 final sign-off

**暂不允许 final sign-off。**

- **可以有条件进入 0.6B gate**：设计/配置/预注册/K12/E_business/check_gate 已基本齐；先完成 **P0-1/P0-2/P0-3** 的 smoke/判据修复。
- **final sign-off 条件**：DAPO smoke 用 gate 配置跑出干净 20–50 步记录；EOS/trunc/batch_fill 达标或判据明确；`check_gate` 与 PREREG 一致；完整 gate 产生 `gate_decision=PASS`；此后才 sign-off 进入 full。
- 在 P0-1–P0-4 修完前，FROZEN 的“final sign-off pending”状态应保持，不启动正式 full/1.7B。

---

**一句话**：v2.2 的业务/统计/预算/数据切分已经可以 sign-off 级别，但 **DAPO 的 gate 证据还不存在且当前 smoke 的 EOS/underfill 会直接导致 gate FAIL；gate 判据本身也和预注册打架**。先修 P0-1–P0-4，再给通过和 final sign-off。
