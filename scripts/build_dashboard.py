"""Part 4 builder: interactive dashboard (self-contained HTML) and data."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from common import DELIVERABLES, TODAY, load_clean

OUT = DELIVERABLES / "04_Dashboard"
OUT.mkdir(parents=True, exist_ok=True)
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Video Game Sales Dashboard 1980-2016 | ITT117 Part 4</title>
<style>
  :root{
    --navy-950:#0a1f3b; --navy-900:#0f2e54; --navy-700:#1a4f8c; --navy-500:#2f7ac4;
    --navy-100:#e3ecf8; --navy-50:#f2f6fc; --ink:#111a2b; --slate-600:#475569;
    --slate-500:#64748b; --slate-400:#94a3b8; --line:#e2e8f0; --bg:#f4f7fb;
    --amber:#e9a23b; --teal:#2a9d8f; --coral:#d97757; --violet:#7c5cbf;
  }
  *{box-sizing:border-box;margin:0;padding:0}
  body{font-family:Inter,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;background:var(--bg);color:var(--slate-600);line-height:1.5;-webkit-font-smoothing:antialiased}
  .dash{max-width:1400px;margin:0 auto;padding:28px 28px 40px}
  .top{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:16px;margin-bottom:20px}
  .eyebrow{font-size:11px;font-weight:700;letter-spacing:.16em;text-transform:uppercase;color:var(--navy-500)}
  h1{font-size:28px;font-weight:700;letter-spacing:-.02em;color:var(--ink);margin-top:4px}
  .sub{font-size:13px;color:var(--slate-500);margin-top:2px}
  .stamp{font-size:11px;color:var(--slate-400);text-align:right;line-height:1.6}
  .filters{display:flex;flex-wrap:wrap;align-items:flex-end;gap:12px;background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 16px;margin-bottom:18px;box-shadow:0 1px 2px rgba(15,46,84,.04)}
  .field{display:flex;flex-direction:column;gap:4px}
  .field label{font-size:10px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--slate-400)}
  .field select{appearance:none;font:inherit;font-size:13px;color:var(--ink);background:#fff url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='6' viewBox='0 0 10 6'%3E%3Cpath d='M1 1l4 4 4-4' fill='none' stroke='%2364748b' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") no-repeat right 10px center;border:1px solid var(--line);border-radius:8px;padding:7px 28px 7px 10px;min-width:120px;cursor:pointer}
  .field select:focus{outline:2px solid var(--navy-500);outline-offset:1px}
  .reset{margin-left:auto;font:inherit;font-size:12px;font-weight:600;color:var(--navy-700);background:var(--navy-50);border:1px solid var(--navy-100);border-radius:8px;padding:8px 14px;cursor:pointer}
  .reset:hover{background:var(--navy-100)}
  .kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:16px}
  .kpi{background:#fff;border:1px solid var(--line);border-radius:14px;padding:16px 18px;box-shadow:0 1px 2px rgba(15,46,84,.04)}
  .kpi .k-label{font-size:11px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--slate-400)}
  .kpi .k-value{font-size:27px;font-weight:700;color:var(--ink);letter-spacing:-.02em;margin-top:4px;font-variant-numeric:tabular-nums}
  .kpi .k-note{font-size:11.5px;color:var(--slate-500);margin-top:2px}
  .grid{display:grid;grid-template-columns:repeat(12,1fr);gap:14px}
  .card{background:#fff;border:1px solid var(--line);border-radius:14px;padding:16px 18px 12px;box-shadow:0 1px 2px rgba(15,46,84,.04);min-width:0}
  .card h2{font-size:14px;font-weight:700;color:var(--ink);letter-spacing:-.01em}
  .card .c-sub{font-size:11.5px;color:var(--slate-400);margin-top:1px;margin-bottom:6px}
  .span-7{grid-column:span 7}.span-5{grid-column:span 5}.span-6{grid-column:span 6}.span-12{grid-column:span 12}
  svg{display:block;width:100%;height:auto;overflow:visible}
  .empty{padding:40px 0;text-align:center;font-size:12px;color:var(--slate-400)}
  .pub-note{display:flex;gap:14px;align-items:center;padding:10px 0 6px;border-top:1px solid var(--line);margin-top:8px;font-size:12px}
  .pub-note b{color:var(--ink)}
  .footer{margin-top:18px;font-size:11px;color:var(--slate-400);line-height:1.7}
  .footer b{color:var(--slate-500)}
  @media (max-width:1000px){.kpis{grid-template-columns:repeat(2,1fr)}.span-7,.span-5,.span-6{grid-column:span 12}}
</style>
</head>
<body>
<div class="dash">
  <div class="top">
    <div>
      <p class="eyebrow">ITT117 Final Project &middot; Part 4 &middot; Dashboard</p>
      <h1>Video Game Sales Dashboard, 1980&ndash;2016</h1>
      <p class="sub">Global retail sales with critic &amp; user ratings &middot; 16,717 releases across 31 platforms, 12 genres and 580 publishers</p>
    </div>
    <div class="stamp">Source: Video Game Sales with Ratings (Kaggle / VGChartz)<br>Sales in millions of units &middot; data as at 22 Dec 2016</div>
  </div>

  <div class="filters" role="group" aria-label="Dashboard filters">
    <div class="field"><label for="f-genre">Genre</label><select id="f-genre"></select></div>
    <div class="field"><label for="f-family">Platform family</label><select id="f-family"></select></div>
    <div class="field"><label for="f-from">Year from</label><select id="f-from"></select></div>
    <div class="field"><label for="f-to">Year to</label><select id="f-to"></select></div>
    <div class="field"><label for="f-metric">Sales measure</label><select id="f-metric">
      <option value="global">Global sales</option>
      <option value="na">North America</option>
      <option value="eu">Europe</option>
      <option value="jp">Japan</option>
      <option value="other">Other regions</option>
    </select></div>
    <button class="reset" id="f-reset" type="button">Reset filters</button>
  </div>

  <div class="kpis">
    <div class="kpi"><div class="k-label" id="k1-label">Total sales</div><div class="k-value" id="k1-value">&ndash;</div><div class="k-note" id="k1-note"></div></div>
    <div class="kpi"><div class="k-label">Games in view</div><div class="k-value" id="k2-value">&ndash;</div><div class="k-note" id="k2-note"></div></div>
    <div class="kpi"><div class="k-label">Avg critic score</div><div class="k-value" id="k3-value">&ndash;</div><div class="k-note" id="k3-note"></div></div>
    <div class="kpi"><div class="k-label">Top genre</div><div class="k-value" id="k4-value" style="font-size:21px">&ndash;</div><div class="k-note" id="k4-note"></div></div>
  </div>

  <div class="grid">
    <div class="card span-7"><h2>Sales by release year</h2><p class="c-sub" id="sub-year"></p><div id="chart-year"></div></div>
    <div class="card span-5"><h2>Regional sales mix</h2><p class="c-sub">Share of global sales in the current view</p><div id="chart-region"></div></div>
    <div class="card span-6"><h2>Top 10 games</h2><p class="c-sub" id="sub-top"></p><div id="chart-topgames"></div></div>
    <div class="card span-6"><h2>Sales by genre</h2><p class="c-sub" id="sub-genre"></p><div id="chart-genre"></div></div>
    <div class="card span-7"><h2>Critic score vs global sales</h2><p class="c-sub" id="sub-scatter"></p><div id="chart-scatter"></div></div>
    <div class="card span-5"><h2>Platform family by region</h2><p class="c-sub">Sales split across the four regions (millions)</p><div id="chart-family"></div></div>
    <div class="card span-12"><h2>Top publishers in the current view</h2><p class="c-sub" id="sub-pub"></p><div id="chart-pub"></div></div>
  </div>

  <div class="footer">
    <b>How to read this:</b> all sales are in millions of units. Critic scores (0&ndash;100) and user scores (0&ndash;10) are shown only for games that have them &mdash; unscored titles are never treated as zero.
    Year filters exclude 269 games with an unknown release year and 4 records dated after the 22 Dec 2016 snapshot. Filters update every chart and KPI simultaneously.
    Regional columns sum to 8,814.4M against a Global_Sales total of 8,818.6M because each value is rounded to 2 decimals at source (8 rows differ by 0.02M individually and are flagged in Part 2).
  </div>
</div>

<script id="rows-data" type="application/json">__DATA__</script>
<script>
(function(){
  "use strict";
  var raw = JSON.parse(document.getElementById("rows-data").textContent);
  var COLS = ["name","platform","family","year","genre","publisher","na","eu","jp","other","global","critic","user"];
  var rows = raw.map(function(r){ var o={}; for (var i=0;i<COLS.length;i++) o[COLS[i]]=r[i]; return o; });
  var METRICS = {global:"Global", na:"North America", eu:"Europe", jp:"Japan", other:"Other regions"};
  var REGION_COLORS = {na:"#1a4f8c", eu:"#2f7ac4", jp:"#e9a23b", other:"#94a3b8"};
  var FAMILY_COLORS = {"Sony PlayStation":"#1a4f8c","Microsoft Xbox":"#2a9d8f","Nintendo":"#d97757","PC":"#7c5cbf","Sega":"#e9a23b","Atari":"#64748b","Other / Retro":"#94a3b8"};
  var NS = "http://www.w3.org/2000/svg";

  function uniq(arr){ var s={}, out=[]; arr.forEach(function(v){ if(!s[v]){s[v]=1;out.push(v);} }); return out; }
  function byId(id){ return document.getElementById(id); }
  function svgEl(tag, attrs, text){
    var el = document.createElementNS(NS, tag);
    if (attrs) for (var k in attrs) el.setAttribute(k, attrs[k]);
    if (text !== undefined && text !== null) el.textContent = text;
    return el;
  }
  function makeSvg(id, w, h){
    var host = byId(id); host.innerHTML = "";
    var s = svgEl("svg", {viewBox:"0 0 "+w+" "+h, role:"img"});
    host.appendChild(s); return s;
  }
  function fmtM(v){ if (v>=100) return v.toFixed(1)+"M"; if (v>=10) return v.toFixed(1)+"M"; return v.toFixed(2)+"M"; }
  function fmtInt(v){ return Math.round(v).toLocaleString("en-US"); }
  function trunc(t,n){ return t.length>n ? t.slice(0,n-1)+"\u2026" : t; }

  // ---- Controls -----------------------------------------------------------
  var genres = uniq(rows.map(function(r){return r.genre;})).sort();
  var families = uniq(rows.map(function(r){return r.family;})).sort();
  var years = uniq(rows.map(function(r){return r.year;}).filter(function(y){return y>=1980 && y<=2016;})).sort(function(a,b){return a-b;});
  function fillSelect(el, items, allLabel){
    el.innerHTML = "";
    if (allLabel){ var o=document.createElement("option"); o.value="All"; o.textContent=allLabel; el.appendChild(o); }
    items.forEach(function(v){ var o=document.createElement("option"); o.value=String(v); o.textContent=String(v); el.appendChild(o); });
  }
  fillSelect(byId("f-genre"), genres, "All genres");
  fillSelect(byId("f-family"), families, "All families");
  fillSelect(byId("f-from"), years, null);
  fillSelect(byId("f-to"), years, null);
  byId("f-from").value = "1980"; byId("f-to").value = "2016";

  var state = {genre:"All", family:"All", from:1980, to:2016, metric:"global"};
  ["f-genre","f-family","f-metric"].forEach(function(id){ byId(id).addEventListener("change", function(){ readState(); render(); }); });
  byId("f-from").addEventListener("change", function(){
    if (+byId("f-from").value > +byId("f-to").value) byId("f-to").value = byId("f-from").value;
    readState(); render();
  });
  byId("f-to").addEventListener("change", function(){
    if (+byId("f-to").value < +byId("f-from").value) byId("f-from").value = byId("f-to").value;
    readState(); render();
  });
  byId("f-reset").addEventListener("click", function(){
    byId("f-genre").value="All"; byId("f-family").value="All"; byId("f-from").value="1980"; byId("f-to").value="2016"; byId("f-metric").value="global";
    readState(); render();
  });
  function readState(){
    state.genre = byId("f-genre").value; state.family = byId("f-family").value;
    state.from = +byId("f-from").value; state.to = +byId("f-to").value; state.metric = byId("f-metric").value;
  }

  // ---- Filtering ----------------------------------------------------------
  function filtered(){
    return rows.filter(function(r){
      if (state.genre !== "All" && r.genre !== state.genre) return false;
      if (state.family !== "All" && r.family !== state.family) return false;
      if (r.year < state.from || r.year > state.to) return false;
      return true;
    });
  }
  function metricLabel(){ return METRICS[state.metric]; }
  function metricOf(r){ return r[state.metric]; }

  // ---- Chart: line / area by year -----------------------------------------
  function drawYear(data, m){
    var W=760,H=330, pad={l:52,r:18,t:14,b:34};
    var byYear={};
    data.forEach(function(r){ var e=byYear[r.year]||(byYear[r.year]={sales:0,games:0}); e.sales+=metricOf(r); e.games++; });
    var ys = Object.keys(byYear).map(Number).sort(function(a,b){return a-b;});
    var s = makeSvg("chart-year", W, H);
    if (!ys.length){ s.appendChild(svgEl("text",{x:W/2,y:H/2,"text-anchor":"middle","font-size":12,fill:"#94a3b8"},"No games match the current filters")); return; }
    var maxV = Math.max.apply(null, ys.map(function(y){return byYear[y].sales;}));
    var niceMax = niceCeil(maxV);
    var x0=pad.l, x1=W-pad.r, y0=H-pad.b, y1=pad.t;
    function X(y){ return ys.length===1 ? (x0+x1)/2 : x0 + (y-y0_) / (ys[ys.length-1]-ys[0]) * (x1-x0); }
    var y0_ = Math.min.apply(null, ys);
    for (var g=0; g<=4; g++){
      var gv = niceMax*g/4, gy = y0 - (g/4)*(y0-y1);
      s.appendChild(svgEl("line",{x1:x0,x2:x1,y1:gy,y2:gy,stroke:"#e8eef5","stroke-width":1}));
      s.appendChild(svgEl("text",{x:x0-8,y:gy+3.5,"text-anchor":"end","font-size":10,fill:"#94a3b8"}, gv>=10?gv.toFixed(0):gv.toFixed(1)));
    }
    // x labels
    var step = ys.length>18 ? 4 : ys.length>10 ? 2 : 1;
    ys.forEach(function(y,i){
      if (y % step !== 0 && i !== ys.length-1) return;
      s.appendChild(svgEl("text",{x:X(y),y:H-14,"text-anchor":"middle","font-size":10,fill:"#94a3b8"}, String(y)));
    });
    var pts = ys.map(function(y){ return [X(y), y0 - byYear[y].sales/niceMax*(y0-y1)]; });
    // area
    var area = "M"+pts[0][0]+","+y0+" " + pts.map(function(p){return "L"+p[0]+","+p[1];}).join(" ") + " L"+pts[pts.length-1][0]+","+y0+" Z";
    var grad = svgEl("linearGradient",{id:"areaGrad",x1:0,y1:0,x2:0,y2:1});
    grad.appendChild(svgEl("stop",{offset:"0%","stop-color":"#2f7ac4","stop-opacity":"0.28"}));
    grad.appendChild(svgEl("stop",{offset:"100%","stop-color":"#2f7ac4","stop-opacity":"0.02"}));
    var defs = svgEl("defs"); defs.appendChild(grad); s.appendChild(defs);
    s.appendChild(svgEl("path",{d:area,fill:"url(#areaGrad)"}));
    s.appendChild(svgEl("path",{d:"M"+pts.map(function(p){return p[0]+","+p[1];}).join(" L"),fill:"none",stroke:"#1a4f8c","stroke-width":2.4,"stroke-linejoin":"round","stroke-linecap":"round"}));
    var peakI = 0; ys.forEach(function(y,i){ if (byYear[y].sales>byYear[ys[peakI]].sales) peakI=i; });
    pts.forEach(function(p,i){
      var isPeak = i===peakI;
      var dot = svgEl("circle",{cx:p[0],cy:p[1],r:isPeak?4.5:2.6,fill:isPeak?"#e9a23b":"#ffffff",stroke:"#1a4f8c","stroke-width":1.6});
      dot.appendChild(svgEl("title",null, ys[i]+": "+fmtM(byYear[ys[i]].sales)+" sales, "+fmtInt(byYear[ys[i]].games)+" games"));
      s.appendChild(dot);
    });
    if (ys.length>1){
      var pp = pts[peakI];
      s.appendChild(svgEl("text",{x:Math.min(pp[0], W-pad.r-90), y:Math.max(pp[1]-10, 14),"font-size":10.5,"font-weight":700,fill:"#0f2e54"}, ys[peakI]+" peak: "+fmtM(byYear[ys[peakI]].sales)));
    }
    // axis line
    s.appendChild(svgEl("line",{x1:x0,x2:x1,y1:y0,y2:y0,stroke:"#cbd5e1","stroke-width":1}));
  }
  function niceCeil(v){
    if (v<=0) return 1;
    var p = Math.pow(10, Math.floor(Math.log(v)/Math.LN10));
    var n = v/p;
    var m = n<=1?1:n<=2?2:n<=2.5?2.5:n<=5?5:10;
    return m*p;
  }

  // ---- Chart: donut regional mix ------------------------------------------
  function drawRegion(data){
    var W=440,H=310, cx=150, cy=155, R=104, r=64;
    var s = makeSvg("chart-region", W, H);
    var vals = {na:0,eu:0,jp:0,other:0};
    data.forEach(function(d){ vals.na+=d.na; vals.eu+=d.eu; vals.jp+=d.jp; vals.other+=d.other; });
    var total = vals.na+vals.eu+vals.jp+vals.other;
    if (!total){ s.appendChild(svgEl("text",{x:W/2,y:H/2,"text-anchor":"middle","font-size":12,fill:"#94a3b8"},"No data")); return; }
    var labels = {na:"North America", eu:"Europe", jp:"Japan", other:"Other regions"};
    var a0 = -Math.PI/2;
    ["na","eu","jp","other"].forEach(function(k){
      var frac = vals[k]/total, a1 = a0 + frac*Math.PI*2;
      var large = frac>0.5?1:0;
      var p0=[cx+R*Math.cos(a0),cy+R*Math.sin(a0)], p1=[cx+R*Math.cos(a1),cy+R*Math.sin(a1)];
      var q0=[cx+r*Math.cos(a1),cy+r*Math.sin(a1)], q1=[cx+r*Math.cos(a0),cy+r*Math.sin(a0)];
      var d = ["M",p0[0],p0[1],"A",R,R,0,large,1,p1[0],p1[1],"L",q0[0],q0[1],"A",r,r,0,large,0,q1[0],q1[1],"Z"].join(" ");
      var path = svgEl("path",{d:d,fill:REGION_COLORS[k],stroke:"#ffffff","stroke-width":2});
      path.appendChild(svgEl("title",null, labels[k]+": "+fmtM(vals[k])+" ("+(frac*100).toFixed(1)+"%)"));
      s.appendChild(path);
      a0 = a1;
    });
    s.appendChild(svgEl("text",{x:cx,y:cy-2,"text-anchor":"middle","font-size":21,"font-weight":700,fill:"#111a2b"}, fmtM(total)));
    s.appendChild(svgEl("text",{x:cx,y:cy+16,"text-anchor":"middle","font-size":10.5,fill:"#94a3b8"},"total global sales"));
    var ly = 78;
    ["na","eu","jp","other"].forEach(function(k){
      s.appendChild(svgEl("rect",{x:282,y:ly-9,width:10,height:10,rx:2,fill:REGION_COLORS[k]}));
      s.appendChild(svgEl("text",{x:299,y:ly,"font-size":12,fill:"#475569","font-weight":600}, labels[k]));
      s.appendChild(svgEl("text",{x:430,y:ly,"font-size":12,fill:"#111a2b","font-weight":700,"text-anchor":"end"}, (vals[k]/total*100).toFixed(1)+"%"));
      s.appendChild(svgEl("text",{x:299,y:ly+15,"font-size":10.5,fill:"#94a3b8"}, fmtM(vals[k])+" units"));
      ly += 46;
    });
  }

  // ---- Chart: horizontal bars (generic) ------------------------------------
  function drawHBars(id, items, colorFn, W, H, valueLabel, labelWidth){
    var s = makeSvg(id, W, H);
    if (!items.length){ s.appendChild(svgEl("text",{x:W/2,y:H/2,"text-anchor":"middle","font-size":12,fill:"#94a3b8"},"No data")); return; }
    var pad={l:labelWidth,r:64,t:6,b:6};
    var rowH = (H-pad.t-pad.b)/items.length;
    var maxV = Math.max.apply(null, items.map(function(d){return d.value;})) || 1;
    var bw = W-pad.l-pad.r;
    items.forEach(function(d,i){
      var y = pad.t + i*rowH;
      var bh = Math.min(20, rowH*0.62), by = y + (rowH-bh)/2;
      var w = Math.max(2, d.value/maxV*bw);
      var g = svgEl("g");
      var label = svgEl("text",{x:pad.l-8,y:y+rowH/2+4,"text-anchor":"end","font-size":11,fill:"#475569"}, trunc(d.label, Math.floor(labelWidth/6.4)));
      label.appendChild(svgEl("title",null,d.label));
      g.appendChild(label);
      g.appendChild(svgEl("rect",{x:pad.l,y:by,width:bw,height:bh,rx:4,fill:"#f1f5f9"}));
      var bar = svgEl("rect",{x:pad.l,y:by,width:w,height:bh,rx:4,fill:colorFn(d,i)});
      bar.appendChild(svgEl("title",null, d.label+": "+valueLabel(d)));
      g.appendChild(bar);
      g.appendChild(svgEl("text",{x:pad.l+w+7,y:y+rowH/2+4,"font-size":11,"font-weight":700,fill:"#0f2e54"}, valueLabel(d,true)));
      s.appendChild(g);
    });
  }

  // ---- Chart: scatter critic vs sales --------------------------------------
  function drawScatter(data){
    var W=760,H=330, pad={l:52,r:18,t:16,b:38};
    var s = makeSvg("chart-scatter", W, H);
    var pts = data.filter(function(r){ return r.critic>0 && r.global>0; });
    if (!pts.length){ s.appendChild(svgEl("text",{x:W/2,y:H/2,"text-anchor":"middle","font-size":12,fill:"#94a3b8"},"No scored games in this view")); return; }
    var xMin=0,xMax=100;
    var maxSales = Math.max.apply(null, pts.map(function(p){return p.global;}));
    var yMax = niceCeil(Math.min(maxSales, 25)); // cap axis at 25M; blockbusters clipped and labelled
    var x0=pad.l,x1=W-pad.r,y0=H-pad.b,y1=pad.t;
    function X(v){ return x0 + (v-xMin)/(xMax-xMin)*(x1-x0); }
    function Y(v){ return y0 - Math.min(v,yMax)/yMax*(y0-y1); }
    for (var g=0; g<=4; g++){
      var gy = y0 - g/4*(y0-y1);
      s.appendChild(svgEl("line",{x1:x0,x2:x1,y1:gy,y2:gy,stroke:"#e8eef5","stroke-width":1}));
      s.appendChild(svgEl("text",{x:x0-8,y:gy+3.5,"text-anchor":"end","font-size":10,fill:"#94a3b8"}, (yMax*g/4).toFixed(0)+"M"));
    }
    for (var xv=0; xv<=100; xv+=20){
      s.appendChild(svgEl("line",{x1:X(xv),x2:X(xv),y1:y1,y2:y0,stroke:"#f1f5f9","stroke-width":1}));
      s.appendChild(svgEl("text",{x:X(xv),y:H-18,"text-anchor":"middle","font-size":10,fill:"#94a3b8"}, String(xv)));
    }
    s.appendChild(svgEl("text",{x:(x0+x1)/2,y:H-2,"text-anchor":"middle","font-size":10.5,fill:"#64748b"},"Critic score (0\u2013100)"));
    s.appendChild(svgEl("text",{x:13,y:(y0+y1)/2,"text-anchor":"middle","font-size":10.5,fill:"#64748b",transform:"rotate(-90 13 "+((y0+y1)/2)+")"},"Global sales (M)"));
    // correlation
    var n=pts.length, sx=0, sy=0, sxx=0, syy=0, sxy=0;
    pts.forEach(function(p){ var lx=Math.log(1+p.global); sx+=p.critic; sy+=lx; sxx+=p.critic*p.critic; syy+=lx*lx; sxy+=p.critic*lx; });
    var r = (n*sxy-sx*sy)/Math.sqrt((n*sxx-sx*sx)*(n*syy-sy*sy));
    // points (sampled drawing order so big titles sit on top)
    pts.sort(function(a,b){ return a.global-b.global; });
    pts.forEach(function(p){
      var clipped = p.global > yMax;
      var cy = clipped ? y1+4 : Y(p.global);
      var c = svgEl("circle",{cx:X(p.critic).toFixed(1),cy:cy.toFixed(1),r:clipped?4:2.2,fill:clipped?"#e9a23b":"#2f7ac4","fill-opacity":clipped?0.95:0.34,stroke:clipped?"#b97a14":"none","stroke-width":clipped?1:0});
      c.appendChild(svgEl("title",null, p.name+" ("+p.platform+", "+p.year+") \u2014 critic "+p.critic+", global "+fmtM(p.global)));
      s.appendChild(c);
    });
    // correlation annotation (top-left of plot, away from the dense data)
    s.appendChild(svgEl("text",{x:x0+8,y:y1+14,"text-anchor":"start","font-size":10.5,"font-weight":700,fill:"#0f2e54"},"r = "+r.toFixed(2)+" (n = "+fmtInt(n)+" scored games)"));
    var clippedCount = pts.filter(function(p){return p.global>yMax;}).length;
    if (clippedCount) s.appendChild(svgEl("text",{x:x0+8,y:y1+27,"text-anchor":"start","font-size":9.5,fill:"#94a3b8"}, clippedCount+" games > "+yMax+"M plotted on the top edge"));
    s.appendChild(svgEl("line",{x1:x0,x2:x1,y1:y0,y2:y0,stroke:"#cbd5e1","stroke-width":1}));
  }

  // ---- Chart: stacked bars family by region --------------------------------
  function drawFamily(data){
    var W=520,H=330;
    var s = makeSvg("chart-family", W, H);
    var fams = {};
    data.forEach(function(r){
      var f = fams[r.family] || (fams[r.family]={na:0,eu:0,jp:0,other:0,total:0});
      f.na+=r.na; f.eu+=r.eu; f.jp+=r.jp; f.other+=r.other; f.total+=r.na+r.eu+r.jp+r.other;
    });
    var list = Object.keys(fams).map(function(k){ return {family:k, v:fams[k]}; }).filter(function(d){return d.v.total>0;}).sort(function(a,b){return b.v.total-a.v.total;}).slice(0,6);
    if (!list.length){ s.appendChild(svgEl("text",{x:W/2,y:H/2,"text-anchor":"middle","font-size":12,fill:"#94a3b8"},"No data")); return; }
    var pad={l:124,r:58,t:10,b:28};
    var rowH=(H-pad.t-pad.b)/list.length;
    var maxV=Math.max.apply(null,list.map(function(d){return d.v.total;}));
    var bw=W-pad.l-pad.r;
    var keys=["na","eu","jp","other"];
    list.forEach(function(d,i){
      var y=pad.t+i*rowH, bh=Math.min(24,rowH*0.62), by=y+(rowH-bh)/2, x=pad.l;
      s.appendChild(svgEl("text",{x:pad.l-8,y:y+rowH/2+4,"text-anchor":"end","font-size":11,"fill":"#475569"},d.family));
      keys.forEach(function(k){
        var w=d.v[k]/maxV*bw;
        if (w>0){
          var rect=svgEl("rect",{x:x,y:by,width:Math.max(w,0.5),height:bh,fill:REGION_COLORS[k]});
          rect.appendChild(svgEl("title",null,d.family+" \u2014 "+k.toUpperCase()+": "+fmtM(d.v[k])));
          s.appendChild(rect);
        }
        x+=w;
      });
      s.appendChild(svgEl("text",{x:x+7,y:y+rowH/2+4,"font-size":11,"font-weight":700,fill:"#0f2e54"},fmtM(d.v.total)));
    });
    // legend
    var lx=pad.l;
    keys.forEach(function(k){
      s.appendChild(svgEl("rect",{x:lx,y:H-14,width:9,height:9,rx:2,fill:REGION_COLORS[k]}));
      s.appendChild(svgEl("text",{x:lx+13,y:H-6,"font-size":10,fill:"#64748b"}, k==="na"?"N. America":k==="eu"?"Europe":k==="jp"?"Japan":"Other"));
      lx += k==="na"?86:66;
    });
  }

  // ---- Chart: publishers ---------------------------------------------------
  function drawPublishers(data){
    var W=1320,H=172;
    var s = makeSvg("chart-pub", W, H);
    var pubs = {};
    data.forEach(function(r){
      if (r.publisher === "Unknown Publisher") return;
      var p = pubs[r.publisher] || (pubs[r.publisher]={sales:0,games:0,cs:0,cn:0});
      p.sales += metricOf(r); p.games++;
      if (r.critic>0){ p.cs+=r.critic; p.cn++; }
    });
    var list = Object.keys(pubs).map(function(k){ return {label:k, value:pubs[k].sales, games:pubs[k].games, critic:pubs[k].cn?pubs[k].cs/pubs[k].cn:null}; })
      .sort(function(a,b){return b.value-a.value;}).slice(0,10);
    if (!list.length){ s.appendChild(svgEl("text",{x:W/2,y:H/2,"text-anchor":"middle","font-size":12,fill:"#94a3b8"},"No data")); return; }
    var cols = Math.min(5, list.length), rowsN = Math.ceil(list.length/cols);
    var cellW = (W-20)/cols, cellH = (H-10)/rowsN;
    var maxV = list[0].value || 1;
    list.forEach(function(d,i){
      var col=i%cols, row=Math.floor(i/cols);
      var x=10+col*cellW, y=8+row*cellH;
      var rank=i+1;
      s.appendChild(svgEl("text",{x:x,y:y+12,"font-size":10,"font-weight":700,fill:"#94a3b8"}, "#"+rank));
      var nm = svgEl("text",{x:x+24,y:y+12,"font-size":12,"font-weight":700,fill:"#111a2b"}, trunc(d.label, 22));
      nm.appendChild(svgEl("title",null,d.label));
      s.appendChild(nm);
      s.appendChild(svgEl("text",{x:x+cellW-26,y:y+12,"font-size":11,"font-weight":700,fill:"#0f2e54","text-anchor":"end"}, fmtM(d.value)));
      var bw = cellW-52, bx = x+24, by = y+22, bh=10;
      s.appendChild(svgEl("rect",{x:bx,y:by,width:bw,height:bh,rx:5,fill:"#f1f5f9"}));
      var bar = svgEl("rect",{x:bx,y:by,width:Math.max(3,d.value/maxV*bw),height:bh,rx:5,fill:"#2f7ac4"});
      bar.appendChild(svgEl("title",null,d.label+": "+fmtM(d.value)+" \u00b7 "+fmtInt(d.games)+" games"+(d.critic?" \u00b7 avg critic "+d.critic.toFixed(1):"")));
      s.appendChild(bar);
      s.appendChild(svgEl("text",{x:bx,y:by+25,"font-size":10,fill:"#94a3b8"}, fmtInt(d.games)+" games"+(d.critic?" \u00b7 avg critic "+d.critic.toFixed(1):" \u00b7 no scores")));
    });
  }

  // ---- Main render ---------------------------------------------------------
  function render(){
    var data = filtered(), m = state.metric;
    var total = 0, criticSum = 0, criticN = 0;
    var genreSales = {};
    data.forEach(function(r){
      total += metricOf(r);
      if (r.critic>0){ criticSum += r.critic; criticN++; }
      genreSales[r.genre] = (genreSales[r.genre]||0) + metricOf(r);
    });
    // KPIs
    byId("k1-label").textContent = metricLabel()+" sales";
    byId("k1-value").textContent = fmtM(total);
    byId("k1-note").textContent = total>0 ? ((total/ (data.reduce(function(a,r){return a+r.global;},0)||1))*100).toFixed(1)+"% of global sales in view" : "";
    byId("k2-value").textContent = fmtInt(data.length);
    byId("k2-note").textContent = state.from+"\u2013"+state.to + (state.genre!=="All"?" \u00b7 "+state.genre:"") + (state.family!=="All"?" \u00b7 "+state.family:"");
    byId("k3-value").textContent = criticN ? (criticSum/criticN).toFixed(1) : "\u2013";
    byId("k3-note").textContent = criticN ? "from "+fmtInt(criticN)+" scored games ("+fmtInt(data.length-criticN)+" unscored)" : "no scored games in view";
    var gList = Object.keys(genreSales).map(function(g){ return {label:g, value:genreSales[g]}; }).sort(function(a,b){return b.value-a.value;});
    byId("k4-value").textContent = gList.length ? gList[0].label : "\u2013";
    byId("k4-note").textContent = gList.length ? fmtM(gList[0].value)+" in "+metricLabel().toLowerCase()+" sales" : "";
    byId("sub-year").textContent = metricLabel()+" sales by release year (millions)";
    byId("sub-top").textContent = "Highest "+metricLabel().toLowerCase()+" sales in the current view (millions)";
    byId("sub-genre").textContent = "Total "+metricLabel().toLowerCase()+" sales by genre (millions)";
    byId("sub-scatter").textContent = "Each dot is a scored game in the current view; log-scale correlation shown";
    byId("sub-pub").textContent = "Top 10 publishers by "+metricLabel().toLowerCase()+" sales in the current view";

    drawYear(data, m);
    drawRegion(data);
    var top = data.slice().sort(function(a,b){ return metricOf(b)-metricOf(a); }).slice(0,10)
      .map(function(r){ return {label:r.name+" ("+r.platform+")", value:metricOf(r), raw:r}; });
    drawHBars("chart-topgames", top, function(){ return "#1a4f8c"; }, 600, 340, function(d,short){ return short?fmtM(d.value):fmtM(d.value); }, 250);
    drawHBars("chart-genre", gList, function(){ return "#2f7ac4"; }, 600, 340, function(d,short){ return short?fmtM(d.value):fmtM(d.value); }, 108);
    drawScatter(data);
    drawFamily(data);
    drawPublishers(data);
  }

  render();
  window.__dashboardReady = true;
})();
</script>
</body>
</html>
"""


