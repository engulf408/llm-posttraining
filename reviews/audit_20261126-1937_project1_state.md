# 审计报告：项目 1 现状 + A4 AdaLoRA 修复正确性（2026-11-26 19:37）

- 审计人：审核智能体（auditor，独立核对，未运行任何 GPU 训练/评测）
- 审计对象：`projects/sft-peft-lab/` 全部代码、`results/`、`reports/`、项目 README、顶层 README、`docs/`、`TEAM.md`
- 审计时状态：12 份 `eval_*.json`、10 条 `metrics.jsonl`、10 份 `ppl_*.json` 已产出；A4 全量重跑
  于 19:35 重新启动（PID 201176，读进程表确认），本次审计尚无新 A4 结果
- 方法：纯 CPU 独立重算（脚本与输出留在 `reviews/_recompute.py`、`reviews/_recompute_out.txt`、
  `reviews/_recompute2.py`、`reviews/_recompute2_out.txt`）；对照 peft 0.12.0 安装源码；抽查 README 代码块
- **重要背景**：审计开始（19:30）时发现 A4 修复不完整（只修了 `tfinal`，未调用
  `update_and_allocate`），已第一时间报告 Lead；Lead 确认后 kill 旧重跑并修复（19:33–19:35），
  本报告按**修复后的代码状态**审计，A4 全量结果留待第二次审计

---

## 0. 结论

**有条件通过**：全部评测数字与原始逐条预测**完全对账一致**、数据/污染/参数量口径可独立复现，
A4 失效的两个根因（peft `tfinal` 语义 + **训练循环从未调用 `update_and_allocate`**）已由 Lead 修复且
代码级确认正确；但 A4 新结果尚未产出，A4 相关结论、ppl 口径、统计口径与 5 处文档仍不一致，
需在 A4 重跑完成后二次审计确认后才可定稿。

---

## 1. 发现（按严重级别）

### 严重（1 条，已修复待验证）

**S1｜A4 AdaLoRA 旧结果无效的真实根因不止 `tfinal`：peft 0.12.0 的 AdaLoRA 不会自动剪枝，
训练循环必须手动调用 `update_and_allocate`，而原代码从未调用。**
- 现象：旧 A4 结果 47.76% 与今天 19:30 启动的那次"修复后重跑"都不可能产生真正的 AdaLoRA
  （rank 32→16）。即使 `tfinal` 语义改对，只要没人调用调度器，rank 永远不会被裁剪。
- 证据：
  - peft `...\Lib\site-packages\peft\tuners\adalora\model.py:313` 只是定义 `update_and_allocate`；
    `:326-332` docstring 明确要求训练循环调用 `model.base_model.update_and_allocate(i_step)`；
    `AdaLoraModel.forward`（同文件 `:236-264`）只叠加正交正则，**没有任何调度/剪枝调用**；
    整个 peft 包内 grep `update_and_allocate` 仅 5 处命中（定义与 docstring），无自动调用点；
    transformers 4.51.3 也无 AdaLoRA 集成。
  - 审计时项目内 grep `update_and_allocate` **0 命中**，`src/train_sft.py` 418 行无此调用。
  - 旧 A4 记录 `results/metrics.jsonl:7` 的 `trainable_params=20191360`，可由
    `32×630784 + 32×196` 精确复算（见 §2.E），佐证旧跑从未裁剪、始终是 rank=32 的 LoRA + orth_reg。
- 现状（已修复）：`src/train_sft.py:352-356` 在 `opt.step()/sched.step()` 之后、`opt.zero_grad()` 之前
  调用 `model.base_model.update_and_allocate(step)`；`step` 在调用后自增（0-based 起点），与 peft
  docstring 示例的 `i_step` 用法一致；`:385-401` 新增最终平均 rank 校验与告警，metrics 增记录字段。
  冒烟数据算术自洽：init_bgt=32×196=6272、target=16×196=3136、kept-rank 6272→3136、avg rank 16.0。
- 建议：第二次审计必须验证**全量**新 A4 的 `final_avg_rank≈16.0`、`final_kept_rank_sum≈3136`、
  `total_steps=454`，并用 `eval_a4_adalora.preds.jsonl` 独立重算；同时把旧 A4 记录/结果文件
  归档为 invalid（见 M6）。

### 中（6 条）

