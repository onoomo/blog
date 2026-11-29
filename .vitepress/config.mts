import { defineConfig } from 'vitepress'

// https://vitepress.dev/reference/site-config
export default defineConfig({
  lang: 'zh-CN',
  title: "我的博客",
  description: "基于 VitePress + GitHub Pages 的个人博客",
  ignoreDeadLinks: true,
  // README.md 是仓库说明，不作为站点页面构建
  srcExclude: ['README.md'],
  // 仓库名是 blog（非 <username>.github.io），站点挂在子路径 /blog/ 下，必须设置 base
  base: '/blog/',
  themeConfig: {
    // 左上角站点名旁边的图标
    logo: '/logo.svg',
    // 右上角导航
    nav: [
      { text: '首页', link: '/' },
      { text: '归档', link: '/posts/' },
      { text: '关于', link: '/about' }
    ],

    // 左侧边栏（归档页用）
    sidebar: [
      {
        text: '文章',
        theme: 'group',
        items: [
          { text: '你好，世界（第一篇）', link: '/posts/hello-world' },
          { text: 'GitHub Pages 部署指南', link: '/posts/github-pages' },
          { text: 'Tulpa之家 · 文章导航', link: '/posts/tulpa-nav' }
        ]
      }
    ],

    socialLinks: [
      { icon: 'github', link: 'https://github.com/onoomo' }
    ],

    // 右上角搜索框（本地搜索，无需后端）
    search: {
      provider: 'local',
      options: {
        translations: {
          button: { buttonText: '搜索文章', buttonAriaLabel: '搜索文章' },
          modal: {
            noResultsText: '没有找到相关结果',
            resetButtonTitle: '清空关键词',
            footer: { selectText: '选择', navigateText: '切换', closeText: '关闭' }
          }
        }
      }
    },

    outline: { level: [2, 3], label: '本页目录' },

    lastUpdated: {
      text: '最后更新',
      format: { date: 'long' }
    },

    docFooter: {
      prev: '上一篇',
      default: '首页'
    },

    returnToTopLabel: '回到顶部',
    sidebarMenuLabel: '文章目录',
    darkModeSwitchLabel: '外观',
    lightModeSwitchTitle: '切换到浅色模式',
    favicon: '/logo.svg'
  }
})
