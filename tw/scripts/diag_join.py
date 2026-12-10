# -*- coding: utf-8 -*-
import sqlite3

c = sqlite3.connect("db/tw_election.db")
for rid in ["2026/T1/T1", "voteData/20091205-縣市長縣市議員及鄉鎮長::區域議員"]:
    print("==", rid)
    n = c.execute("""select count(*),sum(votes) from fact_votes where race_id=? and level='district'
                     and ((prov='68' and county='000' and district='010') or (prov='03' and county='003' and district='001'))""", (rid,)).fetchone()
    print("  votes rows:", n)
    j = c.execute("""select count(*) from fact_votes v join dim_candidate k
                     on k.race_id=v.race_id and k.cand_area_key=v.cand_area_key and k.seq=v.seq
                     where v.race_id=? and v.level='district'
                     and ((v.prov='68' and v.county='000' and v.district='010') or (v.prov='03' and v.county='003' and v.district='001'))""", (rid,)).fetchone()
    print("  joined rows:", j)
    for r in c.execute("select distinct cand_area_key from dim_candidate where race_id=? limit 5", (rid,)):
        print("   cand key:", r[0])
    for r in c.execute("""select distinct cand_area_key from fact_votes where race_id=? and level='district'
                          and ((prov='68' and county='000' and district='010') or (prov='03' and county='003' and district='001')) limit 5""", (rid,)):
        print("   vote key:", r[0])