**M1｜ppl 指标由两个不同版本的 `eval_ppl.py` 生成，A4 的 ppl 与其他 9 个不可直接横比；
`main_table`/README 里"AdaLoRA 遗忘最少（+0.5%）"的结论不成立。**
- 证据：`results/ppl_a4_adalora.json` 的 `tokens=951770`，其余 9 个 `ppl_*.json` 全部为 `953871`。
  用本地 tokenizer 复算（`reviews/_recompute2_out.txt`）：`general_holdout.jsonl` 2000 段切出
  **2101 个 chunk**，`sum(len(chunk))=953871`、`sum(len(chunk)-1)=951770`、差值恰为 2101——
  说明旧版把每个 chunk 的首 token 计入分母（首 token 无法被预测），A4 是用新版手动 CE 跑的
  （`reports/report_v2.md:96` 也承认 A4 ppl 改过脚本）。旧口径 ppl（若分子为同一 NLL sum）相对新版
  低估约 **0.66%**，恰与 A4 声称的 +0.5% 优势同量级。
- 影响：`results/main_table.md:28`（"AdaLoRA +0.5% < MLP-only +0.9%…印证改动越小漂移越小"）、
  `projects/sft-peft-lab/README.md:263`（"AdaLoRA +0.5% 最少"）均把旧无效模型、且跨版本的 ppl
  当作有效结论；`README.md:792` 写"0.2% 不影响排序"低估了 ppl 的量级差（0.22% 是 token 数差，
  ppl 偏差被指数放大成约 0.66%）。
- 建议：用当前版本 `eval_ppl.py` **重跑全部 10 个 ppl**（每个约 100 秒，共约 18 分钟），
  A4 重训后一并刷新；删除/暂缓"遗忘排序"结论直到口径统一。

**M2｜`main_table.md` 内部矛盾与事实错误：A6 的"遗忘最少"写错；A4 仍被当作有效负结果；
A4 行备注只写一个 bug。**
- 证据：
  - `main_table.md:14` A6 备注写"**遗忘最少**，推理最快"，但同表 A6 ppl=20.252(+1.4%)，
    B3 MLP-only=20.160(+0.9%) 更低；`report_v2.md:16/76` 也写 MLP-only 最少 → 自相矛盾。
  - `main_table.md:25` 结论 3 仍写"**AdaLoRA 显著更差**：47.76%（低 5.3 点）——负结果"，
    与同文件 `:3` 的"前两版结果无效"矛盾（无效结果不能产生有效结论，且"显著"无检验）。
  - `main_table.md:12` A4 行备注只写"peft `tfinal` 语义 bug"，漏掉真正的 `update_and_allocate`
    根因（`:3` 已写全）。
  - `main_table.md:24` "均在 1.4σ 内"：A6 相对 A1-seed42 实际为 1.14 点 = **1.41σ**（σ=0.804），
    属四舍五入擦边；建议改为"≤1.5σ"或统一用 A1 均值（见 M3）。
- 建议：A4 重跑后重写结论 2/3/6；A6 备注改为"推理最快；遗忘 +1.4%（B3 更少）"；
  统一 A4 行的失效原因表述。

**M3｜统计口径不足以支撑"无显著差异"：只有 A1 两个 seed（σ 仅 1 个自由度），无检验；
且全文混用了两个 baseline 计算 Δ。**
- 证据：
  - A1 两 seed：53.68%/52.54%，均值 53.11%，样本标准差 **0.804**（ddof=1），极差 1.14 点；
    A2/A3/A6 均只有 1 个 seed（`report_v2.md:107` 自认）。1319 题在 p≈0.5 时标准误 ≈1.38 点
    （`docs/评测指标与评测任务构建.md:262` 也这么写），意味着 ≤1.4 点的差异本来就测不出来。
  - `report_v2.md:12/126`、`README.md:5` 的简历/摘要措辞"**无显著差异**"无统计检验支撑；
    `docs/评测指标与评测任务构建.md:103` 自己要求"关键配置跑 ≥3 seeds，报 mean±std"。
  - Δ 的 baseline 混用：QLoRA 写 −2.8（=53.11−50.34，用 A1 均值），而 B1/B2/B3 写
    −4.3/−2.7/−0.9（=53.68−x，用 A1-seed42）；若统一用均值应为 −3.8/−2.2/−0.3。
    `report_v2.md:56` "与 A1 均值差均 ≤1.1 点" 与均值口径不符（实际 ≤0.57，1.1 是相对 seed42）。
