---
layout: home

hero:
  name: "我的博客"
  text: "记录 · 思考 · 分享"
---

  <div style="width:100vw;max-width:100vw;position:relative;left:50%;transform:translateX(-50%);padding:0 16px 48px;box-sizing:border-box">
  <!-- 登录保护：密钥卡片需正确口令才可见 -->
  <div id="lockWrap" style="border:1px solid var(--vp-c-divider);background:var(--vp-c-bg-soft);border-radius:14px;padding:26px 22px;margin-bottom:18px">
    <div style="display:flex;align-items:center;gap:9px;margin-bottom:14px">
      <span style="display:inline-flex;align-items:center;justify-content:center;width:26px;height:26px;border-radius:7px;background:var(--vp-c-brand-1);color:#fff;font-size:15px;line-height:1">锁</span>
      <span id="lockTitle" style="font-size:18px;font-weight:700;color:var(--vp-c-text-1)">登录后查看密钥</span>
    </div>
    <div id="loginPanel">
      <div style="font-size:14px;color:var(--vp-c-text-2);margin-bottom:12px">本内容受保护，请输入口令后查看。</div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
        <input id="pwdInput" type="password" placeholder="输入口令" onkeydown="if(event.key==='Enter'){doLogin()}" style="flex:1;min-width:180px;font-size:15px;padding:10px 12px;border:1px solid var(--vp-c-divider);border-radius:8px;background:var(--vp-c-bg);color:var(--vp-c-text-1);outline:none">
        <button onclick="doLogin()" style="background:var(--vp-c-brand-1);color:#fff;border:0;border-radius:8px;padding:11px 24px;font-size:15px;font-weight:700;cursor:pointer">登录</button>
      </div>
      <div id="loginMsg" style="font-size:13px;color:#dc2626;margin-top:10px;min-height:18px"></div>
    </div>
    <div id="secretPanel" style="display:none">
      <div style="display:flex;align-items:center;gap:9px;margin-bottom:13px">
        <span style="display:inline-flex;align-items:center;justify-content:center;width:26px;height:26px;border-radius:7px;background:var(--vp-c-brand-1);color:#fff;font-size:14px;font-weight:700;line-height:1">码</span>
        <span style="font-size:18px;font-weight:700;color:var(--vp-c-brand-1)">一键复制</span>
      </div>
      <div id="copycode" style="font-family:Consolas,Monaco,Menlo,monospace;font-size:15px;line-height:1.7;color:var(--vp-c-text-1);background:var(--vp-c-bg);border:1px dashed var(--vp-c-divider);border-radius:8px;padding:12px 14px;word-break:break-all;user-select:all;-webkit-user-select:all">dT8Jnz0Q70YPDNbsziAIWpXaGo4Mna5UkPeaV31ybGEqs0Jhlugd3Obvkdk7srEwGPRIeLi4S88RlyVjTccZwlTdz1DwGz9ddpgHEm3ShxwiF0LLA40SLVK2nKt7QMVz</div>
      <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-top:14px">
        <button onclick="var k=document.getElementById('copycode').textContent.trim();function ok(s){this.textContent=s;var b=this;setTimeout(function(){b.textContent='复制'},2000)}if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(k).then(function(){ok.call(document.getElementById('copybtn'),'已复制 ✓')},function(){document.getElementById('copybtn').textContent='复制失败，请手动选择'})}else{var t=document.createElement('textarea');t.value=k;t.style.position='fixed';document.body.appendChild(t);t.select();try{document.execCommand('copy');ok.call(document.getElementById('copybtn'),'已复制 ✓')}catch(e){document.getElementById('copybtn').textContent='请手动选择复制'}document.body.removeChild(t)}" id="copybtn" style="background:var(--vp-c-brand-1);color:#fff;border:0;border-radius:8px;padding:10px 26px;font-size:15px;font-weight:700;cursor:pointer">复制</button>
        <button onclick="doLogout()" style="background:transparent;color:var(--vp-c-text-3);border:1px solid var(--vp-c-divider);border-radius:8px;padding:9px 18px;font-size:13px;cursor:pointer">退出登录</button>
        <span style="font-size:13px;color:var(--vp-c-text-3)">点击按钮即可复制上方内容</span>
      </div>
    </div>
  </div>


  <a href="/blog/tulpa-offline/post-2163.html" target="_blank" style="display:block;text-decoration:none;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg-soft);border-radius:12px;padding:26px 22px;margin-bottom:16px;color:var(--vp-c-text-1)">
    <div style="font-size:28px;font-weight:600;line-height:1.5;color:var(--vp-c-brand-1);margin-bottom:16px">Tulpamancy新手指南：用“默认”实现去焦虑化</div>
    <div style="border-top:1px solid var(--vp-c-divider);padding-top:12px;font-size:19px;color:var(--vp-c-text-2);line-height:1.9">
      <div>发表于：2026-11-29</div>
      <div>分类：入门 / 普及类, 叙述 / 对话类</div>
    </div>
  </a>

  <a href="/blog/tulpa-offline/post-2148.html" target="_blank" style="display:block;text-decoration:none;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg-soft);border-radius:12px;padding:26px 22px;margin-bottom:16px;color:var(--vp-c-text-1)">
    <div style="font-size:28px;font-weight:600;line-height:1.5;color:var(--vp-c-brand-1);margin-bottom:16px">Tulpa发展标准简易化：3+2模型</div>
    <div style="border-top:1px solid var(--vp-c-divider);padding-top:12px;font-size:19px;color:var(--vp-c-text-2);line-height:1.9">
      <div>发表于：2026-10-28</div>
      <div>分类：其他教程</div>
    </div>
  </a>
