# 目录可读性检查与修改建议（2026-12-07）

> Phase 3 已完成：`reports/{final,evidence,interview}`、`reviews/{final,evidence}`。
> 本文件只列后续可读性修改，供用户审查；本轮不再移动文件。

## 1. 当前结构

```text
projects/project2-posttrain/
├── reports/
│   ├── INDEX.md
│   ├── CURRENT_STATUS.md
│   ├── final/          4 个最终结论
│   ├── evidence/
│   │   ├── 11 个证据/治理文档
│   │   ├── c/          C-dev 小证据
│   │   ├── gate/
│   │   └── figures/
│   └── interview/
│       ├── PPT_TALK_SCRIPT_V2.md
│       ├── INTERVIEW_QA.md
│       └── ppt_v2/
└── repro/

reviews/
├── INDEX.md
├── final/              8 份当前评审
└── evidence/
    ├── final_results_20261207/
    └── full_monitoring/ 4 个目录
```

## 2. 可读性问题（按优先级）

### P1（已执行）：`reports/evidence/c` 命名不直观

问题：

```text
c/ 里是 C-dev 证据（C_after_gate.log、d1_qwen17b...json）
新人不一定知道 c 是什么
```

建议：

```text
c/ -> c_dev/（已完成）
```

影响：中；需要改 `reports/INDEX`、`reports/evidence/figures` 少量路径。

### P1：`reports/evidence` 顶层文档偏多

当前顶层 11 个文档 + 3 个子目录，仍有一点平铺。

建议二选一：

**A. 只加 README（低风险，推荐）**

```text
reports/evidence/README.md
  一、治理：PREREG / GATE_CRITERIA / BUDGET / VERSIONS
  二、评测：VERIFIER / HOLDOUT / BUGS
  三、数据：DATA_SPLIT / RL_DATA_SPLIT
  四、SFT：SFT_3SEED / EXPERIMENT_DESIGN
  五、子目录：gate/ figures/ c/
```

**B. 再分子目录（高成本）**

```text
evidence/
  governance/
  evaluation/
  data/
  sft/
  gate/
  figures/
  c/
```

建议先做 A；B 等仓库长期维护时再做。

### P1：`docs/design/current` 里混有历史/未执行文档

当前 5 份：

```text
v2.3 RL 方案              # 真正最终执行版本
PlanB3c 主方案            # SFT 阶段
PlanB3c 调参协议 v4       # SFT 阶段
v2.2 完整方案             # 历史基线
PhaseC RLAIF v1.6         # Tier-2，未执行
```

建议：

```text
docs/design/current/
  v2.3 + PlanB3c + tuning v4

docs/design/history/
  v2.2

docs/design/tier2/
  PhaseC v1.6
```

收益：`current/` 真正只表示“最终执行口径”。

风险：需要同步 `FROZEN.md`；不建议在冻结文档上原地改，需新建说明或用户确认。

### P2：根 README 还保留 2026-11-30 旧结果表

问题：

```text
根 README 有“历史批次”表
和最终 E macro 表不是同一口径
面试官可能误读
```

建议：

```text
旧表移入 docs/history/old_batch_20261130.md
根 README 只留最终三行 + 链接
```

### P2：`reviews/evidence` 缺 README

建议增加：

```text
reviews/evidence/README.md
  final_results_20261207/  # E/held-out/passk/abstention/1.7B
  full_monitoring/         # PPO/E/LOO raw
```

### P2：`reports/interview` 缺 README

建议增加：

```text
reports/interview/README.md
  先看 PPT_TALK_SCRIPT_V2
  再开 ppt_v2/...
  追问看 INTERVIEW_QA
```

### P2：`projects/project2-posttrain/artifacts/server` 旧运行产物

当前仍有旧 adapter/eval 工件。

建议：

```text
非当前证据的旧 artifact 移到外部 archive
或只保留 artifacts/MANIFEST.md + 小型索引
```

---

## 3. 建议执行顺序

```text
P1-A：reports/evidence/README.md
P1-B：reviews/evidence/README.md + reports/interview/README.md
P1-C：reports/evidence/c -> c_dev
P2-A：docs/design 历史/未执行分层
P2-B：根 README 旧表移历史
P2-C：artifacts/server 归档
```

---

## 4. 判断

```text
当前目录已经可读：
  final 先看
  evidence 查证据
  interview 做汇报
  reviews/final + reviews/evidence 分开

不建议马上做 P1-C / P2-A：
  收益是“更漂亮”，成本是又一轮链接迁移
  等公开维护/长期迭代时再做
```

本轮建议只做：

```text
reports/evidence/README.md
reviews/evidence/README.md
reports/interview/README.md
```

这三个是纯新增导航，不影响链接。
