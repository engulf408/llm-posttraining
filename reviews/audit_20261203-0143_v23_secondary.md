# 项目 2 RL 实验方案 v2.3 二次独立评估（auditor3 / task-60）

- 评审人：**auditor3**（独立二次评估；只读；**未跑 GPU、未训练、未启动 gate/full**）
- 时间：2026-12-03 01:43（Asia/Shanghai）
- 快照：`HEAD = 12dba2c406a98c30d759547d1eed1ee82538837a`（`docs(rl): v2.3 P0-F runner/eval/ledger additions`）；tag `rl-v22-gate = 89dbd88`（**落后 HEAD 两个提交，v2.3 未打 tag**）；worktree 仅 2 个 untracked（`reports/RL_FORMULAS_OBSIDIAN.md`、`reports/RL_METHOD_COMPARISON_OBSIDIAN.md`），tracked 无改动。
- 范围：`docs/design/current/项目2.0_v2.2_完整实验方案_20261202.md`、`reports/EXPERIMENT_PLAN_V2_3_REVISION.md`、`reports/PREREGISTRATION_RL_20261202.md`、`reports/VERSIONS_MANIFEST.json`、`configs/server/tuning/rl_fix/*`、`scripts/run_rl_*.sh`、`scripts/{equal_token_ledger,aggregate_v23,aggregate_stats,collect_gate_artifacts,check_gate,make_gate_summary,eval_*}.py`、`src/train_*.py`、`data/manifests/*`。
- 方法：静态逐文件审阅 + **仅 CPU** 联动性复现（在 `%TEMP%` 构造 runner 真实输出布局，实跑 `aggregate_v23.py` / `equal_token_ledger.py`，不写项目目录）+ 本地数据 sha256/交集复算 + 全部 Python 文件 `ast.parse` + `docs/architecture/check_links.py`。**未运行 pytest**（本机可用 Python 无 torch）；**未访问服务器 `/workspace`**，服务器数据存在性只能按仓库证据推断，见 §7。

---

## 0. 结论（直接回答）

> **二次确认：不通过。当前不允许进入正式 gate / full / 任何 RL 训练。**
> 设计方向本身仍有条件成立；不通过的是 **P0-F 执行/工件闭环** 与 **预注册-权威文档一致性**。

| 维度 | 评分 | 理由 |
|---|---|---|
| 合理性 | **3.5/5** | 方法矩阵、数据角色、统计规则主体自洽；扣分在 RQ↔PREREG 映射、业务主指标评测集/对照未定义。 |
| 完整性 | **2.0/5** | P0-F1~F4 均只“加了文件”，未形成可执行闭环；aggregate/ledger 接线经 CPU 复现确认断裂。 |
| 创新性 | **2.5/5** | DAPO-style 适配 + LOO-4 + no-gold risk–coverage 仍是工程/应用贡献，表述已收窄。 |
| 可行性 | **2.5/5** | 预算表可数学砍到 ≤98h，但 runner 实际范围（7 臂 E 评测、控制臂 2 seed、LOO pass@8）超出预算假设；BC 数据/评测子集未落盘。 |
| **综合** | **2.5/5** | **不通过（二次确认）**；允许继续做零 GPU 返修，不允许开实验。 |

三个必须分开看的问题：

1. **v2.3 设计文本（RQ1–4、全 B_band、GRPO+KL0、GRPO+DS control、BC 配置、砍序）方向正确**，这部分“有条件通过”；
2. **但 P0-F 的“执行链/工件链”没有闭合**：两条最关键的聚合接线（aggregate、equal-token ledger）用 runner 自己的输出布局实跑，分别产出**空结果**和**全 null 结果**（§5）；E/pass@8/LOO 主评测链仍缺数据/基线/统计；
3. **预注册与权威文档没有同步 v2.3**：RQ1 的对照是 DAPO vs GRPO/PPO，而 PREREG 的判定规则是“任一方法 vs SFT”；v2.3 仍未进入 `docs/design/current`/FROZEN；VERSIONS/tag/runs_index 未闭环。这会直接决定“什么结果算支持 RQ”，属会推翻结论的 P0。

---

## 1. 已核实成立 / P0-F 中确实关闭的部分

