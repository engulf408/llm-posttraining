from pathlib import Path
p = Path(r"docs/项目2.0_PhaseC_RLAIF与整体架构_v1.5.md")
t = p.read_text(encoding="utf-8")
fixes = [
 ("# 项目 2.0 扩展 v1.5：Phase C（RLHF+RLAIF 混合）+ 整体架构（新增 C3 与 BC 方案）",
  "# 项目 2.0 扩展 v1.6：Phase C（人类/AI/混合偏好数据构建）+ 整体架构（C3/BC 控制化修订）"),
 ("> 状态：**v1.5，按用户要求新增 C3（人类+AI 混合 DPO）并细化 BC 方案；待 auditor2 复审**；用户暂停中，不租卡、不跑 GPU。",
  "> 状态：**v1.6，按 auditor2 v1.5 复审（C3 控制/BC 公平性）修订；待复审**；用户暂停中，不租卡、不跑 GPU。\n> 历史：v1.5 加 C3/BC；v1.6 改叙事为“三种偏好数据构建 pipeline 对照”，写死 BC 配置/两口径，C1′ 纯标签对照可选。"),
 ("| BC-AI（可选） | C0 | C1 的 AI chosen | 继续 SFT，同配置 | 1h（余量才做） |",
  "| BC-AI（可选） | C0 | C1 的 AI chosen | 继续 SFT，同配置 | 1h（仅实测 ≤78h 且不超预算时做） |\n| C1′（可选，纯标签对照） | C0 | 用 J1 重标 **C2 同 prompt/同 response** 的对（同一 response 集合，只换标签源） | 标准 DPO 同配置 | 1–2h（仅实测 ≤78h 且砍一项时做） |"),
 ("- Phase C 不跑 PPO/GRPO；**C1 vs C2 vs C3 是同任务受控对比**（AI 标签 / 人类标签 / 混合标签）；\n- 三档故事仍按\"递进式两个互补实验\"讲，但 **Phase C 内部是同一任务的三标签对比**，可以写\"RLHF vs RLAIF vs 混合\"。",
  "- Phase C 不跑 PPO/GRPO；C1/C2/C3 **同时改变了 prompt 分布（B vs C/D 组）与 response 来源/长度/风格**，因此它们不是“纯标签对照”，而是 **三种偏好数据构建 pipeline 的对照**：\n  ① C1 = AI judge 对 C0 自采样回答标偏好；② C2 = 公开人类偏好（外部回答）；③ C3 = 人类+AI 混合（50:50）；\n- 报告必须列：prompt 来源/组、response 来源、长度/格式分布、**长度匹配子集结果**；结论只写“在本数据构建下 C3 是否优于单源”，**不写“RLHF vs RLAIF vs 混合”的纯标签结论**；\n- **纯标签对照需 C1′（可选）**：用 J1 重标 C2 的同 prompt/同 response，只换标签源；C1′ 只在实测 ≤78h 且砍一项（如 BC-AI）时做；\n- C3 不需要单独 judge/人工校准：复用 C1 的 F 校准 + C2 的人类标签；50:50 比例固定，不做 25/75 敏感性（预算内不做）。"),
 ("- **受控口径**：同起点 C0、同 LoRA 配置、同 chosen 数据（2–3k）、**同优化步数/训练时长（1h 封顶）**；BC 只见过 chosen，DPO 见过 chosen+rejected，因此同时报\"同样本数\"与\"同步数\"两种口径，不混着说；",
  "- **受控口径（v1.6 写死）**：同起点 C0、同 LoRA r16、同 chosen 数据（C2 人类 chosen 2–3k）、max_len 1024；**BC 配置：lr 1e-4（SFT）、batch 8 样本/步、grad_accum 1、steps 250–375（与 DPO 的 8 对/步对齐）、1h 封顶**；\n- **两口径报告**：① 同 chosen 样本（2–3k，1 epoch）；② 同 optimizer 步数（250–375 步，必要时多 epoch）；报告每臂 steps/训练 tokens/前向序列数/GPU-min；可选 BC-token-matched（2 epochs）副表；\n- BC 只见过 chosen，DPO 见过 chosen+rejected——两口径分开报，不混着说；"),
 ("| W5 | Phase C（C1/C2/BC）+ Phase B/C 评测 |",
  "| W5 | Phase C（C1/C2/C3/BC；C1′/BC-AI 仅在余量）+ Phase B/C 评测 |"),
 ("- **故事**：Phase B 是\"数学规则 reward 的 RLHF 对比\"；Phase C 是\"通用 helpfulness 的 RLAIF pilot\"；**两个互补实验**，C1 vs C2 是同任务受控，三档只作递进叙事；不写\"同任务三档对比\"。",
  "- **故事**：Phase B 是\"数学规则 reward 的 RLHF 对比\"；Phase C 是\"通用 helpfulness 的偏好数据构建对照\"（C1 AI 标签 / C2 人类标签 / C3 混合；C1′ 可选纯标签对照；BC 归因）；**两个互补实验**；不写\"同任务纯标签三档对比\"（除非做了 C1′），不写\"RLHF vs RLAIF 排名\"。"),
 ("| 结论边界 | 同任务三标签对比（RLHF/RLAIF/混合）可写；BC 只作归因对照，不宣称「新方法」 |",
  "| 结论边界 | 三种“偏好数据构建 pipeline”对照可写（C1/C2/C3，报告 prompt/response 来源+长度匹配子集）；纯标签对照需 C1′；BC 只作归因对照，不宣称「新方法」 |"),
]
for old, new in fixes:
    n = t.count(old)
    if n != 1:
        raise SystemExit(f"[FAIL] hit {n}: {old[:70]!r}")
    t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("OK")
