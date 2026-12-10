# -*- coding: utf-8 -*-
"""从原始文件计算：桃园市桃园区议员选举 各政党票数/得票率/投票率/选举人数"""
import csv
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARCH = ROOT / "raw" / "cec_bulk" / "votedata" / "votedata" / "votedata" / "voteData"
OUT = ROOT / "output" / "taoyuan_councilor.json"

RACES = [
    (1998, "1998縣市議員/區域"),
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


def one(d, year):
    p = d
    base, cand, tks, prof = (rows(p / "elbase.csv"), rows(p / "elcand.csv"),
                             rows(p / "elctks.csv"), rows(p / "elprof.csv"))
    # 找桃园市/桃园区（district 层）
    targets = [r for r in base if len(r) >= 6 and r[5] in ("桃園市", "桃園區") and r[4] == "0000" and r[3] != "000"]
    if not targets:
        targets = [r for r in base if len(r) >= 6 and "桃園" in r[5] and r[3] != "000"]
    if not targets:
        return None
    targets.sort(key=lambda r: (r[5] != "桃園區",))
    tgt = targets[0]
    prov, county, sel, dist = tgt[0], tgt[1], tgt[2], tgt[3]

    part = {r[0]: r[1] for r in rows(p / "elpaty.csv")}
    cands = {}
    for r in cand:
        if len(r) >= 8 and r[0] == prov and r[1] == county and r[2] == sel:
            cands[r[5]] = (r[6], part.get(r[7], r[7]))

    votes = {}
    for r in tks:
        if len(r) >= 8 and r[0] == prov and r[1] == county and r[2] == sel and r[3] == dist \
                and r[4] == "0000" and r[5] in ("0", "0000", ""):
            votes[r[6]] = int(r[7] or 0)

    pr = None
    for r in prof:
        if len(r) >= 10 and r[0] == prov and r[1] == county and r[2] == sel and r[3] == dist \
                and r[4] == "0000" and r[5] in ("0", "0000", ""):
            pr = r
            break

    parties = {}
    for seq, v in votes.items():
        name, party = cands.get(seq, ("?", "未知"))
        parties.setdefault(party, {"votes": 0, "cands": 0})
        parties[party]["votes"] += v
        parties[party]["cands"] += 1
    total_votes = sum(x["votes"] for x in parties.values())
    plist = sorted(({"party": k, "votes": v["votes"], "cands": v["cands"],
                     "share": round(v["votes"] / total_votes * 100, 2) if total_votes else 0}
                    for k, v in parties.items()), key=lambda x: -x["votes"])
    rec = {
        "year": year, "area": tgt[5],
        "parties": plist, "total_votes": total_votes, "n_cands": sum(x["cands"] for x in plist),
        "valid": int(pr[6]) if pr else None, "invalid": int(pr[7]) if pr else None,
        "total": int(pr[8]) if pr else None, "electors": int(pr[9]) if pr else None,
        "turnout": round(int(pr[8]) / int(pr[9]) * 100, 2) if pr and int(pr[9]) else None,
    }
    return rec


def y2026():
    d = ROOT / "raw" / "cec_2026" / "T1" / "T1" / "D"
    parties = {}
    for f in d.glob("*.tickets.json"):
        data = json.loads(f.read_text(encoding="utf-8"))
        for k, rr in data.items():
            for r in rr:
                if r["prv_code"] == "68" and r["dept_code"] == "010" and r["li_code"] == "0000":
                    p = r.get("party_name") or "无党籍"
                    parties.setdefault(p, {"votes": 0, "cands": 0})
                    parties[p]["votes"] += int(r["ticket_num"])
                    parties[p]["cands"] += 1
    total_votes = sum(v["votes"] for v in parties.values())
    plist = sorted(({"party": k, "votes": v["votes"], "cands": v["cands"],
                     "share": round(v["votes"] / total_votes * 100, 2) if total_votes else 0}
                    for k, v in parties.items()), key=lambda x: -x["votes"])

    prof = {}
    for f in d.glob("*.profiles.json"):
        data = json.loads(f.read_text(encoding="utf-8"))
        for k, rr in data.items():
            for r in rr:
                if r["prv_code"] == "68" and r["dept_code"] == "010" and r["li_code"] == "0000":
                    prof = r
    return {
        "year": 2026, "area": "桃園區", "parties": plist, "total_votes": total_votes,
        "n_cands": sum(x["cands"] for x in plist),
        "valid": prof.get("valid_ticket"), "invalid": prof.get("invalid_ticket"),
        "total": prof.get("vote_ticket"), "electors": prof.get("votable_population"),
        "turnout": round(prof["vote_ticket"] / prof["votable_population"] * 100, 2)
        if prof.get("vote_ticket") and prof.get("votable_population") else None,
    }


def main():
    out = []
    for year, rel in RACES:
        rec = one(ARCH / rel, year)
        print(year, "ok" if rec else "MISSING")
        if rec:
            out.append(rec)
    out.append(y2026())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("->", OUT)


if __name__ == "__main__":
    main()
