# -*- coding: utf-8 -*-
"""候选人「地盘效应」分析：2022 桃园区市议员，里级得票集中度"""
import csv
import io
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "raw" / "cec_bulk" / "votedata" / "votedata" / "votedata" / "voteData" / "2022-111年地方公職人員選舉" / "T1" / "prv"
OUT = ROOT / "output" / "locale_2022.json"


def rows(name):
    raw = (DIR / name).read_bytes()
    for enc in ("utf-8-sig", "cp950"):
        try:
            t = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    return [[c.strip().lstrip("'") for c in r] for r in csv.reader(io.StringIO(t)) if r]


base, cand, tks = rows("elbase.csv"), rows("elcand.csv"), rows("elctks.csv")
part = {r[0]: r[1] for r in rows("elpaty.csv")}

# 桃园区区级行
tgt = next(r for r in base if len(r) >= 6 and r[5] == "桃園區" and r[4] == "0000" and r[3] != "000")
prov, county, area, dept = tgt[0], tgt[1], tgt[2], tgt[3]

vname = {r[4]: r[5] for r in base
         if len(r) >= 6 and r[0] == prov and r[1] == county and r[2] == area and r[3] == dept
         and r[4] != "0000"}

cands = {}
for r in cand:
    if len(r) >= 8 and r[0] == prov and r[1] == county and r[2] == area:
        cands[r[5]] = {"name": r[6], "party": part.get(r[7], r[7]), "seq": r[5]}

# 里级得票
village = {}
for r in tks:
    if len(r) >= 10 and r[0] == prov and r[1] == county and r[2] == area and r[3] == dept \
            and r[4] != "0000" and r[5] in ("0", "0000", ""):
        li, seq, v = r[4], r[6], int(r[7] or 0)
        village.setdefault(li, {})[seq] = v

total_i = {li: sum(d.values()) for li, d in village.items()}
V = sum(total_i.values())
N = len(village)

out = []
for seq, meta in cands.items():
    v_j = sum(d.get(seq, 0) for d in village.values())
    if v_j == 0:
        continue
    hhi = sum((d.get(seq, 0) / v_j) ** 2 for d in village.values())
    e_hhi = sum((t / V) ** 2 for t in total_i.values())
    hn = (hhi - e_hhi) / (1 - e_hhi) if e_hhi < 1 else 0
    chi2 = sum((d.get(seq, 0) - total_i[li] * v_j / V) ** 2 / (total_i[li] * v_j / V)
               for li, d in village.items() if total_i[li] > 0)
    phi = chi2 / (N - 1)
    top = sorted(((d.get(seq, 0), li) for li, d in village.items()), reverse=True)[:5]
    out.append({
        "seq": seq, "name": meta["name"], "party": meta["party"],
        "votes": v_j, "share": round(v_j / V * 100, 2),
        "hhi": round(hhi, 5), "hhi_norm": round(hn, 4), "phi": round(phi, 2),
        "top5_share": round(sum(x[0] for x in top) / v_j * 100, 1),
        "zero_villages": sum(1 for d in village.values() if d.get(seq, 0) == 0),
        "best_village": vname.get(top[0][1], top[0][1]),
        "best_votes": top[0][0],
        "best_share": round(top[0][0] / total_i[top[0][1]] * 100, 1) if top[0][0] else 0,
    })

out.sort(key=lambda x: -x["phi"])
result = {"year": 2022, "area": "桃園區", "n_villages": N, "total_votes": V,
          "baseline_phi": 1.0, "candidates": out}
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")

print(f"里数={N} 总票={V} 候选人={len(out)}")
print(f"{'候选人':<6}{'政党':<10}{'得票':>7}{'得票率':>7}{'phi':>8}{'HHI归':>7}{'前5里':>7}{'零票里':>6}  最强里")
for x in out:
    print(f"{x['name']:<6}{x['party'][:6]:<10}{x['votes']:>7}{x['share']:>6}%{x['phi']:>8}{x['hhi_norm']:>7}"
          f"{x['top5_share']:>6}%{x['zero_villages']:>6}  {x['best_village']}({x['best_votes']})")
