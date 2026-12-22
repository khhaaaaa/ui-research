#!/usr/bin/env python3
"""
Bước 5–6 của quy trình: kiểm tra data/ theo quy ước rồi sinh research/.  (xem conventions.md)

  python3 scripts/build.py          # = research.py build
  python3 scripts/build.py --check  # = research.py check (chỉ kiểm tra, không sinh trang)

Giao diện nằm ở templates/ (page.html = khung, app.css + app.js = giao diện chung).
Mỗi trang chỉ là khung + dữ liệu của chủ đề đổ vào. Sinh ra (ghi đè toàn bộ research/, không sửa tay):
  research/index.html          trang tổng, gom chủ đề theo nhóm → category (taxonomy.json)
  research/<chủ-đề>.html       mỗi chủ đề 1 trang
  research/catalog.json        gộp mọi chủ đề + item
  research/catalog.csv         1 dòng / item
  research/assets/             app.css + app.js chép từ templates/

Kiểm tra 2 mức:
  lỗi       sai cấu trúc / tên / taxonomy, thiếu ảnh, thiếu chú thích bắt buộc → thoát mã 1, không build
  cảnh báo  vượt giới hạn số từ (mục Thông số trong file skill) → vẫn build
"""
import csv
import json
import shutil
import sys

import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))  # chạy được cả khi python -I

from lib import DATA, KEBAB, PARAMS, RESEARCH as OUT, ROOT, TAX, Run

# Thông số theo type, đọc từ .claude/skills/{flow,component}-research/SKILL.md
CMP = PARAMS["flow"]["comparison"]


def ann(typ):
    return (PARAMS.get(typ) or {}).get("annotation", {})


# ------------------------------------------------------------------ load

def load_topics(only=None):
    topics, broken = {}, []
    for path in sorted(DATA.glob("*.json")):
        if only and path.stem not in only:
            continue
        try:
            topics[path.stem] = json.loads(path.read_text("utf-8"))
        except json.JSONDecodeError as e:
            broken.append(f"data/{path.name}: JSON lỗi ({e})")
    return topics, broken


# ------------------------------------------------------------------ check

def words(s):
    return len(str(s or "").split())


def get(it, dotted):
    v = it
    for k in dotted.split("."):
        v = (v or {}).get(k)
    return v


def dims_for(t):
    d = CMP["dimensions"]
    return d.get(t.get("category"), d["_default"])


