# -*- coding: utf-8 -*-
"""桃园区（2002-2022 六届）候选人地盘指数，按里级得票计算"""
import csv
import io
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARCH = ROOT / "raw" / "cec_bulk" / "votedata" / "votedata" / "votedata" / "voteData"
OUT = ROOT / "output" / "locale_all.json"

RACES = [
    (2002, "2002縣市議員/區域"),
    (2005, "2005縣市議員/區域"),
    (2009, "20091205-縣市長縣市議員及鄉鎮長/區域議員"),
    (2014, "2014-103年地方公職人員選舉/直轄市區域議員"),
    (2018, "2018-107年地方公職人員選舉/直轄市區域議員"),
    (2022, "2022-111年地方公職人員選舉/T1/prv"),
]


def rows(p):
    raw = p.read_bytes()
    for enc in ("utf-8-sig", "cp950"):
        try:
            t = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    return [[c.strip().lstrip("'") for c in r] for r in csv.reader(io.StringIO(t)) if r]


def analyze(d, year):
    base, cand, tks = rows(d / "elbase.csv"), rows(d / "elcand.csv"), rows(d / "elctks.csv")
    part = {r[0]: r[1] for r in rows(d / "elpaty.csv")}

    cands_t = [r for r in base if len(r) >= 6 and r[5] in ("桃園區", "桃園市")
               and r[4] == "0000" and r[3] != "000"]
    if not cands_t:
        return None
    cands_t.sort(key=lambda r: (r[5] != "桃園區",))
    t = cands_t[0]
    prov, county, area, dept = t[0], t[1], t[2], t[3]

    vname = {r[4]: r[5] for r in base if len(r) >= 6 and r[0] == prov and r[1] == county
             and r[2] == area and r[3] == dept and r[4] != "0000"}

    cands = {}
    elected = set()
    for r in cand:
        if len(r) >= 8 and r[0] == prov and r[1] == county and r[2] == area:
            cands[r[5]] = {"name": r[6], "party": part.get(r[7], r[7]), "sex": r[6]}
            if len(r) > 14 and r[14] in ("*", "!"):
                elected.add(r[5])

    village = {}
    for r in tks:
        if len(r) >= 10 and r[0] == prov and r[1] == county and r[2] == area and r[3] == dept \
                and r[4] != "0000" and r[5] in ("0", "0000", ""):
            village.setdefault(r[4], {})[r[6]] = int(r[7] or 0)

    total_i = {li: sum(x.values()) for li, x in village.items()}
    V = sum(total_i.values())
    N = len(village)
    if not V:
        return None

    out = []
    for seq, meta in cands.items():
        v_j = sum(x.get(seq, 0) for x in village.values())
        if v_j == 0:
            continue
        hhi = sum((x.get(seq, 0) / v_j) ** 2 for x in village.values())
        e_hhi = sum((s / V) ** 2 for s in total_i.values())
        hn = (hhi - e_hhi) / (1 - e_hhi) if e_hhi < 1 else 0
        chi2 = sum((x.get(seq, 0) - total_i[li] * v_j / V) ** 2 / (total_i[li] * v_j / V)
                   for li, x in village.items() if total_i[li] > 0)
        top = sorted(((x.get(seq, 0), li) for li, x in village.items()), reverse=True)[:5]
        covered = sum(1 for x in village.values() if x.get(seq, 0) > 0)
        out.append({
            "name": meta["name"], "party": meta["party"], "votes": v_j,
            "elected": seq in elected,
            "coverage": round(covered / N * 100, 1),
            "small": v_j < 1000 or covered < N / 2,
            "share": round(v_j / V * 100, 2),
            "hhi": round(hhi, 5), "hhi_norm": round(hn, 4),
            "phi": round(chi2 / (N - 1), 2),
            "top5_share": round(sum(a for a, _ in top) / v_j * 100, 1),
            "zero_villages": sum(1 for x in village.values() if x.get(seq, 0) == 0),
            "best_village": vname.get(top[0][1], top[0][1]),
            "best_votes": top[0][0],
            "best_share": round(top[0][0] / total_i[top[0][1]] * 100, 1),
        })
    out.sort(key=lambda x: -x["phi"])
    return {"year": year, "area": t[5], "n_villages": N, "total_votes": V, "n_cands": len(out),
            "candidates": out}


def main():
    years = []
    for y, rel in RACES:
        r = analyze(ARCH / rel, y)
        print(y, "ok" if r else "MISSING", r and f"里={r['n_villages']} 票={r['total_votes']} 人={r['n_cands']}")
        if r:
            years.append(r)
    phi_max = max(c["phi"] for y in years for c in y["candidates"])
    share_max = max(c["share"] for y in years for c in y["candidates"])
    data = {"years": years, "domain": {"phi_min": 1, "phi_max": math.ceil(phi_max),
                                       "share_max": math.ceil(share_max)}}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print("domain:", data["domain"], "->", OUT)


if __name__ == "__main__":
    main()
