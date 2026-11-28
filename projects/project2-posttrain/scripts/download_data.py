"""P0 数据下载/过滤/标准化：把公开 HF 数据转成项目统一 JSONL。

实现口径：用 HuggingFace Hub 的 dataset 文件（parquet/jsonl）直读；
不依赖 `datasets` 的 streaming（Windows 上 streaming 会 import torch.utils.data，
本机 torch 的 c10.dll 偶发 WinError 1114，数据管线不应被 GPU 依赖拖垮）。
所有 repo 都按 revision pin 下载；失败显式写 manifest，不伪造数据。

设计依据：
- `docs/design/current/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.3.md` §2.1/§2.3/§3.1
- `docs/design/current/项目2.0_PlanB3c_逻辑驱动_100h_v2.md` §3.1（A6/A6′ token 对齐）
- README §4.3 数据组命名（DATA_CARD 全名 / 代码变量 MATH_*、TUNE_*）

产物（`data/raw/`，已被根 .gitignore 忽略）：
    sft_ot3_math.jsonl        SFT 主池（OT3 math，response 已按 max_len 预处理并补 ####）
    rlhf_deepmath.jsonl       RLHF 主池（DeepMath，prompt+gold）
    rlhf_math.jsonl           RLHF 兜底（MATH train，prompt+gold）
    A6_gsm8k.jsonl            A6：GSM8K train 自然 token（SFT schema）
    test_gsm8k.jsonl          GSM8K test 1319
    test_math500.jsonl        MATH-500 500
    test_gsmsymbolic.jsonl    GSM-Symbolic main 500（seed 42）
    test_livemathbench.jsonl  LiveMathBench En 200（gated；失败则无此文件）
    ppl_wikipedia_zh.jsonl    Wikipedia-zh 2000 段
    download_manifest.json    每个数据集的状态/行数/sha256/失败原因

统一 schema：
    SFT:        {id, source, prompt, response, answer, group}
    RLHF:       {id, source, prompt, answer, group}
    test:       {id, source, prompt, answer, group}
    PPL:        {id, source, text, group}
prompt 一律使用项目 1 模板（问题 + 逐步推理 + ####）。

用法：
    python scripts/download_data.py --inspect
    python scripts/download_data.py                       # 下载全部可用数据
    python scripts/download_data.py --only ot3,deepmath  # 只跑指定源
    python scripts/download_data.py --ot3-target 13000 --max-response-tokens 850
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import sys
import time
import traceback
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Sequence

# 让 scripts/measure_token_budget.py 可被 import
sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure_token_budget import (  # noqa: E402
    count_many,
    count_tokens,
    load_qwen_tokenizer,
    summarize_lengths,
)

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
HF_CACHE_DIR = RAW_DIR / "hf"
MANIFEST_PATH = RAW_DIR / "download_manifest.json"

HF_ENDPOINT = os.environ.get("HF_ENDPOINT", "https://hf-mirror.com")
os.environ.setdefault("HF_ENDPOINT", HF_ENDPOINT)
os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "120")

PROMPT_TEMPLATE = (
    "问题：{question}\n"
    "请逐步推理，并在最后一行以 #### 给出最终答案。\n"
    "答案："
)

# revision 使用 P0 实测的 HF commit（可通过 HF API 复核）；用于 DATA_CARD pin。
REPOS: dict[str, dict[str, Any]] = {
    "ot3": {
        "repo_id": "open-thoughts/OpenThoughts3-1.2M",
        "revision": "61bcf9d4eb38b30295efc2021227a63cc5bb34c8",
        "license": "Apache-2.0",
    },
    "deepmath": {
        "repo_id": "zwhe99/DeepMath-103K",
        "revision": "5cf055d1fe3d7a2eb19719ac020211469736ae44",
        "license": "MIT",
    },
    "math_train": {
        "repo_id": "EleutherAI/hendrycks_math",
        "revision": "21a5633873b6a120296cce3e2df9d5550074f4a3",
        "license": "MIT",
    },
    "gsm8k": {
        "repo_id": "openai/gsm8k",
        "revision": "740312add88f781978c0658806c59bc2815b9866",
        "license": "MIT",
    },
    "math500": {
        "repo_id": "HuggingFaceH4/MATH-500",
        "revision": "6e4ed1a2a79af7d8630a6b768ec859cb5af4d3be",
        "license": "MIT（上游 MATH；数据集卡未标 license，P0 待补）",
    },
    "gsmsymbolic": {
        "repo_id": "apple/GSM-Symbolic",
        "revision": "93b5b3758d9d9841ffe81d6cd2ae2b030685b078",
        "license": "CC-BY-NC-ND-4.0（仅评测）",
    },
    "livemathbench": {
        "repo_id": "opencompass/LiveMathBench",
        "revision": "ea05b95ab431f3ef3900ce86f864451cf5bcd699",
        "license": "CC-BY-4.0（gated auto）",
    },
    "wikipedia": {
        "repo_id": "wikimedia/wikipedia",
        "revision": "b04c8d1ceb2f5cd4588862100d08de323dccfbaa",
        "license": "CC-BY-SA-3.0（以数据集卡为准）",
    },
}

OT3_MATH_SHARDS = (25, 26, 27)  # OT3 按 domain 排序：0-24 code，25-109 math，110-119 science
DEEPMATH_SHARDS = (0, 1)
MATH_SUBJECTS = (
    "algebra",
    "counting_and_probability",
    "geometry",
    "intermediate_algebra",
    "number_theory",
    "prealgebra",
    "precalculus",
)
SEED = 42


class DownloadError(RuntimeError):
    pass


def utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def sha256_file(path: Path, chunk_size: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            block = f.read(chunk_size)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            n += 1
    return n


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def normalize_text(text: str) -> str:
    """存储前的轻量归一：NFKC、换行、空白；不改数学内容。"""
    if not isinstance(text, str):
        return ""
    text = unicodedata.normalize("NFKC", text).replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def build_prompt(question: str) -> str:
    return PROMPT_TEMPLATE.format(question=normalize_text(question))


# ---------------------------------------------------------------------------
# 答案抽取 / 清洗
# ---------------------------------------------------------------------------


def _balanced_group(text: str, open_brace: int) -> str | None:
    """从 text[open_brace] == '{' 开始取平衡括号内容。"""
    depth = 0
    for i in range(open_brace, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[open_brace + 1 : i]
    return None


def extract_boxed(text: str) -> str | None:
    """取最后一个 \\boxed{...} / \\fbox{...}（支持嵌套花括号）。"""
    if not text:
        return None
    best: str | None = None
    pos = 0
    while True:
        m = re.search(r"\\(?:boxed|fbox)\s*\{", text[pos:])
        if not m:
            break
        brace = pos + m.end() - 1
        inner = _balanced_group(text, brace)
        if inner is not None:
            best = inner
        pos = brace + 1
    return best


def extract_hash_answer(text: str) -> str | None:
    if not text:
        return None
    matches = re.findall(r"####\s*([^\n]+)", text)
    return matches[-1].strip() if matches else None


def clean_answer(answer: str | None, max_len: int = 200) -> str:
    """答案归一：去 boxed/$ 外壳、压缩空白；不猜答案。"""
    if not answer:
        return ""
    s = normalize_text(str(answer))
    if not s:
        return ""
    for _ in range(3):
        s = s.strip()
        inner = extract_boxed(s)
        if inner is not None and s.strip().startswith(("\\boxed", "\\fbox")):
            s = inner
            continue
        if len(s) >= 4 and s.startswith("$") and s.endswith("$") and s.count("$") == 2:
            s = s[1:-1].strip()
            continue
        if s.startswith("\\(") and s.endswith("\\)"):
            s = s[2:-2].strip()
            continue
        if s.startswith("\\[") and s.endswith("\\]"):
            s = s[2:-2].strip()
            continue
        break
    s = re.sub(r"\s+", " ", s).strip()
    s = s.rstrip("。；;，,")
    if s.endswith(".") and not re.search(r"\d\.\d$", s):
        s = s[:-1].rstrip()
    if len(s) > max_len or "\n" in s:
        return ""
    return s


def extract_gsm8k_gold(answer: str) -> str | None:
    return clean_answer(extract_hash_answer(answer), max_len=80)


def extract_ot3_answer(text: str) -> str:
    """OT3 math 只接受 boxed / #### 两类可验证答案；不做宽松猜测。"""
    answer = extract_boxed(text)
    if answer is None:
        answer = extract_hash_answer(text)
    return clean_answer(answer)


