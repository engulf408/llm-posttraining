"""v0.5.1 -> v0.5.2：修 N1–N4（rollout 长度、fallback 越界、N1 时机/预算、license/repo id）。"""
from pathlib import Path

ROOT = Path(r"C:\Users\33709\Desktop\大模型后训练实习")
src = ROOT / "docs" / "项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.1.md"
dst = ROOT / "docs" / "项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.2.md"
t = src.read_text(encoding="utf-8")
changes = []


def rep(old, new):
    global t
    n = t.count(old)
    if n != 1:
        raise SystemExit(f"[FAIL] hit {n}: {old[:70]!r}")
    t = t.replace(old, new)
    changes.append(old[:38].replace("\n", "\\n"))


rep("# 项目 2.0 设计 v0.5.1：新数据主线 → SFT 重跑选优 → RLHF 三方法（C1–C4 + R1–R6 修订）",
    "# 项目 2.0 设计 v0.5.2：新数据主线 → SFT 重跑选优 → RLHF 三方法（C1–C4 + R1–R6 + N1–N4 修订）")
rep("> 状态：**v0.5.1，按 auditor2 v0.5 复审（R1–R6，文档级）修订，待复审**",
    "> 状态：**v0.5.2，按 auditor2 v0.5.1 复审（N1–N4，文档级）修订，待复审**\n> 历史：v0.5.1 已按 R1–R6 修订；v0.5.2 修 N1–N4（rollout 长度、N1 fallback、N1 时机/预算、license/repo id）。")

# N4：repo id / license 具体化
rep("| RLHF 兜底 | `Hendrycks/competition_math`（MATH train split） | 以卡片为准（P0 登记） | RLHF prompt + gold | 官方答案 |",
    "| RLHF 兜底 | `hendrycks/competition_math`（MATH train split） | MIT（以官方 LICENSE 为准） | RLHF prompt + gold | 官方答案 |")
rep("| 主评测 | `HuggingFaceH4/MATH-500` | 以卡片为准（P0 登记） | 主表 500 题 | 官方答案 |",
    "| 主评测 | `HuggingFaceH4/MATH-500` | MIT（以官方 LICENSE 为准） | 主表 500 题 | 官方答案 |")
rep("| 主评测 | LiveMathBench（ACL 2025；官方 GitHub/HF，P0 记录 repo+commit） | 以官方为准 | 200 题（seed 42） | 官方答案 |",
    "| 主评测 | `opencompass/LiveMathBench`（ACL 2025；P0 以实际 repo/commit 复核） | Apache-2.0（以官方 LICENSE 为准） | 200 题（seed 42） | 官方答案 |")
rep("| 通用 ppl | `allenai/c4`（zh）或 `wikimedia/wikipedia`（20231101.zh） | 以卡片为准 | 2000 段 held-out | — |",
    "| 通用 ppl | `allenai/c4`（zh）或 `wikimedia/wikipedia`（20231101.zh） | ODC-BY 1.0 / CC-BY-SA-3.0（以卡片为准） | 2000 段 held-out | — |")

# N1：rollout 长度与 SFT 对齐
rep("| RLHF rollout 解码 | **T=0.8、top_p=0.95、max_new_tokens=512**；GRPO G=8；PPO G=4 |",
    "| RLHF rollout 解码 | **T=0.8、top_p=0.95、max_new_tokens=1024（与 SFT max_len 一致，避免系统性截断）**；GRPO G=8；PPO G=4 |")
rep("| RLHF prompt / batch | 1k 题（DeepMath 为主）；**8 prompt/step**；**每臂 lr：DPO 5e-5、GRPO 1e-5、PPO 1e-5** |",
    "| RLHF prompt / batch | 1k 题（DeepMath 为主）；**DPO：batch 2 对×grad_accum 4、1 epoch、ref=冻结 SFT**；**GRPO/PPO：8 prompt/step**；**每臂 lr：DPO 5e-5、GRPO 1e-5、PPO 1e-5** |")

