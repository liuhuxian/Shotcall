#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""N001 E2E：临时项目 + fake 首帧/视频 + Playwright；真实项目只读。"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.request
from pathlib import Path

REAL = Path(os.environ.get("SHOTCALL_REAL_PROJECT", "/users/huxian/short_v/有谁共鸣2"))
HERE = Path(__file__).resolve().parent
P = Path(tempfile.mkdtemp(prefix="n001-e2e-"))


def _copy_tree(rel):
    src, dst = REAL / rel, P / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        shutil.copytree(src, dst)
    else:
        shutil.copy2(src, dst)


for rel in ("05-正式剧本", "08-镜头规划/N001",
            "09-镜头与视频提示词/视频提示词/N001", "00-项目管理",
            "07-图像资产/资产绑定"):
    _copy_tree(rel)
shutil.copy2(REAL / "07-图像资产/assets-v040.md", P / "07-图像资产/assets-v040.md")
(P / "制作运行").mkdir(parents=True, exist_ok=True)
for name in ("候选图片", "角色音色"):
    src = REAL / "07-图像资产" / name
    dst = P / "07-图像资产" / name
    if src.is_dir():
        dst.mkdir(parents=True, exist_ok=True)
        for f in src.rglob("*"):
            if not f.is_file():
                continue
            rel = f.relative_to(src)
            out = dst / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(f, out)          # 硬链接：路径在临时项目内，内容只读
            except OSError:
                shutil.copy2(f, out)
# 旧档 3 张，证明“可见但不自动采用”
old = P / "制作运行/首帧候选/N001/SH001"
old.mkdir(parents=True, exist_ok=True)
for i, f in enumerate(sorted((REAL / "制作运行/首帧候选/N001/SH001").glob("*.png"))[:3]):
    shutil.copy2(f, old / f"old{i}.png")

os.environ["WORKBENCH_PROJECT"] = str(P)
os.environ["WORKBENCH_STATE"] = str(P / "制作运行")
os.environ["SHOTCALL_VJOBS_FILE"] = str(P / "run/vjobs.json")
os.environ["SHOTCALL_IMGJOBS_FILE"] = str(P / "run/imgjobs.json")
os.environ["SHOTCALL_NO_BACKGROUND"] = "1"
os.environ["SHOTCALL_AGENT_AUTORUN"] = "0"

import approvals
import assetneeds
import firstframe
import gate
import server

server.PROJECT = P
prompt_rel = "09-镜头与视频提示词/视频提示词/N001/minimax-h3-v002.md"
approvals.append(P, "file", prompt_rel, "pass", path=prompt_rel)
ev = gate.scene_evidence(P, "N001")
approvals.append(P, "scene", "scene:N001", "pass", path=ev["script"]["path"],
                 evidence=ev, scope={"scene": "N001"})
shot_ev = gate.shot_evidence(P, "N001")
approvals.append(P, "shot", "shot:N001/SC01-S020", "revise",
                 path=shot_ev["storyboard"]["path"], evidence=shot_ev,
                 scope={"scene": "N001", "shot": "SC01-S020"})

# 真实 N001 还有 AN03 待补；E2E 只绕过“补图/09 待补”，不绕过场次/镜头 gate。
server._pending_gate = lambda scene, units: ([], [x["unit"]["id"] for x in units])
assetneeds.prompt_block_check = lambda project, scene: {"ok": True}

def fake_ff(project, ep, items, out_root=None):
    d = P / "制作运行/首帧候选/N001/SC01-S010"
    d.mkdir(parents=True, exist_ok=True)
    src = next(iter((REAL / "制作运行/首帧候选/N001/SH001").glob("*.png")))
    shutil.copy2(src, d / "e2e.png")
    return {"jobs": ["TEST-FF-1"], "batch": "TEST-FF"}

def fake_vid(project, scene, units, **kw):
    return {"jobs": ["TEST-VID-1"], "batch": "TEST-VID"}

server.imgjobs.submit_batch = fake_ff
server.vjobs.submit = fake_vid

srv = __import__("http.server", fromlist=["ThreadingHTTPServer"]).ThreadingHTTPServer(
    ("127.0.0.1", 0), server.Handler)
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
port = srv.server_address[1]
base = f"http://127.0.0.1:{port}"


def _snap():
    out = {}
    roots = [REAL / "05-正式剧本", REAL / "08-镜头规划/N001",
             REAL / "09-镜头与视频提示词/视频提示词/N001",
             REAL / "00-项目管理/artifact-state.json",
             REAL / "制作运行/approvals.jsonl",
             REAL / "制作运行/decisions.jsonl",
             REAL / "制作运行/首帧采用.jsonl",
             REAL / "制作运行/首帧候选",
             REAL / "09-镜头与视频提示词/生成结果",
             REAL / "07-图像资产"]
    for root in roots:
        if root.is_file():
            files = [root]
        elif root.is_dir():
            files = [f for f in root.rglob("*") if f.is_file()]
        else:
            continue
        for f in files:
            rel = str(f.relative_to(REAL))
            if rel.startswith("07-图像资产/"):
                st = f.stat()
                out[rel] = f"{st.st_size}:{int(st.st_mtime)}"   # 07 只比元数据
                continue
            h = hashlib.sha256()
            with open(f, "rb") as fh:
                for c in iter(lambda: fh.read(1 << 20), b""):
                    h.update(c)
            out[rel] = h.hexdigest()
    return out


def _find_pw():
    if os.environ.get("PW_CORE"):
        return os.environ["PW_CORE"]
    hits = sorted(Path.home().glob(".npm/_npx/*/node_modules/playwright-core"))
    return str(hits[-1]) if hits else ""


def _find_chromium():
    if os.environ.get("PW_CHROMIUM"):
        return os.environ["PW_CHROMIUM"]
    hits = sorted(Path.home().glob(".cache/ms-playwright/chromium_headless_shell-*/chrome-linux/headless_shell"))
    return str(hits[-1]) if hits else ""


before = _snap()
env = dict(os.environ, BASE_URL=base, E2E_PROJECT=str(P),
           PW_CORE=_find_pw(), PW_CHROMIUM=_find_chromium())
r = None
try:
    try:
        r = subprocess.run(["node", str(HERE / "e2e_n001.js")], env=env,
                           capture_output=True, text=True, timeout=180)
        print(r.stdout[-4000:])
        if r.stderr:
            print(r.stderr[-4000:], file=sys.stderr)
    finally:
        after = _snap()
        changed = [k for k in sorted(set(before) | set(after)) if before.get(k) != after.get(k)]
        assert not changed, f"真实项目被改动：{changed[:5]}"
        srv.shutdown()
    assert r is not None and r.returncode == 0, f"e2e node exit {r.returncode if r else '?'}"
    adopted = firstframe.first_for_unit(P, "N001", "SC01-S010")
    assert adopted and (P / adopted).is_file(), f"E2E 采用未进入 first_for_unit：{adopted}"
    print("e2e n001 ok")
finally:
    pass