# ---------------------------------------------------------------------------
# OT3 response 预处理（项目 SFT max_len=1024）
# ---------------------------------------------------------------------------


def _strip_think_tags(text: str) -> str:
    text = re.sub(r"</?think>", "\n", text)
    return normalize_text(text)


def _strip_trailing_answer(text: str) -> str:
    """去掉末尾的 boxed / #### 答案，后面统一追加 ####。"""
    hash_matches = list(re.finditer(r"####\s*[^\n]+\s*$", text))
    if hash_matches:
        text = text[: hash_matches[-1].start()]
    boxed_matches = list(re.finditer(r"\\(?:boxed|fbox)\s*\{", text))
    if boxed_matches:
        start = boxed_matches[-1].start()
        if len(text) - start <= 600:  # 只在答案位于尾部时删除
            text = text[:start]
    return text.rstrip()


def _trim_to_sentence_start(text: str, min_keep: int = 400) -> str:
    """截断后尽量从段落/句子开头开始，避免从半个词开始。"""
    scan = text[: min(len(text), max(min_keep * 2, 600))]
    candidates = [scan.find("\n\n"), scan.find("。"), scan.find(". ")]
    candidates = [c for c in candidates if c >= 0]
    if candidates:
        cut = min(candidates) + (2 if scan[min(candidates) : min(candidates) + 2] == "\n\n" else 1)
        if cut < len(text):
            return text[cut:].lstrip()
    return text


def _clean_tail(text: str) -> str:
    """清理截断尾部的半截 LaTeX / 列表符号，尽量停在完整句子上。"""
    text = text.rstrip()
    # 未闭合的 \( ... / \[ ...：从最后一个 opener 截断
    for opener, closer in ((r"\(", r"\)"), (r"\[", r"\]")):
        guard = 0
        while text.count(opener) > text.count(closer) and guard < 3:
            index = text.rfind(opener)
            if index < len(text) - 800:
                break
            text = text[:index].rstrip()
            guard += 1
    # 末尾半截 \command / 单个反斜杠 / 列表序号
    text = re.sub(r"\\[a-zA-Z]*\s*$", "", text).rstrip()
    text = re.sub(r"\n\s*(?:\d+[.)]|[-*])\s*$", "", text).rstrip()
    # 末尾连接词（只在最后 40 字符里处理）
    text = re.sub(
        r"(?:\b(?:and|or|but|so|thus|therefore|hence|then|because|since|where|with|of|to|is|are|was|were|the|a|an))\s*$",
        "",
        text,
        flags=re.IGNORECASE,
    ).rstrip()
    # 如果最后 260 字符内没有句末标点，退到最近的句末
    if not re.search(r"[.。!?][\"')\]]?\s*$", text[-260:]):
        positions = [text.rfind(x) for x in (". ", "。", "! ", "? ")]
        cut = max(positions)
        if cut > len(text) - 260:
            text = text[: cut + 1].rstrip()
    return text


