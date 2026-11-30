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
"""把 tulpa.cn 的 96 篇 WordPress 文章生成完全离线的静态博客。"""
import os, re, json, html, hashlib, urllib.parse, datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from bs4 import BeautifulSoup
import requests

BASE = DATA
OUT = SITE
ASSETS = os.path.join(OUT, "assets")
os.makedirs(ASSETS, exist_ok=True)

posts = json.load(open(os.path.join(BASE, "posts.json"), encoding="utf-8"))
pages = json.load(open(os.path.join(BASE, "pages.json"), encoding="utf-8"))
cats = json.load(open(os.path.join(BASE, "categories.json"), encoding="utf-8"))
tags = json.load(open(os.path.join(BASE, "tags.json"), encoding="utf-8"))
cat_map = {c["id"]: html.unescape(c["name"]) for c in cats}
tag_map = {t["id"]: html.unescape(t["name"]) for t in tags}


def norm_path(url):
    """把文章 URL 归一化为可比较的路径（去掉 query/fragment/embed，解码百分号）。"""
    if not url:
        return ""
    p = urllib.parse.urlparse(url)
    path = urllib.parse.unquote(p.path).lower()
    path = re.sub(r"/embed/?$", "", path)
    path = re.sub(r"/+$", "", path) or "/"
    return path


post_by_path = {}
for p in posts:
    post_by_path[norm_path(p["link"])] = p
local_name = {p["id"]: "post-%d.html" % p["id"] for p in posts}

# 站点独立页面（WordPress pages）
page_by_path = {}
page_name = {}
for pg in pages:
    fn = "page-%d.html" % pg["id"]
    page_name[pg["id"]] = fn
    page_by_path[norm_path(pg["link"])] = fn
    page_by_path["/" + pg["slug"].lower()] = fn

# 按时间从新到旧
posts_sorted = sorted(posts, key=lambda p: p["date"], reverse=True)

# ---------- 收集图片并下载 ----------
img_records = {}  # url -> local relative path


def collect_images():
    urls = set()
    for p in posts + pages:
        soup = BeautifulSoup(p["content"]["rendered"], "html.parser")
        for im in soup.find_all("img"):
            src = im.get("src", "")
            if src.startswith("http"):
                urls.add(src)
    return sorted(urls)


session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0 (compatible; OfflineBlogBuilder/1.0)"})


def download_image(url):
    ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg", ".ico"):
        ext = ".img"
    fname = hashlib.md5(url.encode("utf-8")).hexdigest()[:18] + ext
    dest = os.path.join(ASSETS, fname)
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return url, "assets/" + fname, True
    try:
        r = session.get(url, timeout=25)
        r.raise_for_status()
        if len(r.content) < 20:
            return url, None, False
        with open(dest, "wb") as f:
            f.write(r.content)
        return url, "assets/" + fname, True
    except Exception as e:
        return url, None, False


image_urls = collect_images()
print("发现远程图片:", len(image_urls))
with ThreadPoolExecutor(max_workers=12) as ex:
    futs = [ex.submit(download_image, u) for u in image_urls]
    ok = fail = 0
    for f in as_completed(futs):
        url, rel, success = f.result()
        if success:
            img_records[url] = rel
            ok += 1
        else:
            print("图片下载失败:", url[:120])
            fail += 1
print("图片下载成功/失败:", ok, fail)

# ---------- 内容转换 ----------


def clean_text(s):
    return html.unescape(BeautifulSoup(s, "html.parser").get_text(" ", strip=True))


def resolve_local(url):
    """若 URL 对应本站文章，返回本地文件名。"""
    p = urllib.parse.urlparse(url)
    if p.netloc and p.netloc.lower() not in SITE_HOSTS:
        return None
    target = norm_path(url)
    post = post_by_path.get(target)
    if post:
        return local_name[post["id"]]
    return page_by_path.get(target)


