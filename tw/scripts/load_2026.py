# -*- coding: utf-8 -*-
"""把 raw/cec_2026 下的 JSON 数据装入 tw_election.db"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

OFFICE_NAME = {
    "MAYOR_MUNI": "直辖市长", "COUNTY_MAGISTRATE": "县市长", "COUNCIL_MUNI": "直辖市议员",
    "COUNTY_COUNCIL": "县市议员", "TOWN_MAYOR": "乡镇市长", "DIST_CHIEF": "直辖市原住民区长",
    "TOWN_REP": "乡镇市民代表", "DIST_REP": "直辖市原住民区民代表", "VILLAGE": "村里长",
}
LEVEL_CAND = {
    "COUNCIL_MUNI": "constituency", "COUNTY_COUNCIL": "constituency", "MAYOR_MUNI": "county",
    "COUNTY_MAGISTRATE": "county", "DIST_CHIEF": "district", "DIST_REP": "district",
    "TOWN_MAYOR": "district", "TOWN_REP": "district", "VILLAGE": "village",
}


def cand_area_key(office, prov, county, sel, district, village):
    if LEVEL_CAND[office] == "constituency":
        return f"{prov}|{county}|{sel}|000|0000"
    if LEVEL_CAND[office] == "county":
        return f"{prov}|{county}|00|000|0000"
    if LEVEL_CAND[office] == "district":
        return f"{prov}|{county}|{sel}|{district}|0000"
    return f"{prov}|{county}|{sel}|{district}|{village}"

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "raw" / "cec_2026"
DB = ROOT / "db" / "tw_election.db"

OFFICE = {
    "C1": "MAYOR_MUNI", "C2": "COUNTY_MAGISTRATE", "T1": "COUNCIL_MUNI", "T2": "COUNTY_COUNCIL",
    "D2": "TOWN_MAYOR", "D1": "DIST_CHIEF", "R2": "TOWN_REP", "R1": "DIST_REP", "V0": "VILLAGE",
}
SCOPE = {"T2": "平地原住民", "T3": "山地原住民", "R2": "平地原住民"}
SUBJ_NAME = {"C1": "直轄市長", "C2": "縣市長", "T1": "直轄市議員", "T2": "縣市議員",
             "D2": "鄉鎮市長", "D1": "直轄市區長", "R2": "鄉鎮市民代表", "R1": "直轄市區民代表", "V0": "村里長"}
LEVEL = {"C": "county", "D": "district", "L": "village"}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def rows_of(path: Path):
    d = json.loads(path.read_text(encoding="utf-8"))
    for v in d.values():
        yield from v


def main():
    conn = sqlite3.connect(DB)
    election_id = "2026-115年地方公職人員選舉"
    conn.execute("INSERT OR REPLACE INTO dim_election VALUES(?,?,?,?,?)",
                 (election_id, "115年地方公職人員選舉", 2026, "cec_json", "raw/cec_2026"))

    total_v = total_p = total_c = 0
    for subj_dir in sorted(p for p in SRC.iterdir() if p.is_dir()):
        subj = subj_dir.name
        for legis_dir in sorted(p for p in subj_dir.iterdir() if p.is_dir()):
            legis = legis_dir.name
            office = OFFICE[subj]
            scope = SCOPE.get(legis, "区域")
            race_id = f"2026/{subj}/{legis}"

            themes = [json.loads(p.read_text(encoding="utf-8")) for p in
                      (SRC / subj / legis / "C").glob("*.tickets.json")]
            theme_name = f"115年{SUBJ_NAME[subj]}選舉"

            conn.execute("INSERT OR REPLACE INTO dim_race VALUES(?,?,?,?,?,?,?,?,?,?)",
                         (race_id, election_id, theme_name, 2026, office, OFFICE_NAME[office],
                          scope, "", LEVEL_CAND[office], str(legis_dir.relative_to(ROOT))))

            cands, parties, votes, profs, seen = [], {}, [], [], set()
            for lv_dir in sorted(p for p in legis_dir.iterdir() if p.is_dir()):
                level = LEVEL.get(lv_dir.name)
                if not level:
                    continue
                for f in sorted(lv_dir.glob("*.tickets.json")):
                    for r in rows_of(f):
                        party_code = r.get("party_code")
                        if party_code is not None:
                            parties[str(party_code)] = r.get("party_name", "")
                        ckey = r.get("cand_id")
                        ck = cand_area_key(office, r["ris_prv_code"], r["ris_city_code"],
                                           r.get("ris_area_code", "00"), r.get("ris_dept_code", "000"),
                                           r.get("ris_li_code", "0000"))
                        votes.append((race_id, level, r["prv_code"], r["city_code"], r["area_code"],
                                      r["dept_code"], r["li_code"], r["tbox_no"], ck,
                                      str(r["cand_no"]), int(r["ticket_num"]), r.get("ticket_percent"),
                                      r.get("is_victor", "")))
                        if ckey not in seen:
                            seen.add(ckey)
                            cands.append((race_id, ck, str(r["cand_no"]), r.get("cand_name", ""),
                                          str(party_code or ""), r.get("party_name", ""), r.get("cand_sex", ""),
                                          r.get("cand_birthyear", ""), "", "", r.get("cand_edu", ""),
                                          r.get("is_current", ""), r.get("is_victor", "")))
                    total_v += 1
                for f in sorted(lv_dir.glob("*.profiles.json")):
                    for r in rows_of(f):
                        profs.append((race_id, level, r["prv_code"], r["city_code"], r["area_code"],
                                      r["dept_code"], r["li_code"], r["tbox_no"],
                                      int(r["valid_ticket"]), int(r["invalid_ticket"]), int(r["vote_ticket"]),
                                      int(r["votable_population"]), int(r.get("population") or 0),
                                      int(r.get("cand_num") or 0), int(r.get("elected_num") or 0),
                                      int(r.get("cand_male_num") or 0), int(r.get("cand_female_num") or 0),
                                      int(r.get("elected_male_num") or 0), int(r.get("elected_female_num") or 0),
                                      r.get("elect_to_population"), r.get("vote_to_elect"), r.get("elected_to_cand")))
                    total_p += 1

            conn.executemany("INSERT OR REPLACE INTO dim_party VALUES(?,?,?)",
                             [(race_id, k, v) for k, v in parties.items()])
            conn.executemany("INSERT OR REPLACE INTO dim_candidate VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", cands)
            conn.executemany("INSERT INTO fact_votes VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", votes)
            conn.executemany("INSERT INTO fact_profile VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", profs)
            total_c += len(cands)
            print(f"{race_id}: cands={len(cands)} votes={len(votes)} profiles={len(profs)}")

            for f in legis_dir.rglob("*.json"):
                rel = f.relative_to(ROOT).as_posix()
                conn.execute("INSERT OR REPLACE INTO audit_files VALUES(?,?,?,?,?,?)",
                             (rel, sha(f), f.stat().st_size, 1, race_id, "cec_json"))
    conn.commit()
    print(f"\nDONE candidates={total_c} votes={total_v} profiles={total_p}")
    conn.close()


if __name__ == "__main__":
    main()
