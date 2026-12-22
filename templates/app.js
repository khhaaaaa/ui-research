/* Vẽ trang từ dữ liệu P (build.py nhúng vào page.html). build.py chép file này sang research/assets/. */
const T = P.taxonomy;
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const STAGES = T.facets.stage.values;
const WARN = new Set(T.facets.features.warn || []);
const catLabel = c => (T.categories[c] || {label:c}).label;
const stageTag = s => `<span class="tag st" style="--c:${STAGES[s]?.color||'#999'}">${esc(STAGES[s]?.label||s)}</span>`;
const crumb = extra => `<div class="crumb"><a href="${P.home}">← UI Research</a>${extra ? " / " + extra : ""}</div>`;
const fmtSource = c => `<a href="${esc(c.source_url)}" target="_blank" rel="noopener">${esc(c.source)} ↗</a>`;

/* ---------- lightbox ---------- */
let LB = [], cur = 0;
function openLB(list, i, contain){ LB = list.filter(x=>x.src); cur = Math.max(0, LB.indexOf(list[i])); $("lb").classList.toggle("contain", !!contain); paintLB(); $("lb").classList.add("open"); }
function paintLB(){ const x = LB[cur]; if(!x) return; $("lbImg").src = x.src; $("lbImg").alt = x.title;
  $("lbTag").innerHTML = x.tag || ""; $("lbTitle").innerHTML = x.url ? `<a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.title)}</a>` : esc(x.title);
  $("lbNote").textContent = x.note || ""; $("lbMeta").textContent = `${x.meta} · ${cur+1}/${LB.length}`; }
const stepLB = d => { cur = (cur + d + LB.length) % LB.length; paintLB(); };
$("lbPrev").onclick = () => stepLB(-1); $("lbNext").onclick = () => stepLB(1);
$("lbX").onclick = () => $("lb").classList.remove("open");
$("lb").onclick = e => { if(e.target.id === "lb") $("lb").classList.remove("open"); };
document.addEventListener("keydown", e => { if(!$("lb").classList.contains("open")) return;
  if(e.key==="ArrowRight") stepLB(1); if(e.key==="ArrowLeft") stepLB(-1); if(e.key==="Escape") $("lb").classList.remove("open"); });

/* ---------- flow ---------- */
function stagesIn(cols){ const used = new Set(cols.flatMap(c=>c.items.flatMap(i=>i.labels?.stage||[]))); return Object.keys(STAGES).filter(s=>used.has(s)); }
function flowBlocks(cols, withHead){
  const bars = `<div class="bars">${cols.map(c=>`<div class="bar-row"><b>${esc(c.attributes?.app || c.title)}</b>
    <div class="bar">${c.items.map(i=>{const s=(i.labels?.stage||[])[0];return `<span data-stage="${s}" data-jump="${c.id}-${i.order}" style="--c:${STAGES[s]?.color||'#999'}" title="${i.order}. ${esc(STAGES[s]?.label||'')}: ${esc(i.title)}">${i.order}</span>`}).join("")}</div>
    <small>${c.items.length} màn</small></div>`).join("")}</div>`;
  const strips = cols.map(c=>`<section class="flow">
    ${withHead ? `<div class="flow-head"><div><h3><span class="dot" style="background:${esc(c.attributes?.brand_color||'#888')}"></span>${esc(c.title)}</h3><p>${esc(c.summary)}</p></div>${fmtSource(c)}</div>` : ""}
    <div class="strip">${c.items.map((i,k)=>{const s=(i.labels?.stage||[])[0];return `<div class="screen" id="${c.id}-${i.order}" data-stage="${s}">
      <div class="phone" data-col="${c.id}" data-k="${k}">${i.src?`<img loading="lazy" src="${esc(i.src)}" alt="${esc(c.title)} màn ${i.order}: ${esc(i.title)}">`:""}<span class="num">${i.order}</span></div>
      ${s?stageTag(s):""}<h4>${esc(i.title)}</h4><p>${esc(i.note)}</p></div>`}).join("")}</div></section>`).join("");
  return {bars, strips};
}
function stageChips(cols){ return `<div class="row"><span class="label">Giai đoạn</span>${stagesIn(cols).map(s=>`<button class="chip stage" data-stage="${s}" aria-pressed="false" style="--c:${STAGES[s].color}"><i></i>${esc(STAGES[s].label)}</button>`).join("")}<button class="clear" id="clr">Bỏ lọc</button></div>`; }
function wireFlows(cols){
  const on = new Set();
  const apply = () => { document.querySelectorAll(".screen").forEach(el=>el.classList.toggle("hide", on.size>0 && !on.has(el.dataset.stage)));
    document.querySelectorAll(".bar span").forEach(el=>el.classList.toggle("dim", on.size>0 && !on.has(el.dataset.stage))); };
  document.querySelectorAll(".chip.stage").forEach(b=>b.onclick=()=>{ const s=b.dataset.stage; on.has(s)?on.delete(s):on.add(s); b.setAttribute("aria-pressed",on.has(s)); apply(); });
  $("clr").onclick = () => { on.clear(); document.querySelectorAll(".chip.stage").forEach(b=>b.setAttribute("aria-pressed","false")); apply(); };
  document.addEventListener("click", e => {
    const j = e.target.closest("[data-jump]"); if(j){ document.getElementById(j.dataset.jump)?.scrollIntoView({behavior:"smooth",block:"center",inline:"center"}); return; }
    const ph = e.target.closest(".phone"); if(!ph) return;
    const c = cols.find(x=>x.id===ph.dataset.col);
    const list = c.items.map(i=>({src:i.src,title:i.title,note:i.note,url:i.url,tag:(i.labels?.stage||[]).map(stageTag).join(""),meta:`${c.title} · màn ${i.order}`}));
    openLB(list, +ph.dataset.k, false);
  });
}

