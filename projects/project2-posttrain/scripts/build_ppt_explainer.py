"""Build a 23-page technical explainer for project 2.

Covers:
  data landscape, 4 benchmark characteristics + real samples,
  experiment-to-data mapping, DPO pair construction,
  DPO/PPO/GRPO/DAPO principles and project usage,
  results discussion, LOO, decision, reproduction.

Output:
  projects/project2-posttrain/reports/ppt_explainer/项目2_后训练项目全解_20261208.pptx
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[3]
PROJ = ROOT / "projects" / "project2-posttrain"
FIG = PROJ / "reports" / "interview" / "ppt_v2" / "figures"
OUT = PROJ / "reports" / "ppt_explainer"
OUT.mkdir(parents=True, exist_ok=True)
PPT = OUT / "项目2_后训练项目全解_20261208.pptx"

INK = RGBColor(0x0F, 0x17, 0x2A)
INK2 = RGBColor(0x33, 0x41, 0x55)
MUTED = RGBColor(0x6B, 0x72, 0x80)
TEAL = RGBColor(0x0F, 0x76, 0x6E)
AMBER = RGBColor(0xB4, 0x53, 0x09)
RED = RGBColor(0xB9, 0x1C, 0x1C)
BLUE = RGBColor(0x1D, 0x4E, 0xD8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PANEL = RGBColor(0xF6, 0xF7, 0xFB)
PANEL2 = RGBColor(0xEC, 0xF7, 0xF5)
LINE = RGBColor(0xD9, 0xDE, 0xE8)
FONT = "Microsoft YaHei"


def T(text, size=10.5, bold=False, color=INK2):
    return dict(text=text, size=size, bold=bold, color=color)


def add_text(slide, x, y, w, h, text, size=10.5, bold=False, color=INK2,
             anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = Inches(0.01)
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = str(text)
    r.font.name = FONT
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return box


def add_rect(slide, x, y, w, h, fill, line=None, radius=0.05):
    from pptx.enum.shapes import MSO_SHAPE
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line; sh.line.width = Pt(0.8)
    sh.adjustments[0] = radius
    return sh


def add_table(slide, x, y, widths, heights, rows, font=9.2, header_font=9.0):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y),
                                   Inches(sum(widths)), Inches(sum(heights)))
    tbl = shape.table
    for i, w in enumerate(widths): tbl.columns[i].width = Inches(w)
    for i, h in enumerate(heights): tbl.rows[i].height = Inches(h)
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = str(val)
            cell.margin_left = cell.margin_right = Inches(0.05)
            cell.margin_top = cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            for p in cell.text_frame.paragraphs:
                for run in p.runs:
                    run.font.name = FONT
                    run.font.size = Pt(header_font if r == 0 else font)
                    run.font.bold = r == 0 or c == 0
                    run.font.color.rgb = WHITE if r == 0 else INK2
            if r == 0:
                cell.fill.solid(); cell.fill.fore_color.rgb = INK
            elif r % 2 == 0:
                cell.fill.solid(); cell.fill.fore_color.rgb = PANEL
    return tbl


def add_picture(slide, name, x, y, max_w, max_h):
    from PIL import Image
    path = FIG / name
    iw, ih = Image.open(path).size
    ratio = min(max_w / iw, max_h / ih)
    w, h = iw * ratio, ih * ratio
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    return w, h


def add_slide(prs, kicker, title, conclusion, notes, title_size=23):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_text(s, 0.62, 0.38, 3.2, 0.24, f"■  {kicker}", 9.2, True, TEAL)
    add_text(s, 0.62, 0.66, 12.0, 0.60, title, title_size, True, INK)
    add_rect(s, 0.62, 1.28, 12.09, 0.56, PANEL)
    add_rect(s, 0.62, 1.28, 0.06, 0.56, TEAL)
    add_text(s, 0.82, 1.28, 11.65, 0.56, conclusion, 10.2, False, TEAL, MSO_ANCHOR.MIDDLE)
    s.notes_slide.notes_text_frame.text = notes
    return s


def footer(s, page, total):
    add_text(s, 0.62, 7.15, 10.4, 0.20,
             "项目 2 后训练实验 · 技术全解版 · 2026-12-08 · 数字口径：FINAL_RESULTS_SUMMARY_20261207",
             8.5, False, MUTED)
    add_text(s, 11.45, 7.15, 1.3, 0.20, f"{page:02d} / {total:02d}", 8.5, False, MUTED)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    N = 25

    # 1 cover
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_rect(s, 0, 0, 13.333, 7.5, INK)
    add_text(s, 0.82, 0.70, 6.0, 0.28, "POST-TRAINING / PROJECT 2 · TECHNICAL WALKTHROUGH", 10, True, RGBColor(0x5E, 0xEA, 0xD4))
    add_text(s, 0.82, 1.25, 10.0, 1.40, "项目 2 后训练实验全解\n数据、方法、结果与决策", 34, True, WHITE)
    add_text(s, 0.82, 3.10, 11.0, 0.45,
             "Qwen3-0.6B / 1.7B · SFT 选型 · DPO / PPO / GRPO / DAPO · E once · 7 arms · 100 GPU h",
             12, False, RGBColor(0xCB, 0xD5, 0xE1))
    add_rect(s, 0.82, 3.95, 8.0, 0.06, TEAL)
    add_text(s, 0.82, 4.25, 9.7, 0.90,
             "一句话：不是“训了个模型”，而是用可预注册、可复现的实验体系，判断 RL 方法是否值得上线。",
             15, True, RGBColor(0x5E, 0xEA, 0xD4))
    stats = [("4", "benchmark"), ("7", "arms"), ("2", "RL seed"), ("100", "GPU h cap")]
    for i, (v, k) in enumerate(stats):
        x = 0.82 + i * 2.55
        add_text(s, x, 5.75, 1.4, 0.55, v, 27, True, WHITE)
        add_text(s, x, 6.30, 2.0, 0.25, k, 9.5, False, RGBColor(0x94, 0xA3, 0xB8))
    add_text(s, 0.82, 6.95, 6.0, 0.22, "2026-12-08 · 技术全解版 · 约 20–25 分钟", 9, False, RGBColor(0x94, 0xA3, 0xB8))
    s.notes_slide.notes_text_frame.text = "【20s】这版不是面试用的 14 页简报，而是把项目完整讲清楚：数据、四个 benchmark、每个实验为什么用这份数据、DPO 偏好对怎么构造、四种 RL 方法原理与本项目落地、以及结果讨论。"

    # 2 project map
    s = add_slide(prs, "00 / 项目地图", "项目全貌：一条从数据到 no-go 的决策链",
                  "问题 → 设计 → 证据 → 归因 → 决策；RL 只是中间一段。",
                  "【40s】先给全貌：我们不是只跑 DAPO，而是先定数据和判定，再比较四种 RL 方法，最后用电一次评测和迁移分析决定是否上线。")
    stages = [
        ("01 问题", "DAPO 是否优于 GRPO？\nSFT 起点选谁？\nRL 能否改善 K12？", BLUE),
        ("02 设计", "A/B/C/D/E 题级互斥\n7 arms 同预算\n预注册 MDE/CI/E once", TEAL),
        ("03 证据", "E primary 4 benchmark\nheld-out / pass@k\nabstention / 1.7B", AMBER),
        ("04 决策", "DAPO 不进部署\n保留 SFT/GRPO\n下一步按成本排序", RED),
    ]
    for i, (k, body, color) in enumerate(stages):
        x = 0.62 + i * 3.10
        add_rect(s, x, 2.10, 2.90, 3.45, PANEL)
        add_rect(s, x, 2.10, 2.90, 0.08, color)
        add_text(s, x + 0.18, 2.30, 2.55, 0.30, k, 11, True, color)
        add_text(s, x + 0.18, 2.75, 2.55, 2.35, body, 10.5, False, INK2)
    add_text(s, 0.62, 5.90, 12.0, 0.55,
             "关键：E 只评一次；所有“提升”都带分布与 n 的限定；负结果也进入决策。",
             10.5, True, AMBER)

    # 3 data landscape
    s = add_slide(prs, "01 / 数据全景", "数据全景：A 训 SFT，BBAND 训 RL，C/D1 做 dev，E 只评一次",
                  "题级互斥 + 固定角色；E 不参与任何训练/选型/阈值。",
                  "【45s】A 是 OT3 长 CoT 数学，10,900 条；B 是 RL prompt 候选池；B_band 是从 B 过滤出的 481 条难度带；C/D1 只做 dev；E 2,519 只最后评。DPO pairs 来自 BBAND prompts，不是行子集。")
    rows = [
        ("A", "10,900", "SFT 主训练", "OT3 数学长 CoT；只训 SFT"),
        ("B / B_band", "5,000 / 481", "RL prompt 池 / 训练分布", "A2 pass_rate 0.2–0.8 过滤"),
        ("DPO pairs", "503", "离线偏好对", "BBAND prompts 派生，不是行子集"),
        ("C / D1", "300 / 150", "SFT 选型 dev / gate", "只做早停与选型"),
        ("E", "2,519", "最终 test", "4 benchmark；只评一次"),
    ]
    add_table(s, 0.62, 1.98, [2.10, 1.80, 3.25, 4.55], [0.34] + [0.58] * 5,
              [("数据", "行数", "角色", "用途与边界")] + rows, font=9.8, header_font=9.2)
    add_text(s, 0.62, 5.55, 12.0, 0.55,
             "必须声明：K12 ⊂ A6（对 A6 不是 held-out）；E_business ⊂ E_GSM8K（业务视图，不是第二个 test）。",
             9.8, False, MUTED)

    # 3b full data pipeline
    s = add_slide(prs, "01 / 数据 · 完整管线", "完整数据管线：从原始池到 EVAL-E 决策",
                  "同一套题级互斥 split：SFT 池 → RL 难度带 → DPO 偏好对 → dev/gate → EVAL-E once → secondary 诊断。",
                  "【60s】这一页把数据流串起来：OT3 训 SFT；DeepMath 选 RL prompt；RL-B 过滤出 RL-BBAND；BBAND 再派生 DPO 偏好对；C/D1 做选型和 gate；EVAL-E 只评一次；held-out/pass@k/abstention/1.7B 只作 secondary。")
    stages = ["原始池", "切分 / 派生", "训练 / 选型", "评测", "决策 / 用途"]
    cw = [1.95, 2.10, 2.10, 2.20, 2.55]
    cx = [0.62]
    for w in cw[:-1]:
        cx.append(cx[-1] + w + 0.18)
    for i, (x, w, stage) in enumerate(zip(cx, cw, stages)):
        add_rect(s, x, 1.92, w, 0.32, INK)
        add_text(s, x + 0.08, 1.92, w - 0.16, 0.32, stage, 8.6, True, WHITE, MSO_ANCHOR.MIDDLE)
        if i < 4:
            add_text(s, x + w + 0.02, 1.92, 0.14, 0.32, "→", 9, True, MUTED, MSO_ANCHOR.MIDDLE)
    rows = [
        ("SFT", "OT3 数学", "SFT-A 10,900", "SFT A2 / A3", "P5 / SFT-C dev", "RL 起点", BLUE),
        ("RL", "DeepMath", "RL-B 5,000", "RL-BBAND 481", "PPO / GRPO / DAPO", "EVAL-E once", TEAL),
        ("DPO", "RL-BBAND prompts", "DPO-BBAND 503", "DPO / BC", "EVAL-E", "决策", AMBER),
        ("DEV", "DEV-D 300", "SFT-C 300 / RL-D1 150", "selection / gate", "early stop", "RL/D1 选择", MUTED),
        ("EVAL", "GSM8K/MATH/GSM-Sym/LiveMath", "EVAL-E 2,519", "EVAL-E once", "4 benchmark macro", "primary 决策", RED),
        ("SEC", "RL-B / RL-BBAND cand.", "RL-BHOLDOUT 204", "diagnostic", "无 CI", "不进入 E", MUTED),
        ("BIZ", "SFT-A6 / GSM8K train", "BIZ-CAL-K12 200", "calibration", "BIZ-TEST-EBUSINESS 500", "abstention", AMBER),
        ("SCALE", "MATH-500", "MATH-500 250/500", "pass@k / 1.7B", "secondary", "边界", MUTED),
    ]
    for ri, (tag, a, b, c, d, e, color) in enumerate(rows):
        y = 2.30 + ri * 0.55
        vals = [a, b, c, d, e]
        for ci, val in enumerate(vals):
            x, w = cx[ci], cw[ci]
            add_rect(s, x, y, w, 0.43, PANEL)
            add_rect(s, x, y, 0.045, 0.43, color)
            add_text(s, x + 0.12, y, w - 0.18, 0.43, val, 7.8, False, INK2, MSO_ANCHOR.MIDDLE)
            if ci < 4:
                add_text(s, x + w + 0.02, y, 0.14, 0.43, "→", 8.5, True, MUTED, MSO_ANCHOR.MIDDLE)
    add_text(s, 0.62, 6.72, 8.6, 0.30,
             "另：SFT-A6 / SFT-A6P 为 SFT 数据量/token 对照；D2 为通用 dev；E 子集用于 4 benchmark 分项。",
             8.2, False, MUTED)
    add_text(s, 9.5, 6.72, 3.2, 0.30,
             "颜色：SFT / RL / DPO / DEV / EVAL / BIZ", 8.2, False, MUTED)

    # 4 benchmark table
    s = add_slide(prs, "01 / 数据 · Benchmark", "四个 benchmark：从基础算术到新鲜竞赛题",
                  "GSM8K / GSM-Symbolic / MATH-500 / LiveMathBench，难度与答案形态不同。",
                  "【50s】四个 benchmark 不是同一种题：GSM8K 小学应用题，GSM-Symbolic 是 GSM8K 的符号扰动，MATH-500 是竞赛数学且符号答案多，LiveMathBench 是较新的多来源难题。")
    rows = [
        ("GSM8K", "1,319", "小学应用题", "100% 数值", "低—中", "基础多步算术"),
        ("GSM-Symbolic", "500", "模板扰动", "100% 数值", "低—中", "表面变化鲁棒性"),
        ("MATH-500", "500", "竞赛数学", "64% 数值 / 36% 符号", "中—高", "多步代数/几何/数论"),
        ("LiveMathBench", "200", "新题多来源", "48% 数值 / 52% 符号", "高", "低污染/分布外"),
    ]
    add_table(s, 0.62, 1.95, [2.45, 1.25, 2.10, 2.80, 1.00, 2.40], [0.34] + [0.62] * 4,
              [("Benchmark", "题量", "题型", "答案形态", "难度", "主要测什么")] + rows, font=9.8, header_font=9.0)
    add_text(s, 0.62, 5.45, 12.0, 0.75,
             "等权 macro：每个 benchmark 先算 pass@1，再等权平均。GSM8K 占题量 52%，但只占 macro 的 25%，避免简单题主导结论。",
             9.8, False, INK2)
    add_text(s, 0.62, 6.25, 12.0, 0.45,
             "题目长度（平均）：GSM8K 约 240 字符 · GSM-Symbolic 249 · MATH-500 134 · LiveMath 273。", 9.5, False, MUTED)

    # 5 examples A
    s = add_slide(prs, "01 / 数据 · 真实样例", "真实样例 A：GSM8K 与 GSM-Symbolic 都是短数值题",
                  "结构相似；GSM-Symbolic 主要换名字/数字/场景，测表面鲁棒性。",
                  "【45s】这是两个真实样本。GSM8K 是 Janet 的鸭子，答案 18；GSM-Symbolic 是 Yuki 的海豚，答案 10。两者都是多步算术、短数值答案，差别主要是表面模板。")
    add_rect(s, 0.62, 1.95, 5.95, 3.65, PANEL)
    add_text(s, 0.82, 2.10, 5.55, 0.30, "GSM8K · gsm8k-test-00000", 9.5, True, TEAL)
    add_text(s, 0.82, 2.45, 5.55, 2.30,
             "Janet's ducks lay 16 eggs per day. She eats three for breakfast every morning and bakes muffins with four. She sells the remainder at $2 per egg. How much does she make daily?",
             10.5, False, INK2)
    add_text(s, 0.82, 4.85, 5.55, 0.30, "答案：18", 13, True, INK)
    add_text(s, 0.82, 5.20, 5.55, 0.30, "16 − 3 − 4 = 9；9 × 2 = 18", 9.8, False, MUTED)
    add_rect(s, 6.75, 1.95, 5.95, 3.65, PANEL2)
    add_text(s, 6.95, 2.10, 5.55, 0.30, "GSM-Symbolic · gsmsymbolic-0-13", 9.5, True, TEAL)
    add_text(s, 6.95, 2.45, 5.55, 2.30,
             "Yuki saw a 390-foot dolphin with 9 52-inch remoras attached. What percentage of the dolphin's body length is the combined length of the remoras?",
             10.5, False, INK2)
    add_text(s, 6.95, 4.85, 5.55, 0.30, "答案：10", 13, True, INK)
    add_text(s, 6.95, 5.20, 5.55, 0.30, "9 × 52 = 468 in = 39 ft；39 / 390 = 10%", 9.8, False, MUTED)

    # 6 examples B
    s = add_slide(prs, "01 / 数据 · 真实样例", "真实样例 B：MATH-500 与 LiveMathBench 的答案更长、更符号化",
                  "MATH-500 是竞赛数学；LiveMathBench 更新、更难、n=200 方差更大。",
                  "【45s】MATH-500 的极坐标题答案是 (3, π/2)，需要符号 verifier；LiveMathBench 的组合题答案是 43，更接近竞赛，而且只有 200 题。")
    add_rect(s, 0.62, 1.95, 6.25, 3.65, PANEL)
    add_text(s, 0.82, 2.10, 5.85, 0.30, "MATH-500 · math500-0000", 9.5, True, TEAL)
    add_text(s, 0.82, 2.45, 5.85, 2.20,
             "Convert the point (0,3) in rectangular coordinates to polar coordinates. Enter (r, θ), r > 0, 0 ≤ θ < 2π.",
             10.5, False, INK2)
    add_text(s, 0.82, 4.52, 5.85, 0.60, "答案：\\left(3, \\frac{\\pi}{2}\\right)", 12, True, INK)
    add_text(s, 0.82, 5.10, 5.85, 0.35, "符号答案，需要 math_verify/sympy 等价判断", 9.5, False, MUTED)
    add_rect(s, 7.10, 1.95, 5.60, 3.65, PANEL2)
    add_text(s, 7.30, 2.10, 5.20, 0.30, "LiveMathBench · livemathbench-0000", 9.5, True, TEAL)
    add_text(s, 7.30, 2.45, 5.20, 2.20,
             "What is the greatest number of non-overlapping triples of pairwise distinct natural numbers from 1 to 2024, such that in each triple one number equals the product of the other two?",
             10.2, False, INK2)
    add_text(s, 7.30, 4.75, 5.20, 0.40, "答案：43", 13, True, INK)
    add_text(s, 7.30, 5.15, 5.20, 0.35, "subsets：202505/all_en / AMC / CCEE / CNMO / ...", 9.3, False, MUTED)

    # 7 experiment data table
    s = add_slide(prs, "02 / 实验设计", "每个实验用什么数据、为什么：同一分布，不同角色",
                  "SFT 用 A；RL 用 B_band；DPO 用 503 pairs；C/D1 只做 dev；E 只评。",
                  "【55s】这张表把“实验—数据—目的”对齐。SFT 用 A 池；四种 RL 方法统一用 B_band；DPO 用 B_band 派生的 503 偏好对；C/D1 只做选型和早停；E 只评。这样避免方法差异被数据分布差异污染。")
    rows = [
        ("SFT 选型 A2/A3", "A 10,900", "P5 4 benchmark / C dev", "选 RL 起点；2 seed"),
        ("BC", "DPO chosen", "E", "隔离“SFT on chosen”收益"),
        ("DPO", "503 pairs", "D1 dev best", "离线偏好；同 B_band 分布"),
        ("PPO", "B_band 481", "D1 gate / E", "on-policy；G=4，500 步"),
        ("GRPO", "B_band 481", "D1 gate / E", "on-policy；G=8，250 步"),
        ("DAPO", "B_band 481", "D1 gate / E", "GRPO + 四机制；KL=0"),
        ("LOO", "B_band 481", "GSM8K / MATH-500", "机制诊断；1 seed"),
        ("1.7B", "B_band 481", "E_math500 500", "scale check；100 步/1 seed"),
        ("abstention", "K12 calib 200", "E_business 500", "风险—覆盖；非训练"),
    ]
    add_table(s, 0.62, 1.92, [2.55, 2.25, 3.30, 3.65], [0.32] + [0.44] * 9,
              [("实验", "训练数据", "评测/早停", "为什么 / 角色")] + rows, font=9.0, header_font=8.8)

    # 8 B_band design
    s = add_slide(prs, "02 / 实验设计 · B_band", "B_band 的 0.2–0.8 难度带：让 on-policy 有可学信号",
                  "从 5,000 条 B 池中，按 A2 pass_rate 0.2–0.8 过滤出 481 条。",
                  "【40s】RL 不能在“全对”或“全错”的 prompt 上学到东西。B_band 用 A2 的 pass rate 0.2–0.8 过滤，既有可学信号，又避免零方差；481 条同时给 PPO/GRPO/DAPO，DPO 的偏好对也来自它。")
    add_text(s, 0.62, 2.05, 5.9, 0.30, "构造", 11, True, TEAL)
    steps = [("B 池 5,000 条", BLUE), ("A2 先采样估计 pass_rate", TEAL), ("保留 0.2 ≤ p ≤ 0.8", AMBER), ("B_band 481 条", RED)]
    for i, (label, color) in enumerate(steps):
        y = 2.50 + i * 0.78
        add_rect(s, 0.62, y, 5.5, 0.58, PANEL)
        add_rect(s, 0.62, y, 0.06, 0.58, color)
        add_text(s, 0.82, y, 5.2, 0.58, label, 11, True, INK, MSO_ANCHOR.MIDDLE)
    add_rect(s, 6.75, 2.10, 5.95, 3.20, PANEL2)
    add_text(s, 6.95, 2.28, 5.55, 0.30, "为什么不是全 B 池？", 10.8, True, TEAL)
    add_text(s, 6.95, 2.70, 5.55, 2.45,
             "全对：group 内 reward 方差为 0，GRPO/DAPO 没有优势信号\n"
             "全错：同样没有正样本可学\n"
             "0.2–0.8：既不是白送，也不是不可学\n\n"
             "代价：结论只适用于该难度带，不外推到 B 全池。",
             10.2, False, INK2)
    add_text(s, 0.62, 6.15, 12.0, 0.45,
             "DPO 同样用 BBAND prompts；这样 DPO 与 PPO/GRPO/DAPO 的差异来自“方法”，不是“数据分布”。",
             9.8, True, AMBER)

    # 9 DPO pair construction
    s = add_slide(prs, "03 / DPO", "DPO 偏好对怎么构造：正确回答 vs 错误回答，长度尽量接近",
                  "A2 采样 k=8；格式过滤；chosen=正确，rejected=错误；长度匹配；503 对。",
                  "【60s】DPO 对不是人工标注，而是从 A2 对 BBAND prompts 采样 k=8，规则 verifier 判断；保留 format_ok 的样本；正确当 chosen、错误当 rejected；按长度差最小配对，每个样本只用一次，每 prompt 最多 2 对；最终 503 对。旧 B 全池 2,655 对只作 gate 历史，不入 full。")
    steps = [
        ("① BBAND 481 prompts", "A2 SFT 起点"),
        ("② 每个 prompt 采样 k=8", "T=0.8，top-p=0.95，max 512"),
        ("③ 格式过滤", "pred_format_ok 才进入配对"),
        ("④ 规则判对错", "chosen=正确；rejected=错误"),
        ("⑤ 长度匹配", "长度差最小；每样本最多一次"),
        ("⑥ 每 prompt ≤2 对", "最终 503 对；旧 B 2,655 已废弃"),
    ]
    for i, (head, body) in enumerate(steps):
        col = i % 3; row = i // 3
        x = 0.62 + col * 4.12
        y = 2.10 + row * 1.70
        add_rect(s, x, y, 3.90, 1.38, PANEL)
        add_text(s, x + 0.18, y + 0.12, 3.5, 0.28, head, 10.8, True, TEAL)
        add_text(s, x + 0.18, y + 0.48, 3.5, 0.72, body, 10.0, False, INK2)
    add_text(s, 0.62, 5.60, 12.0, 0.70,
             "DPO 训练：β=0.3 · lr=5e-6 · SFT replay=0.3 · D1 dev early stop（62 步）。",
             10.5, True, AMBER)
    add_text(s, 0.62, 6.20, 12.0, 0.45,
             "为什么不用人工偏好？数学题有可验证答案，规则 verifier 更便宜、可复现；代价是只覆盖“对/错”，不覆盖过程质量。",
             9.5, False, MUTED)

    # 10 DPO principle/application
    s = add_slide(prs, "03 / DPO · 原理", "DPO（直接偏好优化）：跳过 reward model",
                  "用 reference model 约束；把“chosen 比 rejected 更优”变成可微目标。",
                  "【50s】DPO 不训练 reward model、不做在线采样；它直接在固定偏好对上，用 policy 相对 reference 的 log-prob 差构造 implicit reward。优点是稳定便宜，缺点是没有探索、受离线数据分布限制。")
    add_rect(s, 0.62, 1.95, 6.35, 2.35, PANEL)
    add_text(s, 0.82, 2.10, 5.90, 0.30, "核心目标", 10.8, True, TEAL)
    add_text(s, 0.82, 2.45, 5.90, 1.65,
             "L_DPO = −log σ(\n"
             "  β[(log π(yw|x) − log πref(yw|x))\n"
             "    − (log π(yl|x) − log πref(yl|x))]\n"
             ")",
             11.5, False, INK)
    add_text(s, 0.82, 3.72, 5.90, 0.50,
             "yw=chosen；yl=rejected；β 控制偏好强度。\nreference 防止策略偏离 A2；没有在线采样。",
             9.0, False, MUTED)
    add_text(s, 7.25, 2.00, 5.4, 0.30, "本项目应用", 10.8, True, TEAL)
    bullets = [
        "数据：503 对 B_band 偏好对，非在线采样",
        "起点：A2 LoRA r64；reference = A2",
        "β=0.3，lr=5e-6，SFT replay=0.3",
        "D1 dev early stop：62 步",
        "结果：E macro 40.26%（SFT 39.65）",
        "边界：离线数据，不探索；不能回答“在线奖励会怎样”",
    ]
    add_text(s, 7.25, 2.40, 5.4, 3.40, "\n".join("• " + b for b in bullets), 10.0, False, INK2)

    # 11 PPO
    s = add_slide(prs, "04 / PPO · 原理", "PPO（近端策略优化）：clipped ratio + value",
                  "优势估计 + 裁剪更新 + KL 约束；本项目 G=4、500 步。",
                  "【55s】PPO 是 on-policy：每个 prompt 采 G=4 条，value model 估 baseline，GAE 算优势，clipped ratio 限制更新幅度，KL 约束 reference。但本项目 PPO s42 在 500 步内崩掉，s43 挂死，最终记为 invalid。")
    add_rect(s, 0.62, 1.95, 6.15, 2.40, PANEL)
    add_text(s, 0.82, 2.10, 5.7, 0.28, "核心目标", 10.8, True, TEAL)
    add_text(s, 0.82, 2.45, 5.70, 1.70,
             "L = E[min(r_t A_t,\n"
             "        clip(r_t, 1−ε, 1+ε) A_t)]\n"
             "    − β KL(π || πref)\n\n"
             "r_t = π(a_t|s_t) / π_old(a_t|s_t)",
             11.2, False, INK)
    add_text(s, 7.10, 2.00, 5.6, 0.28, "本项目配置", 10.8, True, TEAL)
    add_text(s, 7.10, 2.40, 5.55, 2.40,
             "数据：B_band 481 · G=4 · 500 步\n"
             "lr=5e-6 · clip=0.2 · KL=0.02\n"
             "value_coef=0.5 · entropy=0.01\n"
             "起点：A2；reference：A2\n\n"
             "结果：s42 退化；s43 step312 挂死\n"
             "结论：invalid + protocol deviation",
             10.0, False, INK2)
    add_text(s, 0.82, 4.38, 5.95, 0.35,
             "value 估 baseline；GAE 估 advantage；clip 限制更新；KL 约束 reference。",
             9.5, False, MUTED)
    add_text(s, 0.62, 4.80, 12.0, 0.55,
             "为什么不写“PPO 方法失败”？因为实现/protocol 没有被验证：value baseline、advantage、EOS/长度都未稳定。",
             10.0, True, AMBER)

    # 12 GRPO
    s = add_slide(prs, "04 / GRPO · 原理", "GRPO（组相对策略优化）：group 内相对优势",
                  "同一 prompt 采 G=8，组内减均值除标准差；G=8、250 步。",
                  "【50s】GRPO 不做 value model，而是同一 prompt 采 G=8 条，组内 reward 标准化得到 advantage；这样省掉 critic，适合 rule reward。本项目 GRPO 是主要 baseline，E 40.62，B_band held-out 21.81。")
    add_rect(s, 0.62, 1.95, 6.15, 2.40, PANEL)
    add_text(s, 0.82, 2.10, 5.7, 0.28, "核心目标", 10.8, True, TEAL)
    add_text(s, 0.82, 2.45, 5.70, 1.70,
             "A_i = (r_i − mean(r_group)) / std(r_group)\n\n"
             "L = −E[ A_i log π(y_i|x) ]\n"
             "    + β KL(π || πref)",
             11.2, False, INK)
    add_text(s, 7.10, 2.00, 5.6, 0.28, "本项目应用", 10.8, True, TEAL)
    add_text(s, 7.10, 2.40, 5.55, 2.30,
             "数据：B_band 481 · G=8 · 250 步\n"
             "lr=5e-6 · clip=0.2 · KL=0.02\n"
             "起点：A2；reference：A2\n"
             "奖励：final answer rule reward\n\n"
             "结果：E 40.62；B_band 21.81\n"
             "对照：DAPO 40.84（不显著）",
             10.0, False, INK2)
    add_text(s, 0.82, 4.55, 5.95, 0.45,
             "无 critic；group 内标准化要求 G>1；reward 方差为 0 时没有信号。",
             9.5, False, MUTED)

    # 13 DAPO
    s = add_slide(prs, "04 / DAPO · 原理", "DAPO（解耦裁剪与动态采样）：四机制 + KL=0",
                  "dynamic sampling / clip-higher / token-level loss / overlong shaping。",
                  "【60s】DAPO 本質还是 GRPO 的 group 相对优势，但加四个机制：动态采样过滤零方差组并补齐 batch；clip-higher 把上界放到 0.28；token-level loss 按 token 归一化；overlong shaping 对超长回答软惩罚；再加 KL=0。本项目都实现了，但 E 上没有显著优于 GRPO。")
    mech = [
        ("Dynamic Sampling", "过滤全对/全错组，补齐 batch；减少零方差"),
        ("Clip-Higher", "clip_low=0.2，clip_high=0.28；给正 advantage 更多空间"),
        ("Token-Level Loss", "按 token 总数归一化，降低长回答偏置"),
        ("Overlong Shaping", ">384 token 软惩罚；buffer=128；factor=0.2"),
        ("KL=0", "DAPO 不约束 reference；与 GRPO 的 KL=0.02 不同"),
        ("G=8 / 250 步", "与 GRPO 同预算；s42/s43 两 seed"),
    ]
    for i, (k, v) in enumerate(mech):
        col = i % 3; row = i // 3
        x = 0.62 + col * 4.12; y = 1.98 + row * 1.52
        add_rect(s, x, y, 3.90, 1.22, PANEL)
        add_text(s, x + 0.18, y + 0.10, 3.5, 0.26, k, 10.2, True, TEAL)
        add_text(s, x + 0.18, y + 0.42, 3.5, 0.68, v, 9.8, False, INK2)
    add_text(s, 0.62, 5.15, 12.0, 0.70,
             "结果：E 40.84（GRPO 40.62）；Δ=GRPO−DAPO -0.22pp（DAPO 高 0.22），CI 跨 0；不能写“DAPO 显著”。",
             10.3, True, AMBER)
    add_text(s, 0.62, 5.85, 12.0, 0.60,
             "机制归因：LOO 4 臂单 seed；MATH-500 32.2–36.2 vs full 34.8，无“异常大”差异；不写机制显著。",
             9.5, False, MUTED)

    # 14 method comparison
    s = add_slide(prs, "04 / 方法对照", "四方法同分布对比：DPO 离线，PPO/GRPO/DAPO 在线",
                  "同一 B_band 分布、同一 A2 起点、同一 E；预算/实现不同要单独标注。",
                  "【50s】这张表是方法层面的总表：DPO 离线 503 对；PPO G=4 500 步；GRPO G=8 250 步；DAPO G=8 250 步 + 四机制。结果 PPO invalid，DPO 40.26，GRPO 40.62，DAPO 40.84。")
    rows = [
        ("DPO", "503 pairs", "离线", "pairwise preference + ref", "62 步早停", "40.26"),
        ("PPO", "B_band 481", "G=4，500 步", "actor-critic + KL", "500 步", "invalid"),
        ("GRPO", "B_band 481", "G=8，250 步", "group advantage + KL", "250 步", "40.62"),
        ("DAPO", "B_band 481", "G=8，250 步", "GRPO + 4 机制，KL=0", "250 步", "40.84"),
        ("SFT", "A 10,900", "—", "起点", "—", "39.65"),
    ]
    add_table(s, 0.62, 1.95, [1.55, 2.35, 2.10, 4.20, 2.10, 1.40], [0.34] + [0.62] * 5,
              [("方法", "数据", "采样", "关键目标/机制", "预算", "E macro")] + rows, font=9.8, header_font=9.2)
    add_text(s, 0.62, 5.45, 12.0, 0.60,
             "公平性：RL 方法同 B_band、同 A2 起点、同 E；但 DPO 是离线数据，PPO/GRPO/DAPO 是在线采样，不能把差异全归因于“算法”。",
             9.8, False, MUTED)
    add_text(s, 0.62, 6.20, 12.0, 0.50,
             "DAPO 与 GRPO 还差 recipe（KL=0 vs 0.02 + 四机制），所以只能写方法级结论。",
             9.5, False, AMBER)

    # 15 E primary
    s = add_slide(prs, "05 / 结果 · E primary", "E primary：七臂落在 39.6–40.9%，DAPO 最高但不显著",
                  "DAPO 40.84 / GRPO 40.62；Δ=GRPO−DAPO -0.22pp（DAPO 高 0.22），CI 跨 0。",
                  "【55s】七臂 E macro 是 39.65 到 40.84，全部落在约 1.2pp 的窄带。DAPO 最高，但相比 GRPO 的 paired 差值是 -0.22pp，方向是 DAPO 高 0.22，CI 跨 0；不能写显著。")
    add_picture(s, "F1_e_macro.png", 0.62, 1.95, 7.0, 2.80)
    add_text(s, 7.90, 1.98, 4.7, 0.28, "关键数字", 10.5, True, TEAL)
    add_text(s, 7.90, 2.35, 4.75, 2.60,
             "SFT 39.65\nBC 39.69\nDPO 40.26\nGRPO 40.62\nKL0 40.63\nDS 40.69\nDAPO 40.84\n\nMDE 1.5pp · E once",
             11.5, False, INK2)
    add_text(s, 0.62, 5.55, 12.0, 0.55,
             "DAPO−SFT +1.28pp 是 s42 paired secondary；2 seed macro 均值差约 +1.19pp。", 9.7, False, MUTED)

    # 16 E attribution
    s = add_slide(prs, "05 / 结果 · E 归因", "E 归因：bounded null，不是“RL 无效”",
                  "当前设计能排除 >1.5pp 的稳定提升，不能排除小效应。",
                  "【50s】不显著的原因不是“没跑起来”，而是效应小于 MDE、CI 跨 0。竞争解释至少有预算、迁移、容量、机制 no-op、recipe 差异，且不能分离；所以只能写 bounded null。")
    rows = [
        ("假设", "DAPO 四机制在 0.6B + B_band + 250 步下优于 GRPO"),
        ("自变量", "DAPO recipe（四机制 + KL=0）vs GRPO（KL=0.02）"),
        ("对照", "GRPO 2 seed；SFT A2 锚点；BC/DPO/KL0/DS 单 seed 辅助"),
        ("判定", "Δ≥MDE 1.5pp 且 95% CI 不含 0"),
        ("结果", "DAPO 40.84 / GRPO 40.62；Δ=GRPO−DAPO -0.22pp；CI 跨 0"),
        ("直接原因", "效应约 0.22pp ≈ MDE 的 1/7；CI 跨 0"),
        ("竞争解释", "250 步预算 / B_band→E 迁移 / 0.6B 容量 / 机制 no-op / recipe 差异"),
        ("不能说明", "不能写 DAPO 无效；不含 7B；不能归因单一原因"),
    ]
    add_table(s, 0.62, 1.92, [2.1, 9.9], [0.32] + [0.50] * 8,
              [("字段", "内容")] + rows, font=10.0, header_font=9.2)

    # 17 B_band heldout
    s = add_slide(prs, "05 / 结果 · B_band", "B_band held-out：同分布有提升，但不是 E",
                  "SFT 18.63 / GRPO 21.81 / DAPO 24.26；DAPO−SFT +5.63pp。",
                  "【45s】B_band held-out 204 条上，SFT 18.63、GRPO 21.81、DAPO 24.26；DAPO 对 SFT +5.63、对 GRPO +2.45，方向一致。但这是同分布描述性分析，没有 CI；s42 还有 1 条 verifier timeout。")
    add_picture(s, "F4_holdout.png", 0.62, 1.95, 6.4, 2.8)
    add_text(s, 7.25, 1.98, 5.4, 0.30, "读数", 10.8, True, TEAL)
    add_text(s, 7.25, 2.38, 5.35, 2.40,
             "SFT 18.63%\nGRPO 21.81%\nDAPO 24.26%\n\nDAPO−SFT +5.63pp\nDAPO−GRPO +2.45pp\n描述性，无 CI",
             11.5, False, INK2)
    add_text(s, 7.25, 4.92, 5.35, 0.55,
             "DAPO s42 1 条 verify_timeout；排除为 22.17%，表内仍按错误计 22.06%。", 9.5, False, MUTED)

    # 18 transfer
    s = add_slide(prs, "05 / 结果 · 迁移", "迁移：分布内 +5.63/+3.18，到 E 只剩 +1.28/+1.01",
                  "同一组对照，E 上 CI 全部跨 0；收益没有迁移。",
                  "【40s】同一个对照在 held-out 是 DAPO−SFT +5.63、GRPO−SFT +3.18；到 E 只剩 +1.28、+1.01，CI 全跨 0。结论：RL 学到的是分布内适配，不是通用推理能力。")
    add_picture(s, "F5_transfer.png", 0.62, 1.95, 6.4, 2.8)
    add_text(s, 7.25, 1.98, 5.4, 0.30, "解释", 10.8, True, TEAL)
    add_text(s, 7.25, 2.38, 5.35, 2.40,
             "B_band 是 A2 难度带\nE 的题型/长度/难度不同\n250 步只够分布内适配\nfinal-answer reward 不奖励过程\n\n→ 分布内适配 ≠ 通用 reasoning",
             10.4, False, INK2)

    # 19 boundaries
    s = add_slide(prs, "05 / 结果 · 边界", "边界证据：pass@k、abstention、1.7B 都不支持上线",
                  "三项 secondary 都没有给出可上线的正向证据。",
                  "【45s】pass@k 250 条里 DAPO pass@8 59.2 低于 GRPO 60；abstention 中 GRPO coverage 最高、DAPO wrong-accept 最差；1.7B 只有 100 步单 seed 的方向性。")
    cards = [
        ("pass@k 250", "59.2 vs 60.0", "DAPO pass@8 < GRPO；无稳定采样优势。"),
        ("abstention", "52.0 / 8.5", "DAPO coverage 52.0、wrong-accept 8.5，风险—覆盖不优。"),
        ("1.7B", "52.4", "100 步/单 seed/E_math500；方向性，不证明容量。"),
    ]
    for i, (k, big, body) in enumerate(cards):
        x = 0.62 + i * 4.13
        add_rect(s, x, 2.05, 3.90, 2.55, PANEL)
        add_text(s, x + 0.22, 2.22, 3.4, 0.24, k, 9.5, True, TEAL)
        add_text(s, x + 0.22, 2.58, 3.4, 0.65, big, 26, True, INK)
        add_text(s, x + 0.22, 3.42, 3.45, 0.95, body, 10.2, False, INK2)
    add_text(s, 0.62, 5.10, 12.0, 0.55,
             "共同边界：pass@k 只是 E_math500 前 250 条；abstention 是 K12 业务代理；1.7B 不是 full E。",
             9.8, False, MUTED)

    # 20 engineering
    s = add_slide(prs, "05 / 工程可信度", "工程可信度：verifier 卡死修复 + PPO 失败隔离",
                  "204 条从 96/204 卡死到 204/204；PPO invalid 不进方法结论。",
                  "【50s】held-out 评测在 96/204 卡住，根因是 sympy 病态 LaTeX 无硬超时；改成 verify_one 子进程后 204/204 跑完。PPO s42 在 500 步内崩塌、s43 挂死，最终 invalid。")
    add_text(s, 0.62, 1.98, 6.2, 0.30, "verifier 卡死修复", 10.8, True, TEAL)
    add_text(s, 0.62, 2.40, 6.15, 2.40,
             "现象：96/204 后无输出，GPU/CPU 0%\n"
             "定位：batch 96–103 病态 LaTeX，sympy gcd_terms\n"
             "修复：verify_one.py + --verify-subprocess\n"
             "结果：204/204；timeout 按错误计入",
             10.2, False, INK2)
    add_picture(s, "F9_ppo.png", 7.10, 1.95, 5.55, 2.3)
    add_text(s, 7.10, 4.45, 5.5, 0.55,
             "PPO：s42 reward→0、EOS→0、trunc=1；s43 step312 挂死；invalid。", 9.8, True, RED)

    # 21 LOO
    s = add_slide(prs, "05 / 机制", "DAPO LOO：没有稳定可归因机制",
                  "单 seed 诊断；MATH-500 32.2–36.2 与 full 34.8 同量级。",
                  "【45s】LOO 四臂都是单 seed：no_ds、no_clip_high、no_token_level、no_overlong。MATH-500 都在 32–36，和 full 34.8 同量级；GSM8K 上 no_token/no_ds 有方向性下降，但不能写机制显著。")
    rows = [
        ("完整 DAPO s42", "63.31", "34.80"),
        ("no_ds", "61.71", "32.20"),
        ("no_clip_high", "62.32", "34.40"),
        ("no_token_level", "58.61", "36.20"),
        ("no_overlong", "63.99", "35.20"),
    ]
    add_table(s, 0.62, 1.95, [4.6, 1.8, 1.8], [0.34] + [0.46] * 5,
              [("Arm", "GSM8K", "MATH-500")] + rows, font=10.5, header_font=9.5)
    add_text(s, 8.30, 1.98, 4.2, 0.30, "结论", 10.8, True, TEAL)
    add_text(s, 8.30, 2.38, 4.2, 2.55,
             "LOO 没有出现“MATH 异常大”\n"
             "GSM8K 上 no_token -4.7pp、no_ds -1.6pp 是方向性\n"
             "单 seed，不能写机制显著\n\n"
             "RQ2：未观察到稳定可归因机制贡献",
             9.8, False, INK2)

    # 22 discussion
    s = add_slide(prs, "06 / 讨论", "结果讨论：为什么 null，哪些有效，哪些不能写",
                  "E 上无显著差异；分布内有信号；边界清楚；不能把 null 解释成 RL 无效。",
                  "【55s】综合起来：E 上 DAPO 最高但不显著；B_band 有描述性提升但没有迁移；pass@k/abstention/1.7B 都不支持上线。五个非互斥解释不能分离，所以主结论是 bounded null，不是 RL 无效。")
    left = [
        ("为什么 null", "效应 < MDE；250 步预算；B_band→E 迁移；容量；机制 no-op；recipe 差异"),
        ("哪些有效", "B_band 分布内适配：DAPO 24.26 vs SFT 18.63；但无 CI、非 E"),
        ("哪些不能写", "DAPO 显著；RL 无效；容量唯一；held-out = E；1.7B 容量证明"),
    ]
    for i, (k, body) in enumerate(left):
        y = 1.98 + i * 1.50
        add_rect(s, 0.62, y, 12.09, 1.22, PANEL if i != 2 else RGBColor(0xFE, 0xF2, 0xF2))
        add_text(s, 0.82, y + 0.10, 2.3, 0.28, k, 10.5, True, TEAL if i != 2 else RED)
        add_text(s, 3.10, y + 0.10, 9.3, 0.95, body, 10.0, False, INK2)

    # 23 decision
    s = add_slide(prs, "06 / 决策", "决策：不上线 DAPO；保留 SFT/GRPO，下一步按成本排序",
                  "负结果项目的价值：避免无效上线 + 可复现评测 + 归因。",
                  "【40s】最终决策是不上线 DAPO；保留 SFT/GRPO；不基于本轮结果替换线上模型。下一步先做真实分布匹配，再做 1.7B 250 步 2 seed，最后才考虑 7B。")
    decisions = [
        ("01", "DAPO 不进入部署候选", "E 无显著优势；held-out 不迁移；风险—覆盖更差"),
        ("02", "保留 SFT / GRPO 基线", "SFT 39.65%；GRPO 40.62%；成本更低"),
        ("03", "不替换线上模型", "E 只评一次；secondary 不是上线证据"),
        ("04", "不在 K12 部署 abstention", "校准→评测已有风险偏移"),
    ]
    for i, (n, t, b) in enumerate(decisions):
        y = 1.98 + i * 0.86
        add_rect(s, 0.62, y, 6.0, 0.72, PANEL)
        add_text(s, 0.78, y + 0.12, 0.42, 0.26, n, 12, True, RED if i == 0 else TEAL)
        add_text(s, 1.25, y + 0.07, 5.15, 0.25, t, 10.6, True, INK)
        add_text(s, 1.25, y + 0.35, 5.15, 0.30, b, 9.5, False, INK2)
    add_text(s, 7.00, 1.98, 5.5, 0.28, "下一步", 10.8, True, TEAL)
    add_text(s, 7.00, 2.38, 5.45, 2.55,
             "① 真实业务分布匹配评估\n"
             "② 1.7B：250 步 × 2 seed × full E\n"
             "③ 7B：只在 ② 稳定正向后再考虑\n\n"
             "不接受：直接上 7B、用 held-out 替代 E、用 gate +2pp 写 full。",
             9.8, False, INK2)

    # 24 glossary
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_text(s, 0.62, 0.38, 3.2, 0.24, "■  附录 / 缩写", 9.2, True, TEAL)
    add_text(s, 0.62, 0.66, 12.0, 0.60, "英文缩写与中文说明", 24, True, INK)
    add_rect(s, 0.62, 1.24, 12.09, 0.50, PANEL)
    add_text(s, 0.82, 1.24, 11.6, 0.50,
             "正文首次出现通常直接可读；本页作为统一对照，避免面试官/读者对缩写理解不一致。",
             9.6, False, TEAL, MSO_ANCHOR.MIDDLE)
    left = [
        ("SFT", "监督微调"), ("PEFT", "参数高效微调"), ("LoRA", "低秩适配"),
        ("DoRA", "权重分解低秩适配"), ("QLoRA", "量化低秩适配"), ("RL", "强化学习"),
        ("RLHF", "基于人类反馈的强化学习"), ("DPO", "直接偏好优化"),
        ("PPO", "近端策略优化"), ("GRPO", "组相对策略优化"),
        ("DAPO", "解耦裁剪与动态采样策略优化"), ("MDE", "最小可检测效应"),
        ("CI", "置信区间"), ("LOO", "留一法消融"), ("pass@k", "前 k 次采样通过率"),
        ("gate", "放行检查"),
    ]
    right = [
        ("verifier", "答案验证器"), ("token", "词元"), ("actor-critic", "演员—评论家"),
        ("GAE", "广义优势估计"), ("KL", "KL 散度"), ("reference", "参考模型"),
        ("reward model", "奖励模型"), ("rollout", "采样轨迹"), ("held-out", "留出集"),
        ("on-policy", "同策略"), ("off-policy", "异策略"), ("E primary", "主评测"),
        ("B_band", "训练难度带"), ("secondary", "次要/探索性分析"),
        ("GPU h", "GPU 小时"), ("BBAND", "B 难度带"),
    ]
    def gloss_table(x, entries):
        rows = [("缩写", "中文说明")] + [(a, b) for a, b in entries]
        add_table(s, x, 1.95, [1.35, 4.25], [0.30] + [0.29] * 16, rows,
                  font=9.0, header_font=9.0)
    gloss_table(0.62, left)
    gloss_table(6.72, right)

    for i, slide in enumerate(prs.slides, 1):
        footer(slide, i, N)
    prs.save(PPT)
    print("saved", PPT)
    print("slides", len(prs.slides))
    print("notes", sum(len(s.notes_slide.notes_text_frame.text) for s in prs.slides))


if __name__ == "__main__":
    build()