- 建议：统一以 A1 均值 53.11 为 baseline，全文 Δ 脚本化重算；简历/摘要改为
  "未观察到显著差异（n=2，1319 题 SE≈1.4 点）"；A1/A2/A3/A6 各补 2 个 seed 后报 mean±std
  或配对 bootstrap CI 再下结论。

**M4｜`results/summary.md` 自动生成物与当前仓库不一致、不可复现；A6 的 adapter 列显示为 "base"。**
- 证据：`summary.md` 有 2 条 smoke 行（`:23-24`），但 `results/` 中已无任何 smoke 结果文件
  （README §7 说已删）；训练表 11 行（`:7-8` 同一 run_id 出现两条：smoke 3.09GB/0.4min 与全量
  5.82GB/15.2min），而当前 `metrics.jsonl` 按 save_dir 去重只有 10 条；A6 在评测/ppl 表
  adapter 列显示 "base"（`:33`、`:47`；代码 `src/summarize_results.py:99/108` 用
  `adapter or 'base'`，全参模型的正确标识在 `model` 字段）。报告 `report_v2.md:5` 把
  summary.md 列为明细来源，读者会看到不一致数字。
- 建议：重跑 `summarize_results.py` 覆盖旧文件；把 adapter 显示逻辑改为 `adapter or model`；
  把"重跑 summarize"纳入每轮实验 checklist。

**M5｜实验设计承诺的"按方法调 lr"公平性协议未执行，方法间比较（尤其 AdaLoRA/DoRA/QLoRA）
公平性存疑。**
- 证据：`docs/项目1_PEFT_SFT消融_实验手册.md:144/149-152` 要求"每种方法在 500 条上跑
  lr∈{5e-5,1e-4,2e-4}，用最优 lr 跑全量"；实际所有 config 单一 lr=1e-4
  （`configs/a1..a5`；全参 2e-5）、dev 200 从未被评测使用（results 无 dev 记录）；
  `report_v2.md:108` 仅以"未做 per-method lr sweep"轻描淡写。A4 修复后若仍用 1e-4，
  "AdaLoRA 效果差"可能只是 lr 不合适（AdaLoRA 原论文常用更大量级），会被面试官追问。
- 建议：修完 A4 后至少对 AdaLoRA / DoRA / QLoRA 各做 2–3 个 lr × 500 样本的小 sweep
  （每次 1–2 分钟，dev 选，test 只评一次）；若不做，则把结论限定为"在统一 lr=1e-4 协议下"。

**M6｜无版本控制：旧版 `eval_ppl.py` 已被覆盖导致 ppl 口径无法精确追溯；实验与代码版本无映射。**
- 证据：工作区与项目目录均无 `.git`（`Test-Path .git` = False）；`src/eval_ppl.py` mtime
  11/25 20:16，旧版 pyc 已被覆盖，无法恢复旧实现，本次审计只能靠 tokens 字段推断两版本（M1）。
- 建议：`git init` + 每个结果记录 commit hash 与 config 文件名；无效 run 移到
  `metrics_invalid.jsonl`/`results_invalid/`；smoke 日志保留作剪枝证据（见 S1）。

### 低（8 条）

**L1｜README 代码块与最新源码不一致（本次抽查 6 处，2 处已过期）。**
- `README.md:628-635` 代码块 5 仍为 `total_steps = steps_per_epoch * args.epochs`，
  源码已改为 `total_steps = max(1, (len(loader)*args.epochs)//args.grad_accum)`（`train_sft.py:292-299`）；
  `README.md:616` 裁剪窗口仍写 `[100, 456-50=406]`，实际 total_step=454 → `[100,404]`。
- 其余抽查一致：`utils.py` 抽取/判分块、`SFTDataset`、`make_collate`、`eval_gsm8k` 生成块、
  `eval_ppl` 手动 CE 块、`summarize_results` 去重块与源码语义一致（`train_sft.py:150-188`、
  `eval_gsm8k.py:105-135`、`eval_ppl.py:78-110`、`summarize_results.py:56-73`）。
- 建议：A4 文档更新时一并改这两处。

**L2｜顶层 README 状态过期/自相矛盾。** `README.md:16-17` 写 `sft-peft-lab/ ← 项目 1 代码（待搭建）`、
`grpo-lora-lab/ ← 待搭建`（后者目录不存在），而 `:29` 写"项目 1 代码全部完成并整理"；
`:21` "当前状态（2026-11-24）"；`:35` "明天先跑 A4 重训"（已在跑）；`docs/` 目录树未列
`projects/sft-peft-lab/docs/评测指标与评测任务构建.md`。

