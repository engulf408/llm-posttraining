#!/usr/bin/env python3
"""Build the interview-facing project deck (方案 A, 16 slides)."""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "ppt"
OUT.mkdir(parents=True, exist_ok=True)
PPTX = OUT / "项目2_后训练实验_面试汇报_20261206.pptx"

# palette
NAVY = RGBColor(0x0F, 0x17, 0x2A)
SLATE = RGBColor(0x33, 0x41, 0x55)
GRAY = RGBColor(0x64, 0x74, 0x8B)
LIGHT = RGBColor(0xF1, 0xF5, 0xF9)
LINE = RGBColor(0xCB, 0xD5, 0xE1)
TEAL = RGBColor(0x0D, 0x94, 0x88)
TEAL_DARK = RGBColor(0x0F, 0x76, 0x6E)
RED = RGBColor(0xB9, 0x1C, 0x1C)
GREEN = RGBColor(0x04, 0x78, 0x57)
AMBER = RGBColor(0xB4, 0x53, 0x09)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BLUE = RGBColor(0x1D, 0x4E, 0xD8)

SW, SH = 13.333, 7.5

prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)
BLANK = prs.slide_layouts[6]


def add_slide():
    return prs.slides.add_slide(BLANK)


def rect(slide, x, y, w, h, fill, line=None, radius=False):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h),
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(0.75)
    return shape


def text(slide, x, y, w, h, value, size=16, color=SLATE, bold=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font="Microsoft YaHei"):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = value
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font
    return box


def bullets(slide, x, y, w, h, items, size=15, color=SLATE, gap=6, bullet_color=TEAL):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    first = True
    for item in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(gap)
        run = p.add_run()
        run.text = "•  "
        run.font.size = Pt(size)
        run.font.color.rgb = bullet_color
        run.font.name = "Microsoft YaHei"
        run2 = p.add_run()
        run2.text = item
        run2.font.size = Pt(size)
        run2.font.color.rgb = color
        run2.font.name = "Microsoft YaHei"
    return box


def header(slide, kicker, title, subtitle=None):
    rect(slide, 0, 0, SW, 0.08, NAVY)
    rect(slide, 0.65, 0.45, 0.06, 0.28, TEAL)
    text(slide, 0.82, 0.40, 9.5, 0.3, kicker.upper(), 10, TEAL, True)
    text(slide, 0.65, 0.72, 11.9, 0.62, title, 27, NAVY, True)
    if subtitle:
        text(slide, 0.67, 1.36, 11.9, 0.38, subtitle, 13, GRAY)
    rect(slide, 0.65, 1.82, 12.03, 0.015, LINE)
    text(slide, 0.65, 7.08, 8, 0.25, "项目 2 · 后训练实验复盘", 9, GRAY)
    text(slide, 11.5, 7.08, 1.1, 0.25, f"{len(prs.slides):02d}", 9, GRAY, align=PP_ALIGN.RIGHT)


def footer_note(slide, value):
    text(slide, 0.65, 6.82, 12.0, 0.22, value, 9, GRAY)


def table(slide, rows, x, y, w, h, col_widths, font_size=12, header_fill=NAVY,
          align=None, first_col_bold=False, row_height=None):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shape.table
    total = sum(col_widths)
    for i, cw in enumerate(col_widths):
        tbl.columns[i].width = Inches(w * cw / total)
    if row_height:
        for r in tbl.rows:
            r.height = Inches(row_height)
    align = align or [PP_ALIGN.LEFT] * len(rows[0])
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.text = ""
            cell.margin_left = Inches(0.06)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = align[ci]
            run = p.add_run()
            run.text = str(val)
            run.font.size = Pt(font_size)
            run.font.name = "Microsoft YaHei"
            run.font.bold = (ri == 0) or (first_col_bold and ci == 0)
            run.font.color.rgb = WHITE if ri == 0 else SLATE
            cell.fill.solid()
            if ri == 0:
                cell.fill.fore_color.rgb = header_fill
            else:
                cell.fill.fore_color.rgb = WHITE if ri % 2 else LIGHT
    return shape


def kpi(slide, x, y, w, h, number, label, note="", color=TEAL):
    rect(slide, x, y, w, h, WHITE, LINE, True)
    rect(slide, x, y, 0.06, h, color)
    text(slide, x + 0.22, y + 0.16, w - 0.35, 0.5, number, 25, NAVY, True)
    text(slide, x + 0.22, y + 0.68, w - 0.35, 0.3, label, 12, GRAY, True)
    if note:
        text(slide, x + 0.22, y + 0.98, w - 0.35, 0.38, note, 9.5, GRAY)


def notes(slide, value):
    slide.notes_slide.notes_text_frame.text = value


# ----------------------------------------------------------------------------
# 1 cover
# ----------------------------------------------------------------------------
s = add_slide()
rect(s, 0, 0, SW, SH, NAVY)
rect(s, 0.75, 0.85, 0.08, 1.1, TEAL)
text(s, 1.0, 0.82, 10.8, 0.35, "POST-TRAINING  /  PROJECT 2", 11, TEAL, True)
text(s, 0.98, 1.28, 11.6, 1.3,
     "大模型后训练实验：\nSFT 选型、RL 方法比较与风险覆盖", 35, WHITE, True)
