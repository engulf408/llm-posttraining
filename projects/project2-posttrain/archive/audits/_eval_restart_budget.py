# -*- coding: utf-8 -*-
"""独立核算：新数据+双模重启方案的 GPU 小时（基于项目 1 实测吞吐 + 长 CoT 假设）"""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\33709\Desktop\大模型后训练项目\projects\sft-peft-lab")
OUT = Path(r"C:\Users\33709\Desktop\大模型后训练项目\reviews\_eval_restart_budget_out.txt")
L = []


def p(s=""):
    L.append(str(s))


# ---------- 1. 项目 1 实测吞吐 ----------
m = json.loads(open(ROOT / "results" / "metrics.jsonl", encoding="utf-8").readline())
ev = json.load(open(ROOT / "results" / "eval_a1.json", encoding="utf-8"))
train_sec = m["train_seconds"]
n_train = m["train_examples"]
total_steps = m["total_steps"]  # 名义 456（实际 454），用实际训练秒数

# GSM8K 平均 token 数（tokenize 训练集前 500 条，CPU，仅作量级估计）
from transformers import AutoTokenizer

tok = AutoTokenizer.from_pretrained(r"D:\models\Qwen3-0.6B-Base", trust_remote_code=True)
train_rows = [json.loads(l) for l in open(ROOT / "data" / "processed" / "train.jsonl", encoding="utf-8") if l.strip()]
samples = train_rows[:800]
lens = []
for r in samples:
    prompt = f"问题：{r['question'].strip()}\n请逐步推理，并在最后一行以 #### 给出最终答案。\n答案："
    resp = r["answer"].strip() + tok.eos_token
    lens.append(len(tok(prompt, add_special_tokens=False)["input_ids"]) + len(tok(resp, add_special_tokens=False)["input_ids"]))
avg_len_gsm = sum(lens) / len(lens)
p(f"GSM8K SFT 序列长度（prompt+answer+eos）均值 = {avg_len_gsm:.0f} tokens（800 条抽样，CPU tokenize）")
p(f"项目 1 A1 SFT: {n_train} 条 × 2 epoch = {n_train*2} 序列 × {avg_len_gsm:.0f} tok = {n_train*2*avg_len_gsm/1e6:.2f}M tokens，实测 {train_sec:.1f}s")
train_tok_per_s = n_train * 2 * avg_len_gsm / train_sec
p(f"=> 0.6B LoRA SFT 实测吞吐 ≈ {train_tok_per_s:.0f} tokens/s（本地 5070，max_len 768）")
gen_tok_per_s = ev["n"] * ev["avg_output_tokens"] / ev["elapsed_seconds"]
p(f"=> 0.6B 生成吞吐（greedy, batch16）= {ev['n']}×{ev['avg_output_tokens']:.1f}/{ev['elapsed_seconds']}s ≈ {gen_tok_per_s:.0f} tokens/s（本地 5070）")
p(f"   生成/训练吞吐比 = {gen_tok_per_s/train_tok_per_s:.3f}（生成远慢于训练，长 CoT 评测是瓶颈）")

# 假设：租 4090 ≈ 2.5x 5070；A100 40G ≈ 2.2x 4090（0.6B 小模型下）
SPEED_4090 = 2.5
SPEED_A100 = 2.2 * SPEED_4090


def h(tokens, perf, speed):
    return tokens / (perf * speed) / 3600


p()
p("=" * 78)
p("2. 方案隐含工作量估算（按 4090 加速 2.5×、A100 40G 再 ×2.2；vLLM 可再快 2–4×）")
p("=" * 78)
# 长 CoT 数据假设：新数据过滤后 10–20k 条，平均 response 1024–2048 token + prompt 100
for n_s, avg_resp in [(10000, 1024), (15000, 1536), (20000, 2048)]:
    seq = avg_resp + 120
    tok_per_epoch = n_s * seq
    for ep in (1, 2):
        t4090 = h(tok_per_epoch * ep, train_tok_per_s, SPEED_4090)
        p(f"  SFT 0.6B LoRA：{n_s} 条 × {seq} tok × {ep} epoch = {tok_per_epoch*ep/1e6:.1f}M tok → 4090 ≈ {t4090:.1f}h（本地 ≈ {t4090*SPEED_4090:.1f}h）")
        t17 = t4090 * 1.7 / 0.6 * 1.15  # 1.7B 约 2.83x FLOPs + LoRA 效率损失
        p(f"  SFT 1.7B LoRA（同等 token）：4090 ≈ {t17:.1f}h")
        full_factor = 1.35
        p(f"  SFT 1.7B 全参（同等 token，A100 40G）：≈ {t17*SPEED_4090/SPEED_A100*full_factor:.1f}h")