| # | 项 | 核验结果 |
|---|---|---|
| 1 | RQ1–RQ4 文本 | `EXPERIMENT_PLAN_V2_3_REVISION.md:8-17` 已列 RQ + 可 falsify 假设；**但映射到 PREREG 不成立，见 P0-4** |
| 2 | PPO/GRPO/DAPO full 全 B_band | `ppo_06b_full.yaml:4`、`grpo_06b_full.yaml:4`、`dapo_06b_full.yaml:3` 均为 `B_band.jsonl`；DPO 用 `dpo_pairs_06b.jsonl` + `D1`（`dpo_06b_full.yaml:4-6`）✅ |
| 3 | LOO 4 臂 | `dapo_06b_loo_no_{ds,clip_high,token_level,overlong}.yaml` 齐全，均 B_band、1 seed=42；`run_rl_loo.sh` 已补 GSM8K/MATH-500 pass@1 评测（`:22-29`）✅（pass@8 仍缺，见 P0-1） |
| 4 | GRPO+KL0 / GRPO+DS control 配置 | `grpo_06b_kl0.yaml:13` kl=0；`grpo_06b_ds_control.yaml:4/13/18-21` = B_band、KL=0.02、DS=true、overlong/token-level off ✅（“同 generated-token”未落地，见 P0-3） |
| 5 | full runner 纳入 BC/两控制臂 | `run_rl_full.sh:13` `METHODS="bc dpo ppo grpo grpo_kl0 grpo_ds_control dapo"`；case 分派 `:29-38`；BC 走 `train_sft.py`+`bc_06b_full.yaml` ✅（BC 数据/预检缺失，见 P0-5） |
| 6 | gate collector 接线 | `run_rl_gate.sh:183` 已调用 `collect_gate_artifacts.py`；可复制 4 个 gate 工件并追加 `results/runs/runs_index.json`（`:10,22-42`）✅（schema/覆盖范围仍不合 v2.3 §6，见 P1-6） |
| 7 | 数据 manifest | 本地 10/10 split 的 sha256 与 `RL_SPLIT_MANIFEST.json` **逐一复算一致**；K12∩E=0、K12∩E_business=0、E_business⊂E_gsm8k⊂E 复算成立；B_band_local 32 行 pass_rate 0.25–0.625 ∈[0.2,0.8] ✅ |
| 8 | K12/A6 边界 | `make_k12_calib.py` 断言 K12∩E=0；业务 ablation 只写 SFT/GRPO/DAPO 三臂，天然排除 A6 ✅（RQ3 措辞仍过宽，见 P1-8） |
| 9 | DAPO LOO 1 seed 边界 | v2.3 §3 `:48`、PREREG `:87` 均写“1 seed 诊断”；`run_rl_loo.sh:9` 固定 SEED=42 ✅ |
| 10 | 安全（仓库侧） | `_venv_check.py` 已从工作区删除且 `git log --all` 无记录；`.gitignore:40-46` 覆盖 `.env`/`*.secret`/`_venv_check.py`；`git grep` tracked 文件无明文口令 ✅（**密码轮换无法从仓库验证**，见 P0-7） |
| 11 | 代码/链接基线 | 57 个 py 文件 `ast.parse` 全通过；`check_links.py` = **PASS**（MUST 0 失败）；HEAD 与工作区 tracked 一致 ✅ |
| 12 | 预算可闭合（数学上） | v2.3 表上界 106h，按砍序 LOO 4→2（−5~7）→ LOO 评测 GSM8K-only（−2~4）→ abstention 300→200（−1~2）→ **上限 93–98h ≤100** ✅；但“砍后 total”未写死且 runner 范围扩大（P0-6） |

---

## 2. 剩余 P0（阻断 gate/full；逐条给“证据 文件:行 → 影响 → 期望”）

### P0-1（原 P0-F1）E / pass@8 / PPL / LOO 主评测链仍未闭合

证据：

- `run_rl_eval.sh:26` `BENCHES="E_gsm8k E_math500 E_gsmsymbolic E_livemathbench"`，但仓库 `data/processed` 只有 `E_gsm8k.jsonl`；`E_math500` 仅 `run_a100_eval.sh:12` 在 server 从 `E.jsonl` 派生（且不在 v2.3 执行链），`E_gsmsymbolic`/`E_livemathbench` **仓库内无任何脚本生成**；`data/manifests/RL_SPLIT_MANIFEST.json` 也没有这三项的 rows/sha 登记。`set -euo pipefail` 下 runner 会在缺失处直接失败（若 server 也无）。
- **SFT A2 基线不在评测 arms**：`run_rl_eval.sh:24` `METHODS` 只有 `bc dpo ppo grpo grpo_kl0 grpo_ds_control dapo`，没有 `sft/a2`；而 primary 判定是“方法 vs SFT”（PREREG `:94`）。SFT 旧结果来自 P5 `eval_vllm`（`run_p3p4p5.py:150-155`、`results/aggregated/FINAL_ALL_RESULTS.json`），与 v2.3 默认 HF `eval_bench` 后端不同，不能直接混作同协议基线。
- **primary “E 四 benchmark 题级平均”没有汇总脚本**：runner 只产出分 benchmark JSON；无 pooled/宏平均计算（全仓 grep `题级平均|pooled` 无命中）。`aggregate_v23.py` 也不做（见 P0-2）。
- **pass@8 默认被静默跳过**：`run_rl_eval.sh:12` `BACKEND=${EVAL_BACKEND:-hf}`，`:39` 只在 `BACKEND=vllm` 且 `VLLM_PY` 可执行时跑 pass@8；默认 hf 路径**既不报错也不告警**。
- **LOO pass@8 缺失**：v2.3 §6 `:119-124` 要求“pass@8 覆盖全部主方法 + BC + LOO”；`run_rl_loo.sh` 只有 pass@1，`run_rl_eval.sh` 的 RUNS 也不含 LOO。
- **E 只评一次无机制守卫**：无 `E_EVAL_DONE`/runs_index 检查；`run_rl_full.sh:58-62` 每次 full 结束都自动调 E 评测，full 重跑即触发 E 重评。
- PPL 只覆盖 7 个 full arms（`run_rl_eval.sh:48-50`），无 SFT A2 基线。

