# Full 启动即时审计（task-75 持续审计，2026-12-04 01:50）

- 审核人：审核智能体 auditor（只读；未跑 GPU）
- 快照：HEAD `9cbff17`；tag `rl-v23.9` target `52badc0`；`rl-v23.8`=7bfe04f；git clean
- 状态：full 已启动（PID 1060586，log `/workspace/logs/rl_full/run_rl_full_v239.log`，out `/workspace/outputs/rl_full`），本地无 full 结果；full 不得据此写 DAPO 显著
- 结论：启动前置/闸门本身 PASS，但 **发现 full launch provenance 不一致（P0）**，需在结果/最终 sign-off 前修正；不影响正在运行的进程，但影响审计追溯。

## 0. 已核
- `FULL_LAUNCH_20261204.md` 记录：launch tag `rl-v23.9=52badc0`、gate source `rl-v23.8=7bfe04f`、gate artifacts commit `22cead7`、PID/日志/out、BC reuse、DPO/PPO/GRPO/DAPO 2 seed、控制 1 seed、LOO/E；`check_gate_contract PASS`、C 14/14、full out 启动前为空。
- `reports/gate/gate_decision.json` PASS 46/0；top-level versions tag rl-v23.8/commit 7bfe04f、pairs band sha0866、B_band sha04c8；contract PASS。
- tags：`rl-v23.9` annotated target `52badc0`；`rl-v23.8=7bfe04f`；gate artifacts commit `22cead7`。
- 本地 `outputs/rl_full` 为空（full 在 server）；未写任何 DAPO 结果。

## 1. P0：VERSIONS 的 full launch provenance 不一致

`reports/VERSIONS_MANIFEST.json` 当前：
```text
release_tag = rl-v23.9
release_commit = 22cead7   ← gate artifacts commit，不是 launch tag target
tag_target = 7bfe04f       ← gate source，不是 launch tag target
```
而 `rl-v23.9` 实际 target 是 **52badc0**（`git tag --points-at 52badc0`；`FULL_LAUNCH` 也写 launch tag=52badc0）。因此：
- machine-readable VERSIONS 没有任何字段等于 52badc0；
- 无法从 VERSIONS 证明 full 是从 launch tag 52badc0 启动的；
- 这会在 full 结果/final sign-off 时造成 provenance 断链。

期望（零 GPU 元数据修正，不需要重启 full）：
```text
release_tag / launch_tag = rl-v23.9
launch_commit = 52badc0
gate_source_tag = rl-v23.8 / gate_source_commit = 7bfe04f
gate_artifacts_commit = 22cead7
```
保留 `FULL_LAUNCH` 的 launch tag 记录；full 输出/最终报告引用三者的明确关系。

## 2. P1

1. **runs_index 尚无 full launch 条目**：当前只有两次 gate run；建议追加 `full_launch` run_id（launch tag 52badc0、PID 1060586、log/out、gate run_id），full 完成后再追加各方法 runs。
2. `run_rl_full.sh` 是否把 launch tag/gate source/commit 写入每个 run 目录/versions 需确认；若未写，全靠 `FULL_LAUNCH` 文档且缺乏机器可读。
3. raw full log 在 server；本地不可验证；监控时定期记录 tail/PID/GPU，但不要拉取用户数据。
4. gate source 与 launch tag 不同（v2.3.8 gate → v2.3.9 launch）：full 报告必须写清，不得把 gate 工件 commit 当成 launch commit。
5. full 未出结果：不写 DAPO 显著；gate PASS 只证明链路；PPO 弱/截断偏高仍在 full 报告中说明。

## 3. 监控清单

- 每个 method/seed/control 的启动/完成/PID、OOM/NaN、train_record 生成；
- 检查 DPO/PPO/GRPO/DAPO 是否都使用 B_band；BC reuse 是否只评一次；
- E 只在 full 结束后评一次；LOO 4 臂×1 seed、abstention 不在 full 期间抢 GPU；
- full 结束前不写 DAPO 结论；最终 sign-off 需 full 结果+CI/MDE。

**当前：full 运行中，P0 为 VERSIONS launch provenance 元数据断链；修 metadata 不中断 full；未跑 GPU。task-75 保持 in_progress。**