def _preferred_reasoning(full_text: str) -> str:
    """有 </think> 且总结段够长时优先用 think 之后的总结段；否则用全文去标签。"""
    raw = normalize_text(full_text)
    marker = "</think>"
    if marker in raw:
        post = raw.rsplit(marker, 1)[1].strip()
        if len(post) >= 1000:
            return normalize_text(post)
    return _strip_think_tags(raw)


def truncate_response(
    full_text: str,
    answer: str,
    tokenizer: Any,
    max_tokens: int = 850,
) -> str | None:
    """把超长 OT3 CoT 处理成 ≤max_tokens 的 response，并以 #### answer 结尾。

    做法（P0 明确记录，不静默）：
    1. 去 <think> 标签，去掉尾部已有的 boxed/#### 答案；
    2. 从全文尾部取足够长的字符窗口（答案通常在后半段），tokenize 后取末尾；
    3. 从段落/句子边界开始，避免半个词；
    4. 追加 `#### answer`，并用 Qwen tokenizer 复核总长度。
    """
    answer = clean_answer(answer)
    if not answer:
        return None

    suffix = f"\n#### {answer}"
    suffix_tokens = count_tokens(suffix, tokenizer)
    budget = max(64, max_tokens - suffix_tokens - 1)

    def _build_window(text: str) -> str:
        text = _strip_trailing_answer(text)
        if not text:
            return ""
        window = text[-16000:]
        ids = tokenizer.encode(window, add_special_tokens=False).ids
        if len(ids) > budget:
            window = tokenizer.decode(ids[-budget:], skip_special_tokens=True)
        window = _trim_to_sentence_start(window)
        window = _clean_tail(window).strip()
        if not window:
            return ""
        ids = tokenizer.encode(window, add_special_tokens=False).ids
        if len(ids) > budget:
            window = tokenizer.decode(ids[-budget:], skip_special_tokens=True).strip()
            window = _trim_to_sentence_start(window)
            window = _clean_tail(window).strip()
        return window

    preferred = _preferred_reasoning(full_text)
    full = _strip_think_tags(full_text)
    candidates = [preferred] if preferred != full else []
    candidates.append(full)
    window = ""
    for candidate in candidates:
        window = _build_window(candidate)
        if not window:
            continue
        # 总结段太短时退回全文尾部（避免只学到一句结论）
        if count_tokens(window, tokenizer) >= 220 or candidate is candidates[-1]:
            break

    if not window:
        return None
    response = window + suffix
    if count_tokens(response, tokenizer) > max_tokens + 2:
        # 极少见的 tokenizer 边界情况：再退 8 个 token
        ids = tokenizer.encode(window, add_special_tokens=False).ids
        window = tokenizer.decode(ids[: max(1, budget - 8)], skip_special_tokens=True).strip()
        response = window + suffix
    return response


# ---------------------------------------------------------------------------
# HF 下载
# ---------------------------------------------------------------------------


def _repo_slug(repo_id: str) -> str:
    return repo_id.replace("/", "__")


def hf_download(repo_key: str, filename: str, retries: int = 3) -> Path:
    from huggingface_hub import hf_hub_download

    meta = REPOS[repo_key]
    local_dir = HF_CACHE_DIR / _repo_slug(meta["repo_id"])
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            path = hf_hub_download(
                repo_id=meta["repo_id"],
                filename=filename,
                revision=meta["revision"],
                repo_type="dataset",
                local_dir=str(local_dir),
                endpoint=HF_ENDPOINT,
            )
            return Path(path)
        except Exception as exc:  # noqa: BLE001 - 网络/权限错误统一上报
            last_error = exc
            time.sleep(2 + attempt * 3)
    raise DownloadError(f"{meta['repo_id']}/{filename}: {type(last_error).__name__}: {last_error}")


def get_live_revision(repo_id: str, timeout: int = 20) -> str | None:
    try:
        import requests

        response = requests.get(f"{HF_ENDPOINT}/api/datasets/{repo_id}", timeout=timeout)
        if response.status_code == 200:
            return response.json().get("sha")
    except Exception:  # noqa: BLE001
        return None
    return None


def read_parquet_rows(path: Path, columns: Sequence[str] | None = None) -> Iterable[dict[str, Any]]:
    import pyarrow.parquet as pq

    parquet = pq.ParquetFile(path)
    for group_index in range(parquet.metadata.num_row_groups):
        table = parquet.read_row_group(group_index, columns=list(columns) if columns else None)
        for row in table.to_pylist():
            yield row


# ---------------------------------------------------------------------------
# 各数据源
# ---------------------------------------------------------------------------


@dataclass
class SourceResult:
    name: str
    status: str = "ok"
    rows: int = 0
    raw_rows: int = 0
    output: str | None = None
    sha256: str | None = None
    elapsed_sec: float = 0.0
    stats: dict[str, Any] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        status = self.status
        if status == "ok" and self.errors:
            status = "partial"
        if status == "ok" and self.rows == 0:
            status = "failed"
        return {
            "status": status,
            "rows": self.rows,
            "raw_rows": self.raw_rows,
            "output": self.output,
            "sha256": self.sha256,
            "elapsed_sec": round(self.elapsed_sec, 1),
            "stats": self.stats,
            "errors": self.errors,
        }


def _conversation_pair(conversations: Any) -> tuple[str, str] | None:
    if not conversations:
        return None
    human = None
    assistant = None
    for message in conversations:
        role = message.get("from")
        value = message.get("value") or ""
        if role == "human" and human is None:
            human = value
        elif role in ("gpt", "assistant"):
            assistant = value
    if human and assistant:
        return human, assistant
    return None


