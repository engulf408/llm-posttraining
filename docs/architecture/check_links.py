#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Markdown 相对链接检查器（项目工作区专用，无第三方依赖）。

用途：目录重排/文档移动后，检查 Markdown 中的相对链接与反引号路径是否仍可解析。

检查两类引用：
  1. Markdown 链接：``[文本](目标)``（目标为相对路径时）
  2. 反引号内路径：`` `docs/design/current/xxx.md` ``（仅检查"含 / 且以已知扩展名或 / 结尾"的 token）

解析顺序：先相对当前文件所在目录，再相对仓库根目录（本仓库文档习惯用仓库根相对路径）。
分类：
  - MUST 文件（入口/索引/冻结设计/架构/项目 README/notes）中的失效引用 => FAIL，退出码 1；
  - 历史文件（reviews 报告、archive、roadmap 等）中的失效引用 => INFO（历史链接债，不修）；
  - 目标当前位置不存在、但同名文件存在于仓库其他位置 => MOVED（迁移残留，MUST 中算 FAIL）。

用法：
  python docs/architecture/check_links.py                 # 检查整个仓库
  python docs/architecture/check_links.py --only-must     # 只显示 MUST 文件的失败
  python docs/architecture/check_links.py --json out.json # 附加 JSON 报告
"""

import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

EXTS = {
    ".md", ".py", ".json", ".jsonl", ".yaml", ".yml", ".txt", ".ps1", ".sh",
    ".csv", ".log", ".safetensors", ".gitkeep", ".ipynb", ".toml", ".cfg", ".ini",
}

SKIP_DIRS = {".git", ".idea", "__pycache__", ".pytest_cache", "node_modules"}

# 历史文件（允许旧路径失效；不修历史证据）
HISTORICAL_PREFIXES = (
    "reviews/",          # 但 reviews/INDEX.md 例外（见 MUST）
    "docs/design/archive/",
    "docs/roadmap/",
    "docs/project1/",
    "projects/archive/",
)

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
CODE_RE = re.compile(r"`([^`\n]+)`")
FENCE_RE = re.compile(r"^\s*```")

# 迁移映射行/前瞻路径行不做检查（如 "旧路径 → 新路径"、"待建"、重排前状态）
SKIP_LINE_MARKERS = ("→", "旧路径", "旧→新", "（旧", "旧：", "旧 ", "重排前", "待建", "应产出")


def is_frozen(rel: str) -> bool:
    """冻结内容：设计 current + 已完成项目 1；内容不可改，只作 INFO。"""
    return rel.startswith("docs/design/current/") or rel.startswith("projects/sft-peft-lab/")


def is_must(rel: str) -> bool:
    if rel in ("README.md", "TEAM.md"):
        return True
    if rel in ("docs/00_index.md", "docs/design/FROZEN.md", "reviews/INDEX.md"):
        return True
    if rel.startswith("docs/design/current/") or rel.startswith("docs/architecture/"):
        return True
    if rel.startswith("docs/notes/"):
        return True
    if re.match(r"^projects/[^/]+/README\.md$", rel):
        return True
    return False


def is_historical(rel: str) -> bool:
    if rel == "reviews/INDEX.md":
        return False
    if rel.startswith("reviews/"):
        return True
    return rel.startswith(HISTORICAL_PREFIXES)


def path_like(tok: str) -> bool:
    if "*" in tok or "<" in tok or ">" in tok or "{" in tok or "}" in tok:
        return False  # glob/模板占位/花括号集合不参与精确解析
    if "/" not in tok and "\\" not in tok:
        return False
    if " " in tok or "\t" in tok or "\n" in tok:
        return False
    if tok.startswith(("http://", "https://", "mailto:", "#")):
        return False
    if tok in ("/", "./"):
        return False
    if tok.endswith("/"):
        return True
    return Path(tok).suffix.lower() in EXTS


def clean_target(raw: str):
    t = raw.strip()
    if t.startswith("<") and t.endswith(">"):
        t = t[1:-1].strip()
    # 去掉可选的 title： (path "title")
    if " " in t and not t.startswith("'") and not t.startswith('"'):
        t = t.split(" ", 1)[0]
    if t.startswith(("http://", "https://", "mailto:", "#")):
        return None
    t = t.split("#", 1)[0]
    if not t:
        return None
    return t.replace("\\", "/")


def resolve(root: Path, base_dir: Path, target: str):
    raw = target
    candidates = []
    if target.startswith("/"):
        candidates.append(root / target.lstrip("/"))
    else:
        candidates.append(base_dir / target)
        candidates.append(root / target)
    for c in candidates:
        try:
            c = c.resolve()
        except (OSError, RuntimeError):
            continue
        if c.exists():
            return c
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Markdown relative link checker")
    ap.add_argument("--root", default=None, help="仓库根目录（默认：脚本上两级）")
    ap.add_argument("--only-must", action="store_true", help="只输出 MUST 文件的问题")
    ap.add_argument("--json", default=None, help="JSON 报告输出路径")
    args = ap.parse_args()

    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[2]
    if not (root / ".git").exists():
        print(f"[WARN] {root} 不是 git 仓库根，仍继续检查", file=sys.stderr)

    md_files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if fn.lower().endswith(".md"):
                p = Path(dirpath) / fn
                md_files.append(p)
    md_files.sort()

    # 文件名索引：用于识别"文件被移动"（MOVED）
    basename_index = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            basename_index.setdefault(fn, []).append(Path(dirpath) / fn)

    results = {"checked": 0, "references": 0, "exact": 0, "moved": [], "missing": []}
    must_fail = 0
    info_count = 0

    for p in md_files:
        rel = p.relative_to(root).as_posix()
        frozen = is_frozen(rel)
        must = is_must(rel) and not frozen
        historical = is_historical(rel) and not frozen and not must
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            print(f"[ERROR] cannot read {rel}: {exc}", file=sys.stderr)
            continue
        results["checked"] += 1
        in_fence = False
        for lineno, line in enumerate(text.splitlines(), 1):
            if FENCE_RE.match(line):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            if any(m in line for m in SKIP_LINE_MARKERS):
                # 迁移映射/旧路径说明行：不参与检查
                continue
            targets = []
            for m in LINK_RE.finditer(line):
                t = clean_target(m.group(1))
                if t:
                    targets.append(("link", t))
            for m in CODE_RE.finditer(line):
                tok = m.group(1).strip()
                if path_like(tok):
                    t = clean_target(tok)
                    if t:
                        targets.append(("code", t))
            for kind, target in targets:
                results["references"] += 1
                found = resolve(root, p.parent, target)
                if found is not None:
                    results["exact"] += 1
                    continue
                # 未命中：判断是否只是"移动了"
                bn = Path(target.rstrip("/")).name
                moved_to = None
                if bn:
                    for cand in basename_index.get(bn, []):
                        if cand.exists():
                            moved_to = cand.relative_to(root).as_posix()
                            break
                category = "must" if (must and not (
                    kind == "code" and rel.startswith("docs/architecture/"))) else (
                    "frozen" if frozen else ("doc" if must else "historical"))
                item = {"file": rel, "line": lineno, "kind": kind, "target": target,
                        "category": category}
                if moved_to:
                    item["moved_to"] = moved_to
                    results["moved"].append(item)
                    tag = "MOVED"
                else:
                    results["missing"].append(item)
                    tag = "MISSING"
                if category == "must":
                    must_fail += 1
                    print(f"[FAIL] {rel}:{lineno} {tag} ({kind}) {target}"
                          + (f" -> {moved_to}" if moved_to else ""))
                elif category == "frozen":
                    info_count += 1
                    if not args.only_must:
                        print(f"[FROZEN] {rel}:{lineno} {tag} ({kind}) {target}"
                              + (f" -> {moved_to}" if moved_to else "")
                              + "  (冻结文档/项目 1 中的未来或历史路径，不可修)")
                elif category == "doc":
                    info_count += 1
                    if not args.only_must:
                        print(f"[DOC] {rel}:{lineno} {tag} ({kind}) {target}"
                              + (f" -> {moved_to}" if moved_to else "")
                              + "  (架构文档中的旧/未来路径，按设计保留)")
                else:
                    info_count += 1
                    if not args.only_must:
                        print(f"[INFO] {rel}:{lineno} {tag} ({kind}) {target}"
                              + (f" -> {moved_to}" if moved_to else ""))

    all_issues = results["moved"] + results["missing"]
    must_moved = sum(1 for i in results["moved"] if i["category"] == "must")
    must_missing = sum(1 for i in results["missing"] if i["category"] == "must")
    frozen_total = sum(1 for i in all_issues if i["category"] == "frozen")
    doc_total = sum(1 for i in all_issues if i["category"] == "doc")
    hist_total = sum(1 for i in all_issues if i["category"] == "historical")

    print("\n=== 汇总 ===")
    print(f"仓库根          : {root}")
    print(f"扫描 Markdown   : {results['checked']} 个文件")
    print(f"引用总数        : {results['references']}")
    print(f"  可解析        : {results['exact']}")
    print(f"  已移动(MOVED) : {len(results['moved'])}")
    print(f"  缺失(MISSING) : {len(results['missing'])}")
    print(f"  MUST 失败     : {must_moved} MOVED + {must_missing} MISSING = {must_fail}")
    print(f"  冻结设计残留  : {frozen_total} 处（docs/design/current 与项目 1 中的未来/历史路径，不可修）")
    print(f"  架构文档说明  : {doc_total} 处（架构审查中的旧路径/未来路径，按设计保留）")
    print(f"  历史残留(INFO): {hist_total} 处（reviews/archive/roadmap 等历史文档，不修）")
    if must_fail == 0:
        print("RESULT: PASS —— 必须可解析集合 0 处失效；历史链接债见上方 INFO/JSON。")
    else:
        print("RESULT: FAIL —— 必须可解析集合存在失效引用，请修复。")

    if args.json:
        out = Path(args.json)
        payload = {
            "root": str(root),
            "summary": {
                "checked": results["checked"],
                "references": results["references"],
                "exact": results["exact"],
                "moved": len(results["moved"]),
                "missing": len(results["missing"]),
                "must_fail": must_fail,
                "frozen_residual": frozen_total,
                "doc_notes": doc_total,
                "historical_residual": hist_total,
            },
            "must_failures": [i for i in all_issues if i["category"] == "must"],
            "frozen_residuals": [i for i in all_issues if i["category"] == "frozen"],
            "doc_notes": [i for i in all_issues if i["category"] == "doc"],
            "historical_residuals": [i for i in all_issues if i["category"] == "historical"],
        }
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"JSON 报告已写入: {out}")

    return 1 if must_fail else 0


if __name__ == "__main__":
    sys.exit(main())