</div>

  <script>
  if (typeof window !== 'undefined') {
    (function () {
      var PWD_HASH = '36139b67115ff01f55fe490d297fdd79e1f82068c1fcd684cecdf3d399689a6f';
      var STORE_KEY = 'blog_secret_unlocked';

      function sha256hex(msg) {
        var bytes = new TextEncoder().encode(msg);
        return crypto.subtle.digest('SHA-256', bytes).then(function (buf) {
          return Array.prototype.map.call(new Uint8Array(buf), function (b) {
            return ('0' + b.toString(16)).slice(-2);
          }).join('');
        });
      }

      function showSecret() {
        var lp = document.getElementById('loginPanel');
        var sp = document.getElementById('secretPanel');
        if (lp) lp.style.display = 'none';
        if (sp) sp.style.display = 'block';
        var t = document.getElementById('lockTitle');
        if (t) t.textContent = '密钥已解锁';
      }

      window.doLogin = function () {
        var input = document.getElementById('pwdInput');
        var msg = document.getElementById('loginMsg');
        var val = (input && input.value) || '';
        if (!val) { if (msg) msg.textContent = '请输入口令'; return; }
        sha256hex(val).then(function (h) {
          if (h === PWD_HASH) {
            try { localStorage.setItem(STORE_KEY, '1'); } catch (e) {}
            if (msg) msg.textContent = '';
            showSecret();
          } else {
            if (msg) msg.textContent = '口令错误，请重试';
            if (input) { input.value = ''; input.focus(); }
          }
        });
      };

      window.doLogout = function () {
        try { localStorage.removeItem(STORE_KEY); } catch (e) {}
        var lp = document.getElementById('loginPanel');
        var sp = document.getElementById('secretPanel');
        if (sp) sp.style.display = 'none';
        if (lp) lp.style.display = 'block';
        var msg = document.getElementById('loginMsg');
        if (msg) msg.textContent = '';
        var t = document.getElementById('lockTitle');
        if (t) t.textContent = '登录后查看密钥';
      };

      function init() {
        var unlocked = false;
        try { unlocked = localStorage.getItem(STORE_KEY) === '1'; } catch (e) {}
        if (unlocked) showSecret();
      }

      if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
      } else {
        init();
      }
      // VitePress 客户端换页后重新判断
      window.addEventListener('load', init);
    })();
  }
  </script>