def process_ot3(args: argparse.Namespace) -> SourceResult:
    result = SourceResult("ot3_math")
    t0 = time.time()
    tokenizer = load_qwen_tokenizer(args.model_dir)
    rows: list[dict[str, Any]] = []
    raw_math = 0
    no_answer = 0
    empty_response = 0
    long_prompt = 0
    full_token_sample: list[int] = []
    shard_stats: dict[str, Any] = {}

    for shard in args.ot3_shards:
        filename = f"data/train-{shard:05d}-of-00120.parquet"
        try:
            print(f"[ot3] shard {shard}: downloading/verifying {filename}", flush=True)
            local_path = HF_CACHE_DIR / _repo_slug(REPOS["ot3"]["repo_id"]) / filename
            if local_path.exists() and local_path.stat().st_size > 50 * 1024 * 1024:
                path = local_path
                print(f"[ot3] shard {shard}: use local {path.stat().st_size / 1e6:.1f} MB", flush=True)
            else:
                path = hf_download("ot3", filename)
                print(f"[ot3] shard {shard}: local {path.stat().st_size / 1e6:.1f} MB", flush=True)
        except Exception as exc:  # noqa: BLE001
            result.errors.append(str(exc))
            print(f"[ot3] shard {shard}: FAILED {exc}", flush=True)
            continue
        shard_kept = 0
        shard_raw = 0
        for row in read_parquet_rows(path, ["domain", "conversations"]):
            if row.get("domain") != "math":
                continue
            raw_math += 1
            shard_raw += 1
            if raw_math % 2000 == 0:
                print(
                    f"[ot3] shard {shard}: scanned math={raw_math} kept={len(rows)}",
                    flush=True,
                )
            pair = _conversation_pair(row.get("conversations"))
            if not pair:
                no_answer += 1
                continue
            question, full_text = pair
            answer = extract_ot3_answer(full_text)
            if not answer:
                no_answer += 1
                continue
            prompt = build_prompt(question)
            if count_tokens(prompt, tokenizer) > args.max_prompt_tokens:
                long_prompt += 1
                continue
            if len(full_token_sample) < args.full_sample:
                full_token_sample.append(count_tokens(full_text, tokenizer))
            response = truncate_response(full_text, answer, tokenizer, max_tokens=args.max_response_tokens)
            if not response:
                empty_response += 1
                continue
            rows.append(
                {
                    "id": f"ot3-math-{shard:02d}-{len(rows):06d}",
                    "source": "ot3_math",
                    "prompt": prompt,
                    "response": response,
                    "answer": answer,
                    "group": "sft",
                }
            )
            shard_kept += 1
            if len(rows) >= args.ot3_target:
                break
        shard_stats[str(shard)] = {"rows_kept": shard_kept}
        print(f"[ot3] shard {shard}: raw_math={shard_raw} kept={shard_kept} total={len(rows)}", flush=True)
        if len(rows) >= args.ot3_target:
            break

    out = RAW_DIR / "sft_ot3_math.jsonl"
    result.rows = write_jsonl(out, rows)
    result.raw_rows = raw_math
    result.output = str(out.relative_to(ROOT))
    result.sha256 = sha256_file(out)
    prompts = [r["prompt"] for r in rows]
    responses = [r["response"] for r in rows]
    result.stats = {
        "shards": list(args.ot3_shards),
        "shard_stats": shard_stats,
        "raw_math_rows": raw_math,
        "no_answer_rows": no_answer,
        "empty_response_rows": empty_response,
        "long_prompt_rows": long_prompt,
        "max_prompt_tokens": args.max_prompt_tokens,
        "kept_rows": result.rows,
        "max_response_tokens": args.max_response_tokens,
        "full_response_tokens_sample": summarize_lengths(full_token_sample),
        "response_tokens": summarize_lengths(count_many(responses, tokenizer)),
        "prompt_tokens": summarize_lengths(count_many(prompts, tokenizer)),
    }
    result.elapsed_sec = time.time() - t0
    return result


def process_deepmath(args: argparse.Namespace) -> SourceResult:
    result = SourceResult("deepmath")
    t0 = time.time()
    tokenizer = load_qwen_tokenizer(args.model_dir)
    rows: list[dict[str, Any]] = []
    raw = 0
    invalid = 0
    for shard in args.deepmath_shards:
        filename = f"data/train-{shard:05d}-of-00010.parquet"
        try:
            path = hf_download("deepmath", filename)
        except Exception as exc:  # noqa: BLE001
            result.errors.append(str(exc))
            continue
        for row in read_parquet_rows(path, ["question", "final_answer", "difficulty", "topic"]):
            raw += 1
            question = normalize_text(row.get("question") or "")
            answer = clean_answer(row.get("final_answer"))
            if not question or not answer:
                invalid += 1
                continue
            rows.append(
                {
                    "id": f"deepmath-{shard:02d}-{len(rows):06d}",
                    "source": "deepmath",
                    "prompt": build_prompt(question),
                    "answer": answer,
                    "group": "rlhf",
                }
            )
    out = RAW_DIR / "rlhf_deepmath.jsonl"
    result.rows = write_jsonl(out, rows)
    result.raw_rows = raw
    result.output = str(out.relative_to(ROOT))
    result.sha256 = sha256_file(out)
    result.stats = {
        "shards": list(args.deepmath_shards),
        "invalid_rows": invalid,
        "answer_tokens": summarize_lengths(count_many([r["answer"] for r in rows], tokenizer)),
        "prompt_tokens": summarize_lengths(count_many([r["prompt"] for r in rows], tokenizer)),
    }
    result.elapsed_sec = time.time() - t0
    return result


