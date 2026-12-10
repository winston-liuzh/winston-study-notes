# -*- coding: utf-8 -*-
"""统计非炮灰候选人 φ 分布，检验分档阈值"""
import json

d = json.load(open(__file__.replace("check_phi_dist.py", "spectrum_all.json")
                   if False else __import__("pathlib").Path(__file__).parent.parent
                   / "output" / "spectrum_all.json", encoding="utf-8"))

vals = []
for area in d["areas"].values():
    for const in area["constituencies"].values():
        for y in const["years"]:
            ok = [c for c in y["candidates"] if not c["small"]]
            for c in ok:
                vals.append((c["phi"], y["year"], c["name"], c["elected"]))
            # 届内排名位置
vals.sort()
n = len(vals)
qs = [10, 25, 50, 75, 90, 95]
print("N =", n)
for q in qs:
    print(f"P{q}: {vals[int(n*q/100)-1][0]:.1f}")
print("min:", vals[0][0], "max:", vals[-1][0])

# 当选者 vs 落选者的分布
el = sorted(v[0] for v in vals if v[3])
no = sorted(v[0] for v in vals if not v[3])
print("\n当选者 N=%d  P25/P50/P75: %.1f / %.1f / %.1f" % (
    len(el), el[len(el)//4], el[len(el)//2], el[len(el)*3//4]))
print("落选者 N=%d  P25/P50/P75: %.1f / %.1f / %.1f" % (
    len(no), no[len(no)//4], no[len(no)//2], no[len(no)*3//4]))

# 现行分档的实际占比
def band(p):
    return "炮灰" if p < 0 else "社区型" if p >= 50 else "偏地盘" if p >= 15 else "中间" if p >= 8 else "网红型"
from collections import Counter
cnt = Counter(band(v[0]) for v in vals)
print("\n现行分档占比:", {k: f"{v/n*100:.0f}%" for k, v in cnt.items()})
