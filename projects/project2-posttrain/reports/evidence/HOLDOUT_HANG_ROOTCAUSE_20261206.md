# B_band held-out 评测挂死：根因与修复（2026-12-06）

## 结论

不是评测慢，也不是单条固定样本；是**多条病态 LaTeX 预测触发 sympy/math_verify 的 CPU 侧卡死**。

- 数据：`D-RL-EVAL-BHOLDOUT`，204 条
- 首次表现：`eval 96/204` 后无输出，GPU 0%
- 诊断：
  - 原 204 条：batch 96–103 中第 99 条（`deepmath-01-015257`）卡死
  - 排除该条后：另一条 `deepmath-01-018791` 也卡死
  - `faulthandler` 栈落在 `sympy/core/exprtools.py` 的 `gcd_terms`
  - `SIGALRM` / `--verify-timeout` 无法打断这类解析
- 结论：不是单一坏样本；是 verifier 对病态 LaTeX 缺少硬超时。

## 修复

新增：

```text
src/verify_one.py
src/eval_bench.py --verify-subprocess
```

行为：

```text
每条 pred 的 verify 放进独立 Python 子进程
子进程超时则 kill，返回 verify_timeout=True
不再让 sympy 卡死整个评测进程
```

## 重跑结果

完整 204 条，不再缩范围：

| Arm | n | pass@1 | verify_timeout |
|---|---:|---:|---:|
| SFT | 204 | 18.63% | 0 |
| GRPO s42 | 204 | 21.57% | 0 |
| GRPO s43 | 204 | 22.06% | 0 |
| DAPO s42 | 204 | 22.06% | 1 |
| DAPO s43 | 204 | 26.47% | 0 |

读数：

```text
DAPO 2seed mean 24.26%
GRPO 2seed mean 21.81%
SFT 18.63%
```

## 边界

```text
DAPO s42 有 1 条 verify_timeout，按错误计入
若排除该条，DAPO s42 近似 45/203，不改变量级
held-out 仍只是分布内诊断，不改变 E primary
不能写“DAPO 在 E 上显著”
```

## 旧处理作废

```text
前 96 条 bounded
排除 no99 的 203 条
```

这两个都是挂死期间的临时产物，**不作为最终 held-out 结果**。
