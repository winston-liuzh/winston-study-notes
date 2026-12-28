# -*- coding: utf-8 -*-
"""生成五维度「满高大图 + 一屏同框」交互式选举深度研究网页 output/candidate_spectrum_v2.html"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "output" / "deep_research.json"
OUT_PATH = ROOT / "output" / "candidate_spectrum_v2.html"

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>市議員候選人形態深度研究 v2（一屏同框大圖版）</title>
<style>
  :root{
    --bg:#f3f5f8;--card:#ffffff;--line:#e3e7ed;--text:#1d232b;--muted:#646e7b;
    --accent:#e8590c;--accent-soft:#fff3eb;--kmt:#1f5fbf;--dpp:#2f9e44;--purple:#7048e8;
  }
  *{box-sizing:border-box}
  html,body{height:100%;margin:0}
  body{
    font-family:"Microsoft YaHei","PingFang SC","Noto Sans TC",system-ui,sans-serif;
    background:var(--bg);color:var(--text);font-size:13px;line-height:1.45;
    display:flex;flex-direction:column;overflow-x:hidden;
  }

  /* ===== Ultra-Compact Top Bar ===== */
  .topbar{
    flex:0 0 auto;background:#fff;border-bottom:1px solid var(--line);
    padding:7px 16px;display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;
  }
  .brand{display:flex;align-items:baseline;gap:8px}
  .brand h1{font-size:15.5px;margin:0;font-weight:700;white-space:nowrap}
  .brand .sub{font-size:11.5px;color:var(--muted);white-space:nowrap}
  .tabs{display:flex;gap:5px;flex-wrap:wrap}
  .tab{
    border:1px solid var(--line);background:#f8f9fb;color:#444;border-radius:7px;
    padding:5px 11px;font-size:12.5px;font-weight:600;cursor:pointer;transition:.12s;font-family:inherit;
  }
  .tab:hover{border-color:var(--accent);color:var(--accent);background:#fff}
  .tab.on{background:var(--accent);border-color:var(--accent);color:#fff}
  .top-right{display:flex;align-items:center;gap:6px}
  .btn-ghost{
    font-size:11.5px;color:#555;text-decoration:none;background:#fff;border:1px solid var(--line);
    padding:4px 9px;border-radius:6px;cursor:pointer;font-family:inherit;white-space:nowrap;
  }
  .btn-ghost:hover{border-color:var(--accent);color:var(--accent)}
  .btn-ghost.on{background:var(--accent-soft);border-color:var(--accent);color:var(--accent);font-weight:600}

  #help-drawer{
    flex:0 0 auto;display:none;background:#fff9f4;border-bottom:1px solid #ffd8bf;
    padding:8px 18px;font-size:12.5px;color:#4a3528;
  }
  #help-drawer.open{display:block}

  /* ===== Main Workspace: Full Viewport with Minimum Safety Floor ===== */
  .main{
    flex:1 1 auto;padding:8px 14px 10px;
    display:flex;flex-direction:column;
  }
  .panel{display:none;flex:1 1 auto;flex-direction:column;gap:8px}
  .panel.on{display:flex}

  /* Single-Row Slim Toolbar */
  .toolbar{
    flex:0 0 auto;background:#fff;border:1px solid var(--line);border-radius:8px;
    padding:6px 10px;display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;
  }
  .tb-group{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
  .kpi-strip{display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:12px;color:var(--muted)}
  .kpi-pill{background:#f6f8fa;border:1px solid var(--line);border-radius:6px;padding:2px 8px;white-space:nowrap}
  .kpi-pill b{color:var(--accent);font-size:12.5px;margin-left:3px}
  .kpi-pill b.kmt{color:var(--kmt)}
  .kpi-pill b.dpp{color:var(--dpp)}
  .kpi-pill b.pur{color:var(--purple)}

  select,input[type=text]{
    font-family:inherit;font-size:12.5px;padding:4px 8px;border:1px solid #d4dae2;
    border-radius:6px;background:#fff;color:#222;
  }
  select:focus,input:focus{outline:2px solid #e8590c33;border-color:var(--accent)}
  .seg{display:inline-flex;border:1px solid #d4dae2;border-radius:7px;overflow:hidden;background:#fff}
  .seg button{border:0;background:transparent;padding:4px 10px;font-size:12px;cursor:pointer;color:#444;font-family:inherit;font-weight:500;white-space:nowrap}
  .seg button.on{background:var(--accent);color:#fff;font-weight:600}
  .pills{display:inline-flex;gap:3px;flex-wrap:wrap}
  .pill{
    border:1px solid #d4dae2;background:#fff;color:#444;border-radius:999px;
    padding:2px 8px;font-size:12px;cursor:pointer;font-family:inherit;
  }
  .pill:hover{border-color:var(--accent);color:var(--accent)}
  .pill.on{background:var(--accent);border-color:var(--accent);color:#fff;font-weight:600}
  .chip{
    border:1px dashed #ced4da;background:#fafbfc;color:#495057;border-radius:6px;
    padding:3px 8px;font-size:11.5px;cursor:pointer;font-family:inherit;white-space:nowrap;
  }
  .chip:hover{border-color:var(--accent);color:var(--accent);background:var(--accent-soft)}

  /* ===== Split Panes: Full Height Side-by-Side (Strict Bounded Height) ===== */
  .split{height:calc(100vh - 112px);min-height:520px;display:grid;gap:10px}
  .split-64-36{grid-template-columns:minmax(0,1.75fr) minmax(350px,1fr)}
  .split-60-40{grid-template-columns:minmax(0,1.48fr) minmax(360px,1fr)}
  .split-54-46{grid-template-columns:minmax(0,1.15fr) minmax(420px,1fr)}
  .col{height:100%;min-height:0;display:flex;flex-direction:column;gap:8px;overflow:hidden}

  .card{
    background:var(--card);border:1px solid var(--line);border-radius:9px;
    padding:10px 12px;display:flex;flex-direction:column;min-height:0;overflow:hidden;
  }
  .card.grow{flex:1 1 auto}
  .card.shrink{flex:0 0 auto}
  .card-hd{
    flex:0 0 auto;display:flex;align-items:center;justify-content:space-between;gap:8px;
    margin-bottom:6px;flex-wrap:wrap;
  }
  .card-title{font-size:13.5px;font-weight:700;padding-left:8px;border-left:3.5px solid var(--accent);display:flex;align-items:center;gap:6px}
  .card-title small{font-weight:400;font-size:11.5px;color:var(--muted)}
  .legend{display:flex;gap:10px;flex-wrap:wrap;font-size:11.5px;color:#555;align-items:center}
  .legend i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:3px;vertical-align:-1px}
  .legend i.hollow{background:#fff;border:1.5px solid #9aa0a6}

  /* Native 1:1 pixel SVG container (never shrunk!) */
  .svg-box{flex:1 1 auto;min-height:360px;position:relative;overflow:hidden}
  .svg-box svg{position:absolute;inset:0;width:100%;height:100%;display:block}
  .foot-note{flex:0 0 auto;font-size:11.5px;color:var(--muted);margin-top:5px}

  .inspector{
    flex:0 0 auto;background:#f8fafc;border:1px solid var(--line);border-radius:7px;
    padding:7px 10px;font-size:12px;line-height:1.5;
  }
  .inspector b{color:#111}
  .inspector .hl{color:var(--accent);font-weight:700}

  .tbl-scroll{flex:1 1 auto;min-height:0;overflow:auto;border-top:1px solid #edf0f2}
  table{width:100%;border-collapse:collapse;font-size:12px;background:#fff}
  th,td{border-bottom:1px solid #eef1f4;padding:5px 7px;text-align:right;white-space:nowrap}
  th{position:sticky;top:0;background:#f8f9fb;color:#495057;font-weight:600;z-index:2;border-bottom:1px solid var(--line)}
  th[data-k]{cursor:pointer;user-select:none}
  th[data-k]:hover{color:var(--accent)}
  td.l,th.l{text-align:left}
  tr.row-link{cursor:pointer}
  tr.row-link:hover td{background:#fff6ef}
  tr.row-hi td{background:#ffe8d6 !important}

  .dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:4px;vertical-align:1px}
  .tag{display:inline-block;font-size:10px;border-radius:4px;padding:1px 5px;font-weight:600;margin-left:3px;vertical-align:1px}
  .tag-won{background:var(--accent);color:#fff}
  .tag-up{background:#ffe8cc;color:#b84500}
  .tag-dn{background:#e7f5ff;color:#1864ab}
  .tag-st{background:#f1f3f5;color:#495057}
  .tag-fam{background:#f3d9fa;color:#862e9c}
  .tag-typo{background:#fff3bf;color:#9c6500}
  .tag-pty{background:#d3f9d8;color:#2b8a3e}
  .num-hi{font-weight:700;color:var(--accent)}
  .num-lo{font-weight:700;color:#1864ab}

  .splitbar{display:inline-flex;width:104px;height:11px;border-radius:4px;overflow:hidden;background:#e9ecef;vertical-align:middle}
  .splitbar span{display:block;height:100%}
  .bigbar-row{display:grid;grid-template-columns:82px 1fr 100px;align-items:center;gap:8px;margin:4px 0;font-size:12px}
  .bigbar{height:18px;border-radius:5px;overflow:hidden;display:flex;background:#e9ecef}
  .bigbar span{display:flex;align-items:center;justify-content:center;color:#fff;font-size:11px;font-weight:600;white-space:nowrap}

  .handoff-grid{display:grid;grid-template-columns:1fr auto 1fr;gap:12px;align-items:center;margin:8px 0}
  .hcard{background:#f8f9fb;border:1px solid var(--line);border-radius:8px;padding:12px}
  .hcard h3{margin:0 0 6px;font-size:15px}
  .r-badge{text-align:center;padding:10px 14px;background:var(--accent-soft);border:1px solid #ffd8bf;border-radius:10px}
  .r-badge b{display:block;font-size:22px;color:var(--accent)}
  .r-badge span{font-size:11px;color:#7a4522}

  /* Compact horizontal term strip in Tab 2A */
  .term-strip{display:flex;gap:6px;overflow-x:auto;padding-bottom:2px}
  .term-box{
    flex:0 0 auto;min-width:108px;background:#f8f9fb;border:1px solid var(--line);border-radius:7px;
    padding:5px 8px;font-size:11.5px;line-height:1.4;
  }
  .term-box b{font-size:12.5px}

  #tip{
    position:fixed;pointer-events:none;z-index:999;background:rgba(22,26,34,.95);color:#fff;
    padding:8px 11px;border-radius:7px;font-size:12px;line-height:1.5;max-width:310px;
    box-shadow:0 6px 20px rgba(0,0,0,.22);display:none;
  }
  #tip b{color:#ffd8a8}

  @media(max-width:1024px){
    .split,.split-64-36,.split-60-40,.split-54-46{grid-template-columns:1fr;height:auto}
    .svg-box{min-height:420px}
    .tbl-scroll{max-height:380px}
  }
</style>
</head>
<body>
  <header class="topbar">
    <div class="brand">
      <h1>選舉形態深度研究 v2</h1>
      <span class="sub">台北 6 選區 (1994–2022) ＋ 桃園區 (2002–2022)</span>
    </div>
    <nav class="tabs" id="tabs">
      <button class="tab on" data-tab="dim1">1. 光譜與同黨校正</button>
      <button class="tab" data-tab="dim2">2. 軌跡與地盤繼承</button>
      <button class="tab" data-tab="dim3">3. 同黨配票博弈</button>
      <button class="tab" data-tab="dim4">4. 分裂投票與母雞</button>
      <button class="tab" data-tab="dim5">5. 空間結構分解</button>
    </nav>
    <div class="top-right">
      <button class="btn-ghost" id="btn-help">? 本頁解讀</button>
      <a class="btn-ghost" href="candidate_spectrum.html" target="_blank">v1 原版 ↗</a>
      <a class="btn-ghost" href="taoyuan_councilors.html" target="_blank">桃園版圖 ↗</a>
    </div>
  </header>

  <div id="help-drawer"></div>

  <main class="main">
    <!-- ==================== TAB 1 ==================== -->
    <section class="panel on" id="panel-dim1">
      <div class="toolbar">
        <div class="tb-group">
          <div class="seg" id="d1-sub">
            <button class="on" data-s="scatter">當屆光譜散點</button>
            <button data-s="trend">28年退潮趨勢</button>
          </div>
          <span id="d1-scatter-ctrls" class="tb-group">
            <select id="d1-area"></select>
            <select id="d1-const"></select>
            <div class="pills" id="d1-pills"></div>
          </span>
        </div>
        <div class="tb-group" id="d1-scatter-modes">
          <div class="seg" id="d1-mode">
            <button class="on" data-m="corr">全區 φ_corr</button>
            <button data-m="within">同黨 φ_within</button>
            <button data-m="shift">偏移箭矢</button>
          </div>
          <select id="d1-jump">
            <option value="">⚡ 經典案例…</option>
            <option value="台北市|第05選區（中正區、萬華區）|1994|shift">1994 中正萬華·新黨錯覺</option>
            <option value="台北市|第02選區（內湖區、南港區）|2002|shift">2002 內湖南港·純地盤割據</option>
            <option value="台北市|第01選區（北投區、士林區）|2022|corr">2022 北投士林·當代光譜</option>
            <option value="桃園區|全區|2022|shift">2022 桃園區·同黨對比</option>
          </select>
        </div>
        <div class="tb-group" id="d1-trend-ctrls" style="display:none">
          <div class="seg" id="d1-trend-grp">
            <button class="on" data-g="台北市">台北市（1994–2022）</button>
            <button data-g="桃園區">桃園區（2002–2022）</button>
          </div>
        </div>
      </div>

      <!-- 1A: Full-Height Scatter + Linked Table -->
      <div class="split split-64-36" id="d1-view-scatter">
        <div class="col">
          <div class="card grow">
            <div class="card-hd">
              <div class="card-title">光譜散點圖<small id="d1-title"></small></div>
              <div class="kpi-strip" id="d1-kpis"></div>
            </div>
            <div class="legend" id="d1-legend" style="margin-bottom:4px"></div>
            <div class="svg-box" id="d1-chart-box"><svg id="d1-chart"></svg></div>
            <div class="foot-note" id="d1-note"></div>
          </div>
        </div>

        <div class="col">
          <div class="card grow">
            <div class="card-hd">
              <div class="card-title">候選人明細<small>懸停／點擊與左圖聯動</small></div>
              <span style="font-size:11px;color:#888">點表頭排序</span>
            </div>
            <div class="inspector" id="d1-insp">懸停或點擊任一圓點／列檢視詳細指標</div>
            <div class="tbl-scroll" style="margin-top:6px">
              <table id="d1-tbl">
                <thead><tr>
                  <th>#</th><th class="l" data-k="name">候選人</th><th data-k="share">得票%</th>
                  <th data-k="phi_corr">φ_corr</th><th data-k="phi_within">φ_w</th>
                  <th data-k="ratio">比值</th><th data-k="r_mayor">母雞r</th>
                </tr></thead>
                <tbody id="d1-tbody"></tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      <!-- 1B: Full-Height 28-Year Macro Trend + Summary Table -->
      <div class="split split-64-36" id="d1-view-trend" style="display:none">
        <div class="col">
          <div class="card grow">
            <div class="card-hd">
              <div class="card-title" id="d1-trend-title">歷屆中位數 φ 退潮趨勢<small>點擊節點跳轉回該屆光譜</small></div>
              <div class="legend">
                <span><i style="background:#e8590c"></i>全區中位 φ_corr</span>
                <span><i style="background:#7048e8"></i>同黨中位 φ_within</span>
                <span><i style="background:#1f5fbf"></i>國民黨整體 φ</span>
                <span><i style="background:#2f9e44"></i>民進黨整體 φ</span>
              </div>
            </div>
            <div class="svg-box" id="d1-trend-box"><svg id="d1-trend-svg"></svg></div>
            <div class="foot-note">台北與桃園區皆呈現「全區 φ」與「同黨內 φ」長期雙降，顯示地方議員選舉從高集中樁腳時代系統性轉向全區空戰。</div>
          </div>
        </div>
        <div class="col">
          <div class="card grow">
            <div class="card-hd"><div class="card-title">歷屆彙總數值對照<small>點擊任一列跳回該屆光譜</small></div></div>
            <div class="tbl-scroll">
              <table>
                <thead><tr><th>年份</th><th>非炮灰人數</th><th>中位 φ_corr</th><th>中位 φ_within</th><th>藍整體 φ</th><th>綠整體 φ</th></tr></thead>
                <tbody id="d1-trend-tbody"></tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== TAB 2 ==================== -->
    <section class="panel" id="panel-dim2">
      <div class="toolbar">
        <div class="tb-group">
          <div class="seg" id="d2-sub">
            <button class="on" data-s="traj">A. 個人跨屆演變軌跡 (103人)</button>
            <button data-s="inh">B. 自動檢出地盤繼承 (29對)</button>
          </div>
          <span class="tb-group" id="d2-traj-chips">
            <button class="chip" data-traj="萬美玲">萬美玲 7.8x</button>
            <button class="chip" data-traj="李彥秀">李彥秀</button>
            <button class="chip" data-traj="王欣儀">王欣儀</button>
            <button class="chip" data-traj="戴錫欽">戴錫欽</button>
            <button class="chip" data-traj="潘懷宗">潘懷宗</button>
            <button class="chip" data-traj="陳政忠">陳政忠</button>
          </span>
        </div>
        <div class="kpi-strip" id="d2-kpis"></div>
      </div>

      <!-- 2A: Large Trajectory + Compact Term Strip | 103 List -->
      <div class="split split-60-40" id="d2-view-traj">
        <div class="col">
          <div class="card grow">
            <div class="card-hd">
              <div class="card-title">跨屆軌跡（φ_corr × 得票率）<small id="d2-traj-sub"></small></div>
              <span style="font-size:11.5px;color:#666" id="d2-term-summary"></span>
            </div>
            <div class="svg-box" id="d2-traj-box"><svg id="d2-traj-svg"></svg></div>
            <div class="term-strip" id="d2-term-strip" style="margin-top:8px"></div>
          </div>
        </div>

        <div class="col">
          <div class="card grow">
            <div class="card-hd">
              <div class="card-title">連選 ≥3 屆清單<small>點擊切換左圖</small></div>
              <div class="tb-group" style="gap:4px">
                <select id="d2-filter-grp"><option value="">全部地區</option><option value="台北市">台北市</option><option value="桃園區">桃園區</option></select>
                <select id="d2-filter-trend"><option value="">全部趨勢</option><option value="扎根化">扎根化</option><option value="全區化/稀釋">稀釋</option><option value="穩定">穩定</option></select>
                <input type="text" id="d2-search" placeholder="姓名…" style="width:76px">
              </div>
            </div>
            <div class="tbl-scroll">
              <table>
                <thead><tr>
                  <th class="l">候選人</th><th class="l">選區</th><th>屆</th><th>首→末φ</th><th>倍率</th><th>自相關</th><th class="l">趨勢</th>
                </tr></thead>
                <tbody id="d2-traj-tbody"></tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      <!-- 2B: Inheritance Table | Visual Handoff Card -->
      <div class="split split-54-46" id="d2-view-inh" style="display:none">
        <div class="col">
          <div class="card grow">
            <div class="card-hd">
              <div class="card-title">自動檢出的交棒對（r ≥ 0.75）<small>點任一列右側對比</small></div>
              <div class="tb-group" style="gap:4px">
                <select id="d2-inh-grp"><option value="">全部地區</option><option value="台北市">台北市</option><option value="桃園區">桃園區</option></select>
                <select id="d2-inh-kind">
                  <option value="">全部類型</option>
                  <option value="同姓接棒/家族">同姓接棒/家族</option>
                  <option value="同黨地盤承接">同黨地盤承接</option>
                  <option value="跨黨/無黨承接">跨黨/無黨承接</option>
                  <option value="疑似同人異字">疑似同人異字</option>
                </select>
              </div>
            </div>
            <div class="tbl-scroll">
              <table>
                <thead><tr><th>相關 r</th><th class="l">選區</th><th class="l">卸任者</th><th class="l">下屆新人</th><th class="l">分類</th></tr></thead>
                <tbody id="d2-inh-tbody"></tbody>
              </table>
            </div>
          </div>
        </div>
        <div class="col">
          <div class="card grow" id="d2-inh-detail" style="overflow-y:auto"></div>
        </div>
      </div>
    </section>

    <!-- ==================== TAB 3 ==================== -->
    <section class="panel" id="panel-dim3">
      <div class="toolbar">
        <div class="tb-group">
          <select id="d3-grp"><option value="">全部地區</option><option value="台北市">台北市</option><option value="桃園區">桃園區</option></select>
          <select id="d3-party"><option value="">藍綠對照</option><option value="中國國民黨">僅國民黨</option><option value="民主進步黨">僅民進黨</option></select>
          <button class="chip" data-coord="台北市|第02選區（內湖區、南港區）|2002|中國國民黨">精準切票：2002 內湖南港·藍</button>
          <button class="chip" data-coord="台北市|第04選區（中山區、大同區）|2014|民主進步黨">共享大盤：2014 中山大同·綠</button>
          <button class="chip" data-coord="桃園區|全區|2022|中國國民黨">2022 桃園·藍</button>
          <button class="chip" data-coord="桃園區|全區|2022|民主進步黨">2022 桃園·綠</button>
        </div>
        <div class="kpi-strip" id="d3-kpis"></div>
      </div>

      <div class="split split-54-46">
        <div class="col">
          <div class="card grow">
            <div class="card-hd">
              <div class="card-title">107 場同黨空間分工 vs 票數均衡度<small>點擊圓點切換右側矩陣</small></div>
              <div class="legend"><span><i style="background:#1f5fbf"></i>國民黨</span><span><i style="background:#2f9e44"></i>民進黨</span></div>
            </div>
            <div class="svg-box" id="d3-scatter-box"><svg id="d3-scatter"></svg></div>
            <div class="foot-note">左區（負相關）＝地理責任區切票；右區（正相關）＝共享同一政黨大盤。CV 越低＝票數越均衡。</div>
          </div>
        </div>

        <div class="col">
          <div class="card grow">
            <div class="card-hd">
              <div class="card-title">同黨候選人兩兩村里相關矩陣<small id="d3-mat-title"></small></div>
              <select id="d3-race-sel" style="max-width:235px"></select>
            </div>
            <div class="svg-box" id="d3-mat-box"><svg id="d3-mat-svg"></svg></div>
            <div class="foot-note">深藍負值＝互不踩線切票；深紅正值＝重疊票倉／撞票。★＝當選，右側附得票率與同黨 φ_w。</div>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== TAB 4 ==================== -->
    <section class="panel" id="panel-dim4">
      <div class="toolbar">
        <div class="tb-group">
          <div class="seg" id="d4-sub">
            <button class="on" data-s="quad">A. 母雞四象限 + 明細</button>
            <button data-s="split">B. 歷屆市長 vs 議員分裂趨勢</button>
          </div>
          <span class="tb-group" id="d4-quad-ctrls">
            <select id="d4-grp"><option value="">全部地區</option><option value="台北市">台北市</option><option value="桃園區">桃園區</option></select>
            <select id="d4-year"><option value="">全部年份</option></select>
            <select id="d4-party"><option value="">藍綠合計</option><option value="中國國民黨">國民黨</option><option value="民主進步黨">民進黨</option></select>
            <label style="font-size:12px;display:inline-flex;align-items:center;gap:3px;cursor:pointer"><input type="checkbox" id="d4-elected">僅當選</label>
            <button class="chip" data-d4q="high">貼合母雞(≥0.7)</button>
            <button class="chip" data-d4q="neg">逆大盤(&lt;0)</button>
            <button class="chip" data-d4q="all">重設</button>
          </span>
          <span class="tb-group" id="d4-split-ctrls" style="display:none">
            <div class="seg" id="d4-split-grp">
              <button class="on" data-g="台北市">台北市（1994–2022）</button>
              <button data-g="桃園區">桃園區（2005–2022）</button>
            </div>
          </span>
        </div>
        <div class="kpi-strip" id="d4-kpis"></div>
      </div>

      <!-- 4A: Full-Height Quadrant Scatter + Linked Table -->
      <div class="split split-64-36" id="d4-view-quad">
        <div class="col">
          <div class="card grow">
            <div class="card-hd">
              <div class="card-title">母雞效應四象限：r_mayor × φ_within</div>
              <div class="legend"><span><i style="background:#1f5fbf"></i>國民黨</span><span><i style="background:#2f9e44"></i>民進黨</span></div>
            </div>
            <div class="svg-box" id="d4-quad-box"><svg id="d4-quad-svg"></svg></div>
            <div class="foot-note">右下＝純搭政黨大盤便車；左上＝在同黨市長弱勢里狂拿票的獨立地盤型。懸停／點擊與右側聯動。</div>
          </div>
        </div>
        <div class="col">
          <div class="card grow">
            <div class="card-hd">
              <div class="card-title">個體母雞相關清單<small>點表頭排序</small></div>
            </div>
            <div class="inspector" id="d4-insp">懸停或點擊任一點／列檢視與同黨市長大盤貼合度</div>
            <div class="tbl-scroll" style="margin-top:6px">
              <table id="d4-tbl">
                <thead><tr>
                  <th data-k="year">年</th><th class="l" data-k="name">候選人</th><th class="l" data-k="const">選區</th>
                  <th data-k="share">得票%</th><th data-k="r_mayor">母雞r</th><th data-k="phi_within">φ_w</th>
                </tr></thead>
                <tbody id="d4-tbody"></tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      <!-- 4B: Full-Height Ticket-Splitting Chart + Year Table -->
      <div class="split split-64-36" id="d4-view-split" style="display:none">
        <div class="col">
          <div class="card grow">
            <div class="card-hd">
              <div class="card-title">歷屆同日「市／縣長 vs 議員合計」得票率與分裂差<small>點擊年份點可切回該年四象限</small></div>
              <div class="legend">
                <span><i style="background:#1f5fbf"></i>國民黨（實線市長／虛線議員）</span>
                <span><i style="background:#2f9e44"></i>民進黨（實線市長／虛線議員）</span>
              </div>
            </div>
            <div class="svg-box" id="d4-split-box"><svg id="d4-split-svg"></svg></div>
            <div class="foot-note">註：2014 台北市民進黨未自提市長；2002 桃園縣議員與 2001 縣長非同日未列入。</div>
          </div>
        </div>
        <div class="col">
          <div class="card grow">
            <div class="card-hd"><div class="card-title">歷屆分裂投票明細表<small>點擊任一年跳至四象限</small></div></div>
            <div class="tbl-scroll">
              <table>
                <thead><tr><th>年份</th><th>藍市長/議員</th><th>藍差(pp)</th><th>藍里相關</th><th>綠市長/議員</th><th>綠差(pp)</th><th>綠里相關</th></tr></thead>
                <tbody id="d4-split-tbody"></tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== TAB 5 ==================== -->
    <section class="panel" id="panel-dim5">
      <div class="toolbar">
        <div class="tb-group">
          <select id="d5-const"><option value="">台北全部 6 選區</option></select>
          <select id="d5-year"><option value="">全部年份 (1994–2022)</option></select>
          <div class="seg" id="d5-band">
            <button class="on" data-b="all">全部 (φ≥15)</button>
            <button data-b="gt50">單區本命 (&gt;50%)</button>
            <button data-b="lt10">區內微觀 (&lt;10%)</button>
          </div>
        </div>
        <div class="kpi-strip" id="d5-kpis"></div>
      </div>

      <div class="split split-60-40">
        <div class="col">
          <div class="card grow">
            <div class="card-hd">
              <div class="card-title">台北雙區選區：φ_corr × 跨區 χ² 占比<small>懸停／點擊見底部雙區對比條</small></div>
              <span style="font-size:11px;color:#888">⚠ 桃園區／真 Moran's I 待補村里 GIS</span>
            </div>
            <div class="svg-box" id="d5-box"><svg id="d5-svg"></svg></div>
            <div id="d5-comp-wrap" style="flex:0 0 auto;margin-top:8px;padding-top:8px;border-top:1px solid #edf0f2">
              <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px">
                <b id="d5-comp-title">雙區實際得票 vs 選區基準對比</b>
                <span style="color:#666" id="d5-comp-sub"></span>
              </div>
              <div id="d5-comp-body"></div>
            </div>
          </div>
        </div>

        <div class="col">
          <div class="card grow">
            <div class="card-hd">
              <div class="card-title">雙區拆解明細<small>點擊表頭排序 · 與左圖聯動</small></div>
            </div>
            <div class="tbl-scroll">
              <table id="d5-tbl">
                <thead><tr>
                  <th data-k="year">年</th><th class="l" data-k="name">候選人</th><th class="l" data-k="const">選區</th>
                  <th data-k="phi_corr">φ_corr</th><th data-k="between_pct">跨區%</th><th class="l">雙區條</th>
                </tr></thead>
                <tbody id="d5-tbody"></tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </section>
  </main>

  <div id="tip"></div>

<script>
const D = __DATA__;
const SVGNS = "http://www.w3.org/2000/svg";
const PCOLOR = {
  "中國國民黨":"#1f5fbf","民主進步黨":"#2f9e44","親民黨":"#f5821f",
  "新黨":"#e0a800","台灣團結聯盟":"#1098ad","台灣國民黨":"#7950f2",
  "無黨團結聯盟":"#868e96","綠黨":"#66a80f","人民民主陣線":"#d6336c",
  "時代力量":"#d4b106","台灣民眾黨":"#12b3a8","台灣基進":"#5f3dc4",
  "小民參政歐巴桑聯盟":"#f06595","無黨籍":"#6b7280"
};
const hashHue = s => { let h = 0; for (const ch of s) h = (h * 31 + ch.codePointAt(0)) % 360; return h; };
const pcol = p => PCOLOR[p] || `hsl(${hashHue(p)},55%,48%)`;
const fmt = n => n == null ? "—" : Number(n).toLocaleString("en-US");
const el = (t, a = {}, txt = null) => {
  const n = document.createElementNS(SVGNS, t);
  for (const [k, v] of Object.entries(a)) n.setAttribute(k, v);
  if (txt !== null) n.textContent = txt;
  return n;
};

/** Measure exact CSS pixel box of an .svg-box and configure SVG viewBox 1:1 (zero shrinking!) */
function sizeSvg(boxId, svgId, minW = 480, minH = 320) {
  const box = document.getElementById(boxId);
  const svg = document.getElementById(svgId);
  const W = Math.max(minW, Math.floor(box.clientWidth || minW));
  const H = Math.max(minH, Math.floor(box.clientHeight || minH));
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.innerHTML = "";
  return { svg, W, H };
}

const HELP_TEXT = {
  dim1: "<b>光譜升級與同黨校正：</b>修正全區 φ_corr = φ_raw/(1-p) 消除高票候選人的單邊卡方低估；同黨 φ_within 改以「同黨各里合計票」為基準，剝離政黨地理底盤。切換「偏移箭矢」可見新黨（如 1994 中正萬華）向左暴跌露出的空氣票本質。切到「28年退潮趨勢」可看台北與桃園長期變化。",
  dim2: "<b>生命周期與地盤繼承：</b>子頁 A 呈現 103 位連選 ≥3 屆候選人的演變軌跡（相鄰兩屆自相關中位 r=0.860）；子頁 B 呈現純靠村里得票向量自動檢出的 29 對交棒關係（r≥0.75），含 2 組中選會原表同人異字清洗線索。",
  dim3: "<b>同黨配票博弈：</b>涵蓋同黨提名 ≥3 位非炮灰候選人的 107 個藍綠場次。左圖橫軸為同黨兩兩村里相關 r（負＝地理責任區切票，正＝共享政黨大盤），縱軸為票數變異係數 CV（越低越均衡）。點左圖任一點，右側立刻呈現該場次 N×N 兩兩相關熱力矩陣。",
  dim4: "<b>分裂投票與母雞效應：</b>對齊 53 場同日市／縣長與議員選舉（2002 桃園縣議員與 2001 縣長非同日未列入）。子頁 A 為母雞效應四象限與雙向聯動清單；子頁 B 為歷屆市長 vs 議員分裂趨勢。",
  dim5: "<b>空間結構分解：</b>將台北 6 個雙行政區選區 551 人次高集中度候選人（φ_corr≥15）的 χ² 拆分為「跨區失衡」與「區內里級波動」。僅 6.4% 為單區本命主導（>50%），近 40% 兩區比例接近大盤但區內村里尖銳集中。註：真 Moran's I 需外部村里邊界 GIS 資料。"
};

const tip = document.getElementById("tip");
function bindTip(node, htmlFn) {
  node.style.cursor = "pointer";
  node.addEventListener("mouseenter", e => { tip.innerHTML = htmlFn(); tip.style.display = "block"; moveTip(e); });
  node.addEventListener("mousemove", moveTip);
  node.addEventListener("mouseleave", () => { tip.style.display = "none"; });
}
function moveTip(e) {
  const pad = 14;
  let x = e.clientX + pad, y = e.clientY + pad;
  if (x + 300 > window.innerWidth) x = e.clientX - 300 - pad;
  if (y + 150 > window.innerHeight) y = e.clientY - 140;
  tip.style.left = x + "px"; tip.style.top = y + "px";
}
function tryPlaceLabel(svg, placed, text, x, y, anchor, fill, fontSize = 12) {
  const w = text.length * fontSize + 6, h = fontSize + 3;
  const x0 = anchor === "end" ? x - w : x;
  if (placed.some(b => !(x0 + w < b.x || x0 > b.x + b.w || y - h > b.y || y < b.y - b.h))) return;
  placed.push({ x: x0, y, w, h });
  svg.appendChild(el("text", { x, y, "text-anchor": anchor, "font-size": fontSize, fill, "pointer-events": "none" }, text));
}

// ==================== TABS + RESIZE RE-RENDER ====================
let activeTab = "dim1";
const tabInited = {};
const helpBtn = document.getElementById("btn-help");
const helpDrawer = document.getElementById("help-drawer");
helpBtn.onclick = () => {
  const open = !helpDrawer.classList.contains("open");
  helpDrawer.classList.toggle("open", open);
  helpBtn.classList.toggle("on", open);
  helpDrawer.innerHTML = HELP_TEXT[activeTab];
  requestAnimationFrame(rerenderActive);
};

function rerenderActive() {
  if (activeTab === "dim1") { d1Sub === "scatter" ? renderDim1Scatter() : renderDim1Trend(); }
  if (activeTab === "dim2") { if (d2Sub === "traj") renderDim2Traj(); }
  if (activeTab === "dim3") { renderDim3Scatter(); renderDim3Matrix(); }
  if (activeTab === "dim4") { d4Sub === "quad" ? renderDim4Quad() : renderDim4Split(); }
  if (activeTab === "dim5") { renderDim5(); }
}
let resizeTimer = null;
window.addEventListener("resize", () => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(rerenderActive, 80);
});

function openTab(id) {
  activeTab = id;
  document.querySelectorAll(".tab").forEach(b => b.classList.toggle("on", b.dataset.tab === id));
  document.querySelectorAll(".panel").forEach(p => p.classList.toggle("on", p.id === "panel-" + id));
  helpDrawer.innerHTML = HELP_TEXT[id];
  history.replaceState(null, "", "#" + id);
  if (!tabInited[id]) {
    tabInited[id] = true;
    requestAnimationFrame(() => {
      if (id === "dim1") initDim1();
      if (id === "dim2") initDim2();
      if (id === "dim3") initDim3();
      if (id === "dim4") initDim4();
      if (id === "dim5") initDim5();
    });
  } else {
    requestAnimationFrame(rerenderActive);
  }
}
document.querySelectorAll(".tab").forEach(b => b.onclick = () => openTab(b.dataset.tab));

// ==================== TAB 1 ====================
let d1Sub = "scatter", d1Area = "台北市", d1Const = "", d1Year = 2022, d1Mode = "corr", d1TrendGrp = "台北市";
let d1Sort = { k: "phi_corr", asc: false }, d1HighlightSeq = null, d1SvgNodes = {};

function initDim1() {
  const sArea = document.getElementById("d1-area");
  const sConst = document.getElementById("d1-const");
  Object.keys(D.areas).forEach(a => sArea.appendChild(new Option(a, a)));
  function fillConst() {
    sConst.innerHTML = "";
    const keys = Object.keys(D.areas[d1Area].constituencies).sort();
    keys.forEach(c => sConst.appendChild(new Option(c, c)));
    if (!keys.includes(d1Const)) d1Const = keys[0];
    sConst.value = d1Const;
  }
  document.querySelectorAll("#d1-sub button").forEach(b => {
    b.onclick = () => switchD1Sub(b.dataset.s);
  });
  sArea.onchange = () => { d1Area = sArea.value; d1HighlightSeq = null; fillConst(); pickValidYear(); renderDim1(); };
  sConst.onchange = () => { d1Const = sConst.value; d1HighlightSeq = null; pickValidYear(); renderDim1(); };
  document.querySelectorAll("#d1-mode button").forEach(b => {
    b.onclick = () => {
      d1Mode = b.dataset.m;
      document.querySelectorAll("#d1-mode button").forEach(x => x.classList.toggle("on", x === b));
      renderDim1Scatter();
    };
  });
  document.getElementById("d1-jump").onchange = e => {
    if (!e.target.value) return;
    const [a, c, y, m] = e.target.value.split("|");
    d1Area = a; sArea.value = a; fillConst();
    d1Const = c; sConst.value = c; d1Year = Number(y); d1Mode = m; d1HighlightSeq = null;
    document.querySelectorAll("#d1-mode button").forEach(x => x.classList.toggle("on", x.dataset.m === m));
    e.target.value = "";
    switchD1Sub("scatter");
    renderDim1();
  };
  document.querySelectorAll("#d1-trend-grp button").forEach(b => {
    b.onclick = () => {
      d1TrendGrp = b.dataset.g;
      document.querySelectorAll("#d1-trend-grp button").forEach(x => x.classList.toggle("on", x === b));
      renderDim1Trend();
    };
  });
  document.querySelectorAll("#d1-tbl th[data-k]").forEach(th => {
    th.onclick = () => {
      const k = th.dataset.k;
      d1Sort = { k, asc: d1Sort.k === k ? !d1Sort.asc : false };
      renderDim1Table();
    };
  });
  fillConst(); pickValidYear(); renderDim1();
}

function switchD1Sub(sub) {
  d1Sub = sub;
  document.querySelectorAll("#d1-sub button").forEach(x => x.classList.toggle("on", x.dataset.s === sub));
  const isSc = sub === "scatter";
  document.getElementById("d1-view-scatter").style.display = isSc ? "grid" : "none";
  document.getElementById("d1-view-trend").style.display = isSc ? "none" : "grid";
  document.getElementById("d1-scatter-ctrls").style.display = isSc ? "flex" : "none";
  document.getElementById("d1-scatter-modes").style.display = isSc ? "flex" : "none";
  document.getElementById("d1-trend-ctrls").style.display = isSc ? "none" : "flex";
  requestAnimationFrame(() => { isSc ? renderDim1Scatter() : renderDim1Trend(); });
}

function pickValidYear() {
  const ys = D.areas[d1Area].constituencies[d1Const].years.map(x => x.year);
  if (!ys.includes(d1Year)) d1Year = ys[ys.length - 1];
}
function getD1Rec() {
  return D.areas[d1Area].constituencies[d1Const].years.find(x => x.year === d1Year);
}

function setD1Focus(c, scrollRow = false) {
  d1HighlightSeq = c ? c.seq : null;
  if (c) {
    const ratio = (c.phi_within != null && c.phi_corr > 0) ? (c.phi_within / c.phi_corr).toFixed(2) + "x" : "—";
    document.getElementById("d1-insp").innerHTML = `
      <div><span class="dot" style="background:${pcol(c.party)}"></span><b>${c.name}</b>（${c.party}）${c.elected ? '<span class="tag tag-won">當選</span>' : ''} · ${fmt(c.votes)}票 (${c.share}%)</div>
      <div>φ_corr <span class="hl">${c.phi_corr}</span> → φ_within <b style="color:#7048e8">${c.phi_within ?? "—"}</b> (${ratio}) ｜ 母雞r <b>${c.r_mayor ?? "—"}</b> ｜ 最強里：${c.best_village}</div>
    `;
  }
  document.querySelectorAll("#d1-tbody tr").forEach(tr => {
    const on = c && tr.dataset.seq === c.seq;
    tr.classList.toggle("row-hi", !!on);
    if (on && scrollRow) tr.scrollIntoView({ block: "nearest", behavior: "smooth" });
  });
  const old = document.getElementById("d1-focus-ring");
  if (old) old.remove();
  if (c && d1SvgNodes[c.seq]) {
    const { cx, cy } = d1SvgNodes[c.seq];
    document.getElementById("d1-chart").appendChild(el("circle", {
      id: "d1-focus-ring", cx, cy, r: 16, fill: "none", stroke: "#e8590c",
      "stroke-width": 2.6, "stroke-dasharray": "4 2", "pointer-events": "none"
    }));
  }
}

function renderDim1() {
  const yrs = D.areas[d1Area].constituencies[d1Const].years;
  const pills = document.getElementById("d1-pills");
  pills.innerHTML = "";
  yrs.forEach(y => {
    const b = document.createElement("button");
    b.className = "pill" + (y.year === d1Year ? " on" : "");
    b.textContent = y.year;
    b.onclick = () => { d1Year = y.year; d1HighlightSeq = null; renderDim1(); };
    pills.appendChild(b);
  });
  renderDim1Scatter();
  renderDim1Table();
}

function renderDim1Scatter() {
  const rec = getD1Rec();
  const nonSmall = rec.candidates.filter(c => !c.small);
  const wList = nonSmall.filter(c => c.phi_within != null);
  const medC = nonSmall.length ? nonSmall.map(c => c.phi_corr).sort((a,b)=>a-b)[Math.floor(nonSmall.length/2)] : 0;
  const medW = wList.length ? wList.map(c => c.phi_within).sort((a,b)=>a-b)[Math.floor(wList.length/2)] : null;
  document.getElementById("d1-title").textContent = `${d1Area} · ${d1Const} · ${d1Year}`;
  document.getElementById("d1-kpis").innerHTML = `
    <span class="kpi-pill">候選/當選<b>${rec.n_cands}/${rec.n_elected}</b></span>
    <span class="kpi-pill">單位<b>${rec.n_villages}里</b></span>
    <span class="kpi-pill">中位 φ_corr<b>${medC.toFixed(1)}</b></span>
    <span class="kpi-pill">中位 φ_w<b class="pur">${medW != null ? medW.toFixed(1) : "—"}</b></span>
  `;

  const pVotes = {};
  rec.candidates.forEach(c => { pVotes[c.party] = (pVotes[c.party] || 0) + c.votes; });
  const pList = Object.entries(pVotes).sort((a,b)=>b[1]-a[1]).slice(0, 7).map(x=>x[0]);
  document.getElementById("d1-legend").innerHTML =
    pList.map(p => `<span><i style="background:${pcol(p)}"></i>${p.replace("中國","").replace("民主","")}</span>`).join("") +
    `<span><i class="hollow"></i>炮灰</span>`;

  const { svg, W, H } = sizeSvg("d1-chart-box", "d1-chart");
  d1SvgNodes = {};
  const L = 56, R = W - 24, T = 22, B = H - 44;
  const maxPhi = Math.max(D.domain.phi_max, 450);
  const maxShare = Math.max(20, Math.ceil(Math.max(...rec.candidates.map(c => c.share), 14) * 1.12));
  const xOf = phi => L + (Math.log(Math.max(1, phi)) / Math.log(maxPhi)) * (R - L);
  const yOf = sh => B - (sh / maxShare) * (B - T);

  // Subtle zone guides (only in corr/within)
  [1, 2, 5, 8, 15, 30, 50, 100, 200, 400].filter(v => v <= maxPhi).forEach(v => {
    const x = xOf(v);
    svg.appendChild(el("line", { x1: x, y1: T, x2: x, y2: B, stroke: "#eef0f3" }));
    svg.appendChild(el("text", { x, y: B + 17, "text-anchor": "middle", "font-size": 11.5, fill: "#777" }, v));
  });
  for (let s = 0; s <= maxShare; s += (maxShare > 24 ? 5 : 4)) {
    const y = yOf(s);
    svg.appendChild(el("line", { x1: L, y1: y, x2: R, y2: y, stroke: "#eef0f3" }));
    svg.appendChild(el("text", { x: L - 8, y: y + 4, "text-anchor": "end", "font-size": 11.5, fill: "#777" }, s + "%"));
  }
  svg.appendChild(el("line", { x1: L, y1: B, x2: R, y2: B, stroke: "#bbb" }));
  svg.appendChild(el("line", { x1: L, y1: T, x2: L, y2: B, stroke: "#bbb" }));
  svg.appendChild(el("text", { x: (L + R) / 2, y: H - 8, "text-anchor": "middle", "font-size": 12.5, fill: "#444" },
    d1Mode === "within" ? "同黨校正地盤指數 φ_within（對數刻度）" :
    d1Mode === "shift" ? "偏移箭矢：空心端 φ_corr → 實心端 φ_within（對數，左移＝政黨結構錯覺）" :
    "修正全區地盤指數 φ_corr（對數刻度，1＝全區均勻，越大越集中）"));
  svg.appendChild(el("text", { x: 16, y: (T + B) / 2, "text-anchor": "middle", "font-size": 12.5, fill: "#444", transform: `rotate(-90 16 ${(T + B) / 2})` }, "得票率 (%)"));

  const elShares = rec.candidates.filter(c => c.elected).map(c => c.share);
  if (elShares.length) {
    const minEl = Math.min(...elShares), yt = yOf(minEl);
    svg.appendChild(el("line", { x1: L, y1: yt, x2: R, y2: yt, stroke: "#e8590c", "stroke-dasharray": "6 4", "stroke-width": 1.4 }));
    svg.appendChild(el("text", { x: R - 4, y: yt - 6, "text-anchor": "end", "font-size": 11.5, fill: "#e8590c", "font-weight": 600 }, `當選門檻 ${minEl.toFixed(2)}%`));
  }
  const medShow = d1Mode === "within" ? medW : medC;
  if (medShow) {
    const xm = xOf(medShow);
    svg.appendChild(el("line", { x1: xm, y1: T, x2: xm, y2: B, stroke: "#7048e8", "stroke-dasharray": "4 4", "stroke-width": 1.3, opacity: 0.75 }));
    svg.appendChild(el("text", { x: xm + 5, y: T + 13, "font-size": 11.5, fill: "#7048e8", "font-weight": 600 }, `中位數 ${medShow.toFixed(1)}`));
  }

  const placed = [];
  rec.candidates.slice().sort((a, b) => b.votes - a.votes).forEach(c => {
    const col = pcol(c.party);
    const y = yOf(c.share);
    const rad = Math.max(5, Math.min(13, Math.sqrt(c.votes) / 16));
    if (d1Mode === "shift") {
      if (c.small || c.phi_within == null) {
        const x = xOf(c.phi_corr);
        const dot = el("circle", { cx: x, cy: y, r: 4, fill: "#fff", stroke: "#c5cad1", "stroke-width": 1.2 });
        d1SvgNodes[c.seq] = { cx: x, cy: y };
        dot.addEventListener("mouseenter", () => setD1Focus(c, true));
        bindTip(dot, () => tipHtmlD1(c));
        svg.appendChild(dot);
        return;
      }
      const x1 = xOf(c.phi_corr), x2 = xOf(c.phi_within), isLeft = x2 < x1;
      svg.appendChild(el("line", { x1, y1: y, x2, y2: y, stroke: col, "stroke-width": 2.4, opacity: 0.75 }));
      const o = el("circle", { cx: x1, cy: y, r: 4.2, fill: "#fff", stroke: col, "stroke-width": 1.7 });
      const pt = el("circle", { cx: x2, cy: y, r: rad * 0.8, fill: col, stroke: "#fff", "stroke-width": 1.3 });
      d1SvgNodes[c.seq] = { cx: x2, cy: y };
      [o, pt].forEach(n => {
        n.addEventListener("mouseenter", () => setD1Focus(c, true));
        bindTip(n, () => tipHtmlD1(c));
      });
      svg.appendChild(o); svg.appendChild(pt);
      if (Math.abs(x2 - x1) > 30 || c.share >= 6) {
        tryPlaceLabel(svg, placed, c.name, isLeft ? x2 - rad - 4 : x2 + rad + 4, y + 4, isLeft ? "end" : "start", col, 12);
      }
    } else {
      const val = d1Mode === "within" ? c.phi_within : c.phi_corr;
      if (d1Mode === "within" && val == null) return;
      const x = xOf(val);
      const pt = el("circle", {
        cx: x, cy: y, r: c.small ? 4.2 : rad,
        fill: c.small ? "#fff" : col, "fill-opacity": c.small ? 1 : 0.86,
        stroke: c.small ? "#adb5bd" : (c.elected ? "#111" : "#fff"), "stroke-width": c.elected ? 1.6 : 1.1
      });
      d1SvgNodes[c.seq] = { cx: x, cy: y };
      pt.addEventListener("mouseenter", () => setD1Focus(c, true));
      bindTip(pt, () => tipHtmlD1(c));
      svg.appendChild(pt);
      if (!c.small) tryPlaceLabel(svg, placed, c.name, x + rad + 4, y + 4, "start", "#222", 12);
    }
  });

  document.getElementById("d1-note").textContent =
    d1Mode === "shift" ? "空心點=φ_corr，實心點=φ_within；大幅左移＝原本高 φ 來自政黨結構而非個人地盤。" :
    d1Mode === "within" ? "同黨校正僅繪製同黨 ≥2 名非炮灰參選人；黑邊＝當選。點選右表任一列可即時定位。" :
    "黑邊圓點＝當選；氣泡大小＝得票數。懸停或點擊右側明細列，左圖同步定位。";

  const focusCand = rec.candidates.find(c => c.seq === d1HighlightSeq) || nonSmall[0];
  if (focusCand) setD1Focus(focusCand, false);
}

function tipHtmlD1(c) {
  const ratio = (c.phi_within != null && c.phi_corr > 0) ? (c.phi_within / c.phi_corr).toFixed(2) + "x" : "—";
  return `<b>${c.name}</b>（${c.party}）${c.elected ? " [當選]" : ""}<br>` +
    `得票 ${fmt(c.votes)} (${c.share}%)｜覆蓋 ${c.coverage}%<br>` +
    `φ_corr <b>${c.phi_corr}</b> → φ_within <b>${c.phi_within ?? "—"}</b> (${ratio})<br>` +
    `母雞 r：${c.r_mayor ?? "—"}｜最強里：${c.best_village}`;
}

function renderDim1Table() {
  const rec = getD1Rec();
  const rows = rec.candidates.map(c => ({
    ...c,
    ratio: (c.phi_within != null && c.phi_corr > 0) ? +(c.phi_within / c.phi_corr).toFixed(2) : null
  }));
  const { k, asc } = d1Sort;
  rows.sort((a, b) => {
    const va = a[k], vb = b[k];
    if (va == null && vb == null) return 0;
    if (va == null) return 1; if (vb == null) return -1;
    if (typeof va === "string") return asc ? va.localeCompare(vb, "zh-Hant") : vb.localeCompare(va, "zh-Hant");
    return asc ? va - vb : vb - va;
  });
  const tb = document.getElementById("d1-tbody");
  tb.innerHTML = "";
  rows.forEach((c, idx) => {
    const tr = document.createElement("tr");
    tr.className = "row-link" + (c.seq === d1HighlightSeq ? " row-hi" : "");
    tr.dataset.seq = c.seq;
    tr.innerHTML = `
      <td style="color:#999">${idx + 1}</td>
      <td class="l"><span class="dot" style="background:${pcol(c.party)}"></span><b>${c.name}</b>${c.elected ? '<span class="tag tag-won">當</span>' : ''}${c.small ? '<span class="tag tag-st">炮</span>' : ''}</td>
      <td>${c.share.toFixed(1)}%</td>
      <td class="num-hi">${c.phi_corr.toFixed(1)}</td>
      <td class="${c.phi_within != null && c.phi_within < c.phi_corr * 0.4 ? 'num-lo' : ''}">${c.phi_within != null ? c.phi_within.toFixed(1) : "—"}</td>
      <td>${c.ratio != null ? c.ratio.toFixed(2) + "x" : "—"}</td>
      <td>${c.r_mayor != null ? (c.r_mayor > 0 ? "+" : "") + c.r_mayor.toFixed(2) : "—"}</td>
    `;
    tr.onmouseenter = () => setD1Focus(c, false);
    tr.onclick = () => setD1Focus(c, false);
    tb.appendChild(tr);
  });
}

function renderDim1Trend() {
  document.getElementById("d1-trend-title").innerHTML = `${d1TrendGrp} 歷屆中位數 φ 退潮趨勢<small>點擊年份點可直接切回該屆光譜</small>`;
  const arr = D.macro_trends[d1TrendGrp];
  const { svg, W, H } = sizeSvg("d1-trend-box", "d1-trend-svg");
  const L = 56, R = W - 28, T = 26, B = H - 44;
  const maxY = Math.ceil(Math.max(...arr.flatMap(d => [d.med_corr || 0, d.med_within || 0, d.kmt_pphi || 0, d.dpp_pphi || 0])) / 15) * 15 + 10;
  const xOf = i => L + (i / Math.max(1, arr.length - 1)) * (R - L);
  const yOf = v => B - (v / maxY) * (B - T);

  for (let g = 0; g <= maxY; g += 20) {
    const y = yOf(g);
    svg.appendChild(el("line", { x1: L, y1: y, x2: R, y2: y, stroke: "#eef0f3" }));
    svg.appendChild(el("text", { x: L - 8, y: y + 4, "text-anchor": "end", "font-size": 11.5, fill: "#777" }, g));
  }
  arr.forEach((d, i) => {
    svg.appendChild(el("text", { x: xOf(i), y: B + 20, "text-anchor": "middle", "font-size": 12.5, fill: "#333", "font-weight": 600 }, d.year));
  });
  const jumpToYear = yr => {
    d1Area = d1TrendGrp;
    document.getElementById("d1-area").value = d1TrendGrp;
    const sConst = document.getElementById("d1-const");
    sConst.innerHTML = "";
    const keys = Object.keys(D.areas[d1Area].constituencies).sort();
    keys.forEach(c => sConst.appendChild(new Option(c, c)));
    d1Const = keys[0]; sConst.value = d1Const; d1Year = yr; d1HighlightSeq = null;
    switchD1Sub("scatter"); renderDim1();
  };
  [
    { key: "kmt_pphi", color: "#1f5fbf", dash: "5 4", w: 2, label: "國民黨整體 φ" },
    { key: "dpp_pphi", color: "#2f9e44", dash: "5 4", w: 2, label: "民進黨整體 φ" },
    { key: "med_within", color: "#7048e8", dash: "", w: 3, label: "同黨校正中位 φ_within" },
    { key: "med_corr", color: "#e8590c", dash: "", w: 3.4, label: "全區中位 φ_corr" },
  ].forEach(s => {
    const pts = arr.map((d, i) => d[s.key] != null ? [xOf(i), yOf(d[s.key]), d] : null).filter(Boolean);
    if (pts.length > 1) {
      svg.appendChild(el("polyline", { points: pts.map(p => p[0].toFixed(1) + "," + p[1].toFixed(1)).join(" "), fill: "none", stroke: s.color, "stroke-width": s.w, "stroke-dasharray": s.dash }));
    }
    pts.forEach(([x, y, d]) => {
      const c = el("circle", { cx: x, cy: y, r: s.dash ? 4.5 : 6, fill: s.color, stroke: "#fff", "stroke-width": 1.5 });
      bindTip(c, () => `<b>${d1TrendGrp} ${d.year}</b>（非炮灰 ${d.n} 人）<br>${s.label}：<b>${d[s.key]}</b>（點擊跳回該屆光譜）`);
      c.onclick = () => jumpToYear(d.year);
      svg.appendChild(c);
      if (!s.dash) {
        svg.appendChild(el("text", { x, y: y + (s.key === "med_corr" ? -11 : 18), "text-anchor": "middle", "font-size": 11.5, fill: s.color, "font-weight": 700, "pointer-events": "none" }, d[s.key]));
      }
    });
  });

  const tb = document.getElementById("d1-trend-tbody");
  tb.innerHTML = "";
  arr.forEach(d => {
    const tr = document.createElement("tr");
    tr.className = "row-link";
    tr.innerHTML = `<td><b>${d.year}</b></td><td>${d.n}</td><td class="num-hi">${d.med_corr}</td><td style="color:#7048e8;font-weight:700">${d.med_within}</td><td>${d.kmt_pphi ?? "—"}</td><td>${d.dpp_pphi ?? "—"}</td>`;
    tr.onclick = () => jumpToYear(d.year);
    tb.appendChild(tr);
  });
}

// ==================== TAB 2 ====================
let d2Sub = "traj", d2Selected = null, d2InhSel = null;
function initDim2() {
  const s = D.summary;
  const up = D.trajectories.filter(t => t.trend === "扎根化").length;
  const dn = D.trajectories.filter(t => t.trend === "全區化/稀釋").length;
  document.getElementById("d2-kpis").innerHTML = `
    <span class="kpi-pill">連選≥3屆<b>${s.n_trajectories}位</b></span>
    <span class="kpi-pill">自相關<b class="pur">r=${s.med_self_r}</b></span>
    <span class="kpi-pill">演變<b>${up}扎根/${dn}稀釋</b></span>
    <span class="kpi-pill">地盤繼承<b class="dpp">${s.n_inheritances}對</b></span>
  `;
  document.querySelectorAll("#d2-sub button").forEach(b => {
    b.onclick = () => {
      d2Sub = b.dataset.s;
      document.querySelectorAll("#d2-sub button").forEach(x => x.classList.toggle("on", x === b));
      document.getElementById("d2-view-traj").style.display = d2Sub === "traj" ? "grid" : "none";
      document.getElementById("d2-view-inh").style.display = d2Sub === "inh" ? "grid" : "none";
      document.getElementById("d2-traj-chips").style.display = d2Sub === "traj" ? "flex" : "none";
      if (d2Sub === "traj") requestAnimationFrame(renderDim2Traj);
    };
  });
  d2Selected = D.trajectories.find(t => t.name === "萬美玲") || D.trajectories[0];
  d2InhSel = D.inheritances[0];
  document.querySelectorAll("[data-traj]").forEach(b => {
    b.onclick = () => {
      const hit = D.trajectories.find(t => t.name === b.dataset.traj);
      if (hit) { d2Selected = hit; renderDim2Traj(); renderDim2List(); }
    };
  });
  ["d2-filter-grp", "d2-filter-trend", "d2-search"].forEach(id => { document.getElementById(id).oninput = renderDim2List; });
  ["d2-inh-grp", "d2-inh-kind"].forEach(id => { document.getElementById(id).onchange = renderDim2Inh; });
  renderDim2Traj(); renderDim2List(); renderDim2Inh(); renderDim2InhDetail();
}

function renderDim2Traj() {
  const t = d2Selected; if (!t) return;
  document.getElementById("d2-traj-sub").textContent = `${t.name}（${t.party}）· ${t.grp} ${t.const}`;
  document.getElementById("d2-term-summary").textContent = `${t.n_runs}屆 · 末/首φ=${t.ratio}x (${t.trend}) · r=${t.mean_self_r ?? "—"}`;
  const { svg, W, H } = sizeSvg("d2-traj-box", "d2-traj-svg");
  const L = 54, R = W - 26, T = 26, B = H - 44;
  const maxPhi = Math.max(120, Math.ceil(Math.max(...t.points.map(p => p.phi_corr)) * 1.3));
  const maxSh = Math.max(16, Math.ceil(Math.max(...t.points.map(p => p.share)) * 1.25));
  const xOf = phi => L + (Math.log(Math.max(1, phi)) / Math.log(maxPhi)) * (R - L);
  const yOf = sh => B - (sh / maxSh) * (B - T);

  const defs = el("defs");
  const mk = el("marker", { id: "arr2", viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse" });
  mk.appendChild(el("path", { d: "M 0 1 L 10 5 L 0 9 z", fill: "#e8590c" }));
  defs.appendChild(mk); svg.appendChild(defs);

  [1, 3, 8, 15, 30, 50, 100, 200, 400].filter(v => v <= maxPhi).forEach(v => {
    const x = xOf(v);
    svg.appendChild(el("line", { x1: x, y1: T, x2: x, y2: B, stroke: "#eef0f3" }));
    svg.appendChild(el("text", { x, y: B + 17, "text-anchor": "middle", "font-size": 11.5, fill: "#777" }, v));
  });
  for (let s = 0; s <= maxSh; s += 4) {
    const y = yOf(s);
    svg.appendChild(el("line", { x1: L, y1: y, x2: R, y2: y, stroke: "#eef0f3" }));
    svg.appendChild(el("text", { x: L - 8, y: y + 4, "text-anchor": "end", "font-size": 11.5, fill: "#777" }, s + "%"));
  }
  svg.appendChild(el("line", { x1: L, y1: B, x2: R, y2: B, stroke: "#bbb" }));
  svg.appendChild(el("line", { x1: L, y1: T, x2: L, y2: B, stroke: "#bbb" }));
  svg.appendChild(el("text", { x: (L + R) / 2, y: H - 8, "text-anchor": "middle", "font-size": 12, fill: "#444" }, "修正地盤指數 φ_corr（對數刻度，箭矢：首屆 → 末屆，空心＝落選）"));
  svg.appendChild(el("text", { x: 15, y: (T + B) / 2, "text-anchor": "middle", "font-size": 12, fill: "#444", transform: `rotate(-90 15 ${(T + B) / 2})` }, "得票率 (%)"));

  for (let i = 0; i < t.points.length - 1; i++) {
    const a = t.points[i], b = t.points[i + 1];
    const x1 = xOf(a.phi_corr), y1 = yOf(a.share), x2 = xOf(b.phi_corr), y2 = yOf(b.share);
    const dx = x2 - x1, dy = y2 - y1, dist = Math.hypot(dx, dy) || 1, sh = Math.min(12, dist * 0.25);
    svg.appendChild(el("line", { x1, y1, x2: x2 - (dx / dist) * sh, y2: y2 - (dy / dist) * sh, stroke: "#e8590c", "stroke-width": 2.6, "marker-end": "url(#arr2)" }));
  }
  t.points.forEach((p, idx) => {
    const x = xOf(p.phi_corr), y = yOf(p.share), col = pcol(p.party);
    const c = el("circle", { cx: x, cy: y, r: idx === t.points.length - 1 ? 9 : 7, fill: p.elected ? col : "#fff", stroke: col, "stroke-width": 2.6 });
    bindTip(c, () => `<b>${t.name} · ${p.year}</b>（${p.party}）${p.elected ? " [當選]" : " [落選]"}<br>得票 ${fmt(p.votes)} (${p.share}%)<br>φ_corr <b>${p.phi_corr}</b>｜φ_within ${p.phi_within ?? "—"}`);
    svg.appendChild(c);
    svg.appendChild(el("text", { x, y: y - 12, "text-anchor": "middle", "font-size": 12, "font-weight": 700, fill: "#222" }, p.year));
  });

  document.getElementById("d2-term-strip").innerHTML = t.points.map(p => `
    <div class="term-box">
      <div><b>${p.year}</b> ${p.elected ? '<span class="tag tag-won">當選</span>' : '<span class="tag tag-st">落選</span>'}</div>
      <div>票率 <b>${p.share.toFixed(1)}%</b> (${fmt(p.votes)})</div>
      <div>φ <b class="num-hi">${p.phi_corr}</b> / φw ${p.phi_within ?? "—"}</div>
    </div>`).join("");
}

function renderDim2List() {
  const fg = document.getElementById("d2-filter-grp").value;
  const ft = document.getElementById("d2-filter-trend").value;
  const q = document.getElementById("d2-search").value.trim();
  const list = D.trajectories.filter(t => (!fg || t.grp === fg) && (!ft || t.trend === ft) && (!q || t.name.includes(q)));
  const tb = document.getElementById("d2-traj-tbody");
  tb.innerHTML = "";
  list.forEach(t => {
    const tr = document.createElement("tr");
    tr.className = "row-link" + (d2Selected && d2Selected.name === t.name && d2Selected.const === t.const ? " row-hi" : "");
    const tagCls = t.trend === "扎根化" ? "tag-up" : (t.trend === "全區化/稀釋" ? "tag-dn" : "tag-st");
    tr.innerHTML = `
      <td class="l"><span class="dot" style="background:${pcol(t.party)}"></span><b>${t.name}</b></td>
      <td class="l" style="color:#666">${t.grp === "桃園區" ? "桃園" : t.const.slice(0, 4)}</td>
      <td>${t.n_runs}</td>
      <td>${t.points[0].phi_corr.toFixed(0)}→${t.points[t.points.length - 1].phi_corr.toFixed(0)}</td>
      <td><b>${t.ratio.toFixed(2)}x</b></td>
      <td>${t.mean_self_r != null ? t.mean_self_r.toFixed(2) : "—"}</td>
      <td class="l"><span class="tag ${tagCls}">${t.trend.slice(0, 3)}</span></td>
    `;
    tr.onclick = () => { d2Selected = t; renderDim2Traj(); renderDim2List(); };
    tb.appendChild(tr);
  });
}

function renderDim2Inh() {
  const fg = document.getElementById("d2-inh-grp").value;
  const fk = document.getElementById("d2-inh-kind").value;
  const list = D.inheritances.filter(x => (!fg || x.grp === fg) && (!fk || x.kind === fk));
  const tb = document.getElementById("d2-inh-tbody");
  tb.innerHTML = "";
  if (list.length && !list.includes(d2InhSel)) d2InhSel = list[0];
  list.forEach(x => {
    const tr = document.createElement("tr");
    tr.className = "row-link" + (x === d2InhSel ? " row-hi" : "");
    const cls = x.kind === "疑似同人異字" ? "tag-typo" : (x.kind === "同姓接棒/家族" ? "tag-fam" : (x.kind === "同黨地盤承接" ? "tag-pty" : "tag-st"));
    tr.innerHTML = `
      <td class="num-hi">${x.r.toFixed(3)}</td>
      <td class="l">${x.grp === "桃園區" ? "桃園" : x.const.slice(0, 4)}</td>
      <td class="l"><span class="dot" style="background:${pcol(x.out_party)}"></span>${x.y1} <b>${x.out_name}</b></td>
      <td class="l"><span class="dot" style="background:${pcol(x.in_party)}"></span>${x.y2} <b>${x.in_name}</b>${x.in_elected ? '<span class="tag tag-won">當</span>' : ''}</td>
      <td class="l"><span class="tag ${cls}">${x.kind}</span></td>
    `;
    tr.onclick = () => { d2InhSel = x; renderDim2Inh(); renderDim2InhDetail(); };
    tb.appendChild(tr);
  });
  renderDim2InhDetail();
}

function renderDim2InhDetail() {
  const box = document.getElementById("d2-inh-detail");
  const x = d2InhSel; if (!x) { box.innerHTML = "無符合條件的繼承對。"; return; }
  const retainPhi = x.out_phi > 0 ? Math.round(x.in_phi / x.out_phi * 100) : 0;
  const retainSh = x.out_share > 0 ? Math.round(x.in_share / x.out_share * 100) : 0;
  const maxPhi = Math.max(x.out_phi, x.in_phi, 1), maxSh = Math.max(x.out_share, x.in_share, 1);
  const hint = x.kind === "疑似同人異字"
    ? "⚠ 兩屆姓名僅差 1 字且村里指紋相似度 >0.94，高度疑似中選會原表異字／錯字，正式做跨屆追蹤時應歸併。"
    : x.kind === "同姓接棒/家族"
    ? "兩屆票倉指紋高度重合且同姓，符合典型的家族政治交棒（父女／母女／親屬承接樁腳組織）。"
    : "同選區不同姓氏的超高票倉重疊，通常對應師徒／助理接棒、同一派系轉進，或承接同一責任區。";
  box.innerHTML = `
    <div class="card-hd"><div class="card-title">交棒指紋對比<small>${x.grp} · ${x.const}</small></div><span class="tag tag-fam">${x.kind}</span></div>
    <div class="handoff-grid">
      <div class="hcard">
        <div style="font-size:11.5px;color:#777">${x.y1} 卸任／退選現任</div>
        <h3><span class="dot" style="background:${pcol(x.out_party)}"></span>${x.out_name}</h3>
        <div>${x.out_party} · 得票率 <b>${x.out_share.toFixed(2)}%</b></div>
        <div>地盤 φ_corr：<b class="num-hi">${x.out_phi.toFixed(1)}</b></div>
      </div>
      <div class="r-badge"><b>r = ${x.r.toFixed(3)}</b><span>村里指紋相關</span></div>
      <div class="hcard">
        <div style="font-size:11.5px;color:#777">${x.y2} 下屆新人</div>
        <h3><span class="dot" style="background:${pcol(x.in_party)}"></span>${x.in_name}${x.in_elected ? '<span class="tag tag-won">當選</span>' : '<span class="tag tag-st">落選</span>'}</h3>
        <div>${x.in_party} · 得票率 <b>${x.in_share.toFixed(2)}%</b></div>
        <div>地盤 φ_corr：<b class="num-hi">${x.in_phi.toFixed(1)}</b></div>
      </div>
    </div>
    <div style="margin-top:8px">
      <div style="font-size:12px;font-weight:600;margin-bottom:4px">地盤強度保留（φ_corr）</div>
      <div class="bigbar-row"><span>${x.out_name}</span><div class="bigbar"><span style="width:${(x.out_phi/maxPhi*100).toFixed(1)}%;background:${pcol(x.out_party)}">${x.out_phi.toFixed(1)}</span></div><span>基準</span></div>
      <div class="bigbar-row"><span>${x.in_name}</span><div class="bigbar"><span style="width:${(x.in_phi/maxPhi*100).toFixed(1)}%;background:${pcol(x.in_party)}">${x.in_phi.toFixed(1)}</span></div><span>保留 ${retainPhi}%</span></div>
      <div style="font-size:12px;font-weight:600;margin:10px 0 4px">得票率承接</div>
      <div class="bigbar-row"><span>${x.out_name}</span><div class="bigbar"><span style="width:${(x.out_share/maxSh*100).toFixed(1)}%;background:#495057">${x.out_share.toFixed(1)}%</span></div><span>${x.y1}</span></div>
      <div class="bigbar-row"><span>${x.in_name}</span><div class="bigbar"><span style="width:${(x.in_share/maxSh*100).toFixed(1)}%;background:#e8590c">${x.in_share.toFixed(1)}%</span></div><span>承接 ${retainSh}%</span></div>
    </div>
    <div style="margin-top:12px;padding:10px 12px;background:#fff8f3;border:1px solid #ffd8bf;border-radius:7px;font-size:12.5px;color:#4a3528">${hint}</div>
  `;
}

// ==================== TAB 3 ====================
let d3SelectedId = "台北市|第02選區（內湖區、南港區）|2002|中國國民黨";
function initDim3() {
  const s = D.summary;
  document.getElementById("d3-kpis").innerHTML = `
    <span class="kpi-pill">藍互相關<b class="kmt">${s.kmt_med_r}</b></span>
    <span class="kpi-pill">綠互相關<b class="dpp">+${s.dpp_med_r}</b></span>
    <span class="kpi-pill">藍/綠 φ_w<b class="kmt">${s.kmt_med_pw}</b>/<b class="dpp">${s.dpp_med_pw}</b></span>
    <span class="kpi-pill">藍/綠 CV<b>${s.kmt_med_cv}/${s.dpp_med_cv}</b></span>
  `;
  const sel = document.getElementById("d3-race-sel");
  D.party_coord.slice().sort((a, b) => a.mean_r - b.mean_r).forEach(x => {
    sel.appendChild(new Option(`${x.year} ${x.grp === "桃園區" ? "桃園" : x.const.slice(0, 4)} ${x.party.slice(0, 2)} (r=${x.mean_r >= 0 ? "+" : ""}${x.mean_r})`, x.id));
  });
  if (!D.party_coord.some(x => x.id === d3SelectedId)) d3SelectedId = D.party_coord[0].id;
  sel.value = d3SelectedId;
  sel.onchange = () => { d3SelectedId = sel.value; renderDim3Scatter(); renderDim3Matrix(); };
  document.getElementById("d3-grp").onchange = renderDim3Scatter;
  document.getElementById("d3-party").onchange = renderDim3Scatter;
  document.querySelectorAll("[data-coord]").forEach(b => {
    b.onclick = () => {
      if (D.party_coord.some(x => x.id === b.dataset.coord)) {
        d3SelectedId = b.dataset.coord; sel.value = d3SelectedId;
        renderDim3Scatter(); renderDim3Matrix();
      }
    };
  });
  renderDim3Scatter(); renderDim3Matrix();
}

function renderDim3Scatter() {
  const fg = document.getElementById("d3-grp").value;
  const fp = document.getElementById("d3-party").value;
  const list = D.party_coord.filter(x => (!fg || x.grp === fg) && (!fp || x.party === fp));
  const { svg, W, H } = sizeSvg("d3-scatter-box", "d3-scatter");
  const L = 54, R = W - 20, T = 24, B = H - 44;
  const xOf = r => L + ((r + 0.5) / 1.0) * (R - L);
  const yOf = cv => B - (Math.min(0.85, cv) / 0.85) * (B - T);

  svg.appendChild(el("rect", { x: L, y: T, width: xOf(0) - L, height: B - T, fill: "#eef5ff", opacity: 0.45 }));
  svg.appendChild(el("rect", { x: xOf(0), y: T, width: R - xOf(0), height: B - T, fill: "#effaf2", opacity: 0.45 }));
  svg.appendChild(el("text", { x: L + 8, y: T + 16, "font-size": 12, "font-weight": 700, fill: "#1f5fbf" }, "← 地理切票分工區 (負相關)"));
  svg.appendChild(el("text", { x: R - 8, y: T + 16, "text-anchor": "end", "font-size": 12, "font-weight": 700, fill: "#2f9e44" }, "共享政黨大盤區 (正相關) →"));

  [-0.4, -0.2, 0, 0.2, 0.4].forEach(v => {
    const x = xOf(v);
    svg.appendChild(el("line", { x1: x, y1: T, x2: x, y2: B, stroke: v === 0 ? "#888" : "#e9ecef", "stroke-dasharray": v === 0 ? "4 3" : "" }));
    svg.appendChild(el("text", { x, y: B + 17, "text-anchor": "middle", "font-size": 11.5, fill: "#777" }, (v > 0 ? "+" : "") + v.toFixed(1)));
  });
  [0, 0.2, 0.4, 0.6, 0.8].forEach(v => {
    const y = yOf(v);
    svg.appendChild(el("line", { x1: L, y1: y, x2: R, y2: y, stroke: "#e9ecef" }));
    svg.appendChild(el("text", { x: L - 8, y: y + 4, "text-anchor": "end", "font-size": 11.5, fill: "#777" }, v.toFixed(1)));
  });
  svg.appendChild(el("text", { x: (L + R) / 2, y: H - 8, "text-anchor": "middle", "font-size": 12.5, fill: "#444" }, "同黨兩兩村里平均相關 r"));
  svg.appendChild(el("text", { x: 15, y: (T + B) / 2, "text-anchor": "middle", "font-size": 12.5, fill: "#444", transform: `rotate(-90 15 ${(T + B) / 2})` }, "同黨票數離散度 CV"));

  list.forEach(x => {
    const isSel = x.id === d3SelectedId;
    const c = el("circle", {
      cx: xOf(x.mean_r), cy: yOf(x.cv), r: isSel ? 10 : 6.5,
      fill: pcol(x.party), "fill-opacity": isSel ? 1 : 0.74,
      stroke: isSel ? "#111" : "#fff", "stroke-width": isSel ? 2.5 : 1.2
    });
    bindTip(c, () => `<b>${x.year} ${x.grp} ${x.const}</b>（${x.party}）<br>提名 ${x.n_cands} 人，當選 ${x.won} 席<br>同黨互相關 r：<b>${x.mean_r >= 0 ? "+" : ""}${x.mean_r}</b>｜CV：<b>${x.cv}</b><br>（點擊切換右側矩陣）`);
    c.onclick = () => {
      d3SelectedId = x.id; document.getElementById("d3-race-sel").value = x.id;
      renderDim3Scatter(); renderDim3Matrix();
    };
    svg.appendChild(c);
  });
}

function renderDim3Matrix() {
  const rec = D.party_coord.find(x => x.id === d3SelectedId); if (!rec) return;
  document.getElementById("d3-mat-title").textContent = `${rec.year} ${rec.grp === "桃園區" ? "桃園" : rec.const.slice(0, 4)} · ${rec.party.slice(0, 3)} (${rec.won}/${rec.n_cands}席, r=${rec.mean_r >= 0 ? "+" : ""}${rec.mean_r})`;
  const { svg, W, H } = sizeSvg("d3-mat-box", "d3-mat-svg", 420, 340);
  const k = rec.cands.length;
  const padL = 88, padR = 135, padT = 62, padB = 18;
  const cell = Math.max(24, Math.min(54, Math.floor(Math.min((W - padL - padR) / k, (H - padT - padB) / k))));
  const ox = Math.max(padL, Math.floor((W - k * cell - padR + padL) / 2));
  const oy = Math.max(padT, Math.floor((H - k * cell + padT - padB) / 2));

  const heatColor = v => v >= 0
    ? `rgba(232, 89, 12, ${(0.08 + Math.min(1, v / 0.85) * 0.82).toFixed(2)})`
    : `rgba(31, 95, 191, ${(0.08 + Math.min(1, -v / 0.75) * 0.82).toFixed(2)})`;

  for (let i = 0; i < k; i++) {
    const ci = rec.cands[i];
    svg.appendChild(el("text", { x: ox - 8, y: oy + i * cell + cell * 0.62, "text-anchor": "end", "font-size": 12, fill: ci.elected ? "#111" : "#888", "font-weight": ci.elected ? 700 : 400 }, `${ci.name}${ci.elected ? "★" : ""}`));
    svg.appendChild(el("text", { x: ox + i * cell + cell / 2, y: oy - 8, "text-anchor": "start", "font-size": 11.5, fill: "#333", transform: `rotate(-32 ${ox + i * cell + cell / 2} ${oy - 8})` }, ci.name));
    for (let j = 0; j < k; j++) {
      const v = rec.matrix[i][j];
      const rect = el("rect", { x: ox + j * cell + 1.5, y: oy + i * cell + 1.5, width: cell - 3, height: cell - 3, rx: 5, fill: i === j ? "#f1f3f5" : heatColor(v) });
      if (i !== j) {
        bindTip(rect, () => `<b>${rec.cands[i].name}</b> × <b>${rec.cands[j].name}</b><br>村里相關 r = <b>${v >= 0 ? "+" : ""}${v.toFixed(3)}</b><br>${v < -0.15 ? "責任區切票分工" : v > 0.25 ? "高度重疊／撞票" : "大致獨立"}`);
      }
      svg.appendChild(rect);
      svg.appendChild(el("text", { x: ox + j * cell + cell / 2, y: oy + i * cell + cell * 0.6, "text-anchor": "middle", "font-size": cell < 34 ? 10 : 11.5, fill: i === j ? "#bbb" : (Math.abs(v) > 0.45 ? "#fff" : "#222"), "pointer-events": "none" }, i === j ? "—" : (v >= 0 ? "+" : "") + v.toFixed(2)));
    }
    svg.appendChild(el("text", { x: ox + k * cell + 10, y: oy + i * cell + cell * 0.62, "font-size": 11.5, fill: "#555" }, `${ci.share.toFixed(1)}% · φw=${ci.phi_within ?? "—"}`));
  }
}

// ==================== TAB 4 ====================
let d4Sub = "quad", d4SplitGrp = "台北市", d4Sort = { k: "r_mayor", asc: false }, d4Quick = "all", d4SvgMap = {};

function initDim4() {
  const yrs = [...new Set(D.coattail_points.map(x => x.year))].sort();
  const sY = document.getElementById("d4-year");
  yrs.forEach(y => sY.appendChild(new Option(y, y)));
  document.querySelectorAll("#d4-sub button").forEach(b => {
    b.onclick = () => switchD4Sub(b.dataset.s);
  });
  ["d4-grp", "d4-year", "d4-party", "d4-elected"].forEach(id => {
    document.getElementById(id).onchange = renderDim4Quad;
  });
  document.querySelectorAll("#d4-split-grp button").forEach(b => {
    b.onclick = () => {
      d4SplitGrp = b.dataset.g;
      document.querySelectorAll("#d4-split-grp button").forEach(x => x.classList.toggle("on", x === b));
      renderDim4Split();
    };
  });
  document.querySelectorAll("[data-d4q]").forEach(b => {
    b.onclick = () => {
      d4Quick = b.dataset.d4q;
      if (d4Quick === "all") {
        document.getElementById("d4-grp").value = ""; document.getElementById("d4-year").value = "";
        document.getElementById("d4-party").value = ""; document.getElementById("d4-elected").checked = false;
      } else if (d4Quick === "high") { d4Sort = { k: "r_mayor", asc: false }; }
      else if (d4Quick === "neg") { d4Sort = { k: "r_mayor", asc: true }; }
      renderDim4Quad();
    };
  });
  document.querySelectorAll("#d4-tbl th[data-k]").forEach(th => {
    th.onclick = () => {
      const k = th.dataset.k;
      d4Sort = { k, asc: d4Sort.k === k ? !d4Sort.asc : false };
      renderDim4Quad();
    };
  });
  renderDim4Quad();
}

function switchD4Sub(sub) {
  d4Sub = sub;
  document.querySelectorAll("#d4-sub button").forEach(x => x.classList.toggle("on", x.dataset.s === sub));
  const isQ = sub === "quad";
  document.getElementById("d4-view-quad").style.display = isQ ? "grid" : "none";
  document.getElementById("d4-view-split").style.display = isQ ? "none" : "grid";
  document.getElementById("d4-quad-ctrls").style.display = isQ ? "flex" : "none";
  document.getElementById("d4-split-ctrls").style.display = isQ ? "none" : "flex";
  requestAnimationFrame(() => { isQ ? renderDim4Quad() : renderDim4Split(); });
}

function setD4Focus(c, scrollRow = false) {
  const key = c ? `${c.year}|${c.const}|${c.name}` : null;
  if (c) {
    document.getElementById("d4-insp").innerHTML = `
      <div><span class="dot" style="background:${pcol(c.party)}"></span><b>${c.year} ${c.name}</b>（${c.grp === "桃園區" ? "桃園" : c.const.slice(0, 4)}）${c.elected ? '<span class="tag tag-won">當選</span>' : ''}</div>
      <div>母雞相關 <span class="hl">${c.r_mayor >= 0 ? "+" : ""}${c.r_mayor.toFixed(3)}</span> ｜ φ_within <b>${c.phi_within ?? "—"}</b> ｜ 得票率 ${c.share}%</div>
    `;
  }
  document.querySelectorAll("#d4-tbody tr").forEach(tr => {
    const on = key && tr.dataset.key === key;
    tr.classList.toggle("row-hi", !!on);
    if (on && scrollRow) tr.scrollIntoView({ block: "nearest", behavior: "smooth" });
  });
  const old = document.getElementById("d4-focus-ring");
  if (old) old.remove();
  if (key && d4SvgMap[key]) {
    const { cx, cy } = d4SvgMap[key];
    document.getElementById("d4-quad-svg").appendChild(el("circle", {
      id: "d4-focus-ring", cx, cy, r: 14, fill: "none", stroke: "#e8590c",
      "stroke-width": 2.6, "stroke-dasharray": "4 2", "pointer-events": "none"
    }));
  }
}

function renderDim4Quad() {
  const fg = document.getElementById("d4-grp").value;
  const fy = document.getElementById("d4-year").value;
  const fp = document.getElementById("d4-party").value;
  const onlyEl = document.getElementById("d4-elected").checked;
  let list = D.coattail_points.filter(c =>
    (!fg || c.grp === fg) && (!fy || String(c.year) === fy) &&
    (!fp || c.party === fp) && (!onlyEl || c.elected)
  );
  if (d4Quick === "high") list = list.filter(c => c.r_mayor >= 0.7);
  if (d4Quick === "neg") list = list.filter(c => c.r_mayor < 0);

  const rs = list.map(c => c.r_mayor).sort((a,b)=>a-b);
  const medR = rs.length ? rs[Math.floor(rs.length / 2)] : 0;
  document.getElementById("d4-kpis").innerHTML = `
    <span class="kpi-pill">人次<b>${list.length}</b></span>
    <span class="kpi-pill">中位 r_mayor<b class="pur">${medR >= 0 ? "+" : ""}${medR.toFixed(3)}</b></span>
    <span class="kpi-pill">逆大盤(&lt;0)<b>${list.filter(c => c.r_mayor < 0).length}人</b></span>
  `;

  const { svg, W, H } = sizeSvg("d4-quad-box", "d4-quad-svg");
  d4SvgMap = {};
  const L = 58, R = W - 22, T = 24, B = H - 44;
  const maxPhi = 450;
  const xOf = r => L + ((r + 0.8) / 1.8) * (R - L);
  const yOf = phi => B - (Math.log(Math.max(1, phi)) / Math.log(maxPhi)) * (B - T);

  const x0 = xOf(0.35), y0 = yOf(25);
  svg.appendChild(el("rect", { x: x0, y: y0, width: R - x0, height: B - y0, fill: "#eef6ff", opacity: 0.55 }));
  svg.appendChild(el("rect", { x: L, y: T, width: x0 - L, height: y0 - T, fill: "#fff4ee", opacity: 0.55 }));
  svg.appendChild(el("text", { x: L + 10, y: T + 18, "font-size": 12, "font-weight": 700, fill: "#c2410c" }, "↖ 逆大盤獨立地盤型（低/負 r_mayor + 高 φ_within）"));
  svg.appendChild(el("text", { x: R - 10, y: T + 18, "text-anchor": "end", "font-size": 12, "font-weight": 700, fill: "#495057" }, "↗ 深色鐵票據點型"));
  svg.appendChild(el("text", { x: L + 10, y: B - 10, "font-size": 12, "font-weight": 700, fill: "#495057" }, "↙ 跨陣營全區空氣型"));
  svg.appendChild(el("text", { x: R - 10, y: B - 10, "text-anchor": "end", "font-size": 12, "font-weight": 700, fill: "#1864ab" }, "↘ 純母雞／政黨大盤型（高 r_mayor + 低 φ_within）"));

  [-0.6, -0.3, 0, 0.3, 0.6, 0.9].forEach(v => {
    const x = xOf(v);
    svg.appendChild(el("line", { x1: x, y1: T, x2: x, y2: B, stroke: v === 0 ? "#888" : "#e9ecef", "stroke-dasharray": v === 0 ? "4 3" : "" }));
    svg.appendChild(el("text", { x, y: B + 17, "text-anchor": "middle", "font-size": 11.5, fill: "#777" }, (v > 0 ? "+" : "") + v.toFixed(1)));
  });
  [1, 3, 10, 25, 50, 100, 250].forEach(v => {
    const y = yOf(v);
    svg.appendChild(el("line", { x1: L, y1: y, x2: R, y2: y, stroke: v === 25 ? "#adb5bd" : "#e9ecef", "stroke-dasharray": v === 25 ? "4 3" : "" }));
    svg.appendChild(el("text", { x: L - 8, y: y + 4, "text-anchor": "end", "font-size": 11.5, fill: "#777" }, v));
  });
  svg.appendChild(el("line", { x1: x0, y1: T, x2: x0, y2: B, stroke: "#adb5bd", "stroke-dasharray": "4 3" }));
  svg.appendChild(el("text", { x: (L + R) / 2, y: H - 8, "text-anchor": "middle", "font-size": 12.5, fill: "#444" }, "與同黨市長各里得票相關 r_mayor"));
  svg.appendChild(el("text", { x: 16, y: (T + B) / 2, "text-anchor": "middle", "font-size": 12.5, fill: "#444", transform: `rotate(-90 16 ${(T + B) / 2})` }, "同黨校正 φ_within (對數)"));

  const placed = [];
  list.filter(c => c.phi_within != null).forEach(c => {
    const x = xOf(c.r_mayor), y = yOf(c.phi_within), key = `${c.year}|${c.const}|${c.name}`;
    d4SvgMap[key] = { cx: x, cy: y };
    const pt = el("circle", { cx: x, cy: y, r: c.elected ? 5.6 : 4, fill: pcol(c.party), "fill-opacity": c.elected ? 0.82 : 0.42, stroke: c.elected ? "#fff" : "none", "stroke-width": 1.1 });
    pt.addEventListener("mouseenter", () => setD4Focus(c, true));
    bindTip(pt, () => `<b>${c.year} ${c.name}</b>（${c.party.slice(0,3)}）${c.elected ? " [當選]" : ""}<br>r_mayor <b>${c.r_mayor >= 0 ? "+" : ""}${c.r_mayor}</b>｜φ_within <b>${c.phi_within}</b>｜得票 ${c.share}%`);
    svg.appendChild(pt);
    if (c.r_mayor <= -0.35 || c.r_mayor >= 0.80 || c.phi_within >= 250 || list.length <= 50) {
      tryPlaceLabel(svg, placed, `${c.name}(${String(c.year).slice(2)})`, x + 7, y + 4, "start", "#222", 11.5);
    }
  });

  const { k, asc } = d4Sort;
  const sorted = list.slice().sort((a, b) => {
    const va = a[k], vb = b[k];
    if (va == null) return 1; if (vb == null) return -1;
    if (typeof va === "string") return asc ? va.localeCompare(vb, "zh-Hant") : vb.localeCompare(va, "zh-Hant");
    return asc ? va - vb : vb - va;
  }).slice(0, 150);

  const tb = document.getElementById("d4-tbody");
  tb.innerHTML = "";
  sorted.forEach(c => {
    const tr = document.createElement("tr");
    tr.className = "row-link";
    tr.dataset.key = `${c.year}|${c.const}|${c.name}`;
    tr.innerHTML = `
      <td>${c.year}</td>
      <td class="l"><span class="dot" style="background:${pcol(c.party)}"></span><b>${c.name}</b>${c.elected ? '<span class="tag tag-won">當</span>' : ''}</td>
      <td class="l" style="color:#666">${c.grp === "桃園區" ? "桃園" : c.const.slice(0, 4)}</td>
      <td>${c.share.toFixed(1)}%</td>
      <td class="${c.r_mayor < 0 ? 'num-hi' : (c.r_mayor > 0.7 ? 'num-lo' : '')}">${c.r_mayor >= 0 ? "+" : ""}${c.r_mayor.toFixed(2)}</td>
      <td>${c.phi_within != null ? c.phi_within.toFixed(1) : "—"}</td>
    `;
    tr.onmouseenter = () => setD4Focus(c, false);
    tr.onclick = () => setD4Focus(c, false);
    tb.appendChild(tr);
  });
  if (sorted[0]) setD4Focus(sorted[0], false);
}

function renderDim4Split() {
  const arr = D.split_series[d4SplitGrp];
  const { svg, W, H } = sizeSvg("d4-split-box", "d4-split-svg");
  const L = 56, R = W - 26, T = 26, B = H - 52;
  const xOf = i => L + (i / Math.max(1, arr.length - 1)) * (R - L);
  const yOf = v => B - (v / 70) * (B - T);

  [0, 15, 30, 45, 60].forEach(g => {
    const y = yOf(g);
    svg.appendChild(el("line", { x1: L, y1: y, x2: R, y2: y, stroke: "#eef0f3" }));
    svg.appendChild(el("text", { x: L - 8, y: y + 4, "text-anchor": "end", "font-size": 11.5, fill: "#777" }, g + "%"));
  });
  const jumpYear = yr => {
    document.getElementById("d4-grp").value = d4SplitGrp;
    document.getElementById("d4-year").value = String(yr);
    d4Quick = "all"; switchD4Sub("quad");
  };
  arr.forEach((d, i) => {
    const x = xOf(i);
    svg.appendChild(el("text", { x, y: B + 18, "text-anchor": "middle", "font-size": 12.5, fill: "#222", "font-weight": 600 }, d.year));
    const kr = d.kmt ? d.kmt.r_agg : null, dr = d.dpp && d.dpp.mayor > 0 ? d.dpp.r_agg : null;
    svg.appendChild(el("text", { x, y: B + 35, "text-anchor": "middle", "font-size": 11, fill: "#777" }, `藍r=${kr ?? "—"} / 綠r=${dr ?? "—"}`));
  });

  const drawLine = (pKey, field, color, dash) => {
    const pts = arr.map((d, i) => (!d[pKey] || (field === "mayor" && d[pKey].mayor === 0)) ? null : [xOf(i), yOf(d[pKey][field]), d, d[pKey]]).filter(Boolean);
    if (pts.length > 1) {
      svg.appendChild(el("polyline", { points: pts.map(p => p[0].toFixed(1) + "," + p[1].toFixed(1)).join(" "), fill: "none", stroke: color, "stroke-width": dash ? 2.4 : 3.2, "stroke-dasharray": dash }));
    }
    pts.forEach(([x, y, d, info]) => {
      const c = el("circle", { cx: x, cy: y, r: dash ? 5 : 6, fill: dash ? "#fff" : color, stroke: color, "stroke-width": 2.2 });
      bindTip(c, () => `<b>${d4SplitGrp} ${d.year} · ${pKey === "kmt" ? "國民黨" : "民進黨"}</b><br>市長 ${info.mayor}% vs 議員 ${info.council}% (差 ${info.gap >= 0 ? "+" : ""}${info.gap}pp)<br>里級大盤相關 r = ${info.r_agg}（點選跳回四象限）`);
      c.onclick = () => jumpYear(d.year);
      svg.appendChild(c);
    });
  };
  drawLine("kmt", "mayor", "#1f5fbf", ""); drawLine("kmt", "council", "#1f5fbf", "6 4");
  drawLine("dpp", "mayor", "#2f9e44", ""); drawLine("dpp", "council", "#2f9e44", "6 4");

  const tb = document.getElementById("d4-split-tbody");
  tb.innerHTML = "";
  arr.forEach(d => {
    const tr = document.createElement("tr");
    tr.className = "row-link";
    const k = d.kmt || {}, g = d.dpp || {};
    tr.innerHTML = `
      <td><b>${d.year}</b></td>
      <td>${k.mayor ?? "—"}% / ${k.council ?? "—"}%</td>
      <td class="${Math.abs(k.gap || 0) >= 15 ? 'num-hi' : ''}">${k.gap != null ? (k.gap >= 0 ? "+" : "") + k.gap : "—"}</td>
      <td>${k.r_agg ?? "—"}</td>
      <td>${g.mayor ? g.mayor + "%" : "未提"} / ${g.council ?? "—"}%</td>
      <td class="${Math.abs(g.gap || 0) >= 15 ? 'num-hi' : ''}">${g.mayor ? ((g.gap >= 0 ? "+" : "") + g.gap) : "—"}</td>
      <td>${g.mayor ? (g.r_agg ?? "—") : "—"}</td>
    `;
    tr.onclick = () => jumpYear(d.year);
    tb.appendChild(tr);
  });
}

// ==================== TAB 5 ====================
let d5Band = "all", d5Sort = { k: "between_pct", asc: false }, d5SvgMap = {};
function initDim5() {
  const s = D.summary;
  document.getElementById("d5-kpis").innerHTML = `
    <span class="kpi-pill">台北 φ≥15<b>${s.n_spatial}人次</b></span>
    <span class="kpi-pill">單區本命(&gt;50%)<b>${s.spatial_gt50} (${(s.spatial_gt50 / s.n_spatial * 100).toFixed(1)}%)</b></span>
    <span class="kpi-pill">區內微觀(&lt;10%)<b class="pur">${s.spatial_lt10} (${(s.spatial_lt10 / s.n_spatial * 100).toFixed(1)}%)</b></span>
  `;
  const sC = document.getElementById("d5-const");
  [...new Set(D.spatial_points.map(x => x.const))].sort().forEach(c => sC.appendChild(new Option(c, c)));
  const sY = document.getElementById("d5-year");
  [...new Set(D.spatial_points.map(x => x.year))].sort().forEach(y => sY.appendChild(new Option(y, y)));
  sC.onchange = renderDim5; sY.onchange = renderDim5;
  document.querySelectorAll("#d5-band button").forEach(b => {
    b.onclick = () => {
      d5Band = b.dataset.b;
      document.querySelectorAll("#d5-band button").forEach(x => x.classList.toggle("on", x === b));
      renderDim5();
    };
  });
  document.querySelectorAll("#d5-tbl th[data-k]").forEach(th => {
    th.onclick = () => {
      const k = th.dataset.k;
      d5Sort = { k, asc: d5Sort.k === k ? !d5Sort.asc : false };
      renderDim5();
    };
  });
  renderDim5();
}

function setD5Focus(c, scrollRow = false) {
  const key = c ? `${c.year}|${c.const}|${c.name}` : null;
  if (c) {
    const ds = Object.entries(c.dept_shares).sort((a, b) => a[0].localeCompare(b[0], "zh-Hant"));
    const [d1, v1] = ds[0] || ["", 50], [d2, v2] = ds[1] || ["", 50];
    const b1 = c.dept_base_pct[d1] ?? 50, b2 = +(100 - b1).toFixed(1);
    document.getElementById("d5-comp-title").textContent = `${c.year} ${c.name}（${c.party.slice(0, 3)}）· ${c.const}`;
    document.getElementById("d5-comp-sub").textContent = `φ_corr=${c.phi_corr} ｜ 跨區占比 ${c.between_pct}% ｜ 最強里：${c.best_village}`;
    document.getElementById("d5-comp-body").innerHTML = `
      <div class="bigbar-row"><span><b>候選人實得</b></span>
        <div class="bigbar"><span style="width:${v1}%;background:#e8590c">${d1} ${v1}%</span><span style="width:${v2}%;background:#1f5fbf">${d2} ${v2}%</span></div>
        <span>偏差 <b>${(v1 - b1 >= 0 ? "+" : "") + (v1 - b1).toFixed(1)}pp</b></span>
      </div>
      <div class="bigbar-row"><span style="color:#666">選區總票基準</span>
        <div class="bigbar"><span style="width:${b1}%;background:#ffa94d">${d1} ${b1}%</span><span style="width:${b2}%;background:#74c0fc">${d2} ${b2}%</span></div>
        <span style="color:#777">基準比例</span>
      </div>
    `;
  }
  document.querySelectorAll("#d5-tbody tr").forEach(tr => {
    const on = key && tr.dataset.key === key;
    tr.classList.toggle("row-hi", !!on);
    if (on && scrollRow) tr.scrollIntoView({ block: "nearest", behavior: "smooth" });
  });
  const old = document.getElementById("d5-focus-ring");
  if (old) old.remove();
  if (key && d5SvgMap[key]) {
    const { cx, cy } = d5SvgMap[key];
    document.getElementById("d5-svg").appendChild(el("circle", {
      id: "d5-focus-ring", cx, cy, r: 14, fill: "none", stroke: "#e8590c",
      "stroke-width": 2.6, "stroke-dasharray": "4 2", "pointer-events": "none"
    }));
  }
}

function renderDim5() {
  const fc = document.getElementById("d5-const").value;
  const fy = document.getElementById("d5-year").value;
  let list = D.spatial_points.filter(x => (!fc || x.const === fc) && (!fy || String(x.year) === fy));
  if (d5Band === "gt50") list = list.filter(x => x.between_pct >= 50);
  if (d5Band === "lt10") list = list.filter(x => x.between_pct < 10);

  const { svg, W, H } = sizeSvg("d5-box", "d5-svg");
  d5SvgMap = {};
  const L = 56, R = W - 20, T = 22, B = H - 42;
  const minPhi = 15, maxPhi = 420;
  const xOf = phi => L + (Math.log(Math.max(minPhi, phi) / minPhi) / Math.log(maxPhi / minPhi)) * (R - L);
  const yOf = pct => B - (pct / 100) * (B - T);

  svg.appendChild(el("rect", { x: L, y: T, width: R - L, height: yOf(50) - T, fill: "#fff4ee", opacity: 0.6 }));
  svg.appendChild(el("rect", { x: L, y: yOf(10), width: R - L, height: B - yOf(10), fill: "#f3f0ff", opacity: 0.6 }));
  svg.appendChild(el("text", { x: R - 8, y: T + 17, "text-anchor": "end", "font-size": 12, "font-weight": 700, fill: "#c2410c" }, "單區本命主導（>50% 跨區失衡）"));
  svg.appendChild(el("text", { x: R - 8, y: B - 8, "text-anchor": "end", "font-size": 12, "font-weight": 700, fill: "#5f3dc4" }, "區內微觀樁腳／跨區同溫層（<10%）"));

  [15, 25, 50, 100, 200, 350].forEach(v => {
    const x = xOf(v);
    svg.appendChild(el("line", { x1: x, y1: T, x2: x, y2: B, stroke: "#eef0f3" }));
    svg.appendChild(el("text", { x, y: B + 17, "text-anchor": "middle", "font-size": 11.5, fill: "#777" }, v));
  });
  [0, 10, 25, 50, 75, 100].forEach(v => {
    const y = yOf(v);
    svg.appendChild(el("line", { x1: L, y1: y, x2: R, y2: y, stroke: (v === 50 || v === 10) ? "#adb5bd" : "#eef0f3", "stroke-dasharray": (v === 50 || v === 10) ? "4 3" : "" }));
    svg.appendChild(el("text", { x: L - 8, y: y + 4, "text-anchor": "end", "font-size": 11.5, fill: "#777" }, v + "%"));
  });
  svg.appendChild(el("text", { x: (L + R) / 2, y: H - 7, "text-anchor": "middle", "font-size": 12.5, fill: "#444" }, "修正全區地盤指數 φ_corr（對數，φ≥15）"));
  svg.appendChild(el("text", { x: 15, y: (T + B) / 2, "text-anchor": "middle", "font-size": 12.5, fill: "#444", transform: `rotate(-90 15 ${(T + B) / 2})` }, "跨區 χ² 占比 (%)"));

  const placed = [];
  list.forEach(c => {
    const x = xOf(c.phi_corr), y = yOf(c.between_pct), key = `${c.year}|${c.const}|${c.name}`;
    d5SvgMap[key] = { cx: x, cy: y };
    const pt = el("circle", { cx: x, cy: y, r: c.elected ? 5.6 : 4, fill: pcol(c.party), "fill-opacity": 0.82, stroke: "#fff", "stroke-width": 1.1 });
    pt.addEventListener("mouseenter", () => setD5Focus(c, true));
    bindTip(pt, () => `<b>${c.year} ${c.name}</b>（${c.const.slice(0, 4)}）<br>φ_corr <b>${c.phi_corr}</b>｜跨區占比 <b>${c.between_pct}%</b><br>最強里：${c.best_village}`);
    svg.appendChild(pt);
    if (c.between_pct >= 68 || (c.between_pct < 5 && c.phi_corr >= 125) || list.length <= 45) {
      tryPlaceLabel(svg, placed, `${c.name}(${String(c.year).slice(2)})`, x + 7, y + 4, "start", "#222", 11.5);
    }
  });

  const { k, asc } = d5Sort;
  const sorted = list.slice().sort((a, b) => {
    const va = a[k], vb = b[k];
    if (typeof va === "string") return asc ? va.localeCompare(vb, "zh-Hant") : vb.localeCompare(va, "zh-Hant");
    return asc ? va - vb : vb - va;
  }).slice(0, 150);

  const tb = document.getElementById("d5-tbody");
  tb.innerHTML = "";
  sorted.forEach(c => {
    const ds = Object.entries(c.dept_shares).sort((a, b) => a[0].localeCompare(b[0], "zh-Hant"));
    const [d1, v1] = ds[0] || ["", 50], [d2, v2] = ds[1] || ["", 50];
    const tr = document.createElement("tr");
    tr.className = "row-link";
    tr.dataset.key = `${c.year}|${c.const}|${c.name}`;
    tr.innerHTML = `
      <td>${c.year}</td>
      <td class="l"><span class="dot" style="background:${pcol(c.party)}"></span><b>${c.name}</b>${c.elected ? '<span class="tag tag-won">當</span>' : ''}</td>
      <td class="l" style="color:#666">${c.const.slice(0, 4)}</td>
      <td><b>${c.phi_corr.toFixed(0)}</b></td>
      <td class="${c.between_pct >= 50 ? 'num-hi' : (c.between_pct < 10 ? 'num-lo' : '')}">${c.between_pct.toFixed(1)}%</td>
      <td class="l" style="font-size:11px">${d1.slice(0, 2)}${v1.toFixed(0)}% <span class="splitbar"><span style="width:${v1}%;background:#e8590c"></span><span style="width:${v2}%;background:#1f5fbf"></span></span> ${v2.toFixed(0)}%${d2.slice(0, 2)}</td>
    `;
    tr.onmouseenter = () => setD5Focus(c, false);
    tr.onclick = () => setD5Focus(c, false);
    tb.appendChild(tr);
  });
  if (sorted[0]) setD5Focus(sorted[0], false);
}

// Init
const initHash = location.hash.replace("#", "");
openTab(["dim1", "dim2", "dim3", "dim4", "dim5"].includes(initHash) ? initHash : "dim1");
</script>
</body>
</html>
"""


def main():
    raw_json = DATA_PATH.read_text(encoding="utf-8")
    json.loads(raw_json)
    html = HTML_TEMPLATE.replace("__DATA__", raw_json)
    OUT_PATH.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({OUT_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
