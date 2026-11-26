# -*- coding: utf-8 -*-
"""第二次审计：A4 新结果 + adapter 剪枝证据 + ppl 旧/新对账的独立核对"""
import json
import math
import re
from pathlib import Path

ROOT = Path(r"C:\Users\33709\Desktop\大模型后训练实习\projects\sft-peft-lab")
OUT = Path(r"C:\Users\33709\Desktop\大模型后训练实习\reviews\_recompute3_out.txt")
L = []


def p(s=""):
    L.append(str(s))


# ---------- 1. A4 adapter: rank_pattern + safetensors 中的 lora_E 实际零行 ----------
p("=" * 78)
p("PART 1  A4 适配器剪枝证据（adapter_config.rank_pattern + 权重文件独立统计）")
p("=" * 78)
ad = ROOT / "outputs" / "a4_adalora_r32to16"
cfg = json.load(open(ad / "adapter_config.json", encoding="utf-8"))
rp = cfg.get("rank_pattern") or {}
tot = sum(sum(v) for v in rp.values())
p(f"adapter_config.json 大小={ (ad/'adapter_config.json').stat().st_size }B  peft_type={cfg.get('peft_type')} r={cfg.get('r')} init_r={cfg.get('init_r')} target_r={cfg.get('target_r')}")
p(f"rank_pattern 模块数={len(rp)}  kept-rank sum={tot}  (期望 196 / 3136)")
lens = sorted({len(v) for v in rp.values()})
p(f"rank_pattern 每项长度集合={lens[:6]}... 平均 kept={tot/max(1,len(rp)):.3f}")
# 是否满足每个模块 16
per = [sum(v) for v in rp.values()]
from collections import Counter
p(f"每模块 kept rank 分布={dict(Counter(per))}  (期望全部 16)")

# 用 safetensors 读 lora_E 权重：真正被 mask 的权重里应为 0 行
from safetensors.torch import load_file  # noqa: E402

sd = load_file(str(ad / "adapter_model.safetensors"))
e_keys = [k for k in sd if "lora_E" in k]
p(f"safetensors 中 lora_E 张量数={len(e_keys)}")
nzsum = 0
zero_modules = 0
per_module = []
for k in sorted(e_keys):
    w = sd[k].float().view(-1)
    nz = int((w != 0).sum())
    nzsum += nz
    per_module.append(nz)
    if nz == 0:
        zero_modules += 1
p(f"权重中 lora_E 非零行总数={nzsum}  (期望=最终 kept-rank sum 3136；若未剪枝则应为 32*196=6272)")
p(f"全零模块数={zero_modules}")
if per_module:
    p(f"每模块非零行 min/max/mean={min(per_module)}/{max(per_module)}/{sum(per_module)/len(per_module):.3f}")
# 与 ranknum / r 对照
p("结论：若 3136 == rank_pattern sum == 权重非零行数，则保存的适配器确实完成了 rank 32→16 剪枝。")

# ---------- 2. A4 eval 重算 ----------
p()
p("=" * 78)
p("PART 2  eval_a4_adalora 独立重算")
p("=" * 78)
NUM = r"-?\d[\d,]*(?:\.\d+)?"


def norm_num(s):
    return s.replace(",", "").rstrip(".")


def extract_pred(text):
    m = re.findall(r"####\s*(" + NUM + ")", text)
    if m:
        return norm_num(m[-1])
    nums = re.findall(NUM, text)
    return norm_num(nums[-1]) if nums else None


def extract_gold(answer):
    m = re.search(r"####\s*(" + NUM + ")", answer)
    return norm_num(m.group(1)) if m else None


def num_eq(a, b):
    if a is None or b is None:
        return False
    try:
        return abs(float(a) - float(b)) < 1e-4
    except (TypeError, ValueError):
        return str(a).strip() == str(b).strip()


ej = json.load(open(ROOT / "results" / "eval_a4_adalora.json", encoding="utf-8"))
preds = [json.loads(x) for x in open(ROOT / "results" / "eval_a4_adalora.preds.jsonl", encoding="utf-8") if x.strip()]
test = {r["id"]: r for r in (json.loads(x) for x in open(ROOT / "data" / "processed" / "test.jsonl", encoding="utf-8") if x.strip())}
p(f"json: n={ej['n']} acc={ej['accuracy']!r} fmt={ej['format_error_rate']!r} avg={ej['avg_output_tokens']!r} timestamp={ej['timestamp']}")
p(f"preds: {len(preds)} 条; id 与 test 顺序一致={[r['id'] for r in preds]==[r['id'] for r in test.values()]}")
acc = sum(1 for r in preds if r.get("correct")) / len(preds)
fmt = sum(1 for r in preds if not r.get("format_ok")) / len(preds)
myacc = sum(1 for r in preds if num_eq(extract_pred(r.get("output") or ""), extract_gold(test[r["id"]]["answer"]))) / len(preds)
p(f"重算 acc={acc:.6f} ({acc*100:.2f}%) vs json={ej['accuracy']:.6f} diff={abs(acc-ej['accuracy']):.2e}")
p(f"重算 独立判分 acc={myacc:.6f} ({myacc*100:.2f}%)")
p(f"重算 fmt_err={fmt:.6f} ({fmt*100:.2f}%) vs json={ej['format_error_rate']:.6f} diff={abs(fmt-ej['format_error_rate']):.2e}")
# pred 与 gold 一致性
bad = [(r["id"], r.get("pred"), r.get("gold"), test[r["id"]]["answer"][-40:]) for r in preds if r.get("gold") != extract_gold(test[r["id"]]["answer"])]
p(f"gold 与 test.jsonl 不一致条数={len(bad)}")
# 与旧 A4 预测的重合/差异
old_txt = "旧 preds 已被覆盖，无法比较" if not (ROOT / "results" / "eval_a4_adalora_old.preds.jsonl").exists() else "存在旧文件"
p(f"（旧 A4 preds 状态：{old_txt}）")

