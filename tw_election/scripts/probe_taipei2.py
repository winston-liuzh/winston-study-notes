# -*- coding: utf-8 -*-
"""二次探测：臺北市代码、选区结构、里级行数"""
import csv
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOTE = ROOT / "raw" / "cec_bulk" / "votedata" / "votedata" / "votedata" / "voteData"

DIRS = [
    ("1994", "1994直轄市議員/區域"),
    ("1998", "1998直轄市議員/區域"),
    ("2002", "2002直轄市議員(區域)"),
    ("2006", "2006直轄市議員(區域)"),
    ("2010", "20101127-五都市長議員及里長/區域議員"),
    ("2014", "2014-103年地方公職人員選舉/直轄市區域議員"),
    ("2018", "2018-107年地方公職人員選舉/直轄市區域議員"),
    ("2022", "2022-111年地方公職人員選舉/T1/prv"),
]


def load(p):
    raw = p.read_bytes()
    for enc in ("utf-8-sig", "cp950"):
        try:
            t = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    return [[c.strip().lstrip("'") for c in r] for r in csv.reader(io.StringIO(t)) if r]


for year, rel in DIRS:
    d = VOTE / rel
    if not (d / "elbase.csv").exists():
        print("==", year, rel, "-> NO elbase:", [p.name for p in d.iterdir()][:10])
        continue
    base = load(d / "elbase.csv")
    city_rows = [r for r in base if len(r) >= 6 and r[5].replace("臺", "台").startswith("台北")
                 and r[4] == "0000"]
    print("==", year, "| city rows:", [r[:6] for r in city_rows[:3]])
    if not city_rows:
        print("   all top names:", sorted({r[5] for r in base if r[4] == "0000" and r[3] in ("000", "0000")})[:15])
        continue
    prov, city = city_rows[0][0], city_rows[0][1]
    tp = [r for r in base if r[0] == prov and r[1] == city]
    area_names = {r[2]: r[5] for r in tp if r[4] == "0000" and r[3] == "000"}
    dept_names = {r[3]: r[5] for r in tp if r[4] == "0000" and r[3] not in ("000", "0000")}
    area_of_dept = {r[3]: r[2] for r in tp if r[4] == "0000" and r[3] not in ("000", "0000")}
    n_li = sum(1 for r in tp if r[4] != "0000")
    print("   area_names:", area_names)
    print("   dept_names:", dept_names)
    print("   dept->area:", area_of_dept)
    print("   li rows in base:", n_li)
    tks = load(d / "elctks.csv")
    li_rows = [r for r in tks if len(r) >= 8 and r[0] == prov and r[1] == city
               and r[4] != "0000" and r[5] in ("0", "0000", "")]
    print("   elctks li rows:", len(li_rows), "| cols:", sorted({len(r) for r in tks}))
