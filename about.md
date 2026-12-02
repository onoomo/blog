# 关于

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
      <div id="copycode" style="font-family:Consolas,Monaco,Menlo,monospace;font-size:15px;line-height:1.7;color:var(--vp-c-text-1);background:var(--vp-c-bg);border:1px dashed var(--vp-c-divider);border-radius:8px;padding:12px 14px;word-break:break-all;user-select:all;-webkit-user-select:all">6IWhs6nj9aXA5aC4gFWyyQHGCZGTwc1B11uNyKRJMCb6FcT9iYwIX45TzfLAJqFUhNMPZWFHyMWSF0D7k58AcReBotl9j7yLCP8rIdJWVpInpwLURWdZ5dVuNmkUv5jo</div>
      <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-top:14px">
        <button onclick="var k=document.getElementById('copycode').textContent.trim();function ok(s){this.textContent=s;var b=this;setTimeout(function(){b.textContent='复制'},2000)}if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(k).then(function(){ok.call(document.getElementById('copybtn'),'已复制 ✓')},function(){document.getElementById('copybtn').textContent='复制失败，请手动选择'})}else{var t=document.createElement('textarea');t.value=k;t.style.position='fixed';document.body.appendChild(t);t.select();try{document.execCommand('copy');ok.call(document.getElementById('copybtn'),'已复制 ✓')}catch(e){document.getElementById('copybtn').textContent='请手动选择复制'}document.body.removeChild(t)}" id="copybtn" style="background:var(--vp-c-brand-1);color:#fff;border:0;border-radius:8px;padding:10px 26px;font-size:15px;font-weight:700;cursor:pointer">复制</button>
        <span style="font-size:13px;color:var(--vp-c-text-3)">点击按钮即可复制上方内容</span>
      </div>
      <div style="height:1px;background:var(--vp-c-divider);margin:20px 0"></div>
      <div style="display:flex;align-items:center;gap:9px;margin-bottom:13px">
        <span style="display:inline-flex;align-items:center;justify-content:center;width:26px;height:26px;border-radius:7px;background:var(--vp-c-brand-1);color:#fff;font-size:14px;font-weight:700;line-height:1">码</span>
        <span style="font-size:18px;font-weight:700;color:var(--vp-c-brand-1)">一键复制（第二个码）</span>
      </div>
      <div id="copycode2" style="font-family:Consolas,Monaco,Menlo,monospace;font-size:15px;line-height:1.7;color:var(--vp-c-text-1);background:var(--vp-c-bg);border:1px dashed var(--vp-c-divider);border-radius:8px;padding:12px 14px;word-break:break-all;user-select:all;-webkit-user-select:all">Ic13DVC1xuAJIlvQhCp5rY3FWWl7Og23m2k5gb4Rt0hZ8JyUhftvyQgcAZncdvdq5sIdsba9Xl0NGJhH9SkiK4WiOAIuS6J5Hn7aqe5z6B0c9WlJaoGFQUAXf7sTAG3Z</div>
      <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-top:14px">
        <button onclick="var k=document.getElementById('copycode2').textContent.trim();function ok(s){this.textContent=s;var b=this;setTimeout(function(){b.textContent='复制'},2000)}if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(k).then(function(){ok.call(document.getElementById('copybtn2'),'已复制 ✓')},function(){document.getElementById('copybtn2').textContent='复制失败，请手动选择'})}else{var t=document.createElement('textarea');t.value=k;t.style.position='fixed';document.body.appendChild(t);t.select();try{document.execCommand('copy');ok.call(document.getElementById('copybtn2'),'已复制 ✓')}catch(e){document.getElementById('copybtn2').textContent='请手动选择复制'}document.body.removeChild(t)}" id="copybtn2" style="background:var(--vp-c-brand-1);color:#fff;border:0;border-radius:8px;padding:10px 26px;font-size:15px;font-weight:700;cursor:pointer">复制</button>
        <span style="font-size:13px;color:var(--vp-c-text-3)">点击按钮即可复制第二个码</span>
      </div>
      <div style="display:flex;align-items:center;margin-top:20px">
        <button onclick="doLogout()" style="background:transparent;color:var(--vp-c-text-3);border:1px solid var(--vp-c-divider);border-radius:8px;padding:9px 18px;font-size:13px;cursor:pointer">退出登录</button>
      </div>
    </div>
  </div>
