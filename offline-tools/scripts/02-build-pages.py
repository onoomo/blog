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
"""按 tulpa.cn 原站手机版首页版式生成离线博客 index.html。"""
import json, html, os, re
from bs4 import BeautifulSoup

BASE = DATA
OUT = os.path.join(SITE, "index.html")

posts = json.load(open(os.path.join(BASE, "posts.json"), encoding="utf-8"))
cats = json.load(open(os.path.join(BASE, "categories.json"), encoding="utf-8"))
cat_map = {c["id"]: c["name"] for c in cats}


def clean(s):
    return html.unescape(BeautifulSoup(s, "html.parser").get_text(" ", strip=True))


def date_cn(iso):
    y, m, d = iso[:10].split("-")
    return "%s-%d-%d" % (y, int(m), int(d))


def title_of(p):
    t = clean(p["title"]["rendered"])
    return re.sub(r"\s*[–-]\s*" + re.escape(SITE_NAME) + r"\s*$", "", t).strip()


for p in posts:
    p["_title"] = title_of(p)
    p["_file"] = "post-%d.html" % p["id"]
    p["_cats"] = [cat_map.get(c, "") for c in p.get("categories", [])]
    p["_date"] = date_cn(p["date"])

posts_sorted = sorted(posts, key=lambda p: p["date"], reverse=True)
pinned = [p for p in posts_sorted if PINNED_ID and p["id"] == PINNED_ID]
hqta = [p for p in posts_sorted if SITE_MODE == "tulpa" and "H问T答" in p["_title"] and p["id"] != PINNED_ID]
main_list = [p for p in posts_sorted if p not in pinned and p not in hqta]


def row(p, pinned_style=False):
    cls = "post-row pinned" if pinned_style else "post-row"
    title = html.escape(p["_title"])
    if pinned_style:
        title = PINNED_TITLE if PINNED_TITLE else title
    cats_text = " ".join(p["_cats"])
    return ('<div class="%s" data-search="%s"><a href="%s">%s</a>'
            '<span class="date">（%s）</span></div>'
            % (cls, html.escape((p["_title"] + " " + p["_date"] + " " + cats_text).lower()),
               p["_file"], title, p["_date"]))


cat_order = ["Tulpa 教程", "入门 / 普及类", "其他教程", "叙述 / 对话类", "描绘 / 投影类",
             "附体 / 交换类", "Tulpa 花名册", "不知道看哪个就请点这里", "归档", "杂谈", "论文文献"]
CAT_FILE = {"Tulpa 教程": "guide.html", "入门 / 普及类": "cat-intro.html", "其他教程": "cat-others.html",
            "叙述 / 对话类": "cat-narration.html", "描绘 / 投影类": "cat-visualization.html",
            "附体 / 交换类": "cat-possession.html", "Tulpa 花名册": "cat-tupper.html",
            "不知道看哪个就请点这里": "cat-web-guide.html", "归档": "cat-archived.html",
            "杂谈": "cat-zatan.html", "论文文献": "cat-thesis.html"}
cat_count = {c["name"]: c.get("count", 0) for c in cats}
if SITE_MODE != "tulpa":
    cat_order = [c["name"] for c in cats]
    CAT_FILE = {c["name"]: "cat-%d.html" % c["id"] for c in cats}
cat_items = "".join('<li><a href="%s">%s</a> <span class="cnt">(%d)</span></li>'
                    % (CAT_FILE[c], html.escape(c), cat_count.get(c, 0)) for c in cat_order if c in cat_count)

# 站点独立页面入口
pages = json.load(open(os.path.join(BASE, "pages.json"), encoding="utf-8"))
page_items = "".join('<li><a href="page-%d.html">%s</a></li>'
                     % (pg["id"], html.escape(clean(pg["title"]["rendered"]))) for pg in pages)