/* ---------- renderers ---------- */
const R = {};

function compTable(t){
  const rows = t.comparison_table || []; if(!rows.length) return "";
  return `<h2>So sánh nhanh</h2><table><thead><tr><th></th>${t.collections.map(c=>`<th>${esc(c.attributes?.app||c.title)}</th>`).join("")}</tr></thead><tbody>
    ${rows.map(r=>`<tr><td>${esc(r.dimension)}${r.auto?' <span class="tag" title="Build tự tính từ dữ liệu">tự tính</span>':''}</td>${t.collections.map(c=>`<td>${esc(r.values?.[c.id]||"")}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
}
function insightsBlock(t){
  const ins = t.insights || []; if(!ins.length) return "";
  return `<h2>Nhận xét</h2><div class="insights">${ins.map(b=>`<div class="ins"><h4>${esc(b.title)}</h4><ul>${(b.points||[]).map(p=>`<li>${esc(p)}</li>`).join("")}</ul></div>`).join("")}</div>`;
}
/* ---------- report: cùng khuôn cho component và flow (khuôn = P.report_spec, lấy từ file skill) ---------- */
function itemIndex(t){ const m = {}; t.collections.forEach(c=>c.items.forEach(i=>{ m[`${c.id}#${i.order}`] = {...i, col:c}; })); return m; }
function reportBlock(t){
  const rep = t.report, spec = P.report_spec; if(!rep || !spec) return "";
  const idx = itemIndex(t), multi = t.collections.length > 1;
  const refs = (p, sk, pi) => (p.refs||[]).length ? `<div class="refs">${p.refs.map((r,k)=>{const it=idx[r]; if(!it) return "";
      const lab = multi ? `${it.col.attributes?.app||it.col.title} ${it.order}` : `#${it.order}`;
      return `<button class="ref${t.type==="flow"?"":" contain"}" data-sk="${sk}" data-pi="${pi}" data-k="${k}" title="${esc(it.title)}">${it.src?`<img loading="lazy" src="${esc(it.src)}" alt="">`:""}<span>${esc(lab)}</span></button>`}).join("")}</div>` : "";
  const sec = s => { const v = rep[s.key]; if(!v || (Array.isArray(v) && !v.length)) return "";
    if(s.kind === "text") return `<div class="rsec wide"><h3>${esc(s.label)}</h3><p class="purpose">${esc(v)}</p></div>`;
    if(s.kind === "links") return `<div class="rsec wide"><h3>${esc(s.label)}</h3><ul class="links">${v.map(l=>`<li><a href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.label)} ↗</a>${l.note?` <span>${esc(l.note)}</span>`:""}</li>`).join("")}</ul></div>`;
    return `<div class="rsec rs-${esc(s.key)}"><h3>${esc(s.label)}</h3><ol>${v.map((p,pi)=>`<li><b>${esc(p.title)}</b>${p.note?`<p>${esc(p.note)}</p>`:""}${refs(p,s.key,pi)}</li>`).join("")}</ol></div>`; };
  return `<h2 id="report">Báo cáo</h2><section class="report">${spec.sections.map(sec).join("")}</section>`;
}
function wireReport(t){
  const idx = itemIndex(t), multi = t.collections.length > 1;
  document.addEventListener("click", e => { const b = e.target.closest(".ref"); if(!b) return;
    const list = (t.report[b.dataset.sk][+b.dataset.pi].refs||[]).map(r=>idx[r]).filter(Boolean)
      .map(i=>({src:i.src,title:i.title,note:i.note,url:i.url,tag:(i.labels?.stage||[]).map(stageTag).join(""),
                meta: multi ? `${i.col.title} · màn ${i.order}` : `${(i.labels?.design_system||[]).join(", ")} · #${i.order}`}));
    openLB(list, +b.dataset.k, t.type !== "flow"); });
}

