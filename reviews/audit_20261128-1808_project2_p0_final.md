# P0 最终点验：LiveMathBench En 200 + 1.7B 前向 + 报告一致性（2026-11-28 18:08）

- 审计人：审核智能体（只读/CPU；**未跑 GPU**）
- 对象：commit `aeedf7e`（LiveMathBench 补齐）+ `d11217a`（1.7B 前向），工作区 clean
- 方法：独立复算 LiveMathBench 选择（ModelScope 快照 → 240 行/去重 220/seed42 取 200）、raw sha256/E 行数/sources、
  A–H hash 交集与 13-gram（E=2519）、1.7B 权重与 smoke JSON、报告旧数字/旧 blocker grep、CPU `pytest`
- 结论：**数据与外部项全部通过**；发现 **2 个报告口径问题（B1/B2，低、纯文档，无需 GPU）** 与 1 条建议；
  **修完 B1/B2 即可判 P0 完成**（数据/科学层面已无阻塞）。

---

## 1. 通过项（独立复核）

### 1.1 LiveMathBench En 200 来源/许可/选择

- **来源**：HF `opencompass/LiveMathBench` gated=403；P0 使用**官方 ModelScope 镜像**快照（`D:/models/LiveMathBench`），
  记录于 `data/raw/livemathbench_source.json`：repo_id `opencompass/LiveMathBench`、mirror ModelScope、HF revision pin
  `ea05b95ab431f3ef3900ce86f864451cf5bcd699`（该 HF revision 早前已通过 hf-mirror API 核验存在）。
- **license**：ModelScope README frontmatter `license: cc-by-4.0`；另有 gated 条款（non-commercial/eval-only），
  source meta 已记录"CC-BY-4.0 (dataset card; non-commercial/eval-only terms recorded)"；P0 仅评测、不训练 ✓。
- **选择规则独立复现**：
  - 原始 240 行 = 202412 En 5 文件 140（AMC 46 + CCEE 44 + CNMO 18 + WLPMC 11 + hard 21）+ 202505/all_en 100；
  - question_hash 去重后 **220**；`random.Random(42)` shuffle 取前 **200**；
  - 按 `prepare_livemathbench.py` 规则重算的 200 条 prompt/answer **与 `data/raw/test_livemathbench.jsonl` 200/200 完全一致**
    （仅输出 `subset` 字段去掉了 `.jsonl` 后缀，不影响内容）；
  - raw 文件 sha256 = `785dbf2e2c3c943abf21c613de7fd83515b7ac2f16bcda7b12839b382b227455`，与 DATA_CARD §8.1 一致；
  - `livemathbench_source.json` 记录 raw_rows=240、unique_rows=220、selected=200、seed=42 ✓。
- **E=2519**：`data/processed/E.jsonl` 独立计数 **2,519**，sources = gsm8k_test 1319 + math500 500 + gsmsymbolic 500 +
  livemathbench 200；`splits_manifest.json` E rows=2519、sources 一致、blockers=[] ✓。

### 1.2 hash / 13-gram（E=2519）

- 独立重算 A–H：row-hash 28 对 = 0、question-key 28 对 = 0；A&A6P = **1599**（设计内派生臂）；
  E/G/H/B&A6P = 0；`hash_intersection.json`：`expected_extra_nonzero_pairs={'A&A6P':1599}`、
  `extra_nonzero_pairs={}`、`question_extra_nonzero_pairs={}`、design_note 保留 ✓。
- 13-gram 独立重算与 `contamination_13gram.json` 完全一致（E=2519）：A 题干 9 行/0.357%、full 13 行/**0.516%**；
  B 1/0.040%；G 0；A6 3/0.119%；A6′ 1/0.040%、2/0.079% —— 最高 0.516% < 2% 线 ✓。
- 报告旧数字 grep：`2319`、`0.474` 在 reports/README 中 **NONE**；P0/P0_data/README 均写 E=2519/0.516%、无数据 blocker ✓。

### 1.3 1.7B 前向

- `D:/models/Qwen3-1.7B-Base/model.safetensors` 存在，大小 **3,441,185,608 B**（另有 `.incomplete` 354MB 残留，建议清理）；
- `results/smoke/smoke_forward_17b.json`：status=ok、peak_gpu_gb **3.22**、seconds **0.62**；
  `reports/P0.md:4,57`、`README.md:3` 均写 1.7B 前向已完成（3.22GB/0.62s），与 JSON 一致 ✓。
- 判断：1.7B 权重与前向冒烟状态真实、报告一致；`.incomplete` 不影响完成（cleanup 建议）。

### 1.4 测试与报告

- CPU `pytest tests -q -p no:cacheprovider` → **200 passed in 4.40s**（与报告 200 一致）。
- `P0.md`/`P0_data.md`/`README.md` 均无"唯一缺口/blocker/gated 403 未解决"的完成声明（grep NONE）；
  DATA_CARD 状态"P0 完成、全部数据已真实下载/过滤/切分、无 fallback/伪造"；E=2519 ✓。

---

## 2. 新发现（报告口径，低；非数据/科学问题）

### B1 [低/文档] P0_data §10 仍保留"申请 HF access"的旧下一步，与"已补 200"矛盾

- 位置：`reports/P0_data.md:193-200`（§10 下一步第 1 条仍写"在 HF 页面申请 access；拿到 token 后 download_data → build_splits；
  E 应变为 2,519"），而同文件 `:4,:189` 已写"已用 ModelScope 补齐、无 blocker"。
- 期望：把 §10 改为"LiveMathBench 已补；HF access 仅可选/不必要"，或删除该条，避免 P1/P5 误以为仍缺数据。

### B2 [低/文档] P0_data §3 raw 表中 LiveMathBench raw rows 写 200，实际 240（去重 220→选 200）

- 位置：`reports/P0_data.md:52`："LiveMathBench En ... raw rows **200** / 输出 rows 200"；source meta 与独立复算为
  **raw 240 / unique 220 / selected 200**。
- 期望：该行改为 raw 240、unique 220、输出 200（或注明 raw=240 去重后 220 取 200），与 `livemathbench_source.json` 对齐。

### B3 [建议] `download_manifest.json` 的 livemathbench 条目仍为 failed/403；`.incomplete` 残留

- `data/raw/download_manifest.json` 中 `livemathbench.status="failed"`、错误为 403，与最终 ModelScope 补齐不一致；
  P0_data §3 表头以该 manifest 为来源（但 LiveMathBench 行实际来自 ModelScope source meta）。建议在 manifest 标注
  "HF 403 → ModelScope 补 200，见 livemathbench_source.json"或重生成；另删除 `model.safetensors.incomplete`（354MB）可省磁盘。

---

## 3. P0 完成结论

**P0 数据层/外部项：完成且独立可验证**——LiveMathBench En 200 来源/许可/选择可复现、E=2519、hash/13-gram 与 JSON 一致、
1.7B 前向真实、pytest 200、报告旧数字/旧 blocker 已清。
**唯一剩余是 B1/B2 两处报告文字（5–10 分钟可改，无需 GPU/租卡）**；改完后 **P0 可正式标记完成**，P1 可按既有计划
（等用户开优云权限）开始冒烟/SFT。**结论：有条件通过（数据/科学已通过；仅报告口径需清理）。**
