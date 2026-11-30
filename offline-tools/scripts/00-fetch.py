# -*- coding: utf-8 -*-
"""从当前站点的 WordPress REST API 抓取文章/页面/分类/标签到 data/<站点>/。"""
import os, json, requests

ROOT = os.environ.get("TULPA_TOOL_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_ID = os.environ.get("TULPA_SITE_ID", "tulpa-offline").strip() or "tulpa-offline"
DATA = os.path.join(ROOT, "data", SITE_ID)
os.makedirs(DATA, exist_ok=True)

SITE_URL = os.environ.get("TULPA_SITE_URL", "https://tulpa.cn").strip().rstrip("/")
API = SITE_URL + "/wp-json/wp/v2"
SITE = SITE_URL.split("//")[-1].split("/")[0]

ENDPOINTS = {
    "posts.json": ("posts", "_fields=id,date,modified,link,slug,title,content,excerpt,categories,tags,featured_media"),
    "pages.json": ("pages", "_fields=id,date,modified,link,slug,title,content,excerpt,parent,menu_order"),
    "categories.json": ("categories", "per_page=100"),
    "tags.json": ("tags", "per_page=100"),
}

s = requests.Session()
s.headers.update({"User-Agent": "Mozilla/5.0 (compatible; OfflineBlogBuilder/1.0)"})


def fetch_all(path, fields):
    """自动翻页抓全量。"""
    out, page = [], 1
    while True:
        url = f"{API}/{path}?per_page=100&page={page}&{fields}"
        r = s.get(url, timeout=60)
        r.raise_for_status()
        batch = r.json()
        if not isinstance(batch, list) or not batch:
            break
        out.extend(batch)
        total = int(r.headers.get("X-WP-TotalPages", "1"))
        print(f"  {path} 第 {page}/{total} 页: {len(batch)} 条", flush=True)
        if page >= total:
            break
        page += 1
    return out


if __name__ == "__main__":
    print(f"来源站点: {SITE_URL}", flush=True)
    for fname, (path, fields) in ENDPOINTS.items():
        try:
            data = fetch_all(path, fields)
            with open(os.path.join(DATA, fname), "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            print(f"已保存 {fname}: {len(data)} 条", flush=True)
        except Exception as e:
            print(f"抓取 {path} 失败: {e}", flush=True)
            raise
    print("抓取完成，数据目录:", DATA, flush=True)
