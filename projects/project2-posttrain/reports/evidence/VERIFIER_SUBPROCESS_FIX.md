# 工程说明：verifier 病态样本卡死与 subprocess 修复

## 1. 现象

B_band held-out 204 条评测：

```text
原实现：eval 96/204 后长时间无输出
GPU 0%，CPU 0%
日志 mtime 超过 1h
```

不是模型生成慢；是 verifier 在 CPU 侧卡死。

## 2. 定位

分批诊断：

```text
batch 96–103 中，第 99 条 deepmath-01-015257 卡死
排除后又发现 deepmath-01-018791 卡死
```

`faulthandler` 栈：

```text
sympy/core/exprtools.py
gcd_terms / do
```

结论：

```text
不是单一坏样本
是 sympy/math_verify 对部分病态 LaTeX 缺少硬超时
SIGALRM / --verify-timeout 无法打断
```

## 3. 修复

新增：

```text
src/verify_one.py
src/eval_bench.py --verify-subprocess
```

行为：

```text
每条 pred 的 verify 放入独立 Python 子进程
子进程超时 -> kill
返回 verify_timeout=True
主评测进程不再卡死
```

使用：

```bash
python src/eval_bench.py \
  --verify-subprocess --verify-timeout 5 ...
```

## 4. 结果

完整 204 条重跑：

| Arm | pass@1 | timeout |
|---|---:|---:|
| SFT | 18.63% | 0 |
| GRPO s42 | 21.57% | 0 |
| GRPO s43 | 22.06% | 0 |
| DAPO s42 | 22.06% | 1 |
| DAPO s43 | 26.47% | 0 |

DAPO s42 的 1 条 timeout 按错误计入；不隐藏、不剔除。

## 5. 边界

```text
修复的是评测基础设施，不是模型效果
不能写成“提升模型”
timeout 样本仍影响 pass@1
后续生产化应把 verifier 放进独立服务/队列
```

## 6. 意义

这是本项目最明确的工程交付之一：

> **一个可复现的评测卡死问题，被定位到病态输入 + 缺硬超时，并用子进程隔离修复；完整 204 条因此可跑完。**
