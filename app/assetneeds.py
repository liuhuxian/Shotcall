# -*- coding: utf-8 -*-
"""补素材需求（asset-needs）：身份、决策、工作单。

设计要点（来自产品审核）：
- 需求的身份是「内容指纹」，不是 AN 编号；编号只是某一版的别名。
- 每条需求记录来源版本与文档 sha；文档一变，旧决定标为过期待复核。
- 采纳是原子动作：生成工作单（资产槽 + 提示词 + 核对项 + 目标单元）。
- 状态由「工作单/绑定/核对/回填」派生，不允许手改完成。
"""
from __future__ import annotations

import hashlib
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

# 生命周期状态（对外只读，由事实派生）
S_PENDING = "待决"
S_HOLD = "暂缓"
S_REVISE = "待修订"
S_MAKE = "待出图"
S_PICK = "待选用"
S_CHECK = "待核对"
S_BACKFILL = "待回填"
S_REPLACE = "待替代"
S_DONE = "已消解"
S_SETTLED = "已裁决"
S_VOID = "已失效"

OPEN_STATES = (S_PENDING, S_HOLD, S_REVISE, S_REPLACE)
DOING_STATES = (S_MAKE, S_PICK, S_CHECK, S_BACKFILL)
FINAL_STATES = (S_DONE, S_SETTLED, S_VOID)


def _cell(row: dict, name: str) -> str:
    if name in row:
        return row[name]
    for k, v in row.items():
        if k.startswith(name):
            return v
    return ""


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _norm(s: str) -> str:
    """指纹用：去掉空白与常见标点差异。"""
    s = re.sub(r"[\s，,。；;：:（）()「」\"'·\-]+", "", s or "")
    return s.lower()


def fingerprint(scene: str, typ: str, title: str, missing: str, serves: str, inherit: str) -> str:
    key = "|".join([scene, typ, _norm(title), _norm(missing)[:40], _norm(serves)[:30], _norm(inherit)[:30]])
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]


def parse_file(md_path: Path) -> list:
    """解析需求：表头行 + 后面的详细卡（描述符/提示词/参考职责）。"""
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

    cards = {}
    for m in re.finditer(r"^## (AN\d+)\s*(.+?)$", text, re.M):
        body = text[m.end(): text.find("\n## ", m.end()) if text.find("\n## ", m.end()) != -1 else len(text)]
        cards[m.group(1)] = {"title": m.group(2).strip(), "body": body.strip()}

    out = []
    for r in rows:
        raw = _cell(r, "需求编号").strip()
        m = re.match(r"(AN\d+)", raw)
        if not m:
            continue
        nid = m.group(1)
        typ_raw = _cell(r, "素材类型").strip()
        typ = next((v for k, v in TYPES.items() if k in typ_raw), "extra")
        missing = _cell(r, "缺什么").strip()
        serves_text = _cell(r, "服务哪些").strip()
        serves = re.findall(r"SC\d{2}-S\d{3}|U\d{1,3}", serves_text)
        inherit = _cell(r, "需继承").strip()
        impact = _cell(r, "不解决").strip()

        card = cards.get(nid) or {}
        detail = card.get("body") or ""
        prompt = ""
        pm = re.search(r"###\s*完整中文生成提示词\s*\n+```prompt\s*\n(.*?)```", detail, re.S)
        if not pm:
            pm = re.search(r"###\s*完整中文生成提示词\s*\n+(.*?)(?=\n### |\Z)", detail, re.S)
        if pm:
            prompt = pm.group(1).strip()
        desc = ""
        dm = re.search(r"###\s*完整描述符\s*\n+(.*?)(?=\n### |\Z)", detail, re.S)
        if dm:
            desc = dm.group(1).strip()
        refs_text = ""
        rm2 = re.search(r"参考职责[:：]\s*(.+?)(?=\n\n|\Z)", detail, re.S)
        if rm2:
            refs_text = rm2.group(1).strip().replace("\n", " ")
        note = ""
        nm2 = re.search(r"^状态[:：]\s*(.+)$", detail, re.M)
        if nm2:
            note = nm2.group(1).strip()

        title = card.get("title") or missing
        out.append({
            "id": nid,
            "fingerprint": fingerprint(md_path.parent.name, typ, title, missing, serves_text, inherit),
            "title": title,
            "type": typ, "typeRaw": typ_raw,
            "missing": missing, "serves": serves, "servesText": serves_text,
            "inherit": inherit, "impact": impact,
            "descriptor": desc, "prompt": prompt,
            "refsText": refs_text, "note": note,
            "checks": _suggest_checks(inherit, impact),
        })
    return out


