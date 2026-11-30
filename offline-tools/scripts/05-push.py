# -*- coding: utf-8 -*-
"""把 site/ 下的静态文件用 Git Data API 一次性推送到仓库 public/tulpa-offline/。
token 读取顺序：命令行第 1 个参数 > 环境变量 GITHUB_TOKEN > 同目录 token.txt。"""
import os, sys, base64, glob, requests

ROOT = os.environ.get("TULPA_TOOL_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
OWNER = os.environ.get("GITHUB_OWNER", "onoomo")
REPO = os.environ.get("GITHUB_REPO", "blog")
BRANCH = os.environ.get("GITHUB_BRANCH", "main")
REMOTE_DIR = os.environ.get("REMOTE_DIR", "public/tulpa-offline")
MSG = os.environ.get("COMMIT_MSG", "更新 Tulpa之家离线存档")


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
    print("GitHub Pages 会自动重新部署，约几分钟后生效。", flush=True)


if __name__ == "__main__":
    main()