def build_html(rows):
    data = [[r["Name"], r["Platform"], r["Platform_Family"], r["Year_of_Release"] or 0, r["Genre"],
             r["Publisher"], r["NA_Sales"], r["EU_Sales"], r["JP_Sales"], r["Other_Sales"],
             r["Global_Sales"], r["Critic_Score"] or 0, r["User_Score"] or 0] for r in rows]
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = TEMPLATE.replace("__DATA__", blob)
    path = OUT / "dashboard.html"
    path.write_text(html, encoding="utf-8")
    return path


def screenshot(html_path):
    if not CHROME.exists():
        print("Chrome not found, skipping screenshot")
        return None
    out_png = OUT / "dashboard_screenshot.png"
    url = html_path.resolve().as_uri()
    cmd = [
        str(CHROME), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
        "--force-device-scale-factor=2", "--window-size=1440,2160",
        "--virtual-time-budget=6000", f"--screenshot={out_png}", url,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    print("screenshot rc", res.returncode, out_png.exists(), res.stderr[-300:] if res.returncode else "")
    return out_png


def main():
    rows, _ = load_clean()
    shutil.copyfile(Path(__file__).resolve().parents[1] / "data" / "clean" / "video_games_clean.csv", OUT / "dashboard_data.csv")
    html_path = build_html(rows)
    print("wrote", html_path.name, html_path.stat().st_size, "bytes")
    if "--no-shot" not in __import__("sys").argv:
        screenshot(html_path)


if __name__ == "__main__":
    main()