CSS = """
*{box-sizing:border-box}
body{margin:0;background:#f2f3f5;color:#333;font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",Arial,sans-serif;font-size:16px;line-height:1.75}
a{color:#1d87c4;text-decoration:none}
a:hover{text-decoration:underline}
header{background:#fff;border-bottom:1px solid #e5e5e5;height:62px;display:flex;align-items:center;justify-content:space-between;padding:0 22px;position:sticky;top:0;z-index:10}
.brand{font-size:26px;font-weight:600;color:#1b6fc4;letter-spacing:.5px}
.icons{display:flex;gap:10px}
.icon{width:42px;height:42px;background:#f3f3f3;border:0;border-radius:2px;display:flex;align-items:center;justify-content:center;font-size:22px;color:#444;cursor:pointer}
.icon:hover{background:#e9e9e9}
#nav{display:none;position:absolute;right:22px;top:60px;max-height:70vh;overflow-y:auto;background:#fff;border:1px solid #ddd;box-shadow:0 4px 14px rgba(0,0,0,.12);padding:8px 0;min-width:170px}
#nav a{display:block;padding:8px 18px;font-size:15px;color:#333}
#nav a:hover{background:#f5f8fb;text-decoration:none}
.wrap{max-width:780px;margin:18px auto 40px;padding:0 12px}
.card{background:#fff;border:1px solid #e3e3e3;border-radius:2px}
.pad{padding:22px 28px}
h2{font-size:25px;font-weight:500;color:#333;margin:0 0 18px}
h3{font-size:20px;font-weight:500;color:#444;margin:26px 0 10px}
p{margin:12px 0}
.meta{display:flex;align-items:center;gap:22px;color:#909090;font-size:14px;padding:12px 0;border-top:1px solid #eee;border-bottom:1px solid #eee;margin-bottom:18px}
.sep{height:5px;background:#d9d9d9;margin:0;border:0}
.date{color:#555;font-size:15px;margin-left:2px}
.post-row{margin:7px 0;line-height:1.85}
.post-row.pinned{margin:14px 0 18px}
.post-row.pinned a{font-size:22px;font-weight:700;color:#1779b8}
.post-row a{font-size:16px}
.widget{background:#fff;border:1px solid #e3e3e3;margin:16px 12px}
.widget h2{font-size:18px;margin:0;padding:12px 18px;background:#fafafa;border-bottom:1px solid #eee}
.widget ul{list-style:none;margin:0;padding:0}
.widget li{border-bottom:1px solid #eee;padding:9px 18px;font-size:15px}
.widget li:last-child{border-bottom:0}
.cnt{color:#999;font-size:14px}
.search{display:flex;gap:8px;padding:14px 16px}
.search input{flex:1;padding:9px 12px;border:1px solid #ccc;font-size:15px;outline:none}
.search button{background:#1e88c8;color:#fff;border:0;padding:0 20px;font-size:15px;cursor:pointer}
.hint{color:#888;font-size:13px;padding:0 16px 14px}
.topsearch{display:none;background:#f6f6f6;border-bottom:1px solid #e5e5e5;padding:9px 16px}
.topsearch form{display:flex;gap:8px;max-width:780px;margin:0 auto;align-items:center}
.topsearch .tsico{font-size:18px;color:#888}
.topsearch input{flex:1;min-width:0;padding:8px 10px;border:1px solid #ddd;background:#fff;font-size:15px;outline:none}
.topsearch button{background:#1e88c8;color:#fff;border:0;padding:8px 18px;font-size:15px;cursor:pointer}
.ts-count{color:#888;font-size:13px;margin:0 0 12px}
.small{font-size:15px}
.red{color:#c62828}
.blue{color:#1d87c4}
@media(max-width:600px){.pad{padding:18px 18px}h2{font-size:22px}.brand{font-size:22px}.post-row a{font-size:15px}.post-row.pinned a{font-size:19px}}
"""