text(s, 1.02, 2.95, 10.8, 0.5,
     "Qwen3-0.6B / 1.7B  ·  DPO / PPO / GRPO / DAPO  ·  K12 风险—覆盖",
     16, RGBColor(0xCB, 0xD5, 0xE1))
rect(s, 1.02, 3.78, 4.6, 0.04, TEAL)
text(s, 1.02, 4.05, 9.8, 0.8,
     "一次完整的「预注册 → gate → full → 审计 → 负结果分析」后训练实验",
     14, WHITE)
for i, (n, l) in enumerate([("4", "benchmark"), ("2", "seed"), ("1", "E once"), ("100h", "budget cap")]):
    x = 1.02 + i * 2.55
    text(s, x, 5.50, 1.2, 0.38, n, 21, TEAL, True)
    text(s, x, 6.06, 1.7, 0.3, l, 10, RGBColor(0x94, 0xA3, 0xB8))
text(s, 1.02, 6.82, 11.0, 0.3, "2026-12-06  ·  面试技术版  ·  Lead", 9, RGBColor(0x94, 0xA3, 0xB8))
notes(s, "开场一句话：这个项目不是只跑一个涨点实验，而是完整走了一遍后训练实验的设计、门禁、全量评测和负结果审计。")

# ----------------------------------------------------------------------------
# 2 one-page summary
# ----------------------------------------------------------------------------
s = add_slide()
header(s, "01 / 一页速览", "做了什么，得到了什么", "目标不是刷分，而是回答三个可证伪的问题")
kpi(s, 0.65, 2.05, 2.9, 1.55, "SFT-A2", "0.6B LoRA r64", "P5 macro 39.32%", TEAL)
kpi(s, 3.72, 2.05, 2.9, 1.55, "4+2", "RL 方法 + 控制", "DPO/PPO/GRPO/DAPO", BLUE)
kpi(s, 6.79, 2.05, 2.9, 1.55, "−0.22pp", "DAPO vs GRPO", "2seed mean，CI 跨 0", RED)
kpi(s, 9.86, 2.05, 2.9, 1.55, "+1.28pp", "DAPO vs SFT", "CI 跨 0，不显著", AMBER)
text(s, 0.65, 3.95, 12.0, 0.35, "三个问题", 15, NAVY, True)
bullets(s, 0.7, 4.38, 5.9, 1.7, [
    "SFT/PEFT 在 0.6B 上选哪个起点？",
    "DPO / PPO / GRPO / DAPO 谁真的更好？",
    "RL 能否改善业务风险—覆盖？",
], 14)
rect(s, 6.95, 4.30, 5.55, 1.95, LIGHT, LINE, True)
text(s, 7.18, 4.48, 5.0, 0.3, "一句话结论", 11, TEAL, True)
text(s, 7.18, 4.82, 5.0, 1.2,
     "DAPO 没有显著优于 GRPO；\n相对 SFT 只有方向性 +1.28pp。\n这是 bounded null，不是“RL 无效”。",
     14, NAVY, True)
footer_note(s, "所有数字均来自 E 四 benchmark 等权 macro；E 只评一次。")
notes(s, "先用一页交代结论：主结果是 null；但这是一个有边界的负结果，不是方法失败。")

# ----------------------------------------------------------------------------
# 3 problem
# ----------------------------------------------------------------------------
s = add_slide()
header(s, "02 / 问题", "后训练不是“再跑一个 DPO”", "真正难的是：数据、选择、统计、失败定位")
bullets(s, 0.7, 2.12, 5.55, 3.9, [
    "SFT 起点选错，后面所有 RL 比较都会偏。",
    "RLVR 的 reward 很稀疏，训练稳定性先于涨点。",
    "E 只能评一次；dev 选择、test 泄漏必须提前设计。",
    "负结果也要解释：效应小、预算不够，还是 no-op？",
], 15)
rect(s, 6.65, 2.12, 6.0, 4.55, NAVY, None, True)
text(s, 6.95, 2.38, 5.3, 0.35, "本项目的三个可证伪问题", 13, TEAL, True)
for i, (q, a) in enumerate([
    ("Q1", "A2 是否优于 A3？"),
    ("Q2", "DAPO 是否优于 GRPO？"),
    ("Q3", "RL 是否改善风险—覆盖？"),
]):
    y = 2.9 + i * 1.15
    text(s, 6.95, y, 0.6, 0.35, q, 12, TEAL, True)
    text(s, 7.55, y - 0.02, 4.8, 0.4, a, 15, WHITE, True)
    text(s, 6.95, y + 0.36, 5.3, 0.28,
         ["宏平均差 0.26pp；不能写显著", "主比较；paired CI + MDE", "K12 校准 / E_business 业务视图"][i],
         10, RGBColor(0xCB, 0xD5, 0xE1))
footer_note(s, "每个问题都提前写清判定标准和不能写的结论。")
notes(s, "强调问题定义：不是“能不能涨点”，而是三个可证伪问题。")

