"""生成 RL 数据 split manifest（相对路径 + full sha256 + seed + generator + git commit）。"""
from __future__ import annotations

import hashlib
import json
import subprocess
import unicodedata
from pathlib import Path

FILES = {
    "A": ("data/processed/A.jsonl", "load"),
    "B": ("data/processed/B.jsonl", "build_splits"),
    "C": ("data/processed/C.jsonl", "build_splits"),
    "D": ("data/processed/D.jsonl", "build_splits"),
    "D1": ("data/processed/D1.jsonl", "make_d1_d2.py"),
    "D2": ("data/processed/D2.jsonl", "make_d1_d2.py"),
    "K12": ("data/processed/K12_calib.jsonl", "make_k12_calib.py"),
    "E": ("data/processed/E.jsonl", "build_splits"),
    "E_gsm8k": ("data/processed/E_gsm8k.jsonl", "filter E source=gsm8k_test"),
    "E_business": ("data/processed/E_business.jsonl", "make_e_business.py"),
}
SEEDS = {"D1": 42, "D2": 42, "K12": 42, "E_business": 42}


def rows(p):
    return [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]


def qkey(r):
    t = unicodedata.normalize("NFKC", r.get("prompt") or "")
    t = " ".join(t.split()).lower()
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def main():
    sets, info = {}, {}
    for k, (p, gen) in FILES.items():
        rr = rows(p)
        sets[k] = {qkey(r) for r in rr}
        info[k] = {
            "path": p,
            "rows": len(rr),
            "sha256": hashlib.sha256(Path(p).read_bytes()).hexdigest(),
            "generator": gen,
            "seed": SEEDS.get(k),
        }
    keys = list(FILES)
    pairs = {}
    for i, a in enumerate(keys):
        for b in keys[i + 1 :]:
            pairs[f"{a}&{b}"] = len(sets[a] & sets[b])
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        commit = "unknown"
    out = Path("data/manifests")
    out.mkdir(parents=True, exist_ok=True)
    (out / "RL_SPLIT_MANIFEST.json").write_text(
        json.dumps({"git_commit": commit, "files": info, "pair_intersections": pairs}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    for name, group in (
        ("D1_D2_manifest.json", ["D1", "D2"]),
        ("K12_manifest.json", ["K12"]),
        ("E_business_manifest.json", ["E_business"]),
    ):
        sub = {k: info[k] for k in group}
        inter = {k: v for k, v in pairs.items() if any(x in k for x in group)}
        (out / name).write_text(
            json.dumps({"git_commit": commit, "files": sub, "intersections": inter}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    print(json.dumps({"files": len(info), "pairs": len(pairs), "commit": commit}, ensure_ascii=False))


if __name__ == "__main__":
    main()
