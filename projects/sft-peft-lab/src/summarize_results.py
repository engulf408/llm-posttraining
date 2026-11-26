"""汇总 results/ 下的训练与评测结果，生成 markdown 表格（用于报告和简历整理）。

结果文件约定：
  - 训练：results/metrics.jsonl 或 results/*metrics*.jsonl（每行一条）
  - 评测：results/ 下任意 json，含 accuracy 字段
  - ppl ：results/ 下任意 json，含 ppl 字段

用法：
  python src/summarize_results.py
  python src/summarize_results.py --results-dir results --out results/summary.md
"""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def load_jsonl(path):
    rows = []
    if not path.exists():
        return rows
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--results-dir", default="results")
    p.add_argument("--out", default="results/summary.md")
    args = p.parse_args()

    rdir = Path(args.results_dir)
    rdir = rdir if rdir.is_absolute() else ROOT / rdir

    metrics = load_jsonl(rdir / "metrics.jsonl")
    for mpath in rdir.glob("*metrics*.jsonl"):
        if mpath.name != "metrics.jsonl":
            metrics.extend(load_jsonl(mpath))
    # 去重（同一 run 多次记录只保留最后一条；用 save_dir 区分 smoke 与全量跑）
    seen = {}
    for m in metrics:
        key = m.get("save_dir") or m.get("run_id") or str(m)
        seen[key] = m
    metrics = list(seen.values())

    evals, ppls = [], []
    for path in sorted(rdir.rglob("*.json")):
        if "summary" in path.name:
            continue
        d = load_json(path)
        if not isinstance(d, dict):
            continue
        if "accuracy" in d:
            evals.append(d)
        elif "ppl" in d:
            ppls.append(d)

    lines = ["# 结果汇总（自动生成）", ""]

    lines += [
        "## 训练",
        "",
        "| run_id | method | r | targets | lr | 可训练参数 | 显存(GB) | 时长(min) | 最终 loss |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for m in sorted(metrics, key=lambda x: str(x.get("timestamp", ""))):
        lines.append(
            f"| {m.get('run_id','')} | {m.get('method','')} | {m.get('r','')} | {m.get('targets','')} | "
            f"{m.get('lr','')} | {m.get('trainable_params',0)/1e6:.2f}M | {m.get('peak_mem_gb','')} | "
            f"{m.get('train_seconds',0)/60:.1f} | {m.get('final_loss','')} |"
        )
    lines.append("")

    lines += [
        "## GSM8K 评测",
        "",
        "| tag | adapter | n | accuracy | format_err | avg_len | 耗时(s) |",
        "|---|---|---|---|---|---|---|",
    ]
    for e in sorted(evals, key=lambda x: str(x.get("timestamp", ""))):
        lines.append(
            f"| {e.get('tag','')} | {e.get('adapter') or e.get('model') or 'base'} | {e.get('n','')} | "
            f"{e.get('accuracy',0):.2%} | {e.get('format_error_rate',0):.2%} | "
            f"{e.get('avg_output_tokens',0):.1f} | {e.get('elapsed_seconds','')} |"
        )
    lines.append("")

    if ppls:
        lines += ["## 通用 ppl（遗忘）", "", "| tag | adapter | tokens | ppl |", "|---|---|---|---|"]
        for r in ppls:
            lines.append(f"| {r.get('tag','')} | {r.get('adapter') or r.get('model') or 'base'} | {r.get('tokens','')} | {r.get('ppl',0):.3f} |")
        lines.append("")

    out = Path(args.out)
    out = out if out.is_absolute() else ROOT / out
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"已写入 {out}（训练 {len(metrics)} 条 / 评测 {len(evals)} 条 / ppl {len(ppls)} 条）")


if __name__ == "__main__":
    main()