# ----------------------------------------------------------------------------
# 4 design pipeline
# ----------------------------------------------------------------------------
s = add_slide()
header(s, "03 / 设计", "实验流水线：先选起点，再比方法，最后只评一次", "gate 只用 dev；E 不参与任何选择")
steps = [
    ("SFT-A", "Qwen3-0.6B\nLoRA r64", TEAL),
    ("DEV-C", "SFT selection\n不碰 E", BLUE),
    ("RL-BAND", "481 条\n难度带 prompt", AMBER),
    ("DPO/PPO/GRPO/DAPO", "2 seed 主方法\n1 seed 控制", RED),
    ("TEST-E", "四 benchmark\n只评一次", NAVY),
]
x = 0.65
card_w = 2.18
gap = 0.18
for i, (t, sub, col) in enumerate(steps):
    w = card_w
    rect(s, x, 2.18, w, 1.55, WHITE, LINE, True)
    rect(s, x, 2.18, w, 0.08, col)
    text(s, x + 0.12, 2.38, w - 0.24, 0.42, t, 11.5, NAVY, True)
    text(s, x + 0.12, 2.85, w - 0.24, 0.65, sub, 9.5, GRAY)
    if i < len(steps) - 1:
        text(s, x + w + 0.01, 2.78, 0.18, 0.3, "›", 18, GRAY, True)
    x += w + gap
rect(s, 0.65, 4.12, 12.0, 0.62, LIGHT, LINE, True)
text(s, 0.85, 4.25, 11.6, 0.3,
     "Gate：D1 n=150，40–100 步，查 EOS / trunc / KL / reward / NaN；PASS 才允许 full。",
     11.5, SLATE)
bullets(s, 0.7, 5.02, 5.8, 1.6, [
    "题级互斥：A / B / C / D / H / E。",
    "D1 与 D2 是 D 的两个互斥子集。",
    "E 只评一次，不用于调参/选 checkpoint。",
], 12.5)
bullets(s, 6.7, 5.02, 5.8, 1.6, [
    "B_band 由 A2 pass rate 0.2–0.8 过滤。",
    "DPO pairs 来自同一个 B_band。",
    "主方法 2 seed；控制臂 1 seed。",
], 12.5)
footer_note(s, "数据命名统一为 D-domain-role-token；旧 A/B/C/D1/E 只作 alias。")
notes(s, "流水线先 SFT 选型，再 gate，再 full；E 只评一次，所有选择都在 dev 上完成。")

# ----------------------------------------------------------------------------
# 5 data
# ----------------------------------------------------------------------------
s = add_slide()
header(s, "04 / 数据", "切分的关键不是多，而是“不重叠”", "题级互斥 + 显式派生/重叠声明")
rows = [
    ["Split", "行数", "角色", "本项目用途"],
    ["SFT-A", "10,900", "SFT 主训练", "A2 LoRA r64"],
    ["SFT-A6 / A6p", "7,473 / 1,599", "数据源/ token 对照", "SFT 对照，不进 RL"],
    ["RL-B_band", "481", "RL 训练分布", "DPO/PPO/GRPO/DAPO"],
    ["DPO pairs", "503", "离线偏好对", "来自 B_band prompts"],
    ["DEV-C / DEV-D1", "300 / 150", "SFT / RL dev", "选型 / gate / 早停"],
    ["TEST-E", "2,519", "最终 test", "只评一次"],
    ["PPL-F", "2,000", "语言质量", "E 评测时附带"],
]
table(s, rows, 0.65, 2.08, 7.55, 3.6, [1.5, 1.2, 1.7, 2.2], 10.5)
rect(s, 8.45, 2.08, 4.22, 1.45, LIGHT, LINE, True)
text(s, 8.7, 2.25, 3.7, 0.3, "关键关系", 11, TEAL, True)
text(s, 8.7, 2.58, 3.7, 0.85,
     "B_band ⊂ B\nDPO pairs 来自 B_band\nE_business ⊂ E，不是第二 test",
     10, SLATE)
rect(s, 8.45, 3.68, 4.22, 1.95, NAVY, None, True)
text(s, 8.7, 3.86, 3.7, 0.3, "防泄漏", 11, TEAL, True)
text(s, 8.7, 4.18, 3.7, 1.2,
     "E 不进训练/选型/阈值\nC/D1 只做 dev\nK12 对 A6 非 held-out",
     10, WHITE)
footer_note(s, "完整映射与重叠校验：docs/design/DATA_NAMING.md；data_aliases.json。")
notes(s, "数据页不要念全表，只讲三个关系：B_band 子集、E 只评一次、E_business 不是第二个 test。")