def process_math_train(args: argparse.Namespace) -> SourceResult:
    result = SourceResult("math_train")
    t0 = time.time()
    tokenizer = load_qwen_tokenizer(args.model_dir)
    rows: list[dict[str, Any]] = []
    raw = 0
    invalid = 0
    for subject in MATH_SUBJECTS:
        filename = f"{subject}/train-00000-of-00001.parquet"
        try:
            path = hf_download("math_train", filename)
        except Exception as exc:  # noqa: BLE001
            result.errors.append(str(exc))
            continue
        for row in read_parquet_rows(path, ["problem", "solution", "answer"]):
            raw += 1
            question = normalize_text(row.get("problem") or "")
            answer = clean_answer(row.get("answer"))
            if not answer:
                answer = clean_answer(extract_boxed(row.get("solution") or ""))
            if not question or not answer:
                invalid += 1
                continue
            rows.append(
                {
                    "id": f"math-train-{subject}-{len(rows):05d}",
                    "source": "math_train",
                    "prompt": build_prompt(question),
                    "answer": answer,
                    "group": "rlhf",
                }
            )
    out = RAW_DIR / "rlhf_math.jsonl"
    result.rows = write_jsonl(out, rows)
    result.raw_rows = raw
    result.output = str(out.relative_to(ROOT))
    result.sha256 = sha256_file(out)
    result.stats = {
        "subjects": list(MATH_SUBJECTS),
        "invalid_rows": invalid,
        "answer_tokens": summarize_lengths(count_many([r["answer"] for r in rows], tokenizer)),
        "prompt_tokens": summarize_lengths(count_many([r["prompt"] for r in rows], tokenizer)),
    }
    result.elapsed_sec = time.time() - t0
    return result


def _load_gsm8k_split(split: str) -> list[dict[str, Any]]:
    filename = f"main/{split}-00000-of-00001.parquet"
    path = hf_download("gsm8k", filename)
    return list(read_parquet_rows(path, ["question", "answer"]))


def process_gsm8k(args: argparse.Namespace) -> SourceResult:
    result = SourceResult("gsm8k")
    t0 = time.time()
    tokenizer = load_qwen_tokenizer(args.model_dir)
    train = _load_gsm8k_split("train")
    test = _load_gsm8k_split("test")

    a6_rows: list[dict[str, Any]] = []
    for index, row in enumerate(train):
        question = normalize_text(row.get("question") or "")
        raw_answer = normalize_text(row.get("answer") or "")
        gold = extract_gsm8k_gold(raw_answer)
        if not question or not gold or "####" not in raw_answer:
            continue
        a6_rows.append(
            {
                "id": f"gsm8k-train-{index:05d}",
                "source": "gsm8k_train",
                "prompt": build_prompt(question),
                "response": raw_answer,
                "answer": gold,
                "group": "A6",
            }
        )
    a6_out = RAW_DIR / "A6_gsm8k.jsonl"
    a6_count = write_jsonl(a6_out, a6_rows)

    test_rows: list[dict[str, Any]] = []
    for index, row in enumerate(test):
        question = normalize_text(row.get("question") or "")
        gold = extract_gsm8k_gold(row.get("answer") or "")
        if not question or not gold:
            continue
        test_rows.append(
            {
                "id": f"gsm8k-test-{index:05d}",
                "source": "gsm8k_test",
                "prompt": build_prompt(question),
                "answer": gold,
                "group": "test",
            }
        )
    test_out = RAW_DIR / "test_gsm8k.jsonl"
    test_count = write_jsonl(test_out, test_rows)

    result.rows = a6_count + test_count
    result.raw_rows = len(train) + len(test)
    result.output = f"{a6_out.relative_to(ROOT)}; {test_out.relative_to(ROOT)}"
    result.sha256 = sha256_file(a6_out) + ";" + sha256_file(test_out)
    result.stats = {
        "A6_rows": a6_count,
        "test_rows": test_count,
        "A6_response_tokens": summarize_lengths(count_many([r["response"] for r in a6_rows], tokenizer)),
        "A6_response_token_sum": sum(count_many([r["response"] for r in a6_rows], tokenizer)),
        "A6_prompt_tokens": summarize_lengths(count_many([r["prompt"] for r in a6_rows], tokenizer)),
    }
    result.elapsed_sec = time.time() - t0
    return result


def process_math500(args: argparse.Namespace) -> SourceResult:
    result = SourceResult("math500")
    t0 = time.time()
    tokenizer = load_qwen_tokenizer(args.model_dir)
    path = hf_download("math500", "test.jsonl")
    raw = 0
    invalid = 0
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for index, line in enumerate(f):
            if not line.strip():
                continue
            raw += 1
            item = json.loads(line)
            question = normalize_text(item.get("problem") or "")
            answer = clean_answer(item.get("answer"))
            if not answer:
                answer = clean_answer(extract_boxed(item.get("solution") or ""))
            if not question or not answer:
                invalid += 1
                continue
            rows.append(
                {
                    "id": f"math500-{index:04d}",
                    "source": "math500",
                    "prompt": build_prompt(question),
                    "answer": answer,
                    "group": "test",
                }
            )
    out = RAW_DIR / "test_math500.jsonl"
    result.rows = write_jsonl(out, rows)
    result.raw_rows = raw
    result.output = str(out.relative_to(ROOT))
    result.sha256 = sha256_file(out)
    result.stats = {
        "invalid_rows": invalid,
        "answer_tokens": summarize_lengths(count_many([r["answer"] for r in rows], tokenizer)),
        "prompt_tokens": summarize_lengths(count_many([r["prompt"] for r in rows], tokenizer)),
    }
    result.elapsed_sec = time.time() - t0
    return result


