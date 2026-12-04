#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""N001 server API：scenes/units/gate/approval/submit/firstframe 的集成测试。

全部在临时项目 + 随机端口；真实 05/08/09 与 approvals 只读。
"""
import json
import os
import shutil
import tempfile
import threading
import urllib.error
from unittest import mock
import urllib.request
from pathlib import Path

REAL = Path(os.environ.get("SHOTCALL_REAL_PROJECT", "/users/huxian/short_v/有谁共鸣2"))

P = Path(tempfile.mkdtemp(prefix="n001-api-"))
for rel in ("05-正式剧本", "08-镜头规划/N001",
            "09-镜头与视频提示词/视频提示词/N001",
            "00-项目管理", "07-图像资产/资产绑定"):
    src = REAL / rel
    dst = P / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        shutil.copytree(src, dst)
    else:
        shutil.copy2(src, dst)
shutil.copy2(REAL / "07-图像资产/assets-v040.md", P / "07-图像资产/assets-v040.md")
(P / "制作运行").mkdir(parents=True, exist_ok=True)
for name in ("候选图片", "角色音色"):
    src = REAL / "07-图像资产" / name
    if src.exists():
        os.symlink(src, P / "07-图像资产" / name)

os.environ["WORKBENCH_PROJECT"] = str(P)
os.environ["WORKBENCH_STATE"] = str(P / "制作运行")
os.environ["SHOTCALL_VJOBS_FILE"] = str(P / "run/vjobs.json")
os.environ["SHOTCALL_IMGJOBS_FILE"] = str(P / "run/imgjobs.json")
os.environ["SHOTCALL_NO_BACKGROUND"] = "1"
os.environ["SHOTCALL_AGENT_AUTORUN"] = "0"

import approvals
import gate
import server

server.PROJECT = P
prompt_rel = "09-镜头与视频提示词/视频提示词/N001/minimax-h3-v002.md"
approvals.append(P, "file", prompt_rel, "pass", path=prompt_rel)
ev = gate.scene_evidence(P, "N001")
approvals.append(P, "scene", "scene:N001", "pass", path=ev["script"]["path"],
                 evidence=ev, scope={"scene": "N001"})

srv = __import__("http.server", fromlist=["ThreadingHTTPServer"]).ThreadingHTTPServer(
    ("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{srv.server_address[1]}"


def req(method, path, body=None):
    data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data,
                               headers={"Content-Type": "application/json"} if data else {},
                               method=method)
    try:
        with urllib.request.urlopen(r, timeout=30) as x:
            return x.status, json.loads(x.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


# 1) scenes 带 reviewState/acting
st, j = req("GET", "/api/scenes")
assert st == 200, (st, j)
n1 = next(x for x in j["scenes"] if x["id"] == "N001")
assert n1.get("reviewState", {}).get("status") == "pass", n1
assert n1.get("acting", {}).get("version", "").startswith("v"), n1.get("acting")

# 2) units 5 个，U005 覆盖 S065/S070
st, j = req("GET", "/api/scenes/units?scene=N001")
assert st == 200, (st, j)
assert len(j["units"]) == 5, j
u5 = [u for u in j["units"] if u["id"] == "U005"][0]
assert "SC01-S065" in u5["shots"] and "SC01-S070" in u5["shots"], u5

# 3) evidence
st, j = req("GET", "/api/scene/review-evidence?scene=N001")
assert st == 200 and all(k in j for k in ("script", "acting", "shotPlan", "units")), j

# 4) shot revise -> U004 red, U001 amber
st, j = req("POST", "/api/approval", {
    "kind": "shot", "target": "shot:N001/SC01-S020", "verdict": "revise",
    "path": "08-镜头规划/N001/storyboard-v004.md",
    "scope": {"scene": "N001", "shot": "SC01-S020"}})
assert st == 200 and j["record"].get("evidence"), j
st, j = req("GET", "/api/gate/status?scene=N001&units=U001,U002")
assert st == 200, (st, j)
by = {u["unit"]: u for u in j["units"]}
assert by["U002"]["level"] == "red" and by["U002"]["ok"] is False, by
assert by["U001"]["level"] == "amber" and by["U001"]["ok"] is True, by

# 5) _generation_gate 必须点名 S020/U002；API 提交被拦
g = server._generation_gate("N001", [{"unit": {
    "id": "U002", "source": prompt_rel.split("/")[-1],
    "shots": "SC01-S020", "refs": []}}], prompt_rel)
assert not g["ok"], g
assert "SC01-S020" in " ".join(g["missing"]) and "U002" in " ".join(g["missing"]), g

def _no_submit(*a, **k):
    raise AssertionError("gate 未拦住，测试禁止真实提交")
server.vjobs.submit = _no_submit
st, j = req("POST", "/api/gen/submit", {
    "scene": "N001", "units": [{"id": "U002", "count": 1, "chain": False}],
    "steps": 20, "size": "1344x768"})
assert st == 400, (st, j)

# 6) scene revise -> 全红；submit U001 400
st, j = req("POST", "/api/approval", {
    "kind": "scene", "target": "scene:N001", "verdict": "revise",
    "path": "05-正式剧本/screenplay-v001.md", "scope": {"scene": "N001"}})
assert st == 200, (st, j)
st, j = req("GET", "/api/gate/status?scene=N001&units=U001")
assert st == 200 and j["scene"]["status"] == "revise", j
import assetneeds as _an
with mock.patch.object(server, "_pending_gate", lambda scene, units: ([], [x["unit"]["id"] for x in units])), \
     mock.patch.object(_an, "prompt_block_check", lambda project, scene: {"ok": True}):
    st, j = req("POST", "/api/gen/submit", {
        "scene": "N001", "units": [{"id": "U001", "count": 1, "chain": False}],
        "steps": 20, "size": "1344x768"})
assert st == 400 and "场次" in j.get("error", ""), j

# 7) 场次 pass + 只提交 U001 -> 200（fake，不碰 GPU）
st, j = req("POST", "/api/approval", {
    "kind": "scene", "target": "scene:N001", "verdict": "pass",
    "path": "05-正式剧本/screenplay-v001.md", "scope": {"scene": "N001"}})
assert st == 200, (st, j)
calls = []
server.vjobs.submit = lambda project, scene, units, **kw: calls.append((scene, units)) or {
    "jobs": ["TEST-VID-1"], "batch": "TEST-VID"}
# 真实 N001 还有 AN03 待补；正路径测试只绕过“补图待办/09 待补”，
# 不绕过场次/镜头 gate。
import assetneeds
with mock.patch.object(server, "_pending_gate", lambda scene, units: ([], [x["unit"]["id"] for x in units])), \
     mock.patch.object(assetneeds, "prompt_block_check", lambda project, scene: {"ok": True}):
    st, j = req("POST", "/api/gen/submit", {
        "scene": "N001", "units": [{"id": "U001", "count": 1, "chain": False}],
        "steps": 20, "size": "1344x768"})
assert st == 200, (st, j)
assert calls and calls[0][0] == "N001", calls

# 8) firstframe SC 通过参数校验；SH 拒绝
server.imgjobs.submit_batch = lambda *a, **k: {"jobs": ["TEST-FF"], "batch": "TEST-FF"}
st, j = req("POST", "/api/firstframe/generate", {
    "scene": "N001", "shot": "SC01-S010", "prompt": "x"})
assert st == 200, (st, j)
st, j = req("POST", "/api/firstframe/generate", {
    "scene": "N001", "shot": "SH001", "prompt": "x"})
assert st == 400 and "非法" in j.get("error", ""), (st, j)

print("director-api ok")
srv.shutdown()
