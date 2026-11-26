# -*- coding: utf-8 -*-
"""Auditor 独立重算脚本（只读项目数据；输出到 reviews/_recompute_out.txt）"""
import json
import math
import re
from pathlib import Path

ROOT = Path(r"C:\Users\33709\Desktop\大模型后训练实习\projects\sft-peft-lab")
RES = ROOT / "results"
DATA = ROOT / "data" / "processed"
OUT = Path(r"C:\Users\33709\Desktop\大模型后训练实习\reviews\_recompute_out.txt")
L = []


def p(s=""):
    L.append(str(s))


# ---------- 独立实现的抽取/判分（按文档规则，不 import utils） ----------
NUM = r"-?\d[\d,]*(?:\.\d+)?"


def norm_num(s):
    return s.replace(",", "").rstrip(".")


def doc_extract_pred(text):
    """文档规则：优先最后一个 #### 后的数字；否则兜底最后一个数字。"""
    segs = text.split("####")
    if len(segs) > 1:
        m = re.search(NUM, segs[-1])
        if m:
            return norm_num(m.group(0))
    nums = re.findall(NUM, text)
    return norm_num(nums[-1]) if nums else None


def doc_extract_gold(answer):
    segs = answer.split("####")
    if len(segs) < 2:
        return None
    m = re.search(NUM, segs[-1])
    return norm_num(m.group(0)) if m else None


def utils_extract_pred(text):
    """与 src/utils.py 逐字一致的内联副本，用于检测 preds 与当前代码是否同版。"""
    m = re.findall(r"####\s*(" + NUM + ")", text)
    if m:
        return m[-1].replace(",", "").rstrip(".")
    nums = re.findall(NUM, text)
    return nums[-1].replace(",", "").rstrip(".") if nums else None


def utils_extract_gold(answer):
    m = re.search(r"####\s*(" + NUM + ")", answer)
    if not m:
        return None
    return m.group(1).replace(",", "").rstrip(".")


def num_eq(a, b):
    if a is None or b is None:
        return False
    try:
        return abs(float(a) - float(b)) < 1e-4
    except (TypeError, ValueError):
        return str(a).strip() == str(b).strip()


# ---------- 数据 ----------
test_rows = [json.loads(x) for x in open(DATA / "test.jsonl", encoding="utf-8") if x.strip()]
train_rows = [json.loads(x) for x in open(DATA / "train.jsonl", encoding="utf-8") if x.strip()]
dev_rows = [json.loads(x) for x in open(DATA / "dev.jsonl", encoding="utf-8") if x.strip()]
gold_by_id = {r["id"]: r for r in test_rows}
q_by_id = {r["id"]: r["question"] for r in test_rows}

p("=" * 78)
p("SECTION 0  数据规模")
p("=" * 78)
p(f"train={len(train_rows)} dev={len(dev_rows)} test={len(test_rows)}  (报告声称 7273/200/1319)")
dev_ids = {r["id"] for r in dev_rows}
train_ids = {r["id"] for r in train_rows}
test_ids = {r["id"] for r in test_rows}
p(f"dev∩train id 交集={len(dev_ids & train_ids)}  train ids 连续={sorted(train_ids)==list(range(min(train_ids),min(train_ids)+len(train_ids)))}  test ids 连续={sorted(test_ids)==list(range(min(test_ids),min(test_ids)+len(test_ids)))}")
p(f"dev+train 是否覆盖原 train 全集：{len(dev_ids)+len(train_ids)}，重叠={len(dev_ids&train_ids)}")
p(f"test id 范围 {min(test_ids)}..{max(test_ids)}；train id 范围 {min(train_ids)}..{max(train_ids)}")
missing_gold = [r["id"] for r in test_rows if doc_extract_gold(r["answer"]) is None]
p(f"test 中答案无 #### 数字的条数={len(missing_gold)}")
# train 里被 SFTDataset 过滤的样本（response token >=2 才会保留，无法不加载 tokenizer 精确判断；先看答案长度）
p(f"train 答案最短字符数={min(len(r['answer']) for r in train_rows)}；train 中答案文本<4 字符的条数={sum(1 for r in train_rows if len(r['answer'].strip())<4)}")

