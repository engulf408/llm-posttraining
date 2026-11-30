"""汇总 P1/P3/P4/P5 结果，生成 JSON + Markdown 摘要（服务器脚本）。

本地仓库对应关系（2026-11-30 整改后）：
- 服务器 `results/summary.json`            ↔ 仓库 `results/aggregated/final_summary.json`
- 服务器 `reports/P1_P5_summary.md`         ↔ 仓库 `results/aggregated/P1_P5_summary.md`
- 本脚本写死 `ROOT = /workspace`（Compshare 挂载），本地无法直接重跑；
  服务器产物回传后在 `artifacts/MANIFEST.md` 登记，证据层见 `results/aggregated/`。
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path("/workspace")
RES = ROOT / "results"
OUT = ROOT / "reports"
OUT.mkdir(parents=True, exist_ok=True)


def load(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return None


def main():
    rows = []
    for p in sorted(RES.glob("*.json")):
        d = load(p)
        if not isinstance(d, dict):
            continue
        if "pass@1" in d:
            rows.append({"file": p.name, "kind": "eval", "n": d.get("n"), "pass@1": d.get("pass@1"),
                         "pass@k": d.get("pass@k"), "format_rate": d.get("format_rate"),
                         "source": d.get("source"), "adapter": d.get("adapter"), "model": d.get("model")})
        elif "ppl" in d:
            rows.append({"file": p.name, "kind": "ppl", "ppl": d.get("ppl"), "rows": d.get("rows"),
                         "adapter": d.get("adapter")})
        elif "selected" in d:
            rows.append({"file": p.name, "kind": "selection", "selected": d.get("selected")})
    metrics = []
    for p in [RES / "metrics.jsonl"]:
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                try:
                    metrics.append(json.loads(line))
                except Exception:
                    pass
    trains = []
    for p in sorted((ROOT / "outputs").glob("*/train_record.json")):
        d = load(p)
        if d:
            trains.append({"run": d.get("run"), "steps": d.get("steps"), "first_loss": d.get("first_loss"),
                           "last_loss": d.get("last_loss"), "peak_gpu_gb": d.get("peak_gpu_gb"),
                           "seconds": d.get("seconds")})
    summary = {"evals": rows, "metrics": metrics, "trains": trains}
    (RES / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# P1–P5 自动汇总", ""]
    lines += ["## 训练", "| run | steps | first loss | last loss | peak GB | minutes |", "|---|---:|---:|---:|---:|---:|"]
    for t in trains:
        lines.append(f"| {t['run']} | {t['steps']} | {t['first_loss']} | {t['last_loss']} | {t['peak_gpu_gb']} | {round((t['seconds'] or 0)/60,1)} |")
    lines += ["", "## 评测", "| file | kind | n | pass@1 | pass@k | format | ppl |", "|---|---|---:|---:|---|---:|---:|"]
    for r in rows:
        lines.append(f"| {r['file']} | {r['kind']} | {r.get('n','')} | {round(r.get('pass@1',0),4) if r.get('pass@1') is not None else ''} | "
                     f"{r.get('pass@k','')} | {round(r.get('format_rate',0),4) if r.get('format_rate') is not None else ''} | "
                     f"{round(r.get('ppl',0),3) if r.get('ppl') is not None else ''} |")
    (OUT / "P1_P5_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"evals": len(rows), "trains": len(trains), "summary": str(RES / "summary.json")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