影响：gate 之后的 primary（pass@1）与 secondary（pass@8）、PPL 表无法按 v2.3 协议一次性产出；E 只评一次可被无意破坏。**P0-F1 未关闭。**

期望：① runner 前先派生并登记 `E_math500/E_gsmsymbolic/E_livemathbench`（生成脚本 + manifest rows/sha，或改用 `--source` 过滤并登记）；② `METHODS` 加 `sft`（A2，同后端同协议；或全链固定 vLLM 并说明）；③ 增 `pooled_pass1`/四 benchmark 汇总（明确“1000 题 pooled”还是“4 benchmark 宏平均”）；④ pass@8 改为默认执行或缺失即 fail-fast，并加 LOO pass@8；⑤ 加 E-once marker 并在重跑时拒绝。

### P0-2（原 P0-F2）聚合/统计链断裂（CPU 已复现）；coverage Δ/CI/MDE 未落地

证据（复现见 §5）：

- `run_rl_eval.sh:53` 以 `aggregate_v23.py --runs "$LOG"` 汇总，但 eval 输出是**平铺**的（`:33` `$LOG/${method}_s${seed}_${b}.json`）；`aggregate_v23.py:26-28` 只遍历 `runs/*_s*` **目录**（`is_dir()` 过滤掉文件）→ 实测输出 `{"pass@1":{},"pass@8":{},"coverage":{}}`。
- `aggregate_v23.py:44-51` 的 coverage 只从 run 目录内 `*_k12.json` 找，但 abstention 结果在 `run_rl_abstention.sh:22-27` 写到 `$OUT/${method}_k12.json`（另一目录且无 seed 目录）→ 永远汇总不到。
- `aggregate_stats.py:15-20` 只接受含 `preds` 的 eval JSON；`eval_vllm.py:76-78` 的 pass@8 输出键是 `results`，无 `preds` → pass@8 不能做配对 CI；`:35-61` 也只算两个文件之间的 pass@1，无多 seed 聚合。
- **coverage 的 Δ/paired CI/MDE 不存在**：`eval_risk_coverage.py:174,215` 的 `--mde 0.02` 只存不用；`:47-56` 的 per-arm CI 是 **500 次**非配对 bootstrap，`bootstrap_coverage_ci`（`:143-147`）也是单臂；PREREG `:53` 要求题级 paired 10,000 次、业务 MDE 2.0pp。
- **业务主指标评测集与 PREREG 不一致**：PREREG `:31` 写“在 **E-GSM8K** 上…coverage”，`run_rl_abstention.sh:24-26` 实际用 `E_business.jsonl`（500 题子集，`E_business⊂E_gsm8k` 已复算）；v2.3 §2 `:26` 又写“E_business：固定 500 题”。500 vs 1319 的 coverage/CI 不同，属主指标定义冲突。

影响：v2.3 §6 要求“aggregate 支持 pass@1/pass@8/coverage/多 seed CI”未实现；业务 primary（coverage Δ≥2pp 且 CI 不含 0）**无法按预注册计算**。**P0-F2 未关闭。**

期望：① 统一 eval 输出目录约定（例如 `$LOG/<method>_s<seed>/`）并修 `aggregate_v23` 或改 runner 传参；② 新增 coverage 配对 bootstrap（10,000 次、逐题配对、Δ+CI+MDE=0.02）与多 seed（mean/seed range）汇总；③ pass@8 聚合改为从 `results[].ids/oks` 复算 paired CI；④ 明确业务评测集为 `E_business 500`（改 PREREG）或改 runner 用 `E_gsm8k 1319`（二选一，gate 前冻结）；⑤ eval_risk_coverage 的 `--mde` 真正参与判定。

### P0-3（原 P0-F2/P0-F4）equal-token 账本断裂（CPU 已复现）；DS control“同 generated-token”未实现；主口径不可执行

证据：

