#!/usr/bin/env python3
"""实验队列完成后的 Compshare 自动关机 watchdog。

条件：
  1. /workspace/ALL_4090_EXPERIMENTS_DONE 存在；
  2. 连续 3 次巡检（60s/次）没有训练/评测/vLLM 进程；
然后调用 StopCompShareInstance 关闭实例，并记录日志。
"""
from __future__ import annotations

import json
import os
import subprocess
import time
from datetime import datetime
from pathlib import Path

from ucloud.client import Client

MARKER = Path("/workspace/ALL_4090_EXPERIMENTS_DONE")
LOG = Path("/workspace/logs/auto_shutdown.log")
CREDS = Path("/root/.compshare/credentials.json")
PATTERN = "train_sft.py|train_dpo.py|train_grpo.py|train_ppo.py|eval_bench.py|eval_ppl.py"


def log(msg):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    line = f"{datetime.utcnow().isoformat()}Z {msg}"
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def active_jobs():
    r = subprocess.run(["pgrep", "-af", PATTERN], capture_output=True, text=True)
    return [x for x in r.stdout.splitlines() if x.strip() and "auto_shutdown" not in x]


def stop_instance():
    c = json.load(open(CREDS, encoding="utf-8"))
    # StopCompShareInstance 的 Region/Zone 属于 cn-bj2，不是 cn-wlcb；
    # 只传 UHostId 会报 Zone required，Region 不对会报 Zone not available。
    cl = Client({"region": "cn-bj2",
                 "public_key": c["public_key"], "private_key": c["private_key"],
                 "base_url": "https://api.compshare.cn"})
    r = cl.ucompshare().stop_comp_share_instance(
        {"UHostId": c["uhost_id"], "Zone": c.get("zone") or "cn-bj2-03"})
    return r


def main():
    log("watchdog start; waiting for completion marker")
    quiet = 0
    while True:
        if not MARKER.exists():
            quiet = 0
            time.sleep(60)
            continue
        jobs = active_jobs()
        if jobs:
            quiet = 0
            log(f"marker exists but jobs running: {jobs[:3]}")
            time.sleep(60)
            continue
        quiet += 1
        log(f"marker exists, no jobs; quiet={quiet}/3")
        if quiet >= 3:
            try:
                r = stop_instance()
                log(f"STOP_OK {json.dumps(r, ensure_ascii=False)}")
            except Exception as e:  # noqa: BLE001
                log(f"STOP_ERROR {type(e).__name__}: {e}")
            return
        time.sleep(60)


if __name__ == "__main__":
    main()