**L3｜`TEAM.md:62` 状态快照过期**：只写 `tfinal` 语义 bug、"重跑中"，缺 S1 的
`update_and_allocate` 根因；审计触发状态与当前实际（A4 再次重跑）不同步。

**L4｜`report_v2.md` 两处表述不实/未同步**：`:60` "前两版都跑出 47.76% 左右"——第二版在
19:30 启动、约 19:35 被 kill（step 约 60–100），从未产出结果；`:13` 摘要仍只提 `tfinal` 一个 bug，
与 `:58-64` 正文（两个 bug）不一致；`:3` 版本日期仍为 2026-11-25。

**L5｜metrics / summary 的 full 配置元数据无意义**：`results/metrics.jsonl:8` 的 full 记录
`r=16, alpha=32, targets=all, run_id=full_r16_all_...`（这些字段对全参无意义），`summary.md:15`
因此显示 full 的 r=16；建议 full 记录置 null 或用标记字段。

**L6｜评测指标可复核性不足**：`avg_output_tokens` 只在汇总 json 里，`.preds.jsonl` 未落盘逐条
生成长度（`eval_gsm8k.py:125` 只累加），审计无法独立复算 avg_len；且长度定义排除 eos
（`gen[j] != pad_token_id`，是 eos），文档未写明。建议 preds 增 `gen_len`，并在
`docs/评测指标与评测任务构建.md` 注明口径。

**L7｜答案抽取存在标题误匹配风险（实证 1 例假阳性）**：`utils.py:32` 的
`####\s*(NUM)` 会匹配"`#### 1. 首先…`"这类 markdown 标题序号。抽查 `eval_base.preds.jsonl`
id=7794：模型输出最终答案是 \$7（错），但因首行 "#### 1. 首先…" 被判 `pred=1=gold=1`，
被记为 correct（假阳性）。全 15828 条预测中 "#### N. 中文/字母" 标题型 6 条、判对 2 条；
影响约 1/1319=0.08 点，但属可修的评测器缺陷。建议改为"取最后一个 #### 且后面紧跟的数字、
要求其位于行尾或句末"，并补单测（含 heading case）。

**L8｜A4 旧结果文件与记录仍在正式位置**：`results/eval_a4_adalora.json`、`.preds.jsonl`、
`ppl_a4_adalora.json`、`metrics.jsonl:7` 均为无效结果；重跑会用同 tag 覆盖文件（metrics 追加新
记录、summary 按 save_dir 去重），但旧记录没有 invalid 标记，历史读者可能误用。建议归档。

---

## 2. 独立核对记录（重算了什么、是否一致）

**A. 评测 json ↔ 逐条预测（12 个文件 × 1319 题 = 15828 条）**
- 用独立实现从 `.preds.jsonl` 重算 accuracy、format_error_rate：与 `eval_*.json` 的差异
  全部为 **0.00e+00**（例：a1 53.68%/1.90%、base 39.88%/92.42%、a4 47.76%/1.74% 等全部一致）。
- id 覆盖：12 个 preds 均 1319 条、id 唯一、顺序与 `data/processed/test.jsonl` 完全一致；
  每条 `gold` 与 test.jsonl 抽出的 gold 字符串完全一致（0 处不符）。
- 判分抽查：stored `correct` 与 `is_correct(pred,gold)` 0 处不符；stored `pred` 与
  `utils.extract_pred` 逐字实现 0 处不符（说明 preds 由当前版本 utils 生成）。
- 我的独立"文档规则"实现与 utils 实现仅在 base 的 39 条上不同（多 `####`/标题场景的取数歧义），
  经人工阅读为规则解释差异，非数据错误（另见 L7 的真实假阳性例）。
- 兜底抽取贡献：base 判对 526 条中 **482 条（91.6%）输出里没有 `####`**，佐证
  "基座 39.88% 主要靠兜底抽取"的说法（`report_v2.md:52`）。
- 交叉污染抽查：A6 全参与 A1-seed43 准确率恰好同为 693/1319=52.54%，但两者判对集合交集仅 593、
  各 100 题互不相同（不是复制/串号），属巧合。

**B. 数据规模与划分**：train 7273 / dev 200 / test 1319 与报告一致；dev∩train id 无交集，
dev+train 覆盖 7473=原 train 全集；test id 连续 7473..8791；test 答案全部可抽出 gold（0 条缺失）。

