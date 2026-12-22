"""Dùng chung cho mọi bước: đường dẫn, thông số (đọc từ file skill), HTTP, đọc/ghi chủ đề, nhật ký chạy."""
from __future__ import annotations

import datetime
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
DATA = ROOT / "data"
RESEARCH = ROOT / "research"
LOGS = ROOT / "logs"

SKILLS = ROOT / ".claude" / "skills"
SKILL_OF_TYPE = {"flow": "flow-research", "component": "component-research"}
TYPE_OF_SOURCE = {"mobbin": "flow", "component-gallery": "component"}


def _skill_params(name: str) -> dict:
    """Thông số nằm trong mục '## Thông số' của .claude/skills/<name>/SKILL.md (khối ```json)."""
    path = SKILLS / name / "SKILL.md"
    m = re.search(r"^## Thông số\b.*?^```json\n(.*?)^```", path.read_text("utf-8"), re.S | re.M)
    if not m:
        sys.exit(f"{path}: không thấy khối ```json trong mục '## Thông số'")
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError as e:
        sys.exit(f"{path}: khối Thông số không phải JSON hợp lệ: {e}")


PARAMS = {typ: _skill_params(name) for typ, name in SKILL_OF_TYPE.items()}


def params_for_source(source: str) -> dict:
    return PARAMS[TYPE_OF_SOURCE[source]]


def skill_version(source: str | None = None) -> str:
    types = [TYPE_OF_SOURCE[source]] if source in TYPE_OF_SOURCE else list(SKILL_OF_TYPE)
    return " ".join(f"{t}-{PARAMS[t]['version']}" for t in types)


TAX = json.loads((ROOT / "taxonomy.json").read_text("utf-8"))
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

# Field do người/Claude viết: bước chuẩn hoá phải giữ nguyên khi chạy lại.
HUMAN_ITEM_FIELDS = ("title", "note", "labels")
HUMAN_COLLECTION_FIELDS = ("summary",)
HUMAN_TOPIC_FIELDS = ("title", "summary", "report", "comparison", "insights", "notes")


def today() -> str:
    return datetime.date.today().isoformat()


# ------------------------------------------------------------------ HTTP

def fetch(url: str, http: dict, *, binary: bool = False):
    h = http
    req = urllib.request.Request(url, headers={"User-Agent": h["user_agent"]})
    for attempt in range(1, h["retries"] + 1):
        try:
            with urllib.request.urlopen(req, timeout=h["timeout_s"]) as r:
                data = r.read()
                return data if binary else data.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < h["retries"]:
                wait = int(e.headers.get("Retry-After") or 0) or 5 * attempt
                print(f"  ! {e.code} {url}, thử lại sau {wait}s", file=sys.stderr)
                time.sleep(wait)
                continue
            raise
        except urllib.error.URLError:
            if attempt < h["retries"]:
                time.sleep(3 * attempt)
                continue
            raise


def download(url: str, dest: Path, run: "Run", http: dict) -> bool:
    """Tải ảnh về dest nếu chưa có. Trả về True nếu có file sau khi gọi."""
    if dest.exists():
        run.count("images_reused")
        return True
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(fetch(url, http, binary=True))
        run.count("images_downloaded")
        time.sleep(http["image_delay_s"])
        return True
    except Exception as ex:
        run.problem(f"tải ảnh lỗi {url}: {ex}")
        return False


# ------------------------------------------------------------------ chủ đề (data/<topic>.json)

def topic_path(topic: str) -> Path:
    return DATA / f"{topic}.json"


def load_topic(topic: str) -> dict | None:
    p = topic_path(topic)
    return json.loads(p.read_text("utf-8")) if p.exists() else None


def save_topic(t: dict) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    topic_path(t["topic"]).write_text(json.dumps(t, ensure_ascii=False, indent=2) + "\n", "utf-8")


