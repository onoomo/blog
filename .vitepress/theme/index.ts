import DefaultTheme from 'vitepress/theme'

// 登录保护：口令 SHA-256 = blog2026
const PWD_HASH = '36139b67115ff01f55fe490d297fdd79e1f82068c1fcd684cecdf3d399689a6f'
const STORE_KEY = 'blog_secret_unlocked'

function sha256hex(msg: string): Promise<string> {
  const bytes = new TextEncoder().encode(msg)
  return crypto.subtle.digest('SHA-256', bytes).then((buf) =>
    Array.from(new Uint8Array(buf)).map((b) => ('0' + b.toString(16)).slice(-2)).join('')
  )
}

function showSecret() {
  const lp = document.getElementById('loginPanel')
  const sp = document.getElementById('secretPanel')
  if (lp) lp.style.display = 'none'
  if (sp) sp.style.display = 'block'
  const t = document.getElementById('lockTitle')
  if (t) t.textContent = '密钥已解锁'
}

function init() {
  let unlocked = false
  try { unlocked = localStorage.getItem(STORE_KEY) === '1' } catch (e) {}
  if (unlocked) showSecret()
}

export default {
  extends: DefaultTheme,
  enhanceApp({ router }: any) {
    if (typeof window === 'undefined') return
    ;(window as any).doLogin = function () {
      const input = document.getElementById('pwdInput') as HTMLInputElement
      const msg = document.getElementById('loginMsg')
      const val = (input && input.value) || ''
      if (!val) { if (msg) msg.textContent = '请输入口令'; return }
      sha256hex(val).then((h) => {
        if (h === PWD_HASH) {
          try { localStorage.setItem(STORE_KEY, '1') } catch (e) {}
          if (msg) msg.textContent = ''
          showSecret()
        } else {
          if (msg) msg.textContent = '口令错误，请重试'
          if (input) { input.value = ''; input.focus() }
        }
      })
    }
    ;(window as any).doLogout = function () {
      try { localStorage.removeItem(STORE_KEY) } catch (e) {}
      const lp = document.getElementById('loginPanel')
      const sp = document.getElementById('secretPanel')
      if (sp) sp.style.display = 'none'
      if (lp) lp.style.display = 'block'
      const msg = document.getElementById('loginMsg')
      if (msg) msg.textContent = ''
      const t = document.getElementById('lockTitle')
      if (t) t.textContent = '登录后查看密钥'
    }
    // 路由切换后重新初始化（SPA 换页）
    if (router && router.onAfterRouteChanged) {
      router.onAfterRouteChanged(() => setTimeout(init, 80))
    }
    window.addEventListener('load', init)
    setTimeout(init, 200)
  }
}
