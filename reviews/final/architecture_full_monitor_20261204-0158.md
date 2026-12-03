# Full 运行监控基线：v2.3.9 / HEAD 9cbff17

- 监控人：项目架构师 / architect（task-77 持续工件职责；**只读**、未跑 GPU）
- 时间：2026-12-04 01:58（Asia/Shanghai）
- 快照：`HEAD = 9cbff17`（`docs(rl): record v2.3.9 full launch`，worktree clean）；`launch tag rl-v23.9 = 52badc0`（HEAD 祖先）；gate source tag `rl-v23.8 = 7bfe04f`；gate artifacts commit `22cead7`。
- 启动记录：`projects/project2-posttrain/reports/FULL_LAUNCH_20261204.md`（launch 01:47 CST；PID 1060586；log `/workspace/logs/rl_full/run_rl_full_v239.log`；out `/workspace/outputs/rl_full`）。

## 0. 当前监控结论

**启动 provenance 无异常；full 运行中，尚未见本地 full 工件（服务器侧）。** 需要 Lead/执行侧在关键节点同步 versions/log/marker，我才能持续审计运行期工件；本地无法直接访问 `/workspace`。

## 1. 启动前/启动时工件核验（已通过）

| 项 | 结果 |
|---|---|
| launch tag | `rl-v23.9=52badc0`，是 HEAD 祖先；HEAD 9cbff17 仅追加 `FULL_LAUNCH_20261204.md`，无代码变更 ✅ |
| gate source/artifacts | `rl-v23.8=7bfe04f`；gate artifacts commit 22cead7；gate decision PASS 46/0 ✅ |
| contract | 手工复跑 `check_gate_contract.py` = **GATE_CONTRACT_PASS**（decision/tag/commit/pairs 0866/B_band 04c8） ✅ |
| 启动记录 | full_out/log/PID/launch time、方法/seed、预算、不跑 vLLM/pass@8、E 只评一次均记录 ✅ |
| full 前置 | C_EVAL 14/14、BC adapter 复用、ALL_SEEDS3_DONE、gate PASS、full 目录启动前为空（记录声明） ✅ |
| full 本地工件 | `outputs/rl_full` 本地不存在（服务器侧运行，预期）；VERSIONS `full` 仍 null、runs_index 尚无 full run（待同步） |

## 2. 运行期监控清单（每个同步/里程碑）

1. **tag/commit 不变**：full 必须继续跑 `rl-v23.9=52badc0`；若代码提交前进，必须只是文档/观测，不得改训练脚本；新 commit 不应改变 launch tag。
2. **VERSIONS full block**：启动后应写入 `full`：launch tag/commit 52badc0、PID 1060586、full_out、log、gate source/artifacts commit、methods/seeds；当前为 null → 待同步。
3. **runs_index**：每个 arm/seed 完成后追加 run（17 runs 规则：主方法 4×2、控制 2×1、LOO 4×1、abstention 3；BC 复用不重训；SFT 只评）；当前仅 gate run。
4. **输出目录**：`/workspace/outputs/rl_full` 下各 arm/seed 目录/`train_record.json`/`train_log.jsonl`/`versions.json`（若有）与 log；无旧 v2.3.6/v2.3.7 gate 工件混入。
5. **E marker**：`E_EVAL_DONE` 只能在全部 full 训练/评测完成后出现；若提前出现/提前写 E 结果 → 立即报异常。
6. **数据/pairs**：DPO full 必须用 band pairs 503/sha 0866；PPO/GRPO/DAPO B_band 481/sha 04c8；若运行中出现旧 2655 pairs → 立即报。
7. **seed/控制**：控制臂只跑 seed42；BC 复用（不重训）；主方法 42/43；发现控制臂跑 43/主方法缺 43 → 报。
8. **预算/时长**：记录 actual wall-clock/GPU；异常长/短、进程退出码非 0、日志无进展 → 报。
9. **report/log 同步**：full log 体积大，可先同步 tail/关键 marker；完成后回传 versions/runs_index/train records/aggregate/figures。

## 3. 当前已知待补/风险（P1，非异常）

- VERSIONS `full` 仍为 null；runs_index 无 full 条目（启动记录在单独 md；建议启动后先补 `full` 元数据）。
- 本地无 full 输出/进度文件，无法独立判断 PID 存活、GPU 状态、log 进展；需执行侧定期同步（tail/时间戳/marker）或授权只读访问。
- FULL_LAUNCH 中“full 目录启动前为空/GPU”为启动时声明；本地无 nvidia-smi/目录快照，后续以同步 marker 为准。
- E 尚未评、pass@8/vLLM 未跑；不得写成已完成。

## 4. 结论

- **监控基线已建立；当前无 provenance/工件异常。**
- **需要在每个 arm/阶段同步 versions/runs_index/log tail/marker**；发现 tag 漂移、contract 失效、旧 gate/旧 pairs 混入、E 提前、runs 缺失/超预算，我会立即报告。
- full 未完成前不做 final 项目 sign-off；task-77 保持 in_progress。

## 5. 监控更新（2026-12-04 01:48，provenance 已补）

Lead 已在 commit `6cd16f7`/`0dbe0d0` 补 full launch provenance；本地独立核验：

- `HEAD=0dbe0d0`；`launch tag rl-v23.9` 仍为 `52badc0`（**未移动**）；`rl-v23.8=7bfe04f`；gate artifacts commit `22cead7`；`git diff rl-v23.9..HEAD` **仅 docs/版本记录/评审**，无 `src/scripts/configs` 变更 → full 运行代码仍对应 launch tag ✅。
- `VERSIONS_MANIFEST`：`status=full_running`；`full` 块含 `status=running/launch_tag=rl-v23.9/launch_commit=52badc0/pid=1060586/log/out/results pending`；`git.release_commit=launch_commit=52badc0` ✅。
- `runs_index`：仅一条 `full_launch_v239_52badc0_20261204-0147`（running/PID/log/out/gate source/artifacts）；**无第二次 full_launch 条目 → full 未重启** ✅。
- `FULL_LAUNCH_20261204.md` 与 VERSIONS/runs_index 的 launch time/tag/commit/PID/log/out 一致；gate contract 复跑仍 **GATE_CONTRACT_PASS** ✅。
- 本地无 `outputs/rl_full`（服务器侧运行中，预期）；E marker 未触发；无异常。
- 待处理：worktree 有文档更新未提交（README/PROJECT_STRUCTURE/CURRENT_STATUS 等，非代码）；两份同行评审与本文 untracked。建议 full 期间只提交文档，不移动 launch tag、不改训练代码；文档统一在 full 结果后提交/tag 亦可。

**结论：provenance 更新无异常，full 未重启；继续按 §2 监控 arm/阶段 artifacts、VERSIONS/runs_index、E marker 与 budget。**

### 5.1 文档异常（不影响 full 运行）

- `2026-12-04 01:49`：`python docs/architecture/check_links.py --only-must` = **FAIL（3 MISSING）**，均为 docs 中把服务器路径 `/workspace/logs/rl_full/run_rl_full_v239.log` 写成可被链接检查器解析的 code path：
  - `README.md:16/71`、`projects/project2-posttrain/README.md:6`；
- 影响：仅文档链接检查/最终文档质量，不影响 full 运行/训练代码/工件 provenance；建议把 server log path 改为普通文本/代码块内非链接形式，或在最终文档前修复。
- 当前 HEAD 81aecf2、launch tag `rl-v23.9=52badc0` 未变；worktree 仅 docs 修改，无 src/scripts/configs 变更。
