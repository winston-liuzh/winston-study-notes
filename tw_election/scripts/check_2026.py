# -*- coding: utf-8 -*-
"""2026 数据抽样核对"""
import sqlite3

c = sqlite3.connect("db/tw_election.db")
print("== 2026 各场次投票行数 ==")
for r in c.execute("""select race_id, count(*), sum(votes) from fact_votes
                      where race_id like '2026/%' group by race_id order by race_id"""):
    print(f"{r[0]:<14} rows={r[1]:>6} votes={r[2]}")

print("\n== 2026 直接市长 台北市 ==")
for r in c.execute("""select k.name, k.party_name, v.votes, v.vote_rate, v.elected
                      from fact_votes v join dim_candidate k
                        on k.race_id=v.race_id and k.cand_area_key=v.cand_area_key and k.seq=v.seq
                      where v.race_id='2026/C1/00' and v.level='county' and v.prov='63'
                      order by v.votes desc"""):
    print(f"  {r[0]:<6} {r[1]:<12} {r[2]:>7} {r[3]} {r[4]}")

print("\n== 2026 直轄市長 全县市投票率 ==")
for r in c.execute("""select prov, electors, total, r_turnout from fact_profile
                      where race_id='2026/C1/00' and level='county' order by prov"""):
    print("  ", r)

print("\n== 2026 县市长 22 县市当选人 ==")
for r in c.execute("""select v.prov, v.county, k.name, k.party_name, v.votes, v.vote_rate
                      from fact_votes v join dim_candidate k
                        on k.race_id=v.race_id and k.cand_area_key=v.cand_area_key and k.seq=v.seq
                      where v.race_id='2026/C2/00' and v.level='county' and v.elected in ('*','!')
                      order by v.county"""):
    print("  ", r)
