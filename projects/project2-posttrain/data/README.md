# 数据目录说明（project2-posttrain/data/）

> 数据卡（来源/license/revision/sha256/行数/长度/切分/污染）以 [`DATA_CARD.md`](DATA_CARD.md) 为准；本文件只说明目录与命名约定。
> 大文件（`raw/`、`processed/`）**不入库**（见根 `.gitignore`）；公开仓库只保留 `DATA_CARD.md`、本说明与 `fixtures/` 小样本。

## 1. 目录

| 路径 | 内容 | 是否入库 |
|---|---|---|
| `DATA_CARD.md` | 数据卡：repo_id / license / revision / sha256 / 各数据源用途 / 切分与互斥 / 污染检查 / 已知 blocker | ✅ |
| `fixtures/` | 小样本（测试/冒烟用，见 §4） | ✅（`*.large.jsonl` 忽略） |
| `raw/` | HF/ModelScope 原始下载（parquet/jsonl，约 1.2GB）+ 下载 manifest/log | ❌ |
| `processed/` | 题级切分产物（约 66MB；大文件 gitignored） | ❌ |

## 2. 切分组命名：v3 canonical 与 design/physical alias（重要）

`scripts/build_splits.py` 输出两套名字（**同一份数据**）：

| 短名（历史/脚本在用） | 设计/物理 alias（不再称 canonical） | 行数 | 用途 |
|---|---|---:|---|
| `A.jsonl` | `MATH-TRAIN.jsonl` | 10,900 | SFT 训练主池（OT3 math） |
| `B.jsonl` | `MATH-RLHF-TRAIN.jsonl` | 5,000 | RLHF 训练 prompt 池（DeepMath） |
| `C.jsonl` | `MATH-SELDEV.jsonl` | 300 | selection dev |
| `D.jsonl` | `MATH-RLHFDEV.jsonl` | 300 | RLHF dev |
| `E.jsonl` | `MATH-TEST.jsonl` | 2,519 | 公开评测（只评一次） |
| `F.jsonl` | `MATH-PPL.jsonl` | 2,000 | ppl 语料 |
| `G.jsonl` | `TUNE-G.jsonl` | 200 | SFT lr 调参（不进训练） |
| `H.jsonl` | `TUNE-H.jsonl` | 150 | RLHF lr 调参（不进训练/N1/评测） |
| `A6.jsonl` | （无别名） | 7,473 | GSM8K 自然 token 对照 |
| `A6p.jsonl` | （无独立别名；A6p / 历史 A6′） | 1,599 | OT3 同 token 子采样对照 |

- **别名是硬链接（hardlink）**：`A.jsonl` 与 `MATH-TRAIN.jsonl` 是同一 inode（可用 `fsutil hardlink list <file>` 核实），**不占双倍磁盘**。
- ⚠️ 但硬链接在**跨机器复制/压缩包/上传**后会变成两份真实拷贝；因此**新代码/新报告用 `D-*` canonical（见 `docs/design/DATA_NAMING.md`）；MATH-* 只是 design/physical alias**，历史脚本/配置中的短名保留（可通过 `splits_manifest.json` 的 `alias` 字段对应）。
- `splits_manifest.json` 记录：每组的 `file`/`alias`/行数/来源、A6 与 A6′ token 对齐（rel_diff 0.04%）、去重统计、组间互斥说明、exclusions。

## 3. 重新生成数据（本地，不入库）

```powershell
cd projects/project2-posttrain
E:\anaconda\envs\qwen\python.exe scripts\download_data.py --only all
E:\anaconda\envs\qwen\python.exe scripts\build_splits.py          # 产出 raw→processed + manifest/hash/污染报告
E:\anaconda\envs\qwen\python.exe scripts\measure_token_budget.py  # token 预算
```

- 数据下载走 HF mirror / ModelScope（见 `DATA_CARD.md` §已知问题：MATH-500 license 待官方复核、LiveMathBench 用 ModelScope 官方镜像）。
- `build_splits.py` 会做：题面规范化 → 题级 hash 互斥 → 去重 → 13-gram 污染检查 → 写 manifest；断言失败会中止。

## 4. fixtures（入库小样本）

| 文件 | 行数 | 来源 | 用途 |
|---|---:|---|---|
| `fixtures/gsm8k_dev_sample.jsonl` | 40 | 项目 1 `data/processed/dev.jsonl`（GSM8K dev） | `tests/test_verifiers.py` gold 回放（新机器不再依赖项目 1 未入库数据） |
| `fixtures/math500_dev_sample.jsonl` | 40 | `data/raw/math500_test.jsonl`（MATH-500 test） | 同上（MATH `\boxed{}` gold 回放） |

> `fixtures/` 只放**小样本**（KB 级）；`*.large.jsonl` 被忽略。测试对 fixtures 缺失会自动 skip（见 `tests/test_verifiers.py`）。

## 5. 已知边界

- `raw/` 约 1.2GB、`processed/` 约 66MB（含硬链接别名），均不入库；`DATA_CARD.md` 里的 sha256/行数可用于独立核验。
- 原始数据 license/许可条款见 `DATA_CARD.md`（OT3 Apache-2.0、DeepMath MIT、GSM8K MIT、MATH 系 MIT/待复核、GSM-Symbolic CC-BY-NC-ND-4.0 仅评测、LiveMathBench CC-BY-4.0 仅评测）。
- 服务器原始评测输出（preds/大 JSON）不入库：见 `../artifacts/MANIFEST.md`。
