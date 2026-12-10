# -*- coding: utf-8 -*-
"""探测 db.cec.gov.tw 静态数据/下载接口（一次性侦察脚本）"""
import glob
import re

import requests

PROXY = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
BASE = "https://db.cec.gov.tw"
TH = "30c6d409ffd4adbb8c006ce93b1527a1"

candidates = []
for ct in ("C1", "ELC_C1", "elections", "vote", "elc"):
    for prefix in ("data", "data/areas"):
        for lv in ("C", "N"):
            candidates.append(f"/static/elections/{prefix}/{ct}/{TH}/{lv}/00_000_00_000_0000.json")
candidates += [
    f"/static/elections/data/ELC/{TH}/C/00_000_00_000_0000.json",
    f"/static/elections/download/ELC/{TH}.zip",
]

for p in candidates:
    try:
        r = requests.get(BASE + p, proxies=PROXY, timeout=20)
        print(f"{r.status_code} {len(r.content):>8} {p}")
    except Exception as e:
        print(f"ERR {p} {e}")

print("\n--- JS 中 download/zip/xlsx 相关字符串 ---")
found = set()
for f in glob.glob("raw/_probe/db_*.js"):
    t = open(f, encoding="utf-8", errors="replace").read()
    for m in re.finditer(r"[\"'](/[^\"']{0,120}?(?:download|zip|xlsx|ods)[^\"']{0,60})[\"']", t, re.I):
        found.add(m.group(1))
for x in sorted(found)[:40]:
    print(x)
