# task-81 独立复核：实际结论、数字一致性、E once、held-out、1.7B、PPO、repro/PPT

- 只读、未跑 GPU；HEAD `b15e865`（`feat(ppt): add narrative/figure/attribution PPT v2`）+ 前序交付 commit；本地无服务端 GPU/原始 per-benchmark E JSON（`E_PRIMARY_EVIDENCE.md` 已注明服务器容器停止，原始 50 个 per-bench json 未回传）。
- 复核对象：`FINAL_REPORT_20261207.md`、`FINAL_RESULTS_SUMMARY_20261207.md`、`FULL_RESULTS_AND_DATASETS_20261206.md`、`FULL_RESULTS_TABLE_20261206.md`、`DECISION_MEMO_20261207.md`、`TRANSFER_ANALYSIS_20261207.md`、`INTERVIEW_QA.md`、`PPT_TALK_SCRIPT.md`、ppt_v2（18 slides）与 ppt v1、`repro/README.md`、`repro/MANIFEST.json`、`reviews/evidence/final_results_20261207/`（E_primary、held-out、passk、K12、1.7B）。
- 原始结果复核：held-out 204、pass@k 250×8、K12/E_business、1.7B E_math500、E_primary aggregate/primary JSON；E_EVAL_DONE 仅一个（2026-12-05T18:23:25Z）。

> # 结论：**不通过（当前交付版本）；P0 修正后复审可转通过**
> 主决策“DAPO 没有显著优于 GRPO、本轮不上线 DAPO”仍成立；但交付中的 **E per-benchmark 表、0.6B→1.7B 边界论证、主比较方向符号**有 P0 级数字/口径错误，repro/PPT 还有交付一致性问题。必须修正后重新签认，不能按当前版本 final。

## P0

### P0-1 E per-benchmark 列错位：MATH-500/GSM-Sym/LiveMath 值被错配

`aggregate_v23.py` 用 `sorted(root.rglob("*.json"))` 收集每臂的 4 个 benchmark；`run_rl_eval.sh` 的输出文件名排序实际为：
`E_gsm8k, E_gsmsymbolic, E_livemathbench, E_math500`。
因此 `aggregate_v23.json` 的 values 顺序是 **[gsm8k, gsm-sym, livemath, math500]**，不是文档表头假设的 [gsm8k, math500, gsm-sym, livemath]。

独立证据：`primary_dapo_vs_grpo_s42.json` 的 benchmark diffs 与按上述实际顺序重算的 aggregate 差值逐项吻合（E_gsm8k .000758 / E_gsmsymbolic -.004 / E_livemathbench +.010 / E_math500 +.004，b_minus_a 取反后）。

正确值（0.6B E）：

| Arm | GSM8K | MATH-500 | GSM-Sym | LiveMath | macro |
|---|---:|---:|---:|---:|---:|
| SFT A2 | 62.09 | **35.00** | **55.00** | **6.50** | 39.65 |
| DAPO s42 | 63.31 | **34.80** | **57.60** | **8.00** | 40.93 |
| DAPO s43 | 63.23 | **36.60** | **56.20** | **7.00** | 40.76 |

当前文档/旧 PPT 写成 SFT `MATH=55.00 / GSM-Sym=6.50 / LiveMath=35.00`，即把 **GSM-Sym 55、LiveMath 6.5、MATH 34.8/35** 错配到 MATH/GSM-Sym/LiveMath 三列（macro 不受影响，但 per-bench 表与基于它的 LOO/1.7B 论证受影响）。
影响文件：`FULL_RESULTS_AND_DATASETS_20261206.md:67-78`、`FULL_RESULTS_TABLE_20261206.md:9-19`、旧 PPT v1 slide 9；`FULL_RESULTS...` LOO 表 `完整 DAPO s42 MATH-500=57.60` 也因此错误（实际 **34.80**；LOO arms 32.20/34.40/36.20/35.20 与完整 34.80 同量级，**不存在“差距异常大”**，应删该 caveat/重审）。

### P0-2 1.7B 边界论证用错 0.6B 数字：0.6B DAPO E_math500 不是 57.6%，而是 34.8%

当前交付多处写：
`0.6B DAPO E_math500 57.6%，仍高于 1.7B DAPO 52.4% → 不能把 0.6B null 归因于容量`。
57.6 是 **GSM-Sym** 值；0.6B DAPO 的 E_math500 实际是 **34.80%**（s42；s43 36.60%）。
1.7B DAPO 52.4% **高于** 0.6B 34.8%，不是反例。正确边界应是：

```text
1.7B DAPO 52.4 > GRPO 51.0 > SFT 49.8（100 步/单 seed/E_math500 only）
0.6B DAPO E_math500 34.8（250 步）；1.7B 更高，但步数/seed/预算不可比
=> 容量仍未被隔离；不能说 0.6B null 已被 1.7B 结果反驳，也不能说容量是唯一原因
```

影响：`FINAL_RESULTS_SUMMARY_20261207.md:103-107`、`DECISION_MEMO_20261207.md:116`、`TRANSFER_ANALYSIS_20261207.md`、`INTERVIEW_QA.md:9`、`PPT_V2_PLAN.md:209-213`、`PPT_V2_FIGURE_PLAN.md:18,106-108`、`build_ppt_v2.py:140,807,1751-1772`、final PPT v2 slide 14、旧 PPT v1。**这是实际结论级错误，不是排版。**

### P0-3 主比较方向符号未统一/自相矛盾

