"""Build a one-page A4 algorithm-intern resume (base template with fill-in fields)."""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "resume"
OUT.mkdir(parents=True, exist_ok=True)
DOCX = OUT / "算法实习生_基础简历_20261208.docx"

INK = RGBColor(0x1A, 0x1A, 0x1A)
MUTED = RGBColor(0x55, 0x55, 0x55)
ACCENT = RGBColor(0x1F, 0x4E, 0x79)
LIGHT = RGBColor(0x66, 0x66, 0x66)
FONT = "Microsoft YaHei"


def set_run_font(run, size=10.5, bold=False, color=INK, italic=False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    r = run._element
    rPr = r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:eastAsia"), FONT)
    rFonts.set(qn("w:ascii"), FONT)
    rFonts.set(qn("w:hAnsi"), FONT)


def p(doc, text="", size=10.5, bold=False, color=INK, before=0, after=2,
      align=WD_ALIGN_PARAGRAPH.LEFT, line=1.05, indent=None, hanging=None):
    para = doc.add_paragraph()
    para.alignment = align
    pf = para.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    if indent is not None:
        pf.left_indent = Cm(indent)
    if hanging is not None:
        pf.first_line_indent = Cm(-hanging)
    if text:
        r = para.add_run(text)
        set_run_font(r, size, bold, color)
    return para


def rich(doc, parts, size=10.3, before=0, after=2, line=1.06,
         indent=0.45, hanging=0.45):
    """parts: list of (text, bold)."""
    para = doc.add_paragraph()
    pf = para.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    pf.left_indent = Cm(indent)
    pf.first_line_indent = Cm(-hanging)
    for text, bold in parts:
        r = para.add_run(text)
        set_run_font(r, size, bold, INK)
    return para


def section(doc, title, before=7):
    para = doc.add_paragraph()
    pf = para.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(3)
    pf.line_spacing = 1.0
    r = para.add_run(title)
    set_run_font(r, 11.5, True, ACCENT)
    # bottom border
    pPr = para._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "1F4E79")
    pBdr.append(bottom)
    pPr.append(pBdr)
    return para