def transform_content(raw):
    soup = BeautifulSoup(raw, "html.parser")

    # iframe -> 链接卡片
    for iframe in soup.find_all("iframe"):
        src = iframe.get("src", "")
        title = iframe.get("title") or "嵌入内容"
        local = resolve_local(src)
        card = soup.new_tag("div")
        card["class"] = "embed-card"
        if local:
            a = soup.new_tag("a")
            a["href"] = local
            a.string = "📖 站内文章引用：" + title + "（本地打开）"
            card.append(a)
        else:
            target = src or "#"
            a = soup.new_tag("a")
            a["href"] = target
            a["target"] = "_blank"
            a["rel"] = "noopener"
            a.string = "🔗 嵌入内容（需联网）：" + title
            card.append(a)
        iframe.replace_with(card)

    # 图片：本地化
    for im in soup.find_all("img"):
        src = im.get("src", "")
        if src.startswith("http"):
            rel = img_records.get(src)
            if rel:
                im["src"] = rel
            else:
                im["src"] = src
        for attr in ("srcset", "sizes", "data-src", "data-srcset"):
            if attr in im.attrs:
                del im[attr]
        im["loading"] = "lazy"

    # 链接：站内文章改本地，其余标记外链
    for a in soup.find_all("a"):
        href = a.get("href", "")
        if href.startswith("http") or href.startswith("/"):
            absolute = urllib.parse.urljoin(SITE_URL + "/", href)
            local = resolve_local(absolute)
            if local:
                a["href"] = local
                a["class"] = a.get("class", []) + ["local-link"]
            else:
                u = urllib.parse.urlparse(absolute)
                if u.netloc.lower() in SITE_HOSTS:
                    a["href"] = absolute
                    a["target"] = "_blank"
                    a["rel"] = "noopener"
                    a["title"] = "站内页面需联网查看"
        # 清理 WordPress 的 target="dlt" 之类的异常值
        if a.get("target") and a["target"] not in ("_blank", "_self"):
            del a["target"]

    # 自动为标题生成锚点目录
    toc = []
    for i, h in enumerate(soup.find_all(["h2", "h3"])):
        anchor = "sec-%d" % i
        h["id"] = anchor
        toc.append((h.name, anchor, h.get_text(" ", strip=True)))
    return str(soup), toc


