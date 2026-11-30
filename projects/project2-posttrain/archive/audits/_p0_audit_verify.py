"""P0 本地审计独立复核脚本（auditor；只读项目数据，输出到 reviews/）。

独立重算：A–H 行数、raw sha256、row/question hash 交集、13-gram、A6/A6′ token、调参配置数、冒烟数字。
只使用标准库；token 计数用 tokenizers（不 import torch）。
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(r"C:\Users\33709\Desktop\大模型后训练项目\projects\project2-posttrain")
PROC = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
OUT = Path(r"C:\Users\33709\Desktop\大模型后训练项目\reviews")
TOKENIZER = Path(r"D:\models\Qwen3-0.6B-Base\tokenizer.json")

PROMPT_PREFIX = "问题："
PROMPT_SUFFIX = "\n请逐步推理，并在最后一行以 #### 给出最终答案。\n答案："
GROUPS = ["A", "B", "C", "D", "E", "F", "G", "H"]
ALL = GROUPS + ["A6", "A6P"]
FULL_NAMES = {
    "A": "MATH-TRAIN.jsonl", "B": "MATH-RLHF-TRAIN.jsonl", "C": "MATH-SELDEV.jsonl",
    "D": "MATH-RLHFDEV.jsonl", "E": "MATH-TEST.jsonl", "F": "MATH-PPL.jsonl",
    "G": "TUNE-G.jsonl", "H": "TUNE-H.jsonl",
}


def read_jsonl(path: Path):
    rows = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\\left", "").replace("\\right", "")
    text = re.sub(r"\\[!,;:]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip().lower()


def norm_answer(answer) -> str:
    text = unicodedata.normalize("NFKC", str(answer or ""))
    text = re.sub(r"\\(?:boxed|fbox)\s*\{", "{", text)
    text = text.replace("$", "").replace("\\(", "").replace("\\)", "")
    text = text.replace("\\[", "").replace("\\]", "")
    text = re.sub(r"(?<=\d),(?=\d\d\d)", "", text)
    text = re.sub(r"\s+", " ", text).strip().lower()
    text = text.rstrip("。；;，,")
    if text.endswith(".") and not re.search(r"\d\.\d$", text):
        text = text[:-1].rstrip()
    return text


def question_of(row: dict) -> str:
    prompt = row.get("prompt") or ""
    if prompt.startswith(PROMPT_PREFIX) and prompt.endswith(PROMPT_SUFFIX):
        return prompt[len(PROMPT_PREFIX): -len(PROMPT_SUFFIX)].strip()
    return prompt.strip()


def qkey(row: dict) -> str:
    if row.get("text") and not row.get("prompt"):
        return hashlib.sha256(norm_text("ppl:" + row.get("text", "")).encode()).hexdigest()
    return hashlib.sha256(norm_text(question_of(row)).encode()).hexdigest()


def rhash(row: dict) -> str:
    if row.get("text") and not row.get("prompt"):
        return hashlib.sha256(norm_text("ppl:" + row.get("text", "")).encode()).hexdigest()
    return hashlib.sha256(
        (norm_text(question_of(row)) + "\n####\n" + norm_answer(row.get("answer", ""))).encode()
    ).hexdigest()


def word13(text: str) -> set[str]:
    toks = re.findall(r"[a-z0-9]+", (text or "").lower())
    if len(toks) < 13:
        return set()
    return {" ".join(toks[i:i + 13]) for i in range(len(toks) - 13 + 1)}


def full_text(row: dict) -> str:
    return question_of(row) + "\n" + (row.get("response") or row.get("answer") or "")


def main() -> int:
    out = {"root": str(ROOT)}
    rows = {g: read_jsonl(PROC / (FULL_NAMES.get(g) or f"{g}.jsonl")) for g in GROUPS}
    rows["A6"] = read_jsonl(PROC / "A6.jsonl")
    rows["A6P"] = read_jsonl(PROC / "A6p.jsonl")
    out["row_counts"] = {g: len(r) for g, r in rows.items()}
    manifest = json.loads((PROC / "splits_manifest.json").read_text(encoding="utf-8"))
    out["manifest_compare"] = {
        g: {"actual": len(rows[g]), "manifest": manifest["files"][g]["rows"]}
        for g in rows if g in manifest["files"]
    }

    # raw sha256
    expected_raw = {
        "sft_ot3_math.jsonl": {"bytes": 25400159, "sha256": "4a4994a0f3817e1420b8a006af58dab65d57e2b9a82054fa3ace269d7bc7f785"},
        "rlhf_deepmath.jsonl": {"bytes": 8279389, "sha256": "d7d143ab67be5c6a85cc471f76ff9787049e1d76924be1d2052d489a62ab1820"},
        "rlhf_math.jsonl": {"bytes": 3160601, "sha256": "69e8c651625b58b643c16c6873468b15e89584ae377a136fcc2fc4c775fee296"},
        "A6_gsm8k.jsonl": {"bytes": 5449685, "sha256": "e7f58bd0805d3dc70240d45f9a50d07cd0e2bb1f5d1ea4522ca756d225117998"},
        "test_gsm8k.jsonl": {"bytes": 563611, "sha256": "9a10ddaf10ef049d1f1b541fc30b562f84a28f8538246e53db9b9a07e71f6ba5"},
        "test_math500.jsonl": {"bytes": 193065, "sha256": "991a2ed310df27ec9a4fa0e8b2e7dbe1c45008ec29a9e6a2065e8af55c6f5459"},
        "test_gsmsymbolic.jsonl": {"bytes": 219577, "sha256": "b82d103f85227c32d6341c2e8cb2b17fc26e4d52de246a89901f02ec337434a8"},
        "ppl_wikipedia_zh.jsonl": {"bytes": 2037077, "sha256": "108e50931151b9f445bbd3fde3cfc954d4ab53ce5cee7f55e96476bab608ed6f"},
    }
    raw_check = {}
    for name, exp in expected_raw.items():
        path = RAW / name
        if not path.exists():
            raw_check[name] = {"exists": False}
            continue
        raw_check[name] = {
            "exists": True,
            "bytes": path.stat().st_size,
            "bytes_match": path.stat().st_size == exp["bytes"],
            "sha256": sha256_file(path),
            "sha_match": sha256_file(path) == exp["sha256"],
        }
    out["raw_sha256"] = raw_check

    # hash intersections (independent recompute)
    hashes = {g: {rhash(r) for r in rows[g]} for g in rows}
    qkeys = {g: {qkey(r) for r in rows[g]} for g in rows}
    pairs = {}
    for i, a in enumerate(GROUPS):
        for b in GROUPS[i + 1:]:
            pairs[f"{a}&{b}"] = len(hashes[a] & hashes[b])
    extras = {}
    for a in ["E", "G", "H", "B", "A", "A6"]:
        for b in ["A6", "A6P"]:
            if a == b:
                continue
            key = f"{a}&{b}"
            if key in ["A6&A6P", "A&A6P"] or (a == "A" and b == "A6P"):
                continue
            extras[key] = len(hashes[a] & hashes[b])
    extras["A6&A6P"] = len(hashes["A6"] & hashes["A6P"])
    extras["A&A6P"] = len(hashes["A"] & hashes["A6P"])
    q_pairs = {}
    for i, a in enumerate(GROUPS):
        for b in GROUPS[i + 1:]:
            q_pairs[f"{a}&{b}"] = len(qkeys[a] & qkeys[b])
    q_extras = {k: len(qkeys[k.split("&")[0]] & qkeys[k.split("&")[1]]) for k in extras}
    out["hash_intersection"] = {
        "row_pairs_nonzero": {k: v for k, v in pairs.items() if v},
        "question_pairs_nonzero": {k: v for k, v in q_pairs.items() if v},
        "extra_pairs": extras,
        "question_extra_pairs": q_extras,
        "A_and_A6P_expected_overlap": len(hashes["A"] & hashes["A6P"]),
    }
    json_hi = json.loads((PROC / "hash_intersection.json").read_text(encoding="utf-8"))
    out["hash_json_vs_recompute"] = {
        "pairs_equal": json_hi["pairs"] == pairs,
        "question_pairs_equal": json_hi["question_pairs"] == q_pairs,
        "json_extra_keys": sorted(json_hi["extra_pairs"].keys()),
        "json_question_extra_keys": sorted(json_hi["question_extra_pairs"].keys()),
    }

    # 13-gram recompute
    e_rows = rows["E"]
    gram = {}
    for name in ["A", "B", "G", "A6", "A6P"]:
        ref_q, ref_f = set(), set()
        for r in rows[name]:
            ref_q |= word13(question_of(r))
            ref_f |= word13(full_text(r))
        q_hits = f_hits = 0
        for r in e_rows:
            if word13(question_of(r)) & ref_q:
                q_hits += 1
            if word13(full_text(r)) & ref_f:
                f_hits += 1
        gram[name] = {"q_hits": q_hits, "f_hits": f_hits,
                      "q_ratio": round(q_hits / len(e_rows), 6), "f_ratio": round(f_hits / len(e_rows), 6)}
    out["contamination_recompute"] = gram
    json_c = json.loads((PROC / "contamination_13gram.json").read_text(encoding="utf-8"))
    out["contamination_json"] = {p["ref"]: {"q": p["question_overlap_rows"], "f": p["full_overlap_rows"]} for p in json_c["pairs"]}

    # A6/A6P token counts
    tok_result = {"tokenizer": str(TOKENIZER), "exists": TOKENIZER.exists()}
    if TOKENIZER.exists():
        from tokenizers import Tokenizer
        tok = Tokenizer.from_file(str(TOKENIZER))
        for g in ["A6", "A6P"]:
            texts = [r.get("response", "") for r in rows[g]]
            enc = tok.encode_batch(texts, add_special_tokens=False)
            total = sum(len(e.ids) for e in enc)
            tok_result[g] = {"rows": len(texts), "response_tokens": total}
        a6 = tok_result["A6"]["response_tokens"]
        a6p = tok_result["A6P"]["response_tokens"]
        tok_result["rel_diff"] = round(abs(a6p - a6) / a6, 8)
        tb = json.loads((PROC / "token_budget.json").read_text(encoding="utf-8"))
        tok_result["json_values"] = {"a6": tb["a6"]["response_tokens"], "a6p": tb["a6_prime"]["response_tokens"]}
    out["token_budget_recompute"] = tok_result

    # tuning configs
    tuning_dir = ROOT / "configs" / "tuning"
    cfg_files = sorted(tuning_dir.glob("*.yaml"))
    cfgs = []
    for p in cfg_files:
        text = p.read_text(encoding="utf-8")
        lr = re.search(r"^lr:\s*([0-9.eE+-]+)", text, re.M)
        method = re.search(r"^method:\s*(\w+)", text, re.M)
        cfgs.append({"file": p.name, "method": method.group(1) if method else None,
                     "lr": float(lr.group(1)) if lr else None})
    plan = json.loads((ROOT / "results" / "tuning_plan.json").read_text(encoding="utf-8"))
    out["tuning"] = {"config_count": len(cfg_files), "configs": cfgs,
                     "plan_total_hours": plan["total_gpu_hours"],
                     "per_method_hours": plan["per_method_gpu_hours"],
                     "tolerance": plan["tolerance"]}

    # smoke artifacts vs P0.md claims
    smoke = {}
    for p in sorted((ROOT / "results" / "smoke").glob("*.json")):
        smoke[p.name] = json.loads(p.read_text(encoding="utf-8"))
    out["smoke_artifacts"] = smoke
    out["p0_report_expected_smoke"] = {
        "lora": {"steps": 3, "peak_gb": 1.61, "seconds": 5.1},
        "qlora": {"steps": 3, "peak_gb": 1.35, "seconds": 1.5},
        "dpo": {"steps": 3, "peak_gb": 2.77, "seconds": 2.3},
        "grpo": {"steps": 2, "peak_gb": 2.71, "seconds": 9.1},
        "ppo": {"steps": 2, "peak_gb": 2.71, "seconds": 3.6},
        "eval_base": {"n": 10, "pass@1": 0.3},
    }

    # stale/legacy files
    out["legacy_files"] = {
        p.name: {"mtime": p.stat().st_mtime, "bytes": p.stat().st_size}
        for p in [
            PROC / "contamination_word13.json",
            RAW / "_download_report.json",
        ] if p.exists()
    }

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "_p0_audit_verify_out.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
