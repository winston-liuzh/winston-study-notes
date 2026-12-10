# -*- coding: utf-8 -*-
"""多区域候选人地盘指数：台北市议员(1994-2022, 6选区) + 桃园区议员(2002-2022)
输出 output/spectrum_all.json"""
import csv
import io
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARCH = ROOT / "raw" / "cec_bulk" / "votedata" / "votedata" / "votedata" / "voteData"
OUT = ROOT / "output" / "spectrum_all.json"


def rows(p):
    raw = p.read_bytes()
    for enc in ("utf-8-sig", "cp950"):
        try:
            t = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    return [[c.strip().lstrip("'") for c in r] for r in csv.reader(io.StringIO(t)) if r]


def analyze_region(d, year, prov, city, area, area_label):
    base, cand, tks = rows(d / "elbase.csv"), rows(d / "elcand.csv"), rows(d / "elctks.csv")
    part = {r[0]: r[1] for r in rows(d / "elpaty.csv")}

    # 里名与所属区名
    dept_name = {r[3]: r[5] for r in base
                 if len(r) >= 6 and r[0] == prov and r[1] == city and r[4] == "0000"
                 and r[3] not in ("000", "0000")}
    vname = {(r[3], r[4]): r[5] for r in base
             if len(r) >= 6 and r[0] == prov and r[1] == city and r[4] != "0000"}

    # 1994-2006旧格式: 第15列*含脏标/漏标(1994台北劉美華172票误标、林慶隆漏标)，
    # 改用 elprof 应选名额 + 得票前 N 重建当选（已验证与*标记零差异，除上述2例）
    seats = None
    if year <= 2006:
        for r in rows(d / "elprof.csv"):
            if r[0] == prov and r[1] == city and r[2] == area and r[3] == "000" \
                    and len(r) > 12 and r[12].isdigit():
                seats = int(r[12])
                break

    cands, elected = {}, set()
    for r in cand:
        if len(r) >= 8 and r[0] == prov and r[1] == city and r[2] == area:
            cands[r[5]] = {"name": r[6], "party": part.get(r[7], r[7])}
            if len(r) > 14 and r[14] in ("*", "!"):
                elected.add(r[5])

    village = {}
    for r in tks:
        if len(r) >= 10 and r[0] == prov and r[1] == city and r[2] == area \
                and r[4] != "0000" and r[5] in ("0", "0000", ""):
            village.setdefault((r[3], r[4]), {})[r[6]] = int(r[7] or 0)

    total_i = {k: sum(x.values()) for k, x in village.items()}
    V = sum(total_i.values())
    N = len(village)
    if not V or not cands:
        return None

    seq_votes = {s: sum(x.get(s, 0) for x in village.values()) for s in cands}
    if seats:
        elected = {s for s, v in sorted(seq_votes.items(), key=lambda kv: -kv[1])[:seats] if v > 0}
    out = []
    for seq, meta in cands.items():
        v_j = seq_votes[seq]
        if v_j == 0:
            continue
        hhi = sum((x.get(seq, 0) / v_j) ** 2 for x in village.values())
        e_hhi = sum((s / V) ** 2 for s in total_i.values())
        hn = (hhi - e_hhi) / (1 - e_hhi) if e_hhi < 1 else 0
        chi2 = sum((x.get(seq, 0) - total_i[k] * v_j / V) ** 2 / (total_i[k] * v_j / V)
                   for k, x in village.items() if total_i[k] > 0)
        top = sorted(((x.get(seq, 0), k) for k, x in village.items()), reverse=True)[:5]
        covered = sum(1 for x in village.values() if x.get(seq, 0) > 0)
        bk = top[0][1]
        out.append({
            "name": meta["name"], "party": meta["party"], "votes": v_j,
            "elected": seq in elected,
            "coverage": round(covered / N * 100, 1),
            "small": v_j < 1000 or covered < N / 2,
            "share": round(v_j / V * 100, 2),
            "hhi": round(hhi, 5), "hhi_norm": round(hn, 4),
            "phi": round(chi2 / (N - 1), 2),
            "top5_share": round(sum(a for a, _ in top) / v_j * 100, 1),
            "zero_villages": sum(1 for x in village.values() if x.get(seq, 0) == 0),
            "best_village": vname.get(bk, bk[1]) + "（" + dept_name.get(bk[0], bk[0]) + "）",
            "best_votes": top[0][0],
            "best_share": round(top[0][0] / total_i[bk] * 100, 1),
        })
    out.sort(key=lambda x: -x["phi"])
    n_elected = sum(1 for c in out if c["elected"])
    return {"year": year, "area": area_label, "n_villages": N, "total_votes": V,
            "n_cands": len(out), "n_elected": n_elected, "candidates": out}


