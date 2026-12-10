# -*- coding: utf-8 -*-
"""生成三级联动（地区→选区→年份）的地盘光谱网页"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "output" / "spectrum_all.json").read_text(encoding="utf-8"))
OUT = ROOT / "output" / "candidate_spectrum.html"

html = """<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>市議員候選人「地盤效應」光譜（台北市 / 桃園區）</title>
<style>
  *{box-sizing:border-box}
  body{margin:0;font-family:"Microsoft YaHei","PingFang SC",system-ui,sans-serif;background:#f6f7f9;color:#222;line-height:1.55}
  .wrap{max-width:1100px;margin:0 auto;padding:30px 20px 60px}
  h1{font-size:25px;margin:0 0 6px}
  h2{font-size:16px;margin:26px 0 10px;padding-left:10px;border-left:4px solid #e8590c}
  .sub{color:#666;font-size:13px;margin-bottom:14px}
  .selrow{display:flex;gap:12px;flex-wrap:wrap;margin:0 0 12px}
  select{font-family:inherit;font-size:14px;padding:7px 12px;border:1px solid #d9dde2;border-radius:8px;
         background:#fff;color:#333;min-width:220px;cursor:pointer}
  select:focus{outline:2px solid #e8590c33;border-color:#e8590c}
  .pills{display:flex;gap:10px;flex-wrap:wrap;margin:0 0 14px}
  .pill{border:1px solid #d9dde2;background:#fff;color:#444;border-radius:999px;padding:7px 18px;
        font-size:14px;cursor:pointer;transition:.15s;font-family:inherit}
  .pill:hover{border-color:#e8590c;color:#e8590c}
  .pill.on{background:#e8590c;border-color:#e8590c;color:#fff;font-weight:600}
  .kpis{display:flex;gap:14px;flex-wrap:wrap;margin-bottom:4px}
  .kpi{flex:1 1 160px;background:#fff;border:1px solid #e6e8eb;border-radius:10px;padding:12px 15px}
  .kpi b{display:block;font-size:21px;color:#e8590c}
  .kpi span{font-size:12px;color:#777}
  .card{background:#fff;border:1px solid #e6e8eb;border-radius:10px;padding:16px 18px}
  svg{width:100%;height:auto;display:block}
  table{width:100%;border-collapse:collapse;font-size:13px;background:#fff}
  th,td{border-bottom:1px solid #edf0f2;padding:7px 8px;text-align:right;white-space:nowrap}
  th{background:#fafbfc;color:#555;font-weight:600}
  td:nth-child(2),th:nth-child(2),td:nth-child(3),th:nth-child(3),td:nth-child(9),th:nth-child(9),
  td:nth-child(10),th:nth-child(10){text-align:left}
  td.r{color:#999}
  td.phi{font-weight:700;color:#e8590c}
  .dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:5px;vertical-align:1px}
  .legend{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:#555;margin-bottom:8px}
  .legend i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px}
  .legend i.hollow{background:#fff;border:1.3px solid #b0b5ba}
  .note{font-size:12px;color:#666;margin-top:10px}
  .tbl-wrap{overflow-x:auto}
  .yr-label{font-size:12px;color:#999;margin-left:8px}
  .won{font-size:10px;color:#fff;background:#e8590c;border-radius:4px;padding:1px 5px;margin-left:4px;vertical-align:1px}
  #tbl th[data-key]{cursor:pointer;user-select:none}
  #tbl th[data-key]:hover{color:#e8590c}
</style>
</head>
<body>
<div class="wrap">
  <h1>「地盤效應」光譜：市議員候選人</h1>
  <div class="sub">台北市（1994–2022，6 個區域選區）＋ 桃園區（2002–2022）· 以里級得票計算集中度</div>

  <div class="selrow">
    <select id="sel-area"></select>
    <select id="sel-const"></select>
  </div>

  <div class="kpis">
    <div class="kpi"><b id="k-cands">—</b><span>候選人</span></div>
    <div class="kpi"><b id="k-villages">—</b><span>分析單位（里）</span></div>
    <div class="kpi"><b id="k-votes">—</b><span>總得票</span></div>
    <div class="kpi"><b id="k-top">—</b><span>最集中（φ）</span></div>
  </div>

  <h2>地盤指數 × 得票率<span class="yr-label" id="yr-label"></span></h2>
  <div class="card">
    <div class="pills" id="pills"></div>
    <div class="legend" id="legend"></div>
    <svg id="chart" viewBox="0 0 1000 560" role="img" aria-label="地盘指数与得票率散点图"></svg>
    <div class="note">橫軸為地盤指數 φ（對數刻度，1＝全區均勻，越大越集中）；縱軸為得票率；圓點大小＝得票數。
      橙色虛線為該屆最低當選得票率（當選門檻）；紫色豎線為該屆非炮灰候選人 φ 的中位數（統計上的「中間」，
      左側＝偏均勻，右側＝偏集中）。座標全域固定，切換地區/選區/年份可直接比較。</div>
  </div>

  <h2>明細</h2>
  <div class="card tbl-wrap">
    <table id="tbl">
      <thead><tr><th>#</th><th data-key="name">候選人</th><th data-key="party">政黨</th><th data-key="votes">得票</th>
        <th data-key="share">得票率</th><th data-key="phi">地盤 φ</th><th data-key="top5_share">前 5 里占比</th>
        <th data-key="zero_villages">零票里數</th><th data-key="best_village">最強里</th><th data-key="band">判定</th></tr></thead>
      <tbody id="tbody"></tbody>
    </table>
    <div class="note">φ：以「各里投票數 × 候選人全區得票率」為期望值的卡方/自由度；φ=1 完全均勻。
      判定（啟發式）：φ≥50 社區型、15–50 偏地盤、8–15 中間、&lt;8 網紅型；
      總票 &lt;1,000 或有票里數不足一半者標為「炮灰」，不參與分檔（圖中空心點）。</div>
  </div>

  <div class="note" style="margin-top:22px">
    資料：中選會官方 elctks 里級得票。台北市議員 1994–2022 共 8 屆（區域選區 6 個；原住民選區另冊未含）；
    桃園區議員 2002–2022 共 6 屆（1998 官方無里級）。2026 年官方僅公布到區級，暫無法計算。
    φ 會受得票規模與里的人口結構影響，僅建議同屆候選人之間比較。
  </div>
</div>

<script>
const DATA = __DATA__;
const SVGNS = "http://www.w3.org/2000/svg";
const W = 1000, H = 560, L = 76, R = W - 30, T = 26, B = H - 62;
const PHI_MAX = DATA.domain.phi_max;
const PCOLOR = {
  "中國國民黨":"#1f5fbf","民主進步黨":"#2f9e44","親民黨":"#f5821f",
  "新黨":"#e8b400","台灣團結聯盟":"#1098ad","台灣國民黨":"#7950f2",
  "無黨團結聯盟":"#adb5bd","綠黨":"#66a80f","人民民主陣線":"#d6336c",
  "時代力量":"#d4b106","台灣民眾黨":"#12b3a8","台灣基進":"#5f3dc4",
  "小民參政歐巴桑聯盟":"#f06595",
  "無黨籍及未經政黨推薦":"#6b7280","無":"#6b7280"
};
const hashHue = s => { let h = 0; for (const ch of s) h = (h * 31 + ch.codePointAt(0)) % 360; return h; };
const col = p => PCOLOR[p] || `hsl(${hashHue(p)},55%,50%)`;
const shortP = p => (p === "無" || p === "無黨籍及未經政黨推薦") ? "無黨籍" : p;
const band = c => c.small ? ["炮灰","#9aa0a6"]
  : c.phi >= 50 ? ["社区型","#e8590c"] : c.phi >= 15 ? ["偏地盘","#f0a30a"]
  : c.phi >= 8 ? ["中间","#7a8699"] : ["网红型","#1f9fbf"];
const xOf = phi => L + (Math.log10(phi) / Math.log10(PHI_MAX)) * (R - L);

function el(tag, attrs, text) {
  const e = document.createElementNS(SVGNS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (text != null) e.textContent = text;
  return e;
}

function drawChart(cands) {
  const svg = document.getElementById("chart");
  svg.innerHTML = "";
  // 纵轴按当前届次得票率自适应，向上取整到 2% 的倍数
  const smax = Math.max(2, Math.ceil(Math.max(...cands.map(c => c.share)) / 2) * 2);
  const yOf = s => B - (s / smax) * (B - T);
  [1,3,10,30,100,300].forEach(t => {
    if (t > PHI_MAX) return;
    const x = xOf(t);
    svg.appendChild(el("line", {x1:x,y1:T,x2:x,y2:B,stroke:"#eee"}));
    svg.appendChild(el("text", {x:x,y:B+20,"text-anchor":"middle","font-size":11,fill:"#999"}, t));
  });
  for (let v = 0; v <= smax; v += 2) {
    const y = yOf(v);
    svg.appendChild(el("line", {x1:L,y1:y,x2:R,y2:y,stroke:"#f2f2f2"}));
    svg.appendChild(el("text", {x:L-8,y:y+4,"text-anchor":"end","font-size":10,fill:"#999"}, v + "%"));
  }
  svg.appendChild(el("text", {x:(L+R)/2,y:H-14,"text-anchor":"middle","font-size":12,fill:"#777"}, "地盤指數 φ（對數刻度）"));
  svg.appendChild(el("text", {x:18,y:(T+B)/2,"text-anchor":"middle","font-size":12,fill:"#777",
    transform:`rotate(-90 18 ${(T+B)/2})`}, "得票率"));

  const won = cands.filter(c => c.elected);
  if (won.length) {
    const th = Math.min(...won.map(c => c.share));
    const yy = yOf(th);
    svg.appendChild(el("line", {x1:L,y1:yy,x2:R,y2:yy,stroke:"#e8590c","stroke-width":1.4,
      "stroke-dasharray":"7 4",opacity:0.85}));
    svg.appendChild(el("text", {x:R-4,y:yy-6,"text-anchor":"end","font-size":11,fill:"#e8590c",
      "font-weight":"600"}, "當選門檻 " + th.toFixed(2) + "%"));
  }

  // 统计学「中间」：届内非炮灰候选人的 φ 中位数
  const okPhi = cands.filter(c => !c.small).map(c => c.phi).sort((a, b) => a - b);
  if (okPhi.length) {
    const med = okPhi.length % 2 ? okPhi[(okPhi.length - 1) / 2]
      : (okPhi[okPhi.length / 2 - 1] + okPhi[okPhi.length / 2]) / 2;
    const xm = xOf(med);
    svg.appendChild(el("line", {x1:xm,y1:T,x2:xm,y2:B,stroke:"#7048e8","stroke-width":1.3,
      "stroke-dasharray":"4 4",opacity:0.8}));
    const anch = xm > W - 170 ? "end" : "start";
    svg.appendChild(el("text", {x:xm + (anch === "start" ? 6 : -6),y:T + 10,"text-anchor":anch,
      "font-size":11,fill:"#7048e8","font-weight":"600"},
      "屆內中位數 φ=" + med.toFixed(1)));
  }

  cands.forEach(c => {
    const a = {cx:xOf(c.phi), cy:yOf(c.share), r:Math.max(4, Math.sqrt(c.votes)/38)};
    if (c.small) {
      svg.appendChild(el("circle", Object.assign(a, {fill:"#fff", stroke:"#b0b5ba", "stroke-width":1.3})));
    } else {
      svg.appendChild(el("circle", Object.assign(a, {fill:col(c.party), "fill-opacity":0.75,
        stroke:"#fff","stroke-width":1})));
    }
  });

  // 标签：双栏候选位 + 碰撞检测
  const placed = [];
  const overlap = r => placed.some(p => !(r[2]+2 < p[0] || r[0]-2 > p[2] || r[3]+2 < p[1] || r[1]-2 > p[3]));
  cands.forEach(c => {
    const x = xOf(c.phi), y = yOf(c.share), w = c.name.length * 11.5 + 4, h = 13;
    let done = null;
    for (const [dx, anchor] of [[10,"start"],[52,"start"],[-10,"end"],[-52,"end"]]) {
      const lx = x + dx;
      for (const dy of [0,13,-13,26,-26,39,-39,52,-52]) {
        const ly = y - 5 + dy;
        const x0 = anchor === "start" ? lx : lx - w;
        const rect = [x0, ly-5, x0+w, ly-5+h];
        if (x0 < 4 || x0+w > W-4 || ly-5 < 4 || ly-5+h > H-4) continue;
        if (!overlap(rect)) { placed.push(rect); done = [lx, ly, anchor]; break; }
      }
      if (done) break;
    }
    if (!done) { done = [x+10, y, "start"]; placed.push([x+10,y-5,x+10+w,y+8]); }
    const [lx, ly, anchor] = done;
    svg.appendChild(el("line", {x1:x,y1:y,x2:lx,y2:ly,stroke:col(c.party),"stroke-width":0.7,opacity:0.45}));
    svg.appendChild(el("text", {x:lx,y:ly+9,"text-anchor":anchor,"font-size":11.5,fill:"#333",
      stroke:"#fff","stroke-width":3,"paint-order":"stroke"}, c.name));
  });
}

function renderLegend(rec) {
  const sums = {};
  rec.candidates.forEach(c => { sums[c.party] = (sums[c.party] || 0) + c.votes; });
  const list = Object.keys(sums).sort((a, b) => sums[b] - sums[a]);
  let html = list.map(p => `<span><i style="background:${col(p)}"></i>${shortP(p)}</span>`).join("");
  if (rec.candidates.some(c => c.small))
    html += `<span><i class="hollow"></i>炮灰（樣本不足，空心）</span>`;
  document.getElementById("legend").innerHTML = html;
}

let currentRec = null, sortKey = "phi", sortDir = -1;

function renderTable() {
  const rec = currentRec;
  const rows = rec.candidates.map((c, i) => Object.assign({}, c, {_rank: i + 1}));
  const k = sortKey === "band" ? "phi" : sortKey;
  rows.sort((a, b) => {
    const va = a[k], vb = b[k];
    if (typeof va === "string") return sortDir * va.localeCompare(vb, "zh-Hant");
    return sortDir * (va - vb);
  });
  document.getElementById("tbody").innerHTML = rows.map(c => {
    const [b, bcol] = band(c);
    const star = c.elected ? ' <span class="won">當選</span>' : "";
    const nstyle = c.small ? ' style="color:#9aa0a6"' : "";
    return `<tr><td class="r">${c._rank}</td><td${nstyle}><b>${c.name}</b>${star}</td>
      <td><span class="dot" style="background:${col(c.party)}"></span>${shortP(c.party)}</td>
      <td>${c.votes.toLocaleString()}</td><td>${c.share}%</td><td class="phi">${c.phi}</td>
      <td>${c.top5_share}%</td><td>${c.zero_villages}</td>
      <td>${c.best_village}（${c.best_votes} 票 / 該里 ${c.best_share}%）</td>
      <td style="color:${bcol};font-weight:600">${b}</td></tr>`;
  }).join("");
  document.querySelectorAll("#tbl th[data-key]").forEach(th => {
    const label = th.dataset.label || (th.dataset.label = th.textContent);
    th.textContent = label + (th.dataset.key === sortKey ? (sortDir > 0 ? " ▲" : " ▼") : "");
  });
}

let curArea = null, curConst = null;

function renderYear(year) {
  const rec = curConst.years.find(y => y.year === year);
  if (!rec) return;
  currentRec = rec;
  document.querySelectorAll(".pill").forEach(b => b.classList.toggle("on", +b.dataset.year === year));
  document.getElementById("yr-label").textContent =
    "· " + rec.year + " 年 " + curArea + " " + curConst.label;
  document.getElementById("k-cands").textContent = rec.n_cands;
  document.getElementById("k-villages").textContent = rec.n_villages;
  document.getElementById("k-votes").textContent = rec.total_votes.toLocaleString();
  const pool = rec.candidates.filter(c => !c.small);
  const top = (pool.length ? pool : rec.candidates)[0];
  document.getElementById("k-top").textContent = top.name + " · " + top.phi;
  drawChart(rec.candidates);
  renderLegend(rec);
  renderTable();
}

function renderPills() {
  const pills = document.getElementById("pills");
  pills.innerHTML = "";
  curConst.years.forEach(y => {
    const b = document.createElement("button");
    b.className = "pill"; b.textContent = y.year + " 年"; b.dataset.year = y.year;
    b.onclick = () => renderYear(y.year);
    pills.appendChild(b);
  });
}

function renderConstOptions() {
  const sel = document.getElementById("sel-const");
  sel.innerHTML = "";
  Object.keys(DATA.areas[curArea].constituencies).forEach(label => {
    const o = document.createElement("option");
    o.value = label; o.textContent = label;
    sel.appendChild(o);
  });
}

function selectConst(label) {
  curConst = {label, ...DATA.areas[curArea].constituencies[label]};
  renderPills();
  renderYear(curConst.years[curConst.years.length - 1].year);
}

function selectArea(name) {
  curArea = name;
  renderConstOptions();
  selectConst(document.getElementById("sel-const").value);
}

const areaSel = document.getElementById("sel-area");
Object.keys(DATA.areas).forEach(name => {
  const o = document.createElement("option");
  o.value = name; o.textContent = name;
  areaSel.appendChild(o);
});
areaSel.onchange = () => selectArea(areaSel.value);
document.getElementById("sel-const").onchange = e => selectConst(e.target.value);
document.querySelectorAll("#tbl th[data-key]").forEach(th => {
  th.onclick = () => {
    const k = th.dataset.key;
    if (sortKey === k) sortDir *= -1;
    else { sortKey = k; sortDir = ["name","party","best_village","band"].includes(k) ? 1 : -1; }
    renderTable();
  };
});
selectArea(areaSel.value);
</script>
</body>
</html>"""

html = html.replace("__DATA__", json.dumps(DATA, ensure_ascii=False))
OUT.write_text(html, encoding="utf-8")
print("written:", OUT, len(html))