function notesBlock(t){ return (t.notes||[]).map(s=>`<h2>${esc(s.heading)}</h2>${s.html}`).join(""); }

function flowPage(t){
  const cols = t.collections, fb = flowBlocks(cols, true);
  $("app").innerHTML = crumb(esc(catLabel(t.category))) + `
    <header class="top"><div><h1>${esc(t.title)}</h1><p class="lead">${esc(t.summary)}</p>
      <div class="sub">${cols.map(c=>`<span>${esc(c.title)}: ${c.items.length} màn · ${fmtSource(c)}</span>`).join("")}<span>${esc([...new Set(cols.map(c=>c.platform).filter(Boolean))].join(", "))}</span><span>Lấy ngày ${esc(t.fetched_at)}</span></div></div></header>
    ${reportBlock(t)}
    <div class="toolbar">${stageChips(cols)}</div>
    <h2>Tổng quan theo giai đoạn</h2>${fb.bars}
    ${compTable(t)}
    <h2>Chi tiết từng màn</h2>${fb.strips}
    ${insightsBlock(t)}${notesBlock(t)}
    <footer>Sinh từ data/${esc(t.topic)}.json. Muốn sửa nội dung thì sửa file đó rồi chạy scripts/research.py build.</footer>`;
  wireFlows(cols); wireReport(t);
}

