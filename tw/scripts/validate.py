# -*- coding: utf-8 -*-
"""一致性校验（写入 data_conflicts 并生成 doc/validation_report.md）"""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "db" / "tw_election.db"
OUT = ROOT / "doc" / "validation_report.md"


def main() -> int:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM data_conflicts")
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conflicts = []

    def add(rid, check, sev, detail):
        conflicts.append((rid, check, sev, detail, now))

    races = [r[0] for r in conn.execute("SELECT race_id FROM dim_race ORDER BY race_id")]

    # L1 全国合计 = 最细层级
    lvl = conn.execute("SELECT race_id, level, SUM(votes) FROM fact_votes GROUP BY race_id, level").fetchall()
    by_race = {}
    for rid, level, total in lvl:
        by_race.setdefault(rid, {})[level] = total or 0
    order = ["station", "village", "district", "constituency", "county", "province"]
    l1_ok = l1_bad = 0
    for rid, d in by_race.items():
        nat = d.get("national")
        if nat is None:
            continue
        finest = next((x for x in order if x in d), None)
        if finest is None:
            continue
        if d[finest] == nat:
            l1_ok += 1
        else:
            l1_bad += 1
            add(rid, "L1_层级加总", "high", f"national={nat} {finest}={d[finest]} diff={d[finest]-nat}")

    # L2 得票合计 = 有效票（取最细层级）
    l2_ok = l2_bad = 0
    for rid in races:
        row = conn.execute(
            "SELECT level FROM fact_votes WHERE race_id=? ORDER BY CASE level WHEN 'station' THEN 1 "
            "WHEN 'village' THEN 2 WHEN 'district' THEN 3 WHEN 'constituency' THEN 4 WHEN 'county' THEN 5 "
            "WHEN 'province' THEN 6 ELSE 7 END LIMIT 1", (rid,)).fetchone()
        if not row:
            continue
        level = row[0]
        v = conn.execute("SELECT SUM(votes) FROM fact_votes WHERE race_id=? AND level=?", (rid, level)).fetchone()[0] or 0
        p = conn.execute("SELECT SUM(valid) FROM fact_profile WHERE race_id=? AND level=?", (rid, level)).fetchone()[0] or 0
        if p == 0:
            continue
        if v == p:
            l2_ok += 1
        else:
            l2_bad += 1
            add(rid, "L2_得票与有效票", "high", f"level={level} votes={v} valid={p} diff={v-p}")

    # L3 票数关系
    l3_ok = l3_bad = 0
    for rid, level, valid, invalid, total, electors in conn.execute(
            "SELECT race_id, level, SUM(valid), SUM(invalid), SUM(total), SUM(electors) FROM fact_profile GROUP BY race_id, level"):
        valid, invalid, total, electors = valid or 0, invalid or 0, total or 0, electors or 0
        if valid + invalid != total:
            l3_bad += 1
            add(rid, "L3_票数守恒", "high", f"level={level} valid+invalid={valid+invalid} total={total}")
        elif electors and total > electors:
            l3_bad += 1
            add(rid, "L3_投票数超选举人数", "high", f"level={level} total={total} electors={electors}")
        else:
            l3_ok += 1

    conn.executemany("INSERT INTO data_conflicts VALUES(?,?,?,?,?)", conflicts)
    conn.commit()

    counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ["dim_election", "dim_race", "dim_candidate", "dim_area", "fact_votes", "fact_profile"]}
    years = conn.execute("SELECT MIN(year), MAX(year) FROM dim_race").fetchone()

    lines = ["# 数据校验报告\n",
             f"生成时间: {now}  ",
             f"数据库: `db/tw_election.db`  ",
             f"覆盖年份: {years[0]}–{years[1]}\n",
             "## 规模\n", "| 表 | 行数 |", "|---|---|"]
    for k, v in counts.items():
        lines.append(f"| {k} | {v:,} |")
    lines += ["\n## 校验结果\n", "| 校验项 | 通过 | 失败 |", "|---|---|---|",
              f"| L1 层级加总一致 | {l1_ok} | {l1_bad} |",
              f"| L2 得票合计=有效票 | {l2_ok} | {l2_bad} |",
              f"| L3 票据守恒/投票率 | {l3_ok} | {l3_bad} |",
              f"\n冲突总数: **{len(conflicts)}**，明细见 `data_conflicts`。\n"]
    if conflicts:
        lines += ["## 前 20 条冲突\n", "| race_id | 校验项 | 级别 | 详情 |", "|---|---|---|---|"]
        for c in conflicts[:20]:
            lines.append(f"| {c[0]} | {c[1]} | {c[2]} | {c[3][:110]} |")
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[:22]))
    print("report:", OUT)
    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