def find_city_code(d):
    """返回 (prov, city) 及 dept->area 映射、选区名"""
    base = rows(d / "elbase.csv")
    for r in base:
        if len(r) >= 6 and r[5].replace("臺", "台").startswith("台北") and r[4] == "0000" \
                and r[3] == "000":
            prov, city = r[0], r[1]
            break
    else:
        return None
    tp = [r for r in base if r[0] == prov and r[1] == city]
    dept_area = {r[3]: r[2] for r in tp if r[4] == "0000" and r[3] not in ("000", "0000")}
    return prov, city, dept_area


def main():
    areas = {}

    # ── 台北市议员：8 届 × 6 区域选区 ──
    TP_DIRS = [
        (1994, "1994直轄市議員/區域"),
        (1998, "1998直轄市議員/區域"),
        (2002, "2002直轄市議員(區域)"),
        (2006, "2006直轄市議員(區域)"),
        (2010, "20101127-五都市長議員及里長/區域議員"),
        (2014, "2014-103年地方公職人員選舉/直轄市區域議員"),
        (2018, "2018-107年地方公職人員選舉/直轄市區域議員"),
        (2022, "2022-111年地方公職人員選舉/T1/prv"),
    ]
    tp_consts = {}  # 选区名 -> {year: record}
    for year, rel in TP_DIRS:
        d = ARCH / rel
        found = find_city_code(d)
        if not found:
            print(year, "NO TP city row")
            continue
        prov, city, dept_area = found
        for area in sorted({a for a in dept_area.values() if a != "00"}):
            depts = sorted({dept_area[k] for k in dept_area if dept_area[k] == area})
            # 区名：重新从 elbase 取
            base = rows(d / "elbase.csv")
            names = [r[5] for r in base if r[0] == prov and r[1] == city and r[4] == "0000"
                     and r[3] not in ("000", "0000") and r[2] == area]
            label = f"第{int(area):02d}選區（{'、'.join(sorted(names))}）"
            rec = analyze_region(d, year, prov, city, area, label)
            if rec:
                tp_consts.setdefault(label, {})[year] = rec
            else:
                print(year, area, "EMPTY")
    areas["台北市"] = {"constituencies": {k: {"years": sorted(v.values(), key=lambda x: x["year"])}
                                            for k, v in tp_consts.items()}}

    # ── 桃园区议员：6 届（沿用原口径）──
    TY_RACES = [
        (2002, "2002縣市議員/區域"),
        (2005, "2005縣市議員/區域"),
        (2009, "20091205-縣市長縣市議員及鄉鎮長/區域議員"),
        (2014, "2014-103年地方公職人員選舉/直轄市區域議員"),
        (2018, "2018-107年地方公職人員選舉/直轄市區域議員"),
        (2022, "2022-111年地方公職人員選舉/T1/prv"),
    ]
    ty_years = []
    for year, rel in TY_RACES:
        d = ARCH / rel
        base = rows(d / "elbase.csv")
        tgt = [r for r in base if len(r) >= 6 and r[5] in ("桃園區", "桃園市")
               and r[4] == "0000" and r[3] != "000"]
        if not tgt:
            print(year, "NO TY")
            continue
        prov, city, area, dept = tgt[0][0], tgt[0][1], tgt[0][2], tgt[0][3]
        rec = analyze_region(d, year, prov, city, area, "桃園區議員")
        if rec:
            rec["area"] = ("桃園市" if year < 2014 else "桃園區")
            ty_years.append(rec)
    areas["桃園區"] = {"constituencies": {"全區": {"years": sorted(ty_years, key=lambda x: x["year"])}}}

    # ── 全域坐标域 ──
    all_c = [c for a in areas.values() for k in a["constituencies"]
             for y in a["constituencies"][k]["years"] for c in y["candidates"]]
    domain = {"phi_min": 1, "phi_max": math.ceil(max(c["phi"] for c in all_c)),
              "share_max": math.ceil(max(c["share"] for c in all_c))}
    data = {"areas": areas, "domain": domain}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    for cname, const in areas["台北市"]["constituencies"].items():
        summary = [(y["year"], y["n_cands"], y["n_elected"], y["n_villages"]) for y in const["years"]]
        print(cname, summary)
    print("桃園區全區:", [(y["year"], y["n_cands"], y["n_elected"]) for y in ty_years])
    print("domain:", domain)
    print("->", OUT)


if __name__ == "__main__":
    main()