- `run_rl_full.sh:55-57` 调 `equal_token_ledger.py --runs "$OUT"`（full 目录 `$OUT/<method>_06b_full_s<seed>/`），但 `equal_token_ledger.py:14` 的 `METHODS` 硬编码 gate 目录名（`dpo_06b_gate` 等）→ 实测对 full 布局输出 **4 个 gate key 全 null**；且 `:40-43` 只在传 `--tokenizer` 时统计 DPO/BC 离线 token，runner 未传。
- 账本漏掉 `sft/bc/grpo_kl0/grpo_ds_control` 与 LOO；`offline_generation` 只把 chosen/rejected 文本 token 相加（`:63-72`），而 DPO/BC 的真实离线成本是 A2 对 B 每 prompt 采样 **k=8**（`sample_pairs.py:58,85-87`、`run_p3p4p5.py:91-99`）——口径显著偏小。
- **DS control 没有 token 目标**：`grpo_06b_ds_control.yaml:4-21` 无 token budget/停止条件；runner 也不读 token 目标；v2.3 §3 `:39` 声明“同 generated-token”，auditor2 P0-3 要求的“runner 显式设置/记录 target”未实现。
- **PPO G=4 vs GRPO/DAPO G=8 在相同 `max_steps: 250` 下生成 token 相差约 2×**（`ppo_06b_full.yaml:7-8` vs `grpo_06b_full.yaml:7-8`、`dapo_06b_full.yaml:6-7`）。“主口径 equal generated-token”（v2.2 `:71-72`）没有任何按 token 对齐步数/截断 checkpoint/逐 token 评估的机制，账本即使修好也只能事后记账，不能支撑“equal-token 主口径”的方法比较。

影响：RQ1（DAPO vs GRPO/PPO）的“同数据/同 token 口径”在 full 阶段不可执行，DAPO/PPO 差异会混入算力。**P0-F2 未关闭，且属会推翻结论的 P0。**

期望：① ledger 改为按实际 run 目录名/`runs_index` 枚举（含 sft/BC/两控制/LOO），传 tokenizer、离线 k=8 采样成本、DAPO dropped/kept 分列；② DS control 增显式 `generated_tokens_target`（与 DAPO full 对齐）并在 train_log 记录 actual target 差；③ 定义 equal-token 协议：按 G 换算 `max_steps`（PPO≈2×GRPO），或保存 token 里程碑 checkpoint 并在匹配 token 数处评测；报告必须给 |Δtokens| 阈值。

### P0-4（原 P0-F3）预注册 ↔ RQ 映射不一致；v2.3 未进入权威/FROZEN；版本/索引未闭环

证据：