def _suggest_checks(inherit: str, impact: str) -> list:
    """把「需继承」拆成可勾选项；只用分号/句号切，不按标点碎片化。"""
    out = []
    for seg in re.split(r"[；;。]", inherit or ""):
        seg = seg.strip(" ，,、")
        if 8 <= len(seg) <= 90:
            out.append({"item": seg, "done": False, "must": True})
    if not out and inherit:
        out.append({"item": inherit[:90], "done": False, "must": True})
    return out[:6]


def latest(project: Path, scene_dir: Path):
    hits = sorted(scene_dir.glob("asset-needs-v*.md"))
    return hits[-1] if hits else None


def _ver_of(p: Path) -> str:
    m = re.search(r"-v(\d{3})", p.name)
    return m.group(1) if m else ""


def scan(project: Path) -> list:
    root = project / PLAN_DIR
    out = []
    if not root.is_dir():
        return out
    for d in sorted(root.glob("N[0-9][0-9][0-9]")):
        f = latest(project, d)
        if not f:
            continue
        out.append({"scene": d.name, "source": str(f.relative_to(project)),
                    "version": _ver_of(f), "sha": _sha(f), "needs": parse_file(f)})
    return out


def load_state(project: Path) -> dict:
    f = project / STATE
    if not f.is_file():
        return {"version": 2, "scenes": {}}
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return {"version": 2, "scenes": {}}
    d.setdefault("scenes", {})
    return d


