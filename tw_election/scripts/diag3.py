# -*- coding: utf-8 -*-
import csv
import io
from pathlib import Path

ARCH = Path("raw/cec_bulk/votedata/votedata/votedata/voteData")


def rows(p):
    raw = p.read_bytes()
    for enc in ("utf-8-sig", "cp950"):
        try:
            t = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    return [[c.strip().lstrip("'") for c in r] for r in csv.reader(io.StringIO(t)) if r]


for rel in ["1998縣市議員/區域", "2002縣市議員/區域", "2022-111年地方公職人員選舉/T1/prv"]:
    d = ARCH / rel
    print("==", rel, "files:", [p.name for p in d.glob("*.csv")][:6])
    base = rows(d / "elbase.csv")
    tg = [r for r in base if len(r) >= 6 and r[5] in ("桃園市", "桃園區") and r[4] == "0000"]
    print("  base hits:", tg[:3])
    if tg:
        t = tg[0]
        tks = rows(d / "elctks.csv")
        hit = [r for r in tks if r[:6] == [t[0], t[1], t[2], t[3], "0000", "0"]]
        print("  tks exact:", hit[:2])
        near = [r for r in tks if r[0] == t[0] and r[1] == t[1] and r[3] == t[3] and r[4] == "0000"][:3]
        print("  tks near:", near)
        pr = [r for r in rows(d / "elprof.csv") if r[0] == t[0] and r[1] == t[1] and r[3] == t[3] and r[4] == "0000"][:2]
        print("  prof near:", pr)
