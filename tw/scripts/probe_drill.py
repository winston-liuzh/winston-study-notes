# -*- coding: utf-8 -*-
"""逐层下钻试验：T1 臺北市"""
import json

import requests

PROXY = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
BASE = "https://db.cec.gov.tw/static/elections/data"
TH = "7b2f866651534cb46df965eb46833293"
P = f"ELC/T1/T1/{TH}"

def get(path):
    r = requests.get(f"{BASE}/{path}", proxies=PROXY, timeout=20)
    return r.status_code, (r.json() if r.status_code == 200 else None)

for lv, codes in [("D", "63_000_00_000_0000"), ("L", "63_000_00_010_0000"), ("T", "63_000_00_010_0000")]:
    for kind in ("areas", "tickets"):
        s, d = get(f"{kind}/{P}/{lv}/{codes}.json")
        n = len(d[list(d)[0]]) if d else 0
        print(f"{kind:7} {lv} {codes} -> {s} rows={n}")
        if d and kind == "areas":
            print("   first:", json.dumps(d[list(d)[0]][0], ensure_ascii=False)[:200])
