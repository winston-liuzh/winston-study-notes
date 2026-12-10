# -*- coding: utf-8 -*-
"""列出 2026 桃园区（68/010）议员候选人"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
d = ROOT / "raw" / "cec_2026" / "T1" / "T1" / "D"
rows = {}
for f in d.glob("*.tickets.json"):
    data = json.loads(f.read_text(encoding="utf-8"))
    for rr in data.values():
        for r in rr:
            if r["prv_code"] == "68" and r["dept_code"] == "010" and r["li_code"] == "0000":
                rows[r["cand_no"]] = (r["cand_name"], r.get("party_name"), r["ticket_num"], r["is_victor"], r.get("cand_sex"))
for k in sorted(rows, key=lambda x: -rows[x][2]):
    print(k, rows[k])