# ----------------------------------------------------------------------------
# 6 SFT
# ----------------------------------------------------------------------------
s = add_slide()
header(s, "05 / SFT 选型", "A2 与 A3 基本打平，选 A2 进 RL", "P5 四 benchmark；A2/A3 同 0.6B，D1 仅作规模边界")
chart_data = CategoryChartData()
chart_data.categories = ["A2 LoRA r64", "A3 DoRA r16", "D1 1.7B"]
chart_data.add_series("P5 macro pass@1", (39.32, 39.06, 53.13))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.7), Inches(2.15), Inches(6.2), Inches(3.8), chart_data)
chart = gf.chart
chart.has_legend = False
chart.has_title = True
chart.chart_title.text_frame.text = "P5 macro pass@1 (%)"
chart.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(12)
chart.chart_title.text_frame.paragraphs[0].runs[0].font.color.rgb = GRAY
chart.value_axis.maximum_scale = 60
chart.value_axis.has_major_gridlines = True
chart.value_axis.major_gridlines.format.line.color.rgb = LINE
chart.value_axis.tick_labels.font.size = Pt(9)
chart.category_axis.tick_labels.font.size = Pt(9)
plot = chart.plots[0]
plot.gap_width = 80
for i, color in enumerate([TEAL, BLUE, GRAY]):
    pt = plot.series[0].points[i]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = color
bullets(s, 7.25, 2.15, 5.35, 3.9, [
    "A2 vs A3：39.32% vs 39.06%，差 0.26pp。",
    "A2 GSM-Symbolic 更稳，评测更快。",
    "A3 DoRA 没有稳定收益，反而更慢。",
    "D1 1.7B 53.13%，是规模边界，不是 PEFT 收益。",
    "结论：A2 作为 RL 起点，不写 A2 显著优于 A3。",
], 13.5)
rect(s, 7.25, 5.55, 5.35, 0.75, LIGHT, LINE, True)
text(s, 7.45, 5.70, 4.95, 0.5, "C dev 14/14；A6 GSM8K 53.68% / 52.92%，F PPL 20.25。", 9.5, GRAY)
footer_note(s, "D1 是 1.7B，不与 A2/A3 混在同一张 PEFT 主表里下结论。")
notes(s, "SFT 页结论：A2/A3 打平，A2 因 GSM-Symbolic 稳和评测快被选为起点；D1 只说明规模边界。")

# ----------------------------------------------------------------------------
# 7 RL methods
# ----------------------------------------------------------------------------
s = add_slide()
header(s, "06 / RL 方法", "四个方法，同分布，控制臂隔离机制", "所有 RL 方法共用 B_band 481；DPO 用同一分布的 503 pairs")
rows = [
    ["方法", "训练信号", "关键设置", "状态"],
    ["DPO", "离线偏好对", "best dev / 早停", "完成"],
    ["PPO", "在线 reward", "KL .02；500 步", "invalid"],
    ["GRPO", "group relative", "KL .02；250 步", "完成 2 seed"],
    ["DAPO", "GRPO + 4 机制", "DS / clip-higher / token-level / overlong", "完成 2 seed"],
    ["KL0 / DS ctrl", "控制臂", "KL=0 / 仅 DS", "完成 1 seed"],
]
table(s, rows, 0.65, 2.05, 7.75, 3.25, [1.25, 1.5, 3.1, 1.3], 9.5)
rect(s, 8.65, 2.05, 4.02, 3.25, NAVY, None, True)
text(s, 8.9, 2.24, 3.5, 0.3, "DAPO 四机制", 11, TEAL, True)
text(s, 8.9, 2.6, 3.5, 2.5,
     "1  dynamic sampling\n2  clip-higher 0.2 / 0.28\n3  token-level loss\n4  overlong soft penalty\n\nKL = 0",
     11, WHITE)
text(s, 0.7, 5.55, 11.8, 0.75,
     "为什么要控制臂：KL0 与 DS control 用来区分“DAPO 机制”与“KL/采样”带来的差异；PPO 单独排除。",
     12, SLATE)
footer_note(s, "DAPO 四机制是公开方法；本项目做的是适配 + 消融，不宣称新算法。")
notes(s, "方法页强调同分布和控制臂；DAPO 不是新算法，是适配和消融。")

# ----------------------------------------------------------------------------
# 8 gate
# ----------------------------------------------------------------------------
s = add_slide()
header(s, "07 / 训练稳定性", "Gate 先证明“能训”，再谈效果", "D1 n=150；40–100 步；只看链路健康")
rows = [
    ["方法", "D1 pass@1", "format", "判定"],
    ["SFT A2", "17.33%", "64.67%", "基线"],
    ["DPO best", "16.00%", "64.00%", "通过"],
    ["GRPO", "20.00%", "72.00%", "通过"],
    ["PPO", "18.00%", "55.33%", "gate 通过 / full invalid"],
    ["DAPO", "22.00%", "73.33%", "通过"],
]
table(s, rows, 0.65, 2.08, 6.8, 3.1, [1.35, 1.2, 1.05, 2.5], 11)
bullets(s, 7.85, 2.1, 4.85, 3.9, [
    "查 EOS / trunc / KL / clipfrac / reward / NaN。",
    "gate 不是方法结论：n=150、40–50 步。",
    "PPO gate 通过，但 full 崩溃：gate 不能替代长跑。",
    "EOS 是 0.6B 的硬指标：不会结束，后面全错。",
], 12.5)
rect(s, 0.65, 5.42, 12.0, 0.85, LIGHT, LINE, True)
text(s, 0.9, 5.58, 11.5, 0.55,
     "Gate PASS 46/0；但 DAPO 的 22% vs 20% 不能写“DAPO 更好”。",
     13, NAVY, True)
