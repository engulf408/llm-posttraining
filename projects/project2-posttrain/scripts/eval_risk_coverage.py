"""Risk–coverage / abstention 评测（无 gold confidence）。

confidence 只用：
- k=8 个回答归一化后的多数答案频率；
- 解析/格式是否成功；
- 答案分布的归一化熵（诊断）。
gold 只用于 accepted 后的正确性判定，绝不进入 confidence。

流程：
  K12_calib 校准阈值 tau（目标 wrong-accept）
  E-GSM8K/E_business 用固定 tau 报告 coverage / selective accuracy / wrong-accept / review
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from eval_verifier import normalize_answer, verify  # noqa: E402


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def entropy(counts: list[int]) -> float:
    n = sum(counts)
    if n <= 0:
        return 0.0
    h = 0.0
    for c in counts:
        if c:
            p = c / n
            h -= p * math.log(p)
    return h / math.log(max(2, n))


def bootstrap_ci(values, n_boot=500, seed=42):
    if not values:
        return [0.0, 0.0]
    rng = random.Random(seed)
    means = []
    for _ in range(n_boot):
        sample = [values[rng.randrange(len(values))] for _ in range(len(values))]
        means.append(sum(sample) / len(sample))
    means.sort()
    return [means[int(0.025 * n_boot)], means[int(0.975 * n_boot) - 1]]


def collect(model, tok, rows, k, max_new_tokens, batch_size, temperature, top_p):
    tok.padding_side = "left"
    records = []
    for start in range(0, len(rows), batch_size):
        batch = rows[start : start + batch_size]
        prompts = [r.get("prompt") or "" for r in batch]
        enc = tok(prompts, return_tensors="pt", padding=True, truncation=True, max_length=1024).to("cuda")
        with torch.inference_mode():
            out = model.generate(
                **enc,
                do_sample=True,
                temperature=temperature,
                top_p=top_p,
                max_new_tokens=max_new_tokens,
                num_return_sequences=k,
                pad_token_id=tok.pad_token_id,
            )
        texts = tok.batch_decode(out[:, enc["input_ids"].shape[1] :], skip_special_tokens=True)
        for bi, r in enumerate(batch):
            samples = texts[bi * k : (bi + 1) * k]
            norms = [normalize_answer(s) for s in samples]
            valid = [x for x in norms if x]
            counts = Counter(valid)
            format_ok = len(valid) / max(1, k)
            if counts:
                top_answer, top_count = counts.most_common(1)[0]
                confidence = top_count / max(1, k)
                correct = bool(verify(top_answer, r.get("answer") or r.get("gold") or "")[0])
            else:
                top_answer, top_count = None, 0
                confidence = 0.0
                correct = False
            records.append(
                {
                    "id": r.get("id"),
                    "confidence": confidence,
                    "format_ok": format_ok,
                    "answer_entropy": entropy(list(counts.values())) if counts else 0.0,
                    "top_answer": top_answer,
                    "correct": correct,
                    "parse_fail": top_answer is None,
                }
            )
        print(f"collect {min(start + batch_size, len(rows))}/{len(rows)}", flush=True)
    return records


def metrics(records, tau):
    accepted = [r for r in records if not r["parse_fail"] and r["confidence"] >= tau]
    n = max(1, len(records))
    n_acc = len(accepted)
    wrong = sum(1 for r in accepted if not r["correct"])
    coverage = n_acc / n
    wrong_accept = wrong / max(1, n_acc)
    return {
        "tau": tau,
        "n": len(records),
        "accepted": n_acc,
        "coverage": coverage,
        "selective_accuracy": 1.0 - wrong_accept if n_acc else 0.0,
        "wrong_accept_rate": wrong_accept,
        "review_rate": 1.0 - coverage,
    }


def calibrate(records, target_risk):
    candidates = sorted({0.0, 1.0} | {round(r["confidence"], 4) for r in records})
    best = None
    curve = []
    for tau in candidates:
        m = metrics(records, tau)
        curve.append(m)
        if m["accepted"] > 0 and m["wrong_accept_rate"] <= target_risk:
            if best is None or m["coverage"] > best["coverage"]:
                best = m
    if best is None:
        # 没有阈值能满足 target risk：明确报告不可行，不用 coverage=0 冒充
        best = metrics(records, 1.0)
        best.update({"feasible": False, "reason": "no_tau_at_target"})
    else:
        best["feasible"] = True
    return best, curve


def bootstrap_coverage_ci(records, tau, n_boot=500, seed=42):
    vals = []
    for r in records:
        vals.append(1.0 if (not r["parse_fail"] and r["confidence"] >= tau) else 0.0)
    return bootstrap_ci(vals, n_boot=n_boot, seed=seed)


def ece(records, n_bins=10):
    bins = [[] for _ in range(n_bins)]
    for r in records:
        idx = min(n_bins - 1, int(r["confidence"] * n_bins))
        bins[idx].append((r["confidence"], 1.0 if r["correct"] else 0.0))
    total = max(1, len(records))
    val = 0.0
    for b in bins:
        if not b:
            continue
        conf = sum(x[0] for x in b) / len(b)
        acc = sum(x[1] for x in b) / len(b)
        val += abs(conf - acc) * len(b) / total
    return val


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--calib", required=True, help="K12_calib.jsonl（K12 business calibration）")
    ap.add_argument("--eval", required=True, help="E 或业务子集 JSONL")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--mde", type=float, default=0.02)
    ap.add_argument("--dump-rows", action="store_true")
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--target-risk", type=float, default=0.05)
    ap.add_argument("--max-new-tokens", type=int, default=512)
    ap.add_argument("--batch-size", type=int, default=4)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--top-p", type=float, default=0.95)
    args = ap.parse_args()
    import torch as _torch
    _torch.manual_seed(args.seed)
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    calib_rows = read_jsonl(args.calib)
    eval_rows = read_jsonl(args.eval)
    tok = AutoTokenizer.from_pretrained(args.model, trust_remote_code=False)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    tok.padding_side = "left"
    model = AutoModelForCausalLM.from_pretrained(
        args.model, torch_dtype=torch.bfloat16, device_map={"": 0}, trust_remote_code=False
    )
    if args.adapter:
        model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()

    print("=== calibration (K12_calib) ===", flush=True)
    calib = collect(model, tok, calib_rows, args.k, args.max_new_tokens, args.batch_size, args.temperature, args.top_p)
    best, calib_curve = calibrate(calib, args.target_risk)

    print("=== eval (E) ===", flush=True)
    ev = collect(model, tok, eval_rows, args.k, args.max_new_tokens, args.batch_size, args.temperature, args.top_p)
    eval_metrics = metrics(ev, best["tau"])
    eval_curve = [metrics(ev, t) for t in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)]
    out = {
        "model": args.model,
        "adapter": args.adapter,
        "calib": args.calib,
        "eval": args.eval,
        "k": args.k,
        "target_risk": args.target_risk,
        "mde": args.mde,
        "chosen_threshold": best["tau"],
        "threshold_feasible": best.get("feasible", False),
        "calib": {**best, "ece": ece(calib), "wrong_accept_ci": bootstrap_ci([0.0 if r["correct"] else 1.0 for r in calib if not r["parse_fail"] and r["confidence"] >= best["tau"]])},
        "eval": {**eval_metrics, "ece": ece(ev),
                  "coverage_ci": bootstrap_coverage_ci(ev, best["tau"]),
                  "wrong_accept_ci": bootstrap_ci([0.0 if r["correct"] else 1.0 for r in ev if not r["parse_fail"] and r["confidence"] >= best["tau"]])},
        "calib_curve": calib_curve,
        "eval_curve": eval_curve,
    }
    if args.dump_rows:
        out["calib"]["rows"] = calib
        out["eval"]["rows"] = ev
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if not k.endswith("curve")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
