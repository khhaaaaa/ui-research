#!/usr/bin/env python3
"""
Lệnh chung cho quy trình research. Lần nào cũng đi đúng 6 bước, theo đúng thứ tự:

  1. new        tạo khung chủ đề          → data/<topic>.json
  2. fetch      nguồn → bản thô           → cache/<source>/…        (Mobbin: Claude lưu kết quả MCP)
  3. normalize  bản thô → chuẩn hoá       → data/<topic>.json + data/images/<topic>/
  4. annotate   Claude/người chú thích    → title, note, stage, comparison, insights trong data/
  5. build      data → trang xem          → research/
  6. check      kiểm tra quy ước          (build tự chạy check; có lỗi thì không build)

Ví dụ:
  python3 scripts/research.py new onboarding-finance-apps --type flow --category onboarding --title "Onboarding: A vs B"
  python3 scripts/research.py fetch component-gallery text-input textarea
  python3 scripts/research.py normalize mobbin onboarding-finance-apps
  python3 scripts/research.py run component-gallery text-input textarea     # fetch + normalize + build
  python3 scripts/research.py status onboarding-finance-apps                 # chủ đề đang ở bước nào
  python3 scripts/research.py check [topic …]
  python3 scripts/research.py build
  python3 scripts/research.py stats                                          # thống kê các lần chạy (để tối ưu)

Thông số: mục 'Thông số' trong .claude/skills/{flow,component}-research/SKILL.md. Mỗi lần chạy ghi 1 dòng vào logs/runs.jsonl.
"""
import argparse
import json
import sys
from collections import defaultdict

import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))  # chạy được cả khi python -I

import build as B
from lib import CACHE, DATA, LOGS, RESEARCH, TAX, Run, load_topic, new_topic, save_topic, KEBAB
from sources import component_gallery as CG
from sources import mobbin as MB


def cmd_new(a):
    if not KEBAB.match(a.topic):
        sys.exit("Tên chủ đề phải kebab-case không dấu, vd onboarding-finance-apps")
    if a.type not in TAX["types"]:
        sys.exit(f"type phải là: {', '.join(TAX['types'])}")
    if a.category not in TAX["categories"]:
        sys.exit(f"category phải là: {', '.join(TAX['categories'])} (thêm mới trong taxonomy.json)")
    if load_topic(a.topic):
        sys.exit(f"data/{a.topic}.json đã có. Dùng normalize để cập nhật.")
    with Run("new", topics=[a.topic]):
        save_topic(new_topic(a.topic, a.type, a.category, a.title or ""))
        if a.type == "flow":
            (CACHE / "mobbin" / a.topic).mkdir(parents=True, exist_ok=True)
    print(f"Đã tạo data/{a.topic}.json")
    if a.type == "flow":
        print(f"Bước tiếp: lưu kết quả Mobbin MCP vào cache/mobbin/{a.topic}/<collection-id>.json, rồi chạy normalize.")


def slugs_arg(a):
    if a.all:
        return CG.all_slugs()
    if not a.items:
        sys.exit("Cần danh sách slug hoặc --all")
    return a.items


def cmd_fetch(a):
    if a.source == "mobbin":
        sys.exit("Mobbin không có script fetch: dùng Mobbin MCP trong Claude rồi lưu vào cache/mobbin/<topic>/ "
                 "(xem .claude/skills/flow-research/SKILL.md).")
    slugs = slugs_arg(a)
    with Run("fetch", a.source, slugs) as run:
        got = CG.fetch_raw(slugs, run, refresh=a.refresh)
    print(f"Bản thô: {len(got)}/{len(slugs)} trang trong cache/{a.source}/")
    return got


def cmd_normalize(a):
    if a.source == "mobbin":
        ok = True
        for topic in a.items:
            with Run("normalize", "mobbin", [topic]) as run:
                ok &= MB.normalize(topic, run)
        return ok
    slugs = slugs_arg(a) if (a.items or a.all) else sorted(p.stem for p in (CACHE / CG.NAME).glob("*.html"))
    with Run("normalize", a.source, slugs) as run:
        done = CG.normalize(slugs, run, images=not a.no_images)
    print(f"Chuẩn hoá: {len(done)}/{len(slugs)} chủ đề")
    return len(done) == len(slugs)


def cmd_run(a):
    if a.source == "component-gallery":
        a.items = cmd_fetch(a) or []
        a.all = False
    cmd_normalize(a)
    return B.run_build()


