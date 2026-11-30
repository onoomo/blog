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
  // 外观：默认浅色锁定（不跟随系统），手动切换后记忆到 localStorage，与离线站共享
  appearance: 'light',
  themeConfig: {
    // 左上角站点名旁边的图标
    logo: '/logo.svg',
    // 右上角导航
    nav: [
      { text: '首页', link: '/' },
      { text: '归档', link: '/posts/' },
      { text: '心屿手记', link: '/posts/xinyu/' },
      // === OFFLINE SITES START ===
      { text: 'Tulpa之家离线', link: '/posts/tulpa-offline/' },
      // === OFFLINE SITES END ===
      { text: '关于', link: '/about' }
    ],

    // 左侧边栏（归档页用）
    sidebar: [
      {
        text: '文章',
        theme: 'group',
        items: [
          { text: 'Tulpa之家 · 文章导航', link: '/posts/tulpa-nav' }
        ]
      },
      {
        text: '心屿手记 · 内容存档',
        collapsed: true,
        items: [
          { text: '分区首页', link: '/posts/xinyu/' },
          {
            text: '从零开始（17 章指南）',
            collapsed: true,
            items: [
              { text: '从零开始 · 导读', link: '/posts/xinyu/guide/' },
              {
                text: '开始之前',
                collapsed: true,
                items: [
                  { text: '做出决定：这不是一场游戏', link: '/posts/xinyu/guide/01-做出决定-这不是一场游戏' },
                  { text: '创造前的准备清单', link: '/posts/xinyu/guide/02-创造前的准备清单' },
                  { text: '认识 Tulpa：定义、原理与边界', link: '/posts/xinyu/guide/03-认识-Tulpa-定义-原理与边界' },
                  { text: '记录、节奏与里程碑', link: '/posts/xinyu/guide/04-记录-节奏与里程碑' },
                ]
              },
              {
                text: '从零创造',
                collapsed: true,
                items: [
                  { text: '第 1 步：人格设定', link: '/posts/xinyu/guide/05-第-1-步-人格设定' },
                  { text: '第 2 步：叙述与被动塑造', link: '/posts/xinyu/guide/06-第-2-步-叙述与被动塑造' },
                  { text: '第 3 步：形象描绘', link: '/posts/xinyu/guide/07-第-3-步-形象描绘' },
                  { text: '第 4 步：幻境与静心', link: '/posts/xinyu/guide/08-第-4-步-幻境与静心' },
                  { text: '第 5 步：成声与对话', link: '/posts/xinyu/guide/09-第-5-步-成声与对话' },
                  { text: '第 6 步：独立性与偏离', link: '/posts/xinyu/guide/10-第-6-步-独立性与偏离' },
                  { text: '把相处放进日常', link: '/posts/xinyu/guide/11-把相处放进日常' },
                ]
              },
              {
                text: '进阶与安全',
                collapsed: true,
                items: [
                  { text: '投影：五感训练', link: '/posts/xinyu/guide/12-投影-五感训练' },
                  { text: '附体：协商与信任', link: '/posts/xinyu/guide/13-附体-协商与信任' },
                  { text: '交换：完整的前台转移', link: '/posts/xinyu/guide/14-交换-完整的前台转移' },
                  { text: '平衡现实生活', link: '/posts/xinyu/guide/15-平衡现实生活' },
                  { text: '风险信号、接地与求助', link: '/posts/xinyu/guide/16-风险信号-接地与求助' },
                  { text: '常见问题与长期维护', link: '/posts/xinyu/guide/17-常见问题与长期维护' },
                ]
              },
            ]
          },
          {
            text: '了解 · 文章（13 篇）',
            collapsed: true,
            items: [
              { text: '文章 · 导读', link: '/posts/xinyu/articles/' },
              { text: '主动与被动：把相处放进日常', link: '/posts/xinyu/articles/active-passive' },
              { text: '平衡现实生活：别让幻境替你去生活', link: '/posts/xinyu/articles/balance-life' },
              { text: '偏离：当 TA 不再完全符合你的设定', link: '/posts/xinyu/articles/deviation' },
              { text: '写下第一篇手记', link: '/posts/xinyu/articles/first-journal' },
              { text: '第一次相处，从五分钟开始', link: '/posts/xinyu/articles/first-session' },
              { text: '投射与切换：进阶练习的边界', link: '/posts/xinyu/articles/imposition-switching' },
              { text: 'Tulpa、DID 与“幻听”不是一回事', link: '/posts/xinyu/articles/misconceptions' },
              { text: '附体与交换：信任之前，先约定安全', link: '/posts/xinyu/articles/possession-safety' },
              { text: 'T 语：听得见之前，先学会感受', link: '/posts/xinyu/articles/tulpish' },
              { text: '成声需要时间：如何面对“听不见”', link: '/posts/xinyu/articles/vocality' },
              { text: 'Tulpa 是什么？先放下“真假”的问题', link: '/posts/xinyu/articles/what-is-tulpa' },
              { text: '坚持不下去的时候', link: '/posts/xinyu/articles/when-hard' },
              { text: '幻境不是逃避：给关系一个可以回去的地方', link: '/posts/xinyu/articles/wonderland' },
            ]
          },
          {
            text: '了解 · 概念（24 条）',
            collapsed: true,
            items: [
              { text: '概念 · 导读', link: '/posts/xinyu/concepts/' },
              { text: '全部词条（单页）', link: '/posts/xinyu/concepts/all' },
            ]
          },
        ]
      },
      {
        text: 'Tulpa之家 · 离线存档',
        collapsed: true,
        items: [
          { text: '分区首页', link: '/posts/tulpa-offline/' },
          { text: '如何更新离线内容', link: '/posts/tulpa-offline/how-to-update.html' },
          { text: '进入完整离线站', link: '/tulpa-offline/index.html', target: '_blank' },
          { text: '全文检索', link: '/tulpa-offline/search.html', target: '_blank' },
          {
            text: '分类（11）',
            collapsed: true,
            items: [
                  { text: 'Tulpa 教程（42）', link: '/tulpa-offline/guide.html', target: '_blank' },
                  { text: '入门 / 普及类（31）', link: '/tulpa-offline/cat-intro.html', target: '_blank' },
                  { text: '杂谈（23）', link: '/tulpa-offline/cat-zatan.html', target: '_blank' },
                  { text: '附体 / 交换类（12）', link: '/tulpa-offline/cat-possession.html', target: '_blank' },
                  { text: '其他教程（11）', link: '/tulpa-offline/cat-others.html', target: '_blank' },
                  { text: '叙述 / 对话类（9）', link: '/tulpa-offline/cat-narration.html', target: '_blank' },
                  { text: '描绘 / 投影类（9）', link: '/tulpa-offline/cat-visualization.html', target: '_blank' },
                  { text: 'Tulpa 花名册（3）', link: '/tulpa-offline/cat-tupper.html', target: '_blank' },
                  { text: '不知道看哪个就请点这里（3）', link: '/tulpa-offline/cat-web-guide.html', target: '_blank' },
                  { text: '论文文献（3）', link: '/tulpa-offline/cat-thesis.html', target: '_blank' },
                  { text: '归档（1）', link: '/tulpa-offline/cat-archived.html', target: '_blank' },
            ]
          },
          { text: '恢复网站说明', link: '/tulpa-offline/deploy-help.html', target: '_blank' }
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
