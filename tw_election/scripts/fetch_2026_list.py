# -*- coding: utf-8 -*-
"""抓取 2026(115年) 各职务的主题清单"""
import json

import requests

PROXY = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
BASE = "https://db.cec.gov.tw/static/elections/list"

SUBJECTS = ["C1", "C2", "T1", "T2", "D2", "D1", "R2", "R1", "V0"]

for s in SUBJECTS:
    u = f"{BASE}/ELC_{s}.json"
    try:
        r = requests.get(u, proxies=PROXY, timeout=30)
        print(f"\n== {s} HTTP {r.status_code} size={len(r.content)}")
        if r.status_code != 200:
            continue
        data = r.json()
        print("  type:", type(data).__name__, "len:", len(data) if hasattr(data, "__len__") else "-")
        items = data if isinstance(data, list) else data.get("data", [])
        for it in items[:3]:
            print("  sample:", json.dumps(it, ensure_ascii=False)[:400])
        # 找 115/2026
        hits = [it for it in items if "115" in json.dumps(it, ensure_ascii=False) or "2026" in json.dumps(it, ensure_ascii=False)]
        print("  2026 hits:", len(hits))
        for h in hits:
            print("   ->", json.dumps(h, ensure_ascii=False)[:300])
    except Exception as e:
        print(s, "ERR", e)