def process_gsmsymbolic(args: argparse.Namespace) -> SourceResult:
    result = SourceResult("gsmsymbolic")
    t0 = time.time()
    tokenizer = load_qwen_tokenizer(args.model_dir)
    path = hf_download("gsmsymbolic", "main/test.jsonl")
    raw_rows = [json.loads(line) for line in path.open(encoding="utf-8") if line.strip()]
    rng = random.Random(SEED)
    indices = sorted(rng.sample(range(len(raw_rows)), min(args.gsmsymbolic_subset, len(raw_rows))))
    rows: list[dict[str, Any]] = []
    invalid = 0
    for index in indices:
        item = raw_rows[index]
        question = normalize_text(item.get("question") or "")
        gold = extract_gsm8k_gold(item.get("answer") or "")
        if not question or not gold:
            invalid += 1
            continue
        rows.append(
            {
                "id": f"gsmsymbolic-{item.get('id', index)}-{item.get('instance', 0)}",
                "source": "gsmsymbolic",
                "prompt": build_prompt(question),
                "answer": gold,
                "group": "test",
            }
        )
    out = RAW_DIR / "test_gsmsymbolic.jsonl"
    result.rows = write_jsonl(out, rows)
    result.raw_rows = len(raw_rows)
    result.output = str(out.relative_to(ROOT))
    result.sha256 = sha256_file(out)
    result.stats = {
        "raw_rows": len(raw_rows),
        "subset_rows": len(rows),
        "sample_seed": SEED,
        "invalid_rows": invalid,
        "answer_tokens": summarize_lengths(count_many([r["answer"] for r in rows], tokenizer)),
        "prompt_tokens": summarize_lengths(count_many([r["prompt"] for r in rows], tokenizer)),
    }
    result.elapsed_sec = time.time() - t0
    return result


def process_livemathbench(args: argparse.Namespace) -> SourceResult:
    result = SourceResult("livemathbench")
    t0 = time.time()
    tokenizer = load_qwen_tokenizer(args.model_dir)
    candidates = ["202505/all_en.jsonl"]
    errors: list[str] = []
    data: list[dict[str, Any]] | None = None
    for filename in candidates:
        try:
            path = hf_download("livemathbench", filename, retries=2)
            data = [json.loads(line) for line in path.open(encoding="utf-8") if line.strip()]
            break
        except Exception as exc:  # noqa: BLE001
            errors.append(str(exc))
    if data is None:
        result.status = "failed"
        result.errors = errors
        result.stats = {
            "reason": "LiveMathBench 为 gated=auto，未授权 token 下载 403；不伪造数据",
            "fallback": "E 组先用 GSM8K test 1319 + MATH-500 500 + GSM-Symbolic 500；LiveMathBench En 200 待 Lead 提供 HF token 后补",
        }
        result.elapsed_sec = time.time() - t0
        return result

    raw = len(data)
    rng = random.Random(SEED)
    if raw > args.livemathbench_subset:
        indices = sorted(rng.sample(range(raw), args.livemathbench_subset))
    else:
        indices = list(range(raw))
    rows: list[dict[str, Any]] = []
    for index in indices:
        item = data[index]
        question = normalize_text(
            item.get("question") or item.get("problem") or item.get("instruction") or item.get("query") or ""
        )
        answer = clean_answer(
            item.get("answer") or item.get("final_answer") or extract_boxed(item.get("solution") or "")
        )
        if not question or not answer:
            continue
        rows.append(
            {
                "id": f"livemathbench-{index:04d}",
                "source": "livemathbench",
                "prompt": build_prompt(question),
                "answer": answer,
                "group": "test",
            }
        )
    out = RAW_DIR / "test_livemathbench.jsonl"
    result.rows = write_jsonl(out, rows)
    result.raw_rows = raw
    result.output = str(out.relative_to(ROOT))
    result.sha256 = sha256_file(out)
    result.stats = {
        "raw_rows": raw,
        "subset_rows": len(rows),
        "sample_seed": SEED,
        "answer_tokens": summarize_lengths(count_many([r["answer"] for r in rows], tokenizer)),
        "prompt_tokens": summarize_lengths(count_many([r["prompt"] for r in rows], tokenizer)),
    }
    result.elapsed_sec = time.time() - t0
    return result


def _cjk_ratio(text: str) -> float:
    if not text:
        return 0.0
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    return cjk / len(text)


def _wiki_paragraphs(text: str) -> Iterable[str]:
    for para in re.split(r"\n\s*\n", text):
        para = normalize_text(para)
        if not para:
            continue
        if para.startswith(("{|", "|", "[[File:", "[[文件:", "==")):
            continue
        if len(para) < 200 or len(para) > 2000:
            continue
        if _cjk_ratio(para) < 0.25:
            continue
        if para.count("|") > len(para) // 60:
            continue
        yield para


def _collect_wiki_candidates(
    article_iter: Iterable[dict[str, Any]],
    max_candidates: int,
    per_article: int,
) -> tuple[list[str], int]:
    """从文章迭代器收集候选段落；每篇最多 per_article 段，避免只取到少数长条目。"""
    candidates: list[str] = []
    articles = 0
    for article in article_iter:
        articles += 1
        paragraphs = list(_wiki_paragraphs(article.get("text") or ""))[:per_article]
        for para in paragraphs:
            candidates.append(para)
            if len(candidates) >= max_candidates:
                return candidates, articles
    return candidates, articles