**C. 13-gram 污染独立复算**（独立实现，不 import 项目代码）：题干 **0.2274%（3/1319）**、
题干+答案 **0.7582%（10/1319）**，与 `README.md:108`、`report_v2.md:24`、
`docs/评测指标…md` 的 0.23% / 0.76% 一致。

**D. ppl 口径差异来源（关键复算）**：用本地 tokenizer 复算 general_holdout.jsonl：
chunk 数 **2101**、`sum(len(chunk))=953871`（=旧 9 个 ppl 的 tokens 字段）、
`sum(len(chunk)-1)=951770`（=A4 ppl 的 tokens 字段）、另有 11 个 <16 token 短块被跳过（87 token）。
→ 两版本差异 = 每块首 token 是否计入分母，与 README:792 描述一致；但 ppl 数值差被指数放大，
若旧版分子口径相同，旧 ppl 相对新版低估约 **0.66%**（M1）。

**E. 参数量独立算术核对**（全部与 metrics 一致）：
- Qwen3-0.6B-Base：7 个投影 × 28 层 = **196 个 target module**；每层 Σ(in+out)=22528。
- LoRA r16 all：16×630784 = **10,092,544** = metrics 10.09M ✓
- AdaLoRA init_r=32：32×630784 + 32×196 = **20,191,360** = metrics 20.19M ✓（327→16 裁剪后有效参数
  更小，见 L8/M2：主表"可训练参数"列对 A4 会高估）
- DoRA r16：10,092,544 + 幅度参数 28×12288=344,064 = **10,436,608** ✓
- 全参：596,049,920 ✓；基座 total：596,049,920 = 各层 15,728,640×28 + embed 155,582,464 +
  norm 58,368 + q/k_norm 7,168 ✓

**F. 主表 / 报告 / summary 数字对账**：用原始 json 重算每个配置的 acc/fmt/avg_len/ppl/params/
ratio/时长/loss/显存，逐项在 `main_table.md` 与 `report_v2.md` 中检索命中——除格式差异
（A6 写 "100%" 而非 "100.00%"）、A3 merged 的 avg_len=129.2 只出现在 summary（主表展示未 merge
的 128.0，符合预期）、A4 行报告用占位符外，**无数字不一致**。

**G. 结论数字复核**：39.88→53.68（+13.80 点）✓；格式 92.42→1.90% ✓；291.2→127.9 token ✓；
QLoRA 显存 3.58/5.82 = **−38.5%**（文中 −39%，四舍五入）✓；B3 效果 52.77/53.68=**98.3%** ✓、
参数 5.51/10.09=**54.5%**（写 55%，略上取整）；A3 merge 加速 2287.5/670.0=**3.41×**（写 3.4×）✓；
A1/A6 评测时长比 1.77×（写"1.7–3.5×"）✓；A1 均值 53.11、σ=0.804（写"约 0.8"）✓；
**步数：名义 456（ceil），实际执行 454**（旧记录全部写 456，代码已修，文档未同步）。

**H. A4 修复的代码级验证（无法跑 GPU，仅静态+算术）**：见 S1。peft 0.12.0 的
`budget_schedule`（layer.py:233-250）用 `total_step - tfinal` 作最终窗口、`update_and_allocate`
（model.py:336-350）用 `global_step` 驱动；修复后的调用点 `train_sft.py:355` 在 `opt.step()`
之后、`zero_grad()` 之前、`step += 1` 之前（0-based），与 peft docstring 示例（model.py:326-332）
一致。冒烟数字 6272/3136/16.0 与理论值算术一致（32×196 / 16×196）。

**I. 无法独立复核的项**（已在报告与建议中标注）：① A4 新全量结果（审计时训练中）；
② `avg_output_tokens`（逐条长度未落盘，见 L6）；③ 旧版 `eval_ppl.py` 实现（文件已覆盖、无 git，
见 M6）；④ 冒烟剪枝日志本身（Lead 描述 6272→3528→3136，产物已清理，本次只能做算术一致性核对）。

---

## 3. 效果评估与改进建议（按优先级）

