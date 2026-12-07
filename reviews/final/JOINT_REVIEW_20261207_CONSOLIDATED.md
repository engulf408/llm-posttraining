# 联合评审汇总（2026-12-07）

## 0. 结论

```text
方向与叙事：成立
主决策：DAPO 不显著优于 GRPO；不上线 DAPO —— 成立
当前交付：有条件通过
不能签“可复现最终包”的原因：E raw per-benchmark JSON 未回传、PPT 可读性/讲稿未收口
```

参与评审：

| 角色 | 结论 |
|---|---|
| auditor | 不通过（P0 证据链）；修正方向可信 |
| architect | 有条件通过（工程架构 B+，5 个 P0） |
| auditor3 | 不通过（E 列/符号/1.7B 三个事实错误）；修正后可复审 |
| HR/interviewer | 有条件可推（72–75/100；修后 78–82） |
| ppt-agent | 有条件通过（18 页 v2，内容 A-，节奏/可读性 B-） |

---

## 1. 评审抓到的事实错误（已修）

### 1.1 E per-benchmark 列错位

`aggregate_v23.py` 按 sorted 文件顺序收集，实际 values 顺序：

```text
[gsm8k, gsm-sym, livemath, math500]
```

此前报告/旧 PPT 把 `MATH-500 / GSM-Sym / LiveMath` 三列错配。

正确 0.6B：

| Arm | GSM8K | GSM-Sym | LiveMath | MATH-500 | macro |
|---|---:|---:|---:|---:|---:|
| SFT | 62.09 | 55.00 | 6.50 | 35.00 | 39.65 |
| DAPO s42 | 63.31 | 57.60 | 8.00 | 34.80 | 40.93 |

修正位置：

```text
FINAL_RESULTS_SUMMARY / FULL_RESULTS_TABLE / FULL_RESULTS_AND_DATASETS
PPT_V2_PLAN / PPT_V2_FIGURE_PLAN / build_ppt_v2.py / PPT v2 S14
```

### 1.2 1.7B 边界论证反了

错误：

```text
0.6B DAPO E_math500 57.6% > 1.7B 52.4% => 反驳容量
```

正确：

```text
0.6B DAPO E_math500 = 34.8%
1.7B DAPO = 52.4%
```

结论改为：

```text
1.7B 方向性支持容量假设，但 100 步/单 seed/E_math500 only
不能证明容量是唯一原因
```

### 1.3 主比较方向符号

PREREG：

```text
a = DAPO, b = GRPO, Δ = GRPO − DAPO
```

所以：

```text
Δ = -0.22pp
=> DAPO 点估计高 0.22pp
=> CI 跨 0，不显著
```

统一写法：

```text
GRPO − DAPO = -0.22pp（DAPO 高 0.22pp），CI 跨 0
```

DAPO vs SFT +1.28pp 是 **s42 paired secondary**；2seed macro 均值差约 +1.19pp，不等于 paired +1.28。

### 1.4 LOO 的“MATH 异常”caveat 删除

正确 full DAPO s42 E_math500 = 34.80%；LOO arms 32.2/34.4/36.2/35.2，同量级。

正确结论：

```text
LOO MATH-500 无异常
GSM8K 上 no_token -4.7pp、no_ds -1.6pp 是单 seed 方向性
不能写机制显著；RQ2 只能写“未观察到稳定可归因机制贡献”
```

---

## 2. 工程架构评审

架构 verdict：**B+ / 有条件通过**。

优势：

```text
1. verifier 病态 LaTeX 卡死 -> subprocess hard timeout -> 204/204 完整重跑
2. full-run PPO s43 挂死 -> partial 证据 -> kill 原 full -> resume 只跑缺失 arm
3. gate contract -> E once -> 2seed CI/MDE -> held-out/passk/abstention/1.7B -> no-go
```

已修 P0：

```text
旧 PPT 恢复，v2 保留
run_after_safe_holdout/run_final_secondary 统一 --limit 250
E_primary 证据归档
repro README/MANIFEST 更新，MANIFEST 61 项 0 missing/0 bad
B_band held-out rows=204/status=completed
CURRENT_STATUS/根 README 更新到 12-07 final
PPT v2 修正 57.6/符号/归因
```

剩余 P1：

```text
无 pyproject/requirements/lock；脚本硬编码 /workspace
E 的 50 个 raw per-benchmark 服务器 JSON 未回传
pass@k 仍用 SIGALRM（verifier 子进程只修了 pass@1）
raw results 放在 reviews/ 而非 results/
PPT v2 仍有 <8pt 表/图注；speaker notes 总量 5,301 字符，需按 10 分钟讲稿裁剪
个人贡献页弱化（v1 有整页，v2 只在 S18 一行）
```

---

## 3. 实际结论（评审一致）

```text
E primary：DAPO 40.84 vs GRPO 40.62
Δ=GRPO−DAPO -0.22pp（DAPO 高 0.22pp），CI 跨 0
=> 未观察到显著差异

B_band held-out 204：
SFT 18.63 / GRPO 21.81 / DAPO 24.26
=> 分布内描述性提升，无 CI

迁移：
分布内 +5.63/+3.18 → E +1.28/+1.01，CI 跨 0
=> 未观察到可检测迁移

pass@k 250：
DAPO pass@8 59.2 < GRPO 60.0
=> 无稳定采样优势

abstention：
GRPO coverage 55.4 最高；DAPO wrong-accept 8.5 最差
=> 无业务优势

1.7B：
49.8/51.0/52.4；100 步/单 seed/E_math500 only
=> 方向性，不证明容量

PPO：
s42 退化、s43 step312 挂死
=> invalid + protocol deviation，不进方法结论
```

主决策：

```text
不上线 DAPO；保留 SFT/GRPO 基线
```

---

## 4. 面试展示建议

### 推荐主线

```text
问题 → 设计 → E primary → 归因 → B_band/迁移 → LOO/1.7B → PPO失败 → 工程修复 → no-go 决策
```

### 必须保留的 3 个工程亮点

```text
1. verifier 病态 sympy 卡死定位 + subprocess 修复 + 204/204 重跑
2. PPO s43 挂死观测/隔离/resume，不污染方法结论
3. gate → E once → 2seed CI/MDE → no-go decision memo
```

### 不要讲成

```text
DAPO 涨点
RL 无效
容量是唯一原因
held-out = E
0.6B DAPO E_math500 = 57.6%
```

### 10 分钟路线

使用 `reports/interview/PPT_TALK_SCRIPT_V2.md` 的 13 页必讲路线；S5/S12/S13/S16/S17 作备用。

---

## 5. 最终判断

```text
主结论与决策：成立
工程亮点：真实
PPT v2：比 v1 明显更强
可复现性：接近闭环，但 E raw JSON 仍缺
```

因此：

> **可以作为面试/评审材料使用，但必须带“E raw JSON 未回传、pass@k 250、1.7B 单 seed”三个证据边界；不能宣称完整可复现包。**
