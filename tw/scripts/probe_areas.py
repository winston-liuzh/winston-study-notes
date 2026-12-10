# -*- coding: utf-8 -*-
"""探测 areas 接口结构（用于逐层下钻）"""
import json

import requests

PROXY = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
BASE = "https://db.cec.gov.tw/static/elections/data"

cases = [
    ("areas/ELC/30c6d409ffd4adbb8c006ce93b1527a1/C/00_000_00_000_0000.json", "C1 areas"),
    ("areas/ELC/7b2f866651534cb46df965eb46833293/C/00_000_00_000_0000.json", "T1 areas"),
    ("areas/ELC/ffcfd135381c913e22ef212718621958/L/00_000_00_000_0000.json", "V0 areas L"),
    ("tickets/ELC/T1/T1/7b2f866651534cb46df965eb46833293/C/00_000_00_000_0000.json", "T1 tickets"),
]

for p, label in cases:
    u = f"{BASE}/{p}"
    r = requests.get(u, proxies=PROXY, timeout=30)
    print(f"\n== {label}: {r.status_code} {len(r.content)}")
    if r.status_code != 200:
        continue
    d = r.json()
    k = list(d)[0]
    rows = d[k]
    print("rows:", len(rows))
    print("keys:", list(rows[0])[:16])
    print("first:", json.dumps(rows[0], ensure_ascii=False)[:400])
    print("last:", json.dumps(rows[-1], ensure_ascii=False)[:250])
