# -*- coding: utf-8 -*-
"""Auditor 第二组独立核对：ppl token 数异常来源 + 答案抽取歧义量化"""
import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\33709\Desktop\大模型后训练实习\projects\sft-peft-lab")
RES = ROOT / "results"
OUT = Path(r"C:\Users\33709\Desktop\大模型后训练实习\reviews\_recompute2_out.txt")
L = []


def p(s=""):
    L.append(str(s))


# ---------- 1. ppl: 用真实 tokenizer 复算 chunk 数/token 数 ----------
p("=" * 78)
p("PART A  ppl 的 tokens 字段差异来源（用本地 tokenizer 复算 chunk 数）")
p("=" * 78)
from transformers import AutoTokenizer  # noqa: E402

tok = AutoTokenizer.from_pretrained(r"D:\models\Qwen3-0.6B-Base", trust_remote_code=True)
docs = []
with open(ROOT / "data" / "general_holdout.jsonl", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line:
            docs.append(json.loads(line)["text"])
p(f"docs={len(docs)}")
MAXLEN = 1024
full_tokens = 0       # sum of len(ids) (包含每段第一个 token)
shift_tokens = 0      # sum of len(chunk)-1 (不含每个 chunk 的第一个 token)
n_chunks = 0
short_skipped = 0
for doc in docs:
    ids = tok(doc, add_special_tokens=False)["input_ids"]
    full_tokens += len(ids)
    for i in range(0, len(ids), MAXLEN):
        chunk = ids[i:i + MAXLEN]
        if len(chunk) >= 16:
            n_chunks += 1
            shift_tokens += len(chunk) - 1
        else:
            short_skipped += 1
p(f"sum(len(ids)) 全 token={full_tokens}   [旧 ppl 文件的 tokens 字段=953871]")
p(f"chunk 数={n_chunks}  [新旧 tokens 差=953871-951770=2101]")
p(f"sum(len(chunk)-1)={shift_tokens}  [新 ppl 文件 tokens 字段=951770]")
p(f"被跳过的 <16 token chunk 数={short_skipped}")
p(f"结论：旧版 tokens = 全 token（含每段首 token）；新版 tokens = 全 token - chunk 数（首 token 无法被预测）。"
  f"差值 {full_tokens - shift_tokens} == chunk 数 {n_chunks}: {full_tokens - shift_tokens == n_chunks}")
p("=> 除 A4 外的 9 个 ppl 文件由旧版 eval_ppl.py 生成（报告 §5 也承认 A4 的 ppl 因 AdaLoRA bug 改成了手动 NLL），")
p("   A4 的 ppl 由新版生成。两版 tokens 口径不同，直接横比 A4 的 +0.5% 结论不可靠。")
p(f"   若旧版只是分母多算了 chunk 数（分子 nll 正确），则旧 ppl 相对新版口径低估约 "
  f"{(1 - (shift_tokens / full_tokens)) * 100:.3f}% 量级（ppl_new ≈ ppl_old^(full/shift)）。")
p(f"   base: old={19.970372:.6f} -> 折算到相同口径 ≈ {19.970372 ** (full_tokens / shift_tokens):.6f}")
p(f"   a4  (新版口径) = 20.060196；折算后 base 与 a4 对比 = {20.060196 / (19.970372 ** (full_tokens / shift_tokens)) - 1:+.2%}")

# ---------- 2. 答案抽取：#### 标题误匹配风险 ----------
p()
p("=" * 78)
p("PART B  答案抽取规则（utils.extract_pred）的歧义/误匹配风险")
p("=" * 78)
NUM = r"-?\d[\d,]*(?:\.\d+)?"


def utils_extract_pred(text):
    m = re.findall(r"####\s*(" + NUM + ")", text)
    if m:
        return m[-1].replace(",", "").rstrip(".")
    nums = re.findall(NUM, text)
    return nums[-1].replace(",", "").rstrip(".") if nums else None


tot = heading_like = heading_correct = 0
multi_pred = 0
examples = []
head_pattern = re.compile(r"####\s*(" + NUM + r")(\s*[.、:：]|\s+[\u4e00-\u9fff])")
for jf in sorted(RES.glob("eval_*.preds.jsonl")):
    for line in open(jf, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        text = r.get("output") or ""
        tot += 1
        matches = re.findall(r"####\s*(" + NUM + r")", text)
        if len(matches) > 1:
            multi_pred += 1
        if head_pattern.search(text):
            heading_like += 1
            if r.get("correct"):
                heading_correct += 1
                if len(examples) < 5:
                    examples.append((jf.name, r["id"], r.get("pred"), r.get("gold")))
p(f"全部预测条数={tot}")
p(f"输出中出现 >=2 个 '#### 数字' 的条数={multi_pred}（多 #### 时取最后一个）")
p(f"出现 '#### 数字.' / '#### 数字、' / '#### 数字 中文' 这类 标题/序号 形式的条数={heading_like}；其中被判 correct 的={heading_correct}")
p(f"例子(name,id,pred,gold)={examples}")

# ---------- 3. 判分规则：数值容差与字符串 fallback 覆盖 ----------
p()
p("=" * 78)
p("PART C  判分规则边界")
p("=" * 78)
tests = [
    ("18", "18.0", True), ("1,234", "1234", True), ("18.", "18", True),
    ("018", "18", True), ("-3", "3", False), ("5%", "5", True),
    ("abc", "5", False), (None, "5", False), ("5", None, False),
]
for pred, gold, exp in tests:
    try:
        got = abs(float(pred) - float(gold)) < 1e-4 if pred is not None and gold is not None else False
    except (TypeError, ValueError):
        got = str(pred).strip() == str(gold).strip()
    p(f"  pred={pred!r:<8} gold={gold!r:<8} -> {got}  (期望 {exp}) {'OK' if got == exp else '<<< 不一致'}")

OUT.write_text("\n".join(L), encoding="utf-8")
print("written", OUT)
