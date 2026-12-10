# -*- coding: utf-8 -*-
"""
抓取 db.cec.gov.tw 上 2026(115年) 地方选举数据，存入 raw/cec_2026/
只下钻到 C(县市) -> D(乡镇/选区)，该粒度已含各候选人得票与完整候选人属性。

路径:
  list:  /static/elections/list/ELC_{subject}.json
  data:  /static/elections/data/{tickets|profiles|areas}/ELC/{subject}/{legis}/{theme}/{level}/{codes}.json
"""
from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "raw" / "cec_2026"
PROXY = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
BASE = "https://db.cec.gov.tw/static/elections"
BASE_DATA = BASE + "/data"
SUBJECTS = ["C1", "C2", "T1", "T2", "D2", "D1", "R2", "R1", "V0"]
ZERO = "00_000_00_000_0000"

session = requests.Session()
session.proxies = PROXY


def get(path: str, use_data: bool = True):
    url = f"{BASE_DATA}/{path}" if use_data else f"{BASE}/{path}"
    for _ in range(2):
        try:
            r = session.get(url, timeout=15)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 404:
                return None
        except Exception:
            time.sleep(0.5)
    return None


def save(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def flatten(data):
    rows = []
    if isinstance(data, dict):
        for v in data.values():
            rows.extend(v)
    elif isinstance(data, list):
        rows = data
    return rows


def theme_list(subject: str):
    d = get(f"list/ELC_{subject}.json", use_data=False) or []
    out = []
    for grp in d:
        for it in grp.get("theme_items", []):
            if it.get("session") == 115 and it.get("has_data"):
                out.append(it)
    return out


def fetch_node(base, level, codes, subj, legis):
    tik = get(f"tickets/{base}/{level}/{codes}.json")
    prof = get(f"profiles/{base}/{level}/{codes}.json")
    n = 0
    for kind, data in (("tickets", tik), ("profiles", prof)):
        if data is not None:
            save(OUT / subj / legis / level / f"{codes}.{kind}.json", data)
            n += 1
    return n


def crawl_theme(it):
    subj, legis, th = it["subject_id"], it["legislator_type_id"], it["theme_id"]
    base = f"ELC/{subj}/{legis}/{th}"
    print(f" - {it['theme_name']} legis={legis}", flush=True)

    files = fetch_node(base, "C", ZERO, subj, legis)
    areas = get(f"areas/{base}/C/{ZERO}.json")
    if not areas:
        print("   no areas", flush=True)
        return files
    save(OUT / subj / legis / "C" / f"{ZERO}.areas.json", areas)
    counties = flatten(areas)
    keys = [f"{r['prv_code']}_{r['city_code']}_{r['area_code']}_{r['dept_code']}_{r['li_code']}" for r in counties]

    def job(k):
        return fetch_node(base, "D", k, subj, legis)

    with ThreadPoolExecutor(max_workers=6) as ex:
        files += sum(ex.map(job, keys))
    print(f"   counties={len(keys)} files={files}", flush=True)
    return files


def main():
    total = 0
    for s in SUBJECTS:
        items = theme_list(s)
        print(f"{s}: {len(items)} themes", flush=True)
        for it in items:
            total += crawl_theme(it)
    print(f"\nTOTAL files: {total}", flush=True)


if __name__ == "__main__":
    main()