page = """<!DOCTYPE html><html lang="zh-Hans"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>TULPA之家 · 离线存档</title><style>{css}</style></head><body>
<header><div class="brand">Tulpa之家(离线存档)</div><div class="icons"><button class="icon" id="menu" aria-label="目录">☰</button><button class="icon" id="searchIcon" aria-label="搜索">🔍</button></div>
<nav id="nav"><a href="guide.html">教程</a><a href="deploy-help.html">恢复网站说明</a><a href="#cats">分类</a></nav></header>
<div id="topsearch" class="topsearch"><form id="topform"><span class="tsico">🔍</span><input id="tsq" type="search" placeholder="搜索文章…" autocomplete="off"><button type="submit">搜索</button></form></div>
<script>
document.getElementById('menu').onclick=(e)=>{{e.stopPropagation();const n=document.getElementById('nav');n.style.display=(n.style.display==='block'?'none':'block');document.getElementById('topsearch').style.display='none';}};
document.getElementById('searchIcon').onclick=(e)=>{{e.stopPropagation();const t=document.getElementById('topsearch');const open=t.style.display==='block';t.style.display=open?'none':'block';document.getElementById('nav').style.display='none';if(!open)document.getElementById('tsq').focus();}};
document.getElementById('topform').onsubmit=(e)=>{{e.preventDefault();const v=document.getElementById('tsq').value.trim();if(v)location.href='search.html?q='+encodeURIComponent(v);}};
document.addEventListener('click',(e)=>{{if(!e.target.closest('header')&&!e.target.closest('#topsearch')){{document.getElementById('nav').style.display='none';document.getElementById('topsearch').style.display='none';}}}});
</script>
<div class="wrap">
<div class="card pad" id="intro">
<h2>本站简介</h2>
<div class="meta"><span>📅</span><span>👤</span></div>
<p>🐧 <a href="https://tulpa.cn/groups-list/" target="_blank" rel="noopener">中文社区QQ群列表（请点击图标进入）</a></p>
<h3>友情网站</h3>
<p><a href="https://www.pluralitycn.com" target="_blank" rel="noopener">（推荐站点）泛多意识体社群网站</a> <span class="red">（2024-4-10）</span><br>
<a href="https://wiki.pluralitycn.com/%E9%A6%96%E9%A1%B5" target="_blank" rel="noopener">（更多术语补充）多意识体中文百科</a><br>
<a href="https://tulpa.cn/泛多意识体社群网站列表/" target="_blank" rel="noopener">泛多意识体社群其他网站</a></p>
<h3>Tulpa简介</h3>
<p>Tulpa（读音：偷帕）是一种新兴的心理学现象，在表现上类似于幻想伙伴。幻想伙伴本身在国内除B站、知乎等平台的相关文化作品主题下有少量讨论之外，并没有引起多少重视；但在国外，它却十分常见：例如在美国，7岁的儿童中有65%拥有幻想伙伴，12岁人群里有9%依然拥有幻想伙伴。</p>
<p>Tulpa练习者认为，通过足够的练习与暗示，可以在大脑中产生另一个思维。目前国内缺少一个系统的、科学的网站来介绍这种现象，希望本站能够填补这方面的空白。换言之，本站致力于从科学的角度看待和研究Tulpa及其他多意识体现象。如果你对超自然异闻/灵异事件/神秘主义/玄学现象/藏传佛教感兴趣，那么我们觉得你来错了地方——同一名词是可以有不同义项的。</p>
</div>
<hr class="sep">
<div class="card pad" id="notice">
<h2>注意</h2>
<p>郑重声明：本站所有译文及原创文章，未经作者同意默认禁止转载；<a href="https://tulpa.cn/2022/10/25/" target="_blank" rel="noopener">本站属非盈利性质，从未涉及任何金钱交易/赞助（如有人以“出售定制人设/Tulpa设定/二次元形象”或提供教程等名义向您索要财物，请务必注意防骗、谨防假冒），也反对任何营销、引流行为</a>（例如，将OC和Tulpa混为一谈，或将现代Tulpamancy与都市怪谈/藏教传说扯上联系）；<span class="red">本站从未鼓励未成年人接触Tulpa。</span></p>
<p>特别提醒：tulpa和精神医学中的DID/OSDD/解离障碍等概念并非同一概念（以及大众泛称的“人格分裂”“多重人格”等），我们无意混淆tulpa和上述的医学概念，更坚决反对强行将上述几者相提并论甚至利用tulpa这一概念满足一己私欲，以至伤害真正患者的行为（详情见上方“郑重声明”的蓝色超链接）。与此同时，tulpa也不应当被看作心理/精神疾病去看待，tulpamancy作为在国内外有长期实践的一项心理学技法，选择是否应用以创造tulpa纯属个人选择。</p>
<p>如果您因时间紧迫不能阅读文章，也可以观看社区爱好者们制作的科普视频，例如：</p>
<p><a href="https://www.bilibili.com/video/BV1re4y177Qo/" target="_blank" rel="noopener">精神分裂，多重人格……tulpa究竟是什么？</a><br>
<a href="https://www.bilibili.com/video/BV15G411L7ia" target="_blank" rel="noopener">30秒，带你初步了解tulpa</a><br>
<a href="https://www.bilibili.com/video/BV1BG4y1875w" target="_blank" rel="noopener">【科普向】Tulpa是什么</a><br>
<a href="#latest">文字版科普</a></p>
</div>
<hr class="sep">
<div class="card pad" id="latest">
<h2>推荐/最新文章</h2>
{pinned}
{main}
</div>
<hr class="sep">
<div class="card pad" id="hqta">
<h2>【H问T答特辑】</h2>
{hqta}
</div>
<hr class="sep">
<div class="card pad" id="about">
<h2>投稿须知</h2>
<p>联系我们：<a href="mailto:goodman3translate@gmail.com">goodman3translate@gmail.com</a></p>
<p>简体中文页面：<a href="#latest">点击进入</a></p>
<p>繁体中文页面：<a href="#latest">點擊進入</a></p>
</div>
<div class="widget" id="cats">
<h2>分类</h2><ul>{cat_items}</ul>
<div class="search"><input id="q" type="search" placeholder="搜索…"><button id="go">搜索</button></div>
<div id="resultBar" style="display:none;background:#e8f4ff;border:1px solid #b8dcff;border-radius:4px;padding:10px 12px;margin:8px 0;font-size:14px;color:#1a5a9e"></div>
<div class="hint" id="hint">共 {total} 篇文章，全部可离线阅读。</div>
</div>
<div class="widget" id="sitepages">
<h2>站点页面</h2><ul>{page_items}</ul>
</div>
</div>
<script>
const q = document.getElementById('q');
const rows = Array.from(document.querySelectorAll('.post-row'));
function filter(scroll) {{
  const words = q.value.trim().toLowerCase().split(/\\s+/).filter(Boolean);
  let n = 0;
  const hits = [];
  rows.forEach(r => {{
    const ok = words.every(w => r.dataset.search.includes(w));
    r.style.display = ok ? '' : 'none';
    if(ok) {{ n++; hits.push(r); }}
  }});
  const hint = '找到 ' + n + ' 篇文章（共 ' + rows.length + ' 篇）';
  document.getElementById('hint').textContent = hint;
  const bar = document.getElementById('resultBar');
  if (words.length) {{
    bar.style.display = 'block';
    bar.innerHTML = '';
    const head = document.createElement('div');
    head.style.cssText = 'font-weight:bold;margin-bottom:6px';
    head.textContent = hint + ' · 关键词：' + q.value.trim() + '  ';
    const clr = document.createElement('a');
    clr.href = '#'; clr.textContent = '清除';
    clr.style.cssText = 'color:#1a5a9e;margin-left:6px;font-weight:normal';
    clr.onclick = (ev) => {{ ev.preventDefault(); q.value = ''; filter(false); }};
    head.appendChild(clr);
    bar.appendChild(head);
    if (hits.length) {{
      const ul = document.createElement('div');
      hits.forEach(r => {{
        const a = r.querySelector('a');
        const line = document.createElement('div');
        line.style.cssText = 'padding:5px 0;border-top:1px solid #cfe3f7';
        const link = document.createElement('a');
        link.href = a ? a.getAttribute('href') : '#';
        link.textContent = a ? a.textContent : '';
        link.style.cssText = 'color:#1a5a9e;font-weight:bold';
        line.appendChild(link);
        const d = r.querySelector('.date');
        if (d) {{ const sp = document.createElement('span'); sp.textContent = ' ' + d.textContent; sp.style.cssText = 'color:#7a96b3;font-weight:normal'; line.appendChild(sp); }}
        ul.appendChild(line);
      }});
      bar.appendChild(ul);
    }} else {{
      const none = document.createElement('div');
      none.textContent = '没有匹配的文章，换个关键词试试。';
      none.style.cssText = 'color:#7a96b3;padding:4px 0';
      bar.appendChild(none);
    }}
    if (scroll) document.getElementById('latest').scrollIntoView({{behavior:'smooth'}});
  }} else {{
    bar.style.display = 'none';
  }}
}}
q.addEventListener('input', () => filter(false));
document.getElementById('go').addEventListener('click', () => filter(true));
q.addEventListener('keydown', e => {{ if(e.key === 'Enter') filter(true); }});
document.querySelectorAll('[data-cat]').forEach(a => a.addEventListener('click', e => {{
  e.preventDefault(); q.value = a.dataset.cat; filter(false);
  document.getElementById('latest').scrollIntoView({{behavior:'smooth'}});
}}));
</script>
</body></html>"""

