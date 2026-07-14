#!/usr/bin/env python3
"""
Garuda · UC VIEWER — one CLEAN, simple HTML per use-case CSV (like make_matched_page.py, but for every UC output).
ONE generator → a browsable page for ANY UC CSV: search · auto-filters · sortable columns. For UC1 it also shows a
product's full rivals on row-click (joins PRODUCT_RIVALS.csv). Local file, re-runnable — no publishing, no per-UC code.
Goal (Roshan): FULL CLARITY, nice + simple look — the CSV is the foundation; this just lets a human SEE it clearly.
Run:  GARUDA_CATEGORY=cold-drinks-juices python3 make_uc_viewer.py     → writes <category>/_viewers/<UC>.html
"""
import os, csv, json, html, glob, collections
import subcategories as SC

CAT = os.environ.get("GARUDA_CATEGORY", "cold-drinks-juices")
CATDIR = os.path.join(SC.ROOT, "garuda-intel", CAT)
OUT = os.path.join(CATDIR, "_viewers")
os.makedirs(OUT, exist_ok=True)

# the client/report CSVs worth viewing (skip internal _*.json and raw clean files)
UC_FILES = sorted(f for f in glob.glob(os.path.join(CATDIR, "*.csv"))
                  if os.path.basename(f)[0].isupper())

def numeric(vals):
    n = 0
    for v in vals:
        if v in ("", None): continue
        try: float(str(v).replace("%", "").replace("+", "")); n += 1
        except ValueError: return False
    return n > 0

def build(csv_path):
    rows = list(csv.DictReader(open(csv_path)))
    if not rows: return None
    cols = list(rows[0].keys())
    name = os.path.basename(csv_path).replace(".csv", "")
    # rivals join for UC1
    rivals = {}; rival_prod_map = {}
    if "PRICE_BENCHMARK" in name:
        pr = os.path.join(CATDIR, "PRODUCT_RIVALS.csv")
        if os.path.exists(pr):
            rnames = collections.defaultdict(list); rprod = collections.defaultdict(list)
            for r in csv.DictReader(open(pr)):
                rnames[r["your_product"]].append(r["rival_brand"])          # names-only (brand) for the column
                rprod[r["your_product"]].append(r["rival_product"])         # full rival product → drill-down
            rivals = {k: list(dict.fromkeys(v)) for k, v in rnames.items()}
            rival_prod_map = {k: list(dict.fromkeys(v)) for k, v in rprod.items()}
    # index every row + product→indices, so a click can pull each rival's FULL record from the same data
    for i, r in enumerate(rows): r["_i"] = i
    by_product = collections.defaultdict(list)
    for r in rows: by_product[r.get("product", "")].append(r["_i"])
    for r in rows:
        if rivals:
            r["rivals"] = "; ".join(rivals.get(r.get("product", ""), []))   # visible names column
            idx = []
            for rp in rival_prod_map.get(r.get("product", ""), []):
                idx += by_product.get(rp, [])
            r["_rival_idx"] = sorted(set(idx))                              # rival rows' indices (full data)
        else:
            r["_rival_idx"] = []
    if rivals and "rivals" not in cols:
        cols.append("rivals")
    # which columns are numeric (right-align) and which make good filters (low-cardinality text)
    numcols = [c for c in cols if numeric([r.get(c) for r in rows])]
    _elig = [c for c in cols if c not in numcols
             and 1 < len(set((r.get(c) or "") for r in rows)) <= 20
             and c not in ("cly_id", "product", "pincode", "snapshot_date")]
    # surface the MOST useful filters first (platform/position/verdict…), not just column order
    _pref = ["platform", "position", "verdict", "status", "match_level", "segment", "subcategory", "type", "flag", "sugar", "format"]
    filtercols = sorted(_elig, key=lambda c: _pref.index(c) if c in _pref else 99)
    snapshot = rows[0].get("snapshot_date", ""); city = rows[0].get("city", "")
    payload = {"cols": cols, "rows": rows, "numcols": numcols, "filtercols": filtercols[:4],
               "hasRivals": bool(rivals), "name": name, "cat": CAT, "snapshot": snapshot, "city": city,
               "count": len(rows)}
    page = TEMPLATE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    page = page.replace("__TITLE__", html.escape(f"{name} · {CAT}"))
    out = os.path.join(OUT, name + ".html")
    open(out, "w").write(page)
    return out, len(rows)

