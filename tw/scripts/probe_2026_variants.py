# -*- coding: utf-8 -*-
"""对 T1/V0 数据路径做组合探测"""
import requests

PROXY = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
BASE = "https://db.cec.gov.tw/static/elections/data"

T1_TH, T1_GRP = "7b2f866651534cb46df965eb46833293", "de776701b468af9b62f6e9215b3a3238"
V0_TH = "ffcfd135381c913e22ef212718621958"

tests = []
for tid in (T1_TH, T1_GRP):
    for legis in ("T1", "01", "1", "00"):
        for lv in ("A", "C"):
            tests.append(f"tickets/ELC/T1/{legis}/{tid}/{lv}/00_000_00_000_0000.json")
for lv in ("L", "C", "V", "A"):
    tests.append(f"tickets/ELC/V0/00/{V0_TH}/{lv}/00_000_00_000_0000.json")

for p in tests:
    u = f"{BASE}/{p}"
    try:
        r = requests.get(u, proxies=PROXY, timeout=15)
        if r.status_code == 200:
            print("OK", len(r.content), p)
    except Exception:
        pass
print("done")