if SITE_MODE != "tulpa":
    page = re.sub(r'<div class="card pad" id="intro">.*?</div>\s*<hr class="sep">\s*<div class="card pad" id="notice">.*?</div>\s*<hr class="sep">\s*', '', page, count=1, flags=re.S)
    page = re.sub(r'<div class="card pad" id="hqta">.*?</div>\s*<hr class="sep">\s*', '', page, count=1, flags=re.S)
    page = re.sub(r'<div class="card pad" id="about">.*?</div>\s*', '', page, count=1, flags=re.S)
    page = page.replace('<a href="guide.html">教程</a><a href="deploy-help.html">恢复网站说明</a>', '')

page = page.format(css=CSS, pinned="".join(row(p, True) for p in pinned),
                   main="".join(row(p) for p in main_list),
                   hqta="".join(row(p) for p in hqta),
                   cat_items=cat_items, page_items=page_items, total=len(posts))
open(OUT, "w", encoding="utf-8").write(localize(page))
print("生成:", OUT)
print("置顶/主列表/H问T答:", len(pinned), len(main_list), len(hqta), "总计:", len(posts))

# ---------- 分类页（仿原站 /category/...） ----------
CAT_PAGES = [
    ("guide.html", "Tulpa 教程", {2, 3, 11, 8, 9, 34},
     "在您阅读Tulpa教程的时候，我们想提醒您一点：尽信书不如无书。尤其是Tulpa这样高度依赖于个体主观实践和思维练习的事物，一定要有自己的判断。"),
    ("cat-intro.html", "入门 / 普及类", {3}, ""),
    ("cat-others.html", "其他教程", {11}, ""),
    ("cat-narration.html", "叙述 / 对话类", {8}, ""),
    ("cat-visualization.html", "描绘 / 投影类", {9}, ""),
    ("cat-possession.html", "附体 / 交换类", {34}, ""),
    ("cat-tupper.html", "Tulpa 花名册", {1}, ""),
    ("cat-web-guide.html", "不知道看哪个就请点这里", {36}, ""),
    ("cat-archived.html", "归档", {33}, ""),
    ("cat-zatan.html", "杂谈", {18}, ""),
    ("cat-thesis.html", "论文文献", {35}, ""),
]
if SITE_MODE != "tulpa":
    CAT_PAGES = [("cat-%d.html" % c["id"], c["name"], {c["id"]}, "") for c in cats]

CAT_NAV = "".join('<a href="%s">%s</a>' % (f, n) for f, n, _, _ in CAT_PAGES)

