# -*- coding: utf-8 -*-
"""给离线站全部 HTML 注入明暗切换 + localStorage 记忆"""
import glob, io, os, sys

SRC = os.environ.get('TULPA_TOOL_SITE') or (sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.environ.get('TULPA_TOOL_DIR', '.'), 'site'))

# 暗色主题 CSS：覆盖变量体系 + 硬编码颜色的站点页 + 悬浮按钮样式
DARK_CSS = """
/* === 明暗切换：暗色主题 === */
html.dark, html.dark body{background:#16181d!important;color:#d8dae0!important}
html.dark{--bg:#16181d;--fg:#d8dae0;--muted:#9aa0ac;--line:#33363f;--accent:#e0a878;--accent-soft:#3a2f26;--card:#1e2128!important}
/* 变量体系页面（文章页） */
html.dark body{background:var(--bg)!important;color:var(--fg)!important}
html.dark .article,html.dark .card,html.dark header.top,html.dark .widget,html.dark .toc,html.dark blockquote,html.dark pre,html.dark .tools a{background:#1e2128!important;color:var(--fg)!important;border-color:#33363f!important}
html.dark .toc,html.dark blockquote,html.dark pre{background:#24272e!important}
html.dark h1,html.dark h2,html.dark h3,html.dark h4,html.dark .content h2,html.dark .content h3{color:#e8eaf0!important}
html.dark a,html.dark .brand,html.dark .post-row.pinned a{color:#7cb8e8!important}
html.dark .meta,html.dark .date,html.dark .cnt,html.dark .hint,html.dark .ts-count,html.dark .brand small,html.dark .tools{color:#9aa0ac!important}
html.dark .tag{background:#3a2f26!important;color:#e0a878!important}
html.dark th,html.dark td{border-color:#33363f!important}
html.dark .sep{background:#33363f!important}
html.dark input,html.dark .search input,html.dark .topsearch input{background:#24272e!important;color:#e8eaf0!important;border-color:#444!important}
html.dark .search button,html.dark .topsearch button{background:#2b7fb8!important;color:#fff!important}
/* 硬编码站点页（首页/分类/搜索页） */
html.dark header,html.dark #nav,html.dark .topsearch{background:#1e2128!important;border-color:#33363f!important}
html.dark #nav a{color:#d8dae0!important}
html.dark #nav a:hover{background:#2b2f38!important}
html.dark .icon{background:#2b2f38!important;color:#d8dae0!important}
html.dark .icon:hover{background:#363b46!important}
html.dark .card,html.dark .widget,html.dark .widget h2{background:#1e2128!important;border-color:#33363f!important}
html.dark .widget h2{background:#24272e!important}
html.dark .widget li{border-color:#33363f!important}
html.dark .post-row a,html.dark h2,html.dark h3{color:#d8dae0!important}
html.dark .post-row.pinned a,html.dark .blue{color:#7cb8e8!important}
html.dark .red{color:#e88a8a!important}
html.dark .date,html.dark .cnt{color:#9aa0ac!important}
/* 分类页/搜索页硬编码白底元素 */
html.dark .entry,html.dark .note,html.dark .searchbox,html.dark .result-entry,html.dark .catnav,html.dark .fulltext,html.dark .noresult,html.dark .warn{background:#1e2128!important;border-color:#33363f!important;color:#d8dae0!important}
html.dark .entry .excerpt,html.dark .entry .postmeta,html.dark .catnav b,html.dark .small,html.dark .snippet{color:#b8bdc8!important}
html.dark .entry h2,html.dark .result-entry h2,html.dark .note h2{color:#e8eaf0!important}
html.dark .pager button,html.dark .filters button{background:#24272e!important;color:#7cb8e8!important;border-color:#444!important}
html.dark .pager button.cur,html.dark .filters button.active{background:#2b7fb8!important;color:#fff!important;border-color:#2b7fb8!important}
html.dark code,html.dark pre{background:#24272e!important;color:#e8eaf0!important;border-color:#33363f!important}
html.dark .content th,html.dark .embed-card{background:#24272e!important;border-color:#444!important}
html.dark .searchbox input,html.dark .result-entry input{background:#24272e!important;color:#e8eaf0!important;border-color:#444!important}
html.dark .snippet mark{background:#5c4d22!important;color:#ffdf8a!important}
/* 悬浮切换按钮 */
#themeToggle{position:fixed;right:16px;bottom:18px;z-index:9999;width:46px;height:46px;border-radius:50%;border:1px solid #ddd;background:#fff;color:#333;font-size:21px;cursor:pointer;box-shadow:0 2px 10px rgba(0,0,0,.15);display:flex;align-items:center;justify-content:center;line-height:1}
html.dark #themeToggle{background:#2b2f38;color:#ffd479;border-color:#444;box-shadow:0 2px 12px rgba(0,0,0,.5)}
#themeToggle:hover{transform:scale(1.06)}
@media(max-width:600px){#themeToggle{right:12px;bottom:12px;width:42px;height:42px;font-size:19px}}
"""

# 应用主题的脚本（同步执行，避免闪烁）+ 按钮点击逻辑
THEME_SCRIPT = """
<script>
(function(){
  var KEY='vitepress-theme-appearance';
  var saved=localStorage.getItem(KEY);
  var dark = saved ? saved==='dark' : false;
  if(dark) document.documentElement.classList.add('dark');
  function apply(d){
    document.documentElement.classList.toggle('dark',d);
    localStorage.setItem(KEY, d?'dark':'light');
    var b=document.getElementById('themeToggle');
    if(b) b.textContent = d?'\\u2600':'\\uD83C\\uDF19';
  }
  window.__tulpaApplyTheme=apply;
  document.addEventListener('DOMContentLoaded',function(){
    var b=document.getElementById('themeToggle');
    if(b) b.textContent = document.documentElement.classList.contains('dark')?'\\u2600':'\\uD83C\\uDF19';
  });
})();
</script>
"""

BTN = '<button id="themeToggle" type="button" aria-label="切换明暗主题" title="切换明暗主题">\U0001f319</button>\n'

def inject(path):
    s = io.open(path, encoding='utf-8').read()
    if 'id="themeToggle"' in s:
        return False  # 已注入
    # 1) 在 </style> 前插入暗色 CSS
    if '</style>' in s:
        s = s.replace('</style>', DARK_CSS + '\n</style>', 1)
    else:
        s = s.replace('</head>', '<style>' + DARK_CSS + '</style></head>', 1)
    # 2) 在 </head> 前插入主题应用脚本（同步，尽早执行）
    s = s.replace('</head>', THEME_SCRIPT + '</head>', 1)
    # 3) 在 <body> 后插入按钮
    s = s.replace('<body>', '<body>\n' + BTN, 1)
    # 4) 绑定点击事件（追加到 body 末尾，用 DOMContentLoaded 内的逻辑）
    s = s.replace('</body>', "<script>document.addEventListener('DOMContentLoaded',function(){var b=document.getElementById('themeToggle');if(b)b.onclick=function(){window.__tulpaApplyTheme(!document.documentElement.classList.contains('dark'));};});</script></body>", 1)
    io.open(path, 'w', encoding='utf-8').write(s)
    return True

if __name__ == '__main__':
    files = sorted(glob.glob(os.path.join(SRC, '*.html')))
    n = 0
    for f in files:
        if inject(f):
            n += 1
    print('已注入明暗切换:', n, '/', len(files), '个文件')
