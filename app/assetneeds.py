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
import os
import re
import time
import uuid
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


def fingerprint(scene: str, typ: str, title: str, missing: str, serves: str, inherit: str,
                prompt: str = "", impact: str = "") -> str:
    """内容指纹：继承关系与提示词都要算进去。

    只取前几十个字会把「继承L02-A晨景」→「继承L02-B夜景」当成同一条需求，
    旧的采纳决定和旧提示词就被静默继承了。
    """
    key = "|".join([scene, typ, _norm(title), _norm(missing), _norm(serves),
                    _norm(inherit), _norm(prompt), _norm(impact)])
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]


def parse_file(md_path: Path) -> list:
    """解析需求：表头行 + 后面的详细卡（描述符/提示词/参考职责）。"""
    text = md_path.read_text(encoding="utf-8")
    # 表格可能带首尾竖线，也可能写成「需求编号 | 素材类型 | …」无边框形式
    lines = []
    for l in text.splitlines():
        s = l.strip()
        if "|" not in s or re.fullmatch(r"[\|\-: ]+", s):
            continue
        lines.append(s if s.startswith("|") else "| " + s)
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
    for m in re.finditer(r"^## (AN\d+)\s*(.*)$", text, re.M):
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

        # 名称以表里的「缺什么」为准：它是「名称：缺口说明」的写法。
        # 不能拿「## AN04交接」这种小节标题当需求名——那会把"交接"变成了资产名。
        title = missing or card.get("title") or ""
        if not title:
            title = card.get("title") or nid
        out.append({
            "id": nid,
            "fingerprint": fingerprint(md_path.parent.name, typ, title, missing, serves_text, inherit,
                                       prompt, impact),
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
    """把「需继承」拆成可判定的勾选项。

    一条里塞 5 个事实（"二层楼面、左西梯、右东梯、中央内栏、右缘教室门"）
    作者只能整体打勾，等于没核。所以长句再按顿号拆。
    """
    out = []
    for seg in re.split(r"[；;。]", inherit or ""):
        seg = seg.strip(" ，,。")
        if not seg:
            continue
        parts = [x.strip(" ，,") for x in re.split(r"、", seg)]
        if len(parts) >= 3 and len(seg) > 30:
            for x in parts:
                # 短词也得留：斜梯底 / 方柱 / 低门槛 正是要核的空间事实
                if 2 <= len(x) <= 60:
                    out.append({"item": x, "done": False, "must": True})
        elif 6 <= len(seg) <= 90:
            out.append({"item": seg, "done": False, "must": True})
    if not out and inherit:
        out.append({"item": inherit[:90], "done": False, "must": True})
    return out[:10]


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
    """原子写 + 加锁：两个窗口同时改，后写不会把先写覆盖掉。"""
    import fcntl
    f = project / STATE
    f.parent.mkdir(parents=True, exist_ok=True)
    data["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    lock = f.with_suffix(".lock")
    with open(lock, "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        tmp = f.with_name(f.name + f".tmp.{uuid.uuid4().hex[:6]}")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, f)
        fcntl.flock(lf, fcntl.LOCK_UN)


def derive_status(rec: dict) -> str:
    """由事实派生状态，不信任手写值。"""
    if rec.get("void"):
        return S_VOID
    slots = rec.get("slots") or []
    if rec.get("drop"):
        return S_SETTLED
    if rec.get("decision") == "reject":
        return S_SETTLED if rec.get("replacedBy") else S_REPLACE
    if not slots:
        if rec.get("decision") == "revise":
            return S_REVISE
        if rec.get("hold"):
            return S_HOLD
        return S_PENDING
    # 作者的规则：绑定就是认可（出图前自己已经看过）。
    # 所以「全部槽都绑定了」= 这条需求完成，不再有核对与回填两道手续。
    if all(s.get("bound") for s in slots):
        return S_DONE
    if any(s.get("candidates") for s in slots):
        return S_PICK
    return S_MAKE


def _migrate(scene: str, saved: dict, needs: list) -> dict:
    """指纹规则升级或小改文字后，把旧记录按「标题+类型」并到新需求上。

    只搬运，不改决定；搬过来的记录会带 migratedFrom，界面上能看见。
    """
    fps = {n["fingerprint"] for n in needs}
    ids = {}
    for n in needs:
        ids.setdefault(n["id"], []).append(n)
    out = dict(saved)
    for fp, rec in list(saved.items()):
        if fp.startswith("__") or fp in fps:
            continue
        slots = rec.get("slots") or []
        hit = None
        for s in slots:
            lab = str(s.get("label") or "").strip()
            sn = str(s.get("sourceNeed") or "").strip()
            for n in needs:
                if n["fingerprint"] in out:
                    continue
                # 名称一致，或同一个 AN 编号（同场唯一）——后者用来接住
                # 「标题被补上用途说明后指纹变了」的情况，否则绑定会丢。
                if (lab and lab == n["title"]) or (sn and sn == n["id"] and len(ids.get(sn, [])) == 1):
                    hit = n
                    break
            if hit:
                break
        if hit:
            moved = dict(rec)
            moved["migratedFrom"] = fp
            out[hit["fingerprint"]] = moved
            out.pop(fp, None)
    return out


def merged(project: Path) -> list:
    st = load_state(project)
    out = []
    for sc in scan(project):
        sid = sc["scene"]
        saved = st["scenes"].setdefault(sid, {})
        before = set(saved.keys())
        saved = _migrate(sid, saved, sc["needs"])
        st["scenes"][sid] = saved
        if set(saved.keys()) != before:
            save_state(project, st)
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
            src_sha = rec.get("sourceSha") or ""
            n2["stale"] = bool(src_sha) and src_sha != sc["sha"]
            done = {c.get("item"): c for c in (rec.get("checks") or [])}
            for c in n2["checks"]:
                if c["item"] in done:
                    c["done"] = bool(done[c["item"]].get("done"))
            n2["status"] = derive_status(rec)
            items.append(n2)
        # 新版不再提出、但旧记录仍开着的：标失效
        # 跳过内部键（__version__ 之类），否则会把它当成一条幽灵记录
        stale_keys = [k for k in saved
                      if not k.startswith("__") and k not in {n["fingerprint"] for n in sc["needs"]}]
        ghost = []
        for k in stale_keys:
            g = {"fp": k, **saved[k], "ghost": True}
            g["status"] = S_VOID
            ghost.append(g)
        # 版本倒退（最新版被改名/删除）不能静默回落旧版
        last_ver = saved.get("__version__") or ""
        downgraded = bool(last_ver) and last_ver > sc["version"]
        if sc["version"]:
            saved["__version__"] = max(last_ver, sc["version"]) if last_ver else sc["version"]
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


def _doc_sha(project: Path, scene: str) -> str:
    for sc in scan(project):
        if sc["scene"] == scene:
            return sc["sha"]
    return ""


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
    asset_id_forced = bool(asset_id)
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
    # 需求标题常常是「名称：缺口说明」，资产名只取冒号前的名称
    clean_title = str(need.get("title") or "").split("：")[0].split(":")[0].strip()
    slot = {
        "assetId": asset_id,
        "type": kind,
        "label": label or clean_title or need["title"],
        "descriptor": need["descriptor"],
        "prompt": need["prompt"],
        "promptDraft": (need["prompt"] and "full") or ("descriptor" if need["descriptor"] else "missing"),
        "refsText": need["refsText"],
        "serves": need["serves"],
        "checks": [dict(c) for c in need["checks"]] or \
                  [{"item": "已确认本需求无需继承特定空间或身份事实", "done": False, "must": True}],
        "sourceNeed": need["id"],
        "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "createdAt": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "bound": False, "checked": False, "backfilled": False, "candidates": 0,
    }
    if kind == "voice":
        slot["promptDraft"] = "voice"
        slot["prompt"] = ""
    rec = _rec(project, scene, fp)
    slots = rec.setdefault("slots", [])
    if slots and not asset_id_forced:
        # 已经建过槽：重复采纳应返回原槽，不要每次发新号
        return {"slot": slots[0], "record": rec, "existing": True}
    if not any(s.get("assetId") == asset_id for s in slots):
        slots.append(slot)
    rec["decision"] = "accept"
    rec["sourceSha"] = rec.get("sourceSha") or _doc_sha(project, scene)
    rec["status"] = derive_status(rec)
    st = load_state(project)
    st["scenes"].setdefault(scene, {})[fp] = rec
    save_state(project, st)
    return {"slot": slot, "record": rec}


def gen_checks_for(project: Path, scene: str, fp: str) -> list:
    """该需求在当前版文档里的核对项（槽要跟它对齐）。"""
    for sc in scan(project):
        if sc["scene"] != scene:
            continue
        for n in sc["needs"]:
            if n["fingerprint"] == fp:
                return [c["item"] for c in n["checks"]]
    return []


def sync_slots(project: Path) -> dict:
    """把槽的绑定/候选/回填对齐到资产事实。

    回填不再看「标题消失」——那会把标错 ID、写成「—」都算完成。
    只有 units 的目标列里真的出现了这个资产 ID，才算回填。
    绑定版本一变，核对自动失效（核对结论挂在那一版图上）。
    """
    import assetsdb
    changed = {"bound": 0, "backfilled": 0, "invalidated": 0}
    try:
        amap = {str(a.get("id", "")).split("／")[0]: a
                for a in assetsdb.build(project).get("assets") or []}
    except Exception:
        amap = {}
    st = load_state(project)
    for scene, recs in (st.get("scenes") or {}).items():
        cols = unit_columns(project, scene)
        for fp, rec in recs.items():
            for s in rec.get("slots") or []:
                aid = str(s.get("assetId") or "")
                need_id = str(s.get("sourceNeed") or "")
                a = amap.get(aid) or {}
                b = a.get("binding") or {}

                # 核对项跟着需求走：需求文档改了核对项，槽不能停在旧项上
                cur = gen_checks_for(project, scene, fp)
                if cur:
                    old_done = {c.get("item"): bool(c.get("done")) for c in (s.get("checks") or [])}
                    s["checks"] = [{"item": i, "done": old_done.get(i, False), "must": True} for i in cur]

                # 绑定事实
                bound = bool((b.get("image") or "").strip()) or \
                        (a.get("type") == "voice" and bool(b.get("version")))
                if bound != bool(s.get("bound")):
                    s["bound"] = bound
                    changed["bound"] += 1

                # 绑定版本变了 → 核对失效
                ver = str(b.get("version") or "")
                if s.get("checked") and s.get("checkedBinding") and ver != s.get("checkedBinding"):
                    s["checked"] = False
                    s["checkedBinding"] = ""
                    s["backfilled"] = False
                    changed["invalidated"] += 1

                # 候选（只算建槽之后新增的）
                d = project / "07-图像资产/候选图片" / aid
                if d.is_dir():
                    since = s.get("createdAt") or s.get("at") or ""
                    n_new = 0
                    for f in d.iterdir():
                        if f.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
                            continue
                        if not since:
                            n_new += 1
                            continue
                        try:
                            import datetime as _dt
                            mt = _dt.datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%dT%H:%M:%S")
                        except Exception:
                            n_new += 1
                            continue
                        if mt >= since:
                            n_new += 1
                    s["candidates"] = n_new

                # 回填：目标列里必须出现这个资产 ID，且该需求的待补不能还在
                info = ref_state(cols, aid, need_id, str(s.get("label") or ""))
                s["refState"] = info  # filled / pending / none
                ok = (info == "filled") and bool(s.get("checked")) and bound
                if ok != bool(s.get("backfilled")):
                    s["backfilled"] = ok
                    changed["backfilled"] += 1
            rec["status"] = derive_status(rec)
    save_state(project, st)
    return changed


def ref_state(cols: dict, asset_id: str, need_id: str, label: str) -> str:
    """units 里这条需求的落位情况：filled / pending / none。"""
    if not cols:
        return "none"
    still_pending = False
    filled = False
    for cols_of_unit in cols.values():
        for col, v in cols_of_unit.items():
            if asset_id and asset_id in v.get("ids", []):
                filled = True
            for pd in v.get("pending", []):
                if (need_id and pd.get("need") == need_id) or \
                   (label and label and pd.get("title") == label):
                    still_pending = True
    if still_pending:
        return "pending"
    return "filled" if filled else "none"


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
    if slot["checked"]:
        # 核对结论挂在这一版绑定图上；换图即失效
        try:
            import assetsdb
            a = next((x for x in assetsdb.build(project).get("assets") or []
                      if str(x.get("id", "")).split("／")[0] == asset_id), {})
            slot["checkedBinding"] = str((a.get("binding") or {}).get("version") or "")
        except Exception:
            slot["checkedBinding"] = ""
        slot["checkedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S")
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


def _need_bound(project: Path, scene: str, need_id: str) -> bool:
    """这条需求的资产是否已经绑定（绑定即认可）。"""
    for fp, rec in ((load_state(project).get("scenes") or {}).get(scene) or {}).items():
        if fp.startswith("__"):
            continue
        for s in rec.get("slots") or []:
            if str(s.get("sourceNeed") or "") == need_id and s.get("bound"):
                return True
    return False


def unit_columns(project: Path, scene: str) -> dict:
    """{unit: {身份图: {ids, pending}, 场景图: {...}, 音色: {...}}}"""
    import unitslib as U
    d = project / PLAN_DIR / scene
    md = None
    for f in sorted(d.glob("units-v*.md")):
        md = f
    if md is None:
        return {}
    try:
        header, rows = U.parse_table(md.read_text(encoding="utf-8"))
    except Exception:
        return {}
    out = {}
    for r in rows:
        uid = U.cell(r, "单元").strip()
        cols = {}
        for col in ("身份图", "场景图", "音色"):
            raw = U.cell(r, col) or ""
            ids = [a for a in re.findall(r"[A-Z]\d{2}-[A-Za-z]", raw)]
            pend = []
            for seg in re.split(r"[；;]", raw):
                if "待补" in seg:
                    m = re.search(r"待补（?(AN\d+)?\s*([^）)]*)", seg.strip())
                    pend.append({"need": (m.group(1) if m else ""), "title": (m.group(2) if m else "").strip()})
            cols[col] = {"ids": ids, "pending": pend}
        out[uid] = cols
    return out


def latest_units_file(project: Path, scene: str) -> str:
    d = project / PLAN_DIR / scene
    hits = sorted(d.glob("units-v*.md"))
    return str(hits[-1].relative_to(project)) if hits else ""


def unchecked_assets_for(project: Path, scene: str, unit_ids: list) -> dict:
    """已被单元引用的槽里，核对还没过的：{unit: [资产]}

    门禁不能只看「units 里还有没有待补」——回填之后资产已经在用了，
    但空间事实可能还没核过，这种也该拦。
    """
    import unitslib as U
    out = {}
    d = project / PLAN_DIR / scene
    md = None
    for f in sorted(d.glob("units-v*.md")):
        md = f
    if md is None:
        return out
    try:
        header, rows = U.parse_table(md.read_text(encoding="utf-8"))
    except Exception:
        return out

    unchecked = set()
    st = load_state(project)
    for sc, recs in (st.get("scenes") or {}).items():
        for fp, rec in recs.items():
            for s in rec.get("slots") or []:
                if s.get("checked") or s.get("backfilled"):
                    continue
                unchecked.add(str(s.get("assetId")))
    if not unchecked:
        return out
    for r in rows:
        uid = U.cell(r, "单元").strip()
        if unit_ids and uid not in unit_ids:
            continue
        hit = []
        for col in ("身份图", "场景图", "音色"):
            for aid in re.findall(r"[A-Z]\d{2}-[A-Za-z]", U.cell(r, col) or ""):
                if aid in unchecked and aid not in hit:
                    hit.append(aid)
        if hit:
            out[uid] = hit
    return out


def _need_dropped(project: Path, scene: str, need_id: str) -> bool:
    """这条需求已被导演判为「不补（已裁决）」：不再算待补缺口。"""
    try:
        for sc in merged(project):
            if sc.get("scene") != scene:
                continue
            for n in sc.get("needs") or []:
                if n.get("id") == need_id:
                    return bool(n.get("drop")) or n.get("status") == S_SETTLED
    except Exception:
        return False
    return False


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
                    if _need_bound(project, scene, m.group(1)):
                        continue      # 已经绑定了资产，这条不再是缺口
                    if _need_dropped(project, scene, m.group(1)):
                        continue      # 导演已判「不补」，不再挡生成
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
    rec["sourceSha"] = rec.get("sourceSha") or _doc_sha(project, scene)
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


def prompt_block_check(project: Path, scene: str) -> dict:
    """09 提示词数据块与 08 units 是否同版、是否还有待补。

    生成读的是 09 的提示词，门禁只看 08 会假放行：08 改了、09 没重跑，
    工作台显示可以生成，实际跑的还是旧提示词。
    """
    import json as _json
    units_rel = latest_units_file(project, scene)
    if not units_rel:
        return {"ok": True, "reason": "本场还没有 units，暂不校验"}
    d09 = project / "09-镜头与视频提示词" / "视频提示词" / scene
    blocks = sorted(f for f in d09.glob("*.md") if not f.name.endswith(".zh.md")) \
        if d09.is_dir() else []
    if not blocks:
        return {"ok": False, "reason": "09 提示词还没生成，先出 09 再生成视频"}
    latest = blocks[-1]
    txt = latest.read_text(encoding="utf-8")
    src = ""
    m = re.search(r'"sourceGenerationUnits"\s*:\s*"([^"]+)"', txt)
    if m:
        src = m.group(1)
    # 待补要看数据块里的 pendingAssets，并放过导演已判「不补（已裁决）」的需求
    pending_need = []
    mb = re.search(r"```shotcall-units\n(.*?)\n```", txt, re.S)
    if mb:
        try:
            raw = _json.loads(mb.group(1))
            for u in (raw.get("units") if isinstance(raw, dict) else raw) or []:
                for pend in u.get("pendingAssets") or []:
                    label = str(pend.get("label") or "")
                    mm = re.search(r"(AN\d+)", label)
                    pending_need.append(mm.group(1) if mm else label)
        except Exception:
            pending_need = ["?"] if "pendingAssets" in txt else []
    open_need = [n for n in pending_need
                 if not (n.startswith("AN") and _need_dropped(project, scene, n))]
    if open_need:
        return {"ok": False, "reason": f"{latest.name} 里还有待补素材（{'、'.join(open_need)}），先补完再生成"}
    if src and src != units_rel:
        return {"ok": False, "reason": f"09 基于 {src}，08 现在是 {units_rel}，09 待重跑"}
    return {"ok": True, "reason": "", "promptFile": str(latest.relative_to(project))}


def decisions_for_08(project: Path, scene: str) -> str:
    """生成给 08 的决策清单：08 重跑时按这份替换待补，不要再自行发明。"""
    lines = [f"# {scene} 补图决策（由导演台生成）",
             "",
             "08 重跑时按本清单把 units 里的「待补（ANxx …）」换成指定资产；",
             "清单外的需求不得自行新增，也不得把提案写成事实。",
             ""]
    sc = next((x for x in merged(project) if x["scene"] == scene), None)
    if not sc:
        return "\n".join(lines) + "\n（本场没有补图需求）\n"
    for n in sc["needs"]:
        slots = n.get("slots") or []
        if slots:
            for s in slots:
                state = "已绑定" if s.get("bound") else "待出图"
                lines.append(f"- {n['id']} {n['title']} → {s.get('assetId')}（{state}，"
                             f"用于 {('、'.join(n.get('serves') or []) or '—')}）")
        elif n["status"] == "已裁决" or n.get("drop"):
            lines.append(f"- {n['id']} {n['title']} → 不补（已裁决）：08 重跑时把对应「待补」删掉（写无），不得新增替代")
        elif n["status"] == "待替代":
            rep = n.get("replacedBy") or "（未指定替代物，08 不得替换）"
            lines.append(f"- {n['id']} {n['title']} → 不补，用 {rep}")
        elif n["status"] in ("待修订", "暂缓"):
            lines.append(f"- {n['id']} {n['title']} → {n['status']}（{n.get('reason') or '—'}），本轮不动")
        else:
            lines.append(f"- {n['id']} {n['title']} → 仍待决，保留「待补」")
    return "\n".join(lines) + "\n"


def slots_of(project: Path) -> list:
    """所有工作单槽（供资产页合并显示）。"""
    out = []
    live = {}
    for sc in merged(project):
        for n in sc["needs"]:
            live[(sc["scene"], n["fp"])] = True
    for scene, recs in (load_state(project).get("scenes") or {}).items():
        for fp, rec in recs.items():
            if fp.startswith("__"):
                continue
            if not live.get((scene, fp)):
                continue          # 已被新版移除的需求，槽不再算活跃
            for s in rec.get("slots") or []:
                out.append({"scene": scene, "fp": fp, **s})
    return out


def decide(project: Path, scene: str, fp: str, decision: str, reason: str = "",
           replacedBy: str = "", source_sha: str = "") -> dict:
    # 拼错的指纹不能静默写进状态文件，否则会积累幽灵记录
    if not need_of(project, scene, fp):
        raise ValueError(f"没有这条需求（指纹 {fp}）；可能已被新版移除，请刷新")
    rec = _rec(project, scene, fp)
    if decision == "reset":
        # 撤销采纳：把槽归档，不能留在进行中（否则「撤销」看起来没反应）
        arch = rec.setdefault("archivedSlots", [])
        for s in rec.pop("slots", []) or []:
            s["archivedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S")
            arch.append(s)
        for k in ("decision", "reason", "hold", "replacedBy", "checks"):
            rec.pop(k, None)
    else:
        rec["decision"] = "reject" if decision == "drop" else decision
        rec["reason"] = reason or ""
        if decision == "drop":
            # 直接关闭这条需求：08 重跑/回填时把对应待补删掉，不再等替代物
            rec["drop"] = True
            rec["replacedBy"] = ""
            rec.pop("needReplacement", None)
        elif decision == "reject":
            rec.pop("drop", None)
            rec["replacedBy"] = replacedBy or ""
            if not rec["replacedBy"]:
                # 不采纳却没有替代物：记录会停在「待替代」，门禁继续挡
                rec["needReplacement"] = True
        if decision == "hold":
            rec["hold"] = reason or ""
    rec["sourceSha"] = source_sha or rec.get("sourceSha") or ""
    rec["decidedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    rec["status"] = derive_status(rec)
    st = load_state(project)
    st["scenes"].setdefault(scene, {})[fp] = rec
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
