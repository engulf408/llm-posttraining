# 最终联合评估：DPO/PPO/GRPO 设计（task-70，零 GPU）

- 评审人：`auditor2`（只读设计/实现；未跑 GPU）
- 时间：2026-12-03 18:34（Asia/Shanghai）
- 对象：v2.3 current、PREREG、DPO/PPO/GRPO full/gate configs、`src/train_dpo.py`/`train_ppo.py`/`train_grpo.py`、D1/D1 gate
- 结论：**有条件通过**。三种方法本身配置基本合理；但 **DPO 用 B 全量 pairs、PPO/GRPO 用 B_band**，加上 DPO 的 30% SFT replay / best-checkpoint 选择，会让“DPO vs PPO/GRPO”混入数据分布与配方差异。P0 修完才能把 DPO 放进同一方法主比较。

---

## §0 四维评分

| 维度 | 分数 | 理由 |
|---|---|---|
| 合理性 | **3.5/5** | DPO β/lr/replay/dev/best、PPO ref/KL/G4/GAE/500、GRPO G8/B_band/zero-var/KL 都基本合理；扣分在 DPO 数据分布与额外 replay。 |
| 完整性 | **4/5** | 同 A2/同 verifier/同 E、D1 early stop、gate/PREREG 已闭环；缺 DPO-B_band 对照/明确标注。 |
| 创新性 | **2.5/5** | 方法对照/工程适配，不是新算法；表述已收窄。 |
| 可行性 | **3.5/5** | 预算/步数可执行；PPO 500 与 DPO 300 的 token/时间需实测。 |
| **综合** | **3.5/5** | 有条件通过；DPO 混入 prompt 分布是核心 P0。 |

---

## §1 DPO 设计

### 1.1 合理部分

- **配对**：`dpo_pairs_06b.jsonl` 为 B 上 A2 自采样、format-matched 的 chosen/rejected；符合 DPO 离线偏好数据定义。
- **β/lr**：β=0.3、lr=5e-6、低 lr + 较大 β，对应旧 DPO 掉点的修正方向；合理。
- **SFT replay**：30% A 数据，`sft_replay_batch=1`；用于防遗忘；方向合理。
- **D1 dev/早停**：D1 150 题、dev_max_new_tokens=512、每 25 步、patience 3、best_path；修复了 256 截断 bug；合理。
- **best checkpoint**：gate/评测用 `best`，避免 final 早停后较差；合理。
- **gate**：DPO gate 判据用 dev 512、margin/acc 非退化、best_path；合理。

### 1.2 P0：DPO 与 PPO/GRPO 的 prompt 分布不一致

- DPO full：`pairs` 来自 **B 全量**（5,000 prompts × k=8 采样构对，2,655 对）。
- PPO/GRPO/DAPO full：`data=B_band.jsonl`（N1 0.2–0.8 过滤后的 prompt）。
- 结果：**DPO 见过全量 B（含全对/全错难易题），PPO/GRPO 只看 B_band**；“DPO vs PPO/GRPO”同时改变方法 + prompt 分布 + 难度；RQ 不能归因到方法。
- **修（二选一）**：
  1. **主口径 DPO pairs 仅取 B_band prompts**（推荐；与 PPO/GRPO 同题池；重新构对/过滤，成本低）；
  2. 保留 B 全量 DPO，但**不把 DPO 放进方法主比较**，只作“不同数据条件”的单独 baseline；报告写明。
- 若用 B_band 后 pairs 太少，可降 k 或扩 B_band；但不能用全量 B 冒充同分布。

### 1.3 P1：DPO 额外 SFT replay / best-checkpoint

- DPO 有 30% A replay，PPO/GRPO 无 replay；若 DPO 更好，不能排除 replay 的贡献；建议报告 DPO-no-replay 诊断或写明“DPO 配方含 replay，不是等数据对比”。
- DPO 用 best checkpoint，PPO/GRPO 用 final；建议主表同时报 DPO final 作 secondary，或说明 early-stop 是 DPO 配方的一部分。
- DPO 300 步 vs PPO 500/GRPO 250；equal-token 以生成 token 计，训练 token 不同；报告 actual tokens/steps。

---

## §2 PPO 设计