def cmd_status(a):
    topics = a.topics or sorted(p.stem for p in DATA.glob("*.json"))
    all_topics, broken = B.load_topics()
    for name in topics:
        t = all_topics.get(name)
        if not t:
            print(f"{name}: chưa có data/{name}.json (bước 1)"); continue
        srcs = sorted({c.get("source") for c in t.get("collections", [])}) or ["?"]
        raw = any((CACHE / s / name).exists() or (CACHE / s / f"{name}.html").exists() for s in srcs)
        E, W = B.check_topic(name, t)
        ann = [e for e in E if "chú thích" in e or "comparison" in e or "insights" in e or "summary" in e]
        other = [e for e in E if e not in ann]
        built = (RESEARCH / f"{name}.html").exists()
        steps = [("2 bản thô", raw), ("3 chuẩn hoá", bool(t.get("collections"))),
                 ("4 chú thích", not ann), ("5 đã build", built), ("6 đúng quy ước", not other)]
        print(f"{name}  [{t.get('type')}/{t.get('category')}]  " + "  ".join(f"{'✓' if ok else '·'} {s}" for s, ok in steps))
        for e in (ann + other)[:8]:
            print("    !", e.split(": ", 1)[-1])


def cmd_stats(a):
    path = LOGS / "runs.jsonl"
    if not path.exists():
        sys.exit("Chưa có logs/runs.jsonl")
    recs = [json.loads(l) for l in path.read_text("utf-8").splitlines() if l.strip()]
    if a.last:
        recs = recs[-a.last:]
    agg = defaultdict(lambda: {"n": 0, "dur": 0.0, "fail": 0, "problems": 0, "counts": defaultdict(int)})
    for r in recs:
        g = agg[(r["step"], r.get("source") or "-")]
        g["n"] += 1; g["dur"] += r.get("duration_s", 0); g["fail"] += 0 if r.get("ok", True) else 1
        g["problems"] += r.get("problem_count", 0)
        for k, v in r.get("counts", {}).items(): g["counts"][k] += v
    vers = sorted({r.get('skill_version') or f"config-{r.get('config_version')}" for r in recs})
    print(f"{len(recs)} lần chạy (phiên bản skill: {', '.join(vers)})\n")
    print(f"{'bước':10} {'nguồn':18} {'lần':>4} {'tổng giây':>10} {'TB giây':>8} {'lỗi':>5}  số lượng")
    for (step, src), g in sorted(agg.items()):
        c = ", ".join(f"{k}={v}" for k, v in sorted(g["counts"].items()))
        print(f"{step:10} {src:18} {g['n']:>4} {g['dur']:>10.1f} {g['dur']/g['n']:>8.2f} {g['problems']:>5}  {c}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("new", help="1. tạo khung chủ đề")
    p.add_argument("topic"); p.add_argument("--type", required=True); p.add_argument("--category", required=True)
    p.add_argument("--title")

    for name, hlp in (("fetch", "2. nguồn → cache/"), ("normalize", "3. cache/ → data/"), ("run", "2+3+5 một lần")):
        p = sub.add_parser(name, help=hlp)
        p.add_argument("source", choices=["component-gallery", "mobbin"])
        p.add_argument("items", nargs="*", help="slug (component-gallery) hoặc topic (mobbin)")
        p.add_argument("--all", action="store_true", help="component-gallery: mọi component trong sitemap")
        p.add_argument("--refresh", action="store_true", help="tải lại bản thô dù đã có trong cache")
        p.add_argument("--no-images", action="store_true", help="không tải ảnh mới")

    p = sub.add_parser("status", help="chủ đề đang ở bước nào"); p.add_argument("topics", nargs="*")
    p = sub.add_parser("check", help="6. kiểm tra quy ước"); p.add_argument("topics", nargs="*")
    sub.add_parser("build", help="5. data/ → research/ (tự check trước)")
    p = sub.add_parser("stats", help="thống kê logs/runs.jsonl"); p.add_argument("--last", type=int)

    a = ap.parse_args()
    ok = {"new": cmd_new, "fetch": cmd_fetch, "normalize": cmd_normalize, "run": cmd_run, "status": cmd_status,
          "check": lambda a: B.run_check(a.topics or None), "build": lambda a: B.run_build(), "stats": cmd_stats}[a.cmd](a)
    sys.exit(1 if ok is False else 0)


if __name__ == "__main__":
    main()