def merge_collection(old: dict | None, new: dict) -> dict:
    """Ghép collection mới chuẩn hoá vào bản cũ: giữ field do người viết.
    Item khớp nhau theo source_id (nếu có), không thì theo order."""
    if not old:
        return new
    key = lambda it: it.get("source_id") or f"#{it.get('order')}"
    old_items = {key(it): it for it in old.get("items", [])}
    for it in new["items"]:
        prev = old_items.get(key(it))
        if prev:
            for f in HUMAN_ITEM_FIELDS:
                if prev.get(f):
                    it[f] = prev[f]
    for f in HUMAN_COLLECTION_FIELDS:
        if old.get(f):
            new[f] = old[f]
    new["attributes"] = {**new.get("attributes", {}), **{k: v for k, v in old.get("attributes", {}).items()
                                                         if k not in new.get("attributes", {})}}
    return new


def upsert_topic(skeleton: dict, collections: list[dict]) -> dict:
    """Ghi các collection vào chủ đề; giữ phần người viết của chủ đề và collection khác."""
    t = load_topic(skeleton["topic"]) or skeleton
    for k in ("topic", "type", "category"):
        t.setdefault(k, skeleton[k])
    for f in HUMAN_TOPIC_FIELDS:
        if not t.get(f) and skeleton.get(f):
            t[f] = skeleton[f]
    existing = {c["id"]: c for c in t.get("collections", [])}
    for c in collections:
        existing[c["id"]] = merge_collection(existing.get(c["id"]), c)
    t["collections"] = list(existing.values())
    t["fetched_at"] = today()
    t = {k: t[k] for k in TOPIC_KEY_ORDER if k in t} | {k: v for k, v in t.items() if k not in TOPIC_KEY_ORDER}
    save_topic(t)
    return t


TOPIC_KEY_ORDER = ("topic", "type", "category", "title", "summary", "fetched_at",
                   "collections", "report", "comparison", "insights", "notes")


def new_topic(topic: str, type_: str, category: str, title: str = "") -> dict:
    t = {"topic": topic, "type": type_, "category": category, "title": title, "summary": "",
         "fetched_at": today(), "collections": [], "notes": []}
    if type_ == "flow":
        dims = PARAMS["flow"]["comparison"]["dimensions"]
        t["comparison"] = {"rows": [{"dimension": d, "values": {}} for d in dims.get(category, dims["_default"])]}
        t["insights"] = []
    return t


# ------------------------------------------------------------------ nhật ký chạy (logs/runs.jsonl)

class Run:
    """Ghi 1 dòng vào logs/runs.jsonl cho mỗi lần chạy 1 bước: thời gian, số lượng, lỗi.
    Dùng để so sánh và tối ưu quy trình về sau (xem: research.py stats)."""

    def __init__(self, step: str, source: str | None = None, topics: list[str] | None = None):
        self.rec = {"ts": datetime.datetime.now().isoformat(timespec="seconds"), "step": step,
                    "source": source, "topics": topics or [], "skill_version": skill_version(source),
                    "counts": {}, "problems": []}
        self.t0 = time.time()

    def count(self, key: str, n: int = 1):
        self.rec["counts"][key] = self.rec["counts"].get(key, 0) + n

    def problem(self, msg: str):
        self.rec["problems"].append(msg)
        print("  !", msg, file=sys.stderr)

    def topic(self, name: str):
        if name not in self.rec["topics"]:
            self.rec["topics"].append(name)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.rec["duration_s"] = round(time.time() - self.t0, 2)
        self.rec["ok"] = exc_type is None
        if exc_type:
            self.rec["error"] = f"{exc_type.__name__}: {exc}"
        self.rec["problem_count"] = len(self.rec["problems"])
        self.rec["problems"] = self.rec["problems"][:20]
        LOGS.mkdir(exist_ok=True)
        with open(LOGS / "runs.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(self.rec, ensure_ascii=False) + "\n")
        return False
