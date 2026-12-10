# -*- coding: utf-8 -*-
import sqlite3

c = sqlite3.connect("db/tw_election.db")
print("== 名字含 妃 ==")
for r in c.execute("""select race_id, name, party_name, seq, elected from dim_candidate
                      where name like '%妃%' order by race_id"""):
    print(r)
print("\n== 2026 桃园区 T1/T1 候选人 ==")
for r in c.execute("""select k.seq,k.name,k.party_name,v.votes,v.elected
                      from dim_candidate k left join fact_votes v
                        on v.race_id=k.race_id and v.cand_area_key=k.cand_area_key and v.seq=k.seq and v.level='district'
                      where k.race_id='2026/T1/T1' and k.cand_area_key like '68|000|01%'
                      order by v.votes desc"""):
    print(r)
