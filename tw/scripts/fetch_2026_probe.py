# -*- coding: utf-8 -*-
"""检查 2026 数据文件的粒度结构与候选人接口"""
import json

import requests

PROXY = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
BASE = "https://db.cec.gov.tw/static/elections/data"

# (subject, legis_type, theme, data_level)
THEMES = [
    ("T1", "T1", "7b2f866651534cb46df965eb46833293", "A"),
    ("V0", "00", "ffcfd135381c913e22ef212718621958", "L"),
]

for subj, legis, th, lv in THEMES:
    for dtype in ("tickets", "profiles", "candidates"):
        u = f"{BASE}/{dtype}/ELC/{subj}/{legis}/{th}/{lv}/00_000_00_000_0000.json"
        try:
            r = requests.get(u, proxies=PROXY, timeout=30)
            print(f"{dtype:10} {r.status_code} {len(r.content):>7} {u}")
            if r.status_code == 200:
                d = r.json()
                k = list(d)[0]
                rows = d[k]
                print(f"   rows={len(rows)} keys={list(rows[0])[:14]}")
                print("   sample:", json.dumps(rows[0], ensure_ascii=False)[:350])
        except Exception as e:
            print(dtype, "ERR", e)
    print()
