"""通用工具：prompt 模板、答案抽取、显存/日志工具。"""

import json
import random
import re
from pathlib import Path

import torch

# 训练与评测共用的 prompt 模板（Qwen3 base 没有 chat template，用纯文本模板）
PROMPT_TEMPLATE = (
    "问题：{question}\n"
    "请逐步推理，并在最后一行以 #### 给出最终答案。\n"
    "答案："
)

_NUM = r"-?\d[\d,]*(?:\.\d+)?"


def set_seed(seed: int = 42):
    random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def build_prompt(question: str) -> str:
    return PROMPT_TEMPLATE.format(question=question.strip())


def extract_pred(text: str):
    """从模型输出里抽答案：优先取最后一个 #### 后的数字，其次取最后一个数字。"""
    m = re.findall(r"####\s*(" + _NUM + ")", text)
    if m:
        return m[-1].replace(",", "").rstrip(".")
    nums = re.findall(_NUM, text)
    return nums[-1].replace(",", "").rstrip(".") if nums else None


def extract_gold(answer: str):
    """从 GSM8K 标准答案里抽 #### 后的数字。"""
    m = re.search(r"####\s*(" + _NUM + ")", answer)
    if not m:
        return None
    return m.group(1).replace(",", "").rstrip(".")


def is_correct(pred, gold) -> bool:
    if pred is None or gold is None:
        return False
    try:
        return abs(float(pred) - float(gold)) < 1e-4
    except (TypeError, ValueError):
        return str(pred).strip() == str(gold).strip()


def has_answer_format(text: str) -> bool:
    """输出里是否出现了 ####（格式错误率统计用）。"""
    return "####" in text


class PeakMemory:
    """上下文管理器：测量一段代码的显存峰值（GB）。"""

    def __init__(self):
        self.peak_gb = 0.0

    def __enter__(self):
        torch.cuda.reset_peak_memory_stats()
        return self

    def __exit__(self, *exc):
        self.peak_gb = torch.cuda.max_memory_allocated() / 2**30


def append_jsonl(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
