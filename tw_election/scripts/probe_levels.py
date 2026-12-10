# -*- coding: utf-8 -*-
"""探测 areas 路径与深层数据路径"""
import requests

PROXY = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
BASE = "https://db.cec.gov.tw/static/elections/data"
T1 = ("T1", "T1", "7b2f866651534cb46df965eb46833293")

pats = [
    f"areas/ELC/T1/T1/{T1[2]}/C/00_000_00_000_0000.json",
    f"areas/ELC/T1/{T1[2]}/C/00_000_00_000_0000.json",
    f"tickets/ELC/T1/T1/{T1[2]}/D/63_000_00_007_0000.json",
    f"tickets/ELC/T1/T1/{T1[2]}/T/63_000_00_007_0000.json",
    f"tickets/ELC/T1/T1/{T1[2]}/L/63_000_00_007_0000.json",
    f"tickets/ELC/T1/T1/{T1[2]}/C/63_000_00_000_0000.json",
]
for p in pats:
    r = requests.get(f"{BASE}/{p}", proxies=PROXY, timeout=20)
    print(r.status_code, len(r.content), p)
    if r.status_code == 200:
        d = r.json(); k = list(d)[0]; rows = d[k]
        print("   rows:", len(rows), "| first:", str(rows[0])[:200])