footer_note(s, "gate 的核心价值是尽早发现 EOS=0 / KL 爆 / NaN，不是省 full 的钱。")
notes(s, "gate 页：PPO 是反例——gate 通过并不保证 full 稳定。")

# ----------------------------------------------------------------------------
# 9 full E
# ----------------------------------------------------------------------------
s = add_slide()
header(s, "08 / 主结果", "Full E：四 benchmark 等权 macro", "E 只评一次；每 seed 独立；PPO invalid 不列")
rows = [
    ["Arm", "seed", "GSM8K", "MATH-500", "GSM-Sym", "LiveMath", "macro"],
    ["SFT A2", "42", "62.09", "55.00", "6.50", "35.00", "39.65"],
    ["BC", "42", "60.96", "54.40", "7.00", "36.40", "39.69"],
    ["DPO", "42 / 43", "62.32 / 62.70", "57.60 / 54.20", "8.50 / 8.00", "34.60 / 34.20", "40.75 / 39.77"],
    ["GRPO", "42 / 43", "63.23 / 63.53", "58.00 / 56.00", "7.00 / 5.00", "34.40 / 37.80", "40.66 / 40.58"],
    ["KL0 / DS", "42", "62.32 / 64.44", "55.80 / 56.00", "8.00 / 7.50", "36.40 / 34.80", "40.63 / 40.69"],
    ["DAPO", "42 / 43", "63.31 / 63.23", "57.60 / 56.20", "8.00 / 7.00", "34.80 / 36.60", "40.93 / 40.76"],
]
table(s, rows, 0.65, 2.06, 12.0, 3.4, [1.25, 1.0, 1.35, 1.45, 1.2, 1.35, 1.4], 9.5,
      align=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER,
             PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER], first_col_bold=True)
text(s, 0.7, 5.65, 11.9, 0.85,
     "读数：DAPO 40.84% > GRPO 40.62% > DPO 40.26% > SFT 39.65%；但差距都在 1pp 内，必须看 paired CI。",
     12.5, SLATE)
footer_note(s, "值单位 %；macro = 四个 benchmark pass@1 的等权平均。")
notes(s, "E 表只讲顺序和差距；不要念每个数字，下一页做统计。")

# ----------------------------------------------------------------------------
# 10 primary
# ----------------------------------------------------------------------------
s = add_slide()
header(s, "09 / 主比较", "DAPO vs GRPO：没有观察到显著差异", "paired question-level bootstrap；MDE 1.5pp")
rows = [
    ["对比", "差值", "95% CI", "判定"],
    ["DAPO vs GRPO, s42", "−0.269pp", "[−1.844, +1.327]", "不显著"],
    ["DAPO vs GRPO, s43", "−0.174pp", "[−1.852, +1.418]", "不显著"],
    ["DAPO vs GRPO, 2seed", "−0.222pp", "两 seed 均跨 0", "不显著"],
    ["DAPO vs SFT", "+1.278pp", "[−0.319, +2.881]", "不显著"],
    ["GRPO vs SFT", "+1.009pp", "[−0.603, +2.650]", "不显著"],
]
table(s, rows, 0.65, 2.08, 8.0, 3.0, [2.1, 1.2, 2.0, 1.2], 11,
      align=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER], first_col_bold=True)
rect(s, 9.0, 2.08, 3.65, 3.0, LIGHT, LINE, True)
text(s, 9.22, 2.26, 3.2, 0.3, "怎么读", 11, TEAL, True)
text(s, 9.22, 2.62, 3.2, 2.2,
     "观测效应低于 MDE\n或 CI 跨 0\n\n=> 不能拒绝“无差异”\n=> 不写 DAPO 显著/更好",
     10.5, NAVY)
rect(s, 0.65, 5.52, 12.0, 0.8, NAVY, None, True)
text(s, 0.9, 5.68, 11.5, 0.5,
     "核心结论：DAPO 没有复现 gate 的 +2pp 优势；负结果成立。",
     13, WHITE, True)
footer_note(s, "paired CI 消掉题目难度；MDE 是设计灵敏度，不是事后阈值。")
notes(s, "主比较页是全场核心：DAPO vs GRPO 是负的，DAPO vs SFT 方向正但不显著。")