**合理**：
- `group_size=4`、`ref/KL=0.02`、GAE、value head、eval rollout、`max_steps=500`；gate 要求 reward/EOS/KL 上界/clipfrac 上界/NaN，EV 诊断；PPO 500 步是为近似 equal generated-token（G=4 vs GRPO/DAPO G=8，250 步）。
- 同 A2 起点、同 B_band、同 verifier、同 E；方向正确。

**P1/注意**：
- PPO 500 步是**近似等 token**，不是精确等算力；报告 actual tokens/wall-clock。
- PPO gate 不要求超 SFT；PPO D1 0.12<SFT 0.173，报告只能写“gate 链路通过、学习信号弱”，full 作为 baseline，不能写“PPO 有效”。
- PPO value head 冷启动/EV 负；gate 已把 EV 当诊断；full 报告需列 value loss/EV。
- PPO 500 步预算需实测；若超 40h，按 PREREG 用 250 步 + actual token secondary，不静默改 primary。

---

## §3 GRPO 设计

**合理**：
- G=8、B_band（0.2–0.8）、KL=0.02、clip=0.2、250 步；zero-var 用 pre-filter 统计；gate 有 reward/EOS/zero-var/上界/NaN。
- 与 DAPO 同 B_band/G=8，DS/机制对照成立；GRPO+KL0/DS control 已补。
- 同 A2/verifier/E；公平。

**注意**：
- B_band 本身是 N1 静态难度过滤；报告需说明 DAPO/GRPO 不是全 B 分布，结论只适用于 band 内。
- GRPO zero-var 从旧 0.522 降到 band 后应显著下降；报告 gate/full 的 zero-var、kept/dropped。
- KL=0.02 与 DAPO KL=0 的差异由 GRPO+KL0 控制；GRPO 主 baseline 仍是 KL=0.02，报告不能把 DAPO 优势全归机制。

---

## §4 共同公平性

- **同 A2 起点**：✓。
- **同 verifier**：✓（训练/评测分离）。
- **同 E**：✓；E 只评一次；E_business 固定 500。
- **同 prompt 分布**：❌ 仅 DPO 例外（B 全量 vs B_band）；这是当前唯一会推翻“DPO vs PPO/GRPO”的 P0。
- **同 token 口径**：equal generated-token 主口径；DPO/BC 数据生成计入；PPO 500 近似；报告 actual tokens。
- **同 seed**：主方法 2 seed；DPO/PPO/GRPO 2 seed；控制 1 seed；报告 seed 数。
- **同 D1 选型**：DPO early stop 用 D1；PPO/GRPO fixed steps；D1 不用于 threshold；报告。

---

## §5 P0/P1 汇总

### P0（放进方法主比较前必须修）

1. **DPO prompt 分布**：DPO pairs 仅用 B_band，或把 DPO 标为“全量 B 数据条件”的单独 baseline，不参与 DPO vs PPO/GRPO 同分布比较。

### P1

2. DPO 30% SFT replay 与 PPO/GRPO 不等数据；报告 DPO-no-replay 诊断或明确“DPO 配方含 replay”。
3. DPO best checkpoint vs PPO/GRPO final；主表同时报 DPO final secondary。
4. PPO 500 步近似 equal-token；报告 actual tokens；超预算按 PREREG 250 步 secondary，不静默改 primary。
5. PPO D1<SFT 只作 gate 诊断；full 报告写“baseline，学习信号弱”，不写“有效”。
6. GRPO B_band 结论只适用于 band 内；报告 zero-var/kept/dropped。
7. DPO/PPO/GRPO 的 equal-token ledger 要包含 DPO 数据生成、PPO/GRPO rollout；DPO 训练 token 另列。

---

## §6 结论

**有条件通过**：
- DPO 的配对/β/lr/replay/D1 dev 512/早停/best、PPO 的 ref/KL/G4/GAE/500、GRPO 的 G8/B_band/zero-var/KL 都基本合理；
- **唯一核心混杂是 DPO 用 B 全量 pairs、PPO/GRPO 用 B_band**；修复（DPO pairs 过滤到 B_band）或明确 DPO 为单独数据条件后，三种方法才真正同分布可比。
- P1 是 replay/best/PPO 500/B_band 报告口径，不推翻设计，但影响解释。

> 一句话：DPO/PPO/GRPO 的单方法配方都合理；**DPO 的 prompt 分布与 PPO/GRPO 不同**是当前最会让“方法差异”变成“数据差异”的 P0；把 DPO pairs 收到 B_band 或把 DPO 降为单独 baseline，即可通过。
