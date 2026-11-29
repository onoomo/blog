# 我的博客

基于 [VitePress](https://vitepress.dev) + GitHub Pages 的个人博客，完全免费。

**线上地址**：https://onoomo.github.io/blog/

## 本地开发

```sh
npm install
npm run docs:dev     # 开发预览 http://localhost:5173
npm run docs:build   # 构建到 .vitepress/dist
```

## 写新文章

在 `posts/` 下新建 `.md` 文件即可，记得在 `.vitepress/config.mts` 的
`sidebar` 和 `posts/index.md` 里加一条链接。

## 部署

仓库已配好 GitHub Actions（`.github/workflows/deploy.yml`）：

1. 仓库 Settings → Pages → Build and deployment → Source 选 **GitHub Actions**
2. 之后每次 push 到 `main` 自动构建发布 ✅

> `base` 已配置为 `/blog/`，与仓库名匹配，勿随意改动。
