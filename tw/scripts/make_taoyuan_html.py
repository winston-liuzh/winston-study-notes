# -*- coding: utf-8 -*-
"""生成桃园区议员选举分析网页"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "output" / "taoyuan_councilor.json").read_text(encoding="utf-8"))
OUT = ROOT / "output" / "taoyuan_councilors.html"

for rec in DATA:
    for p in rec["parties"]:
        if p["party"] in ("無", "無黨籍及未經政黨推薦"):
            p["party"] = "無黨籍"

COLORS = {
    "中國國民黨": "#1f5fbf", "民主進步黨": "#2f9e44", "無黨籍": "#8a8f98",
    "台灣民眾黨": "#12b3a8", "親民黨": "#f08c00", "台灣團結聯盟": "#9c6ade",
    "新黨": "#e8b400", "時代力量": "#e8d44d", "綠黨": "#37b24d",
    "台灣基進": "#e8590c", "建國黨": "#a61e4d", "無黨團結聯盟": "#7f8c8d",
    "人民民主陣線": "#c2255c", "台灣國民黨": "#495057", "勞動黨": "#d9480f",
    "小民參政歐巴桑聯盟": "#f06595", "三勢團結促進聯盟": "#adb5bd",
    "台灣麻將最大黨": "#868e96", "臺灣SoR無法黨": "#ced4da",
}
GRAYS = ["#adb5bd", "#868e96", "#ced4da", "#95a5a6", "#b2bec3"]


def color(party, i=0):
    return COLORS.get(party, GRAYS[i % len(GRAYS)])


def fmt(n):
    return f"{n:,}" if isinstance(n, int) else "—"


def pct(v):
    return f"{v:.1f}%" if v is not None else "—"


# ---------- 折线图 ----------
years = [d["year"] for d in DATA]
turn = [d["turnout"] for d in DATA]
W, H, PAD = 860, 240, 46
xs = [PAD + i * (W - 2 * PAD) / (len(years) - 1) for i in range(len(years))]
ys = [H - PAD - (t - 40) / 30 * (H - 2 * PAD) for t in turn]
pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#e8590c"/>'
               f'<text x="{x:.1f}" y="{y-10:.1f}" text-anchor="middle" font-size="11" fill="#e8590c">{t:.1f}%</text>'
               for x, y, t in zip(xs, ys, turn))
xlabels = "".join(f'<text x="{x:.1f}" y="{H-18}" text-anchor="middle" font-size="12" fill="#555">{y}</text>'
                  for x, y in zip(xs, years))
grid = "".join(f'<line x1="{PAD}" y1="{H-PAD-(g-40)/30*(H-2*PAD):.1f}" x2="{W-PAD}" '
               f'y2="{H-PAD-(g-40)/30*(H-2*PAD):.1f}" stroke="#eee"/>'
               f'<text x="{PAD-8}" y="{H-PAD-(g-40)/30*(H-2*PAD)+4:.1f}" text-anchor="end" font-size="10" fill="#999">{g}%</text>'
               for g in (40, 50, 60, 70))

# ---------- 堆积条 ----------
bars = []
for d in DATA:
    seg = "".join(
        f'<span class="seg" style="width:{p["share"]}%;background:{color(p["party"], i)}" '
        f'title="{p["party"]}：{fmt(p["votes"])} 票（{p["share"]}%）"></span>'
        for i, p in enumerate(d["parties"]))
    bars.append(f'<div class="barrow"><div class="yl">{d["year"]}<br><small>{d["area"]}</small></div>'
                f'<div class="bar">{seg}</div></div>')

# ---------- 明细表 ----------
def party_cell(d, name):
    for p in d["parties"]:
        if p["party"] == name:
            return f'{fmt(p["votes"])}<br><small>{p["share"]}%</small>'
    return "—"


rows = ""
for d in DATA:
    others = sum(p["votes"] for p in d["parties"] if p["party"] not in ("中國國民黨", "民主進步黨", "無黨籍"))
    other_share = round(others / d["total_votes"] * 100, 1) if d["total_votes"] else 0
    flag = ' <span class="warn">*</span>' if d["year"] in (1998, 2005) else ""
    rows += (f'<tr><td class="y">{d["year"]}{flag}</td><td>{fmt(d["electors"])}</td><td>{fmt(d["total"])}</td>'
             f'<td>{pct(d["turnout"])}</td><td>{fmt(d["valid"])}</td><td>{d["n_cands"]}</td>'
             f'<td class="c-n">{party_cell(d, "中國國民黨")}</td>'
             f'<td class="c-g">{party_cell(d, "民主進步黨")}</td>'
             f'<td class="c-i">{party_cell(d, "無黨籍")}</td>'
             f'<td>{fmt(others)}<br><small>{other_share}%</small></td></tr>')

# ---------- 政党 × 年份 矩阵 ----------
all_parties = []
for d in DATA:
    for p in d["parties"]:
        if p["party"] not in all_parties:
            all_parties.append(p["party"])
order = ["中國國民黨", "民主進步黨", "無黨籍"]
all_parties.sort(key=lambda x: (order.index(x) if x in order else 99, x))

def shade(v):
    a = min(0.85, v / 55)
    return f"background:rgba(31,95,191,{a:.2f});color:{'#fff' if a > 0.45 else '#222'}"

mhead = "".join(f"<th>{y}</th>" for y in years)
mrows = ""
for party in all_parties:
    cells = ""
    for d in DATA:
        hit = next((p for p in d["parties"] if p["party"] == party), None)
        cells += f'<td style="{shade(hit["share"]) if hit else ""}">{hit["share"] if hit else ""}</td>'
    if any(next((p for p in d["parties"] if p["party"] == party), None) for d in DATA):
        mrows += f"<tr><th>{party}</th>{cells}</tr>"

html = f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>桃園市桃園區 議員選舉 政黨得票分析（1998–2026）</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin:0; font-family:"Microsoft YaHei","PingFang SC",system-ui,sans-serif;
         background:#f6f7f9; color:#222; line-height:1.55; }}
  .wrap {{ max-width:1040px; margin:0 auto; padding:32px 20px 60px; }}
  h1 {{ font-size:26px; margin:0 0 6px; }}
  h2 {{ font-size:17px; margin:36px 0 12px; padding-left:10px; border-left:4px solid #1f5fbf; }}
  .sub {{ color:#666; font-size:13px; margin-bottom:22px; }}
  .card {{ background:#fff; border:1px solid #e6e8eb; border-radius:10px; padding:18px 20px; }}
  .kpis {{ display:flex; gap:14px; flex-wrap:wrap; margin-bottom:4px; }}
  .kpi {{ flex:1 1 180px; background:#fff; border:1px solid #e6e8eb; border-radius:10px; padding:14px 16px; }}
  .kpi b {{ display:block; font-size:22px; color:#1f5fbf; }}
  .kpi span {{ font-size:12px; color:#777; }}
  .barrow {{ display:flex; align-items:center; gap:12px; margin:9px 0; }}
  .yl {{ width:86px; font-size:13px; text-align:right; color:#444; flex:none; }}
  .yl small {{ color:#999; font-size:11px; }}
  .bar {{ flex:1; height:24px; display:flex; border-radius:4px; overflow:hidden; background:#eee; }}
  .seg {{ display:block; height:100%; }}
  .seg:hover {{ filter:brightness(1.15); }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; background:#fff; }}
  th, td {{ border-bottom:1px solid #edf0f2; padding:7px 8px; text-align:right; }}
  th {{ background:#fafbfc; color:#555; font-weight:600; }}
  td.y, th:first-child {{ text-align:left; font-weight:600; }}
  td small {{ color:#777; }}
  .c-n {{ color:#1f5fbf; }} .c-g {{ color:#2f9e44; }} .c-i {{ color:#6b7280; }}
  .matrix th:first-child {{ text-align:left; width:180px; }}
  .matrix td {{ text-align:center; font-variant-numeric:tabular-nums; }}
  .warn {{ color:#e8590c; font-weight:700; }}
  .note {{ font-size:12px; color:#666; margin-top:12px; }}
  .legend {{ display:flex; gap:16px; flex-wrap:wrap; font-size:12px; color:#555; margin-bottom:8px; }}
  .legend i {{ display:inline-block; width:10px; height:10px; border-radius:2px; margin-right:5px; }}
  svg {{ width:100%; height:auto; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>桃園市桃園區 議員選舉 政黨得票分析</h1>
  <div class="sub">1998–2026 · 8 屆 · 依候選人得票彙總至政黨（2014 年前為桃園縣桃園市，2014 年升格後為桃園區）</div>

  <div class="kpis">
    <div class="kpi"><b>8 屆</b><span>1998–2026 议员选举</span></div>
    <div class="kpi"><b>{min(turn):.1f}% – {max(turn):.1f}%</b><span>歷屆投票率区间</span></div>
    <div class="kpi"><b>{DATA[-1]["electors"]:,}</b><span>2026 选举人数</span></div>
    <div class="kpi"><b>{DATA[-1]["total_votes"]:,}</b><span>2026 有效票（候选人合计）</span></div>
  </div>

  <h2>投票率走势</h2>
  <div class="card">
    <svg viewBox="0 0 {W} {H}" role="img" aria-label="投票率走势">
      {grid}
      <polyline points="{pts}" fill="none" stroke="#e8590c" stroke-width="2.5"/>
      {dots}{xlabels}
    </svg>
  </div>

  <h2>各屆政黨得票率</h2>
  <div class="card">
    <div class="legend">
      <span><i style="background:#1f5fbf"></i>中國國民黨</span>
      <span><i style="background:#2f9e44"></i>民主進步黨</span>
      <span><i style="background:#8a8f98"></i>無黨籍</span>
      <span><i style="background:#12b3a8"></i>其他政黨</span>
    </div>
    {''.join(bars)}
    <div class="note">滑鼠悬停色块可看具体票数；其余政党以灰色系显示。</div>
  </div>

  <h2>历届明细</h2>
  <div class="card" style="overflow-x:auto">
    <table>
      <tr><th>年份</th><th>选举人数</th><th>投票数</th><th>投票率</th><th>有效票</th><th>候选人</th>
          <th>国民党</th><th>民进党</th><th>无党籍</th><th>其他</th></tr>
      {rows}
    </table>
    <div class="note"><span class="warn">*</span> 1998、2005 年官方源料的候选人得票合计低于公告有效票（缺口分别 26,461、23,648 票），
    政党得票率按可得候选人票数计算，仅供参考；投票率仍按官方投票数/选举人数计算。</div>
  </div>

  <h2>政党得票率矩阵（%）</h2>
  <div class="card" style="overflow-x:auto">
    <table class="matrix">
      <tr><th>政党</th>{mhead}</tr>
      {mrows}
    </table>
    <div class="note">空白表示该届无该党候选人；颜色越深得票率越高。</div>
  </div>

  <div class="note" style="margin-top:26px">
    数据来源：中央选举委员会「选举资料库」开放数据（1998–2022）与 db.cec.gov.tw（2026）。
    桃园区对应桃园县议员第 1 选区（1998–2009）/ 桃园市议员第 1 选区（2014 起）。
    得票率＝该党候选人得票 / 该区候选人总得票；无党籍含「无」与「无党籍及未经政党推荐」。
  </div>
</div>
</body>
</html>"""

OUT.write_text(html, encoding="utf-8")
print("written:", OUT, len(html))