- aggregate：DAPO macro **40.84%**，GRPO **40.62%** → DAPO **高 0.22pp**。
- `primary_dapo_vs_grpo_2seed.json` 的 `pooled_mean_diff_b_minus_a = -0.002216`；`E_PRIMARY_EVIDENCE.md` 明确 `a=DAPO, b=GRPO, Δ=mean(GRPO−DAPO)`，所以 Δ=-0.22 表示 **DAPO 高 0.22pp**。
- 交付却反复写 `DAPO vs GRPO 2seed = -0.22pp`，PPT slide 8 同一页前句写“40.84 vs 40.62（2seed -0.22）”、后句写“DAPO 仅比 GRPO 高 0.22pp”，**同页矛盾**；`FINAL_REPORT`、`FINAL_RESULTS_SUMMARY`、`DECISION_MEMO`、`INTERVIEW_QA`、`PPT_TALK_SCRIPT` 同样未写方向/estimand。

修正：统一写 `GRPO−DAPO = −0.22pp（DAPO +0.22pp），CI 跨 0，不显著`，并保留 E_PRIMARY_EVIDENCE 的 estimand 说明。
另：`DAPO vs SFT +1.28pp` 是 **s42 paired secondary**（`primary_dapo_vs_sft_s42.json`），2seed macro 差为 +1.19pp；当前多处未标 s42，需明确，避免与 2seed 表混用。

## P1

1. **E once 通过**：`E_primary/E_EVAL_DONE` 唯一 2026-12-05T18:23:25Z；aggregate 50 files、primary JSON；E pass@1 只评一次；E_business/held-out/pass@k 为 secondary/diagnostic，文档边界已写。
2. **held-out 204/1 timeout 通过**：raw n=204；DAPO s42 `verify_timeouts=1`，pass@1=.220588（45/204），45/203=22.17%；SFT18.63/GRPO21.81/DAPO24.26；与 docs/PPT 一致。
3. **PPO 失败归因通过**：final report/PPT 写 s42 退化 + s43 挂死 + invalid/protocol deviation，明确不写“PPO 方法失败/有效”；与 raw 证据一致。
4. **1.7B raw 通过/边界未通过**：raw `sft17_E_math500` .498、`grpo_E_math500` .510、`dapo_E_math500` .524；configs `max_steps:100, group_size:4, seed:42`；数值和 100 步/单 seed 边界本身正确，但 0.6B 对照错误（P0-2）。
5. **Repro 清单完整性/一致性**：
   - `repro/README.md:107` 仍指向旧 **ppt v1** `reports/ppt/项目2...20261206.pptx`；final v2 deck 未在 README 突出，且旧 v1 含错误 E per-bench 表；应改指 v2。
   - `repro/MANIFEST.json` 未包含 `reviews/evidence/final_results_20261207/E_primary/` 的 aggregate/primary/E_EVAL_DONE；E primary 的可复现证据未入包（README 只写结果 JSON 目录）。
   - MANIFEST 44 files 中 1 个 hash 不符：`docs/plan/7DAY_IMPROVEMENT_PLAN.md`（declared b10671… vs actual 2b204f…）；需 regenerate/修正。
   - 工作区有 PPT 锁文件 `~$...v2...pptx`、`run_after_safe_holdout.sh` 修改、untracked `run_after_holdout.sh`；交付前 clean。
6. **E raw per-benchmark 未回传**：`E_PRIMARY_EVIDENCE.md` 注明原始 50 个 server `/workspace/logs/rl_full/eval_resume/*.json` 未拉回；本地只有 aggregate/primary。做 E per-bench 表复核时只能依赖 aggregate order + primary diffs；建议把 50 个原始 JSON 同步入 `reviews/final/.../E_primary/raw/`（或明确 server-only + 校验脚本）。
7. **E per-bench 的旧报告/旧 PPT**：`FULL_RESULTS_TABLE_20261206.md`、`FULL_RESULTS_AND_DATASETS_20261206.md`、旧 PPT v1 slide 9 需重生成；若保留旧版，应标 superseded，不能与 final v2 并列。

## P2

- `FINAL_RESULTS_SUMMARY`/`DECISION_MEMO`/`TRANSFER_ANALYSIS`/`INTERVIEW_QA` 多份文档重复同一组数字，后续应单一 source-of-truth 生成（建议由 E_primary aggregate + heldout/passk/K12 JSON 自动生成）。
- `PPT v2` slide 8/11 的 `-0.22` 与 “DAPO 高0.22” 矛盾需清理；slide 14 的 57.6 反例需删/改。
- `FULL_RESULTS_AND_DATASETS_20261206.md` 状态段仍写 abstention 未完成/holdout 运行中（12-06 历史态），最终版应删旧状态。
- `repro/README` 的 E 复现命令只给单模型 `E_math500` 示例，未给 E 四 benchmark + aggregate/primary 的复现命令；补充命令/脚本。

## 判定

- **不通过（当前交付）**：P0-1（E per-bench 列错位）、P0-2（1.7B 边界用错 0.6B 数字）、P0-3（主比较方向符号/自相矛盾）必须先修；repro/PPT 的 P1 也要在 final 前清。
- 主决策“DAPO 不显著、不上线”不受影响；但 1.7B 的解释方向、E per-bench/LOO 表述必须按正确数字改，否则属于错误结论。
- 修正只需文档/图表/PPT/repro manifest，不需 GPU/重跑实验；修正后可按原数据复签。
