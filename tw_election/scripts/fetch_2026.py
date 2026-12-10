# -*- coding: utf-8 -*-
"""拉取 2026 各职务选举数据（db.cec.gov.tw 静态 JSON）"""
import json
import sys

import requests

PROXY = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
BASE = "https://db.cec.gov.tw/static/elections/data"
TH = "30c6d409ffd4adbb8c006ce93b1527a1"


def url(dtype, type_id, subject_id, legis_id, level, codes):
    return f"{BASE}/{dtype}/{type_id}/{subject_id}/{legis_id}/{TH}/{level}/{codes}.json"


for dtype in ("tickets", "profiles"):
    u = url(dtype, "ELC", "C1", "00", "C", "00_000_00_000_0000")
    r = requests.get(u, proxies=PROXY, timeout=30)
    print(dtype, r.status_code, len(r.content), u)
    if r.status_code == 200:
        data = r.json()
        print("  type:", type(data), "keys/len:", list(data)[:6] if isinstance(data, dict) else len(data))
        sample = data if isinstance(data, list) else data.get("data") or data
        print("  sample:", json.dumps(sample[:2] if isinstance(sample, list) else sample, ensure_ascii=False)[:300])
