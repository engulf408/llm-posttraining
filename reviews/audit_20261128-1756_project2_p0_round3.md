# P0 复审 round3（B7/B8 点验）：通过（2026-11-28 17:55）

- 审计人：审核智能体（只读/CPU；**未跑 GPU**）
- 对象：commit `36f0ded`（B7/B8 修复），工作区 clean
- 方法：读 build_splits 代码/JSON/测试、读冻结配置、CPU 跑 `pytest tests -q`、grep 旧数字/旧输出名
- 结论：**通过（无阻塞项）**；B7/B8 闭环、未引入新问题；**P1 可放行**（等用户开优云权限）。

---

## 1. 点验结果

### B7 [已闭环] build_splits 生成 A6P expected/design_note，JSON 不再是手工编辑

- `scripts/build_splits.py:479-552` 已加入：
  - `a6p_hashes` / `a6p_qkeys`；
  - `extra_pairs` 新增 `E/G/H/B/A/A6 vs A6P`；
  - `expected_extra_nonzero = {"A&A6P": extra_pairs["A&A6P"]}`（A6P 是 A 的派生臂，预期非零）；
  - `extra_nonzero` 排除 expected 后必须为空，否则 `SystemExit`；
  - 输出 `expected_extra_nonzero_pairs` / `extra_nonzero_pairs` /
    `question_expected_extra_nonzero_pairs` / `question_extra_nonzero_pairs` / `design_note`。
- 重跑后的 `data/processed/hash_intersection.json`（mtime 17:50:03）：
  - `expected_extra_nonzero_pairs = {'A&A6P': 1599}`；
  - `extra_nonzero_pairs = {}`、`question_extra_nonzero_pairs = {}`；
  - `extra_pairs["A&A6P"] = 1599`、`question_extra_pairs["A&A6P"] = 1599`；
  - `B/G/H/E&A6P = 0`；`design_note` 含 "derived subsample of A ... not leakage; ... LiveMathBench rebuild must preserve this report"。
- `tests/test_splits.py` 新增 `test_a6p_derived_subset_and_zero_leakage`：断言 A∩A6P=1599、E/G/H/B∩A6P=0、
  `expected_extra_nonzero_pairs["A&A6P"]==1599`、`extra_nonzero_pairs=={}`、`question_extra_nonzero_pairs=={}`、
  design_note 含 "derived subsample"。
- 判断：**B7 闭环**；重建 `build_splits.py`（如 LiveMathBench 补 200 后）会保留该报告，不再依赖手工 JSON。

### B8 [已闭环] N1 预注册已写入冻结配置

- `configs/global_frozen.yaml:86-92`：
  - `target: 1000`、`band: [0.2, 0.8]`、`relaxed_band: null`（注释：若要放宽必须预注册为 [0.1, 0.9]）、
    `fallback_order: [deepmath, math_train, gsm8k_train]`、`max_zero_var: 0.2`、
    `note: ... 仅显式 relaxed_band 才补；训练中不做 dynamic sampling`。
- 与 `src/n1_sampling.py:40-105` 的默认参数/行为一致（默认 relaxed_band=None、source 顺序/band/zero-var 一致）。
- 判断：**B8 闭环**；N1 实现前无需再自定口径。

### 小建议清理 [已落实]

- `scripts/check_contamination.py:3,57` 输出已改名 `contamination_word13_recomputed.json`（旧 `contamination_word13.json` 已不存在）；
- `reports/P0.md:80` 1.7B 改为"权重未就绪（下载中断，无 model.safetensors）"；
- `reports/P0.md:54-55` GRPO/PPO toy loss 已补（-0.9998/-0.9998；-0.639→-0.646）；
- `reports/P0.md:102` 说明 2h wall-clock 与 10–18h 验收预算的关系；
- `P0.md:25`、`P0_verifier.md:12/151/275`、`README.md` 均更新为 **200 passed**；
- grep `198 passed|188 passed|contamination_word13.json` 在 reports/README/scripts 中 **NONE**。

### CPU 实跑

```text
E:\anaconda\envs\qwen\python.exe -m pytest tests -q -p no:cacheprovider
200 passed in 5.10s
```

（含 `test_verifiers.py` 173、`test_splits.py` 新增 A6P 断言 1 条、其余 P0 测试；与报告一致。）

---

## 2. 是否引入新问题

**未发现新阻塞项**：
- `expected_extra_nonzero_pairs` 由脚本按实际 A∩A6P 计算（当前 1599），不是硬编码；`extra_nonzero` 排除 expected 后为空，
  断言语义正确；重跑不会误报。
- JSON 字段齐全（expected/nonzero/question 两套 + design_note）；DATA_CARD 的"A6′⊂A 设计内"表述与 JSON 一致。
- N1 配置值与代码默认一致；`relaxed_band: null` 下 band 不足会返回 shortfall（不会静默补 band 外）。
- 报告计数/旧引用已清理；`check_contamination.py` 输出名已改，旧文件不再生成。
- 外部待办不变（不属 P0 代码阻塞）：LiveMathBench En 200（gated 403）需用户 HF access；1.7B 权重未就绪（P0 未跑前向）。

---

## 3. P1 放行结论

**P1 可放行（等用户开优云智算权限后执行）**：
1. 先跑 1h 环境冒烟（torch/CUDA/显存/磁盘/HF mirror/vLLM）；通过后 P1 的 0.6B SFT 调参；
2. N1 使用 `configs/global_frozen.yaml` 的 N1 预注册值（target=1000、band=[0.2,0.8]、relaxed_band=null、
   fallback_order=[deepmath,math_train,gsm8k_train]、max_zero_var=0.2；训练中不做 dynamic sampling）；
3. LiveMathBench access 到位后重跑 `build_splits.py` 并确认 hash JSON 保留 `A&A6P=1599`/design_note；
4. 1.7B 权重就绪后再跑 1.7B 前向/SFT；当前按 P0 非阻塞/待补记录。

**结论：通过（无阻塞项）**；P1 可开始准备/租卡（租卡取决于用户开权限），无需再开 P0 复审。
