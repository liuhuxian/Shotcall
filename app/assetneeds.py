#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""补素材需求（asset-needs）的解析、决策与核对状态。

08 产出 08-镜头规划/<场>/asset-needs-vNNN.md；这里把它读成结构化记录，
并把作者的决策（采纳/不采纳/改需求，理由可选）与核对勾选存到
制作运行/素材需求.json。只读 md，不改 08 产物。
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

STATE = "制作运行/素材需求.json"
PLAN_DIR = "08-镜头规划"

TYPES = {
    "场景": "scene", "人物": "character", "角色": "character",
    "道具": "prop", "音色": "voice", "声音": "voice",
}


def _cell(row: dict, name: str) -> str:
    if name in row:
        return row[name]
    for k, v in row.items():
        if k.startswith(name):
            return v
    return ""


def parse_file(md_path: Path) -> list:
    """解析需求表：需求编号 | 素材类型 | 缺什么 | 服务哪些镜头或单元 | 继承关系 | 影响。"""
    text = md_path.read_text(encoding="utf-8")
    lines = [l for l in text.splitlines() if l.strip().startswith("|")]
    header, rows = None, []
    for i, line in enumerate(lines):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if any("需求编号" in c for c in cells):
            header = {c: j for j, c in enumerate(cells)}
            for l2 in lines[i + 1:]:
                c2 = [c.strip() for c in l2.strip().strip("|").split("|")]
                if c2 and re.match(r"AN\d+", c2[0] or ""):
                    rows.append({k: (c2[j] if j < len(c2) else "") for k, j in header.items()})
                elif rows:
                    break
            break
    out = []
    for r in rows:
        raw_id = _cell(r, "需求编号").strip()
        m = re.match(r"(AN\d+)\s*(.*)", raw_id)
        if not m:
            continue
        nid, title = m.group(1), m.group(2).strip()
        typ = _cell(r, "素材类型").strip()
        kind = next((v for k, v in TYPES.items() if k in typ), "extra")
        inherit = _cell(r, "需继承").strip() or _cell(r, "继承").strip()
        serves_text = _cell(r, "服务哪些").strip() or _cell(r, "服务").strip()
        serves = re.findall(r"SC\d{2}-S\d{3}|U\d{1,3}", serves_text)
        checks = []
        for seg in re.split(r"[；;。]", inherit):
            seg = seg.strip(" ，,。")
            if len(seg) >= 4 and len(checks) < 8:
                checks.append({"item": seg[:80], "done": False})
        out.append({
            "id": nid, "title": title, "typeRaw": typ, "type": kind,
            "missing": _cell(r, "缺什么").strip(),
            "serves": serves, "servesText": serves_text,
            "inherit": inherit, "impact": _cell(r, "不解决").strip() or _cell(r, "影响").strip(),
            "checks": checks,
        })
    return out


def _latest(project: Path, scene_dir: Path):
    hits = sorted(scene_dir.glob("asset-needs-v*.md"))
    return hits[-1] if hits else None


def scan(project: Path) -> list:
    """扫描所有场次的 asset-needs，返回 [{scene, source, needs}]。"""
    root = project / PLAN_DIR
    out = []
    if not root.is_dir():
        return out
    for d in sorted(root.glob("N[0-9][0-9][0-9]")):
        f = _latest(project, d)
        if not f:
            continue
        out.append({"scene": d.name, "source": str(f.relative_to(project)),
                    "needs": parse_file(f)})
    return out


def load_state(project: Path) -> dict:
    f = project / STATE
    if not f.is_file():
        return {"version": 1, "scenes": {}}
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
        d.setdefault("scenes", {})
        return d
    except Exception:
        return {"version": 1, "scenes": {}}


def save_state(project: Path, data: dict) -> None:
    f = project / STATE
    f.parent.mkdir(parents=True, exist_ok=True)
    data["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    f.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def merged(project: Path) -> list:
    """解析结果 + 作者的决策与勾选。"""
    st = load_state(project)
    out = []
    for scene in scan(project):
        sid = scene["scene"]
        saved = (st["scenes"].get(sid) or {})
        items = []
        for n in scene["needs"]:
            rec = dict(saved.get(n["id"]) or {})
            n2 = dict(n)
            n2["decision"] = rec.get("decision")
            n2["reason"] = rec.get("reason") or ""
            n2["assets"] = rec.get("assets") or []
            n2["status"] = rec.get("status") or ("pending" if not rec.get("decision") else
                                                 ("accepted" if rec.get("decision") in ("accept", "revise") else "rejected"))
            # 勾选状态以保存值为准
            done = {c.get("item"): bool(c.get("done")) for c in (rec.get("checks") or [])}
            for c in n2["checks"]:
                c["done"] = bool(done.get(c["item"]))
            items.append(n2)
        out.append({"scene": sid, "source": scene["source"], "needs": items})
    return out


def decide(project: Path, scene: str, need_id: str, decision: str, reason: str = "",
           assets: list = None) -> dict:
    st = load_state(project)
    rec = st["scenes"].setdefault(scene, {}).setdefault(need_id, {})
    rec["decision"] = decision
    rec["reason"] = reason or ""          # 理由可选
    if assets is not None:
        rec["assets"] = assets
    rec["status"] = {"accept": "accepted", "revise": "accepted", "reject": "rejected"}.get(decision, "pending")
    save_state(project, st)
    return rec


def toggle_check(project: Path, scene: str, need_id: str, item: str, done: bool) -> dict:
    st = load_state(project)
    rec = st["scenes"].setdefault(scene, {}).setdefault(need_id, {})
    checks = rec.setdefault("checks", [])
    for c in checks:
        if c.get("item") == item:
            c["done"] = bool(done)
            break
    else:
        checks.append({"item": item, "done": bool(done)})
    save_state(project, st)
    return rec