def process_wikipedia(args: argparse.Namespace) -> SourceResult:
    """Wikipedia-zh PPL：HTTP range 只读前几个 row group，不下载 587MB 整片。

    P0 质量处理：每篇文章最多取 3 段，先收集 3×目标段数再固定 seed 洗牌，
    避免 2000 段全部来自最先出现的 100 多篇长条目（领域偏置）。
    """
    result = SourceResult("wikipedia_zh")
    t0 = time.time()
    tokenizer = load_qwen_tokenizer(args.model_dir)
    filename = "20231101.zh/train-00000-of-00006.parquet"
    meta = REPOS["wikipedia"]
    url = f"{HF_ENDPOINT}/datasets/{meta['repo_id']}/resolve/{meta['revision']}/{filename}"
    max_candidates = max(args.ppl_rows * 3, args.ppl_rows)
    candidates: list[str] = []
    articles = 0
    method = "http_range"

    try:
        import fsspec
        import pyarrow.parquet as pq

        fs = fsspec.filesystem("https")
        handle = fs.open(url, "rb", block_size=2**20)
        parquet = pq.ParquetFile(handle)

        def _article_iter() -> Iterable[dict[str, Any]]:
            for group_index in range(parquet.metadata.num_row_groups):
                table = parquet.read_row_group(group_index, columns=["title", "text"])
                for article in table.to_pylist():
                    yield article

        candidates, articles = _collect_wiki_candidates(_article_iter(), max_candidates, args.ppl_per_article)
    except Exception as exc:  # noqa: BLE001
        # 兜底：整片下载（大文件；只有 range 读失败才走）
        result.errors.append(f"http_range_failed: {type(exc).__name__}: {exc}; fallback=full_download")
        method = "full_download_fallback"
        try:
            path = hf_download("wikipedia", filename)
            candidates, articles = _collect_wiki_candidates(
                read_parquet_rows(path, ["title", "text"]), max_candidates, args.ppl_per_article
            )
        except Exception as exc2:  # noqa: BLE001
            result.status = "failed"
            result.errors.append(str(exc2))
            result.elapsed_sec = time.time() - t0
            return result

    rng = random.Random(SEED)
    rng.shuffle(candidates)
    selected = candidates[: args.ppl_rows]
    rows = [
        {"id": f"wiki-zh-{index:05d}", "source": "wikipedia_zh", "text": para, "group": "ppl"}
        for index, para in enumerate(selected)
    ]

    out = RAW_DIR / "ppl_wikipedia_zh.jsonl"
    result.rows = write_jsonl(out, rows)
    result.raw_rows = articles
    result.output = str(out.relative_to(ROOT))
    result.sha256 = sha256_file(out)
    result.stats = {
        "articles_read": articles,
        "candidates": len(candidates),
        "paragraphs": result.rows,
        "per_article_cap": args.ppl_per_article,
        "sample_seed": SEED,
        "text_tokens": summarize_lengths(count_many([r["text"] for r in rows], tokenizer)),
        "method": method,
    }
    result.elapsed_sec = time.time() - t0
    return result


# ---------------------------------------------------------------------------
# 调度 / manifest
# ---------------------------------------------------------------------------


PIPELINE = [
    ("gsm8k", process_gsm8k),
    ("math500", process_math500),
    ("gsmsymbolic", process_gsmsymbolic),
    ("livemathbench", process_livemathbench),
    ("deepmath", process_deepmath),
    ("math_train", process_math_train),
    ("ot3", process_ot3),
    ("wikipedia", process_wikipedia),
]


def _base_manifest(args: argparse.Namespace) -> dict[str, Any]:
    return {
        "created_at": utc_now(),
        "endpoint": HF_ENDPOINT,
        "seed": SEED,
        "prompt_template": PROMPT_TEMPLATE,
        "max_response_tokens": args.max_response_tokens,
        "max_prompt_tokens": args.max_prompt_tokens,
        "ot3_target": args.ot3_target,
        "ot3_shards": list(args.ot3_shards),
        "deepmath_shards": list(args.deepmath_shards),
        "ppl_rows": args.ppl_rows,
        "ppl_per_article": args.ppl_per_article,
        "repos": {},
    }


def run_pipeline(args: argparse.Namespace) -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    manifest = _base_manifest(args)
    selected = set(args.only) if args.only else {name for name, _ in PIPELINE}
    if "all" in args.only:
        selected = {name for name, _ in PIPELINE}

    for key, meta in REPOS.items():
        # 只复核本次实际用到的 repo，避免 --only ot3 时白等 8 次 API
        if key not in selected and "all" not in args.only:
            continue
        live = get_live_revision(meta["repo_id"])
        manifest["repos"][key] = {
            "repo_id": meta["repo_id"],
            "license": meta["license"],
            "revision_pin": meta["revision"],
            "revision_live": live,
            "revision_match": (live == meta["revision"]) if live else None,
        }

    for name, func in PIPELINE:
        if name not in selected:
            continue
        print(f"[download] >>> {name}", flush=True)
        try:
            result = func(args)
            manifest[name] = result.to_dict()
            print(
                f"[download] {name}: status={result.status} rows={result.rows} "
                f"raw={result.raw_rows} elapsed={result.elapsed_sec:.1f}s",
                flush=True,
            )
        except Exception as exc:  # noqa: BLE001 - 单源失败不阻断其它源
            manifest[name] = {
                "status": "failed",
                "rows": 0,
                "errors": [f"{type(exc).__name__}: {exc}"],
                "traceback": traceback.format_exc(),
            }
            print(f"[download] {name}: FAILED {type(exc).__name__}: {exc}", flush=True)

    write_json(MANIFEST_PATH, manifest)
    print(f"[download] manifest -> {MANIFEST_PATH.relative_to(ROOT)}", flush=True)
    failed = [name for name, item in manifest.items() if isinstance(item, dict) and item.get("status") == "failed"]
    partial = [name for name, item in manifest.items() if isinstance(item, dict) and item.get("status") == "partial"]
    if partial:
        print("[download] partial sources: " + ", ".join(partial), flush=True)
    if failed:
        print("[download] failed sources: " + ", ".join(failed), flush=True)
    return 0


