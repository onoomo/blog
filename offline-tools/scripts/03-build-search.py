# -*- coding: utf-8 -*-
"""运行前先按需修改本文件顶部 ROOT / OUT 配置。数据放在 ../data/，产出放在 ../site/。"""
import os
ROOT = os.environ.get("TULPA_TOOL_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
SITE = os.path.join(ROOT, "site")
os.makedirs(SITE, exist_ok=True)

# -*- coding: utf-8 -*-
"""从离线文章 HTML 提取正文，生成 search-data.js 供全文检索。"""
import os, json, re
from bs4 import BeautifulSoup

BASE = DATA
OUTDIR = SITE
posts = json.load(open(os.path.join(BASE, "posts.json"), encoding="utf-8"))
cats = json.load(open(os.path.join(BASE, "categories.json"), encoding="utf-8"))
cat_map = {c["id"]: c["name"] for c in cats}

records = []
for p in posts:
    pid = p["id"]
    fname = "post-%d.html" % pid
    fp = os.path.join(OUTDIR, fname)
    if not os.path.exists(fp):
        continue
    soup = BeautifulSoup(open(fp, encoding="utf-8").read(), "html.parser")
    # 正文容器：优先 article / .entry-content / .content
    body = (soup.find("article") or soup.find(class_="entry-content")
            or soup.find(class_="article-content") or soup.find(class_="content"))
    text_nodes = []
    if body:
        for t in body.stripped_strings:
            s = t.strip()
            if s and len(s) > 1:
                text_nodes.append(s)
    # 兜底：从 posts.json 的正文取纯文本
    if not text_nodes:
        txt = BeautifulSoup(p["content"]["rendered"], "html.parser").get_text(" ", strip=True)
        text_nodes = [s for s in txt.split("\n") if s.strip()]
    full = "\n".join(text_nodes)
    title = re.sub(r"\s*[–-]\s*Tulpa之家\s*$", "", BeautifulSoup(p["title"]["rendered"], "html.parser").get_text(" ", strip=True)).strip()
    y, m, d = p["date"][:10].split("-")
    date_cn = "%s-%d-%d" % (y, int(m), int(d))
    records.append({
        "id": pid,
        "title": title,
        "file": fname,
        "date": date_cn,
        "cats": [cat_map.get(c, "") for c in p.get("categories", []) if cat_map.get(c, "")],
        "text": full,
    })

out = os.path.join(OUTDIR, "search-data.js")
with open(out, "w", encoding="utf-8") as f:
    f.write("window.SEARCH_DATA=" + json.dumps(records, ensure_ascii=False, separators=(",", ":")) + ";")
print("生成:", out, "文章:", len(records), "大小:", round(os.path.getsize(out)/1024), "KB")
print("示例:", records[0]["title"][:30] if records else "无", "| 正文长度:", len(records[0]["text"]) if records else 0)