# ---------- 评测 json vs preds 重算 ----------
p()
p("=" * 78)
p("SECTION 1  eval_*.json 独立重算（accuracy / format_error / 判分 / gold / id）")
p("=" * 78)
eval_files = sorted(RES.glob("eval_*.json"))
summary = []
for jf in eval_files:
    tag = jf.stem.replace("eval_", "")
    d = json.load(open(jf, encoding="utf-8"))
    pf = jf.with_suffix(".preds.jsonl")
    line = f"[{tag}] json: n={d.get('n')} acc={d.get('accuracy')!r} fmt_err={d.get('format_error_rate')!r} avg_len={d.get('avg_output_tokens')!r}"
    p(line)
    if not pf.exists():
        p("   !! 无 preds 文件，无法重算")
        continue
    preds = [json.loads(x) for x in open(pf, encoding="utf-8") if x.strip()]
    n = len(preds)
    ids = [r["id"] for r in preds]
    # 1) 覆盖 test 全集/顺序/重复
    id_ok = len(set(ids)) == n
    order_ok = ids == [r["id"] for r in test_rows]
    cover_ok = set(ids) == test_ids
    # 2) stored correct vs 独立判分
    bad_correct = []
    bad_gold = []
    bad_pred_doc = []
    bad_pred_utils = []
    bad_fmt = []
    my_correct = 0
    for r in preds:
        gold_src = gold_by_id.get(r["id"])
        exp_gold = utils_extract_gold(gold_src["answer"]) if gold_src else None
        if r.get("gold") != exp_gold:
            bad_gold.append((r["id"], r.get("gold"), exp_gold))
        ok = num_eq(r.get("pred"), r.get("gold"))
        if bool(r.get("correct")) != ok:
            bad_correct.append((r["id"], r.get("correct"), r.get("pred"), r.get("gold"), ok))
        my_correct += int(ok)
        text = r.get("output") or ""
        pd = doc_extract_pred(text)
        pu = utils_extract_pred(text)
        if r.get("pred") != pd:
            bad_pred_doc.append((r["id"], r.get("pred"), pd, text[-160:]))
        if r.get("pred") != pu:
            bad_pred_utils.append((r["id"], r.get("pred"), pu, text[-160:]))
        if bool(r.get("format_ok")) != ("####" in text):
            bad_fmt.append((r["id"], r.get("format_ok")))
    acc_stored = sum(1 for r in preds if r.get("correct")) / n
    acc_indep = my_correct / n
    fmt_err = sum(1 for r in preds if not r.get("format_ok")) / n
    p(f"   preds: n={n} ids唯一={id_ok} 顺序与test一致={order_ok} 覆盖test全id={cover_ok}")
    p(f"   重算 acc(用 preds.correct)={acc_stored:.6f} -> {acc_stored*100:.2f}%  |  json={d.get('accuracy'):.6f} | 差异={abs(acc_stored-(d.get('accuracy') or 0)):.2e}")
    p(f"   重算 acc(独立判分 pred vs gold)={acc_indep:.6f} ({my_correct}/{n})")
    p(f"   重算 format_error_rate={fmt_err:.6f} -> {fmt_err*100:.2f}% | json={d.get('format_error_rate'):.6f} | 差异={abs(fmt_err-(d.get('format_error_rate') or 0)):.2e}")
    p(f"   不一致计数: correct={len(bad_correct)} gold={len(bad_gold)} pred_vs_文档规则={len(bad_pred_doc)} pred_vs_utils={len(bad_pred_utils)} format_ok={len(bad_fmt)}")
    if bad_gold[:3]:
        p(f"   gold 例子: {bad_gold[:3]}")
    if bad_correct[:3]:
        p(f"   correct 例子: {bad_correct[:3]}")
    if bad_pred_doc[:3]:
        p(f"   pred(文档规则)不一致例子: {bad_pred_doc[:3]}")
    if bad_pred_utils[:3]:
        p(f"   pred(utils)不一致例子: {bad_pred_utils[:3]}")
    summary.append(dict(tag=tag, n=n, acc=acc_stored, fmt=fmt_err, avg=d.get("avg_output_tokens"),
                        json_acc=d.get("accuracy"), json_fmt=d.get("format_error_rate"), file=jf.name))

# ---------- ppl ----------
p()
p("=" * 78)
p("SECTION 2  ppl_*.json 核对")
p("=" * 78)
ppls = {}
for f in sorted(RES.glob("ppl_*.json")):
    d = json.load(open(f, encoding="utf-8"))
    ppls[d.get("tag")] = d
    p(f"[{d.get('tag')}] docs={d.get('docs')} tokens={d.get('tokens')} ppl={d.get('ppl'):.6f} adapter={d.get('adapter')} file={Path(d.get('file','')).name}")
