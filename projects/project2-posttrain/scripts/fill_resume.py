"""Fill the base resume template with 詹豪鑫's information."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "resume"
SRC = OUT / "算法实习生_基础简历_20261208.docx"
DOCX = OUT / "詹豪鑫_算法实习生_简历_20261208.docx"


def set_text(p, text):
    """Replace paragraph text while keeping paragraph-level formatting and first run style."""
    if not p.runs:
        p.add_run(text)
        return
    p.runs[0].text = text
    for r in list(p.runs[1:]):
        r._element.getparent().remove(r._element)


def main():
    d = Document(str(SRC))
    paras = d.paragraphs

    # header
    set_text(paras[0], "詹豪鑫")
    set_text(paras[1], "18864495624  ｜  zhanhaoxin26e@ict.ac.cn  ｜  北京")

    # education: replace one template row with master + bachelor rows
    master = paras[4]
    set_text(master, "中国科学院计算技术研究所　硕士 · 人工智能\t2026.09–2029.06（预计）")
    new_p = deepcopy(master._p)
    master._p.addnext(new_p)
    bachelor = Paragraph(new_p, master._parent)
    set_text(bachelor, "南京理工大学　本科 · 软件工程\t2022.09–2026.06")

    # remove GPA line (no data provided)
    if "GPA" in paras[5].text:
        paras[5]._element.getparent().remove(paras[5]._element)

    # remove awards section (no data provided)
    for p in list(d.paragraphs):
        if p.text.strip() == "荣誉奖项":
            p._element.getparent().remove(p._element)
        elif "奖学金 / 竞赛 / 论文 / 开源项目" in p.text:
            p._element.getparent().remove(p._element)

    d.save(str(DOCX))
    print("saved", DOCX)


if __name__ == "__main__":
    main()