def check_topic(name, t):
    E, W = [], []
    at = f"data/{name}.json"
    for k in ("topic", "type", "category", "title", "collections"):
        if k not in t: E.append(f"{at}: thiếu field '{k}'")
    if t.get("topic") != name: E.append(f"{at}: topic '{t.get('topic')}' phải trùng tên file")
    if not KEBAB.match(name): E.append(f"{at}: tên chủ đề phải kebab-case không dấu")
    typ = t.get("type")
    if typ not in TAX["types"]: E.append(f"{at}: type '{typ}' không có trong taxonomy")
    ANN = ann(typ)
    if t.get("category") not in TAX["categories"]: E.append(f"{at}: category '{t.get('category')}' không có trong taxonomy")
    if not t.get("title"): E.append(f"{at}: thiếu title")
    if not t.get("summary"): E.append(f"{at}: thiếu summary")
    elif words(t["summary"]) > ANN.get("summary_max_words", 10**6):
        W.append(f"{at}: summary {words(t['summary'])} từ (tối đa {ANN['summary_max_words']})")
    if not t.get("collections"): E.append(f"{at}: chưa có collection nào")

    required = ANN.get("required_item_fields", [])
    for c in t.get("collections", []):
        cid = c.get("id", "?")
        for k in ("id", "title", "source", "items"):
            if k not in c: E.append(f"{at}: collection '{cid}' thiếu field '{k}'")
        missing = {f: 0 for f in required}
        for it in c.get("items", []):
            ia = f"{at}: {cid} #{it.get('order')}"
            for f in required:
                if not get(it, f): missing[f] += 1
            for facet, vals in (it.get("labels") or {}).items():
                fdef = TAX["facets"].get(facet)
                if not fdef:
                    E.append(f"{ia}: facet lạ '{facet}'"); continue
                for v in vals:
                    if "values" in fdef and v not in fdef["values"]:
                        E.append(f"{ia}: '{v}' không có trong facet '{facet}'")
            img = it.get("image")
            if img:
                if not img.startswith(f"images/{name}/{cid}-"):
                    E.append(f"{ia}: ảnh phải tên images/{name}/{cid}-NN…, đang là {img}")
                if not (DATA / img).exists():
                    E.append(f"{ia}: thiếu file ảnh data/{img}")
            if "item_title_max_words" in ANN and words(it.get("title")) > ANN["item_title_max_words"]:
                W.append(f"{ia}: title {words(it['title'])} từ (tối đa {ANN['item_title_max_words']})")
            if "item_note_max_words" in ANN and words(it.get("note")) > ANN["item_note_max_words"]:
                W.append(f"{ia}: note {words(it['note'])} từ (tối đa {ANN['item_note_max_words']})")
        for f, n in missing.items():
            if n: E.append(f"{at}: {cid} còn {n}/{len(c.get('items', []))} item thiếu '{f}' (chú thích ở bước 4)")

    if typ == "flow":
        rows = {r.get("dimension"): r for r in (t.get("comparison") or {}).get("rows", [])}
        for d in dims_for(t):
            r = rows.get(d)
            if not r: E.append(f"{at}: comparison thiếu dòng '{d}'"); continue
            for c in t.get("collections", []):
                if not (r.get("values") or {}).get(c.get("id")):
                    E.append(f"{at}: comparison '{d}' chưa có giá trị cho {c.get('id')}")
        extra = [d for d in rows if d not in dims_for(t)]
        if extra: W.append(f"{at}: comparison có dòng ngoài cấu hình: {', '.join(extra)}")
    ins = t.get("insights") or []
    INS = (PARAMS.get(typ) or {}).get("insights", {})
    lo, hi = INS.get("points_per_block", [1, 99])
    if len(ins) < INS.get("min_blocks", 0):
        E.append(f"{at}: insights cần ít nhất {INS['min_blocks']} khối, đang có {len(ins)}")
    for b in ins:
        n = len(b.get("points") or [])
        if not b.get("title") or not lo <= n <= hi:
            E.append(f"{at}: insights '{b.get('title', '?')}' cần tiêu đề và {lo}–{hi} ý, đang có {n}")
    e, w = check_report(name, t)
    return E + e, W + w


def report_spec(typ):
    return (PARAMS.get(typ) or {}).get("report")


def check_report(name, t):
    """Report: cùng khuôn cho component và flow, khuôn lấy từ mục Thông số (report.sections) của skill."""
    E, W = [], []
    at = f"data/{name}.json: report"
    spec, rep = report_spec(t.get("type")), t.get("report")
    if not spec:
        return E, W
    if not rep:
        if spec.get("required"): E.append(f"{at}: chưa có (bắt buộc với {t.get('type')})")
        return E, W
    items = {f"{c.get('id')}#{it.get('order')}" for c in t.get("collections", []) for it in c.get("items", [])}
    keys = {s["key"] for s in spec["sections"]}
    for k in rep:
        if k not in keys: E.append(f"{at}: mục lạ '{k}' (chỉ có: {', '.join(keys)})")
    for s in spec["sections"]:
        v, k, lab = rep.get(s["key"]), s["key"], s["label"]
        if s["kind"] == "text":
            if not v: E.append(f"{at}: thiếu '{k}' ({lab})")
            elif words(v) > s.get("max_words", 10**6): W.append(f"{at}.{k}: {words(v)} từ (tối đa {s['max_words']})")
            continue
        v = v or []
        lo, hi = s.get("min", 0), s.get("max", 99)
        if not lo <= len(v) <= hi: E.append(f"{at}.{k} ({lab}): cần {lo}–{hi} ý, đang có {len(v)}")
        for i, p in enumerate(v, 1):
            if s["kind"] == "links":
                if not p.get("label") or not str(p.get("url", "")).startswith("http"):
                    E.append(f"{at}.{k} #{i}: cần label và url http(s)")
                continue
            if not p.get("title"): E.append(f"{at}.{k} #{i}: thiếu title")
            if words(p.get("title")) > spec.get("point_title_max_words", 10**6):
                W.append(f"{at}.{k} #{i}: title {words(p['title'])} từ (tối đa {spec['point_title_max_words']})")
            if words(p.get("note")) > spec.get("point_note_max_words", 10**6):
                W.append(f"{at}.{k} #{i}: note {words(p['note'])} từ (tối đa {spec['point_note_max_words']})")
            if len(p.get("refs") or []) < s.get("min_refs", 0):
                E.append(f"{at}.{k} #{i}: cần ít nhất {s['min_refs']} ref làm bằng chứng (dạng <collection>#<order>)")
            for r in p.get("refs") or []:
                if r not in items: E.append(f"{at}.{k} #{i}: ref '{r}' không có (dạng <collection>#<order>)")
    return E, W


