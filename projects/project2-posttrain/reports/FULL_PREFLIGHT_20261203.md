# Full Preflight（2026-12-03）

> 范围：Tier-1 0.6B full 启动前检查  
> 结论：**READY（技术侧）；仅剩 final sign-off / 启动授权**  
> 当前未启动 full，GPU 空闲。

## 1. 已通过

| 检查 | 结果 |
|---|---|
| gate_decision | **PASS**（40 checks / 0 failed，2026-12-03 16:52 CST） |
| C dev 14/14 | **完成**；`d1_qwen17b_lora_r16_seed44_C` pass@1=13.33%，format=52.67%，verify_timeouts=0 |
| B_band | 481 行 |
| DPO pairs | 2,655 行 |
| D1 / D2 | 150 / 150 |
| K12_calib | 200 |
| E_business | 500 |
| E_gsm8k / E_math500 / E_gsmsymbolic / E_livemathbench | 1319 / 500 / 500 / 200 |
| F PPL | 2000 |
| A2 SFT adapter | 存在，`adapter_config.json` 存在 |
| BC 复用 adapter | `/workspace/outputs/p3_bc_06b` 存在 |
| E 评测 marker | 未触发（E 还没评） |
| full 输出目录 | 不存在（无旧结果混用） |
| GPU | 空闲，1 MiB / 0% |
| 数据文件 | 无缺项 |

## 2. 阻塞项

### P0-1：vLLM / pass@8 已从 full 移除（用户 2026-12-03 决定）

- 本次 full **不使用 vLLM**，统一 HF；
- **pass@8 移出 full 主计划**，后续单独补，不阻塞本次 full；
- `run_rl_eval.sh` 已删除 vLLM/pass@8 分支；LOO 的 optional pass@8 也删除；
- 因此之前“vLLM 未验证”的阻塞项关闭，但不得写成 pass@8 已完成。

### P0-2：final sign-off / 启动授权未完成

Gate PASS + C 完成只满足“可以进入 full 的技术条件”，还需要：

```text
团队 final sign-off
用户确认启动 full
```

当前没有 final sign-off 记录，也没有启动 full。技术 preflight 已就绪，只差授权。

## 3. 非阻塞但建议

1. `bc_06b.jsonl` 不存在，但 `BC_REUSE=1` 复用 `/workspace/outputs/p3_bc_06b`；需确认旧 BC 协议与 v2.3 一致。
2. `run_rl_full.sh` 会通过 sed 写 temp config 的 save_dir；需实际 dry-run 验证路径。
3. `run_rl_eval.sh` 的 `pass@8` 应改为 `PASS8_REQUIRED`，不能在 full 结束后才 WARN。
4. `VERSIONS_MANIFEST` 的服务器侧 sha 需要在 full 前回填。
5. 预算按 gate 实测 step time 重算：
   - DPO 100 步约 90min（含 dev）
   - PPO 40 步约 20min
   - GRPO 40 步约 21min
   - DAPO 40 步约 27min
   - full 2 seed + LOO + abstention 仍需 65–85h 量级。

## 4. 结论

```text
技术数据：READY
gate：PASS
C：DONE
pass@8：已移出 full 范围（不阻塞）
final sign-off：BLOCKED
full：未启动
```

> **技术 preflight 已通过；full 未启动，只差 final sign-off / 用户启动授权。**
