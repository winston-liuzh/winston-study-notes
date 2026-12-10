# -*- coding: utf-8 -*-
"""探测台北市议员各届数据：代码结构、选区、里级行数"""
import csv
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOTE = ROOT / "raw" / "cec_bulk" / "votedata" / "votedata" / "votedata" / "voteData"

DIRS = [
    "1994直轄市議員",
    "1998直轄市議員",
    "2002直轄市議員(區域)",
    "2006直轄市議員(區域)",
    "20101127-五都市長議員及里長",
    "2014-103年地方公職人員選舉/直轄市區域議員",
    "2018-107年地方公職人員選舉/直轄市區域議員",
    "2022-111年地方公職人員選舉/T1/prv",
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


for rel in DIRS:
    d = VOTE / rel
    if not (d / "elbase.csv").exists():
        print("==", rel, "-> NO elbase")
        continue
    base = load(d / "elbase.csv")
    # 台北市 city-level rows: dept='000' or '0000', li='0000', name 含台北
    city_rows = [r for r in base if len(r) >= 6 and r[5].startswith("台北") and r[4] == "0000"]
    print("==", rel, "| base cols:", sorted({len(r) for r in base}), "| city rows:", [r[:6] for r in city_rows[:2]])
    if not city_rows:
        continue
    prov, city = city_rows[0][0], city_rows[0][1]
    tp = [r for r in base if r[0] == prov and r[1] == city]
    areas = sorted({(r[2], r[3]) for r in tp if r[4] == "0000"})
    # area-level names: dept='000'
    area_names = {r[2]: r[5] for r in tp if r[4] == "0000" and r[3] == "000"}
    dept_names = {r[3]: r[5] for r in tp if r[4] == "0000" and r[3] not in ("000", "0000")}
    n_li = sum(1 for r in tp if r[4] != "0000")
    print("   areas(area,dept):", areas[:12], "...")
    print("   area_names:", dict(list(area_names.items())[:10]))
    print("   dept_names:", dict(list(dept_names.items())[:12]))
    print("   li rows in base:", n_li)
    # elctks 里级行数（台北 city + tbox=0 + li!=0000）
    tks = load(d / "elctks.csv")
    li_rows = [r for r in tks if len(r) >= 8 and r[0] == prov and r[1] == city
               and r[4] != "0000" and r[5] in ("0", "0000", "")]
    print("   elctks li-level rows:", len(li_rows), "| elctks cols:", sorted({len(r) for r in tks}))