GUIDE_CSS = """
.entry{background:#fff;border:1px solid #e3e3e3;padding:20px 24px;margin-bottom:14px}
.entry h2{font-size:22px;font-weight:600;margin:0 0 10px}
.entry .excerpt{color:#555;font-size:15px;line-height:1.85}
.entry .continue{display:inline-block;margin-top:8px;font-size:15px}
.entry .postmeta{color:#999;font-size:13px;margin-top:12px;padding-top:10px;border-top:1px solid #eee}
.entry .postmeta a{color:#1d87c4;font-size:13px}
.note{background:#fff;border:1px solid #e3e3e3;padding:18px 24px;margin-bottom:16px;color:#444}
.pager{display:flex;gap:8px;flex-wrap:wrap;justify-content:center;margin:22px 0}
.pager button{border:1px solid #ccc;background:#fff;color:#1d87c4;padding:6px 12px;font-size:14px;cursor:pointer}
.pager button.cur{background:#1e88c8;color:#fff;border-color:#1e88c8}
.catnav{background:#fff;border:1px solid #e3e3e3;padding:12px 18px;margin-bottom:16px;font-size:14px;line-height:1.9}
.catnav b{color:#555}
.catnav a{display:inline-block;margin-right:14px;color:#1d87c4}
"""

CAT_TPL = """<!DOCTYPE html><html lang="zh-Hans"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · TULPA之家 离线存档</title><style>{css}{extra}</style></head><body>
<header><div class="brand">Tulpa之家(离线存档)</div><div class="icons"><button class="icon" id="menu" aria-label="目录">☰</button><a class="icon" href="index.html" aria-label="首页">⌂</a></div>
<nav id="nav"><a href="index.html">返回首页</a><a href="guide.html">教程</a><a href="deploy-help.html">恢复网站说明</a></nav></header>
<script>document.getElementById('menu').onclick=()=>document.getElementById('nav').style.display=(document.getElementById('nav').style.display==='block'?'none':'block');</script>
<div class="wrap"><div class="card pad">
<h2>{title}</h2>
<div class="meta"><span>类别</span><span><a href="index.html">订阅</a></span></div>
{note}
</div>
<div class="catnav"><b>分类导航：</b>{catnav}</div>
<div id="entries"></div>
<div class="pager" id="pager"></div>
</div>
<script>
const DATA = {data};
const PER = 10;
let page = 1;
const pages = Math.ceil(DATA.length / PER);
function render() {{
  const box = document.getElementById('entries');
  box.innerHTML = '';
  DATA.slice((page-1)*PER, page*PER).forEach(x => {{
    const cats = x.cats.map(c => '<a href="index.html">' + c + '</a>').join(', ');
    box.insertAdjacentHTML('beforeend',
      '<div class="entry"><h2><a href="' + x.file + '">' + x.title + '</a></h2>' +
      '<div class="excerpt">' + x.excerpt + '…</div>' +
      '<a class="continue" href="' + x.file + '">继续阅读 ' + x.title + '</a>' +
      '<div class="postmeta">发表于：' + x.date + '<br>分类：' + (cats || '{title}') + '</div></div>');
  }});
  const p = document.getElementById('pager'); p.innerHTML = '';
  for (let i = 1; i <= pages; i++) {{
    const b = document.createElement('button'); b.textContent = i;
    if (i === page) b.className = 'cur';
    b.onclick = () => {{ page = i; render(); window.scrollTo({{top:0, behavior:'smooth'}}); }};
    p.appendChild(b);
  }}
}}
render();
</script></body></html>"""

OUTDIR = os.path.dirname(OUT)
for fname, title, ids, note_text in CAT_PAGES:
    sel = [p for p in posts_sorted if ids & set(p["categories"])]
    cdata = []
    for p in sel:
        excerpt = re.sub(r"\s*继续阅读.*$", "", clean(p["excerpt"]["rendered"]))[:190]
        cdata.append({"title": p["_title"], "file": p["_file"], "excerpt": excerpt,
                      "date": p["_date"], "cats": [c for c in p["_cats"] if c]})
    page_html = CAT_TPL.format(css=CSS, extra=GUIDE_CSS, title=title,
                          catnav=CAT_NAV,
                          note=('<div class="note">' + note_text + '</div>') if note_text else '',
                          data=json.dumps(cdata, ensure_ascii=False))
    out = os.path.join(OUTDIR, fname)
    open(out, "w", encoding="utf-8").write(localize(page_html))
    print("生成:", fname, "文章:", len(sel))

# ---------- 私有→公有恢复网站说明页 ----------
HELP_CSS = """
html,body{max-width:100%;overflow-x:hidden}
body{overflow-wrap:anywhere}
.card{overflow:hidden}
pre{background:#f6f6f4;border:1px solid #e5e5e5;border-radius:4px;padding:12px 16px;overflow:auto;font-size:14px;color:#333;white-space:pre-wrap;word-break:break-all}
code{background:#f3f3f3;padding:1px 5px;border-radius:3px;font-size:14px}
.warn{background:#fff8e1;border:1px solid #ffe082;padding:12px 18px;margin:14px 0}
.ok{background:#e8f5e9;border:1px solid #b7dfb9;padding:12px 18px;margin:14px 0}
.steps{counter-reset:s;padding-left:0;list-style:none}
.steps li{position:relative;padding:10px 0 10px 40px;border-bottom:1px solid #eee}
.steps li:before{counter-increment:s;content:counter(s);position:absolute;left:0;top:10px;width:26px;height:26px;background:#1e88c8;color:#fff;border-radius:50%;text-align:center;line-height:26px;font-size:14px}
"""