**总体评价**：作为"大模型后训练实习"项目 1，当前覆盖度（10 组配置 + 第二 seed + 遗忘 ppl +
merge 前后推理）在 7–9 天预算内是**扎实且有差异化**的：固定训练协议、response-only loss、
逐条预测落盘、13-gram 污染检查、失败案例记录（含 peft 两个坑）都是加分项，A4 的 debug 故事
（`tfinal` 语义 + 手动调度）面试上很好讲。主要短板是**统计显著性、方法间 lr 公平性、
ppl 口径统一与工程可复现性**——这些恰是面试官最容易追问、也最能体现"实验素养"的地方。

1. **【P1 统计结论】** 给主结论补统计支撑：A1/A2/A3/A6 各补 2 个 seed（约 2–3 小时 GPU），
   报 mean±std 或配对 bootstrap 95% CI；简历与报告把"无显著差异"改成"未观察到显著差异
   （n=2，单 seed 标准误 ≈1.4 点）"。同时统一 Δ 的 baseline（建议 A1 均值 53.11）并用脚本重算全部
   Δ（当前 −2.8 与 −4.3 是两种 baseline）。
2. **【P2 公平性协议】** 执行手册 §4 的 per-method lr sweep（A4/DoRA/QLoRA 各 2–3 个 lr × 500 样本，
   约 10–20 分钟），再下"方法优劣"结论；否则明确把结论限定为"统一 lr=1e-4 协议下"。
   A4 修好后若仍用 1e-4，需在报告里说明并给出至少一个 lr 变体，避免被质疑"负结果来自 lr"。
3. **【P3 ppl 口径】** 用同一版 `eval_ppl.py` 重跑全部 10 个 ppl（约 18 分钟），在指标文档写明
   "每 chunk 首 token 不计入、tokens=非 pad 的 shift 位置数"；有条件再补 C-Eval/MMLU 子集
   （200–500 题）验证"遗忘"不是 ppl 代理的伪影。
4. **【P4 可复现与记录】** `git init` 并给每个结果打 commit + config 标签；metrics 增
   `effective_rank`、实测步数、eval/ppl 脚本版本号；无效 run 归档到 `*_invalid`；保留 smoke
   剪枝日志（S1 的证据目前只存在 Lead 的口头/内存里）；修复 L2/L3 两类过期状态文档。
5. **【P5 评测器与汇总健壮性】** 修答案抽取的标题误匹配（L7 实证假阳性）+ 单测；preds 增
   `gen_len` 让 avg_len 可复核；修 `summarize_results.py` 的 A6 adapter 显示与去重展示
   （L6/M4），并把"重跑 summarize + 四份文档数字对账"固化成每轮实验的收尾 checklist。

---

## 4. 下次审计清单（A4 重跑完成后）

1. **新 A4 结果**：核对 `metrics.jsonl` 新记录（`final_avg_rank`≈16.0、`final_kept_rank_sum`≈3136、
   `total_steps`=454、实测 454 步、耗时/显存）；`eval_a4_adalora.json` 与 `.preds.jsonl`
   独立重算 accuracy/format（用同一脚本 `reviews/_recompute.py`）；`ppl_a4_adalora.json`
   的 tokens 应为 951770 且与其他配置同版本口径（否则按 M1 要求全量重跑 ppl）。
2. **A4 权重有效性**：`outputs/a4_adalora_r32to16/adapter_config.json` 是否记录 rank_pattern；
   加载 adapter 推理是否正常（`inference_mode` 下 AdaLoRA 不能再走带 labels 的 forward）；
   抽查 `lora_E` 中零行比例/logging 的 kept-rank 是否与最终 rank 一致。
3. **文档同步**：全库 grep `456`、`待重跑`、`重跑中`、`47.76`、`406`、`前两版`，按新结果与
   454 步/[100,404] 更新 `report_v2.md`（摘要/§2/§4.3/§4.6/§9）、`main_table.md`（表+结论 2/3/6）、
   项目 `README.md`（:5/:247/:260/:263/:616/:628-635/:792）、顶层 `README.md`、`TEAM.md`。
4. **重算 A4 相关结论**：AdaLoRA 相对 A1 的 Δ 用统一 baseline；"遗忘排序"在 ppl 同版后重排；
   若 A4 变好/变差，重写 §4.3 的分析与 §9 简历 bullet。
5. **修复验证**：确认 `summarize_results.py` 重跑后 smoke 行消失、A4 旧记录被同 save_dir 的新记录
   去重、A6 adapter 显示正确。
6. **可选**：A4 的 lr 变体（P2）与额外 seed（P1）是否启动；判分器 heading 修复后历史结果是否
   需要重算（影响 ≤2 题，可只修代码并说明）。
