# GitHub Pages 部署指南

> 发布于 2026-11-29 · 分类：教程

本站本身就是这样部署的，全程 0 成本。

## 1. 创建 GitHub 仓库

在 GitHub 上新建一个仓库，两种命名方式：

| 仓库名 | 访问地址 |
|---|---|
| `your-username.github.io` | `https://your-username.github.io`（主站） |
| 任意名字，如 `blog` | `https://your-username.github.io/blog/`（项目页，需配 base） |

> 本站用的就是第二种：仓库 `onoomo/blog`，地址 `https://onoomo.github.io/blog/`

## 2. 推送源码

```sh
git init
git add .
git commit -m "init: vitepress blog"
git branch -M main
git remote add origin https://github.com/your-username/blog.git
git push -u origin main
```

## 3. 添加自动部署 workflow

把本仓库自带的 `.github/workflows/deploy.yml` 一起推上去即可。
GitHub 检测到 workflow 文件后，每次 push 到 `main` 都会自动构建并发布。

## 4. 开启 Pages

仓库 **Settings → Pages → Build and deployment → Source** 选择 **GitHub Actions**。
第一次部署完成后，访问上面的地址就能看到博客了。

## 5. （可选）自定义域名

Settings → Pages → Custom domain 填入你的域名，并在 DNS 添加一条 CNAME 记录指向
`your-username.github.io`。勾选 Enforce HTTPS 即可免费拿到证书。

## 常见问题

- **样式 404 / 白屏**：项目页（非 `username.github.io` 仓库名）必须设置 `base: '/仓库名/'`，
  参见 `config.mts` 里的注释。
- **构建失败**：本地先跑 `npm run docs:build` 确认能构建通过。
- **国内访问慢**：可以把 DNS 托管到 Cloudflare 套一层 CDN。
