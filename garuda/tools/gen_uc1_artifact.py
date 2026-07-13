#!/usr/bin/env python3
"""Generate the UC1 verification artifact (per-platform table). Keeper tool — edit + re-run to refresh.
Run: python3 garuda/tools/gen_uc1_artifact.py  → writes uc1_benchmark.html to the scratchpad."""
import csv, json, html, os
cats=[('cold-drinks-juices','Cold Drinks & Juices'),('biscuits','Biscuits'),('chips-namkeen','Chips & Namkeen')]
HERE=os.path.dirname(os.path.abspath(__file__))
BASE=os.path.join(HERE,"..","..","garuda-intel")
SCRATCH="/tmp/claude-1000/-home-roshan-Music-ClyminCI-product/63bb9905-4861-4eb8-9e45-5db4a83bb00c/scratchpad"
os.makedirs(SCRATCH,exist_ok=True)
def pack(rows):
    o=[]
    for r in rows:
        o.append({"id":r["cly_id"],"g":r["rival_group"],"b":r["brand"],"p":r["product"],"fl":r["flavour"],"sug":r.get("sugar",""),
            "fmt":r["format"],"sb":r["size_band"],"sz":r["pack_size"],"us":r.get("unit_size",""),"pc":r.get("pack_count",""),"u":r["unit"],
            "bl_rs":r["blinkit_rs"],"bl_pct":r["blinkit_vs_rivals_pct"],"bl_riv":r["blinkit_cheapest_rival"],
            "in_rs":r["instamart_rs"],"in_pct":r["instamart_vs_rivals_pct"],"in_riv":r["instamart_cheapest_rival"],
            "ze_rs":r["zepto_rs"],"ze_pct":r["zepto_vs_rivals_pct"],"ze_riv":r["zepto_cheapest_rival"],
            "n":r["n_platforms_compared"],"v":r["verdict"],"note":r["confidence"],"sub":r["subcategory"]})
    return o