# ----------------------------------------------------------------------------
# 11 why null
# ----------------------------------------------------------------------------
s = add_slide()
header(s, "10 / 解释", "为什么是 null：五个非互斥解释", "不要把 null 甩给“模型太小”")
cards = [
    ("01", "统计", "效应 1.28pp < MDE 1.5pp；CI 跨 0。"),
    ("02", "预算", "250 步、稀疏 final-answer reward。"),
    ("03", "迁移", "B_band 训练分布 ≠ E benchmark。"),
    ("04", "容量", "0.6B headroom 有限；但未隔离。"),
    ("05", "机制", "DAPO 机制可能 no-op；PPO 还崩了。"),
]
for i, (n, t, d) in enumerate(cards):
    x = 0.65 + (i % 3) * 4.18
    y = 2.12 + (i // 3) * 1.88
    rect(s, x, y, 3.88, 1.6, WHITE, LINE, True)
    rect(s, x, y, 0.06, 1.6, TEAL if i < 3 else AMBER)
    text(s, x + 0.2, y + 0.14, 0.5, 0.3, n, 10, TEAL, True)
    text(s, x + 0.2, y + 0.42, 3.4, 0.35, t, 14, NAVY, True)
    text(s, x + 0.2, y + 0.85, 3.4, 0.55, d, 10, GRAY)
rect(s, 0.65, 5.95, 12.0, 0.55, LIGHT, LINE, True)
text(s, 0.9, 6.07, 11.4, 0.3,
     "当前只能写：bounded null；不能写“RL 无效”或“容量是唯一原因”。",
     12, NAVY, True)
footer_note(s, "B_band held-out、pass@k、1.7B scale check 正在补；它们用于区分迁移/采样/容量。")
notes(s, "这是防守页：五个解释都列，不要只归因容量。")

# ----------------------------------------------------------------------------
# 12 LOO
# ----------------------------------------------------------------------------
s = add_slide()
header(s, "11 / 机制诊断", "DAPO LOO：先别急着归因机制", "4 arms × 1 seed；只评 GSM8K + MATH-500")
rows = [
    ["Arm", "GSM8K", "MATH-500", "相对完整 DAPO"],
    ["完整 DAPO s42", "63.31%", "57.60%", "参考（E 主表）"],
    ["no_ds", "61.71%", "32.20%", "MATH 大幅下降"],
    ["no_clip_high", "62.32%", "34.40%", "MATH 大幅下降"],
    ["no_token_level", "58.61%", "36.20%", "GSM/MATH 都下降"],
    ["no_overlong", "63.99%", "35.20%", "MATH 大幅下降"],
]
table(s, rows, 0.65, 2.08, 7.7, 2.95, [2.2, 1.2, 1.3, 2.2], 10.5,
      align=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.LEFT], first_col_bold=True)
rect(s, 8.65, 2.08, 4.0, 2.95, LIGHT, LINE, True)
text(s, 8.88, 2.25, 3.5, 0.3, "异常点", 11, RED, True)
text(s, 8.88, 2.6, 3.5, 2.2,
     "所有 LOO arm 的 MATH-500\n都远低于完整 DAPO。\n\n这不像单机制消融，\n更像 config/run 混杂。\n\n先审计，不写机制结论。",
     10.5, NAVY)
rect(s, 0.65, 5.42, 12.0, 0.85, NAVY, None, True)
text(s, 0.9, 5.57, 11.5, 0.55,
     "正确表述：LOO 只作 diagnostic；不能说“四个机制都显著有效”。",
     12.5, WHITE, True)
footer_note(s, "LOO 与 E 主表不是同一评测表；单 seed、两 benchmark，不能做显著性。")
notes(s, "LOO 页主动暴露异常：MATH 差距过大，先怀疑 config/run，而不是硬解释成机制有效。")

# ----------------------------------------------------------------------------
# 13 failure
# ----------------------------------------------------------------------------
s = add_slide()
header(s, "12 / 失败分析", "PPO：从退化到挂死，再到协议偏离", "失败不是花絮，是工程能力的一部分")
items = [
    ("s42", "退化", "EOS=0 / trunc=1.0；500 步仍退化；stop rule 触发后继续跑。", RED),
    ("s43", "挂死", "step 312 后约 3h33m 无进度；GPU 0%；kill 后从 resume 继续。", AMBER),
    ("协议", "偏离", "PPO 未按 stop rule 立即停；记录为 protocol deviation。", BLUE),
]
for i, (tag, t, d, col) in enumerate(items):
    y = 2.12 + i * 1.35
    rect(s, 0.65, y, 0.95, 0.95, col, None, True)
    text(s, 0.72, y + 0.28, 0.8, 0.3, tag, 11, WHITE, True, PP_ALIGN.CENTER)
    text(s, 1.82, y + 0.05, 1.4, 0.35, t, 14, NAVY, True)
    text(s, 3.15, y + 0.05, 8.9, 0.75, d, 11.5, SLATE)
text(s, 0.7, 6.05, 11.8, 0.55,
     "处理：PPO 排除出方法结论；保留原始日志与 partial checkpoint；resume 时跳过 PPO。",
     11.5, SLATE)
footer_note(s, "不写“PPO 方法失败”；只写实现/稳定性失败，且不作为方法证据。")
notes(s, "失败页要讲“怎么定位、怎么隔离、怎么防止污染结论”，不是自曝。")

# ----------------------------------------------------------------------------
# 14 abstention
# ----------------------------------------------------------------------------
s = add_slide()
header(s, "13 / 业务", "风险—覆盖：RL 是否让模型“知道自己不会”", "无 gold confidence；K12 校准 5% 风险；E_business 评测")
# pipeline
for i, (t, d, col) in enumerate([
    ("K12 calib", "200 题\n选阈值 tau", TEAL),
    ("no-gold confidence", "8 采样一致性\n不用 gold", BLUE),
    ("target risk 5%", "max coverage\ns.t. wrong ≤ 5%", AMBER),
    ("E_business", "500 题\ncoverage / risk", NAVY),
]):
    x = 0.65 + i * 3.08
    rect(s, x, 2.12, 2.8, 1.35, WHITE, LINE, True)
    rect(s, x, 2.12, 2.8, 0.07, col)
    text(s, x + 0.15, 2.28, 2.5, 0.3, t, 11, NAVY, True)
    text(s, x + 0.15, 2.65, 2.5, 0.65, d, 9.5, GRAY)
    if i < 3:
        text(s, x + 2.83, 2.6, 0.2, 0.25, "›", 15, GRAY, True)
