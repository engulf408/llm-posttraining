from pathlib import Path
p = Path(r"docs/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.3.md")
t = p.read_text(encoding="utf-8")
fixes = [
 ("| N1 | rollout max_new_tokens=512 与 SFT 1024/avg 600–900 冲突 | §3.1 改 `max_new_tokens=1024`（与 SFT max_len 一致）；P0 用同配置实测 L，重算等样本预算/成本/gate |",
  "| N1 | rollout max_new_tokens=512 与 SFT 1024/avg 600–900 冲突 | §3.1 改 `max_new_tokens=1024`（与 SFT max_len 一致）；**N1 阶段**用同配置实测 L，重算等样本预算/成本/gate |"),
 ("| N3 | N1 依赖已选 SFT、不能在 W1 P0；成本未入预算 | §3.4 N1 改到 **selection 后、Phase B 前（W3 初）**；§5 预算加 **2.3–2.6h**；小计 **48.3–65.6h ×1.2 = 58–79h ≤80h** |",
  "| N3 | N1 依赖已选 SFT、不能在 W1 P0；成本未入预算 | §3.4 N1 改到 **selection 后、Phase B 前（W3 初）**；v0.5.3 按 L=600–900 重算为 **vLLM ≈1.5–2h**，小计 **46.5–65h ×1.2 = 56–78h ≤80h** |"),
 ("| **小计（1.2 余量已含 N1/seed；HF fallback 需砍 A6′/A2）** | **46.5–65h ×1.2 = 56–78h ≤80h**；成本 ≤¥400（预计 ¥72–150） |",
  "| **小计（1.2 余量已含 N1/seed；HF fallback 需砍 A6′/A2）** | **46.5–65h ×1.2 = 56–78h ≤80h**；成本 ≤¥400（预计 ¥72–150） |\n\n- **注**：A6′ 计入时小计 47.5–66.5h ×1.2 = 57–79.8h ≤80h；seed 的 SFT 若实测到 4h，极端上界约 81h——P0 实测后确认，并保留\"砍 A6′/A2\"止损。"),
 ("- **N1 预注册（恢复，静态数据筛选，不越 C1）**：**在 selection 选出最优 SFT 之后、Phase B 之前（W3 初）**执行——用该 SFT 对候选池 3–5k 两阶段采样",
  "- **N1 预注册（恢复，静态数据筛选，不越 C1）**：**在 selection 选出最优 SFT 之后、Phase B 之前（W3 初）**执行——用该 SFT 对候选池 3–5k 两阶段采样"),
 ("**较易 DeepMath**预注册为 difficulty ≤5 档；只保留 pass rate **0.2–0.8 band** 的 1k prompt",
  "**较易 DeepMath**预注册为 difficulty ≤5 档；若 selection 选中 **A3 DoRA**：先 merge DoRA→base 再 vLLM（或走 HF fallback），P0 的 vLLM 冒烟覆盖 LoRA r16/r64 + DoRA merge；HF fallback 的砍组决策点定在 **P0 冒烟失败时、P1 前**；只保留 pass rate **0.2–0.8 band** 的 1k prompt"),
 ("- 报告：原始行/去重题数/每题答案数/五路题数/交集/13-gram（题干、题干+答案两档）。",
  "- 报告：原始行/去重题数/每题答案数/五路题数/交集/13-gram（题干、题干+答案两档）/ **SFT response 截断率**。"),
 ("### 3.3 Phase A 资源表（P0 实测后填精确值）",
  "### 3.3 Phase A 资源表（N1 阶段实测/重跑前填精确值）"),
 ("## 9. 请 auditor2 复审（R1–R6）",
  "## 9. 请 auditor2 复审（R1–R6 + N3）"),
]
for old, new in fixes:
    n = t.count(old)
    if n != 1:
        raise SystemExit(f"[FAIL] hit {n}: {old[:70]!r}")
    t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("OK")
