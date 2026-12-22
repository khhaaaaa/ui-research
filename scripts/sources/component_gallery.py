"""Adapter nguồn component.gallery.

  fetch(slugs)      nguồn → cache/component-gallery/<slug>.html   (bản thô)
  normalize(slugs)  cache → data/<slug>.json + data/images/<slug>/ (chuẩn hoá)

Mỗi component là 1 chủ đề (topic = slug), type "component", category lấy từ taxonomy.json.
robots.txt của site: "use=reference, ai-train=no": chỉ dùng để tham khảo.
"""
from __future__ import annotations

import html
import re
import time
import urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

from lib import CACHE, DATA, TAX, Run, download, fetch, new_topic, params_for_source, upsert_topic

NAME = "component-gallery"
CFG = params_for_source(NAME)[NAME]
HTTP = params_for_source(NAME)["http"]
BASE = CFG["base_url"].rstrip("/")
RAW = CACHE / NAME
JUNK = ("false", "true", "null", "undefined")


# ------------------------------------------------------------------ fetch: nguồn → cache/

def slug_of(url: str) -> str:
    return url.rstrip("/").rsplit("/", 1)[-1]


def all_slugs() -> list[str]:
    """Danh sách component lấy từ sitemap của site."""
    index = fetch(BASE + "/sitemap-index.xml", HTTP)
    urls = []
    for sm in re.findall(r"<loc>([^<]+)</loc>", index):
        urls += re.findall(r"<loc>([^<]+)</loc>", fetch(sm, HTTP))
    return sorted({slug_of(u) for u in urls if re.match(re.escape(BASE) + r"/components/[^/]+/?$", u)})


def check_robots() -> None:
    rp = urllib.robotparser.RobotFileParser(BASE + "/robots.txt")
    rp.read()
    if not rp.can_fetch(HTTP["user_agent"], BASE + "/components/"):
        raise SystemExit("robots.txt không cho phép crawl /components/. Dừng.")


def fetch_raw(slugs: list[str], run: Run, refresh: bool = False) -> list[str]:
    """Tải HTML từng trang về cache/. Đã có thì bỏ qua (trừ khi refresh)."""
    check_robots()
    RAW.mkdir(parents=True, exist_ok=True)
    got = []
    for i, slug in enumerate(slugs, 1):
        path = RAW / f"{slug}.html"
        if path.exists() and not refresh:
            run.count("cache_hits")
        else:
            try:
                path.write_text(fetch(f"{BASE}/components/{slug}/", HTTP), "utf-8")
                run.count("pages_fetched")
                time.sleep(HTTP["page_delay_s"])
            except Exception as ex:
                run.problem(f"{slug}: tải trang lỗi: {ex}")
                continue
        got.append(slug)
        print(f"  [{i}/{len(slugs)}] cache/{NAME}/{slug}.html")
    return got


# ------------------------------------------------------------------ normalize: cache/ → data/

class ComponentPage(HTMLParser):
    """Lấy tên, tên khác, mô tả và các thẻ example (li.link-card) của 1 trang component."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta: dict[str, str] = {}
        self.title = ""
        self.h1 = ""
        self.other_names = ""
        self.examples: list[dict] = []
        self._in = None          # "title" | "h1" | "other"
        self._card: dict | None = None
        self._card_depth = 0     # độ sâu <li> bên trong card để biết lúc đóng

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            k = a.get("name") or a.get("property")
            if k and "content" in a:
                self.meta[k] = a["content"]
        elif tag == "title":
            self._in = "title"
        elif tag == "h1" and not self.h1:
            self._in = "h1"
        elif tag == "span" and "data-other-names" in a:
            self._in = "other"

        if tag == "li":
            if self._card is not None:
                self._card_depth += 1
            elif "link-card" in (a.get("class") or "") and "data-component-name" in a:
                split = lambda s: [x.strip() for x in (s or "").split(",") if x.strip() and x.strip().lower() not in JUNK]
                self._card = {
                    "name": a.get("data-component-name", ""),
                    "design_system": a.get("data-design-system-name", ""),
                    "url": a.get("data-component-url", ""),
                    "tech": split(a.get("data-tech")),
                    "features": split(a.get("data-features")),
                    "image": "",
                }
                self._card_depth = 0
        elif tag == "img" and self._card is not None and not self._card["image"]:
            src = a.get("src") or ""
            self._card["image"] = urljoin(BASE, src) if src else ""

    def handle_endtag(self, tag):
        if tag in ("title", "h1", "span"):
            self._in = None
        if tag == "li" and self._card is not None:
            if self._card_depth == 0:
                self.examples.append(self._card)
                self._card = None
            else:
                self._card_depth -= 1

    def handle_data(self, data):
        if self._in == "title":
            self.title += data
        elif self._in == "h1":
            self.h1 += data
        elif self._in == "other":
            self.other_names += data


def parse_component(url: str, page: str) -> dict:
    p = ComponentPage()
    p.feed(page)
    name = p.h1.strip() or p.meta.get("og:title", "").strip()
    emoji = ""
    og = p.meta.get("og:title", "").strip()
    if og and name and og.endswith(name):
        emoji = og[: -len(name)].strip()
    return {
        "slug": slug_of(url),
        "name": name,
        "emoji": emoji,
        "url": url,
        "other_names": [x.strip() for x in p.other_names.split(",") if x.strip()],
        "description": html.unescape(p.meta.get("description", "")).strip(),
        "og_image": p.meta.get("og:image", ""),
        "example_count": len(p.examples),
        "examples": p.examples,
    }


def category_of(slug: str) -> str:
    for cat, slugs in TAX.get("component_categories", {}).items():
        if slug in slugs:
            return cat
    return "uncategorized"


def image_rel(slug: str, i: int, e: dict) -> str:
    ext = Path(e["image"].split("?")[0]).suffix or ".webp"
    safe = re.sub(r"[^A-Za-z0-9]+", "-", e["design_system"]).strip("-").lower() or "x"
    return f"images/{slug}/{slug}-{i:03d}-{safe}{ext}"


def normalize(slugs: list[str], run: Run, images: bool | None = None) -> list[str]:
    images = CFG["download_images"] if images is None else images
    done = []
    for slug in slugs:
        raw = RAW / f"{slug}.html"
        if not raw.exists():
            run.problem(f"{slug}: chưa có cache/{NAME}/{slug}.html, chạy fetch trước"); continue
        c = parse_component(f"{BASE}/components/{slug}/", raw.read_text("utf-8"))
        items = []
        for i, e in enumerate(c["examples"], 1):
            image = None
            if e["image"]:
                rel = image_rel(slug, i, e)
                if (DATA / rel).exists() or (images and download(e["image"], DATA / rel, run, HTTP)):
                    image = rel
            items.append({
                "order": i, "title": e["name"], "note": "", "image": image, "url": e["url"] or None,
                "labels": {"design_system": [e["design_system"]], "tech": e["tech"], "features": e["features"]},
                "source_image": e["image"] or None,
            })
        skeleton = new_topic(slug, "component", category_of(slug), c["name"])
        skeleton["summary"] = c["description"]
        upsert_topic(skeleton, [{
            "id": slug, "title": c["name"], "source": NAME, "source_url": c["url"], "platform": "web",
            "summary": c["description"],
            "attributes": {"emoji": c["emoji"], "other_names": c["other_names"], "og_image": c["og_image"]},
            "items": items,
        }])
        run.topic(slug); run.count("items", len(items)); done.append(slug)
        print(f"  data/{slug}.json  {c['name']} ({category_of(slug)}): {len(items)} example, "
              f"{sum(1 for it in items if it['image'])} ảnh")
    return done
