# 统一数据命名规范（v3，2026-12-06）

> 目的：把历史 A/B/C/D1/E 等字母编号统一成“角色可读”的 canonical 名。  
> **不重命名物理文件**；旧文件名、设计全名、旧字母都保留为 alias。  
> 机器可读唯一映射：`projects/project2-posttrain/data/data_aliases.json`。

## 1. 命名文法

```text
D-<domain>-<role>-<token>
```

- `D-`：data split
- domain：`SFT | RL | GEN | EVAL | PPL | BIZ`
- role：`TRAIN | DEV | TEST | TUNE | CAL | PAIRS | EVAL`
- token：`^[A-Z0-9]+$`（**不含连字符**，避免解析歧义）

## 2. Canonical 名与 Legacy 名映射

| Canonical v3 | Legacy | 行数 | 角色 | 允许用途 |
|---|---|---:|---|---|
| `D-SFT-TRAIN-A` | A | 10,900 | SFT 主训练 | SFT only |
| `D-SFT-TRAIN-A6` | A6 | 7,473 | SFT 数据量对照 | SFT control |
| `D-SFT-TRAIN-A6P` | A6p | 1,599 | A 的 token 对齐子采样 | SFT token control |
| `D-SFT-TUNE-G` | G | 200 | SFT lr 调参 | tune only |
| `D-RL-TRAIN-B` | B | 5,000 | RL prompt 候选池 | candidate only |
| `D-RL-TRAIN-BBAND` | B_band | 481 | B 的难度带子集 | RL train |
| `D-RL-PAIRS-BBAND` | DPO pairs | 503 | BBAND 偏好对 | DPO offline |
| `D-RL-TUNE-H` | H | 150 | RL lr 调参 | tune only |
| `D-SFT-DEV-C` | C | 300 | SFT selection dev | SFT selection |
| `D-RL-DEV-D` | D | 300 | RLHF dev 父组 | dev parent |
| `D-RL-DEV-D1` | D1 | 150 | RL dev / gate | gate / early stop |
| `D-GEN-DEV-D2` | D2 | 150 | 通用对照 dev | general dev |
| `D-EVAL-TEST-E` | E | 2,519 | 最终 test | test once |
| `D-EVAL-TEST-EGSM8K` | E_gsm8k | 1,319 | E 子集 | test once |
| `D-EVAL-TEST-EMATH500` | E_math500 | 500 | E 子集 | E once；pass@k 仅 secondary |
| `D-EVAL-TEST-EGSMSYM` | E_gsmsymbolic | 500 | E 子集 | test once |
| `D-EVAL-TEST-ELIVEMATH` | E_livemathbench | 200 | E 子集 | test once |
| `D-PPL-EVAL-F` | F | 2,000 | PPL | PPL only |
| `D-BIZ-CAL-K12` | K12 | 200 | 业务阈值校准 | calibration only |
| `D-BIZ-TEST-EBUSINESS` | E_business | 500 | 业务 coverage/risk | business view only |
| `D-RL-EVAL-BHOLDOUTCAND` | B_holdout_candidates | 800 | B\B_band 候选 | heldout candidate |
| `D-RL-EVAL-BHOLDOUT` | B_band_holdout | tbd | 难度带 held-out 诊断 | diagnostic only |

## 3. 派生/子集关系

```text
D-SFT-TRAIN-A6P ⊂ D-SFT-TRAIN-A
D-RL-TRAIN-BBAND ⊂ D-RL-TRAIN-B
D-RL-PAIRS-BBAND derived from BBAND prompts（503 pairs，不是行子集）
D-RL-EVAL-BHOLDOUTCAND ⊂ D-RL-TRAIN-B；D-RL-EVAL-BHOLDOUT 需在 B_band_holdout 构建后补 overlap
D-RL-DEV-D1 / D-GEN-DEV-D2 ⊂ D-RL-DEV-D，且 D1∩D2=0
D-EVAL-TEST-* ⊂ D-EVAL-TEST-E
D-BIZ-TEST-EBUSINESS ⊂ D-EVAL-TEST-EGSM8K
D-BIZ-CAL-K12 ⊂ D-SFT-TRAIN-A6
```

## 4. 关键重叠声明

| 对 | 交集 | 含义 |
|---|---:|---|
| `D-BIZ-CAL-K12` ∩ `D-SFT-TRAIN-A6` | 200/200 | K12 是 A6 子集，**对 A6 不是 held-out**；业务表排除 A6 |
| `D-BIZ-TEST-EBUSINESS` ∩ `D-EVAL-TEST-EGSM8K` | 500/500 | E_business 是 E-GSM8K 的业务视图，**不是第二个 test**；E 只评一次 |
| `D-SFT-TRAIN-A6P` ∩ `D-SFT-TRAIN-A` | 1,599/1,599 | A6P 是 A 的子采样 |
| `D-RL-DEV-D1` ∩ `D-GEN-DEV-D2` | 0 | D1/D2 互斥 |

## 5. 使用规则

1. 新文档、报告、PREREG 用 canonical v3 名。
2. 代码/配置继续用 legacy 物理文件名；不新增物理 alias 文件，只维护 `data_aliases.json` 这一份映射。
3. 历史结果保留旧名，不重命名。
4. 禁止新增 A–H 式无角色编号；新增 split 必须按文法。
5. `D-EVAL-TEST-*` 只评一次；不得用于训练/选型/阈值。
6. `D-BIZ-TEST-EBUSINESS` 不是第二次 E；不得据此重评 E。
7. `D-BIZ-CAL-K12` 不是 A6 的 held-out；A6 不进业务表。
8. `D-RL-TRAIN-BBAND` 是 A2 特定难度带，结论不外推到 `D-RL-TRAIN-B` 全池。

## 6. 物理 alias / 设计全名

- `A` → `MATH-TRAIN`（设计全名）
- `B` → `MATH-RLHF-TRAIN`
- `C` → `MATH-SELDEV`
- `D` → `MATH-RLHFDEV`
- `E` → `MATH-TEST`
- `F` → `MATH-PPL`
- `G` → `TUNE-G`
- `H` → `TUNE-H`
- `B_band` → `D-RL-TRAIN-BBAND`
- `B_band_local`（32 行）是 local debug 子集，**非 canonical，不参与 full**
- `A6p` → `D-SFT-TRAIN-A6P`

物理路径以 `data_aliases.json` 为唯一来源；本表不改 configs/runner 路径。

## 7. 一句话

> **物理文件名不变；文档统一用 `D-domain-role-token`（token 无连字符）；K12⊂A6、E_business⊂E-GSM8K 已显式声明，E once 不变。**


## 8. 权威数据根

验证 evidence：`reviews/final/data_naming_validation_server_20261206.txt`。

```text
authoritative root = /workspace/project2-posttrain/data/processed
```

`D-RL-DEV-D1` / `D-GEN-DEV-D2` / `D-BIZ-CAL-K12` 的本地 checkout 可能 stale，manifest 标 server_only；最终文件/hash 校验以 server `PASS[SCHEMA+FILES]` 为准。本地 `--data-root` 只校验非 server_only split。
