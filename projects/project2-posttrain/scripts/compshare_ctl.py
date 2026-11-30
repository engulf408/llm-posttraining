#!/usr/bin/env python3
"""Compshare 实例控制（只读/关机）；凭据默认 ~/.compshare/credentials.json。

用法：
  python scripts/compshare_ctl.py describe
  python scripts/compshare_ctl.py stop --confirm STOP
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from ucloud.client import Client


def load(path):
    p = os.path.expanduser(path)
    with open(p, encoding="utf-8") as f:
        c = json.load(f)
    for k in ("public_key", "private_key", "uhost_id"):
        if not c.get(k) or "xxxxxxxx" in str(c.get(k)):
            raise SystemExit(f"credentials missing/placeholder: {k}")
    return c


def make_client(c):
    return Client({
        "region": c.get("region") or "cn-wlcb",
        "public_key": c["public_key"],
        "private_key": c["private_key"],
        "base_url": "https://api.compshare.cn",
    })


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["describe", "stop"])
    ap.add_argument("--credentials", default="~/.compshare/credentials.json")
    ap.add_argument("--confirm", default="")
    args = ap.parse_args()
    c = load(args.credentials)
    cl = make_client(c)
    svc = cl.ucompshare()
    try:
        if args.action == "describe":
            r = svc.describe_comp_share_instance({"UHostIds": [c["uhost_id"]]})
            for x in r.get("UHostSet", []):
                print(json.dumps({k: x.get(k) for k in
                                  ("UHostId", "Name", "State", "Zone", "GpuType", "GPU", "CreateTime")},
                                 ensure_ascii=False))
            print("TotalCount", r.get("TotalCount"))
        else:
            if args.confirm != "STOP":
                raise SystemExit("refusing stop: pass --confirm STOP")
            # cn-bj2 区域的 Zone，不能用 client 的 cn-wlcb Region
            stop_client = Client({
                "region": "cn-bj2",
                "public_key": c["public_key"],
                "private_key": c["private_key"],
                "base_url": "https://api.compshare.cn",
            })
            r = stop_client.ucompshare().stop_comp_share_instance(
                {"UHostId": c["uhost_id"], "Zone": c.get("zone") or "cn-bj2-03"})
            print("stop response", json.dumps(r, ensure_ascii=False))
    except Exception as e:  # noqa: BLE001
        print("ERROR", type(e).__name__, str(e)[:1000], file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
