# -*- coding: utf-8 -*-
"""运行前先按需修改本文件顶部 ROOT / OUT 配置。数据放在 ../data/，产出放在 ../site/。"""
import os
# -*- coding: utf-8 -*-
"""通用站点配置：由 GUI 通过环境变量注入，默认值保持 tulpa 站向后兼容。"""
import os as _os
from urllib.parse import urlparse as _urlparse
SITE_ID = _os.environ.get("TULPA_SITE_ID", "tulpa-offline").strip() or "tulpa-offline"
SITE_URL = _os.environ.get("TULPA_SITE_URL", "https://tulpa.cn").strip().rstrip("/")
SITE_NAME = _os.environ.get("TULPA_SITE_NAME", "Tulpa之家").strip() or "离线站"
SITE_MODE = _os.environ.get("TULPA_SITE_MODE", "tulpa").strip().lower()
PINNED_ID = int(_os.environ.get("TULPA_PINNED_ID", "1872") or 0)
PINNED_TITLE = _os.environ.get("TULPA_PINNED_TITLE", "t家使用指南【2025.5】")
_host = _urlparse(SITE_URL).netloc.lower()
SITE_HOSTS = (_host, "www." + _host) if not _host.startswith("www.") else (_host, _host[4:])


def localize(s):
    """把 tulpa 专属品牌/来源替换为当前站点的名称与地址。"""
    s = s.replace("Tulpa之家(离线存档)", SITE_NAME + "(离线存档)")
    s = s.replace("TULPA之家", SITE_NAME)
    s = s.replace("Tulpa之家", SITE_NAME)
    s = s.replace("t家使用指南【2025.5】", PINNED_TITLE)
    s = s.replace("https://tulpa.cn", SITE_URL)
    s = s.replace("www.tulpa.cn", _host)
    s = s.replace("tulpa.cn", _host)
    return s

ROOT = _os.environ.get("TULPA_TOOL_DIR") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
DATA = _os.path.join(ROOT, "data", SITE_ID)
SITE = _os.path.join(ROOT, "site", SITE_ID)
_os.makedirs(SITE, exist_ok=True)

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
    title = re.sub(r"\s*[–-]\s*" + re.escape(SITE_NAME) + r"\s*$", "", BeautifulSoup(p["title"]["rendered"], "html.parser").get_text(" ", strip=True)).strip()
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