CSS = """
:root{--bg:#fbfaf7;--fg:#24292f;--muted:#6b7280;--line:#e6e2da;--accent:#8a4b2a;--accent-soft:#f5ece5;--card:#fff}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;line-height:1.8;font-size:16px}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:920px;margin:0 auto;padding:0 22px}
header.top{background:var(--card);border-bottom:1px solid var(--line)}
header.top .wrap{display:flex;align-items:center;justify-content:space-between;min-height:64px;gap:16px;flex-wrap:wrap}
.brand{font-weight:700;font-size:19px;letter-spacing:.3px}
.brand small{display:block;font-weight:400;font-size:12px;color:var(--muted);letter-spacing:0}
.tools{display:flex;align-items:center;gap:12px;font-size:14px;color:var(--muted)}
.tools a{padding:6px 12px;border:1px solid var(--line);border-radius:8px;background:#fff}
.article{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:38px 42px;margin:28px 0;box-shadow:0 1px 3px rgba(0,0,0,.03)}
.article h1{font-size:29px;line-height:1.4;margin:0 0 14px;letter-spacing:-.3px}
.meta{color:var(--muted);font-size:13px;display:flex;flex-wrap:wrap;gap:8px 16px;border-bottom:1px solid var(--line);padding-bottom:16px;margin-bottom:24px}
.tag{display:inline-block;background:var(--accent-soft);color:var(--accent);border-radius:999px;padding:2px 10px;font-size:12px;margin-right:5px}
.toc{background:#faf7f2;border:1px solid var(--line);border-radius:10px;padding:14px 20px;margin:0 0 26px;font-size:14px}
.toc summary{cursor:pointer;font-weight:600;color:var(--accent)}
.toc ol{margin:10px 0 0;padding-left:22px}
.toc li{margin:2px 0}
.content h2{font-size:22px;margin:34px 0 12px;padding-bottom:6px;border-bottom:1px solid var(--line)}
.content h3{font-size:18px;margin:26px 0 10px}
.content h4{font-size:16px;margin:20px 0 8px}
.content p{margin:12px 0}
.content img{max-width:100%;height:auto;display:block;margin:18px auto;border-radius:6px}
.content blockquote{margin:18px 0;padding:10px 18px;border-left:3px solid var(--accent);background:#faf7f2;color:#4b5563}
.content hr{border:0;border-top:1px solid var(--line);margin:30px 0}
.content pre,.content code{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:14px}
.content pre{background:#f6f6f4;padding:16px;border-radius:8px;overflow:auto}
.content table{border-collapse:collapse;width:100%;margin:16px 0;font-size:14px}
.content th,.content td{border:1px solid var(--line);padding:8px 10px;text-align:left}
.content th{background:#faf7f2}
.embed-card{border:1px dashed #c8b6a6;background:#fdfaf6;border-radius:8px;padding:10px 14px;margin:14px 0;font-size:14px}
.nav{display:flex;justify-content:space-between;gap:16px;margin:22px 0 40px;flex-wrap:wrap}
.nav a{flex:1 1 240px;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 18px}
.nav a span{display:block;font-size:12px;color:var(--muted)}
footer{border-top:1px solid var(--line);color:var(--muted);font-size:12px;padding:20px 0 40px;text-align:center}
/* index */
.hero{padding:46px 0 20px}
.hero h1{font-size:34px;margin:0 0 8px}
.hero p{color:var(--muted);margin:0}
.searchbar{display:flex;gap:10px;flex-wrap:wrap;margin:24px 0 12px}
.searchbar input{flex:1 1 260px;padding:11px 14px;border:1px solid var(--line);border-radius:9px;font-size:15px;background:#fff;outline:none}
.searchbar input:focus{border-color:var(--accent)}
.filters{display:flex;gap:7px;flex-wrap:wrap;margin:6px 0 22px}
.filters button{border:1px solid var(--line);background:#fff;border-radius:999px;padding:5px 13px;font-size:13px;cursor:pointer;color:var(--fg)}
.filters button.active{background:var(--accent);border-color:var(--accent);color:#fff}
.year{font-size:20px;font-weight:700;margin:30px 0 12px;color:var(--accent)}
.list{display:flex;flex-direction:column;gap:10px}
.item{background:var(--card);border:1px solid var(--line);border-radius:11px;padding:16px 20px;transition:border-color .15s}
.item:hover{border-color:#c8b6a6}
.item h3{margin:0 0 5px;font-size:17px;font-weight:650}
.item .desc{color:var(--muted);font-size:13px;line-height:1.6;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.item .info{font-size:12px;color:#9ca3af;margin-top:6px}
.item.pinned{border-color:var(--accent);background:var(--accent-soft)}
.pin-label{display:inline-block;background:var(--accent);color:#fff;border-radius:6px;padding:1px 8px;font-size:12px;margin-right:8px;vertical-align:2px}
.count{color:var(--muted);font-size:13px;margin:4px 0 10px}
@media(max-width:640px){.article{padding:24px 20px}.article h1{font-size:23px}.hero h1{font-size:27px}.wrap{padding:0 14px}}
"""

PAGE_TPL = """<!DOCTYPE html>
<html lang="zh-Hans"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · Tulpa之家 离线博客</title><style>{css}</style></head><body>
<header class="top"><div class="wrap"><div class="brand"><a href="index.html">Tulpa之家(离线存档)</a><small>共 {total} 篇 · 本地存档</small></div><div class="tools"><a href="index.html">返回目录</a><a href="{source}" target="_blank" rel="noopener">原文</a></div></div></header>
<div class="wrap"><article class="article"><h1>{title}</h1>
<div class="meta"><span>🗓 {date}</span><span>📁 {cats}</span>{tags}</div>
{toc}
<div class="content">{content}</div></article>
<nav class="nav">{prev}{next}</nav></div>
<footer class="wrap">离线存档生成于 {generated} · 来源 <a href="https://tulpa.cn/" target="_blank" rel="noopener">tulpa.cn</a> · 图片与正文均已本地化</footer>
</body></html>"""

now = datetime.datetime.now().strftime("%Y-%m-%d")

