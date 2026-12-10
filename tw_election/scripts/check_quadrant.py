# -*- coding: utf-8 -*-
"""以届内中位数(竖线)×当选门槛(横线)划分四象限，统计构成"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
d = json.loads((ROOT / "output" / "spectrum_all.json").read_text(encoding="utf-8"))

quad = {"右上": 0, "左上": 0, "右下": 0, "左下": 0}
el_right = el_left = 0
no_right = no_left = 0
n_view = 0

for area in d["areas"].values():
    for const in area["constituencies"].values():
        for y in const["years"]:
            ok = [c for c in y["candidates"] if not c["small"]]
            if not ok:
                continue
            n_view += 1
            phis = sorted(c["phi"] for c in ok)
            n = len(phis)
            med = phis[n // 2] if n % 2 else (phis[n // 2 - 1] + phis[n // 2]) / 2
            won = [c for c in ok if c["elected"]]
            th = min((c["share"] for c in won), default=None)
            for c in ok:
                right = c["phi"] > med
                upper = th is not None and c["share"] >= th
                if right and upper: quad["右上"] += 1
                elif not right and upper: quad["左上"] += 1
                elif right and not upper: quad["右下"] += 1
                else: quad["左下"] += 1
                if c["elected"]:
                    el_right += right; el_left += not right
                else:
                    no_right += right; no_left += not right

tot = sum(quad.values())
print(f"届次数(非空): {n_view}, 非炮灰候选人: {tot}")
print("四象限占比(竖=届内φ中位数, 横=当选门槛):")
for k, v in quad.items():
    print(f"  {k}: {v} ({v/tot*100:.0f}%)")
print(f"\n当选者: 中线右 {el_right} ({el_right/(el_right+el_left)*100:.0f}%) / 中线左 {el_left} ({el_left/(el_right+el_left)*100:.0f}%)")
print(f"落选者: 中线右 {no_right} ({no_right/(no_right+no_left)*100:.0f}%) / 中线左 {no_left} ({no_left/(no_right+no_left)*100:.0f}%)")

# 当选门槛线的相对位置: 横线在纵轴的位置 vs 全部点
shares = []
for area in d["areas"].values():
    for const in area["constituencies"].values():
        for y in const["years"]:
            ok = [c for c in y["candidates"] if not c["small"]]
            won = [c for c in ok if c["elected"]]
            if won:
                th = min(c["share"] for c in won)
                above = sum(1 for c in ok if c["share"] >= th)
                shares.append((len(ok), above))
print(f"\n横线(当选门槛)以上的候选人占比: {sum(a for _,a in shares)}/{sum(n for n,_ in shares)}"
      f" = {sum(a for _,a in shares)/sum(n for n,_ in shares)*100:.0f}%")