bullets(s, 0.7, 3.8, 5.8, 2.2, [
    "coverage：接受比例",
    "wrong-accept：接受里答错比例",
    "review rate：转人工比例",
], 12.5)
bullets(s, 6.8, 3.8, 5.7, 2.2, [
    "K12 ⊂ A6，不是 A6 的 held-out",
    "E_business ⊂ E_GSM8K，不是第二 test",
    "E pass@1 仍只评一次",
], 12.5)
rect(s, 0.65, 5.95, 12.0, 0.55, LIGHT, LINE, True)
text(s, 0.9, 6.06, 11.4, 0.3,
     "状态：已完成；GRPO coverage 最高，DAPO wrong-accept 最差。",
     11.5, GRAY)
footer_note(s, "业务结果已完成：GRPO coverage 最高，DAPO wrong-accept 最差。")
notes(s, "abstention 页讲设计，明确还在跑；不要编 coverage 数字。")


# ----------------------------------------------------------------------------
# 15 heldout
# ----------------------------------------------------------------------------
s = add_slide()
header(s, "14 / 补充实验", "B_band held-out：RL 学到分布内行为", "完整 204 条；DAPO s42 有 1 条 verifier timeout")
rows = [
    ["Arm", "pass@1", "说明"],
    ["SFT", "18.63%", "起点"],
    ["GRPO s42 / s43", "21.57% / 22.06%", "2seed 均值 21.81%"],
    ["DAPO s42 / s43", "22.06% / 26.47%", "2seed 均值 24.26%"],
]
table(s, rows, 0.65, 2.12, 7.2, 2.25, [1.6, 2.0, 3.0], 11.5,
      align=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.LEFT], first_col_bold=True)
rect(s, 8.1, 2.12, 4.55, 2.25, LIGHT, LINE, True)
text(s, 8.35, 2.30, 4.0, 0.3, "读数", 11, TEAL, True)
text(s, 8.35, 2.65, 4.0, 1.6,
     "SFT 18.63%\nGRPO 21.81%\nDAPO 24.26%\n\n分布内方向性提升",
     11.5, NAVY)
text(s, 0.7, 4.8, 11.9, 1.1,
     "但 E 主结果仍是：DAPO vs GRPO -0.22pp，不显著。\n"
     "结论：RL 可能改善 B_band 分布内行为，但没有迁移到 E 四 benchmark。",
     12.5, SLATE)
footer_note(s, "held-out 只作分布内诊断；不写“DAPO 泛化更好”。")
notes(s, "held-out 204 条：SFT 18.63、GRPO 21.81、DAPO 24.26；但 E 仍 null，说明分布内适应没有迁移。")

# ----------------------------------------------------------------------------
# 16 passk + abstention
# ----------------------------------------------------------------------------
s = add_slide()
header(s, "15 / 补充实验", "pass@k 与 abstention：没有形成业务优势", "pass@k n=250；abstention K12 校准 5% 风险")
rows = [
    ["pass@k（250）", "pass@1", "pass@4", "pass@8"],
    ["SFT", "28.25%", "49.50%", "58.00%"],
    ["GRPO 2seed", "30.30%", "50.95%", "60.00%"],
    ["DAPO 2seed", "29.53%", "50.55%", "59.20%"],
]
table(s, rows, 0.65, 2.12, 5.9, 2.1, [1.7, 1.3, 1.3, 1.3], 10,
      align=[PP_ALIGN.LEFT] + [PP_ALIGN.CENTER] * 3, first_col_bold=True)
rows2 = [
    ["abstention", "coverage", "wrong-accept"],
    ["SFT", "50.0%", "6.4%"],
    ["GRPO", "55.4%", "6.5%"],
    ["DAPO", "52.0%", "8.5%"],
]
table(s, rows2, 6.95, 2.12, 5.7, 2.1, [1.8, 1.7, 1.8], 10,
      align=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER], first_col_bold=True)
text(s, 0.7, 4.62, 11.9, 1.3,
     "DAPO pass@8 均值 59.2% < GRPO 60.0%；abstention 的 wrong-accept 8.5% > GRPO 6.5%。\n"
     "结论：DAPO 没有稳定改善采样覆盖，也没有改善风险—覆盖。",
     12, SLATE)
footer_note(s, "pass@k 与 abstention 都是 secondary；E primary 不变。")
notes(s, "pass@k：DAPO pass@8 59.2 低于 GRPO 60.0；abstention：DAPO wrong-accept 8.5 最差。")