function componentPage(t){
  const c = t.collections[0], ex = t.collections.flatMap(x=>x.items);
  const facets = ["tech","features"];
  const count = f => { const m = new Map(); ex.forEach(e=>(e.labels?.[f]||[]).forEach(v=>m.set(v,(m.get(v)||0)+1))); return [...m].sort((a,b)=>b[1]-a[1]); };
  const sys = e => (e.labels?.design_system||[]).join(", ");
  const n = f => ex.filter(e=>(e.labels?.features||[]).includes(f)).length;
  const stat = (v,l)=>`<div class="stat"><b>${v}</b><span>${l}</span></div>`;
  const aka = c.attributes?.other_names?.length ? `<div class="sub">Tên khác: ${esc(c.attributes.other_names.join(", "))}</div>` : "";
  $("app").innerHTML = crumb(esc(catLabel(t.category))) + `
    <header class="top"><div><h1>${esc((c.attributes?.emoji?c.attributes.emoji+" ":"")+t.title)}</h1><p class="lead">${esc(t.summary)}</p>${aka}
      <div class="sub"><span>Nguồn: ${t.collections.map(fmtSource).join(", ")}</span><span>Lấy ngày ${esc(t.fetched_at)}</span></div></div>
      <div class="stats">${stat(ex.length,"example")}${stat(new Set(ex.map(sys)).size,"design system")}${stat(n("Code examples"),"có code mẫu")}${stat(n("Accessibility"),"có mục a11y")}</div></header>
    ${reportBlock(t)}${t.report?`<h2>Tất cả example</h2>`:""}
    <div class="toolbar">
      <div class="row"><input type="search" id="q" placeholder="Tìm theo tên hoặc design system…">
        <select id="sort"><option value="sys">Sắp theo design system</option><option value="title">Sắp theo tên</option><option value="order">Thứ tự gốc</option></select>
        <button class="clear" id="clr">Bỏ lọc</button><span class="count" id="count"></span></div>
      ${facets.map(f=>`<div class="row"><span class="label">${esc(T.facets[f].label)}</span>${count(f).map(([v,k])=>`<button class="chip fc" data-f="${f}" data-v="${esc(v)}" aria-pressed="false">${esc(v)} <small>${k}</small></button>`).join("")}</div>`).join("")}
    </div><div class="grid" id="grid"></div>
    ${insightsBlock(t)}${notesBlock(t)}
    <footer>Sinh từ data/${esc(t.topic)}.json. Ảnh thuộc về các design system tương ứng, lưu để tham khảo.</footer>`;
  const sel = Object.fromEntries(facets.map(f=>[f,new Set()]));
  let shown = [];
  const render = () => {
    const q = $("q").value.trim().toLowerCase(), sk = $("sort").value;
    shown = ex.filter(e => (!q || (e.title+" "+sys(e)).toLowerCase().includes(q)) && facets.every(f=>[...sel[f]].every(v=>(e.labels?.[f]||[]).includes(v))));
    shown.sort((a,b)=> sk==="order" ? a.order-b.order : sk==="title" ? a.title.localeCompare(b.title)||sys(a).localeCompare(sys(b)) : sys(a).localeCompare(sys(b)));
    $("count").textContent = `${shown.length} / ${ex.length} example`;
    $("grid").innerHTML = shown.length ? shown.map((e,k)=>`<article class="card">
      <div class="thumb" data-k="${k}">${e.src?`<img loading="lazy" src="${esc(e.src)}" alt="${esc(e.title)} – ${esc(sys(e))}">`:`<span class="none">Không có ảnh</span>`}</div>
      <div class="b"><h3>${e.url?`<a href="${esc(e.url)}" target="_blank" rel="noopener">${esc(e.title)} ↗</a>`:esc(e.title)}</h3><div class="sys">${esc(sys(e))}</div>
      <div class="tags">${(e.labels?.tech||[]).map(x=>`<span class="tag t">${esc(x)}</span>`).join("")}${(e.labels?.features||[]).map(f=>`<span class="tag f${WARN.has(f)?" warn":""}">${esc(f)}</span>`).join("")}</div></div></article>`).join("")
      : `<div class="empty">Không có example nào khớp bộ lọc.</div>`;
  };
  document.querySelectorAll(".chip.fc").forEach(b=>b.onclick=()=>{ const s=sel[b.dataset.f], v=b.dataset.v; s.has(v)?s.delete(v):s.add(v); b.setAttribute("aria-pressed",s.has(v)); render(); });
  $("q").oninput = render; $("sort").onchange = render;
  $("clr").onclick = () => { facets.forEach(f=>sel[f].clear()); $("q").value=""; document.querySelectorAll(".chip.fc").forEach(b=>b.setAttribute("aria-pressed","false")); render(); };
  $("grid").addEventListener("click", ev => { const th = ev.target.closest(".thumb"); if(!th) return;
    const list = shown.map(e=>({src:e.src,title:e.title,note:e.note,url:e.url,tag:"",meta:`${sys(e)}${e.labels?.tech?.length?" · "+e.labels.tech.join(", "):""}`}));
    openLB(list, +th.dataset.k, true); });
  render(); wireReport(t);
}

R.topic = () => (P.topic.type === "flow" ? flowPage : componentPage)(P.topic);