data={k:pack(list(csv.DictReader(open(f"{BASE}/{k}/UC1_PRICE_BENCHMARK.csv")))) for k,_ in cats}
r0=list(csv.DictReader(open(f"{BASE}/cold-drinks-juices/UC1_PRICE_BENCHMARK.csv")))[0]
loc={"pincode":r0["pincode"],"city":r0["city"],"snapshot":r0["snapshot_date"]}
BLOB=json.dumps({"cats":[{"key":k,"label":l} for k,l in cats],"data":data,"loc":loc},ensure_ascii=False)
DOC=r"""<title>UC1 Price Benchmark — Per-Platform (audited)</title>
<style>
:root{--bg:#f6f8fa;--surface:#fff;--surface-2:#fbfcfd;--text:#161c22;--muted:#5c6773;--border:#e4e8ee;--accent:#0e7490;--accent-soft:#e0f2f7;--above-fg:#b45309;--above-bg:#fdf1e0;--below-fg:#15803d;--below-bg:#e7f6ec;--cov-fg:#6b7280;--cov-bg:#f0f1f3;--held-fg:#9333ea;--held-bg:#f3e8ff;--riv-bg:#f0f7f9;--mono:ui-monospace,"SF Mono",Menlo,Consolas,monospace;--sans:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
@media (prefers-color-scheme:dark){:root{--bg:#0e1216;--surface:#151b21;--surface-2:#121820;--text:#e7ecf1;--muted:#8994a1;--border:#252e38;--accent:#38bdf8;--accent-soft:#0c2b38;--above-fg:#f0b45e;--above-bg:#3a2a12;--below-fg:#6ee79f;--below-bg:#123020;--cov-fg:#8b96a3;--cov-bg:#191f26;--held-fg:#c99df5;--held-bg:#2a1840;--riv-bg:#101a20}}
:root[data-theme="dark"]{--bg:#0e1216;--surface:#151b21;--surface-2:#121820;--text:#e7ecf1;--muted:#8994a1;--border:#252e38;--accent:#38bdf8;--accent-soft:#0c2b38;--above-fg:#f0b45e;--above-bg:#3a2a12;--below-fg:#6ee79f;--below-bg:#123020;--cov-fg:#8b96a3;--cov-bg:#191f26;--held-fg:#c99df5;--held-bg:#2a1840;--riv-bg:#101a20}
:root[data-theme="light"]{--bg:#f6f8fa;--surface:#fff;--surface-2:#fbfcfd;--text:#161c22;--muted:#5c6773;--border:#e4e8ee;--accent:#0e7490;--accent-soft:#e0f2f7;--above-fg:#b45309;--above-bg:#fdf1e0;--below-fg:#15803d;--below-bg:#e7f6ec;--cov-fg:#6b7280;--cov-bg:#f0f1f3;--held-fg:#9333ea;--held-bg:#f3e8ff;--riv-bg:#f0f7f9}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font-family:var(--sans);font-size:14px;line-height:1.45}
.wrap{max-width:1320px;margin:0 auto;padding:26px 18px 90px}
header.top{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:16px}
h1{font-size:21px;font-weight:650;margin:0}.sub{color:var(--muted);font-size:13px;margin-top:3px;max-width:80ch}
.loc{font-family:var(--mono);font-size:12px;color:var(--muted);text-align:right;line-height:1.6}.loc b{color:var(--text)}
.cards{display:grid;grid-template-columns:repeat(6,1fr);gap:10px;margin:18px 0 6px}@media(max-width:820px){.cards{grid-template-columns:repeat(3,1fr)}}
.card{background:var(--surface);border:1px solid var(--border);border-radius:9px;padding:10px 12px}
.card .n{font-size:20px;font-weight:660;font-variant-numeric:tabular-nums}.card .l{font-size:10.5px;color:var(--muted);text-transform:uppercase;letter-spacing:.05em;margin-top:2px}
.card.accent .n{color:var(--accent)}.card.above .n{color:var(--above-fg)}.card.held .n{color:var(--held-fg)}.card.cov .n{color:var(--cov-fg)}
.controls{display:flex;flex-wrap:wrap;gap:9px;align-items:center;margin:14px 0 8px;position:sticky;top:0;background:var(--bg);padding:9px 0;z-index:5}
.tabs,.chips{display:flex;gap:6px;flex-wrap:wrap}
button.tab,button.chip,button.tool{font:inherit;font-size:12.5px;cursor:pointer;border-radius:7px;border:1px solid var(--border);background:var(--surface);color:var(--muted);padding:6px 11px}
button.tab[aria-selected="true"]{background:var(--accent);border-color:var(--accent);color:#fff}
button.chip[aria-pressed="true"]{background:var(--accent-soft);border-color:var(--accent);color:var(--accent);font-weight:600}
select,input.search{font:inherit;font-size:12.5px;padding:6px 10px;border-radius:7px;border:1px solid var(--border);background:var(--surface);color:var(--text)}
input.search{min-width:150px;margin-left:auto}
button:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.tablewrap{overflow-x:auto;border:1px solid var(--border);border-radius:11px;background:var(--surface)}
table{border-collapse:collapse;width:100%;font-size:12.6px}
thead th{position:sticky;top:0;background:var(--surface-2);text-align:left;font-weight:600;color:var(--muted);font-size:10.5px;text-transform:uppercase;letter-spacing:.04em;padding:9px 10px;border-bottom:1px solid var(--border);white-space:nowrap}
thead th.app{text-align:center;border-left:1px solid var(--border)}
tbody td{padding:8px 10px;border-bottom:1px solid var(--border);vertical-align:top}
tbody td.app{text-align:center;border-left:1px solid var(--border)}
tr.main.expandable{cursor:pointer}tr.main.expandable:hover{background:var(--surface-2)}tr.main.open{background:var(--accent-soft)}
tr.riv{background:var(--riv-bg)}tr.riv td{border-bottom:1px solid var(--border);padding-top:6px;padding-bottom:6px}
tr.riv.last td{border-bottom:2px solid var(--accent-soft)}
.rivtag{font-size:10px;color:var(--muted)}.arrow{color:var(--accent);padding-left:8px}
.num{font-variant-numeric:tabular-nums;text-align:right;font-family:var(--mono);font-size:12px;white-space:nowrap}
.brand{font-weight:600;white-space:nowrap;text-transform:capitalize}.prod{max-width:200px}.grp{color:var(--muted);font-size:11.4px;max-width:150px}.dim{color:var(--muted)}
.exp{color:var(--accent);font-weight:700;display:inline-block;width:12px}
.rs{font-family:var(--mono);font-variant-numeric:tabular-nums;font-size:12px}
.pc{font-size:11px;font-weight:600;font-family:var(--mono)}.pc.pos{color:var(--above-fg)}.pc.neg{color:var(--below-fg)}.pc.z{color:var(--muted);font-weight:400}
.gap{font-size:10.5px;font-family:var(--mono);color:var(--muted)}
.tag{display:inline-block;font-size:11px;padding:1px 7px;border-radius:20px;font-weight:600}
.v-above{background:var(--above-bg);color:var(--above-fg)}.v-cov{background:var(--cov-bg);color:var(--cov-fg)}.v-mix{background:var(--accent-soft);color:var(--accent)}.v-held{background:var(--held-bg);color:var(--held-fg)}
.fmt{font-size:11px;color:var(--muted);text-transform:capitalize}.count{color:var(--muted);font-size:12.5px;margin:8px 2px}
.covnote{color:var(--muted);font-size:12.5px}
.legend{font-size:11.5px;color:var(--muted);margin-top:14px;display:flex;gap:14px;flex-wrap:wrap}.legend span{display:inline-flex;align-items:center;gap:5px}.dot{width:9px;height:9px;border-radius:3px;display:inline-block}
.hint{font-size:12px;color:var(--accent);margin:2px 2px 0}
</style>
<div class="wrap">
  <header class="top"><div><h1>UC1 · Price Benchmark <span style="color:var(--muted);font-weight:400">— per-platform · audited</span></h1>
  <div class="sub">Click a product → rivals appear as rows right below, same app columns (compare down each column). Rival = same flavour+tier+format+size (bottle AND total). % and ₹ gap vs the named cheapest rival.</div></div>
  <div class="loc">pincode <b>__PIN__</b><br>__CITY__ · snapshot <b>__SNAP__</b></div></header>
  <div class="cards" id="cards"></div>
  <div class="controls"><div class="tabs" id="tabs"></div>
  <select id="subfilter" aria-label="subcategory"></select>
  <div class="chips" id="chips"></div>
  <button class="tool" id="expandall">Open all ▾</button>
  <input class="search" id="search" type="search" placeholder="brand / product…" aria-label="filter"></div>
  <div class="hint">▸ Click rows to open (many stay open). Rival rows sit right under the product — read down a column to compare.</div>
  <div class="count" id="count"></div>
  <div class="tablewrap"><table><thead><tr>
    <th></th><th>Brand</th><th>Product</th><th>Flavour</th><th>Fmt</th><th>Size · group</th><th class="num">Pack</th>
    <th class="app">Blinkit</th><th class="app">Instamart</th><th class="app">Zepto</th><th>Standing</th>
  </tr></thead><tbody id="tb"></tbody></table></div>
  <div class="legend"><span><i class="dot" style="background:var(--above-fg)"></i> above (pricier)</span>
  <span><i class="dot" style="background:var(--below-fg)"></i> below (cheaper)</span>
  <span><i class="dot" style="background:var(--held-fg)"></i> held — verify</span>
  <span><i class="dot" style="background:var(--cov-fg)"></i> no rival in our data</span></div>
</div>
<script id="payload" type="application/json">__BLOB__</script>
<script>
const P=JSON.parse(document.getElementById('payload').textContent);
let cat=P.cats[0].key,vf='all',sub='all',q='',open=new Set();
const esc=s=>String(s==null?'':s);
const uz=x=>parseFloat(x.us||x.sz)||0;
const tz=x=>parseFloat(x.sz)||0;
const near=(a,b)=>a&&b&&Math.abs(a-b)/Math.max(a,b)<=0.25;
const gf=d=>`${d<0?'-':'+'}₹${Math.abs(Math.round(d*10)/10)}`;
const AP=[['bl','blinkit'],['in','instamart'],['ze','zepto']];
const isHeld=x=>x.v.indexOf('held')>=0;
const rivPrice=c=>{const m=(c||'').match(/([\d.]+)\s*$/);return m?parseFloat(m[1]):null;};
function rivalsOf(x){return (P.data[cat]||[]).filter(y=>y.g===x.g&&y.b!==x.b&&y.fmt===x.fmt&&y.sug===x.sug&&near(uz(x),uz(y))&&near(tz(x),tz(y))&&(y.bl_rs||y.in_rs||y.ze_rs));}
function rowsFor(){let r=P.data[cat]||[];
  if(sub!=='all')r=r.filter(x=>x.sub===sub);
  if(vf==='rivaled')r=r.filter(x=>x.n!=='0');
  else if(vf==='above')r=r.filter(x=>x.v.indexOf('above on')>=0);
  else if(vf==='below')r=r.filter(x=>x.v.indexOf('below on')>=0);
  else if(vf==='held')r=r.filter(isHeld);
  else if(vf==='cov')r=r.filter(x=>x.n==='0'&&!isHeld(x));
  if(q){const s=q.toLowerCase();r=r.filter(x=>(x.b+' '+x.p+' '+x.g).toLowerCase().includes(s));}
  return r.slice().sort((a,b)=>a.sub.localeCompare(b.sub)||a.g.localeCompare(b.g)||(parseFloat(a.bl_rs||a.in_rs||a.ze_rs)||0)-(parseFloat(b.bl_rs||b.in_rs||b.ze_rs)||0));}
function cards(){let r=P.data[cat]||[];if(sub!=='all')r=r.filter(x=>x.sub===sub);
  const C=[['Total',r.length,'accent'],['With rivals',r.filter(x=>x.n!=='0').length,'accent'],
    ['Above on an app',r.filter(x=>x.v.indexOf('above on')>=0).length,'above'],
    ['Below on an app',r.filter(x=>x.v.indexOf('below on')>=0).length,''],
    ['Held (verify)',r.filter(isHeld).length,'held'],
    ['No rival in data',r.filter(x=>x.n==='0'&&!isHeld(x)).length,'cov']];
  document.getElementById('cards').innerHTML=C.map(c=>`<div class="card ${c[2]}"><div class="n">${c[1]}</div><div class="l">${c[0]}</div></div>`).join('');}
function cell(x,pre,isRival,mineRs){const rs=x[pre+'_rs'];
  if(rs===''||rs==null)return '<span class="dim">—</span>';
  if(isRival){let g='';if(mineRs!=null){g=` <span class="gap">${gf(mineRs-parseFloat(rs))}</span>`;}
    return `<span class="rs dim">₹${esc(rs)}</span>${g}`;}
  const pct=x[pre+'_pct'];let p='';
  if(pct===''){p='<span class="pc z">'+(isHeld(x)?'held':'no rival')+'</span>';}
  else{const v=parseFloat(pct);const rp=rivPrice(x[pre+'_riv']);const diff=rp!=null?(parseFloat(rs)-rp):null;
    const g=diff!=null?` <span class="gap">(${gf(diff)})</span>`:'';
    p=`<span class="pc ${v>3?'pos':v<-3?'neg':'z'}">${v>=0?'+':''}${pct}%</span>${g}`;}
  return `<span class="rs">₹${esc(rs)}</span><br>${p}`;}
function rivalRows(x){
  if(isHeld(x))return `<tr class="riv last"><td></td><td colspan="10"><span class="covnote">⚠️ ${esc(x.note)}</span></td></tr>`;
  if(x.n==='0')return `<tr class="riv last"><td></td><td colspan="10"><span class="covnote">🏳️ ${esc(x.note)}</span></td></tr>`;
  const rivs=rivalsOf(x);
  if(!rivs.length)return `<tr class="riv last"><td></td><td colspan="10"><span class="covnote">no matched rival rows</span></td></tr>`;
  const mine={bl:parseFloat(x.bl_rs)||null,in:parseFloat(x.in_rs)||null,ze:parseFloat(x.ze_rs)||null};
  return rivs.map((y,i)=>`<tr class="riv ${i===rivs.length-1?'last':''}">
    <td></td><td class="brand dim"><span class="arrow">↳</span> ${esc(y.b)}</td><td class="prod dim">${esc(y.p)} <span class="rivtag">rival</span></td>
    <td></td><td></td><td></td><td class="num dim" style="font-size:11px">${esc(y.pc&&parseInt(y.pc)>1?y.us+'×'+y.pc:y.sz)}</td>
    <td class="app">${cell(y,'bl',true,mine.bl)}</td><td class="app">${cell(y,'in',true,mine.in)}</td><td class="app">${cell(y,'ze',true,mine.ze)}</td><td></td></tr>`).join('');}
function render(){cards();const r=rowsFor();
  document.getElementById('count').textContent=`${r.length} rows${(vf!=='all'||sub!=='all'||q)?' (filtered)':''} · ${open.size} open`;
  let h='';for(const x of r){const expandable=x.n!=='0'||x.note;const isopen=open.has(x.id);
    const tag=isHeld(x)?'<span class="tag v-held">⚠️ held — verify</span>':(x.n==='0'?'<span class="tag v-cov">no rival in data</span>':'<span class="tag '+(x.v.indexOf('above on')>=0?'v-above':'v-mix')+'">'+esc(x.v)+'</span>');
    h+=`<tr class="main ${expandable?'expandable':''} ${isopen?'open':''}" data-id="${esc(x.id)}" ${expandable?'tabindex="0"':''}>
      <td><span class="exp">${expandable?(isopen?'▾':'▸'):''}</span></td><td class="brand">${esc(x.b)}</td><td class="prod">${esc(x.p)}</td>
      <td class="dim">${esc(x.fl)}</td><td class="fmt">${esc(x.fmt)}</td><td class="grp">${esc(x.sb)} · ${esc(x.g)}</td>
      <td class="num" style="font-family:var(--mono);font-size:11px">${esc(x.pc&&parseInt(x.pc)>1?x.us+'×'+x.pc:x.sz)}</td>
      <td class="app">${cell(x,'bl')}</td><td class="app">${cell(x,'in')}</td><td class="app">${cell(x,'ze')}</td><td>${tag}</td></tr>`;
    if(isopen)h+=rivalRows(x);}
  document.getElementById('tb').innerHTML=h;
  document.querySelectorAll('tr.main.expandable').forEach(tr=>{const t=()=>{const id=tr.dataset.id;open.has(id)?open.delete(id):open.add(id);render();};tr.onclick=t;tr.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();t();}};});}
function fillSubs(){const subs=[...new Set((P.data[cat]||[]).map(x=>x.sub))].sort();
  document.getElementById('subfilter').innerHTML='<option value="all">All subcategories</option>'+subs.map(s=>`<option value="${esc(s)}">${esc(s)}</option>`).join('');}
function build(){
  document.getElementById('tabs').innerHTML=P.cats.map(c=>`<button class="tab" role="tab" data-k="${c.key}" aria-selected="${c.key===cat}">${c.label}</button>`).join('');
  const F=[['all','All'],['rivaled','With rivals'],['above','Above'],['below','Below'],['held','Held'],['cov','No rival']];
  document.getElementById('chips').innerHTML=F.map(f=>`<button class="chip" data-v="${f[0]}" aria-pressed="${f[0]===vf}">${f[1]}</button>`).join('');
  document.querySelectorAll('.tab').forEach(b=>b.onclick=()=>{cat=b.dataset.k;sub='all';open.clear();document.querySelectorAll('.tab').forEach(t=>t.setAttribute('aria-selected',t.dataset.k===cat));fillSubs();render();});
  document.querySelectorAll('.chip').forEach(b=>b.onclick=()=>{vf=b.dataset.v;document.querySelectorAll('.chip').forEach(c=>c.setAttribute('aria-pressed',c.dataset.v===vf));render();});
  document.getElementById('subfilter').onchange=e=>{sub=e.target.value;open.clear();render();};
  document.getElementById('search').oninput=e=>{q=e.target.value;render();};
  const ea=document.getElementById('expandall');ea.onclick=()=>{const r=rowsFor().filter(x=>x.n!=='0'||x.note);const allopen=r.length&&r.every(x=>open.has(x.id));if(allopen){open.clear();ea.textContent='Open all ▾';}else{r.forEach(x=>open.add(x.id));ea.textContent='Close all ▴';}render();};}
build();fillSubs();render();
</script>"""
DOC=DOC.replace("__PIN__",html.escape(loc["pincode"])).replace("__CITY__",html.escape(loc["city"])).replace("__SNAP__",html.escape(loc["snapshot"])).replace("__BLOB__",BLOB)
open(os.path.join(SCRATCH,"uc1_benchmark.html"),"w").write(DOC)
print("wrote",len(DOC),"bytes ->",os.path.join(SCRATCH,"uc1_benchmark.html"))
