"""实验队列完成后的 Compshare 自动关机 watchdog（支持 marker 环境变量）。"""
from __future__ import annotations

import json
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

from ucloud.client import Client

MARKER = Path(os.environ.get("WATCHDOG_MARKER", "/workspace/ALL_4090_EXPERIMENTS_DONE"))
LOG = Path("/workspace/logs/auto_shutdown.log")
CREDS = Path(os.environ.get("WATCHDOG_CREDS", "/root/.compshare/credentials.json"))
PATTERN = os.environ.get("WATCHDOG_PATTERN", "train_sft.py|train_dpo.py|train_grpo.py|train_ppo.py|eval_bench.py|eval_ppl.py")


def log(msg):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    line = f"{datetime.now(timezone.utc).isoformat()}Z {msg}"
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def active_jobs():
    r = subprocess.run(["pgrep", "-af", PATTERN], capture_output=True, text=True)
    return [x for x in r.stdout.splitlines() if x.strip() and "auto_shutdown" not in x]


def stop_instance():
    c = json.load(open(CREDS, encoding="utf-8"))
    zone = c.get("zone") or "cn-bj2-03"
    region = "cn-bj2" if zone.startswith("cn-bj2") else "cn-wlcb"
    cl = Client({"region": region,
                 "public_key": c["public_key"], "private_key": c["private_key"],
                 "base_url": "https://api.compshare.cn"})
    return cl.ucompshare().stop_comp_share_instance({"UHostId": c["uhost_id"], "Zone": zone})


def main():
    log(f"watchdog start; marker={MARKER}")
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
