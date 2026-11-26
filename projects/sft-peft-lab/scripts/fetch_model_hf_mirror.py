"""从 hf-mirror 并行下载模型文件（不依赖 hf CLI，规避 xet 卡住的问题）。

背景：部分环境下 `hf download` 会卡在 0 KB/s（xet 协议问题），本脚本用带 Range 的
多连接并发下载大文件（model.safetensors），可断点续传。

用法：
  python scripts/fetch_model_hf_mirror.py --repo Qwen/Qwen3-0.6B-Base --dest D:/models/Qwen3-0.6B-Base
  python scripts/fetch_model_hf_mirror.py --repo Qwen/Qwen3-0.6B-Base --workers 8
"""

import argparse
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

FILES = [
    "config.json",
    "generation_config.json",
    "tokenizer_config.json",
    "tokenizer.json",
    "vocab.json",
    "merges.txt",
    "model.safetensors",
    "README.md",
    "LICENSE",
    ".gitattributes",
]

SMALL_FILE_LIMIT = 8 * 1024 * 1024  # 8MB 以下单连接下载


def file_url(base, name):
    return f"{base}/{name}"


def get_size(url):
    """用 Range 请求拿文件总大小（hf-mirror 的 HEAD content-length 不可靠，会返回 20）。"""
    r = requests.get(url, headers={"Range": "bytes=0-0"}, stream=True, timeout=60)
    r.raise_for_status()
    content_range = r.headers.get("content-range") or r.headers.get("Content-Range")
    if content_range and "/" in content_range:
        size = int(content_range.split("/")[-1])
    else:
        size = int(r.headers.get("content-length", 0))
    r.close()
    return size


def download_single(url, dest: Path, retries=3):
    for attempt in range(retries):
        try:
            with requests.get(url, stream=True, timeout=(30, 300)) as r:
                r.raise_for_status()
                with open(dest, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
            return
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(2)


def download_range(url, start, end, dest: Path, retries=3):
    headers = {"Range": f"bytes={start}-{end}"}
    expect = end - start + 1
    for attempt in range(retries):
        try:
            got = 0
            with requests.get(url, headers=headers, stream=True, timeout=(30, 300)) as r:
                r.raise_for_status()
                with open(dest, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
                        got += len(chunk)
            if got == expect:
                return
            raise IOError(f"字节数不符: got {got} / expect {expect}")
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(2)


def download_parallel(url, dest: Path, size: int, workers: int, chunk_mb: int):
    chunk = chunk_mb * 1024 * 1024
    ranges = [(s, min(s + chunk - 1, size - 1)) for s in range(0, size, chunk)]
    parts_dir = dest.with_suffix(dest.suffix + ".parts")
    parts_dir.mkdir(parents=True, exist_ok=True)
    parts = [parts_dir / f"part_{i:04d}" for i in range(len(ranges))]

    # 断点续传：已完整下载的 part 跳过
    todo = []
    for (s, e), p in zip(ranges, parts):
        if p.exists() and p.stat().st_size == e - s + 1:
            continue
        todo.append((s, e, p))
    print(f"  大文件 {dest.name}: {size/(1<<20):.1f}MB, {len(ranges)} 段, 待下载 {len(todo)} 段")

    done = 0
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(download_range, url, s, e, p): (s, e) for s, e, p in todo}
        for fut in as_completed(futs):
            fut.result()
            done += 1
            if done % 4 == 0 or done == len(todo):
                got = sum(p.stat().st_size for p in parts)
                print(f"    进度 {got/(1<<20):.1f}/{size/(1<<20):.1f}MB "
                      f"({ (time.time()-t0):.0f}s, {got/max(1e-6,time.time()-t0)/1e6:.2f}MB/s)")

    # 合并
    tmp = dest.with_suffix(".tmp")
    with open(tmp, "wb") as out:
        for p in parts:
            with open(p, "rb") as f:
                shutil.copyfileobj(f, out, 1 << 20)
    if tmp.stat().st_size != size:
        raise IOError(f"合并后大小不对: {tmp.stat().st_size} != {size}")
    tmp.replace(dest)
    shutil.rmtree(parts_dir, ignore_errors=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--repo", default="Qwen/Qwen3-0.6B-Base")
    p.add_argument("--base-url", default="https://hf-mirror.com")
    p.add_argument("--dest", default="D:/models/Qwen3-0.6B-Base")
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--chunk-mb", type=int, default=64)
    args = p.parse_args()

    base = f"{args.base_url}/{args.repo}/resolve/main"
    dest = Path(args.dest)
    dest.mkdir(parents=True, exist_ok=True)
    print(f"下载 {args.repo} -> {dest}")

    for name in FILES:
        url = file_url(base, name)
        target = dest / name
        size = 0
        try:
            size = get_size(url)
        except Exception as e:
            print(f"  警告：拿不到 {name} 的大小（{e}），按小文件处理")
        if size > 0 and target.exists() and target.stat().st_size == size:
            print(f"  [skip] {name} ({size/1e6:.1f}MB)")
            continue
        label = f"{size/1e6:.1f}MB" if size else "大小未知"
        print(f"  [get ] {name} ({label})")
        if size > SMALL_FILE_LIMIT:
            download_parallel(url, target, size, args.workers, args.chunk_mb)
        else:
            download_single(url, target)
        actual = target.stat().st_size
        if size and actual != size:
            raise SystemExit(f"{name} 大小不对: {actual} != {size}")
    print("全部完成。运行 python src/verify_model.py --model", dest, "核对配置")


if __name__ == "__main__":
    main()