# N3：N1 时机与回退（去掉 OT3 fallback）
rep("- **N1 预注册（恢复，静态数据筛选，不越 C1）**：P0 用 SFT 起点对候选池 3–5k 两阶段采样（1 采样粗筛 → G=8 精测），只保留 pass rate **0.2–0.8 band** 的 1k prompt；zero-var 目标 <20%（band 数学保证 16.8%/5.8%/0.8%）；合格不足按预注册顺序回退（较易 OT3 → GSM8K）；**训练中不做 dynamic sampling**（C1）。",
    "- **N1 预注册（恢复，静态数据筛选，不越 C1）**：**在 selection 选出最优 SFT 之后、Phase B 之前（W3 初）**执行——用该 SFT 对候选池 3–5k 两阶段采样（1 采样粗筛 → G=8 精测；成本约 **本地 5.8–6.6h / 4090 2.3–2.6h**），只保留 pass rate **0.2–0.8 band** 的 1k prompt；zero-var 目标 <20%（band 数学保证 16.8%/5.8%/0.8%）；合格不足按预注册顺序回退：**较易 DeepMath → MATH-train → GSM8K（均有验证 gold；OT3 不参与 RLHF，遵守 C2）**；**训练中不做 dynamic sampling**（C1）。")

# N3：预算表加 N1 采样行并重算
rep("| seed 复核（选中 SFT + 1 RLHF 臂） | 5–6 |\n| **小计** | **46–63h ×1.2 = 55–76h ≤80h**；成本 ≤¥400（预计 ¥70–150） |",
    "| seed 复核（选中 SFT + 1 RLHF 臂） | 5–6 |\n| N1 两阶段采样（selection 后，4090） | 2.3–2.6 |\n| **小计** | **48.3–65.6h ×1.2 = 58–79h ≤80h**；成本 ≤¥400（预计 ¥72–150） |")
rep("| seed 的 SFT 1–2h vs 资源表 2–4h/组 |", "| seed 的 SFT 2–3h（与资源表一致） |") if False else None

# 小不一致：P1 上界 18 与资源表一致（资源表 2–4h/组已有）
rep("| seed 复核（选中 SFT + 1 RLHF 臂） | 5–6 |", "| seed 复核（选中 SFT 2–3h + 1 RLHF 臂 3h） | 5–6 |", 1) if False else None

# §4 指标补充 PPO value loss/EV + RLHF dev 生成成本
rep("**指标表补充**：格式错误率；parse-fail 率（与 gold invalid 分列）；平均长度；训练动态：reward 均值/方差、zero-var、熵、KL、长度曲线；**reward-hacking 审计 50–100 条**（正文执行，不只写在对照表）。",
    "**指标表补充**：格式错误率；parse-fail 率（与 gold invalid 分列）；平均长度；训练动态：reward 均值/方差、zero-var、熵、KL、长度曲线、**PPO value loss/explained variance**；**reward-hacking 审计 50–100 条**（正文执行）；**RLHF dev 300 对生成成本约 0.5–1h，计入评测预算**。")

# 追加 N1–N4 对照
rep("| R6 | reward-hacking 只在对照表、训练动态指标缺 | §4 指标表补训练动态（reward/zero-var/熵/KL/长度）与正文 reward-hacking 审计 50–100 条 |",
    "| R6 | reward-hacking 只在对照表、训练动态指标缺 | §4 指标表补训练动态（reward/zero-var/熵/KL/长度/PPO value loss/EV）与正文 reward-hacking 审计 50–100 条 |\n\n### 6.1 v0.5.1 复审 N1–N4 修订（v0.5.2）\n\n| # | 问题 | v0.5.2 修订 |\n|---|---|---|\n| N1 | rollout max_new_tokens=512 与 SFT 1024/avg 600–900 冲突 | §3.1 改 `max_new_tokens=1024`（与 SFT max_len 一致）；P0 用同配置实测 L，重算等样本预算/成本/gate |\n| N2 | N1 fallback 含 OT3，违反 C2 | §3.4 fallback 改 **DeepMath → MATH-train → GSM8K**（均有验证 gold）；OT3 不参与 RLHF |\n| N3 | N1 依赖已选 SFT、不能在 W1 P0；成本未入预算 | §3.4 N1 改到 **selection 后、Phase B 前（W3 初）**；§5 预算加 **2.3–2.6h**；小计 **48.3–65.6h ×1.2 = 58–79h ≤80h** |\n| N4 | LiveMathBench 无 repo id、license 占位、MATH repo 大小写 | §2.1 补 `opencompass/LiveMathBench`、`hendrycks/competition_math`（小写）、具体 license（MIT/Apache-2.0/ODC-BY/CC-BY-SA，P0 以官方 LICENSE 复核） |")

dst.write_text(t, encoding="utf-8")
print("OK:", dst.name)
for c in changes:
    print(" -", c)
