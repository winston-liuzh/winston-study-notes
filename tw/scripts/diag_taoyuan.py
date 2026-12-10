# -*- coding: utf-8 -*-
"""诊断：2026 与 2009 桃园区行代码"""
import sqlite3

c = sqlite3.connect("db/tw_election.db")
for rid in ["2026/T1/T1", "voteData/20091205-縣市長縣市議員及鄉鎮長::區域議員"]:
    print("==", rid)
    for r in c.execute("""select v.prov,v.county,v.sel,v.district,count(*),sum(v.votes)
                          from fact_votes v where v.race_id=? and v.level='district'
                          group by v.prov,v.county,v.sel,v.district order by 5 desc limit 8""", (rid,)):
        print("  ", r)
    print("  -- 含桃園名称的行")
    for r in c.execute("""select distinct v.prov,v.county,v.sel,v.district,a.name
                          from fact_votes v join dim_area a
                            on a.prov=v.prov and a.county=v.county and a.district=v.district and a.level='district'
                          where v.race_id=? and v.level='district' and a.name like '桃園%'""", (rid,)):
        print("  ", r)