TEMPLATE = r'''<title>__TITLE__</title>
<style>
:root{--bg:#f6f7f9;--surface:#fff;--surface2:#fafbfc;--border:#e6e9ed;--text:#1e252c;--muted:#6b7684;--accent:#0e7c86;
  --pos:#c0392b;--neg:#1e7d4f;--posbg:#fbeae7;--negbg:#e8f5ee;}
@media(prefers-color-scheme:dark){:root{--bg:#0f1418;--surface:#171d24;--surface2:#1c242c;--border:#2a333d;--text:#e7ebef;
  --muted:#8b97a6;--accent:#41b8c2;--pos:#f0776a;--neg:#5fd196;--posbg:#3a201d;--negbg:#18302600;}}
:root[data-theme=light]{--bg:#f6f7f9;--surface:#fff;--border:#e6e9ed;--text:#1e252c;--muted:#6b7684;--surface2:#fafbfc;--accent:#0e7c86;--pos:#c0392b;--neg:#1e7d4f;--posbg:#fbeae7;--negbg:#e8f5ee;}
:root[data-theme=dark]{--bg:#0f1418;--surface:#171d24;--border:#2a333d;--text:#e7ebef;--muted:#8b97a6;--surface2:#1c242c;--accent:#41b8c2;--pos:#f0776a;--neg:#5fd196;--posbg:#3a201d;--negbg:#183026;}
*{box-sizing:border-box}
body,.wrap{font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--text);background:var(--bg)}
.wrap{padding:22px 26px 60px;max-width:none;margin:0}
h1{font-size:19px;margin:0 0 3px;letter-spacing:-.01em;text-wrap:balance}
.sub{color:var(--muted);font-size:13px;margin:0 0 18px}
.bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:14px;position:sticky;top:0;background:var(--bg);padding:10px 0;z-index:5}
input,select{font:inherit;font-size:13px;padding:8px 11px;border:1px solid var(--border);border-radius:9px;background:var(--surface);color:var(--text)}
input[type=search]{flex:1;min-width:200px}
input:focus,select:focus{outline:2px solid var(--accent);outline-offset:0}
.count{color:var(--muted);font-size:12px;margin-left:auto}
.tablewrap{overflow-x:auto;border:1px solid var(--border);border-radius:13px;background:var(--surface)}
table{border-collapse:collapse;width:100%;font-size:13px}
thead th{position:sticky;top:0;background:var(--surface2);text-align:left;padding:10px 11px;font-size:11px;
  text-transform:uppercase;letter-spacing:.04em;color:var(--muted);border-bottom:1px solid var(--border);cursor:pointer;white-space:nowrap;user-select:none}
thead th:hover{color:var(--text)}
th.num,td.num{text-align:right;font-variant-numeric:tabular-nums}
tbody td{padding:9px 11px;border-bottom:1px solid var(--border);vertical-align:top;white-space:nowrap}
tbody td.wrap-cell{white-space:normal;min-width:220px}
tbody tr.row:hover{background:var(--surface2)}
tr.clickable{cursor:pointer}
.gap-pos{color:var(--pos);font-weight:600}.gap-neg{color:var(--neg);font-weight:600}
.chev{color:var(--muted);font-size:10px;margin-right:5px}
tr.detail td{background:var(--surface2);padding:11px 15px;white-space:normal}
.rlab{color:var(--muted);text-transform:uppercase;font-size:10px;letter-spacing:.05em;margin-bottom:8px}
.subwrap{overflow-x:auto;border:1px solid var(--border);border-radius:9px;background:var(--surface)}
table.sub{border-collapse:collapse;width:100%;font-size:12px}
table.sub th{background:var(--surface);text-align:left;padding:7px 9px;font-size:10px;text-transform:uppercase;
  letter-spacing:.03em;color:var(--muted);border-bottom:1px solid var(--border);white-space:nowrap}
table.sub td{padding:6px 9px;border-bottom:1px solid var(--border);white-space:nowrap}
table.sub tr:last-child td{border-bottom:none}
.foot{color:var(--muted);font-size:11px;margin-top:14px}
</style>
<div class="wrap">
  <h1 id="h1"></h1>
  <p class="sub" id="sub"></p>
  <div class="bar">
    <input type="search" id="q" placeholder="Search...">
    <span id="filters"></span>
    <span class="count" id="count"></span>
  </div>
  <div class="tablewrap"><table><thead><tr id="head"></tr></thead><tbody id="tb"></tbody></table></div>
  <p class="foot">Garuda foundation viewer &mdash; read-only. Regenerate with make_uc_viewer.py.</p>
</div>
<script>
const P=__PAYLOAD__;
const num=v=>{if(v==null||v==="")return null;const n=parseFloat(String(v).replace("%","").replace("+",""));return isNaN(n)?null:n;};
const isNum=c=>P.numcols.includes(c);
let sortK=null,sortDir=1,open=new Set();
const $=id=>document.getElementById(id);
$("h1").textContent=P.name.replace(/_/g," ")+"  ·  "+P.cat;
$("sub").textContent=(P.city||"")+"  ·  snapshot "+(P.snapshot||"")+"  ·  "+P.count+" rows  ·  click a row for detail";
// header
$("head").innerHTML=P.cols.map(c=>`<th data-k="${c}" class="${isNum(c)?"num":""}">${c.replace(/_/g," ")}</th>`).join("");
// filters
$("filters").innerHTML=P.filtercols.map(c=>{
  const opts=[...new Set(P.rows.map(r=>r[c]||"").filter(x=>x!==""))].sort();
  return `<select data-f="${c}"><option value="">All ${c.replace(/_/g," ")}</option>`+opts.map(o=>`<option>${o}</option>`).join("")+`</select>`;
}).join("");
function filtered(){
  const q=$("q").value.toLowerCase();
  const fs=[...document.querySelectorAll("[data-f]")].map(s=>[s.dataset.f,s.value]).filter(x=>x[1]);
  return P.rows.filter(r=>{
    for(const[k,v]of fs)if((r[k]||"")!==v)return false;
    if(q&&!P.cols.some(c=>String(r[c]||"").toLowerCase().includes(q)))return false;
    return true;
  });
}
function sortRows(rs){if(!sortK)return rs;const n=isNum(sortK);return rs.slice().sort((a,b)=>{
  let x=a[sortK],y=b[sortK];if(n){x=num(x)??-1e15;y=num(y)??-1e15;return(x-y)*sortDir;}
  return String(x).localeCompare(String(y))*sortDir;});}
function cell(r,c){
  let v=r[c]==null||r[c]===""?"—":r[c];
  if((c==="gap_rs_per_unit"||c==="vs_rivals_pct")&&num(r[c])!=null){
    const g=num(r[c]);return `<td class="num ${g>0?"gap-pos":"gap-neg"}">${g>0?"+":""}${v}</td>`;}
  const cls=isNum(c)?"num":(c==="product"||c==="opportunity"||c==="rivals_who_have_it"||c==="action"||c==="rivals"?"wrap-cell":"");
  return `<td class="${cls}">${String(v).replace(/</g,"&lt;")}</td>`;
}
function render(){
  const rs=sortRows(filtered());
  $("count").textContent=rs.length+" of "+P.count;
  const tb=$("tb");tb.innerHTML="";
  rs.forEach(r=>{
    const id=(r.cly_id||"")+"|"+(r.product||"")+"|"+(r.platform||"")+"|"+(r.brand||"");
    const tr=document.createElement("tr");tr.className="row"+(P.hasRivals?" clickable":"");
    tr.innerHTML=P.cols.map((c,i)=>{
      if(i===0&&P.hasRivals)return `<td><span class="chev">${open.has(id)?"▼":"▶"}</span>${String(r[c]==null||r[c]===""?"—":r[c]).replace(/</g,"&lt;")}</td>`;
      return cell(r,c);}).join("");
    if(P.hasRivals)tr.onclick=()=>{open.has(id)?open.delete(id):open.add(id);render();};
    tb.appendChild(tr);
    if(P.hasRivals&&open.has(id)){
      const dr=document.createElement("tr");dr.className="detail";
      const rrows=(r._rival_idx||[]).map(i=>P.rows[i]);
      const sc=P.cols.filter(c=>c!=="rivals");   // full fields, minus the names-only col
      let inner;
      if(rrows.length){
        inner=`<div class="rlab">Rivals compared (${rrows.length}) — full data</div>`+
          `<div class="subwrap"><table class="sub"><thead><tr>`+
          sc.map(c=>`<th class="${isNum(c)?"num":""}">${c.replace(/_/g," ")}</th>`).join("")+
          `</tr></thead><tbody>`+
          rrows.map(rr=>`<tr>`+sc.map(c=>cell(rr,c)).join("")+`</tr>`).join("")+
          `</tbody></table></div>`;
      } else inner=`<div class="rlab">no rival matched (uncontested)</div>`;
      dr.innerHTML=`<td colspan="${P.cols.length}">${inner}</td>`;
      tb.appendChild(dr);
    }
  });
}
$("q").addEventListener("input",render);
document.querySelectorAll("[data-f]").forEach(s=>s.addEventListener("change",render));
$("head").querySelectorAll("th").forEach(th=>th.onclick=()=>{const k=th.dataset.k;if(sortK===k)sortDir*=-1;else{sortK=k;sortDir=1;}render();});
render();
</script>'''

if __name__ == "__main__":
    made = []
    for f in UC_FILES:
        r = build(f)
        if r: made.append(r)
    print(f"[{CAT}] UC viewers → {OUT}")
    for path, n in made:
        print(f"   {os.path.basename(path):40s} {n:5d} rows")
