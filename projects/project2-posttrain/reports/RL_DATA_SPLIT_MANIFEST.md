# RL 数据切分 manifest（canonical v3，2026-12-06）

> Canonical schema：`D-<domain>-<role>-<token>`；机器可读 alias：`data/data_aliases.json`。  
> 物理文件名不变，legacy 名保留。

## 1. 行数与 legacy 名

| Canonical v3 | Legacy | 行数 | sha256[:16] |
|---|---|---:|---|
| `D-SFT-TRAIN-A` | A | 10,900 | `a077d4352c1eb777` |
| `D-RL-TRAIN-B` | B | 5,000 | `6be436d065b8bd6f` |
| `D-SFT-DEV-C` | C | 300 | `4777e3b9e7a48b4d` |
| `D-RL-DEV-D` | D | 300 | `a3a41871b08b668a` |
| `D-RL-DEV-D1` | D1 | 150 | `900b4beccd624ce2` |
| `D-GEN-DEV-D2` | D2 | 150 | `fad8cf530cd031b0` |
| `D-BIZ-CAL-K12` | K12 | 200 | `e92fbecc82007523` |
| `D-EVAL-TEST-E` | E | 2,519 | `9dba236603f2eb52` |

> `A6` 7,473 / `A6P` 1,599 / `G` 200 / `H` 150 / `F` 2,000 / `E_business` 500 / `B_band` 481 / DPO pairs 503 的 canonical 见 `data/data_aliases.json`；`B_band_local` 32 行是 local debug 子集，非 canonical，不参与 full。

## 2. 关键交集（题级）

| 对 | 交集 |
|---|---:|
| A&D1 | 0 |
| A&D2 | 0 |
| A&K12 | 0 |
| A&E | 0 |
| B&D1 | 0 |
| B&D2 | 0 |
| B&K12 | 0 |
| B&E | 0 |
| C&D1 | 0 |
| C&D2 | 0 |
| C&K12 | 0 |
| C&E | 0 |
| D&D1 | 150（D1⊂D） |
| D&D2 | 150（D2⊂D） |
| D&K12 | 0 |
| D&E | 0 |
| D1&D2 | 0 |
| D1&K12 | 0 |
| D1&E | 0 |
| D2&K12 | 0 |
| D2&E | 0 |
| K12&E | 0 |

## 3. 派生/子集与关键重叠

```text
D-SFT-TRAIN-A6P ⊂ D-SFT-TRAIN-A
D-RL-TRAIN-BBAND ⊂ D-RL-TRAIN-B
D-RL-PAIRS-BBAND derived from BBAND prompts（503 pairs，不是行子集）
D-RL-DEV-D1 / D-GEN-DEV-D2 ⊂ D-RL-DEV-D，D1∩D2=0
D-EVAL-TEST-* ⊂ D-EVAL-TEST-E
D-BIZ-TEST-EBUSINESS ⊂ D-EVAL-TEST-EGSM8K（不是第二个 test）
D-BIZ-CAL-K12 ⊂ D-SFT-TRAIN-A6（对 A6 非 held-out；业务表排除 A6）
```

| 对 | 交集 | 处理 |
|---|---:|---|
| K12 ∩ A6 | 200 | K12 是 A6 子集；A6 不进业务表；K12 不是 A6 held-out |
| E_business ∩ E-GSM8K | 500 | 业务视图；E 只评一次；E_business 不是独立 test |

## 4. 使用规则

```text
A/B/C/D/H/E 题级互斥
D1/D2 是 D 的子集
E 只评一次，绝不进训练/选型/阈值
C 只做 SFT 选型
D1 只做 RL dev/早停
B_band 是 A2 特定难度带，不外推到全 B
K12/E_business 是 GSM8K 代理，不是线上用户
```


## 5. Post-full secondary（completed）

```text
D-RL-EVAL-BHOLDOUTCAND: B_holdout_candidates.jsonl, 800 rows, from B\B_band
D-RL-EVAL-BHOLDOUT: B_band_holdout.jsonl, 204 rows, held-out diagnostic; completed
E_math500 pass@k: secondary only; E pass@1 still once
```

`B_band_holdout` 已使用；结果仅作描述性诊断；DAPO s42 1 条 verify_timeout。