HELP_TPL = """<!DOCTYPE html><html lang="zh-Hans"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>私有→公有后如何恢复网站 · TULPA之家</title><style>{css}{extra}</style></head><body>
<header><div class="brand">Tulpa之家(离线存档)</div><div class="icons"><button class="icon" id="menu" aria-label="目录">☰</button><a class="icon" href="index.html" aria-label="首页">⌂</a></div>
<nav id="nav"><a href="index.html">返回首页</a><a href="guide.html">教程</a><a href="deploy-help.html">恢复网站说明</a></nav></header>
<script>document.getElementById('menu').onclick=()=>document.getElementById('nav').style.display=(document.getElementById('nav').style.display==='block'?'none':'block');</script>
<div class="wrap"><div class="card pad">
<h2>私有 → 公有后如何恢复网站</h2>
<p>你的账号是 <strong>GitHub Free</strong>。Free 方案只支持<strong>公开仓库</strong>使用 GitHub Pages。把仓库改为私有时，GitHub 会<strong>自动取消发布</strong> Pages 站点，网站就会变成 404。</p>
<div class="ok">这不是文件丢失：仓库内容、Git 历史、Pages 设置都还在，只是当前部署被删除了，需要重新触发一次部署。</div>
<h3>1. 把仓库改回公有</h3>
<ol class="steps"><li>打开 <a href="https://github.com/onoomo/tulpa-archive/settings" target="_blank" rel="noopener">仓库 Settings</a></li>
<li>拉到最底部 <strong>Danger Zone</strong></li>
<li>点 <strong>Change repository visibility</strong> → 选 <strong>Public</strong></li>
<li>按提示输入仓库名确认</li></ol>
<h3>2. 确认 Pages 发布源</h3>
<p>打开 <a href="https://github.com/onoomo/tulpa-archive/settings/pages" target="_blank" rel="noopener">Settings → Pages</a>，确认 <strong>Build and deployment → Source</strong> 为：</p>
<ul><li><strong>Deploy from a branch</strong></li><li>Branch：<code>main</code></li><li>Folder：<code>/ (root)</code></li></ul>
<h3>3. 触发一次新部署（关键）</h3>
<p>改回公有后站点<strong>不会自动恢复</strong>。最简单的方法：在 GitHub 网页上打开仓库里任意一个文件（例如 <code>使用说明.txt</code>），点右上角铅笔编辑，随便改动一个字符，然后选 <strong>Commit directly to the main branch</strong> → <strong>Commit changes</strong>。</p>
<p>也可以用本地命令提交一个空提交：</p>
<pre>git commit --allow-empty -m "trigger pages rebuild"
git push origin main</pre>
<div class="warn">单纯在 Pages 设置里点一次 Save 不一定会触发部署，优先用上面的提交方式。</div>
<h3>4. 等待构建完成</h3>
<p>打开 <a href="https://github.com/onoomo/tulpa-archive/actions" target="_blank" rel="noopener">Actions</a> 或 Settings → Pages，等状态从 <code>building</code> 变成 <code>built</code>，一般需要 30 秒到 2 分钟。</p>
<h3>5. 验证</h3>
<p>访问 <a href="https://onoomo.github.io/tulpa-archive/" target="_blank" rel="noopener">https://onoomo.github.io/tulpa-archive/</a>，能看到「TULPA之家」首页即恢复成功。如果仍是 404，再等 1～2 分钟，或再 push 一次空提交。</p>
<h3>恢复后的注意事项</h3>
<ul><li><strong>网址不变</strong>：仍是 <code>https://onoomo.github.io/tulpa-archive/</code>。</li>
<li><strong>文件不会丢</strong>：96 篇文章、图片、教程页、Git 历史都保留。</li>
<li>公开后 <strong>Actions 运行历史和日志所有人可见</strong>；切换可见性也会清除仓库的星标和关注者。</li>
<li>若改了仓库名，Pages 网址会跟着变。</li></ul>
<p class="small">完整 Markdown 版见仓库中的 <code>私有转公有后如何恢复网站.md</code>。<br>
参考：<a href="https://docs.github.com/zh/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility" target="_blank" rel="noopener">GitHub：设置仓库可见性</a> · <a href="https://docs.github.com/articles/unpublishing-a-project-pages-site/" target="_blank" rel="noopener">GitHub：取消发布与重新启用站点</a></p>
</div></div>
</body></html>"""

help_path = os.path.join(os.path.dirname(OUT), "deploy-help.html")
open(help_path, "w", encoding="utf-8").write(localize(HELP_TPL.format(css=CSS, extra=HELP_CSS)))
print("生成:", help_path)