# ---------- 3. ppl 旧/新对账（用 git 中旧提交的值 + 当前文件值） ----------
p()
p("=" * 78)
p("PART 3  ppl 口径对账数字（当前 working tree vs git bf680e7 旧值）")
p("=" * 78)
def show_git(path):
    import subprocess
    try:
        out = subprocess.run(["git", "-C", r"C:\Users\33709\Desktop\大模型后训练实习", "show", f"bf680e7:{path}"],
                             capture_output=True, text=True, check=True)
        return json.loads(out.stdout)
    except Exception as e:
        return {"__error__": str(e)}


for tag, rel in [("base", "projects/sft-peft-lab/results/ppl_base.json"),
                 ("a1", "projects/sft-peft-lab/results/ppl_a1.json"),
                 ("a4_adalora", "projects/sft-peft-lab/results/ppl_a4_adalora.json")]:
    cur = json.load(open(ROOT / "results" / f"ppl_{tag}.json", encoding="utf-8"))
    old = show_git(rel)
    if "__error__" in old:
        p(f"[{tag}] git 旧值读取失败: {old['__error__']}")
        continue
    diff = cur["ppl"] - old["ppl"]
    rel_pct = diff / old["ppl"] * 100
    p(f"[{tag}] old(tokens={old.get('tokens')}, ppl={old['ppl']:.6f}) -> new(tokens={cur['tokens']}, ppl={cur['ppl']:.6f})  绝对差={diff:+.6f}  相对={rel_pct:+.4f}%")

# 百分比重算：全部 ppl 相对新 base
p()
p("PP-F  ppl 相对新 base（19.969784）的百分比重算（用于核对文档里的 +x.x%）")
base = json.load(open(ROOT / "results" / "ppl_base.json", encoding="utf-8"))["ppl"]
files = {
    "A4": "ppl_a4_adalora.json", "B3": "ppl_b3_mlp.json", "A6": "ppl_a6_full.json",
    "A3": "ppl_a3.json", "A1": "ppl_a1.json", "B2": "ppl_b2_attn.json",
    "B1": "ppl_b1_qv.json", "A5": "ppl_a5_qlora.json", "A2": "ppl_a2.json",
}
for name, f in files.items():
    d = json.load(open(ROOT / "results" / f, encoding="utf-8"))
    p(f"  {name:<3} ppl={d['ppl']:.6f}  相对base={((d['ppl']/base)-1)*100:+.3f}%  -> 一位小数 {(d['ppl']/base-1)*100:+.1f}%")

# ---------- 4. 训练步数/时长核对 ----------
p()
p("=" * 78)
p("PART 4  A4 训练记录核对")
p("=" * 78)
metrics = [json.loads(x) for x in open(ROOT / "results" / "metrics.jsonl", encoding="utf-8") if x.strip()]
a4 = [m for m in metrics if m["method"] == "adalora"]
p(f"metrics 中 adalora 记录数={len(a4)}")
for m in a4:
    p(f"  ts={m['timestamp']} steps={m['total_steps']} sec={m['train_seconds']} min={m['train_seconds']/60:.1f} loss={m['final_loss']:.4f} peak={m['peak_mem_gb']} kept={m.get('final_kept_rank_sum')} rank={m.get('final_avg_rank')} modules={m.get('final_modules')}")
a1 = [m for m in metrics if m["run_id"].startswith("lora_r16_all_lr0.0001_seed42")][0]
p(f"A1 train_seconds={a1['train_seconds']} min={a1['train_seconds']/60:.1f}；A4/A1 时长比={a4[-1]['train_seconds']/a1['train_seconds']:.2f}x")
p(f"按 save_dir 去重后记录数={len({m['save_dir'] for m in metrics})}")
# kept-rank 日志：在 results/*.log 里找
for lf in ROOT.glob("results/*.log"):
    txt = lf.read_text(encoding="utf-8", errors="ignore")
    lines = [ln for ln in txt.splitlines() if "kept-rank" in ln]
    p(f"日志 {lf.name}: 含 kept-rank 行数={len(lines)}；前3={lines[:3]}；后3={lines[-3:]}")

OUT.write_text("\n".join(L), encoding="utf-8")
print("written", OUT)