def project_title(doc, name, date):
    para = doc.add_paragraph()
    pf = para.paragraph_format
    pf.space_before = Pt(4)
    pf.space_after = Pt(2)
    pf.line_spacing = 1.0
    pf.tab_stops.add_tab_stop(Cm(17.6), WD_TAB_ALIGNMENT.RIGHT)
    r = para.add_run(name)
    set_run_font(r, 10.8, True, INK)
    r2 = para.add_run("\t" + date)
    set_run_font(r2, 9.5, False, LIGHT)
    return para


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(1.35)
    sec.bottom_margin = Cm(1.25)
    sec.left_margin = Cm(1.7)
    sec.right_margin = Cm(1.7)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(10.5)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    normal.paragraph_format.space_after = Pt(2)
    normal.paragraph_format.line_spacing = 1.05

    # header
    name = doc.add_paragraph()
    name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    name.paragraph_format.space_after = Pt(2)
    r = name.add_run("[姓名]")
    set_run_font(r, 22, True, INK)
    contact = doc.add_paragraph()
    contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
    contact.paragraph_format.space_after = Pt(2)
    r = contact.add_run("[手机]  ｜  [邮箱]  ｜  [GitHub]  ｜  [所在城市]")
    set_run_font(r, 9.3, False, MUTED)
    objective = doc.add_paragraph()
    objective.alignment = WD_ALIGN_PARAGRAPH.CENTER
    objective.paragraph_format.space_after = Pt(1)
    r = objective.add_run("求职意向：算法实习生（LLM 后训练 / 强化学习 / 大模型应用）")
    set_run_font(r, 10.2, False, ACCENT)

    # education
    section(doc, "教育背景", before=8)
    para = doc.add_paragraph()
    pf = para.paragraph_format
    pf.space_after = Pt(2)
    pf.tab_stops.add_tab_stop(Cm(17.6), WD_TAB_ALIGNMENT.RIGHT)
    r = para.add_run("[学校名称]　[本科 / 硕士] · [专业]")
    set_run_font(r, 10.6, True, INK)
    r2 = para.add_run("\t[2022.09–2026.06]")
    set_run_font(r2, 9.5, False, LIGHT)
    p(doc, "GPA：[3.x / 4.0]（专业前 [x]%）　主修：机器学习、深度学习、自然语言处理、数据结构、概率统计", 9.9, False, MUTED, after=1)

    # skills
    section(doc, "专业技能", before=6)
    skills = [
        ("编程与框架：", "Python / C++；PyTorch、Transformers、PEFT、vLLM、HuggingFace"),
        ("后训练：", "SFT、LoRA / DoRA / QLoRA；DPO、PPO、GRPO、DAPO；reward / verifier 设计"),
        ("评测与工程：", "pass@1 / pass@k、paired bootstrap、MDE / CI；Linux、Git、Shell、GPU 训练"),
    ]
    for head, body in skills:
        rich(doc, [("•  ", False), (head, True), (body, False)], size=10.2, after=1)
    # project 2
    section(doc, "项目经历", before=6)
    project_title(doc, "Qwen3 0.6B/1.7B 数学推理后训练与 RL 方法判断", "2026.10–2026.12")
    p2 = [
        ("后训练体系：", "搭建预注册实验链：SFT 选型 → DPO/PPO/GRPO/DAPO 7-arm → gate → E-once；MDE 1.5pp + paired bootstrap（10k）+ 2 seed，E 2,519 题、100 GPU·h 预算内。"),
        ("结果与归因：", "E 上 DAPO 40.84% vs GRPO 40.62%（Δ=GRPO−DAPO −0.22pp，95% CI 跨 0）；held-out +5.63pp 未迁移到 E（+1.28pp），输出 no-go 决策。"),
        ("工程与隔离：", "修复 verifier 病态 LaTeX 死锁，subprocess 硬超时使 held-out 96/204→204/204；PPO 退化/挂死隔离为 invalid，避免污染方法结论。"),
    ]
    for head, body in p2:
        rich(doc, [("•  ", False), (head, True), (body, False)], size=10.0, after=1)
    rich(doc, [("•  ", False), ("规模边界：", True), ("补充 1.7B 方向性检查（E_math500 DAPO 52.4% vs GRPO 51.0% / SFT 49.8%；100 步 / G=4 / 单 seed），仅作边界，不作容量结论。", False)], size=10.0, after=1)
    # project 1
    project_title(doc, "Qwen3-0.6B GSM8K SFT / PEFT 消融实验", "2026")
    p1 = [
        ("实验设计：", "完成 9 组配置 + A1 重复 seed（10 个训练 run），覆盖 LoRA r16/r64、DoRA、AdaLoRA、QLoRA、全参与 q/v、attention、MLP target module；统一 pass@1 / 格式 / PPL / 效率评测。"),
        ("关键发现：", "base 39.88% → A1 53.68%，格式错误 92.4% → 1.9%，长度 291 → 128；LoRA/DoRA/全参在 SE≈1.4pp 下无稳定差异，AdaLoRA −4.28pp、QLoRA −2.77pp 作为负结果/权衡报告。"),
    ]
    for head, body in p1:
        rich(doc, [("•  ", False), (head, True), (body, False)], size=10.0, after=1)

    # awards
    section(doc, "荣誉奖项", before=6)
    rich(doc, [("•  ", False), ("[奖学金 / 竞赛 / 论文 / 开源项目，按实际填写；没有可删除本行]", False)], size=10.0, after=1)

    # self evaluation
    section(doc, "自我评价", before=6)
    p(doc, "具备从数据、训练、评测到归因的完整闭环经验；重视预注册、可复现和负结果分析；能独立定位训练/评测链路问题。", 10.0, False, INK, after=0)

    doc.save(DOCX)
    print("saved", DOCX)


if __name__ == "__main__":
    build()
