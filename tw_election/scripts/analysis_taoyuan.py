# -*- coding: utf-8 -*-
"""桃园市桃园区 议员选举：各政党票数/得票率、投票率、选举人数（1998-2026）"""
import json
import sqlite3

c = sqlite3.connect("db/tw_election.db")
c.row_factory = sqlite3.Row

# 桃园区（含 2014 前县辖市桃园市）对应的 district 代码
AREA_CODES = [
    ("68", "000", "010"),  # 2014+ 桃园区
    ("03", "003", "001"),  # 桃园县桃园市（多数年份）
    ("01", "003", "001"),  # 桃园县桃园市（另一套代码）
    ("01", "006", "001"),
]

RACES = [
    "voteData/1998縣市議員::區域",
    "voteData/2002縣市議員::區域",
    "voteData/2005縣市議員::區域",
    "voteData/20091205-縣市長縣市議員及鄉鎮長::區域議員",
    "voteData/2014-103年地方公職人員選舉::直轄市區域議員",
    "voteData/2018-107年地方公職人員選舉::直轄市區域議員",
    "voteData/2022-111年地方公職人員選舉::T1/prv",
    "2026/T1/T1",
]

result = []
for rid in RACES:
    meta = c.execute("select year,election_name from dim_race where race_id=?", (rid,)).fetchone()
    if not meta:
        print("MISSING race", rid)
        continue
    year = meta["year"]

    placeholders = ",".join(["(prov=? and county=? and district=?)"] * len(AREA_CODES))
    params = [x for code in AREA_CODES for x in code]

    # 得票：district 层，按政党聚合
    q = f"""
        select k.party_name party, count(distinct k.seq) cands, sum(v.votes) votes
        from fact_votes v join dim_candidate k
          on k.race_id=v.race_id and k.cand_area_key=v.cand_area_key and k.seq=v.seq
        where v.race_id=? and v.level='district' and ({' or '.join(['(v.prov=? and v.county=? and v.district=?)']*len(AREA_CODES))})
        group by k.party_name order by votes desc
    """
    rows = c.execute(q, [rid] + params).fetchall()

    # 投票概况
    q2 = f"""
        select sum(valid) valid, sum(invalid) invalid, sum(total) total,
               sum(electors) electors, sum(population) population
        from fact_profile
        where race_id=? and level='district' and ({' or '.join(['(prov=? and county=? and district=?)']*len(AREA_CODES))})
    """
    p = c.execute(q2, [rid] + params).fetchone()

    if not rows:
        print("no votes", rid)
        continue

    parties = [{"party": r["party"] or "无党籍", "cands": r["cands"], "votes": r["votes"]} for r in rows]
    total_votes = sum(x["votes"] for x in parties)
    for x in parties:
        x["share"] = round(x["votes"] / total_votes * 100, 2) if total_votes else 0

    result.append({
        "year": year,
        "race_id": rid,
        "parties": parties,
        "total_votes": total_votes,
        "valid": p["valid"], "invalid": p["invalid"], "total": p["total"],
        "electors": p["electors"], "population": p["population"],
        "turnout": round((p["total"] or 0) / p["electors"] * 100, 2) if p["electors"] else None,
        "n_cands": sum(x["cands"] for x in parties),
    })

print(json.dumps(result, ensure_ascii=False, indent=1))
with open("output/taoyuan_councilor.json", "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=1)