# ---------- 搜索结果页（仿原站 /?s=关键词） ----------
SEARCH_CSS = """
.searchbox{background:#fff;border:1px solid #e3e3e3;padding:14px 18px;display:flex;gap:8px;margin-bottom:12px}
.searchbox .tsico{font-size:20px;color:#888;align-self:center}
.searchbox input{flex:1;min-width:0;padding:9px 12px;border:1px solid #ccc;font-size:16px;outline:none}
.searchbox button{background:#1e88c8;color:#fff;border:0;padding:0 22px;font-size:15px;cursor:pointer}
.searchtitle{font-size:26px;font-weight:500;color:#222;margin:0 0 4px}
.searchtip{color:#888;font-size:13px;margin:0 0 4px}
.result-entry{background:#fff;border:1px solid #e3e3e3;padding:20px 24px;margin-bottom:14px}
.result-entry h2{font-size:22px;font-weight:500;margin:0 0 8px}
.result-entry .score{color:#999;font-size:12px;font-weight:normal;margin-left:8px}
.snippet{color:#555;font-size:15px;line-height:1.9;margin:6px 0}
.snippet mark{background:#fff2a8;color:#b26a00;padding:0 2px}
.result-entry .continue{display:inline-block;margin-top:6px;font-size:15px}
.result-entry .toggle{display:inline-block;margin-top:6px;margin-left:14px;font-size:14px;color:#1d87c4;cursor:pointer}
.fulltext{display:none;margin-top:12px;padding:14px 16px;background:#fafafa;border:1px solid #eee;font-size:15px;line-height:1.95;white-space:pre-wrap;max-height:520px;overflow:auto}
.fulltext.on{display:block}
.result-entry .postmeta{color:#999;font-size:13px;margin-top:12px;padding-top:10px;border-top:1px solid #eee;line-height:2}
.result-entry .postmeta a{color:#1d87c4;font-size:13px}
.noresult{background:#fff;border:1px solid #e3e3e3;padding:24px;color:#777}
.loading{color:#888;padding:16px}
@media(max-width:600px){.searchtitle{font-size:21px}.result-entry h2{font-size:19px}.result-entry{padding:16px}}
"""

