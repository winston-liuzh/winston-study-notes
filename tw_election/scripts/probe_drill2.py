# -*- coding: utf-8 -*-
"""BFS 下钻：验证 C→D→L→T 层级链"""
import json

import requests

PROXY = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
BASE = "https://db.cec.gov.tw/static/elections/data"
TH = "7b2f866651534cb46df965eb46833293"
P = f"ELC/T1/T1/{TH}"


def get(path):
    r = requests.get(f"{BASE}/{path}", proxies=PROXY, timeout=20)
    return r.status_code, (r.json() if r.status_code == 200 else None)


# 取台北市士林区代码
s, d = get(f"areas/{P}/D/63_000_00_000_0000.json")
rows = d[list(d)[0]]
codes = [(r["prv_code"], r["city_code"], r["area_code"], r["dept_code"], r["li_code"], r["area_name"]) for r in rows]
print("districts:", codes[:4])

pv, ct, ar, dp, li, nm = codes[1]
key = f"{pv}_{ct}_{ar}_{dp}_{li}"
for lv in ("L", "T", "D", "V"):
    for kind in ("areas", "tickets"):
        s, d = get(f"{kind}/{P}/{lv}/{key}.json")
        n = len(d[list(d)[0]]) if d else 0
        print(f"{kind:7} {lv} {key} -> {s} rows={n}")
        if d and n:
            print("   first:", json.dumps(d[list(d)[0]][0], ensure_ascii=False)[:220])
