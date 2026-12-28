# -*- coding: utf-8 -*-
"""五维度深度选举分析：台北市议员(1994-2022, 6选区) + 桃园区议员(2002-2022)
输出 output/deep_research.json，供 make_deep_html.py 生成交互式研究网页。
"""
import csv
import io
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARCH = ROOT / "raw" / "cec_bulk" / "votedata" / "votedata" / "votedata" / "voteData"
OUT = ROOT / "output" / "deep_research.json"


def read_csv_rows(p: Path):
    raw = p.read_bytes()
    for enc in ("utf-8-sig", "cp950"):
        try:
            t = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    return [[c.strip().lstrip("'") for c in r] for r in csv.reader(io.StringIO(t)) if r]


def norm_party(p: str) -> str:
    if p in ("無", "無黨籍及未經政黨推薦", ""):
        return "無黨籍"
    return p


def pearson(xs, ys):
    n = len(xs)
    if n < 3:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx == 0 or dy == 0:
        return None
    return num / (dx * dy)


def char_diff(a: str, b: str) -> int:
    if len(a) != len(b):
        return 99
    return sum(1 for x, y in zip(a, b) if x != y)


def median(arr):
    if not arr:
        return None
    s = sorted(arr)
    n = len(s)
    return s[n // 2] if n % 2 == 1 else (s[n // 2 - 1] + s[n // 2]) / 2


def load_councilor_region(d: Path, year: int, prov: str, city: str, area: str, const_label: str):
    base = read_csv_rows(d / "elbase.csv")
    cand = read_csv_rows(d / "elcand.csv")
    tks = read_csv_rows(d / "elctks.csv")
    part = {r[0]: norm_party(r[1]) for r in read_csv_rows(d / "elpaty.csv")}

    dept_name = {
        r[3]: r[5] for r in base
        if len(r) >= 6 and r[0] == prov and r[1] == city and r[4] == "0000" and r[3] not in ("000", "0000")
    }
    vname = {
        (r[3], r[4]): r[5] for r in base
        if len(r) >= 6 and r[0] == prov and r[1] == city and r[4] != "0000"
    }

    seats = None
    if year <= 2006:
        for r in read_csv_rows(d / "elprof.csv"):
            if r[0] == prov and r[1] == city and r[2] == area and r[3] == "000" and len(r) > 12 and r[12].isdigit():
                seats = int(r[12])
                break

    cands, elected = {}, set()
    for r in cand:
        if len(r) >= 8 and r[0] == prov and r[1] == city and r[2] == area:
            cands[r[5]] = {
                "seq": r[5],
                "name": r[6],
                "party": part.get(r[7], norm_party(r[7])),
            }
            if len(r) > 14 and r[14] in ("*", "!"):
                elected.add(r[5])

    village = {}
    for r in tks:
        if len(r) >= 10 and r[0] == prov and r[1] == city and r[2] == area and r[4] != "0000" and r[5] in ("0", "0000", ""):
            village.setdefault((r[3], r[4]), {})[r[6]] = int(r[7] or 0)

    total_i = {k: sum(x.values()) for k, x in village.items()}
    V = sum(total_i.values())
    N = len(village)
    if not V or not cands:
        return None

    seq_votes = {s: sum(x.get(s, 0) for x in village.values()) for s in cands}
    if seats:
        elected = {s for s, v in sorted(seq_votes.items(), key=lambda kv: -kv[1])[:seats] if v > 0}
    else:
        seats = len(elected)

    v_label = {k: (dept_name.get(k[0], k[0]), vname.get(k, k[1])) for k in village}
    return {
        "year": year,
        "prov": prov,
        "city": city,
        "area": area,
        "const_label": const_label,
        "seats": seats,
        "cands": cands,
        "elected": elected,
        "village": village,
        "total_i": total_i,
        "V": V,
        "N": N,
        "seq_votes": seq_votes,
        "dept_name": dept_name,
        "vname": vname,
        "v_label": v_label,
    }


def load_mayor_villages(d: Path, target_city_kw: str, dept_filter_names=None):
    base = read_csv_rows(d / "elbase.csv")
    cand = read_csv_rows(d / "elcand.csv")
    tks = read_csv_rows(d / "elctks.csv")
    part = {r[0]: norm_party(r[1]) for r in read_csv_rows(d / "elpaty.csv")}

    prov = city = None
    for r in base:
        if len(r) >= 6 and r[5].replace("臺", "台").startswith(target_city_kw) and r[4] == "0000" and r[3] == "000":
            prov, city = r[0], r[1]
            break
    if prov is None:
        return None, None

    dept_name = {
        r[3]: r[5] for r in base
        if len(r) >= 6 and r[0] == prov and r[1] == city and r[4] == "0000" and r[3] not in ("000", "0000")
    }
    vname = {
        (r[3], r[4]): r[5] for r in base
        if len(r) >= 6 and r[0] == prov and r[1] == city and r[4] != "0000"
    }

    cand_info = {}
    for r in cand:
        if len(r) >= 8 and r[0] == prov and r[1] == city:
            cand_info[r[5]] = (r[6], part.get(r[7], norm_party(r[7])))

    res = {}
    for r in tks:
        if len(r) >= 10 and r[0] == prov and r[1] == city and r[4] != "0000" and r[5] in ("0", "0000", ""):
            dn = dept_name.get(r[3], r[3])
            if dept_filter_names and dn not in dept_filter_names:
                continue
            vn = vname.get((r[3], r[4]), r[4])
            key = (dn, vn)
            cname, p = cand_info.get(r[6], ("?", "未知"))
            v = int(r[7] or 0)
            rec = res.setdefault(key, {"_total": 0, "_parties": {}})
            rec["_total"] += v
            rec["_parties"][p] = rec["_parties"].get(p, 0) + v
    return res, cand_info


def find_city_code(d: Path, kw: str):
    base = read_csv_rows(d / "elbase.csv")
    for r in base:
        if len(r) >= 6 and r[5].replace("臺", "台").startswith(kw) and r[4] == "0000" and r[3] == "000":
            prov, city = r[0], r[1]
            break
    else:
        return None
    tp = [r for r in base if r[0] == prov and r[1] == city]
    dept_area = {r[3]: r[2] for r in tp if r[4] == "0000" and r[3] not in ("000", "0000")}
    dept_names = {r[3]: r[5] for r in tp if r[4] == "0000" and r[3] not in ("000", "0000")}
    return prov, city, dept_area, dept_names


def load_all():
    TP_DIRS = [
        (1994, "1994直轄市議員/區域", "1994直轄市長"),
        (1998, "1998直轄市議員/區域", "1998直轄市長"),
        (2002, "2002直轄市議員(區域)", "2002直轄市長"),
        (2006, "2006直轄市議員(區域)", "2006直轄市長"),
        (2010, "20101127-五都市長議員及里長/區域議員", "20101127-五都市長議員及里長/市長"),
        (2014, "2014-103年地方公職人員選舉/直轄市區域議員", "2014-103年地方公職人員選舉/直轄市市長"),
        (2018, "2018-107年地方公職人員選舉/直轄市區域議員", "2018-107年地方公職人員選舉/直轄市市長"),
        (2022, "2022-111年地方公職人員選舉/T1/prv", "2022-111年地方公職人員選舉/C1/prv"),
    ]
    TY_DIRS = [
        (2002, "2002縣市議員/區域", None),
        (2005, "2005縣市議員/區域", "2005縣市長"),
        (2009, "20091205-縣市長縣市議員及鄉鎮長/區域議員", "20091205-縣市長縣市議員及鄉鎮長/縣市長"),
        (2014, "2014-103年地方公職人員選舉/直轄市區域議員", "2014-103年地方公職人員選舉/直轄市市長"),
        (2018, "2018-107年地方公職人員選舉/直轄市區域議員", "2018-107年地方公職人員選舉/直轄市市長"),
        (2022, "2022-111年地方公職人員選舉/T1/prv", "2022-111年地方公職人員選舉/C1/prv"),
    ]

    datasets = []
    for year, crel, mrel in TP_DIRS:
        cd = ARCH / crel
        md = ARCH / mrel
        prov, city, dept_area, dept_names = find_city_code(cd, "台北")
        mayor_v, _ = load_mayor_villages(md, "台北")
        for area in sorted({a for a in dept_area.values() if a != "00"}):
            names = sorted(dept_names[k] for k, a in dept_area.items() if a == area)
            label = f"第{int(area):02d}選區（{'、'.join(names)}）"
            rec = load_councilor_region(cd, year, prov, city, area, label)
            if rec:
                datasets.append(("台北市", label, year, rec, mayor_v))

    for year, crel, mrel in TY_DIRS:
        cd = ARCH / crel
        base = read_csv_rows(cd / "elbase.csv")
        tgt = [r for r in base if len(r) >= 6 and r[5] in ("桃園區", "桃園市") and r[4] == "0000" and r[3] != "000"]
        if not tgt:
            continue
        prov, city, area = tgt[0][0], tgt[0][1], tgt[0][2]
        rec = load_councilor_region(cd, year, prov, city, area, "全區")
        mayor_v = None
        if mrel:
            mayor_v, _ = load_mayor_villages(ARCH / mrel, "桃園", {"桃園區", "桃園市"})
        if rec:
            datasets.append(("桃園區", "全區", year, rec, mayor_v))
    return datasets


def main():
    datasets = load_all()

    # Structure mirroring spectrum_all + enriched metrics
    areas_out = {"台北市": {"constituencies": {}}, "桃園區": {"constituencies": {}}}
    # Keep temporary village vectors for Dim 2 & Dim 3
    all_races = []

    for grp, label, year, rec, mayor_v in datasets:
        village = rec["village"]
        total_i = rec["total_i"]
        V = rec["V"]
        N = rec["N"]
        cands = rec["cands"]
        elected = rec["elected"]
        seq_votes = rec["seq_votes"]
        v_label = rec["v_label"]
        dept_name = rec["dept_name"]
        vname = rec["vname"]

        party_seqs = defaultdict(list)
        for s, meta in cands.items():
            if seq_votes[s] > 0:
                party_seqs[meta["party"]].append(s)

        party_v, party_tot, party_phi = {}, {}, {}
        for p, seqs in party_seqs.items():
            pv = {k: sum(village[k].get(s, 0) for s in seqs) for k in village}
            pt = sum(pv.values())
            party_v[p] = pv
            party_tot[p] = pt
            if pt > 0 and pt < V:
                pp = pt / V
                chi2_p = sum((pv[k] - total_i[k] * pp) ** 2 / (total_i[k] * pp * (1 - pp)) for k in village if total_i[k] > 0)
                party_phi[p] = round(chi2_p / (N - 1), 2)
            else:
                party_phi[p] = None

        depts = sorted({k[0] for k in village})
        dept_tot = {dp: sum(total_i[k] for k in village if k[0] == dp) for dp in depts}
        dept_base_pct = {dept_name.get(dp, dp): round(dept_tot[dp] / V * 100, 1) for dp in depts}

        mayor_party_shares = defaultdict(dict)
        if mayor_v:
            for k, vl in v_label.items():
                mv = mayor_v.get(vl)
                if not mv and grp == "桃園區":
                    for mk, mval in mayor_v.items():
                        if mk[1] == vl[1]:
                            mv = mval
                            break
                if mv and mv["_total"] > 0:
                    for p, pv in mv["_parties"].items():
                        mayor_party_shares[p][k] = pv / mv["_total"]
                    mayor_party_shares["_matched"][k] = (mv["_total"], mv["_parties"])

        cand_list = []
        v_vecs = {}
        for s, meta in cands.items():
            v_j = seq_votes[s]
            if v_j == 0:
                continue
            p_j = v_j / V
            covered = sum(1 for k in village if village[k].get(s, 0) > 0)
            small = (v_j < 1000) or (covered < N / 2)
            chi2_raw = sum((village[k].get(s, 0) - total_i[k] * p_j) ** 2 / (total_i[k] * p_j) for k in village if total_i[k] > 0)
            phi_raw = chi2_raw / (N - 1)
            phi_corr = phi_raw / (1 - p_j) if p_j < 1 else phi_raw

            p_name = meta["party"]
            n_party_non_small = sum(
                1 for os in party_seqs[p_name]
                if seq_votes[os] >= 1000 and sum(1 for k in village if village[k].get(os, 0) > 0) >= N / 2
            )
            phi_within = None
            if p_name != "無黨籍" and n_party_non_small >= 2 and party_tot[p_name] > v_j:
                mp = party_v[p_name]
                Mp = party_tot[p_name]
                q_j = v_j / Mp
                pos_keys = [k for k in village if mp[k] > 0]
                if len(pos_keys) > 2 and 0 < q_j < 1:
                    chi2_w = sum((village[k].get(s, 0) - mp[k] * q_j) ** 2 / (mp[k] * q_j * (1 - q_j)) for k in pos_keys)
                    phi_within = round(chi2_w / (len(pos_keys) - 1), 2)

            between_ratio = None
            dept_shares = {}
            if len(depts) >= 2:
                chi2_between = 0.0
                for dp in depts:
                    vd = sum(village[k].get(s, 0) for k in village if k[0] == dp)
                    ed = dept_tot[dp] * p_j
                    if ed > 0:
                        chi2_between += (vd - ed) ** 2 / ed
                    dept_shares[dept_name.get(dp, dp)] = round(vd / v_j * 100, 1)
                between_ratio = round((chi2_between / chi2_raw) * 100, 1) if chi2_raw > 0 else 0.0

            r_mayor = None
            if mayor_v and p_name in mayor_party_shares and len(mayor_party_shares[p_name]) >= 10:
                common_k = [k for k in village if k in mayor_party_shares[p_name] and total_i[k] > 0]
                if len(common_k) >= 10:
                    xs = [village[k].get(s, 0) / total_i[k] for k in common_k]
                    ys = [mayor_party_shares[p_name][k] for k in common_k]
                    r = pearson(xs, ys)
                    if r is not None:
                        r_mayor = round(r, 3)

            top = sorted(((village[k].get(s, 0), k) for k in village), reverse=True)[:5]
            bk = top[0][1]
            c_obj = {
                "seq": s,
                "name": meta["name"],
                "party": p_name,
                "votes": v_j,
                "share": round(p_j * 100, 2),
                "elected": s in elected,
                "small": small,
                "coverage": round(covered / N * 100, 1),
                "phi_raw": round(phi_raw, 2),
                "phi_corr": round(phi_corr, 2),
                "phi_within": phi_within,
                "party_phi": party_phi.get(p_name),
                "top5_share": round(sum(a for a, _ in top) / v_j * 100, 1),
                "zero_villages": sum(1 for k in village if village[k].get(s, 0) == 0),
                "best_village": vname.get(bk, bk[1]) + "（" + dept_name.get(bk[0], bk[0]) + "）",
                "best_share": round(top[0][0] / total_i[bk] * 100, 1),
                "r_mayor": r_mayor,
                "between_pct": between_ratio,
                "dept_shares": dept_shares,
            }
            cand_list.append(c_obj)
            v_vecs[s] = {v_label[k]: village[k].get(s, 0) / total_i[k] for k in village if total_i[k] > 0}

        cand_list.sort(key=lambda x: -x["phi_corr"])

        # Split stats for Dim 4
        split_stats = {}
        if mayor_v and len(mayor_party_shares.get("_matched", {})) >= 10:
            matched = mayor_party_shares["_matched"]
            m_tot = sum(val[0] for val in matched.values())
            for pn in ("中國國民黨", "民主進步黨"):
                m_sum = sum(val[1].get(pn, 0) for val in matched.values())
                c_sum = party_tot.get(pn, 0)
                if m_tot > 0 and V > 0:
                    xs = [party_v.get(pn, {}).get(k, 0) / total_i[k] for k in matched if total_i[k] > 0]
                    ys = [matched[k][1].get(pn, 0) / matched[k][0] for k in matched if total_i[k] > 0]
                    r_agg = pearson(xs, ys)
                    split_stats[pn] = {
                        "mayor_share": round(m_sum / m_tot * 100, 2),
                        "council_share": round(c_sum / V * 100, 2),
                        "gap": round(m_sum / m_tot * 100 - c_sum / V * 100, 2),
                        "r_agg": round(r_agg, 3) if r_agg is not None else None,
                    }

        year_rec = {
            "year": year,
            "n_villages": N,
            "total_votes": V,
            "n_cands": len(cand_list),
            "n_elected": sum(1 for c in cand_list if c["elected"]),
            "dept_base_pct": dept_base_pct,
            "party_phi": {k: v for k, v in party_phi.items() if k in ("中國國民黨", "民主進步黨", "新黨", "親民黨", "台灣民眾黨")},
            "split_stats": split_stats,
            "candidates": cand_list,
        }
        areas_out[grp]["constituencies"].setdefault(label, {"years": []})["years"].append(year_rec)
        all_races.append((grp, label, year, year_rec, v_vecs))

    for grp in areas_out:
        for lbl in areas_out[grp]["constituencies"]:
            areas_out[grp]["constituencies"][lbl]["years"].sort(key=lambda x: x["year"])

    # ── DIM 1: Macro Trend (Taipei & Taoyuan) + Top Party-Illusion Cases ──
    macro_trends = {}
    for grp in ("台北市", "桃園區"):
        by_y = defaultdict(list)
        pphi_y = defaultdict(list)
        for g, lbl, y, rec, _ in all_races:
            if g != grp:
                continue
            for c in rec["candidates"]:
                if not c["small"]:
                    by_y[y].append(c)
            for pn in ("中國國民黨", "民主進步黨"):
                if rec["party_phi"].get(pn) is not None:
                    pphi_y[(y, pn)].append(rec["party_phi"][pn])
        macro_trends[grp] = []
        for y in sorted(by_y):
            cs = by_y[y]
            mc = median([c["phi_corr"] for c in cs])
            mw = median([c["phi_within"] for c in cs if c["phi_within"] is not None])
            kp = median(pphi_y[(y, "中國國民黨")])
            dp = median(pphi_y[(y, "民主進步黨")])
            macro_trends[grp].append({
                "year": y,
                "n": len(cs),
                "med_corr": round(mc, 1) if mc is not None else None,
                "med_within": round(mw, 1) if mw is not None else None,
                "kmt_pphi": round(kp, 1) if kp is not None else None,
                "dpp_pphi": round(dp, 1) if dp is not None else None,
            })

    # ── DIM 2: Lifecycle Trajectories (>=3 runs) & Turf Inheritance (>=0.75) ──
    by_person = defaultdict(list)
    for grp, lbl, y, rec, v_vecs in all_races:
        for c in rec["candidates"]:
            if not c["small"]:
                by_person[(grp, lbl, c["name"])].append((y, c, v_vecs[c["seq"]]))

    trajectories = []
    all_self_rs = []
    for (grp, lbl, name), items in by_person.items():
        if len(items) < 3:
            continue
        items.sort(key=lambda x: x[0])
        r_list = []
        for (_, _, v1), (_, _, v2) in zip(items, items[1:]):
            common = set(v1).intersection(v2)
            if len(common) >= 15:
                r = pearson([v1[k] for k in common], [v2[k] for k in common])
                if r is not None:
                    r_list.append(r)
                    all_self_rs.append(r)
        first_phi = items[0][1]["phi_corr"]
        last_phi = items[-1][1]["phi_corr"]
        ratio = round(last_phi / first_phi, 2) if first_phi > 0 else 1.0
        trend_tag = "扎根化" if ratio > 1.2 else ("全區化/稀釋" if ratio < 0.8 else "穩定")
        trajectories.append({
            "grp": grp,
            "const": lbl,
            "name": name,
            "party": items[-1][1]["party"],
            "n_runs": len(items),
            "years": [x[0] for x in items],
            "ratio": ratio,
            "trend": trend_tag,
            "mean_self_r": round(sum(r_list) / len(r_list), 3) if r_list else None,
            "points": [
                {
                    "year": y,
                    "party": c["party"],
                    "votes": c["votes"],
                    "share": c["share"],
                    "phi_corr": c["phi_corr"],
                    "phi_within": c["phi_within"],
                    "elected": c["elected"],
                }
                for y, c, _ in items
            ],
        })
    trajectories.sort(key=lambda x: (-x["n_runs"], -x["ratio"]))

    # Turf inheritance detection
    by_const_races = defaultdict(list)
    for grp, lbl, y, rec, v_vecs in all_races:
        by_const_races[(grp, lbl)].append((y, rec, v_vecs))

    inheritances = []
    for (grp, lbl), rlist in by_const_races.items():
        rlist.sort(key=lambda x: x[0])
        seen_names = set()
        for i in range(len(rlist) - 1):
            y1, rec1, vec1 = rlist[i]
            y2, rec2, vec2 = rlist[i + 1]
            for c in rec1["candidates"]:
                seen_names.add(c["name"])
            names2 = {c["name"] for c in rec2["candidates"]}
            outgoing = [c for c in rec1["candidates"] if not c["small"] and c["elected"] and c["name"] not in names2 and c["phi_corr"] >= 15]
            newcomers = [c for c in rec2["candidates"] if not c["small"] and c["name"] not in seen_names]
            for oc in outgoing:
                best = None
                ov = vec1[oc["seq"]]
                for nc in newcomers:
                    nv = vec2[nc["seq"]]
                    common = set(ov).intersection(nv)
                    if len(common) >= 15:
                        r = pearson([ov[k] for k in common], [nv[k] for k in common])
                        if r is not None and (best is None or r > best[0]):
                            best = (r, nc)
                if best and best[0] >= 0.75:
                    r, nc = best
                    if char_diff(oc["name"], nc["name"]) == 1:
                        kind = "疑似同人異字"
                    elif oc["name"][0] == nc["name"][0]:
                        kind = "同姓接棒/家族"
                    elif oc["party"] == nc["party"]:
                        kind = "同黨地盤承接"
                    else:
                        kind = "跨黨/無黨承接"
                    inheritances.append({
                        "grp": grp,
                        "const": lbl,
                        "r": round(r, 3),
                        "y1": y1,
                        "y2": y2,
                        "out_name": oc["name"],
                        "out_party": oc["party"],
                        "out_phi": oc["phi_corr"],
                        "out_share": oc["share"],
                        "in_name": nc["name"],
                        "in_party": nc["party"],
                        "in_phi": nc["phi_corr"],
                        "in_share": nc["share"],
                        "in_elected": nc["elected"],
                        "kind": kind,
                    })
    inheritances.sort(key=lambda x: -x["r"])

    # ── DIM 3: Same-Party Coordination & Pairwise Correlation Matrices ──
    party_coord = []
    for grp, lbl, y, rec, v_vecs in all_races:
        for pn in ("中國國民黨", "民主進步黨"):
            pcs = [c for c in rec["candidates"] if c["party"] == pn and not c["small"]]
            if len(pcs) < 3:
                continue
            pcs.sort(key=lambda x: -x["votes"])
            k = len(pcs)
            mat = [[1.0] * k for _ in range(k)]
            pair_rs = []
            for i in range(k):
                for j in range(i + 1, k):
                    v1, v2 = v_vecs[pcs[i]["seq"]], v_vecs[pcs[j]["seq"]]
                    common = set(v1).intersection(v2)
                    r = pearson([v1[x] for x in common], [v2[x] for x in common]) if len(common) >= 15 else None
                    rv = round(r, 3) if r is not None else 0.0
                    mat[i][j] = mat[j][i] = rv
                    if r is not None:
                        pair_rs.append(r)
            vs = [c["votes"] for c in pcs]
            mv = sum(vs) / k
            cv = math.sqrt(sum((v - mv) ** 2 for v in vs) / k) / mv if mv > 0 else 0.0
            pws = [c["phi_within"] for c in pcs if c["phi_within"] is not None]
            party_coord.append({
                "id": f"{grp}|{lbl}|{y}|{pn}",
                "grp": grp,
                "const": lbl,
                "year": y,
                "party": pn,
                "n_cands": k,
                "won": sum(1 for c in pcs if c["elected"]),
                "mean_r": round(sum(pair_rs) / len(pair_rs), 3) if pair_rs else 0.0,
                "cv": round(cv, 3),
                "med_phi_w": round(median(pws), 1) if pws else None,
                "cands": [
                    {"name": c["name"], "votes": c["votes"], "share": c["share"],
                     "phi_within": c["phi_within"], "elected": c["elected"]}
                    for c in pcs
                ],
                "matrix": mat,
            })

    # ── DIM 4: Ticket-Splitting Summary by Region-Year + All Coattail Points ──
    split_series = {}
    for grp in ("台北市", "桃園區"):
        by_y = defaultdict(list)
        for g, lbl, y, rec, _ in all_races:
            if g == grp and rec["split_stats"]:
                by_y[y].append(rec["split_stats"])
        split_series[grp] = []
        for y in sorted(by_y):
            row = {"year": y}
            for pn, key in (("中國國民黨", "kmt"), ("民主進步黨", "dpp")):
                vals = [s[pn] for s in by_y[y] if pn in s]
                if vals:
                    row[key] = {
                        "mayor": round(sum(v["mayor_share"] for v in vals) / len(vals), 1),
                        "council": round(sum(v["council_share"] for v in vals) / len(vals), 1),
                        "gap": round(sum(v["gap"] for v in vals) / len(vals), 1),
                        "r_agg": round(sum(v["r_agg"] for v in vals if v["r_agg"] is not None) / max(1, sum(1 for v in vals if v["r_agg"] is not None)), 2),
                    }
            split_series[grp].append(row)

    coattail_points = []
    for grp, lbl, y, rec, _ in all_races:
        for c in rec["candidates"]:
            if not c["small"] and c["r_mayor"] is not None and c["party"] in ("中國國民黨", "民主進步黨"):
                coattail_points.append({
                    "grp": grp, "const": lbl, "year": y,
                    "name": c["name"], "party": c["party"],
                    "votes": c["votes"], "share": c["share"], "elected": c["elected"],
                    "r_mayor": c["r_mayor"], "phi_corr": c["phi_corr"], "phi_within": c["phi_within"],
                })

    # ── DIM 5: Taipei Two-District Decomposition Points ──
    spatial_points = []
    for grp, lbl, y, rec, _ in all_races:
        if grp != "台北市":
            continue
        for c in rec["candidates"]:
            if not c["small"] and c["between_pct"] is not None and c["phi_corr"] >= 15:
                spatial_points.append({
                    "const": lbl, "year": y,
                    "name": c["name"], "party": c["party"],
                    "votes": c["votes"], "share": c["share"], "elected": c["elected"],
                    "phi_corr": c["phi_corr"], "phi_within": c["phi_within"],
                    "between_pct": c["between_pct"],
                    "dept_shares": c["dept_shares"],
                    "dept_base_pct": rec["dept_base_pct"],
                    "best_village": c["best_village"],
                })

    # Domain & summary stats
    all_non_small = [c for _, _, _, rec, _ in all_races for c in rec["candidates"] if not c["small"]]
    all_phis = [c["phi_corr"] for c in all_non_small] + [c["phi_within"] for c in all_non_small if c["phi_within"] is not None]
    domain = {
        "phi_min": 1,
        "phi_max": math.ceil(max(all_phis)),
        "share_max": math.ceil(max(c["share"] for c in all_non_small)),
    }
    summary = {
        "n_races": len(all_races),
        "n_non_small": len(all_non_small),
        "n_trajectories": len(trajectories),
        "med_self_r": round(median(all_self_rs), 3) if all_self_rs else None,
        "n_inheritances": len(inheritances),
        "n_coord": len(party_coord),
        "kmt_med_r": round(median([x["mean_r"] for x in party_coord if x["party"] == "中國國民黨"]), 3),
        "dpp_med_r": round(median([x["mean_r"] for x in party_coord if x["party"] == "民主進步黨"]), 3),
        "kmt_med_cv": round(median([x["cv"] for x in party_coord if x["party"] == "中國國民黨"]), 3),
        "dpp_med_cv": round(median([x["cv"] for x in party_coord if x["party"] == "民主進步黨"]), 3),
        "kmt_med_pw": round(median([x["med_phi_w"] for x in party_coord if x["party"] == "中國國民黨" and x["med_phi_w"] is not None]), 1),
        "dpp_med_pw": round(median([x["med_phi_w"] for x in party_coord if x["party"] == "民主進步黨" and x["med_phi_w"] is not None]), 1),
        "med_r_mayor": round(median([x["r_mayor"] for x in coattail_points]), 3),
        "n_spatial": len(spatial_points),
        "spatial_gt50": sum(1 for x in spatial_points if x["between_pct"] >= 50),
        "spatial_lt10": sum(1 for x in spatial_points if x["between_pct"] < 10),
    }

    payload = {
        "summary": summary,
        "domain": domain,
        "areas": areas_out,
        "macro_trends": macro_trends,
        "trajectories": trajectories,
        "inheritances": inheritances,
        "party_coord": party_coord,
        "split_series": split_series,
        "coattail_points": coattail_points,
        "spatial_points": spatial_points,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size / 1024:.1f} KB)")
    print("Summary:", json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
