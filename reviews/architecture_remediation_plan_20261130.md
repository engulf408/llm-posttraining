# 目录结构整改方案（基于架构审计 + 用户要求）

> 用户要求：几个项目之间有递进关系，但**成项要尽量分开**；现在 4090/A100 实验已结束，先汇总数据，再提出本地目录整改方案。
> 依据：`reviews/architecture_audit_20261130-1503_three_projects.md`（P0×3 / P1×8 / P2×10）。
> 本文件只提出方案，**不执行移动/重命名**；执行前需用户确认。

## 0. 现状判断

- `projects/archive` 不是第三个活跃项目，只是历史归档；实际是 **2 个活跃项目 + 1 个归档区**。
- 两个活跃项目都有 `configs/src/scripts/data/outputs/results/reports`，但：
  - 入口文档过期；
  - 根目录有临时脚本；
  - project2 有 `server_artifacts/`、`.run/`、`.idea/`、`reports` 与根 `reviews` 混用；
  - 服务器原始证据未回传；
  - 部分路径硬编码 `/workspace` 或本机路径；
  - 测试依赖项目 1 的 gitignored 数据。
- 根目录当前还残留 `.idea/`、`docs/`、`reviews/`、临时脚本（已移出）。

## 1. 目标结构（推荐：B-lite，分项但不动大数据）

```text
大模型后训练实习/
├─ README.md                     # 工作区索引：项目列表 + 当前状态 + 入口
├─ TEAM.md                       # 团队/分工
├─ docs/                         # 跨项目共享：design/current、FROZEN、roadmap
│  ├─ design/current/
│  └─ roadmap/
├─ projects/
│  ├─ sft-peft-lab/              # 项目 1（独立）
│  │  ├─ README.md
│  │  ├─ requirements.txt
│  │  ├─ configs/
│  │  ├─ src/ scripts/ tests/
│  │  ├─ data/                   # 项目 1 自己的数据
│  │  ├─ outputs/ results/
│  │  ├─ reports/                # 项目 1 报告 + INDEX
│  │  └─ artifacts/              # 项目级归档（可选）
│  ├─ project2-posttrain/        # 项目 2（独立）
│  │  ├─ README.md
│  │  ├─ requirements.txt
│  │  ├─ configs/{phase_a,p3,p4,local,server}/
│  │  ├─ src/ scripts/ tests/
│  │  ├─ data/
│  │  ├─ outputs/ results/
│  │  ├─ reports/                # P0/P1/P3/P4/P5/最终报告 + INDEX
│  │  └─ artifacts/{local,server}/
│  └─ archive/                   # 只读历史（不改）
├─ reviews/                      # 只放跨项目审计；项目级审计放各项目 reports/audits
│  ├─ INDEX.md
│  └─ 跨项目审计...
├─ .gitignore                    # 凭据/大产物/.idea/server_artifacts 原始件
└─ (临时脚本不得放根目录)
```

原则：
- **项目 1/2 的 outputs/results/reports 不互相引用**；跨项目结论放根 `docs/` 或各自报告。
- 服务器证据放 `projects/project2-posttrain/artifacts/server/`（或 `server_artifacts/` 保留但只在项目 2 内），不散落到根。
- 根 `reviews/` 只做跨项目审计；项目 2 的 P0 审计可移/链接到 `project2/reports/audits/`。
- `archive/` 只读，不参与主线索引。
- 所有入口文档必须与真实进度一致；不再出现“P0 未启动”。

## 2. 分阶段执行（推荐顺序）

### 阶段 0：安全/卫生（30 分钟，无需确认即可做）
1. 根目录临时脚本移出/删除（`_start_d1_a100.py` 已移到 `~/.config/compshare/_start_d1_a100.py.bak`）。
2. `.gitignore` 增加 `.idea/`、`.run/`、`server_artifacts/` 原始大文件、`results/local_metrics.jsonl`、凭据文件。
3. 报告中的服务器 IP/敏感信息脱敏（`BUGS_AND_LESSONS.md`、历史审计中出现的公网 IP）。
4. 确认 `grep -r` 不出现 token/密码/私钥。