def check(topics, broken=()):
    E, W = list(broken), []
    seen = {}
    for name, t in topics.items():
        e, w = check_topic(name, t)
        E += e; W += w
        for c in t.get("collections", []):
            if c.get("id") in seen: E.append(f"data/{name}.json: collection '{c['id']}' trùng với data/{seen[c['id']]}.json")
            seen[c.get("id")] = name
    return E, W


def report(E, W, limit=40):
    for label, xs in (("lỗi", E), ("cảnh báo", W)):
        if xs:
            print(f"\n{len(xs)} {label}:")
            for x in xs[:limit]: print("  !" if label == "lỗi" else "  ~", x)
            if len(xs) > limit: print(f"  … và {len(xs) - limit} {label} khác")


# ------------------------------------------------------------------ bảng so sánh (dòng tự tính + dòng Claude điền)

def comparison_table(t):
    if t["type"] != "flow":
        return []
    stages = TAX["facets"]["stage"]["values"]
    rows = []
    if "screen_count" in CMP["auto_rows"]:
        rows.append({"dimension": "Số màn", "auto": True, "values": {c["id"]: str(len(c["items"])) for c in t["collections"]}})
    if "stages" in CMP["auto_rows"]:
        vals = {}
        for c in t["collections"]:
            cnt = {}
            for it in c["items"]:
                for s in (it.get("labels") or {}).get("stage", []): cnt[s] = cnt.get(s, 0) + 1
            vals[c["id"]] = " · ".join(f"{stages[s]['label']} {cnt[s]}" for s in stages if s in cnt)
        rows.append({"dimension": "Số màn theo giai đoạn", "auto": True, "values": vals})
    given = {r["dimension"]: r for r in (t.get("comparison") or {}).get("rows", [])}
    for d in dims_for(t):
        rows.append({"dimension": d, "auto": False, "values": (given.get(d) or {}).get("values", {})})
    return rows


# ------------------------------------------------------------------ catalog (gộp)

def write_catalog(topics):
    rows, out = [], {"taxonomy": {k: TAX[k] for k in ("types", "groups", "categories")}, "topics": []}
    for t in topics.values():
        out["topics"].append({
            **{k: t.get(k) for k in ("topic", "type", "category", "title", "summary", "fetched_at", "comparison", "insights")},
            "group": TAX["categories"].get(t["category"], {}).get("group"),
            "data": f"data/{t['topic']}.json", "page": f"research/{t['topic']}.html",
            "collections": [{**{k: v for k, v in c.items() if k != "items"},
                             "items": [{**it, "image": f"data/{it['image']}" if it.get("image") else None}
                                       for it in c["items"]]} for c in t["collections"]],
        })
        for c in t["collections"]:
            for it in c["items"]:
                lab = it.get("labels") or {}
                rows.append([t["topic"], t["type"], t["category"], c["id"], c.get("source", ""),
                             c.get("platform") or "", it.get("order"), it.get("title", ""), it.get("note", ""),
                             f"data/{it['image']}" if it.get("image") else "", it.get("url") or "",
                             "; ".join(f"{k}={'|'.join(v)}" for k, v in lab.items())])
    (OUT / "catalog.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), "utf-8")
    with open(OUT / "catalog.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["topic", "type", "category", "collection", "source", "platform",
                    "order", "item_title", "note", "image", "url", "labels"])
        w.writerows(rows)
    return len(rows)


