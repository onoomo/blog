# -*- coding: utf-8 -*-
"""把 site/ 下的静态文件用 Git Data API 一次性推送到仓库 public/tulpa-offline/。
token 读取顺序：命令行第 1 个参数 > 环境变量 GITHUB_TOKEN > 同目录 token.txt。"""
import os, sys, json, base64, glob, requests

ROOT = os.environ.get("TULPA_TOOL_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_ID = os.environ.get("TULPA_SITE_ID", "tulpa-offline").strip() or "tulpa-offline"
SITE = os.path.join(ROOT, "site", SITE_ID)
OWNER = os.environ.get("GITHUB_OWNER", "onoomo")
REPO = os.environ.get("GITHUB_REPO", "blog")
BRANCH = os.environ.get("GITHUB_BRANCH", "main")
REMOTE_DIR = os.environ.get("REMOTE_DIR", "public/tulpa-offline")
SITE_NAME = os.environ.get("TULPA_SITE_NAME", "Tulpa之家")
MSG = os.environ.get("COMMIT_MSG", "更新 " + SITE_NAME + " 离线存档")
SITES_JSON = os.environ.get("TULPA_SITES_JSON", os.path.join(ROOT, "sites.json"))


def get_token():
    if len(sys.argv) > 1 and sys.argv[1].strip():
        return sys.argv[1].strip()
    if os.environ.get("GITHUB_TOKEN"):
        return os.environ["GITHUB_TOKEN"].strip()
    tf = os.path.join(ROOT, "token.txt")
    if os.path.exists(tf):
        return open(tf, encoding="utf-8").read().strip()
    raise RuntimeError("未找到 GitHub token：请用命令行参数传入，或设置 GITHUB_TOKEN 环境变量，或在工具目录放 token.txt")


T = get_token()
API = "https://api.github.com"
s = requests.Session()
s.headers.update({"Authorization": "Bearer " + T,
                  "Accept": "application/vnd.github+json",
                  "X-GitHub-Api-Version": "2022-11-28"})


def req(method, path, **kw):
    r = s.request(method, API + path, timeout=120, **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {path} -> {r.status_code}: {r.text[:300]}")
    return r.json()


MARK_START = "      // === OFFLINE SITES START ==="
MARK_END = "      // === OFFLINE SITES END ==="


def build_nav_block():
    """根据 sites.json 生成导航条目（放在"关于"上方）。"""
    sites = []
    try:
        cfg = json.load(open(SITES_JSON, encoding="utf-8"))
        sites = list(cfg.get("sites", {}).values())
    except Exception:
        pass
    if not sites:
        sites = [{"name": SITE_NAME, "nav_link": "/" + SITE_ID + "/index.html"}]
    out = [MARK_START]
    for s in sites:
        name = str(s.get("name", "离线站")).replace("'", "\\'")
        link = str(s.get("nav_link", "/%s/index.html" % SITE_ID))
        # 静态离线站入口新窗口打开；站内 markdown 分区链接保持原窗口
        target = ", target: '_blank'" if link.endswith(".html") else ""
        out.append("      { text: '%s', link: '%s'%s }," % (name, link, target))
    out.append(MARK_END)
    return "\n".join(out)


def sync_nav(current_sha):
    """把导航块写入 config.mts 并提交；找不到标记则跳过（不破坏站点）。"""
    cfg_path = ".vitepress/config.mts"
    try:
        f = req("GET", f"/repos/{OWNER}/{REPO}/contents/{cfg_path}?ref={BRANCH}")
        content = base64.b64decode(f["content"]).decode("utf-8")
    except Exception as e:
        print("  [导航] 读取 config.mts 失败，跳过:", e, flush=True)
        return False
    if MARK_START not in content or MARK_END not in content:
        print("  [导航] config.mts 未找到标记，跳过同步。", flush=True)
        return False
    i = content.index(MARK_START)
    j = content.index(MARK_END, i) + len(MARK_END)
    block = build_nav_block()
    new_content = content[:i] + block + content[j:]
    if new_content == content:
        print("  [导航] 导航无变化，跳过。", flush=True)
        return False
    # 提交更新后的 config.mts
    upd = req("PUT", f"/repos/{OWNER}/{REPO}/contents/{cfg_path}", json={
        "message": "chore: 同步离线站点导航",
        "content": base64.b64encode(new_content.encode("utf-8")).decode(),
        "sha": f["sha"],
        "branch": BRANCH,
    })
    print("  [导航] 已同步 %d 个站点入口到导航: %s" %
          (len(build_nav_block().splitlines()) - 2, upd.get("commit", {}).get("sha", "")[:12]), flush=True)
    return True

def main():
    # 收集 site/ 下全部文件（HTML + assets + js），保持相对路径
    files = []
    for fp in glob.glob(os.path.join(SITE, "**", "*"), recursive=True):
        if os.path.isfile(fp):
            rel = os.path.relpath(fp, SITE).replace("\\", "/")
            files.append((fp, rel))
    if not files:
        raise RuntimeError("site/ 目录为空，请先生成离线站")
    print(f"待推送 {len(files)} 个文件到 {OWNER}/{REPO}:{REMOTE_DIR}", flush=True)

    base = req("GET", f"/repos/{OWNER}/{REPO}/git/ref/heads/{BRANCH}")["object"]["sha"]
    tree_sha = req("GET", f"/repos/{OWNER}/{REPO}/git/commits/{base}")["tree"]["sha"]

    entries = []
    done = 0
    for fp, rel in files:
        data = open(fp, "rb").read()
        blob = req("POST", f"/repos/{OWNER}/{REPO}/git/blobs",
                   json={"content": base64.b64encode(data).decode(), "encoding": "base64"})
        entries.append({"path": f"{REMOTE_DIR}/{rel}", "mode": "100644", "type": "blob", "sha": blob["sha"]})
        done += 1
        if done % 40 == 0:
            print(f"  blob {done}/{len(files)}", flush=True)

    nt = req("POST", f"/repos/{OWNER}/{REPO}/git/trees",
             json={"base_tree": tree_sha, "tree": entries})
    nc = req("POST", f"/repos/{OWNER}/{REPO}/git/commits",
             json={"message": MSG, "tree": nt["sha"], "parents": [base]})
    req("PATCH", f"/repos/{OWNER}/{REPO}/git/refs/heads/{BRANCH}", json={"sha": nc["sha"]})
    print(f"推送完成: {nc['sha'][:12]}", flush=True)
    # 同步导航到 config.mts（current_sha 用提交后的最新 head）
    try:
        sync_nav(nc["sha"])
    except Exception as e:
        print("  [导航] 同步出错（不影响站点文件）:", e, flush=True)
    print("GitHub Pages 会自动重新部署，约几分钟后生效。", flush=True)


if __name__ == "__main__":
    main()