SEARCH_TPL = """<!DOCTYPE html><html lang="zh-Hans"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>搜索 · TULPA之家 离线存档</title><style>{css}{extra}</style></head><body>
<header><div class="brand">Tulpa之家(离线存档)</div><div class="icons"><button class="icon" id="menu" aria-label="目录">☰</button><button class="icon" id="searchIcon" aria-label="搜索">🔍</button></div>
<nav id="nav"><a href="index.html">返回首页</a><a href="guide.html">教程</a><a href="deploy-help.html">恢复网站说明</a></nav></header>
<div id="topsearch" class="topsearch"><form id="topform"><span class="tsico">🔍</span><input id="tsq" type="search" placeholder="搜索正文任意内容…" autocomplete="off"><button type="submit">搜索</button></form></div>
<script>
document.getElementById('menu').onclick=(e)=>{{e.stopPropagation();const n=document.getElementById('nav');n.style.display=(n.style.display==='block'?'none':'block');document.getElementById('topsearch').style.display='none';}};
document.getElementById('searchIcon').onclick=(e)=>{{e.stopPropagation();const t=document.getElementById('topsearch');t.style.display=t.style.display==='block'?'none':'block';document.getElementById('nav').style.display='none';if(t.style.display==='block')document.getElementById('tsq').focus();}};
document.getElementById('topform').onsubmit=(e)=>{{e.preventDefault();const v=document.getElementById('tsq').value.trim();if(v)location.href='search.html?q='+encodeURIComponent(v);}};
</script>
<div class="wrap">
<div class="card pad" style="padding-bottom:10px"><h2 class="searchtitle" id="stitle">搜索</h2><p class="searchtip">可输入标题或正文中的任意一段话，全文检索 96 篇文章</p></div>
<div class="searchbox"><span class="tsico">🔍</span><input id="q2" type="search" placeholder="输入一段话或关键词…" autocomplete="off"><button id="go2">搜索</button></div>
<div id="results"><div class="loading">正在加载全文索引…</div></div>
<div class="widget" id="cats"><h2>分类</h2><ul>{cat_items}</ul></div>
</div>
<script src="search-data.js"></script>
<script>
const CATS = {cats};
function params(){{const o={{}};location.search.slice(1).split('&').forEach(kv=>{{if(!kv)return;const [k,v]=kv.split('=');o[k]=decodeURIComponent((v||'').replace(/\\+/g,' '));}});return o;}}
function esc(s){{return String(s).replace(/[&<>\"]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;'}}[c]));}}
function tokens(kw){{
  const raw=kw.toLowerCase().replace(/[，。！？、；：（）【】\\[\\]《》“”‘’…—\\-—\\s]+/g,' ').trim();
  const out=new Set();
  raw.split(/\\s+/).filter(Boolean).forEach(t=>{{
    out.add(t);
    if(t.length>3){{for(let n=2;n<=4;n++){{for(let i=0;i+n<=t.length;i++)out.add(t.slice(i,i+n));}}}}
    else if(t.length===3){{out.add(t.slice(0,2));out.add(t.slice(1,2));}}
  }});
  return Array.from(out).filter(t=>t.length>=1);
}}
function snippet(text, toks){{
  if(!text||!toks.length)return esc((text||'').slice(0,160));
  const low=text.toLowerCase();
  let best=-1,bestTok='';
  // 优先找最长命中片段
  const sorted=toks.slice().sort((a,b)=>b.length-a.length);
  for(const t of sorted){{const i=low.indexOf(t);if(i>=0){{best=i;bestTok=t;break;}}}}
  if(best<0)return esc(text.slice(0,160));
  const start=Math.max(0,best-90), end=Math.min(text.length,best+bestTok.length+150);
  let frag=text.slice(start,end);
  // 高亮所有命中词（长词优先，避免重复高亮）
  const uniq=sorted.slice(0,40);
  let safe=esc(frag);
  // 在转义后的文本上按原词位置高亮：用占位法
  for(const t of uniq){{
    if(!t)continue;
    const et=esc(t);
    const re=new RegExp(et.replace(/[.*+?^${{}}()|[\\]\\\\]/g,'\\\\$&'),'g');
    safe=safe.replace(re,m=>'<mark>'+m+'</mark>');
  }}
  safe=safe.replace(/<mark>(<mark>[^<]*<\\/mark>)+<\\/mark>/g,m=>m.replace(/<\\/?mark>/g,''));
  return (start>0?'…':'')+safe+(end<text.length?'…':'');
}}
function run(){{
  const kw=(document.getElementById('q2').value||'').trim();
  document.getElementById('stitle').textContent='搜索：'+kw;
  document.title='搜索：'+kw+' · TULPA之家';
  const box=document.getElementById('results');
  if(!kw){{box.innerHTML='<div class="noresult">请输入要搜索的内容（标题或正文中的一段话）。</div>';return;}}
  const DATA=window.SEARCH_DATA||[];
  if(!DATA.length){{box.innerHTML='<div class="noresult">全文索引未加载，请确认 search-data.js 与本页面在同一目录。</div>';return;}}
  const toks=tokens(kw);
  // 长片段（>=4字）作为强信号：整段话里这类片段最多
  const strong=toks.filter(w=>w.length>=4);
  const scored=DATA.map(x=>{{
    const t=(x.title||'').toLowerCase(), txt=(x.text||'').toLowerCase(), cats=(x.cats||[]).join(' ').toLowerCase();
    let score=0, hit=0, strongHit=0;
    for(const w of toks){{
      const inT=t.indexOf(w)>=0, inC=cats.indexOf(w)>=0, inX=txt.indexOf(w)>=0;
      if(!(inT||inC||inX))continue;
      const weight=w.length>=4?6:(w.length===3?3:1);
      if(inT){{score+=weight*4;hit++;if(w.length>=4)strongHit++;}}
      else if(inC){{score+=weight*2;hit++;}}
      else {{score+=weight;hit++;if(w.length>=4)strongHit++;}}
    }}
    // 整段话连续出现在正文里，额外加分
    const fullKw=kw.replace(/[，。！？、；：（）【】\[\]《》“”‘’…—\-\s]+/g,'').toLowerCase();
    if(fullKw.length>=6 && txt.indexOf(fullKw)>=0)score+=500;
    return {{x,score,hit,strongHit}};
  }}).filter(o=>o.hit>0 && (strong.length===0||o.strongHit>=Math.min(2,strong.length))).sort((a,b)=>b.score-a.score);
  if(!scored.length){{box.innerHTML='<div class="noresult">没有找到匹配的文章，换个说法或关键词试试。</div>';return;}}
  box.innerHTML='<div class="searchtip" style="margin-bottom:10px">找到 '+scored.length+' 篇相关文章（按相关度排序）</div>'+scored.map((o,idx)=>{{
    const x=o.x;
    const cats=(x.cats||[]).map(c=>'<a href="'+(CATS[c]||'index.html')+'">'+esc(c)+'</a>').join(', ');
    return '<div class="result-entry"><h2><a href="'+x.file+'">'+esc(x.title)+'</a><span class="score">相关度 '+o.hit+'</span></h2>'+
      '<div class="snippet">'+snippet(x.text,toks)+'</div>'+
      '<a class="continue" href="'+x.file+'">阅读完整文章 →</a>'+
      '<span class="toggle" data-i="'+idx+'">展开全文</span>'+
      '<div class="fulltext" id="ft'+idx+'">'+esc(x.text)+'</div>'+
      '<div class="postmeta">发表于：'+x.date+'　作者：　分类：'+(cats||'未分类')+'</div></div>';
  }}).join('');
  box.querySelectorAll('.toggle').forEach(b=>b.onclick=()=>{{
    const el=document.getElementById('ft'+b.dataset.i);
    const on=el.classList.toggle('on');
    b.textContent=on?'收起全文':'展开全文';
  }});
}}
const kw0=(params().q||'').trim();
document.getElementById('q2').value=kw0;
if(window.SEARCH_DATA){{run();}}else{{window.addEventListener('load',run);}}
document.getElementById('go2').onclick=run;
document.getElementById('q2').addEventListener('keydown',e=>{{if(e.key==='Enter')run();}});
</script></body></html>"""

cat_file_map = {name: CAT_FILE[name] for name in CAT_FILE}
search_path = os.path.join(os.path.dirname(OUT), "search.html")
open(search_path, "w", encoding="utf-8").write(
    localize(SEARCH_TPL.format(css=CSS, extra=SEARCH_CSS, cat_items=cat_items,
                      cats=json.dumps(cat_file_map, ensure_ascii=False))))
print("生成: search.html（全文检索版）")