# ------------------------------------------------------------------ pages

IMG_BASE = "../data/"      # research/<x>.html → data/

def for_page(t):
    return {**t, "comparison_table": comparison_table(t),
            "collections": [{**c, "items": [{**it, "src": IMG_BASE + it["image"] if it.get("image") else None}
                                            for it in c["items"]]} for c in t["collections"]]}


TEMPLATES = ROOT / "templates"   # page.html (khung) + app.css + app.js (giao diện). Mọi trang dùng chung.


def write_page(path, title, payload):
    """Đổ dữ liệu vào khung templates/page.html. Trang chỉ chứa dữ liệu, giao diện nằm ở research/assets/."""
    payload = {**payload, "taxonomy": TAX, "home": "index.html"}
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    page = (TEMPLATES / "page.html").read_text("utf-8")
    path.write_text(page.replace("__TITLE__", title.replace("<", "&lt;")).replace("__DATA__", data), "utf-8")


def build(topics):
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    (OUT / "assets").mkdir()
    for f in ("app.css", "app.js"):
        shutil.copy(TEMPLATES / f, OUT / "assets" / f)
    for t in topics.values():
        write_page(OUT / f"{t['topic']}.html", t["title"],
                   {"kind": "topic", "topic": for_page(t), "report_spec": report_spec(t["type"])})
    index = []
    for t in topics.values():
        items = [it for c in t["collections"] for it in c["items"]]
        per = max(1, 4 // max(1, len(t["collections"])))
        thumbs = ([it["image"] for c in t["collections"] for it in c["items"][:per] if it.get("image")]
                  if t["type"] == "flow" else [it["image"] for it in items if it.get("image")])
        index.append({
            **{k: t.get(k) for k in ("topic", "type", "category", "title", "summary", "fetched_at")},
            "page": f"{t['topic']}.html",
            "emoji": (t["collections"][0].get("attributes") or {}).get("emoji", "") if t["collections"] else "",
            "sources": sorted({c.get("source", "") for c in t["collections"]}),
            "platforms": sorted({c.get("platform") for c in t["collections"] if c.get("platform")}),
            "n_collections": len(t["collections"]), "item_count": len(items), "has_report": bool(t.get("report")),
            "thumbs": [IMG_BASE + x for x in thumbs[:4]],
        })
    write_page(OUT / "index.html", "UI Research", {"kind": "index", "topics": index})
    return write_catalog(topics)


def summary_by_category(topics):
    by = {}
    for t in topics.values():
        by.setdefault(t.get("category"), []).append(t["topic"])
    order = list(TAX["categories"])
    for cat, ts in sorted(by.items(), key=lambda x: order.index(x[0]) if x[0] in order else 99):
        print(f"  {str(cat):15} {len(ts):3}  {', '.join(ts[:6])}{' …' if len(ts) > 6 else ''}")


def run_check(only=None):
    with Run("check", topics=list(only or [])) as run:
        topics, broken = load_topics(only)
        E, W = check(topics, broken)
        run.count("topics", len(topics)); run.count("errors", len(E)); run.count("warnings", len(W))
        print(f"Kiểm tra {len(topics)} chủ đề: {len(E)} lỗi, {len(W)} cảnh báo")
        report(E, W)
    return not E


def run_build():
    with Run("build") as run:
        topics, broken = load_topics()
        E, W = check(topics, broken)
        run.count("errors", len(E)); run.count("warnings", len(W))
        if E:
            report(E, W)
            print("\nCó lỗi nên CHƯA build. Sửa data/ rồi chạy lại.")
            return False
        n = build(topics)
        run.count("topics", len(topics)); run.count("items", n)
        print(f"Đã build research/: {len(topics)} chủ đề, {n} item")
        summary_by_category(topics)
        report([], W)
    return True


def main():
    ok = run_check(sys.argv[2:] or None) if "--check" in sys.argv[1:2] else run_build()
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