for i, p in enumerate(posts_sorted):
    title = clean_text(p["title"]["rendered"])
    content, toc = transform_content(p["content"]["rendered"])
    cnames = [cat_map.get(c, str(c)) for c in p.get("categories", [])]
    tnames = [tag_map.get(t, str(t)) for t in p.get("tags", [])]
    date = p["date"][:10]
    toc_html = ""
    if toc:
        lis = "".join('<li><a href="#%s">%s</a></li>' % (a, html.escape(t)) for _, a, t in toc if t)
        toc_html = '<details class="toc"><summary>本文目录（%d 节）</summary><ol>%s</ol></details>' % (len(toc), lis)
    tags_html = "".join('<span class="tag">#%s</span>' % html.escape(t) for t in tnames)
    cat_html = " / ".join(html.escape(c) for c in cnames) if cnames else "未分类"
    prev_html = next_html = ""
    if i + 1 < len(posts_sorted):
        q = posts_sorted[i + 1]
        prev_html = '<a href="%s"><span>← 更早</span>%s</a>' % (local_name[q["id"]], html.escape(clean_text(q["title"]["rendered"])))
    if i > 0:
        q = posts_sorted[i - 1]
        next_html = '<a href="%s" style="text-align:right"><span>更新 →</span>%s</a>' % (local_name[q["id"]], html.escape(clean_text(q["title"]["rendered"])))
    if not prev_html:
        prev_html = "<span></span>"
    if not next_html:
        next_html = "<span></span>"
    out = PAGE_TPL.format(title=html.escape(title), css=CSS, total=len(posts), source=p["link"], date=date,
                          cats=cat_html, tags=tags_html, toc=toc_html, content=content, prev=prev_html,
                          next=next_html, generated=now)
    with open(os.path.join(OUT, local_name[p["id"]]), "w", encoding="utf-8") as f:
        f.write(localize(out))

# ---------- 站点独立页面（投稿须知、常见问答、使用目录等） ----------
for pg in pages:
    title = clean_text(pg["title"]["rendered"])
    content, toc = transform_content(pg["content"]["rendered"])
    date = pg.get("date", "")[:10]
    toc_html = ""
    if toc:
        lis = "".join('<li><a href="#%s">%s</a></li>' % (a, html.escape(t)) for _, a, t in toc if t)
        toc_html = '<details class="toc"><summary>本页目录（%d 节）</summary><ol>%s</ol></details>' % (len(toc), lis)
    out = PAGE_TPL.format(title=html.escape(title), css=CSS, total=len(posts), source=pg["link"], date=date,
                          cats="站点页面", tags="", toc=toc_html, content=content,
                          prev="<span></span>", next="<span></span>", generated=now)
    with open(os.path.join(OUT, page_name[pg["id"]]), "w", encoding="utf-8") as f:
        f.write(localize(out))
print("站点页面 HTML:", len(pages))

# ---------- 首页索引 ----------
items = []
for p in posts_sorted:
    title = clean_text(p["title"]["rendered"])
    desc = clean_text(p["excerpt"]["rendered"])[:150]
    cnames = [cat_map.get(c, "") for c in p.get("categories", [])]
    tnames = [tag_map.get(t, "") for t in p.get("tags", [])]
    items.append({"title": title, "desc": desc, "date": p["date"][:10], "year": p["date"][:4],
                  "cats": cnames, "tags": tnames, "file": local_name[p["id"]],
                  "pinned": PINNED_ID and p["id"] == PINNED_ID})

pinned_html = ""
for x in [i for i in items if i["pinned"]]:
    tags = "".join('<span class="tag">%s</span>' % html.escape(c) for c in x["cats"])
    pinned_html += ('<div class="item pinned"><h3><span class="pin-label">📌 置顶</span>'
                    '<a href="%s">%s</a></h3><div class="desc">%s</div>'
                    '<div class="info">%s &nbsp;·&nbsp; %s</div></div>'
                    % (x["file"], html.escape(x["title"]), html.escape(x["desc"]), x["date"], tags))

