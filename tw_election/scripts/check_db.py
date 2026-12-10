# -*- coding: utf-8 -*-
import os
import sqlite3

p = "db/tw_election.db"
print("GB", round(os.path.getsize(p) / 1e9, 2))
c = sqlite3.connect(p)
for t in ["dim_election", "dim_race", "dim_candidate", "fact_votes", "fact_profile", "audit_files", "data_conflicts"]:
    print(t, c.execute(f"select count(*) from {t}").fetchone()[0])
print("2026 races", c.execute("select count(*) from dim_race where year=2026").fetchone()[0])
for r in c.execute("select race_id,office,scope,office_name from dim_race where year=2026 order by race_id"):
    print(" ", r)
print("2026 votes", c.execute("select count(*) from fact_votes where race_id like '2026/%'").fetchone()[0])
print("sample:", c.execute("select seq,votes,elected from fact_votes where race_id='2026/C1/00' and level='county' and prv_code='63' order by votes desc").fetchall() if False else "-")
