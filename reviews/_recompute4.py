# -*- coding: utf-8 -*-
"""第二次审计附加核对：A4 剪枝后有效参数 + ppl 旧/新 git 对账"""
import json
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\33709\Desktop\大模型后训练实习\projects\sft-peft-lab")
OUT = Path(r"C:\Users\33709\Desktop\大模型后训练实习\reviews\_recompute4_out.txt")
L = []


def p(s=""):
    L.append(str(s))


# ---------- A. safetensors key 结构 ----------
from safetensors.torch import load_file  # noqa: E402

ad = ROOT / "outputs" / "a4_adalora_r32to16"
sd = load_file(str(ad / "adapter_model.safetensors"))
keys = sorted(sd.keys())
p(f"safetensors 总张量数 = {len(keys)}")
p("前 8 个 key:")
for k in keys[:8]:
    p(f"    {k} {tuple(sd[k].shape)}")
p("后 4 个 key:")
for k in keys[-4:]:
    p(f"    {k} {tuple(sd[k].shape)}")

cfg = json.load(open(ad / "adapter_config.json", encoding="utf-8"))
rp = cfg["rank_pattern"]
p()
p("rank_pattern 前 3 个 key:")
for k in list(rp.keys())[:3]:
    p(f"    {k!r} len={len(rp[k])} sum={sum(rp[k])}")

# 建立 module -> kept rank 映射：从 rank_pattern key 去掉 .lora_E.weight
# 再从 safetensors 里找同 module 的 lora_A / lora_B 形状
def module_of(key):
    for suffix in (".lora_E.weight", ".lora_E", ".lora_A.weight", ".lora_B.weight"):
        if key.endswith(suffix):
            return key[: -len(suffix)]
    return None

kv = {}
for k, v in rp.items():
    kv[module_of(k)] = sum(v)

p()
p(f"rank_pattern 模块名样例: {list(kv.keys())[:2]}")

# 按 layer/proj 后缀匹配 safetensors（不依赖绝对前缀，用后缀匹配）
def find_shapes(mod, kind):
    # mod 形如 "model.layers.0.self_attn.q_proj" 或带 base_model 前缀
    tail = mod.split("model.layers.", 1)[-1] if "model.layers." in mod else mod
    cands = [k for k in keys if k.endswith(tail + f".{kind}")]
    if not cands:
        cands = [k for k in keys if tail + f".{kind}." in k]
    if not cands:
        return None
    arr = sd[cands[0]]
    return tuple(arr.shape)


eff = 0
miss = []
for mod, kept in kv.items():
    sa = find_shapes(mod, "lora_A")
    sb = find_shapes(mod, "lora_B")
    if sa is None or sb is None:
        miss.append(mod)
        continue
    in_f, out_f = sa[1], sb[0]
    eff += kept * (in_f + out_f + 1)
p()
p(f"匹配到模块 {len(kv)-len(miss)}/{len(kv)}；miss 样例={miss[:2]}")
p(f"剪枝后『有效可训练参数』= Σ kept_rank × (in+out+1) = {eff} = {eff/1e6:.3f}M")
p(f"剪枝前张量参数(init_r=32) = 20,191,360 = 20.191M；有效/剪枝前 = {eff/20191360:.3f}")
p(f"相对基座 596,049,920 的比例 = {eff/596049920*100:.3f}%  （文档主表写 3.28%）")
# 每模块 in/out 汇总核对总参数
tot_all = 0
for mod, kept in kv.items():
    sa = find_shapes(mod, "lora_A")
    sb = find_shapes(mod, "lora_B")
    if sa and sb:
        tot_all += kept * (sa[1] + sb[0] + 1)
p(f"核对：所有模块 kept×(in+out+1) 之和 = {tot_all}")

# ---------- B. ppl 旧/新 git 对账 ----------
p()
p("=" * 78)
p("ppl 旧值（git bf680e7）vs 当前工作区")
p("=" * 78)


def git_show(rel):
    r = subprocess.run(
        ["git", "-C", r"C:\Users\33709\Desktop\大模型后训练实习", "show", f"bf680e7:{rel}"],
        capture_output=True,
    )
    if r.returncode != 0:
        return None, r.stderr.decode("utf-8", "replace")
    try:
        return json.loads(r.stdout.decode("utf-8", "replace")), None
    except Exception as e:
        return None, str(e)


for tag, rel in [
    ("base", "projects/sft-peft-lab/results/ppl_base.json"),
    ("a1", "projects/sft-peft-lab/results/ppl_a1.json"),
    ("a4_adalora", "projects/sft-peft-lab/results/ppl_a4_adalora.json"),
]:
    cur = json.load(open(ROOT / "results" / f"ppl_{tag}.json", encoding="utf-8"))
    old, err = git_show(rel)
    if old is None:
        p(f"[{tag}] git 旧值读取失败: {err[:200]}")
        continue
    diff = cur["ppl"] - old["ppl"]
    p(
        f"[{tag}] old(tokens={old.get('tokens')}, ppl={old['ppl']:.9f}, ts={old.get('timestamp')}) -> "
        f"new(tokens={cur['tokens']}, ppl={cur['ppl']:.9f}, ts={cur.get('timestamp')})  "
        f"abs_diff={diff:+.9f}  rel={diff/old['ppl']*100:+.5f}%"
    )
p()
p("报告 §4.6.1 写：base 差 <0.001；A1 差 0.005（0.02%）—— 与上面实测对照即可判定。")

OUT.write_text("\n".join(L), encoding="utf-8")
print("written", OUT)