R.index = () => {
  const ts = P.topics;
  const items = ts.reduce((s,t)=>s+t.item_count,0), sources = [...new Set(ts.flatMap(t=>t.sources))], platforms = [...new Set(ts.flatMap(t=>t.platforms))];
  const stat = (v,l)=>`<div class="stat"><b>${v}</b><span>${l}</span></div>`;
  const facetsIdx = {type: Object.keys(T.types), sources, platforms};
  const flabel = {type:"Loại", sources:"Nguồn", platforms:"Nền tảng"};
  const has = (t,f,v) => f==="type" ? t.type===v : t[f].includes(v);
  const vlabel = (f,v) => f==="type" ? T.types[v].label : v;
  $("app").innerHTML = `
    <header class="top"><div><h1>UI Research</h1><p class="lead">Kho tham khảo UI. Mỗi chủ đề là một file data/&lt;chủ-đề&gt;.json, gom theo nhóm và category trong taxonomy.json.</p></div>
      <div class="stats">${stat(ts.length,"chủ đề")}${stat(items,"item")}${stat(sources.length,"nguồn")}${stat(new Set(ts.map(t=>t.category)).size,"category")}</div></header>
    <div class="toolbar"><div class="row"><input type="search" id="q" placeholder="Tìm chủ đề…">
      ${Object.entries(facetsIdx).map(([f,vs])=>`<span class="label">${flabel[f]}</span>${vs.map(v=>`<button class="chip ix" data-f="${f}" data-v="${esc(v)}" aria-pressed="false">${esc(vlabel(f,v))} <small>${ts.filter(t=>has(t,f,v)).length}</small></button>`).join("")}`).join("")}
      <span class="count" id="count"></span></div></div>
    <div id="list"></div>
    <footer>Trang sinh tự động bởi scripts/build.py từ data/. Bản gộp: research/catalog.json, research/catalog.csv. Quy ước: conventions.md.</footer>`;
  const sel = {type:new Set(), sources:new Set(), platforms:new Set()};
  const card = t => `<a class="col" href="${t.page}"><div class="thumbs${t.type==="flow"?"":" wide"}">${t.thumbs.map(s=>`<div><img loading="lazy" src="${esc(s)}" alt=""></div>`).join("")}</div>
    <div class="b"><h3>${esc((t.emoji?t.emoji+" ":"")+t.title)}</h3><p>${esc(t.summary)}</p>
    <div class="m"><span class="tag">${esc(T.types[t.type].label)}</span><span class="tag">${t.item_count} ${t.type==="flow"?"màn":"example"}</span>${t.n_collections>1?`<span class="tag">${t.n_collections} app</span>`:""}${t.has_report?`<span class="tag t">có báo cáo</span>`:""}${t.sources.map(s=>`<span class="tag">${esc(s)}</span>`).join("")}${t.platforms.map(p=>`<span class="tag">${esc(p)}</span>`).join("")}</div></div></a>`;
  const render = () => {
    const q = $("q").value.trim().toLowerCase();
    const ok = ts.filter(t => (!q || (t.title+" "+t.summary+" "+t.topic+" "+catLabel(t.category)).toLowerCase().includes(q)) && Object.keys(sel).every(f=>!sel[f].size || [...sel[f]].some(v=>has(t,f,v))));
    $("count").textContent = `${ok.length} / ${ts.length} chủ đề`;
    let html = "";
    for (const [g, gd] of Object.entries(T.groups).sort((a,b)=>a[1].order-b[1].order)) {
      const cats = Object.entries(T.categories).filter(([k,v])=>v.group===g).map(([k,v])=>[k,v,ok.filter(t=>t.category===k)]).filter(x=>x[2].length);
      if (!cats.length) continue;
      html += `<h2>${esc(gd.label)} <small>${cats.reduce((s,x)=>s+x[2].length,0)}</small></h2>` + cats.map(([k,v,cs])=>`<div class="cat"><div class="label" style="margin:14px 0 10px">${esc(v.label)} · ${cs.length}</div><div class="cards">${cs.map(card).join("")}</div></div>`).join("");
    }
    $("list").innerHTML = html || `<div class="empty">Không có chủ đề nào khớp.</div>`;
  };
  document.querySelectorAll(".chip.ix").forEach(b=>b.onclick=()=>{ const s=sel[b.dataset.f], v=b.dataset.v; s.has(v)?s.delete(v):s.add(v); b.setAttribute("aria-pressed",s.has(v)); render(); });
  $("q").oninput = render; render();
};

R[P.kind]();