- **RQ1 对照 vs PREREG 判定冲突**：v2.3 `:12-15` RQ1 = “DAPO 相对 **GRPO/PPO** 的 pass@1 提升 ≥MDE”；PREREG `:94` 技术主结论 = “**某一方法 vs SFT** 的 pass@1 差值 ≥MDE 且 CI 不含 0 才写‘优于’”。v2.3 `:17` 声称“每个 RQ 只对应预注册 primary/secondary”，但 PREREG 全文没有 DAPO-vs-GRPO/PPO 的预注册对照。若 DAPO>SFT 但 DAPO≈GRPO，按 PREREG 可写“优于 SFT”，按 RQ1 却不支持“DAPO 优于 GRPO/PPO”——主结论口径冲突。
- **业务 primary 对照/评测集同样未定义**：PREREG `:95` “业务主结论：K12 coverage…差值 ≥2pp 且 CI 不含 0”，未写“vs 谁”；v2.3 RQ3 `:14` 写“优于 SFT/**其他方法**”，但 abstention 只有 SFT/GRPO/DAPO 三臂（`run_rl_abstention.sh:13-17`），BC/DPO/PPO 没有 abstention 数据，不能写“其他方法”。
- **权威链未同步**：`docs/design/FROZEN.md:36` 明确“RL 阶段以 v2.2 为准…v2.2 为唯一权威”，`:42-46` 禁止无审计通过把方案变更写入 current；v2.3 只是 `reports/` 下的 addendum，未晋升 `docs/design/current/`，FROZEN 未记录。当前 v2.2 §12（`:201-206`）仍写“团队评审仍有 P0、gate 未开跑”，与 v2.3 并存但无优先级声明。
- **版本未闭环**：tag `rl-v22-gate=89dbd88` 落后 HEAD 两个提交；`VERSIONS_MANIFEST.json:34-36` `git.commit/tag=null` 且“待 v2.3 commit/tag 后填”，但 commit `12dba2c` 已存在、tag 未打；`base_model.revision/sha256`（`:8-9`）、tokenizer sha（`:13`）、adapter sha（`:18`）、pairs sha（`:24`）全 null；`sft_commit="2b05593"`（`:20`）实为 RL 修复提交而非 A2 SFT 训练提交，provenance 存疑。
- **gate 工件/索引**：`collect_gate_artifacts.py:35` run_id 为 `gate_<ts>`，不符合 v2.3 §6 `:107` 的 `<method>_<stage>_s<seed>_<git7>_<timestamp>`；`:10` 只拷 4 个文件，不拷 `B_band_manifest.json`；full/LOO/abstention 结果不进 `runs_index`。`run_rl_gate.sh:49-68` 的 `versions.json` 缺 base revision/tokenizer sha/SFT commit/tag。
- 工作区非 clean（2 个 untracked），不满足“gate 用 tag 版本/clean commit”的前置（此前架构评审 P0/P1 亦要求）。

影响：即便修好执行链，也无法按唯一权威+预注册判定“什么结果算支持 RQ1/业务主结论”。**P0-F3 未关闭，属会推翻结论的 P0。**

期望（零 GPU，全部文档/脚本小改）：① 在 PREREG 增补“primary contrasts”（至少 DAPO vs GRPO、DAPO vs PPO、DAPO vs SFT）与业务对照（vs SFT A2）及评测集（E_business 500 或 E_gsm8k 1319 二选一），或明确 RQ1/RQ3 为 secondary/exploratory；② 按 FROZEN §4 新建 `docs/design/current/项目2.0_v2.3_*`（或 FROZEN 明确 v2.3 addendum 为唯一执行依据）并更新 FROZEN/INDEX；③ 打 v2.3 tag、填 VERSIONS 全字段（SFT commit 核实）、clean tree；④ collector run_id 按 schema、补 B_band_manifest 与 full/LOO/abstention 索引。

### P0-5（原 P0-F4）full 执行编排缺数据预检 / 顺序守卫

证据：

- **BC 数据无供给**：`bc_06b_full.yaml:3` 指 `/workspace/project2-posttrain/data/processed/bc_06b.jsonl`；但仓库无此文件、`data/manifests/*` 未登记，P5 生成脚本写的是旧根 `/workspace/data/processed/bc_06b.jsonl`（`run_p3p4p5.py:18,102`）；`run_rl_full.sh` 无 build/copy/preflight（对比 `run_rl_gate.sh:20-23` 对 DPO pairs 有兼容 copy，BC 没有）。DPO pairs 也只由 gate 的兼容 copy 落到新根，full 自身不校验。
- **执行顺序未机器化**：`run_rl_full.sh:19` 只校验 `ALL_SEEDS3_DONE`，**不校验 `gate_decision.json == PASS`**；`run_rl_loo.sh`、`run_rl_abstention.sh`、`run_rl_eval.sh` 同样无 gate PASS 守卫。v2.2 `:117`/PREREG `:98` “gate 失败不进入 full”无代码强制。
- **DPO full 评测取 final 而非 best_path**：`train_dpo.py:215` 存 `best/`、`:228` 又将 final 覆盖到根目录；`run_rl_eval.sh:30` 用 `$RUNS/dpo_06b_full_s<seed>`（根）→ DPO 的 D1 早停选型在 full 中没有被使用（gate 用了 `dpo_06b_gate/best`，`run_rl_gate.sh:133-134`）。若 full 不选型，应在协议中写明“full 一律 final checkpoint”，不要保留“D1 选型/早停”的默认解读。

影响：BC 臂可能直接 FileNotFoundError；full/LOO/abstention 可在 gate FAIL 后被误启动；DPO 与选型协议不一致。**P0-F4 未关闭。**

期望：① full/LOO/abstention/eval 增加 `reports/gate/gate_decision.json` 必须为 `PASS` 的门禁；② `run_rl_full.sh` 增 BC 数据 preflight（缺失则 `build_bc_data.py --pairs … --out …` 生成并登记 sha）与 pairs 兼容 copy；③ 明确并落地 DPO 选型策略（eval 用 `best/` 或协议写“final”）。

### P0-6（原 P0-F4）预算 cap 未验证/口径扩大

证据：

- **v2.2 权威表算错**：`docs/design/current/项目2.0_v2.2…:143-156` 各项上界 6+36+20+8+14+6+4+4 = **98**，表却写“小计 73–94 / 10% buffer 80–103”（`:155-156`）；按 98 应为 80–108。v2.2 `:160` 的“103→砍后 98”论证建立在错误基数上。
- v2.3 §5 `:74-93` 修正为 77–106，但**未写“砍后 total”具体数**（只写“砍后必须记录 total≤100”）；数学上按砍序可到 93–98。
- **runner 实际范围超出预算假设**：`run_rl_eval.sh:24` 评测 7 个 arms（含 2 个控制臂）而 v2.2 预算“E 15–20h / pass@8 5–8h”按 5 主方法计；`run_rl_full.sh:12` `SEEDS="42 43"` 对所有 METHODS 生效，即 GRPO+KL0/DS control 也跑 2 seed（auditor2 §6 与 v2.3 预算按 1–2/1 seed 估算）；LOO pass@8 若补齐还要加时。

影响：Tier-1 hard cap 100h 的合规性未被证明；砍序后是否 ≤100 取决于对实际范围的假设。**P0-F4 的“预算 cut 后 ≤100”未关闭。**

期望：① 在 v2.3（或晋升后的 current）写死“cut 后 total = ≤98h”的逐项表并随实测 step time 更新；② runner 支持 per-method seeds（控制臂固定 1 seed 或预算加倍）；③ 明确控制臂是否全量 E 评测（否则从 eval 循环剔除）；④ 修正 v2.2 预算算术（在晋升 v2.3 时一并解决）。

### P0-7（条件 P0，安全）服务器密码轮换需 Lead 书面确认

- 仓库侧：`_venv_check.py` 已删、从未入库、`.gitignore` 已覆盖、tracked 无明文凭据（已核）；**但 v2.3 §7 `:129` 要求“必须轮换服务器密码”，仓库无法验证**。若未轮换，gate/full 访问服务器的前提不成立。期望：Lead 书面确认轮换完成（不写具体凭据），否则 gate/full 不放行。

---

## 3. P1（不单独阻断 gate，但 full 前/报告前必须；按文件:行）

1. **DAPO gate 机制证据不足**：v2.2 `:114-116` 要求 gate 验证“DS 实际填 batch / token-level 非 sample-level / overlong 带 EOS 也生效”；`check_gate.py:86-89` 只读 `batch_filled_rate` 与配置回显字段（`dapo_token_level/overlong_shaping`），不校验行为证据；且 `batch_prompts: 1`（`dapo_06b_gate.yaml:5`）使“填满 batch”退化为单 group。期望：gate 增 `overlong_eos_penalized>0`、token-level 权重实际生效、attempts/kept/dropped 证据断言；或明确 gate 只用 `DAPO_FULL_SMOKE`+单测、gate 不宣称验证机制。
2. **DS 过滤使用 shaped reward**：`train_grpo.py:162` 的 `valid = 0 < sum(group_rewards) < G` 用的是 overlong shaping 后的 reward；全对但超长的 group 可能被判“有效”，使 DS 与 overlong 在 LOO 中互相耦合。期望：在报告/实现边界中写明，或 DS 有效性改用原始 0/1 正确数判定并在 LOO 解释中说明。
3. **`dapo_06b_loo_*` 与 gate 的 B_band 复用**：LOO 直接复用 gate 生成的 B_band（`run_rl_loo.sh:16-17` 只改 seed/save_dir），OK；但 LOO 1 seed 的归因 CI 未接入（`aggregate_stats` 未对 LOO vs DAPO full 跑），与 PREREG `:96` 的“Δ≥MDE 且 CI 不含 0 才写贡献”不闭环。
4. **DAPO+KL=0.02 稳定性对照缺失**：v2.2 `:63` 明确“另做 DAPO+KL=0.02 稳定性对照”，v2.3 矩阵/配置均无；要么补 `dapo_06b_full_kl002.yaml`（1 seed），要么在晋升时删除该要求。
5. **旧 P3/P4 配置仍用 B.jsonl**：`configs/server/p3/grpo_06b.yaml`、`ppo_06b.yaml`、`configs/server/p4/grpo_17b.yaml` 的 data 仍是 `B.jsonl`，与 rl_fix 全 B_band 并存；误用会重演“prompt 分布混杂”。期望：标注 deprecated 或改 B_band。
6. **collector/版本细节**：`collect_gate_artifacts.py:35` run_id 不合 schema；`:10` 不拷 `B_band_manifest.json`；`run_rl_gate.sh:49-68` 缺 tokenizer sha/base revision/SFT commit；`VERSIONS_MANIFEST.json:20` `sft_commit` 需核实为 A2 SFT 的实际提交/tag。
7. **gate FAIL 不留工件**：`run_rl_gate.sh:182-183` 先 `check_gate`（失败 `fail` 退出）再 collector → gate FAIL 时 `reports/gate/` 不会留下 `gate_decision.json` 证据。期望：collect 放在 check 之前或 fail 分支也 collect。
8. **abstention 边界**：`run_rl_abstention.sh` 仅 full s42（`:15-16`），无 2 seed/seed 聚合，也无 delta/CI；RQ3 若保留“优于其他方法”需补 BC/DPO/PPO abstention 或收窄为“vs SFT”。与 P0-4 联动。
9. **D2 空置**：D2 只在 `run_rl_gate.sh:36` preflight 出现（且注释误写“abstention 校准”，实际 K12 才是），没有任何训练/评测/对照使用；v2.2 写“D2 通用对照”。期望：写明“D2 仅保留不参与决策”或补一个 dev 对照。
10. **E/评测工件索引**：`results/runs/runs_index.json` 目前不存在（gate 后才创建）；full/LOO/abstention/eval 均不入 index；E 评测结果无 run_id/version 关联。
11. **文档索引/状态**：`reports/INDEX.md:3` 仍 2026-11-30 口径；v2.2 §11 `:191` 写 `data/manifests/splits_manifest_v2.json`，实际是 `RL_SPLIT_MANIFEST.json`；`reports/INDEX`/`reviews/INDEX` 未登记 12-02/12-03 新报告；`reports/EXPERIMENT_PLAN_FINAL_20261202.md:3` 仍“方案定稿草案”，与 current v2.2 状态矛盾。
12. **manifest 服务器哈希未解释**：`RL_SPLIT_MANIFEST.json` 的 `server_block` 中 D1/D2/K12/E_gsm8k/E_business sha 与本地 sha 全部不同；若为序列化差异应在 manifest 注明“canonical vs server 序列化”，并把 gate 实际使用文件的 sha 写入 gate 版本工件。
13. **评测 worker 规范**：`eval_risk_coverage.py:47-56` 500 次 bootstrap（PREREG 要求 10,000 次配对）；`aggregate_v23.py:1-5` 自述“不做统计推断”，与 v2.3 §6 的 aggregate 要求不符（已在 P0-2）。
14. **two verifier 边界**：训练 reward 用 `reward_verifier`（stdlib），评测用 `eval_verifier`（math_verify）；所有方法一致故可比，但报告需给“reward 与评测一致率”或注明边界（`reports/P0_verifier.md:156` 有 61/61 标准 case 记录）。

---

## 4. 用户指定清单逐项核对（结论表）

| 检查项 | 结论 | 依据 |
|---|---|---|
| E/pass@8/PPL/LOO 评测链 | ❌ 未闭合 | P0-1（子集数据缺、SFT 基线缺、pass@8 默认跳过、LOO pass@8 缺、primary 汇总缺、E-once 无守卫） |
| equal-token/aggregate 接入 | ❌ 未闭合（CPU 复现断链） | P0-2/P0-3、§5 |
| 版本/authority 文档 | ❌ 未闭合 | P0-4（FROZEN 仍 v2.2 唯一权威、PREREG 未同步、VERSIONS null、tag 未打、run_id 不合 schema） |
| full BC+控制臂 | ⚠️ 配置/runner ✅，数据/预检 ❌ | P0-5（`bc_06b.jsonl` 无供给/manifest；pairs 依赖 gate copy） |
| 预算 cut 后 ≤100 | ⚠️ 数学可≤98，但未写死且 runner 范围扩大 | P0-6、v2.2:155 算术错误 |
| gate collector / runs_index | ⚠️ 已接线，schema/覆盖不足 | P1-6、P1-10 |
| 安全凭据 | ⚠️ 仓库侧 ✅；密码轮换未确认 | P0-7 |
| RQ 与 primary 映射 | ❌ 不一致 | P0-4（RQ1 DAPO vs GRPO/PPO vs PREREG method vs SFT；业务对照/评测集未定义） |
| PPO/GRPO/DAPO 全 B_band | ✅ | 配置行已核（§1-2） |
| GRPO+KL0 | ✅ | `grpo_06b_kl0.yaml:13` |
| GRPO+DS control | ⚠️ 配置 ✅ / 同 generated-token ❌ | P0-3 |
| abstention 三臂 | ✅ SFT/GRPO/DAPO 三臂；⚠️ 单 seed、RQ3 措辞“其他方法” | `run_rl_abstention.sh:13-17`、P0-4/P1-8 |
| E 只评一次 | ⚠️ 文档写明，无机制守卫 | P0-1 |
| 2 seed / CI / MDE | ⚠️ pass@1 配对 CI 有（aggregate_stats）；coverage/pass@8/多 seed 缺 | P0-2 |
| DAPO LOO 1 seed 边界 | ✅ 文档已写清；⚠️ LOO CI 未接 | §1-9、P1-3 |
| K12/A6 边界 | ✅ 设计+数据断言成立（K12∩E=0 已复算；业务臂排除 A6） | §1-8 |

---

## 5. CPU 复现证据（不改项目文件、不跑 GPU）

在本机 `%TEMP%` 新建临时目录（不写工作区），按 runner 的**真实输出布局**造样例并运行仓库脚本：

1) aggregate 断链（对应 `run_rl_eval.sh:53` + `aggregate_v23.py:26-28`）

```text
布局：%TEMP%/eval_flat/{bc_s42_E_gsm8k.json, bc_s42_E_math500_pass8.json, ...}   # 与 run_rl_eval.sh:33 同构（平铺）
命令：python scripts/aggregate_v23.py --runs %TEMP%/eval_flat --out %TEMP%/agg.json
实际：{"pass@1": {}, "pass@8": {}, "coverage": {}}     # rc=0，静默空结果
原因：aggregate_v23.py:26 只 glob 目录，:27 跳过文件
```

2) equal-token 断链（对应 `run_rl_full.sh:55-57` + `equal_token_ledger.py:14`）

```text
布局：%TEMP%/rl_full/{bc,dpo,ppo,grpo,grpo_kl0,grpo_ds_control,dapo}_06b_full_s42/train_record.json   # 与 run_rl_full.sh:39 同构
命令：python scripts/equal_token_ledger.py --runs %TEMP%/rl_full --out %TEMP%/ledger.json
实际：runs 只有 dpo_06b_gate/grpo_06b_gate/ppo_06b_gate/dapo_06b_gate 四个 key，全 null（"missing token accounting"）；
      offline_generation 为空（未传 --tokenizer）
```

其他只读核验：`RL_SPLIT_MANIFEST.json` 本地 10/10 sha256 复算一致；K12∩E=0、K12∩E_business=0、E_business⊂E_gsm8k⊂E；57 个 py `ast.parse` 全过；`check_links.py` PASS。快照 hash（`sha256[:16]`）：v2.2 current `f9ca306d1d8caa9e`、FROZEN `595ebb947c936186`、V2.3 `c75d1f18e9dff849`、PREREG `175a8a7308b27008`、VERSIONS `07de96a6be7c8a14`、`run_rl_gate.sh ed871d5a0f0a4380`、`run_rl_full.sh 4a2474da078feb09`、`run_rl_eval.sh 9dc704278e7abc3d`、`run_rl_loo.sh 871a8a395aabf56d`、`run_rl_abstention.sh 42e862ff8b5f9022`、`equal_token_ledger.py 24b1ef79a39c2788`、`aggregate_v23.py 5573bc2fb7d22ed8`、`aggregate_stats.py 80c6752bf6d89c49`、`collect_gate_artifacts.py 1062c46c2717772a`、`check_gate.py 0a02bf34dc6c9246`。

---

## 6. 最小修复与重审顺序（零 GPU 可完成，全部完成后再做二次确认）

1. **权威/预注册**：v2.3 晋升 `docs/design/current/`（或 FROZEN 明确 addendum 为唯一依据）→ PREREG 增补 RQ↔primary contrasts、业务对照（vs SFT A2）、业务评测集（E_business 500 或 E_gsm8k 1319 二选一）→ 更新 FROZEN/INDEX。
2. **版本/安全**：clean commit + `v2.3` tag；VERSIONS_MANIFEST 填 git/base revision/tokenizer sha/adapter sha/pairs sha/SFT config+commit/tag；collector run_id schema + B_band_manifest + full/LOO/abstention 索引；Lead 书面确认服务器密码已轮换。
3. **评测链**：派生+登记 E 四 benchmark 子集；eval arms 加 SFT A2 基线（同后端）；pooled primary 汇总；pass@8 默认强制（或 fail-fast）；LOO pass@8；E-once marker。
4. **统计链**：修 aggregate 布局；coverage 配对 10,000 bootstrap + Δ/CI/MDE；pass@8 配对 CI；多 seed mean/seed range。
5. **equal-token/公平性**：修 ledger（run 目录枚举、tokenizer、离线 k=8、DAPO dropped/kept、控制臂/LOO）；DS control token 目标；PPO/GRPO step 换算或 token 里程碑评估协议。
6. **full 预检**：BC 数据 build/copy + manifest sha；pairs/BC preflight；gate_decision==PASS 门禁；DPO checkpoint 策略写明。
7. **预算**：写死 cut 后 total（≤98h）并重算 runner 实际范围（7 臂 eval、控制臂 seed）。
8. 完成后由 auditor3 重新做二次确认（本报告为**第一版不通过**）；auditor/auditor2/architect 三方一致 + 二次确认通过前，维持零实验。

---

## 7. 限制与不可验证项

1. 本报告为**只读快照评审**（快照 hash 见 §5）；若期间他人在同一工作区继续修改，结论以快照为准，需重跑本清单。
2. **未运行 pytest**：本机可用 Python（3.13 运行时）无 torch；`tests/test_dapo.py` 等无法执行，故 DAPO token-level/overlong 的实现正确性只按代码与 smoke 报告判断，未独立跑测试。
3. **服务器状态不可验证**：`/workspace` 下 E 子集文件、`bc_06b.jsonl`、`dpo_pairs_06b.jsonl` 是否存在只能按仓库脚本/配置推断；P0-1/P0-5 中的“缺失”至少有一项在服务器上可通过手工放置规避，但必须有 manifest/hash 与 preflight 证据，否则不能算关闭。
4. 未启动 gate/full/任何训练，未访问 GPU；`reports/gate/`、`results/runs/` 目前不存在属预期（gate 后生成）。
5. 本报告不修改任何项目代码/配置/数据，仅新增本文件；如需返修请由实现方执行并提交，再由二次确认复核。