tokset = {d.get("tokens") for d in ppls.values()}
p(f"tokens 取值集合={sorted(tokset)}；若多于 1 个值，说明不同代码版本/不同分词结果 -> ppl 不可直接横比")
if "base" in ppls:
    base = ppls["base"]["ppl"]
    for t, d in sorted(ppls.items()):
        p(f"   {t}: ppl={d['ppl']:.6f}  相对base={((d['ppl']/base)-1)*100:+.2f}%")

# ---------- metrics ----------
p()
p("=" * 78)
p("SECTION 3  metrics.jsonl 训练记录核对")
p("=" * 78)
metrics = [json.loads(x) for x in open(RES / "metrics.jsonl", encoding="utf-8") if x.strip()]
p(f"记录数={len(metrics)}")
for m in metrics:
    p(f"  {m['run_id']:<36} method={m['method']:<8} steps={m['total_steps']} trainable={m['trainable_params']/1e6:.2f}M ({m['trainable_ratio']*100:.2f}%) "
      f"loss={m['final_loss']:.4f} {m['train_seconds']/60:.1f}min peak={m['peak_mem_gb']}GB save_dir={Path(m['save_dir']).name}")
sd_by_dir = {}
for m in metrics:
    sd_by_dir[m["save_dir"]] = m
p(f"按 save_dir 去重后={len(sd_by_dir)} 条（summarize_results.py 的去重 key 就是 save_dir）")
dup_runs = {}
for m in metrics:
    dup_runs.setdefault(m["run_id"], []).append(Path(m["save_dir"]).name)
p(f"按 run_id 组数={len(dup_runs)}；run_id 重名组: {[(k,v) for k,v in dup_runs.items() if len(v)>1]}")

# ---------- 表/报告数字对账 ----------
p()
p("=" * 78)
p("SECTION 4  主表/报告/汇总 数字对账（用原始文件重算后检查字符串是否出现）")
p("=" * 78)
# 每个配置: eval tag, ppl tag, metrics 找 run_id/save_dir 特征
CFG = [
    ("A0", "base", "base", None),
    ("A1", "a1", "a1", "a1_lora_r16_all"),
    ("A1s43", "a1_seed43", None, "a1_seed43"),
    ("A2", "a2_lora_r64_all", "a2", "a2_lora_r64_all"),
    ("A3", "a3_dora_r16_all", "a3", "a3_dora_r16_all"),
    ("A3m", "a3_dora_merged", None, "a3_dora_r16_all"),
    ("A4", "a4_adalora", "a4_adalora", "a4_adalora_r32to16"),
    ("A5", "a5_qlora", "a5", "a5_qlora_r16_all"),
    ("A6", "a6_full", "a6_full", "a6_full"),
    ("B1", "b1_qv", "b1_qv", "b1_qv"),
    ("B2", "b2_attn", "b2_attn", "b2_attn"),
    ("B3", "b3_mlp", "b3_mlp", "b3_mlp"),
]
by_tag = {s["tag"]: s for s in summary}
mt = (RES / "main_table.md").read_text(encoding="utf-8")
rp = (ROOT / "reports" / "report_v2.md").read_text(encoding="utf-8")
sm = (RES / "summary.md").read_text(encoding="utf-8")
for name, etag, ptag, sdir in CFG:
    e = by_tag.get(etag)
    if not e:
        p(f"{name}: 缺 eval tag {etag}")
        continue
    acc = f"{e['acc']*100:.2f}%"
    fmt = f"{e['fmt']*100:.2f}%"
    avl = f"{e['avg']:.1f}"
    ppl = ppls.get(ptag, {}).get("ppl") if ptag else None
    ppl_s = f"{ppl:.3f}" if ppl else "—"
    mrec = None
    if sdir:
        for m in metrics:
            if Path(m["save_dir"]).name == sdir:
                mrec = m
    params_s = f"{mrec['trainable_params']/1e6:.2f}M" if mrec else "—"
    ratio_s = f"{mrec['trainable_ratio']*100:.2f}%" if mrec else "—"
    mins = f"{mrec['train_seconds']/60:.1f}" if mrec else "—"
    loss = f"{mrec['final_loss']:.4f}" if mrec else "—"
    mem = f"{mrec['peak_mem_gb']:.2f}" if mrec else "—"
    checks = []
    for label, val, doc in [("acc", acc, mt), ("acc", acc, rp), ("fmt", fmt, mt), ("fmt", fmt, rp),
                            ("avg", avl, mt), ("avg", avl, rp), ("ppl", ppl_s, mt), ("ppl", ppl_s, rp),
                            ("params", params_s, mt), ("params", params_s, rp), ("ratio", ratio_s, mt),
                            ("mins", mins, mt), ("mins", mins, rp), ("loss", loss, mt),
                            ("mem", mem, mt)]:
        if label == "avg" and name in ("A0",):
            pass
        found = val in doc
        checks.append((label, val, found))
    bad = [(lab, val) for lab, val, ok in checks if not ok]
    p(f"{name:<6} acc={acc:<8} fmt={fmt:<7} avg={avl:<6} ppl={ppl_s:<8} params={params_s:<7} ratio={ratio_s:<6} {mins}min loss={loss} mem={mem}GB  -> 表/报告缺失: {bad if bad else '全部命中'}")

