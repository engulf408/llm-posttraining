"""P1 选择：按 C 组 pass@1 从 Phase A 中选 0.6B SFT adapter（D1 只用于 P4，不参与 0.6B 选择）。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path("/workspace")
ARMS = {
    "a1_lora_r16": ("a1_lora_r16", "eval_a1_C.json"),
    "a2_lora_r64": ("a2_lora_r64", "eval_a2_lora_r64_C.json"),
    "a3_dora_r16": ("a3_dora_r16", "eval_a3_dora_r16_C.json"),
    "a4_qlora_r16": ("a4_qlora_r16", "eval_a4_qlora_r16_C.json"),
    "a6_gsm8k_lora_r16": ("a6_gsm8k_lora_r16", "eval_a6_gsm8k_lora_r16_C.json"),
    "a6p_ot3_lora_r16": ("a6p_ot3_lora_r16", "eval_a6p_ot3_lora_r16_C.json"),
}


def main():
    rows = []
    for arm, (adapter, fn) in ARMS.items():
        p = ROOT / "results" / fn
        if not p.exists():
            rows.append({"arm": arm, "adapter": str(ROOT / "outputs" / adapter), "missing": str(p)})
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        rows.append({"arm": arm, "adapter": str(ROOT / "outputs" / adapter),
                     "pass@1": d["pass@1"], "format_rate": d.get("format_rate"), "n": d.get("n")})
    valid = [r for r in rows if "pass@1" in r]
    if not valid:
        raise SystemExit("no eval results")
    best = max(valid, key=lambda r: (r["pass@1"], -valid.index(r)))
    out = {"selected": best, "all": rows}
    (ROOT / "results" / "selected_sft.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
