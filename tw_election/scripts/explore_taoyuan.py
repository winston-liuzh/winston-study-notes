# -*- coding: utf-8 -*-
"""探查桃园区议员选举数据结构"""
import sqlite3

c = sqlite3.connect("db/tw_election.db")

print("== 行政区（名称含桃園）==")
for r in c.execute("select area_key,level,prov,county,district,village,name,first_year,last_year from dim_area where name like '%桃園%' and level in ('county','district') order by level,name"):
    print(r)

print("\n== 议员类场次 ==")
for r in c.execute("select race_id,election_name,year,office,office_name,scope from dim_race where office in ('COUNTY_COUNCIL','COUNCIL_MUNI') order by year"):
    print(r)

print("\n== 含桃园区(district级)票数的场次 ==")
q = """select v.race_id, count(*), sum(v.votes)
       from fact_votes v join dim_area a
         on a.prov=v.prov and a.county=v.county and a.district=v.district and a.level='district'
       where v.level='district' and a.name like '%桃園%'
       group by v.race_id order by v.race_id"""
for r in c.execute(q):
    print(r)
