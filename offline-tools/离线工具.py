# -*- coding: utf-8 -*-
"""
通用离线博客更新工具（多站点版）
把任意 WordPress 站点的文章离线成静态站，多站点分目录互不覆盖，
并可自动把新站点入口同步到博客导航（"关于"上方）。
双击运行；首次推送前请在界面里设置 GitHub Token。
"""
import os, sys, io, json, threading, queue, traceback
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import requests
from bs4 import BeautifulSoup

# ---------- 路径（exe / 源码 两种运行方式都兼容）----------
if getattr(sys, 'frozen', False):
    BASE = os.path.dirname(os.path.abspath(sys.executable))
else:
    BASE = os.path.dirname(os.path.abspath(__file__))

SITES_FILE = os.path.join(BASE, 'sites.json')
DEFAULT_SITES = {
    "current": "tulpa-offline",
    "sites": {
        "tulpa-offline": {
            "name": "Tulpa之家离线",
            "url": "https://tulpa.cn",
            "mode": "tulpa",
            "remote_dir": "public/tulpa-offline",
            "pinned_id": "1872",
            "pinned_title": "t家使用指南【2025.5】",
            "nav_link": "/posts/tulpa-offline/",
        }
    },
}


def load_sites():
    """读取站点配置；文件不存在或损坏时回退到默认 tulpa 站点。"""
    if not os.path.exists(SITES_FILE):
        save_sites(DEFAULT_SITES)
        return json.loads(json.dumps(DEFAULT_SITES))
    try:
        with io.open(SITES_FILE, encoding="utf-8") as f:
            cfg = json.load(f)
        if not isinstance(cfg.get("sites"), dict) or not cfg["sites"]:
            raise ValueError("empty sites")
        if cfg.get("current") not in cfg["sites"]:
            cfg["current"] = list(cfg["sites"].keys())[0]
        return cfg
    except Exception:
        return json.loads(json.dumps(DEFAULT_SITES))


