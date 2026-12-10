# -*- coding: utf-8 -*-
"""探测 2026 桃园区更细层级（里/开票所）是否可访问"""
import requests

PROXY = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
B = "https://db.cec.gov.tw/static/elections/data"
TH = "7b2f866651534cb46df965eb46833293"  # T1/T1 主题
P = f"ELC/T1/T1/{TH}"

codes = ["68_000_01_010_0000", "68_000_00_010_0000", "68_000_01_010_0001", "68_000_01_000_0000"]
for kind in ("areas", "tickets", "profiles"):
    for lv in ("D", "L", "T", "V", "S", "A", "R"):
        for c in codes:
            u = f"{B}/{kind}/{P}/{lv}/{c}.json"
            try:
                r = requests.get(u, proxies=PROXY, timeout=10)
                if r.status_code == 200:
                    d = r.json()
                    n = sum(len(v) for v in d.values()) if isinstance(d, dict) else len(d)
                    print("OK", kind, lv, c, n)
            except Exception:
                pass
print("done")
