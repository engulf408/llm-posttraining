from pathlib import Path
p = Path(r"docs/项目2.0_PlanB3c_逻辑驱动_100h_v2.md")
t = p.read_text(encoding="utf-8")
fixes = [
 ("- A6/A6′ 用**同 token 预算（≈2M，P0 实测）**", "- A6/A6′ 用**同 token 预算（≈2M，P0 实测，±1%）**"),
 ("| A6 | LoRA r16 | GSM8K token 对齐（≈2M） | 1–1.5h |",
  "| A6 | LoRA r16 | GSM8K 自然 token（P0 实测，约 2M；**不重复到 A1 的 12–27M**） | 1–1.5h |"),
 ("| **A6′** | LoRA r16 | **OT3 子采样 ≈2M（同 A6 token 预算）** | 1–1.5h |",
  "| **A6′** | LoRA r16 | **OT3 子采样到 A6 同 token 预算（±1%，P0 写死 prompt 数/长度/epochs）** | 1–1.5h |"),
 ("- A1 vs A6′：同数据源（OT3）→ token 量差异；",
  "- A1 vs A6′：同数据源（OT3）→ **token 量 + 子采样/多样性差异**；报告写\"token+子采样\"，不写纯 token 因果；"),
 ("- **A6/A6′ 同 token 预算（≈2M，P0 实测）**；", "- **A6/A6′ 同 token 预算（≈2M，P0 实测 ±1%；A6 用 GSM8K 自然 token，不重复到 12–27M）**；"),
 ("5. **1.7B GRPO**：4090 OOM → A100；>13h → 只评 GSM8K/减 benchmark；仍超 → 砍 GRPO，保留 1.7B DPO，报告\"在线方法未完成\"；",
  "5. **1.7B DPO**：自采样+训练 >7h → 只评 GSM8K/减 pairs（保持 ≤7h）；**1.7B GRPO**：4090 OOM → A100；>13h → 只评 GSM8K/减 benchmark；仍超 → 砍 GRPO，保留 1.7B DPO，报告\"在线方法未完成\"；"),
 ("- 1.7B：D1 / D1-DPO / D1-GRPO 的 GSM8K（pass@1，含在 P4）；",
  "- 1.7B：D1 / D1-DPO / D1-GRPO 的 **GSM8K（pass@1，含在 P4）**；RQ3 限定\"GSM8K 单基准规模观察\"，不写\"与 0.6B 主表一致\"；若 P4 实测 ≤19h，可加 MATH-500（+1–1.5h）；"),
 ("- N1：先测 pass rate，只留 0.2–0.8 band（1.5–2h）；",
  "- N1：先测 pass rate，只留 0.2–0.8 band（1.5–2h）；band 按 0.6B 测；**1.7B D1 在 1k prompt 的 pass rate/zero-var 只统计、不改题池**；"),
 ("6. **QLoRA**：显存降幅 <30% 或精度下降 >2×MDE → 写\"不适合本设定\"；",
  "6. **QLoRA**：A4 vs A1 是\"4-bit 训练+推理整体\"对比，不是纯训练量化消融；显存降幅 <30% 或精度下降 >2×MDE → 写\"不适合本设定\"；"),
 ("\"0.6B 上先做 PEFT 选型，并用 A6/A6′ 把'数据质量 vs token 量'拆开；再做 DPO/GRPO/PPO+BC 的机制与归因；最后在 1.7B 上，用各自模型自采样的数据比较 DPO 与 GRPO 的规模表现，QLoRA 单独回答显存替代问题。每个臂都有对照、MDE 和失败分析；不做的实验也说明理由。\"",
  "\"0.6B PEFT 选型 + A6/A6′ 数据/token 2×2 + 0.6B DPO/GRPO/PPO+BC 机制/归因 + 1.7B DPO/GRPO GSM8K 规模观察 + QLoRA 显存替代；每个臂都有对照、MDE 和失败分析，不做的实验说明理由；1.7B 不宣称完整 RLHF 矩阵。\""),
]
for old, new in fixes:
    n = t.count(old)
    if n != 1:
        raise SystemExit(f"[FAIL] hit {n}: {old[:60]!r}")
    t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("OK")
