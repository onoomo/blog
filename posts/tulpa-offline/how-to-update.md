# 如何把在线网站的文章目录和文章更新离线到博客

本文说明如何把在线站点 [tulpa.cn](https://tulpa.cn/) 的文章、目录（分类）、图片完整离线，并发布到本博客的「Tulpa之家离线」分区（`public/tulpa-offline/`）。

## 一、整体原理

在线站点是 WordPress 站点，它有公开的 REST API。离线流程就是：

```
tulpa.cn 的 REST API  →  抓成 4 个 JSON 数据  →  本地生成静态 HTML  →  推送到 GitHub 仓库  →  Pages 自动发布
```

- **不用爬网页**：直接调 WordPress 的 `wp-json/wp/v2/*` 接口拿到结构化数据（标题、正文、分类、日期、图片地址）。
- **图片本地化**：脚本会把正文里的远程图片下载到 `assets/`，并把文章内的站内链接改成本地相对链接，断网也能看。
- **纯静态**：产物是 118 个 HTML（96 篇文章 + 首页/分类页/搜索页/说明页）+ 63 张图片 + 1 个全文检索索引，不依赖任何后端。

## 二、推荐使用：离线更新工具（exe）

仓库 `exe/` 文件夹里提供了打包好的 `Tulpa离线工具.exe`。Windows 上下载它双击即可，无需安装 Python。

### 目录结构

```
exe/
└─ Tulpa离线工具.exe      ← Windows 双击运行（由 GitHub Actions 自动构建）
offline-tools/
├─ 离线工具.py            ← 源码（Mac/Linux 或想改代码时用）
├─ 一键打包exe.bat        ← 在自己 Windows 上重新打包（备选）
├─ scripts/               ← 分步脚本（原理/二次开发用）
├─ token.txt              ← 你自己创建，存放 GitHub token（仅推送时需要）
├─ data/                  ← 抓取下来的 JSON（工具自动生成）
└─ site/                  ← 生成的离线站（工具自动生成/更新）
```

### exe 从哪来：GitHub Actions 自动构建

exe 不需要你自己装打包环境。仓库配置了 `.github/workflows/build-exe.yml`，让 GitHub 在它的 Windows 服务器上打包：

1. 打开本仓库 → **Actions** 标签页；
2. 左侧选「**构建离线工具 exe**」→ 右侧点 **Run workflow** → 确认；
3. 等 2–4 分钟跑完，构建好的 `Tulpa离线工具.exe` 会自动提交到仓库的 `exe/` 文件夹；
4. 进入 `exe/` 文件夹，点 `Tulpa离线工具.exe` 下载到本地。

> 备选：如果你想在自己 Windows 电脑上打包，进入 `offline-tools/` 双击 `一键打包exe.bat`，生成的 exe 在 `dist/` 目录。

### 界面长什么样

双击 `Tulpa离线工具.exe` 会直接打开一个**图形窗口**（不是黑框命令行）：左边是一排大按钮，右边是实时运行日志，底部有进度条和状态栏。窗口里点「使用说明」按钮可以随时查看帮助。

### 第一次使用

1. 把下载的 `Tulpa离线工具.exe` 放到一个单独的文件夹。
2. 双击打开 → 点左边「**设置 Token**」→ 粘贴你的 GitHub Personal Access Token（需勾选 `repo` 权限），会保存到同目录的 `token.txt`，只在本机使用，别外传。
3. 点「**一键全流程**」即可。工具会在 exe 所在目录自动生成 `data/` 和 `site/`。

### 界面按钮说明

| 按钮 | 作用 | 什么时候用 |
|---|---|---|
| **一键全流程** | 抓取 → 生成 → 注入明暗 → 推送，一次做完 | 在线站点更新后，想把博客同步到最新（最常用） |
| **增量抓取** | 只抓最新 N 篇 / 指定 ID / 关键词文章，合并进现有数据 | 只想更新一两篇，不想每次全量重抓 96 篇 |
| **抓取数据** | 全量从 tulpa.cn 重新拉数据到 data/ | 想完整重抓一遍 |
| **生成离线站** | 用现有 data/ 生成网页到 site/，不推送 | 改了样式或修了内容，先本地预览 |
| **推送上线** | 把 site/ 推到仓库 | 本地已生成好，只想发布 |
| **打开站点目录** | 打开 site/ 文件夹 | 想双击 index.html 本地看效果 |
| **设置 Token** | 配置推送用的 token | 第一次或换 token 时 |
| **使用说明** | 弹出内置帮助 | 忘记怎么用的时候 |

> ⚠️ 注意：**只点「抓取数据」不会产生网页**（site/ 仍是空的）——网页要再点「生成离线站」才有；想一步到位直接点「一键全流程」。

### 增量抓取（只抓最新 / 某一篇）

不想每次全量重抓 96 篇时，点「**增量抓取**」，会弹窗让你选方式：

| 方式 | 输入 | 说明 |
|---|---|---|
| 抓最新 N 篇 | 数量，如 `5` | 抓最近发布的 N 篇 |
| 按文章 ID 抓 | ID，如 `2165,2163` | 抓指定 ID 的文章（多个用逗号隔开） |
| 按关键词抓 | 标题关键词，如 `新手指南` | 搜索标题包含该词的文章 |

抓到的文章会**按 ID 合并进现有数据**（新抓的覆盖旧的，其余文章保持不变），不会丢数据。抓完后再点「**生成离线站**」重建网页，最后点「**推送上线**」发布即可。

> 怎么知道文章 ID？文章详情页网址 `tulpa.cn/?p=2165` 里的数字就是 ID；或用「按关键词抓」更省事。

### 常见场景

- **在线站发了新文章 / 改了文章** → 点「一键全流程」。脚本会重新抓全量数据、重新生成全部页面，再覆盖推送到仓库。约几分钟后 Pages 生效。
- **只想更新一两篇** → 点「增量抓取」选好方式和目标 → 再点「生成离线站」→「推送上线」。
- **只想更新本地、暂不发布** → 点「抓取数据」再点「生成离线站」。
- **只改了本地生成逻辑、数据没变** → 点「生成离线站」再点「推送上线」。

> 说明：这是**全量重建**（每次重新抓 96 篇并覆盖），不是增量。好处是简单、不会残留旧数据；代价是每次约 1–2 分钟。

## 三、不用 exe 的手动方式（Mac / Linux / 开发者）

如果想自己跑脚本，安装依赖后用 Python 直接执行：

```bash
pip install requests beautifulsoup4
cd offline-tools
python 离线工具.py          # 打开图形界面，功能与 exe 完全一致（需本机有桌面环境）
```

也可以单独运行 `scripts/` 下的分步脚本（它们通过环境变量 `TULPA_TOOL_DIR` 定位目录）：

```bash
python scripts/00-fetch.py           # 抓取数据
python scripts/01-build-articles.py  # 生成文章页 + 图片本地化
python scripts/02-build-pages.py     # 生成首页/分类/搜索页
python scripts/03-build-search.py    # 生成全文检索索引
python scripts/04-inject-theme.py    # 注入明暗切换
GITHUB_TOKEN=xxx python scripts/05-push.py   # 推送（token 也可放 token.txt）
```

## 四、数据与接口对照

| 数据文件 | WordPress 接口 | 内容 |
|---|---|---|
| `posts.json` | `/wp-json/wp/v2/posts?per_page=100&page=N` | 文章（标题/正文/分类/日期/图片） |
| `pages.json` | `/wp-json/wp/v2/pages?per_page=100` | 独立页面 |
| `categories.json` | `/wp-json/wp/v2/categories?per_page=100` | 分类目录（用于生成分类页） |
| `tags.json` | `/wp-json/wp/v2/tags?per_page=100` | 标签 |

脚本会自动翻页（`X-WP-TotalPages`）抓全量，所以在线站新增文章后无需改代码。

## 五、推送到博客的位置映射

推送脚本把 `site/` 里的文件**原样**放到仓库的 `public/tulpa-offline/`：

| 本地 | 仓库 | 线上地址 |
|---|---|---|
| `site/index.html` | `public/tulpa-offline/index.html` | `/blog/tulpa-offline/index.html` |
| `site/post-*.html` | `public/tulpa-offline/post-*.html` | 文章页 |
| `site/cat-*.html` | `public/tulpa-offline/cat-*.html` | 分类页 |
| `site/search.html` + `search-data.js` | 同名 | 全文检索 |
| `site/assets/*` | `public/tulpa-offline/assets/*` | 本地图片 |

放在 `public/` 下是为了让 VitePress 不处理这些 HTML（否则 SPA 路由会把它们拦截成 404）。博客侧通过 `.vitepress/config.mts` 的导航和侧边栏链接到这些页面，链接都带 `target="_blank"` 新窗口打开。

推送用 GitHub 的 Git Data API，一次性建 blob → tree → commit，避免大量小文件触发限流。推送后 GitHub Actions 会自动重新部署。

## 六、注意事项与已解决的问题

- **明暗切换**：所有页面注入了右下角悬浮按钮，明暗状态存在浏览器 `localStorage` 的 `vitepress-theme-appearance` key，与博客主站共享，下次进入自动记住。
- **暗色样式坑**：暗色变量必须写在 `html.dark{...}`（不能写成 `html.dark :root{...}`，后者不生效）；分类页的 `.catnav`/`.entry` 等硬编码白底元素也需在暗色规则里覆盖。脚本已内置这些修复。
- **置顶文章**：首页置顶的是「t家使用指南【2025.5】」（文章 ID 1872），如需更换，改 `scripts/02-build-pages.py` 里的置顶 ID。
- **英文内容**：本站只离线中文内容，在线站的英文版本不纳入。
- **token 安全**：`token.txt` 只在本机使用；如果 token 曾泄漏，请到 GitHub Settings 撤销并重新生成。
- **链接 404**：如果点离线链接出现 404，确认链接指向 `/blog/tulpa-offline/...` 且带 `target="_blank"`（绕过 VitePress 的 SPA 拦截）。

## 七、原站手动备份入口

如果暂时不用工具，也可直接访问在线分类页核对离线结果：

- 在线分类：<https://tulpa.cn/category/guide/>
- 在线首页：<https://tulpa.cn/>
