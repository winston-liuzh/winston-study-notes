# -*- coding: utf-8 -*-
"""检查各届议员选举的层级覆盖（站/里/乡镇）"""
import sqlite3

c = sqlite3.connect("db/tw_election.db")
races = [r[0] for r in c.execute(
    "select race_id from dim_race where office in ('COUNTY_COUNCIL','COUNCIL_MUNI') order by year")]
for rid in races:
    levels = dict(c.execute("select level,count(*) from fact_votes where race_id=? group by level", (rid,)).fetchall())
    print(f"{rid:<58} {levels}")

print("\n== 2022 T1/prv 桃园区 ==")
for r in c.execute("""select level,count(*),sum(votes) from fact_votes
                      where race_id='voteData/2022-111年地方公職人員選舉::T1/prv'
                        and prov='68' and county='000' and district='010'
                      group by level"""):
    print(r)
print("\n== 2022 桃园区 村里数 / 开票所数 ==")
print("village rows:", c.execute("""select count(distinct village) from fact_votes
      where race_id='voteData/2022-111年地方公職人員選舉::T1/prv' and level='village'
        and prov='68' and district='010'""").fetchone()[0])
print("station rows:", c.execute("""select count(distinct station) from fact_votes
      where race_id='voteData/2022-111年地方公職人員選舉::T1/prv' and level='station'
        and prov='68' and district='010'""").fetchone()[0])
