# 团队协作规则（2026-12-07 FINAL）

> 工作区：本仓库根目录。公开仓库 `engulf408/llm-posttraining`，按公开作品集维护。
> 项目 1 / 项目 2 成项分开；根目录只放共享内容。

## 角色

| 角色 | 职责 |
|---|---|
| Lead | 项目主线：实验、代码、报告、最终交付 |
| Auditor | 独立核对代码/结果/结论/文档 |
| Auditor2 | 设计/统计/公平性评审 |
| Auditor3 | 重大版本/gate/full 二次确认 |
| Architect | 目录、索引、链接、归档治理 |
| Doc Maintainer | README/CURRENT_STATUS/INDEX 与归档维护 |

## 审核闭环

```text
Lead 完成一个可验收批次
→ Auditor 审计
→ 通过：完成
→ 不通过/有条件：Lead 修复
→ Auditor 复审
→ 直到通过
```

审计报告必须写：

```text
结论：通过 / 有条件通过 / 不通过
阻塞项：文件:行 + 期望结果
独立核对：重算了什么、结果是否一致
```

## 写权限

```text
Auditor/Auditor2/Auditor3：只读；只写 reviews/final/ 报告
Architect：目录/索引/链接/归档；不改实验内容
Doc Maintainer：文档/索引/归档；不改代码/数据
Lead：全部交付写入与 git commit
```

## 当前状态（2026-12-07 FINAL）

```text
项目 1：已完成、只读
项目 2：已完成
E primary：DAPO 40.84 / GRPO 40.62
Δ = GRPO − DAPO = -0.22pp（DAPO 高 0.22pp），CI 跨 0，不显著
B_band held-out：描述性提升，未迁移到 E
决策：不上线 DAPO
```

当前入口：

```text
README.md
docs/00_index.md
projects/project2-posttrain/reports/CURRENT_STATUS.md
reviews/INDEX.md
```

## 文档维护

1. 只维护当前入口 + 最终证据；
2. S 级证据不删除：
   `projects/project2-posttrain/reports/evidence/PREREGISTRATION_RL_20261202.md`、`docs/design/FROZEN.md`、`projects/project2-posttrain/reports/evidence/gate/`、`projects/project2-posttrain/reports/evidence/`、`reviews/evidence/final_results_20261207/`
3. 旧版本只归档，不删除；
4. 每次整理后跑：

```bash
python docs/architecture/check_links.py
```

必须 PASS。

## 归档规则

```text
归档位置：C:\Users\33709\Desktop\大模型后训练实习_archive_20261207
旧设计 / 旧审计 / 旧 gate FAIL / 旧监控 / 旧 PPT
```

归档不进入当前入口，不作为结论依据。

## 公开仓库纪律

- 凭据/私钥/.env 不入库；
- 服务器原始大件不入库；
- 提交前检查 `git status`、`check_links`、`pytest tests -q`。
