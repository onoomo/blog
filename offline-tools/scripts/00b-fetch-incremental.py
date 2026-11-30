# -*- coding: utf-8 -*-
"""增量抓取：只抓最新的 N 篇 / 指定 ID / 关键词文章，合并进现有 data/posts.json。
模式由环境变量 TULPA_FETCH_MODE 决定：
  latest  - 抓最新 N 篇（TULPA_FETCH_N，默认 5）
  ids     - 按文章 ID 抓（TULPA_FETCH_IDS，逗号分隔，如 2165,2163）
  search  - 按关键词搜索抓（TULPA_FETCH_KEYWORD）
抓到的文章按 id 覆盖合并进 posts.json，其余文章保持不变。
"""
import os, json, requests

ROOT = os.environ.get("TULPA_TOOL_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_ID = os.environ.get("TULPA_SITE_ID", "tulpa-offline").strip() or "tulpa-offline"
DATA = os.path.join(ROOT, "data", SITE_ID)
os.makedirs(DATA, exist_ok=True)
POSTS = os.path.join(DATA, "posts.json")

SITE_URL = os.environ.get("TULPA_SITE_URL", "https://tulpa.cn").strip().rstrip("/")
API = SITE_URL + "/wp-json/wp/v2/posts"
FIELDS = "_fields=id,date,modified,link,slug,title,content,excerpt,categories,tags,featured_media"

mode = os.environ.get("TULPA_FETCH_MODE", "latest").strip().lower()
s = requests.Session()
s.headers.update({"User-Agent": "Mozilla/5.0 (compatible; OfflineBlogBuilder/1.0)"})


def get(url):
    r = s.get(url, timeout=60)
    r.raise_for_status()
    return r.json()


def fetch_latest(n):
    return get(f"{API}?orderby=date&order=desc&per_page={n}&{FIELDS}")


def fetch_ids(ids):
    return get(f"{API}?include={ids}&per_page=100&{FIELDS}")


def fetch_search(kw):
    from urllib.parse import quote
    return get(f"{API}?search={quote(kw)}&per_page=100&{FIELDS}")


if __name__ == "__main__":
    if mode == "latest":
        n = int(os.environ.get("TULPA_FETCH_N", "5"))
        print(f"模式：抓最新 {n} 篇", flush=True)
        incoming = fetch_latest(n)
    elif mode == "ids":
        ids = os.environ.get("TULPA_FETCH_IDS", "").strip()
        if not ids:
            raise RuntimeError("未指定文章 ID")
        print(f"模式：按 ID 抓取 {ids}", flush=True)
        incoming = fetch_ids(ids)
    elif mode == "search":
        kw = os.environ.get("TULPA_FETCH_KEYWORD", "").strip()
        if not kw:
            raise RuntimeError("未指定关键词")
        print(f"模式：按关键词「{kw}」搜索", flush=True)
        incoming = fetch_search(kw)
    else:
        raise RuntimeError(f"未知增量模式: {mode}")

    if not incoming:
        print("没有抓到文章。请检查 ID / 关键词是否正确。", flush=True)
        raise SystemExit(0)

    # 读现有数据
    existing = []
    if os.path.exists(POSTS):
        existing = json.load(open(POSTS, encoding="utf-8"))
    by_id = {p["id"]: p for p in existing}
    before = len(by_id)

    # 按 id 合并：新抓的覆盖旧的；全新的追加
    added, updated = [], []
    for p in incoming:
        pid = p["id"]
        title = p.get("title", {}).get("rendered", "")[:30]
        if pid in by_id:
            updated.append((pid, title))
        else:
            added.append((pid, title))
        by_id[pid] = p

    merged = sorted(by_id.values(), key=lambda x: x["id"], reverse=True)
    with open(POSTS, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False)

    print(f"合并完成：原有 {before} 篇 → 现在 {len(merged)} 篇", flush=True)
    for pid, t in added:
        print(f"  [新增] {pid}  {t}", flush=True)
    for pid, t in updated:
        print(f"  [更新] {pid}  {t}", flush=True)
    print("提示：接下来点「生成离线站」重建网页，再点「推送上线」发布。", flush=True)