# A1 均值/标准差
if "a1" in by_tag and "a1_seed43" in by_tag:
    x = [by_tag["a1"]["acc"], by_tag["a1_seed43"]["acc"]]
    mean = sum(x) / 2
    stdev = math.sqrt(sum((v - mean) ** 2 for v in x) / (len(x) - 1))
    p(f"\nA1 两 seed: {x[0]*100:.2f}% / {x[1]*100:.2f}%  均值={mean*100:.2f}%  样本标准差(ddof=1)={stdev*100:.3f} 点  极差={abs(x[0]-x[1])*100:.2f} 点")
    p(f"  报告声称 '均值 53.11，标准差约 0.8'；声称 A2/A3/A6 '与A1均值差≤1.1点、约1.4σ内'")
    for nm, tag in [("A2", "a2_lora_r64_all"), ("A3", "a3_dora_r16_all"), ("A6", "a6_full")]:
        v = by_tag[tag]["acc"]
        p(f"    {nm} {v*100:.2f}%  相对A1均值差={(mean-v)*100:+.2f}点 ({abs(mean-v)/stdev:+.2f}σ)  相对A1_seed42差={(x[0]-v)*100:+.2f}点 ({abs(x[0]-v)/stdev:+.2f}σ)")
    # 其它 delta 口径核对
    for nm, tag, claimed in [("A5 QLoRA", "a5_qlora", -2.8), ("B1", "b1_qv", -4.3), ("B2", "b2_attn", -2.7), ("B3", "b3_mlp", -0.9)]:
        v = by_tag[tag]["acc"]
        p(f"    {nm}: 相对A1均值差={(mean-v)*100:+.2f} 相对A1_seed42差={(x[0]-v)*100:+.2f}  文档声称={claimed:+.1f}")

# ---------- summary.md 可复现性 ----------
p()
p("=" * 78)
p("SECTION 5  summary.md 是否能由当前 results/ 经 summarize_results.py 重新生成")
p("=" * 78)
eval_tags_now = sorted(by_tag.keys())
p(f"当前 eval_*.json 的 tag={eval_tags_now}")
rows_in_summary = [ln for ln in sm.splitlines() if ln.startswith("| ") and "---" not in ln]
tags_in_summary = []
for ln in sm.splitlines():
    m = re.match(r"\|\s*([a-z0-9_]+)\s*\|", ln)
    if m and m.group(1) not in ("tag", "run_id"):
        tags_in_summary.append(m.group(1))
p(f"summary.md 中的 tag 集合={sorted(set(tags_in_summary))}")
p(f"summary.md 出现但 results/ 中已无对应文件的 tag={sorted(set(tags_in_summary)-set(eval_tags_now))}")
train_rows_summary = sm.split("## GSM8K")[0].count("\n| ")
p(f"summary.md 训练表行数(含表头)={train_rows_summary}；当前 metrics.jsonl 按 save_dir 去重后应={len(sd_by_dir)} 条")
p(f"summary.md 是否包含 smoke 条目={'smoke' in sm}；当前 results/ 是否有 smoke 结果文件={any('smoke' in f.name for f in RES.glob('*.json'))}")

