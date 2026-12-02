---
layout: home

hero:
  name: "我的博客"
  text: "记录 · 思考 · 分享"
---

<div style="width:100vw;max-width:100vw;position:relative;left:50%;transform:translateX(-50%);padding:0 16px 48px;box-sizing:border-box">
  <div style="border:1px solid var(--vp-c-brand-1);background:var(--vp-c-bg-soft);border-radius:14px;padding:22px 22px 20px;margin-bottom:18px;box-shadow:0 2px 14px rgba(79,70,229,.10)">
    <div style="display:flex;align-items:center;gap:9px;margin-bottom:13px">
      <span style="display:inline-flex;align-items:center;justify-content:center;width:26px;height:26px;border-radius:7px;background:var(--vp-c-brand-1);color:#fff;font-size:14px;font-weight:700;line-height:1">码</span>
      <span style="font-size:18px;font-weight:700;color:var(--vp-c-brand-1)">一键复制</span>
    </div>
    <div id="copycode" style="font-family:Consolas,Monaco,Menlo,monospace;font-size:15px;line-height:1.7;color:var(--vp-c-text-1);background:var(--vp-c-bg);border:1px dashed var(--vp-c-divider);border-radius:8px;padding:12px 14px;word-break:break-all;user-select:all;-webkit-user-select:all">iA1XsmyK4gNeaFQsvRPViC8o6VR2NeqKUqtYM7oCW0h2L2BPy2MOnzpugZQzIiipFuaILGNKK2PdQDbKBv1j9RtOdfQyetwjELXyJXuz2Ng6TvDJSgEGqkwgGpgJixTD</div>
    <button onclick="var k=document.getElementById('copycode').textContent.trim();function ok(s){this.textContent=s;var b=this;setTimeout(function(){b.textContent='复制'},2000)}if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(k).then(function(){ok.call(document.getElementById('copybtn'),'已复制 ✓')},function(){document.getElementById('copybtn').textContent='复制失败，请手动选择'})}else{var t=document.createElement('textarea');t.value=k;t.style.position='fixed';document.body.appendChild(t);t.select();try{document.execCommand('copy');ok.call(document.getElementById('copybtn'),'已复制 ✓')}catch(e){document.getElementById('copybtn').textContent='请手动选择复制'}document.body.removeChild(t)}" id="copybtn" style="margin-top:14px;background:var(--vp-c-brand-1);color:#fff;border:0;border-radius:8px;padding:10px 26px;font-size:15px;font-weight:700;cursor:pointer">复制</button>
    <span style="margin-left:12px;font-size:13px;color:var(--vp-c-text-3)">点击按钮即可复制上方内容</span>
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
