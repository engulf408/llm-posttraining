# 预算冻结（v2.3.8，full 前）

> 本文件是 full 启动前唯一预算口径。旧文档中的 86–114 / 69–91 表为历史未砍上界，不引用。

## 1. 冻结值

```text
full package（不含 gate）：61–79 GPU h
full package（含 gate）：65–85 GPU h
硬上限：100 GPU h
```

## 2. 组成

```text
full 主实验：
  BC / DPO / PPO / GRPO / GRPO+KL0 / GRPO+DS control / DAPO
  主方法 2 seed；控制臂 1 seed
DAPO LOO：4 arms × 1 seed
E 评测：只评一次
Abstention / K12：已有 C 证据，不重复训练
```

## 3. 执行边界

```text
不跑 vLLM
不跑 pass@8（defer）
E 只评一次
gate PASS 只证明链路，不证明方法优越
```

## 4. 停止规则

```text
累计 GPU h > 100：停止
gate FAIL：不启动 full
full 出现 NaN/不可恢复：停止并报告
```

## 5. 口径

```text
GPU h = 训练 + 固定评测
不含数据下载/环境安装
以服务器实际计费/计时为准
```