# ---------- 13-gram 污染独立重算 ----------
p()
p("=" * 78)
p("SECTION 6  13-gram 污染独立重算（复刻并独立实现 check_contamination 逻辑）")
p("=" * 78)
TOK = re.compile(r"[a-z0-9]+")


def grams(text, n=13):
    t = TOK.findall(text.lower())
    return {" ".join(t[i:i + n]) for i in range(len(t) - n + 1)} if len(t) >= n else set()


def overlap(ref_texts, test_texts, n=13):
    ref = set()
    for t in ref_texts:
        ref |= grams(t, n)
    hit = sum(1 for t in test_texts if grams(t, n) & ref)
    return hit / len(test_texts), hit


ref = train_rows + dev_rows
q_ratio, q_hit = overlap([r["question"] for r in ref], [r["question"] for r in test_rows])
f_ratio, f_hit = overlap([r["question"] + "\n" + r["answer"] for r in ref], [r["question"] + "\n" + r["answer"] for r in test_rows])
p(f"题干 13-gram 重叠率={q_ratio:.4%} ({q_hit}/{len(test_rows)})  [文档声称 0.23%]")
p(f"题干+答案 13-gram 重叠率={f_ratio:.4%} ({f_hit}/{len(test_rows)})  [文档声称 0.76%]")

# ---------- 报告结论涉及的具体数字 ----------
p()
p("=" * 78)
p("SECTION 7  报告结论的具体数字核对")
p("=" * 78)
base_acc = by_tag["base"]["acc"]
a1_acc = by_tag["a1"]["acc"]
a1m_acc = (by_tag["a1"]["acc"] + by_tag["a1_seed43"]["acc"]) / 2
base_ppl = ppls["base"]["ppl"]
p(f"基座 acc={base_acc*100:.2f}% (报告 39.88%)  A1 acc={a1_acc*100:.2f}% (报告 53.68%)  Δ={100*(a1_acc-base_acc):+.2f}点 (报告 +13.8)")
p(f"基座 fmt_err={by_tag['base']['fmt']*100:.2f}% (报告 92.4%)  A1 fmt_err={by_tag['a1']['fmt']*100:.2f}% (报告 1.9%)")
p(f"长度 基座={by_tag['base']['avg']:.1f} (报告 291)  A1={by_tag['a1']['avg']:.1f} (报告 128)")
p(f"QLoRA 显存 3.58 vs A1 5.82 -> {((3.58/5.82)-1)*100:+.1f}% (报告 -39%)")
p(f"B3 MLP 相对 A1_seed42 = {by_tag['b3_mlp']['acc']/by_tag['a1']['acc']*100:.2f}% (报告 98.3%)；参数 5.51/10.09={5.505024/10.092544*100:.1f}% (报告 55%)")
p(f"A3 merge 后评测 670.0s=11.2min，未 merge 2287.5s=38.1min，加速={2287.5/670.0:.2f}x (报告 3.4x)")
p(f"A6 评测 660.1s=11.0min；A1 1169.8s=19.5min -> A1/A6={1169.8/660.1:.2f}x (报告 1.7–3.5x)")
p(f"报告称训练 '2 epoch（456 步）'；数据 7273，batch4 accum8：len(loader)=ceil(7273/4)={math.ceil(7273/4)}，实际每epoch优化步=floor({math.ceil(7273/4)}/8)={math.ceil(7273/4)//8}，2 epoch 实际={2*(math.ceil(7273/4)//8)} 步，名义 total_steps=ceil(len/8)*2={2*math.ceil(math.ceil(7273/4)/8)} 步")
p(f"实际丢掉的 micro-batch：每 epoch {math.ceil(7273/4)} - {8*(math.ceil(7273/4)//8)} 个，即 {8*(math.ceil(7273/4)//8)}/{math.ceil(7273/4)} 覆盖训练集")

# ---------- 旧 A4 记录是否仍暴露 ----------
p()
p("=" * 78)
p("SECTION 8  旧 A4 无效记录/文件残留")
p("=" * 78)
p(f"metrics.jsonl 中 adalora 记录时间={[m['timestamp'] for m in metrics if m['method']=='adalora']}")
p(f"results/ 中 a4 文件: {[f.name for f in RES.glob('*a4*')]}")
p(f"results/ 中 smoke 文件: {[f.name for f in RES.glob('*smoke*')]}")

OUT.write_text("\n".join(L), encoding="utf-8")
print("written", OUT)