### 阶段 1：文档/索引同步（1–2h，方案 A）
1. 更新 4 份入口：根 `README.md`、`TEAM.md`、`project2/README.md`、`docs/00_index.md`，写真实状态：
   - 4090 P0–P5 完成；
   - A100 1.7B GRPO 完成：GSM8K 0.7703 / MATH-500 0.526；
   - PPO 失败、DPO 负结果、GRPO 混合结果。
2. `reviews/INDEX.md` 补 P0 4 份审计 + 本轮 architecture audit。
3. 新增 `project2/reports/INDEX.md`：P0/P1/P3/P4/P5/最终报告入口。
4. 新增 `project2/requirements.txt`（torch/transformers/peft/datasets/accelerate/vllm 版本说明；区分本地/服务器）。
5. 新增 `configs/README.md`：说明 `phase_a/p3/p4/local/server` 用途与路径约定。
6. 修复 `reports/BUGS_AND_LESSONS.md` 的 IP 脱敏。

### 阶段 2：项目分项（2–4h，方案 B-lite）
1. `project2/server_artifacts/` → `project2/artifacts/server/`；`server_artifacts/a100/` 同迁；保留 `artifacts/local/` 放本地小结果。
2. 项目级审计（P0 round1–3/final）从根 `reviews/` 复制/移动到 `project2/reports/audits/`；根 `reviews/INDEX` 仅保留跨项目索引链接（历史正文不改）。
3. `results/` 分为 `results/aggregated/`（final_summary、P1_P5_summary）与 `results/raw/`（eval json；可选回传）；`local_metrics.jsonl` 放 `results/local/`。
4. 路径参数化（可选）：`configs/{local,server}` 明确分离；`configs/phase_a` 的 `/workspace` 只给服务器；本地配置只用 `configs/local`；脚本从 env/config 读根路径，不写死 `/workspace`。
5. 数据 canonical 命名：A–H 与 MATH-*/TUNE-* 二选一；若保留别名，在 `data/README` 说明是硬链接，避免跨机复制误解。
6. `tests/test_verifiers.py` 等项目 2 测试：把项目 1 的小样本复制到 `project2/data/fixtures/` 并入库（或显式 skip），确保新机器 pytest 不依赖项目 1 的 gitignored 数据。

### 阶段 3：不做的事（避免过度重排）
- 不移动项目 1 的代码/数据；
- 不改 `docs/design/current`、`FROZEN`；
- 不改 reviews 历史报告正文（只加索引/链接）；
- 不动 archive（只读）；
- 不为了目录好看重写全部路径；先保证文档/索引/证据可追溯。

## 3. 需要用户确认的点

1. **采用方案 A 还是 B-lite？** 推荐：阶段 0+1 立即做，阶段 2 在你看过索引后做。
2. **仓库是否公开？** 若公开，建议 IP 脱敏 + 临时脚本移出；历史 commit 含 IP 是否要重写历史（高风险，默认不改）。
3. **服务器原始 eval json/preds 是否回传？** 建议至少回传 `summary/final` 与 P4/A100 的关键 json；全量 preds 可选（占空间）。
4. **项目 2 审计报告放哪？** 建议 `project2/reports/audits/`，根 `reviews/` 只做跨项目索引；历史正文不搬只复制/链接。
5. **阶段名是否统一？** 报告现有 `P0/P1_P5`；建议保留名称，另加 `reports/INDEX.md` 映射，不强行改 S0–S6。

## 4. 最小可执行清单（若只让我做一档）

若只选“最小改动”（推荐先做）：
- [ ] 更新 4 份入口文档；
- [ ] `reviews/INDEX.md` + `project2/reports/INDEX.md`；
- [ ] `.gitignore`（.idea/.run/server raw/local metrics）；
- [ ] IP 脱敏；
- [ ] `project2/requirements.txt`；
- [ ] 把 A100/最终结果汇总进 `reports/FINAL_RESULTS_20261130.md`（已完成）。