# ---------------------------------------------------------------------------
# inspect
# ---------------------------------------------------------------------------


INSPECT_TARGETS = {
    "ot3": ("ot3", f"data/train-{OT3_MATH_SHARDS[0]:05d}-of-00120.parquet"),
    "deepmath": ("deepmath", f"data/train-{DEEPMATH_SHARDS[0]:05d}-of-00010.parquet"),
    "gsm8k": ("gsm8k", "main/train-00000-of-00001.parquet"),
    "math500": ("math500", "test.jsonl"),
    "gsmsymbolic": ("gsmsymbolic", "main/test.jsonl"),
    "livemathbench": ("livemathbench", "202505/all_en.jsonl"),
    "wikipedia": ("wikipedia", "20231101.zh/train-00000-of-00006.parquet"),
}


def inspect_sources(args: argparse.Namespace) -> int:
    import requests

    summary: dict[str, Any] = {}
    for name, (repo_key, filename) in INSPECT_TARGETS.items():
        if args.inspect not in ("all", name):
            continue
        meta = REPOS[repo_key]
        info: dict[str, Any] = {
            "repo_id": meta["repo_id"],
            "revision_pin": meta["revision"],
            "license": meta["license"],
        }
        try:
            response = requests.get(f"{HF_ENDPOINT}/api/datasets/{meta['repo_id']}", timeout=30)
            info["api_status"] = response.status_code
            if response.status_code == 200:
                body = response.json()
                info["revision_live"] = body.get("sha")
                info["gated"] = body.get("gated")
        except Exception as exc:  # noqa: BLE001
            info["api_error"] = f"{type(exc).__name__}: {exc}"

        if name in ("gsm8k", "gsmsymbolic", "math500", "livemathbench"):
            try:
                path = hf_download(repo_key, filename, retries=2)
                if filename.endswith(".jsonl"):
                    rows = [json.loads(line) for line in path.open(encoding="utf-8") if line.strip()]
                    info["rows"] = len(rows)
                    info["keys"] = sorted(rows[0].keys()) if rows else []
                    info["sample"] = rows[0] if rows else None
            except Exception as exc:  # noqa: BLE001
                info["download_error"] = f"{type(exc).__name__}: {exc}"
        else:
            try:
                import fsspec
                import pyarrow.parquet as pq

                url = f"{HF_ENDPOINT}/datasets/{meta['repo_id']}/resolve/{meta['revision']}/{filename}"
                fs = fsspec.filesystem("https")
                handle = fs.open(url, "rb", block_size=2**20)
                parquet = pq.ParquetFile(handle)
                info["rows"] = parquet.metadata.num_rows
                info["row_groups"] = parquet.metadata.num_row_groups
                info["schema"] = [str(field) for field in parquet.schema_arrow]
                table = parquet.read_row_group(0)
                sample = table.slice(0, 1).to_pylist()[0] if table.num_rows else {}
                info["sample"] = {
                    key: (str(value)[:600] + ("..." if len(str(value)) > 600 else "")) for key, value in sample.items()
                }
            except Exception as exc:  # noqa: BLE001
                info["download_error"] = f"{type(exc).__name__}: {exc}"
        summary[name] = info
        print(f"== {name}: {json.dumps(info, ensure_ascii=True)[:1200]}", flush=True)
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P0 数据下载/过滤/标准化（HF datasets）")
    parser.add_argument("--inspect", nargs="?", const="all", default=None, help="只查看 schema，不下载")
    parser.add_argument(
        "--only",
        default="all",
        help="逗号分隔的数据源：gsm8k,math500,gsmsymbolic,livemathbench,deepmath,math_train,ot3,wikipedia,all",
    )
    parser.add_argument("--model-dir", default=os.environ.get("QWEN_MODEL_DIR", r"D:\models\Qwen3-0.6B-Base"))
    parser.add_argument("--ot3-target", type=int, default=13000, help="OT3 math 保留条数目标（10–15k）")
    parser.add_argument("--ot3-shards", default=",".join(str(x) for x in OT3_MATH_SHARDS))
    parser.add_argument("--deepmath-shards", default=",".join(str(x) for x in DEEPMATH_SHARDS))
    parser.add_argument("--max-response-tokens", type=int, default=850, help="OT3 response token 上限")
    parser.add_argument("--max-prompt-tokens", type=int, default=800, help="OT3 prompt token 上限（保证 response 有空间）")
    parser.add_argument("--full-sample", type=int, default=200, help="OT3 原始全长 token 抽样条数")
    parser.add_argument("--ppl-rows", type=int, default=2000)
    parser.add_argument("--ppl-per-article", type=int, default=3, help="每篇 wikipedia 文章最多取几段")
    parser.add_argument("--gsmsymbolic-subset", type=int, default=500)
    parser.add_argument("--livemathbench-subset", type=int, default=200)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    args.only = [part.strip() for part in str(args.only).split(",") if part.strip()]
    args.ot3_shards = [int(x) for x in str(args.ot3_shards).split(",") if str(x).strip()]
    args.deepmath_shards = [int(x) for x in str(args.deepmath_shards).split(",") if str(x).strip()]
    if args.inspect:
        return inspect_sources(args)
    return run_pipeline(args)


if __name__ == "__main__":
    raise SystemExit(main())