# ----------------------------------------------------------------------------
# 17 scale17b
# ----------------------------------------------------------------------------
s = add_slide()
header(s, "16 / 补充实验", "1.7B 最小 scale check：方向性 +1.4pp", "100 步 / group_size 4 / 单 seed / E_math500")
rows = [
    ["1.7B arm", "E_math500 pass@1", "format"],
    ["SFT", "49.80%", "76.0%"],
    ["GRPO", "51.00%", "80.6%"],
    ["DAPO", "52.40%", "83.4%"],
]
table(s, rows, 0.65, 2.15, 7.2, 2.2, [2.0, 2.6, 1.5], 11.5,
      align=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER], first_col_bold=True)
rect(s, 8.1, 2.15, 4.55, 2.2, LIGHT, LINE, True)
text(s, 8.35, 2.33, 4.0, 0.3, "怎么读", 11, TEAL, True)
text(s, 8.35, 2.68, 4.0, 1.5,
     "DAPO vs GRPO：+1.4pp\nDAPO vs SFT：+2.6pp\n\n方向性，不显著",
     11, NAVY)
text(s, 0.7, 4.72, 11.9, 1.2,
     "边界：0.6B DAPO E_math500 57.6%，仍高于 1.7B DAPO 52.4%。\n"
     "1.7B 只有 100 步、单 seed，不能证明“0.6B null 是容量导致”，也不能外推 7B。",
     11.5, SLATE)
footer_note(s, "1.7B scale 只回答“方向性是否值得继续追”，不是显著性检验。")
notes(s, "1.7B：SFT 49.8、GRPO 51.0、DAPO 52.4；方向性 +1.4，但步数/seed 不足，不能宣称容量结论。")

# ----------------------------------------------------------------------------
# 15 contribution
# ----------------------------------------------------------------------------
s = add_slide()
header(s, "17 / 个人贡献", "我实际负责的不是“跑脚本”", "从设计、执行、审计到失败定位")
cards = [
    ("设计", "预注册 / gate-full / E once / MDE"),
    ("执行", "SFT、DPO、PPO、GRPO、DAPO、LOO、远端恢复"),
    ("审计", "数据切分、CI、LOO、失败隔离、版本记录"),
    ("交付", "配置、脚本、结果、过程文档、可复现 manifest"),
]
for i, (t, d) in enumerate(cards):
    x = 0.65 + (i % 2) * 6.15
    y = 2.12 + (i // 2) * 1.7
    rect(s, x, y, 5.85, 1.42, WHITE, LINE, True)
    rect(s, x, y, 0.06, 1.42, TEAL)
    text(s, x + 0.22, y + 0.18, 5.4, 0.3, t, 15, NAVY, True)
    text(s, x + 0.22, y + 0.62, 5.3, 0.55, d, 11, GRAY)
text(s, 0.7, 5.7, 11.8, 0.6,
     "最能证明能力的不是 +1.28pp，而是：负结果可解释、失败可隔离、实验可复现。",
     13, NAVY, True)
footer_note(s, "面试时用 30 秒讲这张：设计、执行、审计、交付各一句。")
notes(s, "个人贡献页是简历落点：不要只说“我跑了实验”，要说“我设计了判定标准并守住它”。")

# ----------------------------------------------------------------------------
# 16 conclusion
# ----------------------------------------------------------------------------
s = add_slide()
rect(s, 0, 0, SW, SH, NAVY)
text(s, 0.8, 0.65, 10, 0.35, "18 / CONCLUSION", 11, TEAL, True)
text(s, 0.8, 1.05, 11.7, 0.8, "结论与下一步", 32, WHITE, True)
rect(s, 0.8, 1.98, 4.0, 0.04, TEAL)
text(s, 0.8, 2.3, 5.6, 0.3, "已经可以写", 11, TEAL, True)
text(s, 0.8, 2.68, 5.6, 1.7,
     "SFT 选 A2；\nDAPO 未显著优于 GRPO；\nDAPO vs SFT +1.28pp，不显著；\nRL 在 B_band 分布内有提升；\n1.7B DAPO +1.4pp，不显著。",
     13.5, WHITE)
text(s, 0.8, 4.45, 5.6, 0.3, "不能写", 11, RED, True)
text(s, 0.8, 4.82, 5.6, 1.4,
     "DAPO 显著；\nRL 无效；\n容量是唯一原因。",
     13, RGBColor(0xFB, 0xBF, 0xBF))
text(s, 7.0, 2.3, 5.6, 0.3, "下一步", 11, TEAL, True)
bullets(s, 7.0, 2.68, 5.4, 3.0, [
    "最终报告：负结果 + 可复现包",
    "1.7B 扩 seed / 7B scale：仅在有资源时",
    "业务侧：先解决 DAPO wrong-accept",
    "面试材料：负结果 + 边界 + 失败定位",
], 12, WHITE)
text(s, 0.8, 6.75, 11.0, 0.3, "谢谢  ·  欢迎追问统计口径、失败定位与数据切分", 10, RGBColor(0x94, 0xA3, 0xB8))
notes(s, "收尾：先讲能写的三句，再讲不能写的三句，最后下一步。")

prs.save(PPTX)
print(f"saved: {PPTX}")
print(f"slides: {len(prs.slides)}")

