"""Adapter nguồn Mobbin.

  fetch      KHÔNG có script: chỉ lấy được qua Mobbin MCP trong Claude (search_flows).
             Claude lưu nguyên kết quả của flow đã chọn vào
             cache/mobbin/<topic>/<collection-id>.json theo khuôn RAW_FORMAT bên dưới.
  normalize  cache/mobbin/<topic>/*.json → data/<topic>.json + data/images/<topic>/
             Tải ảnh, đặt tên, ghép vào chủ đề. Giữ nguyên phần người viết (title, note, labels,
             summary, comparison, insights, notes) khi chạy lại: item khớp theo screen_id.
"""
from __future__ import annotations

import json
import re

from lib import CACHE, DATA, Run, download, load_topic, params_for_source, upsert_topic

NAME = "mobbin"
CFG = params_for_source(NAME)[NAME]
HTTP = params_for_source(NAME)["http"]
RAW = CACHE / NAME

RAW_FORMAT = {
    "collection_id": "<app>-<hành-trình>, vd todoist-onboarding",
    "query": "câu đã tìm trên search_flows",
    "platform": "ios | web",
    "fetched_at": "YYYY-MM-DD",
    "flow": "nguyên object của flow trong kết quả search_flows (id, name, app_name, mobbin_url, "
            "screens[{screen_id, image_url, position}], …), không sửa",
}


def clean_url(u: str | None) -> str | None:
    return re.sub(r"[?&]utm_[^&]+", "", u or "").replace("?&", "?").rstrip("?&") or None


def raw_files(topic: str):
    return sorted((RAW / topic).glob("*.json"))


def normalize(topic: str, run: Run) -> bool:
    files = raw_files(topic)
    if not files:
        run.problem(f"{topic}: chưa có bản thô trong cache/{NAME}/{topic}/ (lưu kết quả MCP vào đó trước)")
        return False
    t = load_topic(topic)
    if not t:
        run.problem(f"{topic}: chưa có data/{topic}.json, chạy 'research.py new {topic} …' trước")
        return False
    cols = []
    for f in files:
        raw = json.loads(f.read_text("utf-8"))
        flow, cid = raw["flow"], raw["collection_id"]
        if f.stem != cid:
            run.problem(f"{f.name}: tên file phải trùng collection_id '{cid}'")
        items = []
        for s in sorted(flow["screens"], key=lambda s: s["position"]):
            n = s["position"]
            rel = f"images/{topic}/{cid}-{n:02d}.{CFG['image_format']}"
            url = s["image_url"] + ("&" if "?" in s["image_url"] else "?") + f"format={CFG['image_format']}"
            ok = download(url, DATA / rel, run, HTTP)
            items.append({"order": n, "source_id": s["screen_id"], "title": "", "note": "",
                          "image": rel if ok else None, "url": None, "labels": {}})
        cols.append({
            "id": cid,
            "title": f"{flow['app_name']} · {flow['name']}",
            "source": NAME,
            "source_url": clean_url(flow.get("mobbin_url")),
            "platform": raw.get("platform") or flow.get("platform") or CFG["platform"],
            "summary": "",
            "attributes": {"app": flow["app_name"], "mobbin_flow_id": flow.get("id"),
                           "mobbin_flow_name": flow.get("name"), "query": raw.get("query")},
            "items": items,
        })
        run.count("items", len(items))
        print(f"  {cid}: {len(items)} màn")
    upsert_topic(t, cols)
    run.topic(topic)
    print(f"  → data/{topic}.json")
    return True