def save_sites(cfg):
    with io.open(SITES_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def apply_site_env(cfg):
    """把当前站点配置写进环境变量，供各子脚本读取。"""
    sid = cfg["current"]
    s = cfg["sites"][sid]
    site_dir = os.path.join(BASE, "site", sid)
    data_dir = os.path.join(BASE, "data", sid)
    os.makedirs(site_dir, exist_ok=True)
    os.makedirs(data_dir, exist_ok=True)
    os.environ["TULPA_TOOL_DIR"] = BASE
    os.environ["TULPA_SITE_ID"] = sid
    os.environ["TULPA_SITE_URL"] = str(s.get("url", "")).strip().rstrip("/")
    os.environ["TULPA_SITE_NAME"] = str(s.get("name", "离线站")).strip() or "离线站"
    os.environ["TULPA_SITE_MODE"] = str(s.get("mode", "generic")).strip().lower()
    os.environ["TULPA_PINNED_ID"] = str(s.get("pinned_id", "0") or "0")
    os.environ["TULPA_PINNED_TITLE"] = str(s.get("pinned_title", "") or "")
    os.environ["TULPA_TOOL_SITE"] = site_dir
    os.environ["REMOTE_DIR"] = str(s.get("remote_dir", "public/" + sid)).strip()
    # 供推送脚本同步导航
    os.environ["TULPA_SITES_JSON"] = SITES_FILE
    return sid, s, site_dir


_current = apply_site_env(load_sites())
CUR_ID, CUR_CFG, CUR_SITE = _current

SCRIPTS = {
    '00-fetch.py': ('# -*- coding: utf-8 -*-\n"""从当前站点的 WordPress REST API 抓取文章/页面/分类/标签到 data/<站点>/。"""\nimport os, json, requests\n\nROOT = os.environ.get("TULPA_TOOL_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\nSITE_ID = os.environ.get("TULPA_SITE_ID", "tulpa-offline").strip() or "tulpa-offline"\nDATA = os.path.join(ROOT, "data", SITE_ID)\nos.makedirs(DATA, exist_ok=True)\n\nSITE_URL = os.environ.get("TULPA_SITE_URL", "https://tulpa.cn").strip().rstrip("/")\nAPI = SITE_URL + "/wp-json/wp/v2"\nSITE = SITE_URL.split("//")[-1].split("/")[0]\n\nENDPOINTS = {\n    "posts.json": ("posts", "_fields=id,date,modified,link,slug,title,content,excerpt,categories,tags,featured_media"),\n    "pages.json": ("pages", "_fields=id,date,modified,link,slug,title,content,excerpt,parent,menu_order"),\n    "categories.json": ("categories", "per_page=100"),\n    "tags.json": ("tags", "per_page=100"),\n}\n\ns = requests.Session()\ns.headers.update({"User-Agent": "Mozilla/5.0 (compatible; OfflineBlogBuilder/1.0)"})\n\n\ndef fet' +
        'ch_all(path, fields):\n    """自动翻页抓全量。"""\n    out, page = [], 1\n    while True:\n        url = f"{API}/{path}?per_page=100&page={page}&{fields}"\n        r = s.get(url, timeout=60)\n        r.raise_for_status()\n        batch = r.json()\n        if not isinstance(batch, list) or not batch:\n            break\n        out.extend(batch)\n        total = int(r.headers.get("X-WP-TotalPages", "1"))\n        print(f"  {path} 第 {page}/{total} 页: {len(batch)} 条", flush=True)\n        if page >= total:\n            break\n        page += 1\n    return out\n\n\nif __name__ == "__main__":\n    print(f"来源站点: {SITE_URL}", flush=True)\n    for fname, (path, fields) in ENDPOINTS.items():\n        try:\n            data = fetch_all(path, fields)\n            with open(os.path.join(DATA, fname), "w", encoding="utf-8") as f:\n                json.dump(data, f, ensure_ascii=False)\n            print(f"已保存 {fname}: {len(data)} 条", flush=True)\n        except Exception as e:\n            print(f"抓取 {path} 失败: {e}", flush=True)\n    ' +
        '        raise\n    print("抓取完成，数据目录:", DATA, flush=True)\n'),
    '00b-fetch-incremental.py': ('# -*- coding: utf-8 -*-\n"""增量抓取：只抓最新的 N 篇 / 指定 ID / 关键词文章，合并进现有 data/posts.json。\n模式由环境变量 TULPA_FETCH_MODE 决定：\n  latest  - 抓最新 N 篇（TULPA_FETCH_N，默认 5）\n  ids     - 按文章 ID 抓（TULPA_FETCH_IDS，逗号分隔，如 2165,2163）\n  search  - 按关键词搜索抓（TULPA_FETCH_KEYWORD）\n抓到的文章按 id 覆盖合并进 posts.json，其余文章保持不变。\n"""\nimport os, json, requests\n\nROOT = os.environ.get("TULPA_TOOL_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\nSITE_ID = os.environ.get("TULPA_SITE_ID", "tulpa-offline").strip() or "tulpa-offline"\nDATA = os.path.join(ROOT, "data", SITE_ID)\nos.makedirs(DATA, exist_ok=True)\nPOSTS = os.path.join(DATA, "posts.json")\n\nSITE_URL = os.environ.get("TULPA_SITE_URL", "https://tulpa.cn").strip().rstrip("/")\nAPI = SITE_URL + "/wp-json/wp/v2/posts"\nFIELDS = "_fields=id,date,modified,link,slug,title,content,excerpt,categories,tags,featured_media"\n\nmode = os.environ.get("TULPA_FETCH_MODE", "latest").strip().lower()\ns = requests.Session()\ns.headers.update({"User-Agent": "Mozilla/5.0 (compatible; Offlin' +
        'eBlogBuilder/1.0)"})\n\n\ndef get(url):\n    r = s.get(url, timeout=60)\n    r.raise_for_status()\n    return r.json()\n\n\ndef fetch_latest(n):\n    return get(f"{API}?orderby=date&order=desc&per_page={n}&{FIELDS}")\n\n\ndef fetch_ids(ids):\n    return get(f"{API}?include={ids}&per_page=100&{FIELDS}")\n\n\ndef fetch_search(kw):\n    from urllib.parse import quote\n    return get(f"{API}?search={quote(kw)}&per_page=100&{FIELDS}")\n\n\nif __name__ == "__main__":\n    if mode == "latest":\n        n = int(os.environ.get("TULPA_FETCH_N", "5"))\n        print(f"模式：抓最新 {n} 篇", flush=True)\n        incoming = fetch_latest(n)\n    elif mode == "ids":\n        ids = os.environ.get("TULPA_FETCH_IDS", "").strip()\n        if not ids:\n            raise RuntimeError("未指定文章 ID")\n        print(f"模式：按 ID 抓取 {ids}", flush=True)\n        incoming = fetch_ids(ids)\n    elif mode == "search":\n        kw = os.environ.get("TULPA_FETCH_KEYWORD", "").strip()\n        if not kw:\n            raise RuntimeError("未指定关键词")\n        print(f"模式：按关' +
        '键词「{kw}」搜索", flush=True)\n        incoming = fetch_search(kw)\n    else:\n        raise RuntimeError(f"未知增量模式: {mode}")\n\n    if not incoming:\n        print("没有抓到文章。请检查 ID / 关键词是否正确。", flush=True)\n        raise SystemExit(0)\n\n    # 读现有数据\n    existing = []\n    if os.path.exists(POSTS):\n        existing = json.load(open(POSTS, encoding="utf-8"))\n    by_id = {p["id"]: p for p in existing}\n    before = len(by_id)\n\n    # 按 id 合并：新抓的覆盖旧的；全新的追加\n    added, updated = [], []\n    for p in incoming:\n        pid = p["id"]\n        title = p.get("title", {}).get("rendered", "")[:30]\n        if pid in by_id:\n            updated.append((pid, title))\n        else:\n            added.append((pid, title))\n        by_id[pid] = p\n\n    merged = sorted(by_id.values(), key=lambda x: x["id"], reverse=True)\n    with open(POSTS, "w", encoding="utf-8") as f:\n        json.dump(merged, f, ensure_ascii=False)\n\n    print(f"合并完成：原有 {before} 篇 → 现在 {len(merged)} 篇", flush=True)\n    for pid, t in added:\n        print(f"  [新增]' +
        ' {pid}  {t}", flush=True)\n    for pid, t in updated:\n        print(f"  [更新] {pid}  {t}", flush=True)\n    print("提示：接下来点「生成离线站」重建网页，再点「推送上线」发布。", flush=True)\n'),
    '01-build-articles.py': ('# -*- coding: utf-8 -*-\n"""运行前先按需修改本文件顶部 ROOT / OUT 配置。数据放在 ../data/，产出放在 ../site/。"""\nimport os\n# -*- coding: utf-8 -*-\n"""通用站点配置：由 GUI 通过环境变量注入，默认值保持 tulpa 站向后兼容。"""\nimport os as _os\nfrom urllib.parse import urlparse as _urlparse\nSITE_ID = _os.environ.get("TULPA_SITE_ID", "tulpa-offline").strip() or "tulpa-offline"\nSITE_URL = _os.environ.get("TULPA_SITE_URL", "https://tulpa.cn").strip().rstrip("/")\nSITE_NAME = _os.environ.get("TULPA_SITE_NAME", "Tulpa之家").strip() or "离线站"\nSITE_MODE = _os.environ.get("TULPA_SITE_MODE", "tulpa").strip().lower()\nPINNED_ID = int(_os.environ.get("TULPA_PINNED_ID", "1872") or 0)\nPINNED_TITLE = _os.environ.get("TULPA_PINNED_TITLE", "t家使用指南【2025.5】")\n_host = _urlparse(SITE_URL).netloc.lower()\nSITE_HOSTS = (_host, "www." + _host) if not _host.startswith("www.") else (_host, _host[4:])\n\n\ndef localize(s):\n    """把 tulpa 专属品牌/来源替换为当前站点的名称与地址。"""\n    s = s.replace("Tulpa之家(离线存档)", SITE_NAME + "(离线存档)")\n    s = s.replace("TULPA之家", SITE_NAME)\n    s = s.replace("Tu' +
        'lpa之家", SITE_NAME)\n    s = s.replace("t家使用指南【2025.5】", PINNED_TITLE)\n    s = s.replace("https://tulpa.cn", SITE_URL)\n    s = s.replace("www.tulpa.cn", _host)\n    s = s.replace("tulpa.cn", _host)\n    return s\n\nROOT = _os.environ.get("TULPA_TOOL_DIR") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))\nDATA = _os.path.join(ROOT, "data", SITE_ID)\nSITE = _os.path.join(ROOT, "site", SITE_ID)\n_os.makedirs(SITE, exist_ok=True)\n\n# -*- coding: utf-8 -*-\n"""把 tulpa.cn 的 96 篇 WordPress 文章生成完全离线的静态博客。"""\nimport os, re, json, html, hashlib, urllib.parse, datetime\nfrom concurrent.futures import ThreadPoolExecutor, as_completed\nfrom bs4 import BeautifulSoup\nimport requests\n\nBASE = DATA\nOUT = SITE\nASSETS = os.path.join(OUT, "assets")\nos.makedirs(ASSETS, exist_ok=True)\n\nposts = json.load(open(os.path.join(BASE, "posts.json"), encoding="utf-8"))\npages = json.load(open(os.path.join(BASE, "pages.json"), encoding="utf-8"))\ncats = json.load(open(os.path.join(BASE, "categories.json"), encoding=' +
        '"utf-8"))\ntags = json.load(open(os.path.join(BASE, "tags.json"), encoding="utf-8"))\ncat_map = {c["id"]: html.unescape(c["name"]) for c in cats}\ntag_map = {t["id"]: html.unescape(t["name"]) for t in tags}\n\n\ndef norm_path(url):\n    """把文章 URL 归一化为可比较的路径（去掉 query/fragment/embed，解码百分号）。"""\n    if not url:\n        return ""\n    p = urllib.parse.urlparse(url)\n    path = urllib.parse.unquote(p.path).lower()\n    path = re.sub(r"/embed/?$", "", path)\n    path = re.sub(r"/+$", "", path) or "/"\n    return path\n\n\npost_by_path = {}\nfor p in posts:\n    post_by_path[norm_path(p["link"])] = p\nlocal_name = {p["id"]: "post-%d.html" % p["id"] for p in posts}\n\n# 站点独立页面（WordPress pages）\npage_by_path = {}\npage_name = {}\nfor pg in pages:\n    fn = "page-%d.html" % pg["id"]\n    page_name[pg["id"]] = fn\n    page_by_path[norm_path(pg["link"])] = fn\n    page_by_path["/" + pg["slug"].lower()] = fn\n\n# 按时间从新到旧\nposts_sorted = sorted(posts, key=lambda p: p["date"], reverse=True)\n\n# ---------- 收集图片并下载 ----------\nimg_re' +
        'cords = {}  # url -> local relative path\n\n\ndef collect_images():\n    urls = set()\n    for p in posts + pages:\n        soup = BeautifulSoup(p["content"]["rendered"], "html.parser")\n        for im in soup.find_all("img"):\n            src = im.get("src", "")\n            if src.startswith("http"):\n                urls.add(src)\n    return sorted(urls)\n\n\nsession = requests.Session()\nsession.headers.update({"User-Agent": "Mozilla/5.0 (compatible; OfflineBlogBuilder/1.0)"})\n\n\ndef download_image(url):\n    ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower()\n    if ext not in (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg", ".ico"):\n        ext = ".img"\n    fname = hashlib.md5(url.encode("utf-8")).hexdigest()[:18] + ext\n    dest = os.path.join(ASSETS, fname)\n    if os.path.exists(dest) and os.path.getsize(dest) > 0:\n        return url, "assets/" + fname, True\n    try:\n        r = session.get(url, timeout=25)\n        r.raise_for_status()\n        if len(r.content) < 20:\n   ' +
        '         return url, None, False\n        with open(dest, "wb") as f:\n            f.write(r.content)\n        return url, "assets/" + fname, True\n    except Exception as e:\n        return url, None, False\n\n\nimage_urls = collect_images()\nprint("发现远程图片:", len(image_urls))\nwith ThreadPoolExecutor(max_workers=12) as ex:\n    futs = [ex.submit(download_image, u) for u in image_urls]\n    ok = fail = 0\n    for f in as_completed(futs):\n        url, rel, success = f.result()\n        if success:\n            img_records[url] = rel\n            ok += 1\n        else:\n            print("图片下载失败:", url[:120])\n            fail += 1\nprint("图片下载成功/失败:", ok, fail)\n\n# ---------- 内容转换 ----------\n\n\ndef clean_text(s):\n    return html.unescape(BeautifulSoup(s, "html.parser").get_text(" ", strip=True))\n\n\ndef resolve_local(url):\n    """若 URL 对应本站文章，返回本地文件名。"""\n    p = urllib.parse.urlparse(url)\n    if p.netloc and p.netloc.lower() not in SITE_HOSTS:\n        return None\n    target = norm_path(url)\n    post = post_by_' +
        'path.get(target)\n    if post:\n        return local_name[post["id"]]\n    return page_by_path.get(target)\n\n\ndef transform_content(raw):\n    soup = BeautifulSoup(raw, "html.parser")\n\n    # iframe -> 链接卡片\n    for iframe in soup.find_all("iframe"):\n        src = iframe.get("src", "")\n        title = iframe.get("title") or "嵌入内容"\n        local = resolve_local(src)\n        card = soup.new_tag("div")\n        card["class"] = "embed-card"\n        if local:\n            a = soup.new_tag("a")\n            a["href"] = local\n            a.string = "📖 站内文章引用：" + title + "（本地打开）"\n            card.append(a)\n        else:\n            target = src or "#"\n            a = soup.new_tag("a")\n            a["href"] = target\n            a["target"] = "_blank"\n            a["rel"] = "noopener"\n            a.string = "🔗 嵌入内容（需联网）：" + title\n            card.append(a)\n        iframe.replace_with(card)\n\n    # 图片：本地化\n    for im in soup.find_all("img"):\n        src = im.get("src", "")\n        if src.startswith("http"):\n' +
        '            rel = img_records.get(src)\n            if rel:\n                im["src"] = rel\n            else:\n                im["src"] = src\n        for attr in ("srcset", "sizes", "data-src", "data-srcset"):\n            if attr in im.attrs:\n                del im[attr]\n        im["loading"] = "lazy"\n\n    # 链接：站内文章改本地，其余标记外链\n    for a in soup.find_all("a"):\n        href = a.get("href", "")\n        if href.startswith("http") or href.startswith("/"):\n            absolute = urllib.parse.urljoin(SITE_URL + "/", href)\n            local = resolve_local(absolute)\n            if local:\n                a["href"] = local\n                a["class"] = a.get("class", []) + ["local-link"]\n            else:\n                u = urllib.parse.urlparse(absolute)\n                if u.netloc.lower() in SITE_HOSTS:\n                    a["href"] = absolute\n                    a["target"] = "_blank"\n                    a["rel"] = "noopener"\n                    a["title"] = "站内页面需联网查看"\n        # 清理 WordPress 的' +
        ' target="dlt" 之类的异常值\n        if a.get("target") and a["target"] not in ("_blank", "_self"):\n            del a["target"]\n\n    # 自动为标题生成锚点目录\n    toc = []\n    for i, h in enumerate(soup.find_all(["h2", "h3"])):\n        anchor = "sec-%d" % i\n        h["id"] = anchor\n        toc.append((h.name, anchor, h.get_text(" ", strip=True)))\n    return str(soup), toc\n\n\nCSS = """\n:root{--bg:#fbfaf7;--fg:#24292f;--muted:#6b7280;--line:#e6e2da;--accent:#8a4b2a;--accent-soft:#f5ece5;--card:#fff}\n*{box-sizing:border-box}\nbody{margin:0;background:var(--bg);color:var(--fg);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;line-height:1.8;font-size:16px}\na{color:var(--accent);text-decoration:none}\na:hover{text-decoration:underline}\n.wrap{max-width:920px;margin:0 auto;padding:0 22px}\nheader.top{background:var(--card);border-bottom:1px solid var(--line)}\nheader.top .wrap{display:flex;align-items:center;justify-content:space-between;min-height:' +
        '64px;gap:16px;flex-wrap:wrap}\n.brand{font-weight:700;font-size:19px;letter-spacing:.3px}\n.brand small{display:block;font-weight:400;font-size:12px;color:var(--muted);letter-spacing:0}\n.tools{display:flex;align-items:center;gap:12px;font-size:14px;color:var(--muted)}\n.tools a{padding:6px 12px;border:1px solid var(--line);border-radius:8px;background:#fff}\n.article{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:38px 42px;margin:28px 0;box-shadow:0 1px 3px rgba(0,0,0,.03)}\n.article h1{font-size:29px;line-height:1.4;margin:0 0 14px;letter-spacing:-.3px}\n.meta{color:var(--muted);font-size:13px;display:flex;flex-wrap:wrap;gap:8px 16px;border-bottom:1px solid var(--line);padding-bottom:16px;margin-bottom:24px}\n.tag{display:inline-block;background:var(--accent-soft);color:var(--accent);border-radius:999px;padding:2px 10px;font-size:12px;margin-right:5px}\n.toc{background:#faf7f2;border:1px solid var(--line);border-radius:10px;padding:14px 20px;margin:0 0 26px;fon' +
        't-size:14px}\n.toc summary{cursor:pointer;font-weight:600;color:var(--accent)}\n.toc ol{margin:10px 0 0;padding-left:22px}\n.toc li{margin:2px 0}\n.content h2{font-size:22px;margin:34px 0 12px;padding-bottom:6px;border-bottom:1px solid var(--line)}\n.content h3{font-size:18px;margin:26px 0 10px}\n.content h4{font-size:16px;margin:20px 0 8px}\n.content p{margin:12px 0}\n.content img{max-width:100%;height:auto;display:block;margin:18px auto;border-radius:6px}\n.content blockquote{margin:18px 0;padding:10px 18px;border-left:3px solid var(--accent);background:#faf7f2;color:#4b5563}\n.content hr{border:0;border-top:1px solid var(--line);margin:30px 0}\n.content pre,.content code{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:14px}\n.content pre{background:#f6f6f4;padding:16px;border-radius:8px;overflow:auto}\n.content table{border-collapse:collapse;width:100%;margin:16px 0;font-size:14px}\n.content th,.content td{border:1px solid var(--line);padding:8px 10px;text-align:left}\n.conten' +
        't th{background:#faf7f2}\n.embed-card{border:1px dashed #c8b6a6;background:#fdfaf6;border-radius:8px;padding:10px 14px;margin:14px 0;font-size:14px}\n.nav{display:flex;justify-content:space-between;gap:16px;margin:22px 0 40px;flex-wrap:wrap}\n.nav a{flex:1 1 240px;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 18px}\n.nav a span{display:block;font-size:12px;color:var(--muted)}\nfooter{border-top:1px solid var(--line);color:var(--muted);font-size:12px;padding:20px 0 40px;text-align:center}\n/* index */\n.hero{padding:46px 0 20px}\n.hero h1{font-size:34px;margin:0 0 8px}\n.hero p{color:var(--muted);margin:0}\n.searchbar{display:flex;gap:10px;flex-wrap:wrap;margin:24px 0 12px}\n.searchbar input{flex:1 1 260px;padding:11px 14px;border:1px solid var(--line);border-radius:9px;font-size:15px;background:#fff;outline:none}\n.searchbar input:focus{border-color:var(--accent)}\n.filters{display:flex;gap:7px;flex-wrap:wrap;margin:6px 0 22px}\n.filters button{border:1px solid ' +
        'var(--line);background:#fff;border-radius:999px;padding:5px 13px;font-size:13px;cursor:pointer;color:var(--fg)}\n.filters button.active{background:var(--accent);border-color:var(--accent);color:#fff}\n.year{font-size:20px;font-weight:700;margin:30px 0 12px;color:var(--accent)}\n.list{display:flex;flex-direction:column;gap:10px}\n.item{background:var(--card);border:1px solid var(--line);border-radius:11px;padding:16px 20px;transition:border-color .15s}\n.item:hover{border-color:#c8b6a6}\n.item h3{margin:0 0 5px;font-size:17px;font-weight:650}\n.item .desc{color:var(--muted);font-size:13px;line-height:1.6;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}\n.item .info{font-size:12px;color:#9ca3af;margin-top:6px}\n.item.pinned{border-color:var(--accent);background:var(--accent-soft)}\n.pin-label{display:inline-block;background:var(--accent);color:#fff;border-radius:6px;padding:1px 8px;font-size:12px;margin-right:8px;vertical-align:2px}\n.count{color:var(--muted);fo' +
        'nt-size:13px;margin:4px 0 10px}\n@media(max-width:640px){.article{padding:24px 20px}.article h1{font-size:23px}.hero h1{font-size:27px}.wrap{padding:0 14px}}\n"""\n\nPAGE_TPL = """<!DOCTYPE html>\n<html lang="zh-Hans"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<title>{title} · Tulpa之家 离线博客</title><style>{css}</style></head><body>\n<header class="top"><div class="wrap"><div class="brand"><a href="index.html">Tulpa之家(离线存档)</a><small>共 {total} 篇 · 本地存档</small></div><div class="tools"><a href="index.html">返回目录</a><a href="{source}" target="_blank" rel="noopener">原文</a></div></div></header>\n<div class="wrap"><article class="article"><h1>{title}</h1>\n<div class="meta"><span>🗓 {date}</span><span>📁 {cats}</span>{tags}</div>\n{toc}\n<div class="content">{content}</div></article>\n<nav class="nav">{prev}{next}</nav></div>\n<footer class="wrap">离线存档生成于 {generated} · 来源 <a href="https://tulpa.cn/" target="_blank" rel="noopener">tulpa.cn</a> · 图片与正文均已本地化</' +
        'footer>\n</body></html>"""\n\nnow = datetime.datetime.now().strftime("%Y-%m-%d")\n\nfor i, p in enumerate(posts_sorted):\n    title = clean_text(p["title"]["rendered"])\n    content, toc = transform_content(p["content"]["rendered"])\n    cnames = [cat_map.get(c, str(c)) for c in p.get("categories", [])]\n    tnames = [tag_map.get(t, str(t)) for t in p.get("tags", [])]\n    date = p["date"][:10]\n    toc_html = ""\n    if toc:\n        lis = "".join(\'<li><a href="#%s">%s</a></li>\' % (a, html.escape(t)) for _, a, t in toc if t)\n        toc_html = \'<details class="toc"><summary>本文目录（%d 节）</summary><ol>%s</ol></details>\' % (len(toc), lis)\n    tags_html = "".join(\'<span class="tag">#%s</span>\' % html.escape(t) for t in tnames)\n    cat_html = " / ".join(html.escape(c) for c in cnames) if cnames else "未分类"\n    prev_html = next_html = ""\n    if i + 1 < len(posts_sorted):\n        q = posts_sorted[i + 1]\n        prev_html = \'<a href="%s"><span>← 更早</span>%s</a>\' % (local_name[q["id"]], html.escape(clean_text' +
        '(q["title"]["rendered"])))\n    if i > 0:\n        q = posts_sorted[i - 1]\n        next_html = \'<a href="%s" style="text-align:right"><span>更新 →</span>%s</a>\' % (local_name[q["id"]], html.escape(clean_text(q["title"]["rendered"])))\n    if not prev_html:\n        prev_html = "<span></span>"\n    if not next_html:\n        next_html = "<span></span>"\n    out = PAGE_TPL.format(title=html.escape(title), css=CSS, total=len(posts), source=p["link"], date=date,\n                          cats=cat_html, tags=tags_html, toc=toc_html, content=content, prev=prev_html,\n                          next=next_html, generated=now)\n    with open(os.path.join(OUT, local_name[p["id"]]), "w", encoding="utf-8") as f:\n        f.write(localize(out))\n\n# ---------- 站点独立页面（投稿须知、常见问答、使用目录等） ----------\nfor pg in pages:\n    title = clean_text(pg["title"]["rendered"])\n    content, toc = transform_content(pg["content"]["rendered"])\n    date = pg.get("date", "")[:10]\n    toc_html = ""\n    if toc:\n        lis = "".join(\'<li><' +
        'a href="#%s">%s</a></li>\' % (a, html.escape(t)) for _, a, t in toc if t)\n        toc_html = \'<details class="toc"><summary>本页目录（%d 节）</summary><ol>%s</ol></details>\' % (len(toc), lis)\n    out = PAGE_TPL.format(title=html.escape(title), css=CSS, total=len(posts), source=pg["link"], date=date,\n                          cats="站点页面", tags="", toc=toc_html, content=content,\n                          prev="<span></span>", next="<span></span>", generated=now)\n    with open(os.path.join(OUT, page_name[pg["id"]]), "w", encoding="utf-8") as f:\n        f.write(localize(out))\nprint("站点页面 HTML:", len(pages))\n\n# ---------- 首页索引 ----------\nitems = []\nfor p in posts_sorted:\n    title = clean_text(p["title"]["rendered"])\n    desc = clean_text(p["excerpt"]["rendered"])[:150]\n    cnames = [cat_map.get(c, "") for c in p.get("categories", [])]\n    tnames = [tag_map.get(t, "") for t in p.get("tags", [])]\n    items.append({"title": title, "desc": desc, "date": p["date"][:10], "year": p["date"][:4],\n         ' +
        '         "cats": cnames, "tags": tnames, "file": local_name[p["id"]],\n                  "pinned": PINNED_ID and p["id"] == PINNED_ID})\n\npinned_html = ""\nfor x in [i for i in items if i["pinned"]]:\n    tags = "".join(\'<span class="tag">%s</span>\' % html.escape(c) for c in x["cats"])\n    pinned_html += (\'<div class="item pinned"><h3><span class="pin-label">📌 置顶</span>\'\n                    \'<a href="%s">%s</a></h3><div class="desc">%s</div>\'\n                    \'<div class="info">%s &nbsp;·&nbsp; %s</div></div>\'\n                    % (x["file"], html.escape(x["title"]), html.escape(x["desc"]), x["date"], tags))\n\nitems_json = json.dumps(items, ensure_ascii=False)\nINDEX_TPL = """<!DOCTYPE html><html lang="zh-Hans"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<title>Tulpa之家 · 离线博客（96 篇）</title><style>{css}</style></head><body>\n<header class="top"><div class="wrap"><div class="brand">Tulpa之家 · 离线博客<small>完全本地可用 · 图片已存档</small></div><div class' +
        '="tools"><span>共 {total} 篇</span><span>生成于 {generated}</span></div></div></header>\n<div class="wrap"><div class="hero"><h1>全部文章</h1><p>按发表时间倒序排列；点击标题在本地阅读，无需联网。</p></div>\n{pinned_html}\n<div class="searchbar"><input id="q" type="search" placeholder="搜索标题、摘要、标签…（支持空格分隔多个关键词）" autocomplete="off"></div>\n<div class="filters" id="filters"></div>\n<div class="count" id="count"></div><div id="list"></div></div>\n<footer class="wrap">离线存档生成于 {generated} · 来源 <a href="https://tulpa.cn/" target="_blank" rel="noopener">tulpa.cn</a> · 外部链接仍需联网</footer>\n<script>\nconst DATA = {data};\nlet activeCat = \'全部\';\nconst filters = document.getElementById(\'filters\');\nconst cats = [\'全部\', ...new Set(DATA.flatMap(x => x.cats))];\ncats.forEach(c => {{ const b = document.createElement(\'button\'); b.textContent = c; b.dataset.cat = c; if(c === \'全部\') b.className = \'active\'; b.onclick = () => {{ activeCat = c; document.querySelectorAll(\'#filters button\').forEach(x => x.classList.toggle(\'active\', x === b)); render(); }}; fi' +
        'lters.appendChild(b); }});\nfunction esc(s) {{ return String(s).replace(/[&<>"\']/g, m => ({{\'&\':\'&amp;\',\'<\':\'&lt;\',\'>\':\'&gt;\',\'"\':\'&quot;\',"\'":\'&#39;\'}}[m])); }}\nfunction render() {{\n  const q = document.getElementById(\'q\').value.trim().toLowerCase();\n  const words = q ? q.split(/\\\\s+/) : [];\n  const found = DATA.filter(x => {{\n    if (x.pinned) return false;\n    if (activeCat !== \'全部\' && !x.cats.includes(activeCat)) return false;\n    const hay = (x.title + \' \' + x.desc + \' \' + x.cats.join(\' \') + \' \' + x.tags.join(\' \')).toLowerCase();\n    return words.every(w => hay.includes(w));\n  }});\n  document.getElementById(\'count\').textContent = \'找到 \' + found.length + \' 篇\';\n  const list = document.getElementById(\'list\');\n  if (!found.length) {{ list.innerHTML = \'<p style="color:#6b7280">没有匹配的文章。</p>\'; return; }}\n  let html = \'\', year = \'\';\n  found.forEach(x => {{\n    if (x.year !== year) {{ year = x.year; html += \'<div class="year">\' + year + \' 年</div>\'; }}\n    const tags = x.cats.map(c => \'<span ' +
        'class="tag">\' + esc(c) + \'</span>\').join(\'\');\n    html += \'<div class="item"><h3><a href="\' + x.file + \'">\' + esc(x.title) + \'</a></h3><div class="desc">\' + esc(x.desc) + \'</div><div class="info">\' + x.date + \' &nbsp;·&nbsp; \' + tags + \'</div></div>\';\n  }});\n  list.innerHTML = html;\n}}\ndocument.getElementById(\'q\').addEventListener(\'input\', render);\nrender();\n</script></body></html>"""\n\nindex_html = INDEX_TPL.format(css=CSS, total=len(posts), generated=now, data=items_json,\n                              pinned_html=pinned_html)\nwith open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:\n    f.write(localize(index_html))\n\nreadme = """Tulpa之家 · 离线博客\\n========================\\n\\n来源：https://tulpa.cn/\\n文章数量：%d 篇（WordPress REST API 全量抓取）\\n生成时间：%s\\n\\n使用方法：\\n  1. 双击打开 index.html（目录页，支持搜索与分类筛选）\\n  2. 点击文章标题即可本地阅读，无需联网\\n  3. 图片存放在 assets/ 目录，请勿删除\\n\\n说明：\\n  - 站内文章链接已改为本地相对链接\\n  - 视频/嵌入内容因无法离线播放，已转换为可点击的原链接（需联网）\\n  - 少数外部图片若下载失败会保留原始 URL（需联网）\\n  - 全部页面为纯 HTML + 内联 CSS/JS，不依赖任何外部资源\\n""" ' +
        '% (len(posts), now)\nwith open(os.path.join(OUT, "使用说明.txt"), "w", encoding="utf-8") as f:\n    f.write(localize(readme))\n\nprint("生成完成:", OUT)\nprint("文章 HTML:", len(posts), "图片:", len(img_records))\n'),
    '02-build-pages.py': ('# -*- coding: utf-8 -*-\n"""运行前先按需修改本文件顶部 ROOT / OUT 配置。数据放在 ../data/，产出放在 ../site/。"""\nimport os\n# -*- coding: utf-8 -*-\n"""通用站点配置：由 GUI 通过环境变量注入，默认值保持 tulpa 站向后兼容。"""\nimport os as _os\nfrom urllib.parse import urlparse as _urlparse\nSITE_ID = _os.environ.get("TULPA_SITE_ID", "tulpa-offline").strip() or "tulpa-offline"\nSITE_URL = _os.environ.get("TULPA_SITE_URL", "https://tulpa.cn").strip().rstrip("/")\nSITE_NAME = _os.environ.get("TULPA_SITE_NAME", "Tulpa之家").strip() or "离线站"\nSITE_MODE = _os.environ.get("TULPA_SITE_MODE", "tulpa").strip().lower()\nPINNED_ID = int(_os.environ.get("TULPA_PINNED_ID", "1872") or 0)\nPINNED_TITLE = _os.environ.get("TULPA_PINNED_TITLE", "t家使用指南【2025.5】")\n_host = _urlparse(SITE_URL).netloc.lower()\nSITE_HOSTS = (_host, "www." + _host) if not _host.startswith("www.") else (_host, _host[4:])\n\n\ndef localize(s):\n    """把 tulpa 专属品牌/来源替换为当前站点的名称与地址。"""\n    s = s.replace("Tulpa之家(离线存档)", SITE_NAME + "(离线存档)")\n    s = s.replace("TULPA之家", SITE_NAME)\n    s = s.replace("Tu' +
        'lpa之家", SITE_NAME)\n    s = s.replace("t家使用指南【2025.5】", PINNED_TITLE)\n    s = s.replace("https://tulpa.cn", SITE_URL)\n    s = s.replace("www.tulpa.cn", _host)\n    s = s.replace("tulpa.cn", _host)\n    return s\n\nROOT = _os.environ.get("TULPA_TOOL_DIR") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))\nDATA = _os.path.join(ROOT, "data", SITE_ID)\nSITE = _os.path.join(ROOT, "site", SITE_ID)\n_os.makedirs(SITE, exist_ok=True)\n\n# -*- coding: utf-8 -*-\n"""按 tulpa.cn 原站手机版首页版式生成离线博客 index.html。"""\nimport json, html, os, re\nfrom bs4 import BeautifulSoup\n\nBASE = DATA\nOUT = os.path.join(SITE, "index.html")\n\nposts = json.load(open(os.path.join(BASE, "posts.json"), encoding="utf-8"))\ncats = json.load(open(os.path.join(BASE, "categories.json"), encoding="utf-8"))\ncat_map = {c["id"]: c["name"] for c in cats}\n\n\ndef clean(s):\n    return html.unescape(BeautifulSoup(s, "html.parser").get_text(" ", strip=True))\n\n\ndef date_cn(iso):\n    y, m, d = iso[:10].split("-")\n    return "%s-%d-%d" % (y, ' +
        'int(m), int(d))\n\n\ndef title_of(p):\n    t = clean(p["title"]["rendered"])\n    return re.sub(r"\\s*[–-]\\s*" + re.escape(SITE_NAME) + r"\\s*$", "", t).strip()\n\n\nfor p in posts:\n    p["_title"] = title_of(p)\n    p["_file"] = "post-%d.html" % p["id"]\n    p["_cats"] = [cat_map.get(c, "") for c in p.get("categories", [])]\n    p["_date"] = date_cn(p["date"])\n\nposts_sorted = sorted(posts, key=lambda p: p["date"], reverse=True)\npinned = [p for p in posts_sorted if PINNED_ID and p["id"] == PINNED_ID]\nhqta = [p for p in posts_sorted if SITE_MODE == "tulpa" and "H问T答" in p["_title"] and p["id"] != PINNED_ID]\nmain_list = [p for p in posts_sorted if p not in pinned and p not in hqta]\n\n\ndef row(p, pinned_style=False):\n    cls = "post-row pinned" if pinned_style else "post-row"\n    title = html.escape(p["_title"])\n    if pinned_style:\n        title = PINNED_TITLE if PINNED_TITLE else title\n    cats_text = " ".join(p["_cats"])\n    return (\'<div class="%s" data-search="%s"><a href="%s">%s</a>\'\n            ' +
        '\'<span class="date">（%s）</span></div>\'\n            % (cls, html.escape((p["_title"] + " " + p["_date"] + " " + cats_text).lower()),\n               p["_file"], title, p["_date"]))\n\n\ncat_order = ["Tulpa 教程", "入门 / 普及类", "其他教程", "叙述 / 对话类", "描绘 / 投影类",\n             "附体 / 交换类", "Tulpa 花名册", "不知道看哪个就请点这里", "归档", "杂谈", "论文文献"]\nCAT_FILE = {"Tulpa 教程": "guide.html", "入门 / 普及类": "cat-intro.html", "其他教程": "cat-others.html",\n            "叙述 / 对话类": "cat-narration.html", "描绘 / 投影类": "cat-visualization.html",\n            "附体 / 交换类": "cat-possession.html", "Tulpa 花名册": "cat-tupper.html",\n            "不知道看哪个就请点这里": "cat-web-guide.html", "归档": "cat-archived.html",\n            "杂谈": "cat-zatan.html", "论文文献": "cat-thesis.html"}\ncat_count = {c["name"]: c.get("count", 0) for c in cats}\nif SITE_MODE != "tulpa":\n    cat_order = [c["name"] for c in cats]\n    CAT_FILE = {c["name"]: "cat-%d.html" % c["id"] for c in cats}\ncat_items = "".join(\'<li><a href="%s">%s</a> <span class="cnt">(%d)</span></li>\'\n         ' +
        '           % (CAT_FILE[c], html.escape(c), cat_count.get(c, 0)) for c in cat_order if c in cat_count)\n\n# 站点独立页面入口\npages = json.load(open(os.path.join(BASE, "pages.json"), encoding="utf-8"))\npage_items = "".join(\'<li><a href="page-%d.html">%s</a></li>\'\n                     % (pg["id"], html.escape(clean(pg["title"]["rendered"]))) for pg in pages)\n\nCSS = """\n*{box-sizing:border-box}\nbody{margin:0;background:#f2f3f5;color:#333;font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",Arial,sans-serif;font-size:16px;line-height:1.75}\na{color:#1d87c4;text-decoration:none}\na:hover{text-decoration:underline}\nheader{background:#fff;border-bottom:1px solid #e5e5e5;height:62px;display:flex;align-items:center;justify-content:space-between;padding:0 22px;position:sticky;top:0;z-index:10}\n.brand{font-size:26px;font-weight:600;color:#1b6fc4;letter-spacing:.5px}\n.icons{display:flex;gap:10px}\n.icon{width:42px;height:42px;background:#f3f3f3;border:0;border-radius:2px;display:flex;ali' +
        'gn-items:center;justify-content:center;font-size:22px;color:#444;cursor:pointer}\n.icon:hover{background:#e9e9e9}\n#nav{display:none;position:absolute;right:22px;top:60px;max-height:70vh;overflow-y:auto;background:#fff;border:1px solid #ddd;box-shadow:0 4px 14px rgba(0,0,0,.12);padding:8px 0;min-width:170px}\n#nav a{display:block;padding:8px 18px;font-size:15px;color:#333}\n#nav a:hover{background:#f5f8fb;text-decoration:none}\n.wrap{max-width:780px;margin:18px auto 40px;padding:0 12px}\n.card{background:#fff;border:1px solid #e3e3e3;border-radius:2px}\n.pad{padding:22px 28px}\nh2{font-size:25px;font-weight:500;color:#333;margin:0 0 18px}\nh3{font-size:20px;font-weight:500;color:#444;margin:26px 0 10px}\np{margin:12px 0}\n.meta{display:flex;align-items:center;gap:22px;color:#909090;font-size:14px;padding:12px 0;border-top:1px solid #eee;border-bottom:1px solid #eee;margin-bottom:18px}\n.sep{height:5px;background:#d9d9d9;margin:0;border:0}\n.date{color:#555;font-size:15px;margin-left:2px}\n.post-row{' +
        'margin:7px 0;line-height:1.85}\n.post-row.pinned{margin:14px 0 18px}\n.post-row.pinned a{font-size:22px;font-weight:700;color:#1779b8}\n.post-row a{font-size:16px}\n.widget{background:#fff;border:1px solid #e3e3e3;margin:16px 12px}\n.widget h2{font-size:18px;margin:0;padding:12px 18px;background:#fafafa;border-bottom:1px solid #eee}\n.widget ul{list-style:none;margin:0;padding:0}\n.widget li{border-bottom:1px solid #eee;padding:9px 18px;font-size:15px}\n.widget li:last-child{border-bottom:0}\n.cnt{color:#999;font-size:14px}\n.search{display:flex;gap:8px;padding:14px 16px}\n.search input{flex:1;padding:9px 12px;border:1px solid #ccc;font-size:15px;outline:none}\n.search button{background:#1e88c8;color:#fff;border:0;padding:0 20px;font-size:15px;cursor:pointer}\n.hint{color:#888;font-size:13px;padding:0 16px 14px}\n.topsearch{display:none;background:#f6f6f6;border-bottom:1px solid #e5e5e5;padding:9px 16px}\n.topsearch form{display:flex;gap:8px;max-width:780px;margin:0 auto;align-items:center}\n.topsearc' +
        'h .tsico{font-size:18px;color:#888}\n.topsearch input{flex:1;min-width:0;padding:8px 10px;border:1px solid #ddd;background:#fff;font-size:15px;outline:none}\n.topsearch button{background:#1e88c8;color:#fff;border:0;padding:8px 18px;font-size:15px;cursor:pointer}\n.ts-count{color:#888;font-size:13px;margin:0 0 12px}\n.small{font-size:15px}\n.red{color:#c62828}\n.blue{color:#1d87c4}\n@media(max-width:600px){.pad{padding:18px 18px}h2{font-size:22px}.brand{font-size:22px}.post-row a{font-size:15px}.post-row.pinned a{font-size:19px}}\n"""\n\npage = """<!DOCTYPE html><html lang="zh-Hans"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<title>TULPA之家 · 离线存档</title><style>{css}</style></head><body>\n<header><div class="brand">Tulpa之家(离线存档)</div><div class="icons"><button class="icon" id="menu" aria-label="目录">☰</button><button class="icon" id="searchIcon" aria-label="搜索">🔍</button></div>\n<nav id="nav"><a href="guide.html">教程</a><a href="deploy-help.html">恢复' +
        '网站说明</a><a href="#cats">分类</a></nav></header>\n<div id="topsearch" class="topsearch"><form id="topform"><span class="tsico">🔍</span><input id="tsq" type="search" placeholder="搜索文章…" autocomplete="off"><button type="submit">搜索</button></form></div>\n<script>\ndocument.getElementById(\'menu\').onclick=(e)=>{{e.stopPropagation();const n=document.getElementById(\'nav\');n.style.display=(n.style.display===\'block\'?\'none\':\'block\');document.getElementById(\'topsearch\').style.display=\'none\';}};\ndocument.getElementById(\'searchIcon\').onclick=(e)=>{{e.stopPropagation();const t=document.getElementById(\'topsearch\');const open=t.style.display===\'block\';t.style.display=open?\'none\':\'block\';document.getElementById(\'nav\').style.display=\'none\';if(!open)document.getElementById(\'tsq\').focus();}};\ndocument.getElementById(\'topform\').onsubmit=(e)=>{{e.preventDefault();const v=document.getElementById(\'tsq\').value.trim();if(v)location.href=\'search.html?q=\'+encodeURIComponent(v);}};\ndocument.addEventListener(\'click\',(e)=' +
        '>{{if(!e.target.closest(\'header\')&&!e.target.closest(\'#topsearch\')){{document.getElementById(\'nav\').style.display=\'none\';document.getElementById(\'topsearch\').style.display=\'none\';}}}});\n</script>\n<div class="wrap">\n<div class="card pad" id="intro">\n<h2>本站简介</h2>\n<div class="meta"><span>📅</span><span>👤</span></div>\n<p>🐧 <a href="https://tulpa.cn/groups-list/" target="_blank" rel="noopener">中文社区QQ群列表（请点击图标进入）</a></p>\n<h3>友情网站</h3>\n<p><a href="https://www.pluralitycn.com" target="_blank" rel="noopener">（推荐站点）泛多意识体社群网站</a> <span class="red">（2024-4-10）</span><br>\n<a href="https://wiki.pluralitycn.com/%E9%A6%96%E9%A1%B5" target="_blank" rel="noopener">（更多术语补充）多意识体中文百科</a><br>\n<a href="https://tulpa.cn/泛多意识体社群网站列表/" target="_blank" rel="noopener">泛多意识体社群其他网站</a></p>\n<h3>Tulpa简介</h3>\n<p>Tulpa（读音：偷帕）是一种新兴的心理学现象，在表现上类似于幻想伙伴。幻想伙伴本身在国内除B站、知乎等平台的相关文化作品主题下有少量讨论之外，并没有引起多少重视；但在国外，它却十分常见：例如在美国，7岁的儿童中有65%拥有幻想伙伴，12岁人群里有9%依然拥有幻想伙伴。</p>\n<p>Tulpa练习者认为，通过足够的练习与暗示，可以在大脑中产生另一个思维。目前国内缺少一个系统的、科学的网站来介绍这种现象，希望本站能' +
        '够填补这方面的空白。换言之，本站致力于从科学的角度看待和研究Tulpa及其他多意识体现象。如果你对超自然异闻/灵异事件/神秘主义/玄学现象/藏传佛教感兴趣，那么我们觉得你来错了地方——同一名词是可以有不同义项的。</p>\n</div>\n<hr class="sep">\n<div class="card pad" id="notice">\n<h2>注意</h2>\n<p>郑重声明：本站所有译文及原创文章，未经作者同意默认禁止转载；<a href="https://tulpa.cn/2022/10/25/" target="_blank" rel="noopener">本站属非盈利性质，从未涉及任何金钱交易/赞助（如有人以“出售定制人设/Tulpa设定/二次元形象”或提供教程等名义向您索要财物，请务必注意防骗、谨防假冒），也反对任何营销、引流行为</a>（例如，将OC和Tulpa混为一谈，或将现代Tulpamancy与都市怪谈/藏教传说扯上联系）；<span class="red">本站从未鼓励未成年人接触Tulpa。</span></p>\n<p>特别提醒：tulpa和精神医学中的DID/OSDD/解离障碍等概念并非同一概念（以及大众泛称的“人格分裂”“多重人格”等），我们无意混淆tulpa和上述的医学概念，更坚决反对强行将上述几者相提并论甚至利用tulpa这一概念满足一己私欲，以至伤害真正患者的行为（详情见上方“郑重声明”的蓝色超链接）。与此同时，tulpa也不应当被看作心理/精神疾病去看待，tulpamancy作为在国内外有长期实践的一项心理学技法，选择是否应用以创造tulpa纯属个人选择。</p>\n<p>如果您因时间紧迫不能阅读文章，也可以观看社区爱好者们制作的科普视频，例如：</p>\n<p><a href="https://www.bilibili.com/video/BV1re4y177Qo/" target="_blank" rel="noopener">精神分裂，多重人格……tulpa究竟是什么？</a><br>\n<a href="https://www.bilibili.com/video/BV15G411L7ia" target="_blank" rel="noopener">30秒，带你初步了解tulpa</a><br>\n<a href="https:' +
        '//www.bilibili.com/video/BV1BG4y1875w" target="_blank" rel="noopener">【科普向】Tulpa是什么</a><br>\n<a href="#latest">文字版科普</a></p>\n</div>\n<hr class="sep">\n<div class="card pad" id="latest">\n<h2>推荐/最新文章</h2>\n{pinned}\n{main}\n</div>\n<hr class="sep">\n<div class="card pad" id="hqta">\n<h2>【H问T答特辑】</h2>\n{hqta}\n</div>\n<hr class="sep">\n<div class="card pad" id="about">\n<h2>投稿须知</h2>\n<p>联系我们：<a href="mailto:goodman3translate@gmail.com">goodman3translate@gmail.com</a></p>\n<p>简体中文页面：<a href="#latest">点击进入</a></p>\n<p>繁体中文页面：<a href="#latest">點擊進入</a></p>\n</div>\n<div class="widget" id="cats">\n<h2>分类</h2><ul>{cat_items}</ul>\n<div class="search"><input id="q" type="search" placeholder="搜索…"><button id="go">搜索</button></div>\n<div id="resultBar" style="display:none;background:#e8f4ff;border:1px solid #b8dcff;border-radius:4px;padding:10px 12px;margin:8px 0;font-size:14px;color:#1a5a9e"></div>\n<div class="hint" id="hint">共 {total} 篇文章，全部可离线阅读。</div>\n</div>\n<div class="widget" id="sitepages">\n<h2>站点页面</h2><ul>{p' +
        "age_items}</ul>\n</div>\n</div>\n<script>\nconst q = document.getElementById('q');\nconst rows = Array.from(document.querySelectorAll('.post-row'));\nfunction filter(scroll) {{\n  const words = q.value.trim().toLowerCase().split(/\\\\s+/).filter(Boolean);\n  let n = 0;\n  const hits = [];\n  rows.forEach(r => {{\n    const ok = words.every(w => r.dataset.search.includes(w));\n    r.style.display = ok ? '' : 'none';\n    if(ok) {{ n++; hits.push(r); }}\n  }});\n  const hint = '找到 ' + n + ' 篇文章（共 ' + rows.length + ' 篇）';\n  document.getElementById('hint').textContent = hint;\n  const bar = document.getElementById('resultBar');\n  if (words.length) {{\n    bar.style.display = 'block';\n    bar.innerHTML = '';\n    const head = document.createElement('div');\n    head.style.cssText = 'font-weight:bold;margin-bottom:6px';\n    head.textContent = hint + ' · 关键词：' + q.value.trim() + '  ';\n    const clr = document.createElement('a');\n    clr.href = '#'; clr.textContent = '清除';\n    clr.style.cssText = 'color:#1a5a9e;ma" +
        "rgin-left:6px;font-weight:normal';\n    clr.onclick = (ev) => {{ ev.preventDefault(); q.value = ''; filter(false); }};\n    head.appendChild(clr);\n    bar.appendChild(head);\n    if (hits.length) {{\n      const ul = document.createElement('div');\n      hits.forEach(r => {{\n        const a = r.querySelector('a');\n        const line = document.createElement('div');\n        line.style.cssText = 'padding:5px 0;border-top:1px solid #cfe3f7';\n        const link = document.createElement('a');\n        link.href = a ? a.getAttribute('href') : '#';\n        link.textContent = a ? a.textContent : '';\n        link.style.cssText = 'color:#1a5a9e;font-weight:bold';\n        line.appendChild(link);\n        const d = r.querySelector('.date');\n        if (d) {{ const sp = document.createElement('span'); sp.textContent = ' ' + d.textContent; sp.style.cssText = 'color:#7a96b3;font-weight:normal'; line.appendChild(sp); }}\n        ul.appendChild(line);\n      }});\n      bar.appendChild(ul);\n    }} else {{\n      " +
        'const none = document.createElement(\'div\');\n      none.textContent = \'没有匹配的文章，换个关键词试试。\';\n      none.style.cssText = \'color:#7a96b3;padding:4px 0\';\n      bar.appendChild(none);\n    }}\n    if (scroll) document.getElementById(\'latest\').scrollIntoView({{behavior:\'smooth\'}});\n  }} else {{\n    bar.style.display = \'none\';\n  }}\n}}\nq.addEventListener(\'input\', () => filter(false));\ndocument.getElementById(\'go\').addEventListener(\'click\', () => filter(true));\nq.addEventListener(\'keydown\', e => {{ if(e.key === \'Enter\') filter(true); }});\ndocument.querySelectorAll(\'[data-cat]\').forEach(a => a.addEventListener(\'click\', e => {{\n  e.preventDefault(); q.value = a.dataset.cat; filter(false);\n  document.getElementById(\'latest\').scrollIntoView({{behavior:\'smooth\'}});\n}}));\n</script>\n</body></html>"""\n\nif SITE_MODE != "tulpa":\n    page = re.sub(r\'<div class="card pad" id="intro">.*?</div>\\s*<hr class="sep">\\s*<div class="card pad" id="notice">.*?</div>\\s*<hr class="sep">\\s*\', \'\', page, count=1, flags=re.S)\n' +
        '    page = re.sub(r\'<div class="card pad" id="hqta">.*?</div>\\s*<hr class="sep">\\s*\', \'\', page, count=1, flags=re.S)\n    page = re.sub(r\'<div class="card pad" id="about">.*?</div>\\s*\', \'\', page, count=1, flags=re.S)\n    page = page.replace(\'<a href="guide.html">教程</a><a href="deploy-help.html">恢复网站说明</a>\', \'\')\n    # 通用站点分类页/搜索页导航也要去掉 tulpa 专属死链（guide.html / deploy-help.html）\n    _dead_nav = \'<a href="index.html">返回首页</a><a href="guide.html">教程</a><a href="deploy-help.html">恢复网站说明</a>\'\n    _clean_nav = \'<a href="index.html">返回首页</a>\'\n\npage = page.format(css=CSS, pinned="".join(row(p, True) for p in pinned),\n                   main="".join(row(p) for p in main_list),\n                   hqta="".join(row(p) for p in hqta),\n                   cat_items=cat_items, page_items=page_items, total=len(posts))\nopen(OUT, "w", encoding="utf-8").write(localize(page))\nprint("生成:", OUT)\nprint("置顶/主列表/H问T答:", len(pinned), len(main_list), len(hqta), "总计:", len(posts))\n\n# ---------- 分类页（仿原站 /category/...）' +
        ' ----------\nCAT_PAGES = [\n    ("guide.html", "Tulpa 教程", {2, 3, 11, 8, 9, 34},\n     "在您阅读Tulpa教程的时候，我们想提醒您一点：尽信书不如无书。尤其是Tulpa这样高度依赖于个体主观实践和思维练习的事物，一定要有自己的判断。"),\n    ("cat-intro.html", "入门 / 普及类", {3}, ""),\n    ("cat-others.html", "其他教程", {11}, ""),\n    ("cat-narration.html", "叙述 / 对话类", {8}, ""),\n    ("cat-visualization.html", "描绘 / 投影类", {9}, ""),\n    ("cat-possession.html", "附体 / 交换类", {34}, ""),\n    ("cat-tupper.html", "Tulpa 花名册", {1}, ""),\n    ("cat-web-guide.html", "不知道看哪个就请点这里", {36}, ""),\n    ("cat-archived.html", "归档", {33}, ""),\n    ("cat-zatan.html", "杂谈", {18}, ""),\n    ("cat-thesis.html", "论文文献", {35}, ""),\n]\nif SITE_MODE != "tulpa":\n    CAT_PAGES = [("cat-%d.html" % c["id"], c["name"], {c["id"]}, "") for c in cats]\n\nCAT_NAV = "".join(\'<a href="%s">%s</a>\' % (f, n) for f, n, _, _ in CAT_PAGES)\n\nGUIDE_CSS = """\n.entry{background:#fff;border:1px solid #e3e3e3;padding:20px 24px;margin-bottom:14px}\n.entry h2{font-size:22px;font-weight:600;margin:0 0 10px}\n.entry .excerpt{color' +
        ':#555;font-size:15px;line-height:1.85}\n.entry .continue{display:inline-block;margin-top:8px;font-size:15px}\n.entry .postmeta{color:#999;font-size:13px;margin-top:12px;padding-top:10px;border-top:1px solid #eee}\n.entry .postmeta a{color:#1d87c4;font-size:13px}\n.note{background:#fff;border:1px solid #e3e3e3;padding:18px 24px;margin-bottom:16px;color:#444}\n.pager{display:flex;gap:8px;flex-wrap:wrap;justify-content:center;margin:22px 0}\n.pager button{border:1px solid #ccc;background:#fff;color:#1d87c4;padding:6px 12px;font-size:14px;cursor:pointer}\n.pager button.cur{background:#1e88c8;color:#fff;border-color:#1e88c8}\n.catnav{background:#fff;border:1px solid #e3e3e3;padding:12px 18px;margin-bottom:16px;font-size:14px;line-height:1.9}\n.catnav b{color:#555}\n.catnav a{display:inline-block;margin-right:14px;color:#1d87c4}\n"""\n\nCAT_TPL = """<!DOCTYPE html><html lang="zh-Hans"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<title>{title} · TULPA之家 ' +
        '离线存档</title><style>{css}{extra}</style></head><body>\n<header><div class="brand">Tulpa之家(离线存档)</div><div class="icons"><button class="icon" id="menu" aria-label="目录">☰</button><a class="icon" href="index.html" aria-label="首页">⌂</a></div>\n<nav id="nav"><a href="index.html">返回首页</a><a href="guide.html">教程</a><a href="deploy-help.html">恢复网站说明</a></nav></header>\n<script>document.getElementById(\'menu\').onclick=()=>document.getElementById(\'nav\').style.display=(document.getElementById(\'nav\').style.display===\'block\'?\'none\':\'block\');</script>\n<div class="wrap"><div class="card pad">\n<h2>{title}</h2>\n<div class="meta"><span>类别</span><span><a href="index.html">订阅</a></span></div>\n{note}\n</div>\n<div class="catnav"><b>分类导航：</b>{catnav}</div>\n<div id="entries"></div>\n<div class="pager" id="pager"></div>\n</div>\n<script>\nconst DATA = {data};\nconst PER = 10;\nlet page = 1;\nconst pages = Math.ceil(DATA.length / PER);\nfunction render() {{\n  const box = document.getElementById(\'entries\');\n  box.innerHTML = ' +
        '\'\';\n  DATA.slice((page-1)*PER, page*PER).forEach(x => {{\n    const cats = x.cats.map(c => \'<a href="index.html">\' + c + \'</a>\').join(\', \');\n    box.insertAdjacentHTML(\'beforeend\',\n      \'<div class="entry"><h2><a href="\' + x.file + \'">\' + x.title + \'</a></h2>\' +\n      \'<div class="excerpt">\' + x.excerpt + \'…</div>\' +\n      \'<a class="continue" href="\' + x.file + \'">继续阅读 \' + x.title + \'</a>\' +\n      \'<div class="postmeta">发表于：\' + x.date + \'<br>分类：\' + (cats || \'{title}\') + \'</div></div>\');\n  }});\n  const p = document.getElementById(\'pager\'); p.innerHTML = \'\';\n  for (let i = 1; i <= pages; i++) {{\n    const b = document.createElement(\'button\'); b.textContent = i;\n    if (i === page) b.className = \'cur\';\n    b.onclick = () => {{ page = i; render(); window.scrollTo({{top:0, behavior:\'smooth\'}}); }};\n    p.appendChild(b);\n  }}\n}}\nrender();\n</script></body></html>"""\n\nOUTDIR = os.path.dirname(OUT)\nfor fname, title, ids, note_text in CAT_PAGES:\n    sel = [p for p in posts_sorted if ids & set(p' +
        '["categories"])]\n    cdata = []\n    for p in sel:\n        excerpt = re.sub(r"\\s*继续阅读.*$", "", clean(p["excerpt"]["rendered"]))[:190]\n        cdata.append({"title": p["_title"], "file": p["_file"], "excerpt": excerpt,\n                      "date": p["_date"], "cats": [c for c in p["_cats"] if c]})\n    page_html = CAT_TPL.format(css=CSS, extra=GUIDE_CSS, title=title,\n                          catnav=CAT_NAV,\n                          note=(\'<div class="note">\' + note_text + \'</div>\') if note_text else \'\',\n                          data=json.dumps(cdata, ensure_ascii=False))\n    out = os.path.join(OUTDIR, fname)\n    if SITE_MODE != "tulpa":\n        page_html = page_html.replace(_dead_nav, _clean_nav)\n    open(out, "w", encoding="utf-8").write(localize(page_html))\n    print("生成:", fname, "文章:", len(sel))\n\n# ---------- 私有→公有恢复网站说明页 ----------\nHELP_CSS = """\nhtml,body{max-width:100%;overflow-x:hidden}\nbody{overflow-wrap:anywhere}\n.card{overflow:hidden}\npre{background:#f6f6f4;border:1px solid' +
        ' #e5e5e5;border-radius:4px;padding:12px 16px;overflow:auto;font-size:14px;color:#333;white-space:pre-wrap;word-break:break-all}\ncode{background:#f3f3f3;padding:1px 5px;border-radius:3px;font-size:14px}\n.warn{background:#fff8e1;border:1px solid #ffe082;padding:12px 18px;margin:14px 0}\n.ok{background:#e8f5e9;border:1px solid #b7dfb9;padding:12px 18px;margin:14px 0}\n.steps{counter-reset:s;padding-left:0;list-style:none}\n.steps li{position:relative;padding:10px 0 10px 40px;border-bottom:1px solid #eee}\n.steps li:before{counter-increment:s;content:counter(s);position:absolute;left:0;top:10px;width:26px;height:26px;background:#1e88c8;color:#fff;border-radius:50%;text-align:center;line-height:26px;font-size:14px}\n"""\n\nHELP_TPL = """<!DOCTYPE html><html lang="zh-Hans"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<title>私有→公有后如何恢复网站 · TULPA之家</title><style>{css}{extra}</style></head><body>\n<header><div class="brand">Tulpa之家(离线存档)</div><div clas' +
        's="icons"><button class="icon" id="menu" aria-label="目录">☰</button><a class="icon" href="index.html" aria-label="首页">⌂</a></div>\n<nav id="nav"><a href="index.html">返回首页</a><a href="guide.html">教程</a><a href="deploy-help.html">恢复网站说明</a></nav></header>\n<script>document.getElementById(\'menu\').onclick=()=>document.getElementById(\'nav\').style.display=(document.getElementById(\'nav\').style.display===\'block\'?\'none\':\'block\');</script>\n<div class="wrap"><div class="card pad">\n<h2>私有 → 公有后如何恢复网站</h2>\n<p>你的账号是 <strong>GitHub Free</strong>。Free 方案只支持<strong>公开仓库</strong>使用 GitHub Pages。把仓库改为私有时，GitHub 会<strong>自动取消发布</strong> Pages 站点，网站就会变成 404。</p>\n<div class="ok">这不是文件丢失：仓库内容、Git 历史、Pages 设置都还在，只是当前部署被删除了，需要重新触发一次部署。</div>\n<h3>1. 把仓库改回公有</h3>\n<ol class="steps"><li>打开 <a href="https://github.com/onoomo/tulpa-archive/settings" target="_blank" rel="noopener">仓库 Settings</a></li>\n<li>拉到最底部 <strong>Danger Zone</strong></li>\n<li>点 <strong>Change repository visibility</strong> → 选 <strong>Public</stro' +
        'ng></li>\n<li>按提示输入仓库名确认</li></ol>\n<h3>2. 确认 Pages 发布源</h3>\n<p>打开 <a href="https://github.com/onoomo/tulpa-archive/settings/pages" target="_blank" rel="noopener">Settings → Pages</a>，确认 <strong>Build and deployment → Source</strong> 为：</p>\n<ul><li><strong>Deploy from a branch</strong></li><li>Branch：<code>main</code></li><li>Folder：<code>/ (root)</code></li></ul>\n<h3>3. 触发一次新部署（关键）</h3>\n<p>改回公有后站点<strong>不会自动恢复</strong>。最简单的方法：在 GitHub 网页上打开仓库里任意一个文件（例如 <code>使用说明.txt</code>），点右上角铅笔编辑，随便改动一个字符，然后选 <strong>Commit directly to the main branch</strong> → <strong>Commit changes</strong>。</p>\n<p>也可以用本地命令提交一个空提交：</p>\n<pre>git commit --allow-empty -m "trigger pages rebuild"\ngit push origin main</pre>\n<div class="warn">单纯在 Pages 设置里点一次 Save 不一定会触发部署，优先用上面的提交方式。</div>\n<h3>4. 等待构建完成</h3>\n<p>打开 <a href="https://github.com/onoomo/tulpa-archive/actions" target="_blank" rel="noopener">Actions</a> 或 Settings → Pages，等状态从 <code>building</code> 变成 <code>built</code>，一般需要 30 秒到 2 分钟。</p>\n<h3>5. 验证</h3>\n<p' +
        '>访问 <a href="https://onoomo.github.io/tulpa-archive/" target="_blank" rel="noopener">https://onoomo.github.io/tulpa-archive/</a>，能看到「TULPA之家」首页即恢复成功。如果仍是 404，再等 1～2 分钟，或再 push 一次空提交。</p>\n<h3>恢复后的注意事项</h3>\n<ul><li><strong>网址不变</strong>：仍是 <code>https://onoomo.github.io/tulpa-archive/</code>。</li>\n<li><strong>文件不会丢</strong>：96 篇文章、图片、教程页、Git 历史都保留。</li>\n<li>公开后 <strong>Actions 运行历史和日志所有人可见</strong>；切换可见性也会清除仓库的星标和关注者。</li>\n<li>若改了仓库名，Pages 网址会跟着变。</li></ul>\n<p class="small">完整 Markdown 版见仓库中的 <code>私有转公有后如何恢复网站.md</code>。<br>\n参考：<a href="https://docs.github.com/zh/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility" target="_blank" rel="noopener">GitHub：设置仓库可见性</a> · <a href="https://docs.github.com/articles/unpublishing-a-project-pages-site/" target="_blank" rel="noopener">GitHub：取消发布与重新启用站点</a></p>\n</div></div>\n</body></html>"""\n\nhelp_path = os.path.join(os.path.dirname(OUT), "deploy-help.html")\nif SITE_MODE == "tulpa"' +
        ':\n    open(help_path, "w", encoding="utf-8").write(localize(HELP_TPL.format(css=CSS, extra=HELP_CSS)))\n    print("生成:", help_path)\nelse:\n    # 恢复说明页是 tulpa 仓库专属内容，通用站点不生成，避免错误文案\n    if os.path.exists(help_path):\n        os.remove(help_path)\n\n# ---------- 搜索结果页（仿原站 /?s=关键词） ----------\nSEARCH_CSS = """\n.searchbox{background:#fff;border:1px solid #e3e3e3;padding:14px 18px;display:flex;gap:8px;margin-bottom:12px}\n.searchbox .tsico{font-size:20px;color:#888;align-self:center}\n.searchbox input{flex:1;min-width:0;padding:9px 12px;border:1px solid #ccc;font-size:16px;outline:none}\n.searchbox button{background:#1e88c8;color:#fff;border:0;padding:0 22px;font-size:15px;cursor:pointer}\n.searchtitle{font-size:26px;font-weight:500;color:#222;margin:0 0 4px}\n.searchtip{color:#888;font-size:13px;margin:0 0 4px}\n.result-entry{background:#fff;border:1px solid #e3e3e3;padding:20px 24px;margin-bottom:14px}\n.result-entry h2{font-size:22px;font-weight:500;margin:0 0 8px}\n.result-entry .score{color:#999;font' +
        '-size:12px;font-weight:normal;margin-left:8px}\n.snippet{color:#555;font-size:15px;line-height:1.9;margin:6px 0}\n.snippet mark{background:#fff2a8;color:#b26a00;padding:0 2px}\n.result-entry .continue{display:inline-block;margin-top:6px;font-size:15px}\n.result-entry .toggle{display:inline-block;margin-top:6px;margin-left:14px;font-size:14px;color:#1d87c4;cursor:pointer}\n.fulltext{display:none;margin-top:12px;padding:14px 16px;background:#fafafa;border:1px solid #eee;font-size:15px;line-height:1.95;white-space:pre-wrap;max-height:520px;overflow:auto}\n.fulltext.on{display:block}\n.result-entry .postmeta{color:#999;font-size:13px;margin-top:12px;padding-top:10px;border-top:1px solid #eee;line-height:2}\n.result-entry .postmeta a{color:#1d87c4;font-size:13px}\n.noresult{background:#fff;border:1px solid #e3e3e3;padding:24px;color:#777}\n.loading{color:#888;padding:16px}\n@media(max-width:600px){.searchtitle{font-size:21px}.result-entry h2{font-size:19px}.result-entry{padding:16px}}\n"""\n\nSEARCH_TPL ' +
        '= """<!DOCTYPE html><html lang="zh-Hans"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<title>搜索 · TULPA之家 离线存档</title><style>{css}{extra}</style></head><body>\n<header><div class="brand">Tulpa之家(离线存档)</div><div class="icons"><button class="icon" id="menu" aria-label="目录">☰</button><button class="icon" id="searchIcon" aria-label="搜索">🔍</button></div>\n<nav id="nav"><a href="index.html">返回首页</a><a href="guide.html">教程</a><a href="deploy-help.html">恢复网站说明</a></nav></header>\n<div id="topsearch" class="topsearch"><form id="topform"><span class="tsico">🔍</span><input id="tsq" type="search" placeholder="搜索正文任意内容…" autocomplete="off"><button type="submit">搜索</button></form></div>\n<script>\ndocument.getElementById(\'menu\').onclick=(e)=>{{e.stopPropagation();const n=document.getElementById(\'nav\');n.style.display=(n.style.display===\'block\'?\'none\':\'block\');document.getElementById(\'topsearch\').style.display=\'none\';}};\ndocument.getElementById(\'searchIco' +
        'n\').onclick=(e)=>{{e.stopPropagation();const t=document.getElementById(\'topsearch\');t.style.display=t.style.display===\'block\'?\'none\':\'block\';document.getElementById(\'nav\').style.display=\'none\';if(t.style.display===\'block\')document.getElementById(\'tsq\').focus();}};\ndocument.getElementById(\'topform\').onsubmit=(e)=>{{e.preventDefault();const v=document.getElementById(\'tsq\').value.trim();if(v)location.href=\'search.html?q=\'+encodeURIComponent(v);}};\n</script>\n<div class="wrap">\n<div class="card pad" style="padding-bottom:10px"><h2 class="searchtitle" id="stitle">搜索</h2><p class="searchtip">可输入标题或正文中的任意一段话，全文检索 96 篇文章</p></div>\n<div class="searchbox"><span class="tsico">🔍</span><input id="q2" type="search" placeholder="输入一段话或关键词…" autocomplete="off"><button id="go2">搜索</button></div>\n<div id="results"><div class="loading">正在加载全文索引…</div></div>\n<div class="widget" id="cats"><h2>分类</h2><ul>{cat_items}</ul></div>\n</div>\n<script src="search-data.js"></script>\n<script>\nconst CATS = {cats};\nfuncti' +
        'on params(){{const o={{}};location.search.slice(1).split(\'&\').forEach(kv=>{{if(!kv)return;const [k,v]=kv.split(\'=\');o[k]=decodeURIComponent((v||\'\').replace(/\\\\+/g,\' \'));}});return o;}}\nfunction esc(s){{return String(s).replace(/[&<>\\"]/g,c=>({{\'&\':\'&amp;\',\'<\':\'&lt;\',\'>\':\'&gt;\',\'\\"\':\'&quot;\'}}[c]));}}\nfunction tokens(kw){{\n  const raw=kw.toLowerCase().replace(/[，。！？、；：（）【】\\\\[\\\\]《》“”‘’…—\\\\-—\\\\s]+/g,\' \').trim();\n  const out=new Set();\n  raw.split(/\\\\s+/).filter(Boolean).forEach(t=>{{\n    out.add(t);\n    if(t.length>3){{for(let n=2;n<=4;n++){{for(let i=0;i+n<=t.length;i++)out.add(t.slice(i,i+n));}}}}\n    else if(t.length===3){{out.add(t.slice(0,2));out.add(t.slice(1,2));}}\n  }});\n  return Array.from(out).filter(t=>t.length>=1);\n}}\nfunction snippet(text, toks){{\n  if(!text||!toks.length)return esc((text||\'\').slice(0,160));\n  const low=text.toLowerCase();\n  let best=-1,bestTok=\'\';\n  // 优先找最长命中片段\n  const sorted=toks.slice().sort((a,b)=>b.length-a.length);\n  for(const t of sorted){{const i=low' +
        '.indexOf(t);if(i>=0){{best=i;bestTok=t;break;}}}}\n  if(best<0)return esc(text.slice(0,160));\n  const start=Math.max(0,best-90), end=Math.min(text.length,best+bestTok.length+150);\n  let frag=text.slice(start,end);\n  // 高亮所有命中词（长词优先，避免重复高亮）\n  const uniq=sorted.slice(0,40);\n  let safe=esc(frag);\n  // 在转义后的文本上按原词位置高亮：用占位法\n  for(const t of uniq){{\n    if(!t)continue;\n    const et=esc(t);\n    const re=new RegExp(et.replace(/[.*+?^${{}}()|[\\\\]\\\\\\\\]/g,\'\\\\\\\\$&\'),\'g\');\n    safe=safe.replace(re,m=>\'<mark>\'+m+\'</mark>\');\n  }}\n  safe=safe.replace(/<mark>(<mark>[^<]*<\\\\/mark>)+<\\\\/mark>/g,m=>m.replace(/<\\\\/?mark>/g,\'\'));\n  return (start>0?\'…\':\'\')+safe+(end<text.length?\'…\':\'\');\n}}\nfunction run(){{\n  const kw=(document.getElementById(\'q2\').value||\'\').trim();\n  document.getElementById(\'stitle\').textContent=\'搜索：\'+kw;\n  document.title=\'搜索：\'+kw+\' · TULPA之家\';\n  const box=document.getElementById(\'results\');\n  if(!kw){{box.innerHTML=\'<div class="noresult">请输入要搜索的内容（标题或正文中的一段话）。</div>\';return;}}\n  const DATA=' +
        'window.SEARCH_DATA||[];\n  if(!DATA.length){{box.innerHTML=\'<div class="noresult">全文索引未加载，请确认 search-data.js 与本页面在同一目录。</div>\';return;}}\n  const toks=tokens(kw);\n  // 长片段（>=4字）作为强信号：整段话里这类片段最多\n  const strong=toks.filter(w=>w.length>=4);\n  const scored=DATA.map(x=>{{\n    const t=(x.title||\'\').toLowerCase(), txt=(x.text||\'\').toLowerCase(), cats=(x.cats||[]).join(\' \').toLowerCase();\n    let score=0, hit=0, strongHit=0;\n    for(const w of toks){{\n      const inT=t.indexOf(w)>=0, inC=cats.indexOf(w)>=0, inX=txt.indexOf(w)>=0;\n      if(!(inT||inC||inX))continue;\n      const weight=w.length>=4?6:(w.length===3?3:1);\n      if(inT){{score+=weight*4;hit++;if(w.length>=4)strongHit++;}}\n      else if(inC){{score+=weight*2;hit++;}}\n      else {{score+=weight;hit++;if(w.length>=4)strongHit++;}}\n    }}\n    // 整段话连续出现在正文里，额外加分\n    const fullKw=kw.replace(/[，。！？、；：（）【】\\[\\]《》“”‘’…—\\-\\s]+/g,\'\').toLowerCase();\n    if(fullKw.length>=6 && txt.indexOf(fullKw)>=0)score+=500;\n    return {{x,score,hit,strongHit}}' +
        ';\n  }}).filter(o=>o.hit>0 && (strong.length===0||o.strongHit>=Math.min(2,strong.length))).sort((a,b)=>b.score-a.score);\n  if(!scored.length){{box.innerHTML=\'<div class="noresult">没有找到匹配的文章，换个说法或关键词试试。</div>\';return;}}\n  box.innerHTML=\'<div class="searchtip" style="margin-bottom:10px">找到 \'+scored.length+\' 篇相关文章（按相关度排序）</div>\'+scored.map((o,idx)=>{{\n    const x=o.x;\n    const cats=(x.cats||[]).map(c=>\'<a href="\'+(CATS[c]||\'index.html\')+\'">\'+esc(c)+\'</a>\').join(\', \');\n    return \'<div class="result-entry"><h2><a href="\'+x.file+\'">\'+esc(x.title)+\'</a><span class="score">相关度 \'+o.hit+\'</span></h2>\'+\n      \'<div class="snippet">\'+snippet(x.text,toks)+\'</div>\'+\n      \'<a class="continue" href="\'+x.file+\'">阅读完整文章 →</a>\'+\n      \'<span class="toggle" data-i="\'+idx+\'">展开全文</span>\'+\n      \'<div class="fulltext" id="ft\'+idx+\'">\'+esc(x.text)+\'</div>\'+\n      \'<div class="postmeta">发表于：\'+x.date+\'\u3000作者：\u3000分类：\'+(cats||\'未分类\')+\'</div></div>\';\n  }}).join(\'\');\n  box.querySelectorAll(\'.toggle\').forEach(b=>b.oncli' +
        'ck=()=>{{\n    const el=document.getElementById(\'ft\'+b.dataset.i);\n    const on=el.classList.toggle(\'on\');\n    b.textContent=on?\'收起全文\':\'展开全文\';\n  }});\n}}\nconst kw0=(params().q||\'\').trim();\ndocument.getElementById(\'q2\').value=kw0;\nif(window.SEARCH_DATA){{run();}}else{{window.addEventListener(\'load\',run);}}\ndocument.getElementById(\'go2\').onclick=run;\ndocument.getElementById(\'q2\').addEventListener(\'keydown\',e=>{{if(e.key===\'Enter\')run();}});\n</script></body></html>"""\n\ncat_file_map = {name: CAT_FILE[name] for name in CAT_FILE}\nsearch_path = os.path.join(os.path.dirname(OUT), "search.html")\nsearch_html = SEARCH_TPL.format(css=CSS, extra=SEARCH_CSS, cat_items=cat_items,\n                      cats=json.dumps(cat_file_map, ensure_ascii=False))\n# 文章数按实际站点动态显示（不再写死 96）\nsearch_html = search_html.replace("全文检索 96 篇文章", "全文检索 %d 篇文章" % len(posts))\nif SITE_MODE != "tulpa":\n    search_html = search_html.replace(_dead_nav, _clean_nav)\nopen(search_path, "w", encoding="utf-8").write(localize(search_html)' +
        ')\nprint("生成: search.html（全文检索版）")\n\n'),
    '03-build-search.py': ('# -*- coding: utf-8 -*-\n"""运行前先按需修改本文件顶部 ROOT / OUT 配置。数据放在 ../data/，产出放在 ../site/。"""\nimport os\n# -*- coding: utf-8 -*-\n"""通用站点配置：由 GUI 通过环境变量注入，默认值保持 tulpa 站向后兼容。"""\nimport os as _os\nfrom urllib.parse import urlparse as _urlparse\nSITE_ID = _os.environ.get("TULPA_SITE_ID", "tulpa-offline").strip() or "tulpa-offline"\nSITE_URL = _os.environ.get("TULPA_SITE_URL", "https://tulpa.cn").strip().rstrip("/")\nSITE_NAME = _os.environ.get("TULPA_SITE_NAME", "Tulpa之家").strip() or "离线站"\nSITE_MODE = _os.environ.get("TULPA_SITE_MODE", "tulpa").strip().lower()\nPINNED_ID = int(_os.environ.get("TULPA_PINNED_ID", "1872") or 0)\nPINNED_TITLE = _os.environ.get("TULPA_PINNED_TITLE", "t家使用指南【2025.5】")\n_host = _urlparse(SITE_URL).netloc.lower()\nSITE_HOSTS = (_host, "www." + _host) if not _host.startswith("www.") else (_host, _host[4:])\n\n\ndef localize(s):\n    """把 tulpa 专属品牌/来源替换为当前站点的名称与地址。"""\n    s = s.replace("Tulpa之家(离线存档)", SITE_NAME + "(离线存档)")\n    s = s.replace("TULPA之家", SITE_NAME)\n    s = s.replace("Tu' +
        'lpa之家", SITE_NAME)\n    s = s.replace("t家使用指南【2025.5】", PINNED_TITLE)\n    s = s.replace("https://tulpa.cn", SITE_URL)\n    s = s.replace("www.tulpa.cn", _host)\n    s = s.replace("tulpa.cn", _host)\n    return s\n\nROOT = _os.environ.get("TULPA_TOOL_DIR") or _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))\nDATA = _os.path.join(ROOT, "data", SITE_ID)\nSITE = _os.path.join(ROOT, "site", SITE_ID)\n_os.makedirs(SITE, exist_ok=True)\n\n# -*- coding: utf-8 -*-\n"""从离线文章 HTML 提取正文，生成 search-data.js 供全文检索。"""\nimport os, json, re\nfrom bs4 import BeautifulSoup\n\nBASE = DATA\nOUTDIR = SITE\nposts = json.load(open(os.path.join(BASE, "posts.json"), encoding="utf-8"))\ncats = json.load(open(os.path.join(BASE, "categories.json"), encoding="utf-8"))\ncat_map = {c["id"]: c["name"] for c in cats}\n\nrecords = []\nfor p in posts:\n    pid = p["id"]\n    fname = "post-%d.html" % pid\n    fp = os.path.join(OUTDIR, fname)\n    if not os.path.exists(fp):\n        continue\n    soup = BeautifulSoup(open(fp, encoding="ut' +
        'f-8").read(), "html.parser")\n    # 正文容器：优先 article / .entry-content / .content\n    body = (soup.find("article") or soup.find(class_="entry-content")\n            or soup.find(class_="article-content") or soup.find(class_="content"))\n    text_nodes = []\n    if body:\n        for t in body.stripped_strings:\n            s = t.strip()\n            if s and len(s) > 1:\n                text_nodes.append(s)\n    # 兜底：从 posts.json 的正文取纯文本\n    if not text_nodes:\n        txt = BeautifulSoup(p["content"]["rendered"], "html.parser").get_text(" ", strip=True)\n        text_nodes = [s for s in txt.split("\\n") if s.strip()]\n    full = "\\n".join(text_nodes)\n    title = re.sub(r"\\s*[–-]\\s*" + re.escape(SITE_NAME) + r"\\s*$", "", BeautifulSoup(p["title"]["rendered"], "html.parser").get_text(" ", strip=True)).strip()\n    y, m, d = p["date"][:10].split("-")\n    date_cn = "%s-%d-%d" % (y, int(m), int(d))\n    records.append({\n        "id": pid,\n        "title": title,\n        "file": fname,\n        "date": date_c' +
        'n,\n        "cats": [cat_map.get(c, "") for c in p.get("categories", []) if cat_map.get(c, "")],\n        "text": full,\n    })\n\nout = os.path.join(OUTDIR, "search-data.js")\nwith open(out, "w", encoding="utf-8") as f:\n    f.write("window.SEARCH_DATA=" + json.dumps(records, ensure_ascii=False, separators=(",", ":")) + ";")\nprint("生成:", out, "文章:", len(records), "大小:", round(os.path.getsize(out)/1024), "KB")\nprint("示例:", records[0]["title"][:30] if records else "无", "| 正文长度:", len(records[0]["text"]) if records else 0)\n'),
    '04-inject-theme.py': ('# -*- coding: utf-8 -*-\n"""给离线站全部 HTML 注入明暗切换 + localStorage 记忆"""\nimport glob, io, os, sys\n\nSRC = os.environ.get(\'TULPA_TOOL_SITE\') or (sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.environ.get(\'TULPA_TOOL_DIR\', \'.\'), \'site\'))\n\n# 暗色主题 CSS：覆盖变量体系 + 硬编码颜色的站点页 + 悬浮按钮样式\nDARK_CSS = """\n/* === 明暗切换：暗色主题 === */\nhtml.dark, html.dark body{background:#16181d!important;color:#d8dae0!important}\nhtml.dark{--bg:#16181d;--fg:#d8dae0;--muted:#9aa0ac;--line:#33363f;--accent:#e0a878;--accent-soft:#3a2f26;--card:#1e2128!important}\n/* 变量体系页面（文章页） */\nhtml.dark body{background:var(--bg)!important;color:var(--fg)!important}\nhtml.dark .article,html.dark .card,html.dark header.top,html.dark .widget,html.dark .toc,html.dark blockquote,html.dark pre,html.dark .tools a{background:#1e2128!important;color:var(--fg)!important;border-color:#33363f!important}\nhtml.dark .toc,html.dark blockquote,html.dark pre{background:#24272e!important}\nhtml.dark h1,html.dark h2,html.dark h3,html.dark h4,html.dark .content h' +
        '2,html.dark .content h3{color:#e8eaf0!important}\nhtml.dark a,html.dark .brand,html.dark .post-row.pinned a{color:#7cb8e8!important}\nhtml.dark .meta,html.dark .date,html.dark .cnt,html.dark .hint,html.dark .ts-count,html.dark .brand small,html.dark .tools{color:#9aa0ac!important}\nhtml.dark .tag{background:#3a2f26!important;color:#e0a878!important}\nhtml.dark th,html.dark td{border-color:#33363f!important}\nhtml.dark .sep{background:#33363f!important}\nhtml.dark input,html.dark .search input,html.dark .topsearch input{background:#24272e!important;color:#e8eaf0!important;border-color:#444!important}\nhtml.dark .search button,html.dark .topsearch button{background:#2b7fb8!important;color:#fff!important}\n/* 硬编码站点页（首页/分类/搜索页） */\nhtml.dark header,html.dark #nav,html.dark .topsearch{background:#1e2128!important;border-color:#33363f!important}\nhtml.dark #nav a{color:#d8dae0!important}\nhtml.dark #nav a:hover{background:#2b2f38!important}\nhtml.dark .icon{background:#2b2f38!important;color:#d8dae0!imp' +
        'ortant}\nhtml.dark .icon:hover{background:#363b46!important}\nhtml.dark .card,html.dark .widget,html.dark .widget h2{background:#1e2128!important;border-color:#33363f!important}\nhtml.dark .widget h2{background:#24272e!important}\nhtml.dark .widget li{border-color:#33363f!important}\nhtml.dark .post-row a,html.dark h2,html.dark h3{color:#d8dae0!important}\nhtml.dark .post-row.pinned a,html.dark .blue{color:#7cb8e8!important}\nhtml.dark .red{color:#e88a8a!important}\nhtml.dark .date,html.dark .cnt{color:#9aa0ac!important}\n/* 分类页/搜索页硬编码白底元素 */\nhtml.dark .entry,html.dark .note,html.dark .searchbox,html.dark .result-entry,html.dark .catnav,html.dark .fulltext,html.dark .noresult,html.dark .warn{background:#1e2128!important;border-color:#33363f!important;color:#d8dae0!important}\nhtml.dark .entry .excerpt,html.dark .entry .postmeta,html.dark .catnav b,html.dark .small,html.dark .snippet{color:#b8bdc8!important}\nhtml.dark .entry h2,html.dark .result-entry h2,html.dark .note h2{color:#e8eaf0!important' +
        '}\nhtml.dark .pager button,html.dark .filters button{background:#24272e!important;color:#7cb8e8!important;border-color:#444!important}\nhtml.dark .pager button.cur,html.dark .filters button.active{background:#2b7fb8!important;color:#fff!important;border-color:#2b7fb8!important}\nhtml.dark code,html.dark pre{background:#24272e!important;color:#e8eaf0!important;border-color:#33363f!important}\nhtml.dark .content th,html.dark .embed-card{background:#24272e!important;border-color:#444!important}\nhtml.dark .searchbox input,html.dark .result-entry input{background:#24272e!important;color:#e8eaf0!important;border-color:#444!important}\nhtml.dark .snippet mark{background:#5c4d22!important;color:#ffdf8a!important}\n/* 悬浮切换按钮 */\n#themeToggle{position:fixed;right:16px;bottom:18px;z-index:9999;width:46px;height:46px;border-radius:50%;border:1px solid #ddd;background:#fff;color:#333;font-size:21px;cursor:pointer;box-shadow:0 2px 10px rgba(0,0,0,.15);display:flex;align-items:center;justify-content:center;' +
        'line-height:1}\nhtml.dark #themeToggle{background:#2b2f38;color:#ffd479;border-color:#444;box-shadow:0 2px 12px rgba(0,0,0,.5)}\n#themeToggle:hover{transform:scale(1.06)}\n@media(max-width:600px){#themeToggle{right:12px;bottom:12px;width:42px;height:42px;font-size:19px}}\n"""\n\n# 应用主题的脚本（同步执行，避免闪烁）+ 按钮点击逻辑\nTHEME_SCRIPT = """\n<script>\n(function(){\n  var KEY=\'vitepress-theme-appearance\';\n  var saved=localStorage.getItem(KEY);\n  var dark = saved ? saved===\'dark\' : false;\n  if(dark) document.documentElement.classList.add(\'dark\');\n  function apply(d){\n    document.documentElement.classList.toggle(\'dark\',d);\n    localStorage.setItem(KEY, d?\'dark\':\'light\');\n    var b=document.getElementById(\'themeToggle\');\n    if(b) b.textContent = d?\'\\\\u2600\':\'\\\\uD83C\\\\uDF19\';\n  }\n  window.__tulpaApplyTheme=apply;\n  document.addEventListener(\'DOMContentLoaded\',function(){\n    var b=document.getElementById(\'themeToggle\');\n    if(b) b.textContent = document.documentElement.classList.contains(\'dark\')?\'\\\\u2600\':\'\\\\uD' +
        '83C\\\\uDF19\';\n  });\n})();\n</script>\n"""\n\nBTN = \'<button id="themeToggle" type="button" aria-label="切换明暗主题" title="切换明暗主题">\\U0001f319</button>\\n\'\n\ndef inject(path):\n    s = io.open(path, encoding=\'utf-8\').read()\n    if \'id="themeToggle"\' in s:\n        return False  # 已注入\n    # 1) 在 </style> 前插入暗色 CSS\n    if \'</style>\' in s:\n        s = s.replace(\'</style>\', DARK_CSS + \'\\n</style>\', 1)\n    else:\n        s = s.replace(\'</head>\', \'<style>\' + DARK_CSS + \'</style></head>\', 1)\n    # 2) 在 </head> 前插入主题应用脚本（同步，尽早执行）\n    s = s.replace(\'</head>\', THEME_SCRIPT + \'</head>\', 1)\n    # 3) 在 <body> 后插入按钮\n    s = s.replace(\'<body>\', \'<body>\\n\' + BTN, 1)\n    # 4) 绑定点击事件（追加到 body 末尾，用 DOMContentLoaded 内的逻辑）\n    s = s.replace(\'</body>\', "<script>document.addEventListener(\'DOMContentLoaded\',function(){var b=document.getElementById(\'themeToggle\');if(b)b.onclick=function(){window.__tulpaApplyTheme(!document.documentElement.classList.contains(\'dark\'));};});</script></body>", 1)\n    io.open(path, \'w\', encoding=\'' +
        "utf-8').write(s)\n    return True\n\nif __name__ == '__main__':\n    files = sorted(glob.glob(os.path.join(SRC, '*.html')))\n    n = 0\n    for f in files:\n        if inject(f):\n            n += 1\n    print('已注入明暗切换:', n, '/', len(files), '个文件')\n"),
    '05-push.py': ('# -*- coding: utf-8 -*-\n"""把 site/ 下的静态文件用 Git Data API 一次性推送到仓库 public/tulpa-offline/。\ntoken 读取顺序：命令行第 1 个参数 > 环境变量 GITHUB_TOKEN > 同目录 token.txt。"""\nimport os, sys, json, base64, glob, requests\n\nROOT = os.environ.get("TULPA_TOOL_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\nSITE_ID = os.environ.get("TULPA_SITE_ID", "tulpa-offline").strip() or "tulpa-offline"\nSITE = os.path.join(ROOT, "site", SITE_ID)\nOWNER = os.environ.get("GITHUB_OWNER", "onoomo")\nREPO = os.environ.get("GITHUB_REPO", "blog")\nBRANCH = os.environ.get("GITHUB_BRANCH", "main")\nREMOTE_DIR = os.environ.get("REMOTE_DIR", "public/tulpa-offline")\nSITE_NAME = os.environ.get("TULPA_SITE_NAME", "Tulpa之家")\nMSG = os.environ.get("COMMIT_MSG", "更新 " + SITE_NAME + " 离线存档")\nSITES_JSON = os.environ.get("TULPA_SITES_JSON", os.path.join(ROOT, "sites.json"))\n\n\ndef get_token():\n    if len(sys.argv) > 1 and sys.argv[1].strip():\n        return sys.argv[1].strip()\n    if os.environ.get("GITHUB_TOKEN"):\n        return os' +
        '.environ["GITHUB_TOKEN"].strip()\n    tf = os.path.join(ROOT, "token.txt")\n    if os.path.exists(tf):\n        return open(tf, encoding="utf-8").read().strip()\n    raise RuntimeError("未找到 GitHub token：请用命令行参数传入，或设置 GITHUB_TOKEN 环境变量，或在工具目录放 token.txt")\n\n\nT = get_token()\nAPI = "https://api.github.com"\ns = requests.Session()\ns.headers.update({"Authorization": "Bearer " + T,\n                  "Accept": "application/vnd.github+json",\n                  "X-GitHub-Api-Version": "2022-11-28"})\n\n\ndef req(method, path, **kw):\n    r = s.request(method, API + path, timeout=120, **kw)\n    if r.status_code >= 400:\n        raise RuntimeError(f"{method} {path} -> {r.status_code}: {r.text[:300]}")\n    return r.json()\n\n\nMARK_START = "      // === OFFLINE SITES START ==="\nMARK_END = "      // === OFFLINE SITES END ==="\n\n\ndef build_nav_block():\n    """根据 sites.json 生成导航条目（放在"关于"上方）。"""\n    sites = []\n    try:\n        cfg = json.load(open(SITES_JSON, encoding="utf-8"))\n        sites = list(cfg.get("sites", {' +
        '}).values())\n    except Exception:\n        pass\n    if not sites:\n        sites = [{"name": SITE_NAME, "nav_link": "/" + SITE_ID + "/index.html"}]\n    out = [MARK_START]\n    for s in sites:\n        name = str(s.get("name", "离线站")).replace("\'", "\\\\\'")\n        link = str(s.get("nav_link", "/%s/index.html" % SITE_ID))\n        # 静态离线站入口新窗口打开；站内 markdown 分区链接保持原窗口\n        target = ", target: \'_blank\'" if link.endswith(".html") else ""\n        out.append("      { text: \'%s\', link: \'%s\'%s }," % (name, link, target))\n    out.append(MARK_END)\n    return "\\n".join(out)\n\n\ndef sync_nav(current_sha):\n    """把导航块写入 config.mts 并提交；找不到标记则跳过（不破坏站点）。"""\n    cfg_path = ".vitepress/config.mts"\n    try:\n        f = req("GET", f"/repos/{OWNER}/{REPO}/contents/{cfg_path}?ref={BRANCH}")\n        content = base64.b64decode(f["content"]).decode("utf-8")\n    except Exception as e:\n        print("  [导航] 读取 config.mts 失败，跳过:", e, flush=True)\n        return False\n    if MARK_START not in content or MARK_END not in c' +
        'ontent:\n        print("  [导航] config.mts 未找到标记，跳过同步。", flush=True)\n        return False\n    i = content.index(MARK_START)\n    j = content.index(MARK_END, i) + len(MARK_END)\n    block = build_nav_block()\n    new_content = content[:i] + block + content[j:]\n    if new_content == content:\n        print("  [导航] 导航无变化，跳过。", flush=True)\n        return False\n    # 提交更新后的 config.mts\n    upd = req("PUT", f"/repos/{OWNER}/{REPO}/contents/{cfg_path}", json={\n        "message": "chore: 同步离线站点导航",\n        "content": base64.b64encode(new_content.encode("utf-8")).decode(),\n        "sha": f["sha"],\n        "branch": BRANCH,\n    })\n    print("  [导航] 已同步 %d 个站点入口到导航: %s" %\n          (len(build_nav_block().splitlines()) - 2, upd.get("commit", {}).get("sha", "")[:12]), flush=True)\n    return True\n\ndef main():\n    # 收集 site/ 下全部文件（HTML + assets + js），保持相对路径\n    files = []\n    for fp in glob.glob(os.path.join(SITE, "**", "*"), recursive=True):\n        if os.path.isfile(fp):\n            rel = os.path.relpath(' +
        'fp, SITE).replace("\\\\", "/")\n            files.append((fp, rel))\n    if not files:\n        raise RuntimeError("site/ 目录为空，请先生成离线站")\n    print(f"待推送 {len(files)} 个文件到 {OWNER}/{REPO}:{REMOTE_DIR}", flush=True)\n\n    base = req("GET", f"/repos/{OWNER}/{REPO}/git/ref/heads/{BRANCH}")["object"]["sha"]\n    tree_sha = req("GET", f"/repos/{OWNER}/{REPO}/git/commits/{base}")["tree"]["sha"]\n\n    entries = []\n    done = 0\n    for fp, rel in files:\n        data = open(fp, "rb").read()\n        blob = req("POST", f"/repos/{OWNER}/{REPO}/git/blobs",\n                   json={"content": base64.b64encode(data).decode(), "encoding": "base64"})\n        entries.append({"path": f"{REMOTE_DIR}/{rel}", "mode": "100644", "type": "blob", "sha": blob["sha"]})\n        done += 1\n        if done % 40 == 0:\n            print(f"  blob {done}/{len(files)}", flush=True)\n\n    nt = req("POST", f"/repos/{OWNER}/{REPO}/git/trees",\n             json={"base_tree": tree_sha, "tree": entries})\n    nc = req("POST", f"/repos/{OWN' +
        'ER}/{REPO}/git/commits",\n             json={"message": MSG, "tree": nt["sha"], "parents": [base]})\n    req("PATCH", f"/repos/{OWNER}/{REPO}/git/refs/heads/{BRANCH}", json={"sha": nc["sha"]})\n    print(f"推送完成: {nc[\'sha\'][:12]}", flush=True)\n    # 同步导航到 config.mts（current_sha 用提交后的最新 head）\n    try:\n        sync_nav(nc["sha"])\n    except Exception as e:\n        print("  [导航] 同步出错（不影响站点文件）:", e, flush=True)\n    print("GitHub Pages 会自动重新部署，约几分钟后生效。", flush=True)\n\n\nif __name__ == "__main__":\n    main()\n'),
}

DESC = {
    '00-fetch.py':         '① 从当前站点抓取文章 / 页面 / 分类 / 标签 → data/<站点>/',
    '00b-fetch-incremental.py': '① 增量抓取：只抓最新/指定文章，合并进 posts.json',
    '01-build-articles.py':'② 生成文章页 + 图片本地化 → site/<站点>/',
    '02-build-pages.py':   '③ 生成首页 / 分类页 / 搜索页 → site/<站点>/',
    '03-build-search.py':  '④ 生成全文检索索引 search-data.js → site/<站点>/',
    '04-inject-theme.py':  '⑤ 注入明暗切换 + 记忆 → site/<站点>/',
    '05-push.py':          '⑥ 推送 site/<站点>/ 到仓库 + 同步导航 → 线上生效',
}
FLOW = ['00-fetch.py','01-build-articles.py','02-build-pages.py',
        '03-build-search.py','04-inject-theme.py','05-push.py']
BUILD = FLOW[1:5]

HELP = (
"【第一次用 / 加一个新站点】\n"
"  1. 顶部「站点配置」里填：站点地址（如 https://example.com）、显示名称、\n"
"     站点标识（英文，如 myblog），模式选「通用」，然后点「保存站点」。\n"
"  2. 右侧「设置 Token」填 GitHub Personal Access Token（勾选 repo 权限）。\n"
"  3. 点「一键全流程」：抓取 → 生成 → 注入明暗 → 推送 + 同步导航。\n\n"
"【已有站点更新内容】\n"
"  站点下拉切到目标站点，点「一键全流程」即可；数据按站点分目录，互不覆盖。\n\n"
"【只想抓最新的 / 某一篇（增量）】\n"
"  点「增量抓取」→ 选方式：抓最新 N 篇 / 按 ID / 按关键词。\n"
"  抓到的文章合并进现有数据（不丢旧文章），再点「生成离线站」+「推送上线」。\n\n"
"【各步骤产出】\n"
"  抓取 → data/<站点>/ 里的 posts/pages/categories/tags.json\n"
"  生成 → site/<站点>/ 里的文章页 + 分类页 + 搜索页 + 检索索引\n"
"  推送 → 仓库 public/<站点>/ + 自动在导航「关于」上方加一个入口\n\n"
"【关于两种模式】\n"
"  · tulpa：保留置顶文章、H问T答、11 个固定分类、原站简介（用于 tulpa.cn）。\n"
"  · 通用：无置顶特辑，分类按目标站点实际分类自动生成。\n\n"
"【注意】\n"
"  · 只点「抓取数据」不会生成网页，需再点「生成离线站」。\n"
"  · 推送后 GitHub Pages 约几分钟自动重新部署。\n"
"  · token.txt 与 sites.json 只存在本目录，请勿外传。\n"
)


class QueueWriter(io.TextIOBase):
    """把子脚本的 print 输出转发到队列，供界面线程安全读取。"""
    def __init__(self, q):
        self.q = q
    def write(self, s):
        if s:
            self.q.put(str(s))
        return len(s)
    def flush(self):
        pass
    def isatty(self):
        return False


class IncrementalDialog(tk.Toplevel):
    """增量抓取的参数对话框：选模式 + 输入值。"""
    def __init__(self, parent):
        super().__init__(parent)
        self.title('增量抓取')
        self.configure(bg='white')
        self.resizable(False, False)
        self.result = None
        self.transient(parent)
        self.grab_set()

        tk.Label(self, text='只抓你想要的，不用每次全量重抓 96 篇',
                 font=('Microsoft YaHei UI', 12, 'bold'), bg='white', fg='#1e3a8a'
                 ).pack(anchor='w', padx=22, pady=(18, 4))
        tk.Label(self, text='抓到的文章会合并进现有数据，不会丢掉旧文章。',
                 font=('Microsoft YaHei UI', 9), bg='white', fg='#64748b'
                 ).pack(anchor='w', padx=22, pady=(0, 12))

        self.mode = tk.StringVar(value='latest')
        opts = [
            ('latest', '抓最新 N 篇', '输入数量，例如 5'),
            ('ids', '按文章 ID 抓', '输入 ID，多个用逗号隔开，例如 2165,2163'),
            ('search', '按关键词抓', '输入标题里的关键词，例如 新手指南'),
        ]
        for val, label, hint in opts:
            row = tk.Frame(self, bg='white')
            row.pack(fill='x', padx=22, pady=5)
            tk.Radiobutton(row, text=label, variable=self.mode, value=val,
                           command=self._on_mode, bg='white', fg='#334155',
                           activebackground='white', selectcolor='#dbeafe',
                           font=('Microsoft YaHei UI', 10, 'bold'), anchor='w'
                           ).pack(side='left')
            tk.Label(row, text=hint, font=('Microsoft YaHei UI', 8),
                     bg='white', fg='#94a3b8', anchor='w').pack(side='left', padx=(8, 0))

        self.entry = tk.Entry(self, font=('Microsoft YaHei UI', 11),
                              width=38, relief='groove')
        self.entry.pack(padx=22, pady=(8, 4), fill='x', ipady=5)
        self.entry.insert(0, '5')
        self.entry.focus_set()

        btnrow = tk.Frame(self, bg='white')
        btnrow.pack(fill='x', padx=22, pady=(8, 18))
        tk.Button(btnrow, text='取消', command=self.destroy, width=10,
                  bg='#e2e8f0', fg='#334155', relief='flat', cursor='hand2',
                  font=('Microsoft YaHei UI', 10)
                  ).pack(side='right', padx=6)
        tk.Button(btnrow, text='开始抓取', command=self._ok, width=12,
                  bg='#0d9488', fg='white', activebackground='#0d9488',
                  activeforeground='white', relief='flat', cursor='hand2',
                  font=('Microsoft YaHei UI', 10, 'bold')
                  ).pack(side='right')

    def _on_mode(self):
        self.entry.delete(0, 'end')
        self.entry.insert(0, {'latest': '5', 'ids': '', 'search': ''}[self.mode.get()])

    def _ok(self):
        val = self.entry.get().strip()
        if not val:
            messagebox.showerror('错误', '请输入内容。', parent=self)
            return
        self.result = (self.mode.get(), val)
        self.destroy()


class App:
    def __init__(self, root):
        self.root = root
        self.q = queue.Queue()
        self.busy = False
        self.stream = QueueWriter(self.q)
        self.btns = []
        self.cfg = load_sites()
        self._build_ui()
        self._poll()

    # ---------- 界面 ----------
    def _build_ui(self):
        r = self.root
        r.title('离线博客更新工具 · 多站点版')
        r.geometry('1080x800')
        r.minsize(680, 480)
        r.resizable(True, True)
        r.configure(bg='#f4f6fb')
        try:
            r.tk.call('tk', 'scaling', 1.25)
        except Exception:
            pass

        st = ttk.Style()
        try:
            st.configure('TCombobox', font=('Microsoft YaHei UI', 10),
                         fieldbackground='#f8fafc', foreground='#1e293b')
        except Exception:
            pass

        # ---------- 工作目录条 ----------
        bar = tk.Frame(r, bg='#e8edf7')
        bar.pack(fill='x')
        tk.Label(bar, text='  工作目录：' + BASE, font=('Consolas', 9),
                 bg='#e8edf7', fg='#475569', anchor='w').pack(fill='x', padx=8, pady=6)

        # ---------- 主体：操作 + 日志 ----------
        body = tk.Frame(r, bg='#f4f6fb')
        body.pack(fill='both', expand=True, padx=20, pady=14)

        # 左：操作面板（Canvas + 滚动条，窗口缩小时内容仍可滚动访问）
        left_outer = tk.Frame(body, bg='#ffffff', highlightbackground='#dbe3f0', highlightthickness=1)
        left_outer.pack(side='left', fill='y')
        canvas = tk.Canvas(left_outer, bg='#ffffff', bd=0, highlightthickness=0, width=280)
        vbar = ttk.Scrollbar(left_outer, orient='vertical', command=canvas.yview)
        canvas.configure(yscrollcommand=vbar.set)
        vbar.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)
        left = tk.Frame(canvas, bg='#ffffff')
        self._left_canvas = canvas
        self._left_win = canvas.create_window((0, 0), window=left, anchor='nw')
        left.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>', lambda e: canvas.itemconfig(self._left_win, width=e.width))
        def _wheel(e):
            canvas.yview_scroll(int(-1 * (e.delta / 120)), 'units')
        canvas.bind_all('<MouseWheel>', _wheel)

        lhead = tk.Frame(left, bg='#f8fafc')
        lhead.pack(fill='x')
        tk.Label(lhead, text='  操作面板', font=('Microsoft YaHei UI', 11, 'bold'),
                 bg='#f8fafc', fg='#334155').pack(anchor='w', pady=9)

        lpad = tk.Frame(left, bg='#ffffff')
        lpad.pack(fill='x', padx=12, pady=(6, 6))

        # 当前站点信息卡（一眼看清在操作哪个站，不用打开弹窗）
        info = tk.Frame(left, bg='#f1f5f9', highlightbackground='#dbe3f0', highlightthickness=1)
        info.pack(fill='x', padx=12, pady=(0, 8))
        self.info_name = tk.Label(info, text='', font=('Microsoft YaHei UI', 11, 'bold'),
                                  bg='#f1f5f9', fg='#1e293b', anchor='w')
        self.info_name.pack(anchor='w', padx=12, pady=(9, 2))
        self.info_url = tk.Label(info, text='', font=('Consolas', 8),
                                 bg='#f1f5f9', fg='#64748b', anchor='w')
        self.info_url.pack(anchor='w', padx=12)
        self.info_meta = tk.Label(info, text='', font=('Microsoft YaHei UI', 8),
                                  bg='#f1f5f9', fg='#94a3b8', anchor='w')
        self.info_meta.pack(anchor='w', padx=12, pady=(2, 9))

        # 站点配置按钮（点击弹窗，不再固定上方）
        site_btn = tk.Button(lpad, text='  站点配置', command=self._open_site_config,
                             bg='#334155', fg='white', activebackground='#1e293b', activeforeground='white',
                             bd=0, relief='flat', cursor='hand2', width=25,
                             font=('Microsoft YaHei UI', 11, 'bold'))
        site_btn.pack(fill='x', pady=(0, 10), ipady=9)
        self.btns.append(site_btn)
        tk.Label(lpad, text='新建/切换站点、填地址、设置置顶',
                 font=('Microsoft YaHei UI', 8), bg='white', fg='#94a3b8').pack(anchor='w', pady=(0, 12))

        hero = tk.Button(lpad, text='  一键全流程（推荐）',
                         command=lambda: self._run(FLOW),
                         bg='#4f46e5', fg='white', activebackground='#4338ca', activeforeground='white',
                         bd=0, relief='flat', cursor='hand2', width=25,
                         font=('Microsoft YaHei UI', 12, 'bold'))
        hero.pack(fill='x', pady=(0, 4), ipady=9)
        self.btns.append(hero)
        tk.Label(lpad, text='抓取 → 生成 → 注入明暗 → 推送上线',
                 font=('Microsoft YaHei UI', 8), bg='white', fg='#94a3b8').pack(anchor='w', pady=(0, 12))

        small = [
            ('抓取数据', lambda: self._run(['00-fetch.py']), '#2563eb'),
            ('增量抓取', self._incremental, '#0d9488'),
            ('生成离线站', lambda: self._run(BUILD), '#2563eb'),
            ('推送上线', lambda: self._run(['05-push.py']), '#7c3aed'),
            ('打开目录', self._open_site, '#0891b2'),
            ('设置Token', self._set_token, '#dc2626'),
            ('使用说明', self._show_help, '#475569'),
        ]
        grid = tk.Frame(lpad, bg='white')
        grid.pack(fill='x')
        for i, (text, cmd, color) in enumerate(small):
            b = tk.Button(grid, text=text, command=cmd, bg=color, fg='white',
                          activebackground=color, activeforeground='white', bd=0,
                          relief='flat', cursor='hand2', width=11,
                          font=('Microsoft YaHei UI', 10, 'bold'))
            # 最后一个按钮跨两列，避免单独落单
            span = 2 if i == len(small) - 1 and i % 2 == 0 else 1
            b.grid(row=i // 2, column=i % 2, columnspan=span, padx=3, pady=4, sticky='ew', ipady=5)
            self.btns.append(b)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        # 快速上手说明（常驻）
        tip = tk.Frame(left, bg='#f8fafc', highlightbackground='#e2e8f0', highlightthickness=1)
        tip.pack(fill='x', padx=12, pady=(0, 12))
        tk.Label(tip, text='  快速上手', font=('Microsoft YaHei UI', 10, 'bold'),
                 bg='#f8fafc', fg='#4338ca').pack(anchor='w', pady=(7, 3))
        steps = [
            ('1  点「站点配置」填地址并保存', '#475569'),
            ('2  推送前先点一次「设置 Token」', '#475569'),
            ('3  点「一键全流程」，等日志跑完', '#475569'),
            ('4  新站点自动进导航（关于上方）', '#059669'),
        ]
        for txt, col in steps:
            tk.Label(tip, text=txt, font=('Microsoft YaHei UI', 9), bg='#f8fafc',
                     fg=col, anchor='w', justify='left').pack(anchor='w', padx=12, pady=1)
        tk.Label(tip, text='  ', bg='#f8fafc').pack(pady=(0, 5))

        # 右：日志终端（Mac 风格）
        right = tk.Frame(body, bg='#ffffff', highlightbackground='#dbe3f0', highlightthickness=1)
        right.pack(side='left', fill='both', expand=True, padx=(14, 0))
        lbar = tk.Frame(right, bg='#0d1117')
        lbar.pack(fill='x')
        for c in ('#ff5f56', '#ffbd2e', '#27c93f'):
            tk.Label(lbar, text='●', fg=c, bg='#0d1117', font=('Consolas', 11)).pack(side='left', padx=(8, 0), pady=5)
        tk.Label(lbar, text='  运行日志', fg='#8b949e', bg='#0d1117',
                 font=('Microsoft YaHei UI', 9)).pack(side='left', padx=8)
        lbox = tk.Frame(right, bg='#0d1117')
        lbox.pack(fill='both', expand=True)
        self.log = tk.Text(lbox, bg='#0d1117', fg='#c9d1d9',
                           font=('Consolas', 10), wrap='word', bd=0, padx=10, pady=8,
                           insertbackground='#c9d1d9')
        sc = tk.Scrollbar(lbox, command=self.log.yview)
        self.log.configure(yscrollcommand=sc.set)
        sc.pack(side='right', fill='y')
        self.log.pack(side='left', fill='both', expand=True)
        self.log.configure(state='disabled')
        self._log('工具已就绪。首次使用请先点「站点配置」填地址、「设置 Token」，再点「一键全流程」。\n')

        # 底部状态栏
        bottom = tk.Frame(r, bg='#1e293b', height=42)
        bottom.pack(fill='x', side='bottom')
        bottom.pack_propagate(False)
        self.status = tk.Label(bottom, text='  状态：就绪', font=('Microsoft YaHei UI', 9),
                               bg='#1e293b', fg='#a5b4fc', anchor='w')
        self.status.pack(side='left', padx=20)
        tk.Label(bottom, text='通用离线博客工具 · 多站点版', font=('Microsoft YaHei UI', 8),
                 bg='#1e293b', fg='#64748b').pack(side='left')
        self.pbar = ttk.Progressbar(bottom, mode='indeterminate', length=130)
        self.pbar.pack(side='right', padx=18, pady=10)

        # 先建好隐藏的站点配置弹窗（控件常驻），再刷新
        self._build_site_dialog()
        self._refresh_sites()
        self._set_status('就绪')

    # ---------- 站点配置弹窗 ----------
    def _build_site_dialog(self):
        win = tk.Toplevel(self.root)
        win.title('站点配置')
        win.withdraw()
        win.resizable(False, False)
        win.configure(bg='#ffffff')
        win.protocol('WM_DELETE_WINDOW', win.withdraw)
        self._cfg_win = win

        hd = tk.Frame(win, bg='#eef2ff')
        hd.pack(fill='x')
        tk.Label(hd, text='  站点配置', font=('Microsoft YaHei UI', 12, 'bold'),
                 bg='#eef2ff', fg='#4338ca').pack(side='left', pady=9)
        tk.Label(hd, text='填任意 WordPress 站点；多站点互不覆盖    ',
                 font=('Microsoft YaHei UI', 9), bg='#eef2ff', fg='#94a3b8').pack(side='right', pady=9)

        sf = tk.Frame(win, bg='#ffffff')
        sf.pack(fill='x', padx=16, pady=12)

        def mbtn(parent, text, cmd, bg):
            return tk.Button(parent, text=text, command=cmd, width=9, bg=bg, fg='white',
                             activebackground=bg, activeforeground='white', bd=0, relief='flat',
                             cursor='hand2', font=('Microsoft YaHei UI', 9, 'bold'))
        def field(parent, mono=False, w=10):
            return tk.Entry(parent, width=w, font=('Consolas', 10) if mono else ('Microsoft YaHei UI', 10),
                            relief='flat', bg='#f8fafc', highlightthickness=1,
                            highlightbackground='#cbd5e1', highlightcolor='#6366f1')

        row1 = tk.Frame(sf, bg='white'); row1.pack(fill='x', pady=4)
        tk.Label(row1, text='当前站点：', width=10, anchor='w', bg='white',
                 font=('Microsoft YaHei UI', 10), fg='#334155').pack(side='left')
        self.site_var = tk.StringVar()
        self.site_combo = ttk.Combobox(row1, textvariable=self.site_var, state='readonly', width=24,
                                       font=('Microsoft YaHei UI', 10))
        self.site_combo.pack(side='left', padx=(0, 10))
        self.site_combo.bind('<<ComboboxSelected>>', self._on_site_change)
        mbtn(row1, '＋ 新建', self._new_site, '#059669').pack(side='left', padx=3)
        mbtn(row1, '－ 删除', self._delete_site, '#dc2626').pack(side='left', padx=3)
        mbtn(row1, '✓ 保存', self._save_site, '#4f46e5').pack(side='left', padx=3)

        row2 = tk.Frame(sf, bg='white'); row2.pack(fill='x', pady=4)
        tk.Label(row2, text='站点标识：', width=10, anchor='w', bg='white',
                 font=('Microsoft YaHei UI', 10), fg='#334155').pack(side='left')
        self.e_id = field(row2, mono=True, w=18)
        self.e_id.pack(side='left', padx=(0, 14), ipady=4)
        tk.Label(row2, text='显示名称：', width=10, anchor='w', bg='white',
                 font=('Microsoft YaHei UI', 10), fg='#334155').pack(side='left')
        self.e_name = field(row2, w=22)
        self.e_name.pack(side='left', padx=(0, 14), ipady=4)
        tk.Label(row2, text='模式：', bg='white', font=('Microsoft YaHei UI', 10), fg='#334155').pack(side='left')
        self.e_mode = ttk.Combobox(row2, values=['generic', 'tulpa'], state='readonly', width=9,
                                   font=('Microsoft YaHei UI', 10))
        self.e_mode.pack(side='left')

        row3 = tk.Frame(sf, bg='white'); row3.pack(fill='x', pady=4)
        tk.Label(row3, text='站点地址：', width=10, anchor='w', bg='white',
                 font=('Microsoft YaHei UI', 10), fg='#334155').pack(side='left')
        self.e_url = field(row3, mono=True, w=48)
        self.e_url.pack(side='left', padx=(0, 10), ipady=4)
        tk.Label(row3, text='例：https://example.com', bg='white', fg='#94a3b8',
                 font=('Microsoft YaHei UI', 9)).pack(side='left')

        row4 = tk.Frame(sf, bg='white'); row4.pack(fill='x', pady=4)
        tk.Label(row4, text='置顶文章ID：', width=10, anchor='w', bg='white',
                 font=('Microsoft YaHei UI', 10), fg='#334155').pack(side='left')
        self.e_pin = field(row4, mono=True, w=10)
        self.e_pin.pack(side='left', padx=(0, 14), ipady=4)
        tk.Label(row4, text='置顶标题：', bg='white', font=('Microsoft YaHei UI', 10), fg='#334155').pack(side='left')
        self.e_pintitle = field(row4, w=26)
        self.e_pintitle.pack(side='left', padx=(0, 10), ipady=4)
        tk.Label(row4, text='（通用模式填 0 不置顶）', bg='white', fg='#94a3b8',
                 font=('Microsoft YaHei UI', 9)).pack(side='left')

        bf = tk.Frame(win, bg='white')
        bf.pack(fill='x', pady=(0, 12))
        tk.Button(bf, text='关闭', command=win.withdraw, width=10, bg='#64748b', fg='white',
                  activebackground='#475569', activeforeground='white', bd=0, relief='flat',
                  cursor='hand2', font=('Microsoft YaHei UI', 9, 'bold')).pack(side='right', padx=16)

    def _open_site_config(self):
        self._sync_inputs()
        w = self._cfg_win
        w.update_idletasks()
        # 相对主窗口居中
        x = self.root.winfo_x() + (self.root.winfo_width() - w.winfo_width()) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - w.winfo_height()) // 2
        w.geometry('+%d+%d' % (max(0, x), max(0, y)))
        w.deiconify()
        w.lift()
        w.focus_force()

    # ---------- 日志 ----------
    def _log(self, s):
        self.log.configure(state='normal')
        self.log.insert('end', s)
        self.log.see('end')
        self.log.configure(state='disabled')

    def _poll(self):
        try:
            while True:
                s = self.q.get_nowait()
                self._log(s)
        except queue.Empty:
            pass
        self.root.after(80, self._poll)

    def _set_status(self, s):
        sid = self.cfg.get('current', '')
        self.status.configure(text='  状态：%s  ·  %s' % (s, sid))

    # ---------- 执行 ----------
    def _run(self, names):
        if self.busy:
            messagebox.showinfo('提示', '正在执行任务，请等跑完再点。', parent=self.root)
            return
        self._sync_inputs()  # 把输入框内容写回当前站点配置
        apply_site_env(self.cfg)
        self.busy = True
        self._set_status('执行中…')
        for b in self.btns:
            b.configure(state='disabled')
        self.pbar.start(12)
        threading.Thread(target=self._worker, args=(names,), daemon=True).start()

    def _worker(self, names):
        old_out, old_err, old_argv = sys.stdout, sys.stderr, sys.argv
        sys.stdout = sys.stderr = self.stream
        ok = True
        try:
            total = len(names)
            for i, name in enumerate(names, 1):
                self.q.put('\n' + '=' * 58 + '\n')
                self.q.put('[%d/%d] %s\n' % (i, total, DESC[name]))
                self.q.put('=' * 58 + '\n')
                sys.argv = [name]
                code = SCRIPTS[name]
                g = {'__name__': '__main__', '__file__': os.path.join(BASE, name),
                     '__package__': None}
                exec(compile(code, name, 'exec'), g)
                self.q.put('\n[完成] ' + name + '\n')
        except Exception as e:
            ok = False
            self.q.put('\n[错误] ' + repr(e) + '\n' + traceback.format_exc() + '\n')
        finally:
            sys.stdout, sys.stderr, sys.argv = old_out, old_err, old_argv
            self.root.after(0, self._done, ok)

    def _done(self, ok):
        self.busy = False
        self.pbar.stop()
        for b in self.btns:
            b.configure(state='normal')
        if ok:
            self._set_status('完成')
            messagebox.showinfo('完成', '任务已完成！\n详细过程见运行日志。', parent=self.root)
        else:
            self._set_status('发生错误')
            messagebox.showerror('错误', '执行出错，请查看运行日志中的红色报错。', parent=self.root)

    # ---------- 工具 ----------
    def _open_site(self):
        try:
            d = os.path.join(BASE, 'site', self.cfg['current'])
            if sys.platform == 'win32':
                os.startfile(d)
            else:
                os.system('xdg-open "%s"' % d)
        except Exception as e:
            messagebox.showerror('错误', str(e), parent=self.root)

    def _set_token(self):
        t = simpledialog.askstring('设置 GitHub Token',
                                   '请输入 GitHub Personal Access Token\n（需勾选 repo 权限）：',
                                   show='*', parent=self.root)
        if not t:
            return
        with io.open(os.path.join(BASE, 'token.txt'), 'w', encoding='utf-8') as f:
            f.write(t.strip())
        self._log('\n[提示] Token 已保存到 token.txt\n')
        messagebox.showinfo('完成', 'Token 已保存到本目录的 token.txt。', parent=self.root)

    def _incremental(self):
        dlg = IncrementalDialog(self.root)
        self.root.wait_window(dlg)
        if not dlg.result:
            return
        mode, val = dlg.result
        # 设置环境变量，子脚本 exec 时读取
        os.environ['TULPA_FETCH_MODE'] = mode
        if mode == 'latest':
            os.environ['TULPA_FETCH_N'] = val
        elif mode == 'ids':
            os.environ['TULPA_FETCH_IDS'] = val
        elif mode == 'search':
            os.environ['TULPA_FETCH_KEYWORD'] = val
        self._run(['00b-fetch-incremental.py'])

    # ---------- 站点管理 ----------
    def _refresh_info(self):
        """刷新主界面顶部的当前站点信息卡。"""
        sid = self.cfg.get('current', '')
        s = self.cfg['sites'].get(sid, {})
        self.info_name.configure(text='  ' + s.get('name', sid))
        url = s.get('url', '') or '未设置地址'
        self.info_url.configure(text='  ' + url)
        mode = 'tulpa 专用' if s.get('mode') == 'tulpa' else '通用站点'
        pin = s.get('pinned_id', '0')
        pin_txt = ('   ·  置顶 ID %s' % pin) if pin and str(pin) != '0' else ''
        self.info_meta.configure(text='  标识 %s   ·  %s%s' % (sid, mode, pin_txt))

    def _refresh_sites(self):
        ids = list(self.cfg['sites'].keys())
        self.site_combo['values'] = ids
        if self.cfg['current'] in ids:
            self.site_var.set(self.cfg['current'])
        self._fill_inputs()
        self._refresh_info()

    def _fill_inputs(self):
        sid = self.cfg['current']
        s = self.cfg['sites'].get(sid, {})
        self.e_id.delete(0, 'end');      self.e_id.insert(0, sid)
        self.e_name.delete(0, 'end');    self.e_name.insert(0, s.get('name', ''))
        self.e_url.delete(0, 'end');     self.e_url.insert(0, s.get('url', ''))
        self.e_mode.set(s.get('mode', 'generic'))
        self.e_pin.delete(0, 'end');     self.e_pin.insert(0, str(s.get('pinned_id', '0')))
        self.e_pintitle.delete(0, 'end');self.e_pintitle.insert(0, s.get('pinned_title', ''))

    def _sync_inputs(self):
        sid = self.cfg['current']
        if sid not in self.cfg['sites']:
            return
        s = self.cfg['sites'][sid]
        s['name'] = self.e_name.get().strip() or sid
        s['url'] = self.e_url.get().strip().rstrip('/')
        s['mode'] = self.e_mode.get() or 'generic'
        s['pinned_id'] = self.e_pin.get().strip() or '0'
        s['pinned_title'] = self.e_pintitle.get().strip()
        s.setdefault('remote_dir', 'public/' + sid)
        s.setdefault('nav_link', '/' + sid + '/index.html')
        save_sites(self.cfg)

    def _on_site_change(self, event=None):
        self._sync_inputs()
        self.cfg['current'] = self.site_var.get()
        save_sites(self.cfg)
        apply_site_env(self.cfg)
        self._fill_inputs()
        self._refresh_info()
        self._log('\n[站点] 已切换到：%s（%s）\n' % (self.cfg['current'],
                  self.cfg['sites'][self.cfg['current']].get('name', '')))

    def _save_site(self):
        old = self.cfg['current']
        new_id = self.e_id.get().strip()
        if not new_id:
            messagebox.showerror('错误', '站点标识不能为空。', parent=self.root); return
        if new_id != old:
            if new_id in self.cfg['sites']:
                messagebox.showerror('错误', '该站点标识已存在。', parent=self.root); return
            self.cfg['sites'][new_id] = self.cfg['sites'].pop(old)
            self.cfg['current'] = new_id
        self._sync_inputs()
        self.cfg['sites'][new_id]['remote_dir'] = 'public/' + new_id
        if self.cfg['sites'][new_id].get('mode') == 'generic':
            self.cfg['sites'][new_id]['nav_link'] = '/' + new_id + '/index.html'
        save_sites(self.cfg)
        apply_site_env(self.cfg)
        self._refresh_sites()
        messagebox.showinfo('完成', '站点已保存：%s\n产物目录 site/%s/，推送目录 public/%s/' % (new_id, new_id, new_id),
                            parent=self.root)

    def _new_site(self):
        dlg = simpledialog.askstring('新建站点', '输入站点标识（英文，如 myblog）：', parent=self.root)
        if not dlg:
            return
        sid = dlg.strip()
        if not sid:
            return
        if sid in self.cfg['sites']:
            messagebox.showerror('错误', '该站点标识已存在，请换一个。', parent=self.root); return
        self.cfg['sites'][sid] = {
            'name': sid, 'url': 'https://example.com', 'mode': 'generic',
            'remote_dir': 'public/' + sid, 'pinned_id': '0', 'pinned_title': '',
            'nav_link': '/' + sid + '/index.html',
        }
        self.cfg['current'] = sid
        save_sites(self.cfg); apply_site_env(self.cfg)
        self._refresh_sites()
        messagebox.showinfo('完成', '已新建站点 %s。\n请填好站点地址与名称，再点「保存站点」。' % sid,
                            parent=self.root)

    def _delete_site(self):
        sid = self.cfg['current']
        if len(self.cfg['sites']) <= 1:
            messagebox.showerror('错误', '至少要保留一个站点。', parent=self.root); return
        if not messagebox.askyesno('确认', '确定删除站点「%s」的配置吗？（本地生成的文件不会删除）' % sid,
                                   parent=self.root):
            return
        del self.cfg['sites'][sid]
        self.cfg['current'] = list(self.cfg['sites'].keys())[0]
        save_sites(self.cfg); apply_site_env(self.cfg)
        self._refresh_sites()

    def _show_help(self):
        messagebox.showinfo('使用说明', HELP, parent=self.root)


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == '__main__':
    main()
