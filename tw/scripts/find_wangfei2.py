# -*- coding: utf-8 -*-
import sqlite3

c = sqlite3.connect("db/tw_election.db")
print("== 2026 名字含王 ==")
for r in c.execute("""select race_id,name,party_name from dim_candidate
                      where race_id like '2026/%' and name like '%王%' order by race_id"""):
    print(r)
print("\n== 2026 T1/T1 全部候选人 keys ==")
for r in c.execute("""select cand_area_key, count(*) from dim_candidate
                      where race_id='2026/T1/T1' group by cand_area_key order by 1"""):
    print(r)
print("\n== 2026 T1/T1 候选人名单（前40）==")
for r in c.execute("""select k.cand_area_key,k.seq,k.name,k.party_name
                      from dim_candidate k where k.race_id='2026/T1/T1'
                      order by k.cand_area_key,k.seq limit 40"""):
    print(r)