items_json = json.dumps(items, ensure_ascii=False)
INDEX_TPL = """<!DOCTYPE html><html lang="zh-Hans"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tulpa之家 · 离线博客（96 篇）</title><style>{css}</style></head><body>
<header class="top"><div class="wrap"><div class="brand">Tulpa之家 · 离线博客<small>完全本地可用 · 图片已存档</small></div><div class="tools"><span>共 {total} 篇</span><span>生成于 {generated}</span></div></div></header>
<div class="wrap"><div class="hero"><h1>全部文章</h1><p>按发表时间倒序排列；点击标题在本地阅读，无需联网。</p></div>
{pinned_html}
<div class="searchbar"><input id="q" type="search" placeholder="搜索标题、摘要、标签…（支持空格分隔多个关键词）" autocomplete="off"></div>
<div class="filters" id="filters"></div>
<div class="count" id="count"></div><div id="list"></div></div>
<footer class="wrap">离线存档生成于 {generated} · 来源 <a href="https://tulpa.cn/" target="_blank" rel="noopener">tulpa.cn</a> · 外部链接仍需联网</footer>
<script>
const DATA = {data};
let activeCat = '全部';
const filters = document.getElementById('filters');
const cats = ['全部', ...new Set(DATA.flatMap(x => x.cats))];
cats.forEach(c => {{ const b = document.createElement('button'); b.textContent = c; b.dataset.cat = c; if(c === '全部') b.className = 'active'; b.onclick = () => {{ activeCat = c; document.querySelectorAll('#filters button').forEach(x => x.classList.toggle('active', x === b)); render(); }}; filters.appendChild(b); }});
function esc(s) {{ return String(s).replace(/[&<>"']/g, m => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[m])); }}
function render() {{
  const q = document.getElementById('q').value.trim().toLowerCase();
  const words = q ? q.split(/\\s+/) : [];
  const found = DATA.filter(x => {{
    if (x.pinned) return false;
    if (activeCat !== '全部' && !x.cats.includes(activeCat)) return false;
    const hay = (x.title + ' ' + x.desc + ' ' + x.cats.join(' ') + ' ' + x.tags.join(' ')).toLowerCase();
    return words.every(w => hay.includes(w));
  }});
  document.getElementById('count').textContent = '找到 ' + found.length + ' 篇';
  const list = document.getElementById('list');
  if (!found.length) {{ list.innerHTML = '<p style="color:#6b7280">没有匹配的文章。</p>'; return; }}
  let html = '', year = '';
  found.forEach(x => {{
    if (x.year !== year) {{ year = x.year; html += '<div class="year">' + year + ' 年</div>'; }}
    const tags = x.cats.map(c => '<span class="tag">' + esc(c) + '</span>').join('');
    html += '<div class="item"><h3><a href="' + x.file + '">' + esc(x.title) + '</a></h3><div class="desc">' + esc(x.desc) + '</div><div class="info">' + x.date + ' &nbsp;·&nbsp; ' + tags + '</div></div>';
  }});
  list.innerHTML = html;
}}
document.getElementById('q').addEventListener('input', render);
render();
</script></body></html>"""

index_html = INDEX_TPL.format(css=CSS, total=len(posts), generated=now, data=items_json,
                              pinned_html=pinned_html)
with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
    f.write(localize(index_html))

readme = """Tulpa之家 · 离线博客\n========================\n\n来源：https://tulpa.cn/\n文章数量：%d 篇（WordPress REST API 全量抓取）\n生成时间：%s\n\n使用方法：\n  1. 双击打开 index.html（目录页，支持搜索与分类筛选）\n  2. 点击文章标题即可本地阅读，无需联网\n  3. 图片存放在 assets/ 目录，请勿删除\n\n说明：\n  - 站内文章链接已改为本地相对链接\n  - 视频/嵌入内容因无法离线播放，已转换为可点击的原链接（需联网）\n  - 少数外部图片若下载失败会保留原始 URL（需联网）\n  - 全部页面为纯 HTML + 内联 CSS/JS，不依赖任何外部资源\n""" % (len(posts), now)
with open(os.path.join(OUT, "使用说明.txt"), "w", encoding="utf-8") as f:
    f.write(localize(readme))

print("生成完成:", OUT)
print("文章 HTML:", len(posts), "图片:", len(img_records))