def save_state(project: Path, data: dict) -> None:
    f = project / STATE
    f.parent.mkdir(parents=True, exist_ok=True)
    data["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    f.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def derive_status(rec: dict) -> str:
    """由事实派生状态，不信任手写值。"""
    if rec.get("void"):
        return S_VOID
    slots = rec.get("slots") or []
    if rec.get("decision") == "reject":
        return S_SETTLED if rec.get("replacedBy") else S_REPLACE
    if not slots:
        if rec.get("decision") == "revise":
            return S_REVISE
        if rec.get("hold"):
            return S_HOLD
        return S_PENDING
    if all(s.get("backfilled") for s in slots):
        return S_DONE
    if all(s.get("checked") for s in slots):
        return S_BACKFILL
    if all(s.get("bound") for s in slots):
        return S_CHECK
    if any(s.get("candidates") for s in slots):
        return S_PICK
    return S_MAKE


def merged(project: Path) -> list:
    st = load_state(project)
    out = []
    for sc in scan(project):
        sid = sc["scene"]
        saved = st["scenes"].setdefault(sid, {})
        items = []
        for n in sc["needs"]:
            rec = saved.get(n["fingerprint"])
            if rec is None:
                # 尝试按编号迁移旧记录？不做：编号不可靠，一律从待决开始
                rec = saved.get(n["fingerprint"]) or {}
            n2 = dict(n)
            n2["fp"] = n["fingerprint"]
            n2["aliases"] = [f"{n['id']}@{sc['version']}"]
            n2["decision"] = rec.get("decision")
            n2["reason"] = rec.get("reason") or ""
            n2["hold"] = rec.get("hold") or ""
            n2["replacedBy"] = rec.get("replacedBy") or ""
            n2["slots"] = rec.get("slots") or []
            n2["stale"] = bool(rec) and rec.get("sourceSha") not in (None, sc["sha"])
            done = {c.get("item"): c for c in (rec.get("checks") or [])}
            for c in n2["checks"]:
                if c["item"] in done:
                    c["done"] = bool(done[c["item"]].get("done"))
            n2["status"] = derive_status(rec)
            items.append(n2)
        # 新版不再提出、但旧记录仍开着的：标失效
        stale_keys = [k for k in saved if k not in {n["fingerprint"] for n in sc["needs"]}]
        ghost = [{"fp": k, **v, "ghost": True} for k, v in ((k, saved[k]) for k in stale_keys)]
        for g in ghost:
            g["status"] = S_VOID if not (g.get("slots") or []) else derive_status(g)
        out.append({"scene": sid, "source": sc["source"], "version": sc["version"],
                    "sha": sc["sha"], "needs": items, "ghosts": ghost})
    return out


def _rec(project: Path, scene: str, fp: str, create: bool = True) -> dict:
    st = load_state(project)
    scene_rec = st["scenes"].setdefault(scene, {})
    if create:
        return scene_rec.setdefault(fp, {})
    return scene_rec.get(fp) or {}


DEFAULT_SLOTS = {"scene": 1, "character": 1, "prop": 1, "voice": 1}


def next_asset_id(project: Path, kind: str) -> str:
    """按资产体系前缀分配下一个空号：场景 L、人物 C、道具 P、音色 Cxx-V。"""
    import assetsdb
    used = set()
    try:
        for a in assetsdb.build(project).get("assets") or []:
            used.add(str(a.get("id", "")).split("／")[0])
    except Exception:
        pass
    # 历史版本里出现过的号也不复用（L08/L09 这类撤销过的号会让旧记录混淆）
    for doc in sorted((project / "07-图像资产").glob("assets-v*.md")):
        try:
            txt = doc.read_text(encoding="utf-8")
        except Exception:
            continue
        for m in re.finditer(r"^### ([A-Z]\d{2}(?:[-／][A-Za-z]+)?)｜", txt, re.M):
            used.add(m.group(1).split("／")[0])
        # 机器生成的绑定表里也有资产（新加的 L10-A 就只出现在表里）
        for m in re.finditer(r"^\| ([A-Z]\d{2}(?:-[A-Za-z])?) \|", txt, re.M):
            used.add(m.group(1))
    try:
        for k in (assetsdb.parse_bindings(project) or {}):
            used.add(str(k).split("--")[-1])
    except Exception:
        pass
    for sc in scan(project):
        for n in sc["needs"]:
            for s in (load_state(project)["scenes"].get(sc["scene"], {})
                      .get(n["fingerprint"], {}).get("slots") or []):
                used.add(str(s.get("assetId")))
    prefix = {"scene": "L", "character": "C", "prop": "P", "voice": "C"}.get(kind, "X")
    suffix = "-V" if kind == "voice" else "-A"
    for i in range(1, 100):
        base = f"{prefix}{i:02d}"
        # 同一个号只要被任何状态用过（C06 或 C06-A），就不再拿来做新资产
        if any(u.startswith(base + "-") or u == base for u in used if u):
            continue
        return f"{base}{suffix}"
    return f"{prefix}99{suffix}"


def build_workorder(project: Path, scene: str, fp: str, kind: str,
                    asset_id: str = "", label: str = "", scenes: list = None) -> dict:
    """采纳的原子动作：建槽 + 提示词 + 核对项 + 目标单元。"""
    need = None
    for sc in merged(project):
        if sc["scene"] != scene:
            continue
        for n in sc["needs"]:
            if n["fp"] == fp:
                need = n
                break
    if not need:
        raise ValueError("找不到该需求（可能已被新版移除）")
    kind = kind or need.get("type") or "extra"

    # 已经有人为这条需求建过同名资产（例如作者自己出过图）→ 直接复用，不另起新号
    if not asset_id:
        try:
            import assetsdb
            for a in assetsdb.build(project).get("assets") or []:
                if str(a.get("type")) != kind:
                    continue
                nm = str(a.get("name") or "").strip()
                if nm and nm == str(need.get("title") or "").strip():
                    asset_id = str(a.get("id", "")).split("／")[0]
                    break
        except Exception:
            pass
    if not asset_id and kind == "voice":
        # 音色挂在角色号上：需求里提到 C06 这类已存在角色，就优先用 该角色-V
        m = re.search(r"C\d{2}", " ".join([str(need.get("inherit") or ""),
                                          str(need.get("title") or ""),
                                          str(need.get("missing") or "")]))
        if m:
            try:
                import assetsdb as _ad
                used = {str(a.get("id", "")).split("／")[0] for a in _ad.build(project).get("assets") or []}
                cand = f"{m.group(0)}-V"
                if cand not in used:
                    asset_id = cand
            except Exception:
                pass
    asset_id = asset_id or next_asset_id(project, kind)
    slot = {
        "assetId": asset_id,
        "type": kind,
        "label": label or need["title"],
        "descriptor": need["descriptor"],
        "prompt": need["prompt"],
        "promptDraft": (need["prompt"] and "full") or ("descriptor" if need["descriptor"] else "missing"),
        "refsText": need["refsText"],
        "serves": need["serves"],
        "checks": [dict(c) for c in need["checks"]],
        "sourceNeed": need["id"],
        "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "bound": False, "checked": False, "backfilled": False, "candidates": 0,
    }
    if kind == "voice":
        slot["promptDraft"] = "voice"
        slot["prompt"] = ""
    rec = _rec(project, scene, fp)
    slots = rec.setdefault("slots", [])
    if not any(s.get("assetId") == asset_id for s in slots):
        slots.append(slot)
    rec["decision"] = "accept"
    rec["sourceSha"] = rec.get("sourceSha") or ""
    rec["status"] = derive_status(rec)
    st = load_state(project)
    st["scenes"].setdefault(scene, {})[fp] = rec
    save_state(project, st)
    return {"slot": slot, "record": rec}


def sync_slots(project: Path) -> dict:
    """把槽的绑定/候选状态对齐到资产事实，并回填校验。

    - bound：该资产当前有绑定图（或音色有绑定）
    - candidates：候选目录里的图数
    - backfilled：当前 08 版不再引用该需求的「待补」
    """
    import assetsdb
    changed = {"bound": 0, "backfilled": 0}
    try:
        amap = {str(a.get("id", "")).split("／")[0]: a
                for a in assetsdb.build(project).get("assets") or []}
    except Exception:
        amap = {}
    pending_now = pending_references(project)
    st = load_state(project)
    for scene, recs in (st.get("scenes") or {}).items():
        for fp, rec in recs.items():
            for s in rec.get("slots") or []:
                aid = str(s.get("assetId") or "")
                a = amap.get(aid) or {}
                b = a.get("binding") or {}
                bound = bool((b.get("image") or "").strip()) or (a.get("type") == "voice" and b.get("version"))
                if bound != bool(s.get("bound")):
                    s["bound"] = bound
                    changed["bound"] += 1
                # 候选数
                d = project / "07-图像资产/候选图片" / aid
                if d.is_dir():
                    imgs = [f for f in d.iterdir() if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")]
                    s["candidates"] = len(imgs)
                # 回填：当前 08 版不再有待补引用该需求
                title = str(s.get("label") or "").strip()
                still = any(title and title in ref for ref in pending_now)
                if not still and bound and s.get("checked") and not s.get("backfilled"):
                    s["backfilled"] = True
                    changed["backfilled"] += 1
                elif still and s.get("backfilled"):
                    s["backfilled"] = False
            rec["status"] = derive_status(rec)
    save_state(project, st)
    return changed


def pending_references(project: Path) -> list:
    """当前 08 版（units / storyboard / ledger）里所有「待补（…）」引用。"""
    root = project / PLAN_DIR
    out = []
    if not root.is_dir():
        return out
    for d in sorted(root.glob("N[0-9][0-9][0-9]")):
        files = (sorted(d.glob("units-v*.md"))[-1:], sorted(d.glob("storyboard-v*.md"))[-1:],
                 sorted(d.glob("continuity-ledger-v*.json"))[-1:])
        for fl in files:
            for f in fl:
                if not f.is_file():
                    continue
                try:
                    txt = f.read_text(encoding="utf-8")
                except Exception:
                    continue
                for m in re.finditer(r"待补（([^）]+)）|待补\\(([^)]+)\\)", txt):
                    out.append((m.group(1) or m.group(2) or "").strip())
    return out


def check_slot(project: Path, scene: str, fp: str, asset_id: str, item: str, done: bool) -> dict:
    """槽级核对：只改该槽自己的核对项；全部必过才算 checked。"""
    st = load_state(project)
    rec = (st["scenes"].get(scene) or {}).get(fp) or {}
    slot = next((s for s in rec.get("slots") or [] if s.get("assetId") == asset_id), None)
    if not slot:
        raise ValueError(f"没有槽 {asset_id}")
    checks = slot.setdefault("checks", [])
    for c in checks:
        if c.get("item") == item:
            c["done"] = bool(done)
            break
    else:
        checks.append({"item": item, "done": bool(done), "must": True})
    must_all = all((c.get("done") for c in checks if c.get("must", True)))
    slot["checked"] = bool(must_all and checks)
    rec["status"] = derive_status(rec)
    save_state(project, st)
    return {"slot": slot, "record": rec}


def need_of(project: Path, scene: str, fp: str) -> dict:
    for sc in merged(project):
        if sc["scene"] == scene:
            for n in sc["needs"]:
                if n["fp"] == fp:
                    return n
    return {}


def blocked_units(project: Path, scene: str) -> list:
    """哪个单元被哪条需求卡住（按名字匹配待补引用）。"""
    out = []
    units_md = None
    d = project / PLAN_DIR / scene
    for f in sorted(d.glob("units-v*.md")):
        units_md = f
    if units_md is None:
        return out
    try:
        import unitslib as U
        header, rows = U.parse_table(units_md.read_text(encoding="utf-8"))
    except Exception:
        return out
    for r in rows:
        uid = U.cell(r, "单元").strip()
        for col in ("身份图", "场景图", "音色"):
            raw = U.cell(r, col)
            if "待补" not in (raw or ""):
                continue
            for seg in re.split(r"[；;]", raw):
                seg = seg.strip()
                m = re.search(r"待补（(AN\d+) ([^）]+)）", seg)
                if m:
                    out.append({"unit": uid, "column": col, "need": m.group(1), "title": m.group(2).strip()})
                elif "待补" in seg:
                    out.append({"unit": uid, "column": col, "need": "", "title": seg})
    return out


def reuse_asset(project: Path, scene: str, fp: str, asset_id: str) -> dict:
    """复用现有资产：不新建槽，直接把需求指向已有资产。"""
    import assetsdb
    assets = {str(a.get("id", "")).split("／")[0]: a
              for a in assetsdb.build(project).get("assets") or []}
    a = assets.get(asset_id)
    if not a:
        raise ValueError(f"没有资产 {asset_id}")
    need = need_of(project, scene, fp)
    if not need:
        raise ValueError("找不到该需求")
    b = a.get("binding") or {}
    slot = {
        "assetId": asset_id, "type": a.get("type") or "extra",
        "label": a.get("name") or asset_id,
        "descriptor": a.get("descriptor") or need.get("descriptor") or "",
        "prompt": a.get("prompt") or need.get("prompt") or "",
        "promptDraft": "reused",
        "refsText": need.get("refsText") or "",
        "serves": need.get("serves") or [],
        "checks": [dict(c) for c in need.get("checks") or []],
        "sourceNeed": need.get("id"),
        "reused": True,
        "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "bound": bool((b.get("image") or "").strip()) or (a.get("type") == "voice" and b.get("version")),
        "checked": False, "backfilled": False, "candidates": 0,
    }
    rec = _rec(project, scene, fp)
    rec["decision"] = "accept"
    rec.setdefault("slots", [])
    if not any(s.get("assetId") == asset_id for s in rec["slots"]):
        rec["slots"].append(slot)
    rec["status"] = derive_status(rec)
    st = load_state(project)
    st["scenes"].setdefault(scene, {})[fp] = rec
    save_state(project, st)
    return {"slot": slot, "record": rec}


def candidate_assets(project: Path, kind: str) -> list:
    """给「复用现有资产」列候选：同类型、已绑定的优先。"""
    import assetsdb
    out = []
    for a in assetsdb.build(project).get("assets") or []:
        if str(a.get("type")) != kind:
            continue
        b = a.get("binding") or {}
        out.append({"id": a["id"], "name": a.get("name") or a["id"],
                    "bound": bool(b.get("image") or b.get("audio") or b.get("version")),
                    "version": b.get("version") or "",
                    "image": b.get("image") or ""})
    out.sort(key=lambda x: (not x["bound"], x["id"]))
    return out


def slots_of(project: Path) -> list:
    """所有工作单槽（供资产页合并显示）。"""
    out = []
    for scene, recs in (load_state(project).get("scenes") or {}).items():
        for fp, rec in recs.items():
            for s in rec.get("slots") or []:
                out.append({"scene": scene, "fp": fp, **s})
    return out


def decide(project: Path, scene: str, fp: str, decision: str, reason: str = "",
           replacedBy: str = "", source_sha: str = "") -> dict:
    rec = _rec(project, scene, fp)
    if decision == "reset":
        for k in ("decision", "reason", "hold", "replacedBy"):
            rec.pop(k, None)
    else:
        rec["decision"] = decision
        rec["reason"] = reason or ""
        if decision == "reject":
            rec["replacedBy"] = replacedBy or ""
        if decision == "hold":
            rec["hold"] = reason or ""
    rec["sourceSha"] = source_sha or rec.get("sourceSha") or ""
    rec["status"] = derive_status(rec)
    save_state(project, st)
    return rec


def toggle_check(project: Path, scene: str, fp: str, item: str, done: bool) -> dict:
    rec = _rec(project, scene, fp)
    checks = rec.setdefault("checks", [])
    for c in checks:
        if c.get("item") == item:
            c["done"] = bool(done)
            break
    else:
        checks.append({"item": item, "done": bool(done), "must": True})
    rec["status"] = derive_status(rec)
    st = load_state(project)
    st["scenes"].setdefault(scene, {})[fp] = rec
    save_state(project, st)
    return rec