p()
# DPO：每 pair 两条序列，response 1024–2048；pairs 10–20k；run 数 2–6
for n_pairs, avg_resp in [(10000, 1024), (20000, 1536)]:
    seq = 2 * (avg_resp + 120)
    tok = n_pairs * seq * 1.0
    t4090 = h(tok, train_tok_per_s, SPEED_4090)
    p(f"  DPO 0.6B：{n_pairs} pairs × {seq} tok = {tok/1e6:.1f}M tok → 4090 ≈ {t4090:.1f}h/组（ref 离线预计算另约 {h(n_pairs*2*(avg_resp+120)/3, train_tok_per_s, SPEED_4090):.2f}h）")
    p(f"  DPO 1.7B：≈ {t4090*1.7/0.6*1.15:.1f}h/组")

p()
# 评测：生成瓶颈。每 checkpoint：GSM8K 1319×~256tok；MATH-500 500×2048；GSM-Symbolic 1000×~256；LiveMathBench 1000×2048
bench_tokens = 1319 * 256 + 500 * 2048 + 1000 * 256 + 1000 * 2048
p(f"  每 checkpoint 评测（GSM8K 1319×256 + MATH-500 500×2048 + GSM-Symbolic 1000×256 + LiveMathBench 1000×2048）≈ {bench_tokens/1e6:.1f}M 生成 token")
for speed_name, sp in [("本地 5070", 1.0), ("4090", SPEED_4090)]:
    t = bench_tokens / (gen_tok_per_s * sp) / 3600
    p(f"    {speed_name}: {t:.1f}h/checkpoint（未含 1.7B 约 ×1.7–2 slower / vLLM 加速）")
p(f"  若跑 8 个 checkpoint（0.6B+1.7B 混合，4090，vLLM 假定 2.5× 加速）≈ {8*bench_tokens/(gen_tok_per_s*SPEED_4090*2.5)/3600:.1f}h")
p(f"  若按当前方案 12 个 checkpoint、无 vLLM（4090）≈ {12*bench_tokens/(gen_tok_per_s*SPEED_4090)/3600:.1f}h")

p()
p("=" * 78)
p("3. 采样/难度过滤成本（若用 0.6B pass-rate 采样过滤，而非数据集 difficulty 元数据）")
p("=" * 78)
for cand, samples_per_q, resp in [(20000, 1, 512), (20000, 2, 1024), (50000, 1, 1024)]:
    tok = cand * samples_per_q * resp
    t_local = tok / gen_tok_per_s / 3600
    p(f"  {cand} 候选题 × {samples_per_q} 采样 × {resp} tok = {tok/1e6:.1f}M 生成 token → 本地 ≈ {t_local:.1f}h / 4090 ≈ {t_local/SPEED_4090:.1f}h")
p("  注：OpenThoughts3 自带 difficulty 字段、DeepMath 有 difficulty 分数 → 可用元数据过滤（成本≈下载/解析），无需大规模采样。")

p()
p("=" * 78)
p("4. 结论（供报告引用）")
p("=" * 78)
p("  - 训练/数据侧成本 4090 上约 20–40h 可覆盖；**评测是隐藏大头**（长 CoT 生成瓶颈）。")
p("  - 若不做 vLLM/不裁 benchmark 规模，8–12 checkpoint 全套评测 ≈ 20–40h（而非方案里的 10–15h）。")
p("  - 采样式难度过滤若在 2–5 万候选上做 pass-rate，单这一步就 ≈ 20–90h 本地（4090 8–35h），不可接受；必须用元数据/长度过滤。")
p("  - 综合：方案 60–90h『紧凑』低估了评测与数据过滤；100–140h『稳健』在 4090+vLLM+元数据过滤+6–8 checkpoint 下勉强合理。")

OUT.write_text("\n".join(L), encoding="utf-8")
print("written", OUT)
