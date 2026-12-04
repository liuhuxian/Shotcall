# -*- coding: utf-8 -*-
"""分场索引：以「场」为主键，串起 05 剧本、08 表演、09 规划与生成结果。

数据来源（只读）：
  05-正式剧本/screenplay-v001.md       逐场锁定表（N001–N008 → E00x-Sxx）
  08-表演设计/N00x-acting-v001.md      表演设计是否就绪
  09-镜头与视频提示词/镜头规划/N00x/    镜头表、生成单元
  09-镜头与视频提示词/生文提示词/N00x/  视频提示词
  09-镜头与视频提示词/生成结果/N00x/    生成产物
"""
import re
from pathlib import Path

SCREENPLAY = "05-正式剧本/screenplay-v001.md"
PLAN_DIR = "08-镜头规划"
VP_DIR = "09-镜头与视频提示词/视频提示词"
RESULT_DIR = "09-镜头与视频提示词/生成结果"

ROW = re.compile(r"^\|\s*(N\d{3})／(E\d{3}-S\d{2})\s*\|\s*([^|]*)\|\s*([^|]*)\|\s*([^|]*)\|\s*([^|]*)\|", re.M)


def _episode_of(nid: str) -> str:
    m = re.match(r"N(\d{3})", nid)
    if not m:
        return ""
    n = int(m.group(1))
    # 05 锁定表：N001-N003→E001，N004-N006→E002，N007-N008→E003
    return "E001" if n <= 3 else "E002" if n <= 6 else "E003"


def parse_lock_table(project: Path) -> list:
    f = project / SCREENPLAY
    if not f.exists():
        return []
    txt = f.read_text(encoding="utf-8")
    out = []
    for m in ROW.finditer(txt):
        out.append({
            "id": m.group(1), "epScene": m.group(2),
            "interior": m.group(3).strip(), "place": m.group(4).strip(),
            "time": m.group(5).strip(), "cast": m.group(6).strip(),
            "episode": _episode_of(m.group(1)),
        })
    return out


def parse_shots(project: Path, scene: str) -> list:
    d = project / PLAN_DIR / scene
    if not d.is_dir():
        return []
    f = next(iter(sorted(d.glob("shot-plan*.md"))), None)
    if not f:
        return []
    txt = f.read_text(encoding="utf-8")
    out = []
    for m in re.finditer(r"^### (SH\d{3})｜([^\n]+)$", txt, re.M):
        out.append({"id": m.group(1), "title": m.group(2).strip(), "source": f.name})
    return out


def material_map(project: Path, scene: str) -> dict:
    """reference-map 里的 R## 编号 -> {asset, file, role}。"""
    d = project / PLAN_DIR / scene
    f = next(iter(sorted(d.glob("reference-map*.md"))), None) if d.is_dir() else None
    out = {}
    if not f:
        return out
    txt = f.read_text(encoding="utf-8")
    for m in re.finditer(r"^\|\s*(R\d{2})／([^|]+?)\s*\|([^|]*)\|([^|]*)\|", txt, re.M):
        label, asset = m.group(1), m.group(2).split("／")[0].strip()
        cells = [c.strip() for c in txt[m.start():txt.find("\n", m.start())].split("|")]
        path = ""
        for c in cells:
            pm = re.search(r"(07-图像资产/[^\s；，]+?\.(?:png|jpg|jpeg|webp))", c)
            if pm:
                path = pm.group(1)
                break
        out[label] = {"asset": asset, "file": path,
                      "role": "identity" if asset.startswith("C") else "scene"}
    return out


def _latest_units_path(project: Path, scene: str):
    """当前确认版 units；没有登记时取最大 vNNN，绝不取字典序第一。"""
    try:
        import gate
        return gate.current_units_path(project, scene)
    except Exception:
        d = project / PLAN_DIR / scene
        best = None
        if d.is_dir():
            for f in d.glob("units-v*.md"):
                m = re.match(r"units-v(\d{3})\.md$", f.name)
                if m and f.is_file() and (best is None or int(m.group(1)) > best[0]):
                    best = (int(m.group(1)), f)
        return best[1] if best else None


def _units_rows(project: Path, scene: str):
    """用 unitslib 解析当前确认版单元表，避免重复实现与读错第二张表。"""
    import unitslib
    f = _latest_units_path(project, scene)
    if not f:
        return [], None
    header, rows = unitslib.parse_table(f.read_text(encoding="utf-8"))
    return rows, unitslib


def _acting_info(project: Path, scene: str):
    """当前 08 表演主稿：路径/版本/状态；只读。"""
    try:
        import gate
        f = gate.current_acting_path(project, scene)
    except Exception:
        f = None
    if not f:
        return None
    m = re.search(r"-v(\d{3})(?:-\d+)?\.md$", f.name)
    return {"path": str(f.relative_to(project)), "version": f"v{m.group(1)}" if m else "",
            "status": "current"}


def unit_details(project: Path, scene: str) -> dict:
    """按单元视图：当前 units 的 5 个单元 + 09 参考/结果/活动状态。"""
    import vjobs
    f = _latest_units_path(project, scene)
    rows, U = _units_rows(project, scene)
    ops = {u["id"]: u for u in vjobs.parse_units(project, scene)}
    jobs = vjobs.list_jobs(project=project)
    out = []
    for r in rows:
        uid = U.cell(r, "单元").strip()
        shots = U.cell(r, "内部镜号").strip()
        raw = U.cell(r, "时长").strip()
        try:
            sec = float(raw)
        except Exception:
            sec = None
        op = ops.get(uid) or {}
        result_dir = project / "09-镜头与视频提示词/生成结果" / scene / uid
        done = len(list(result_dir.glob("*.mp4"))) if result_dir.is_dir() else 0
        running = any(j.get("unit") == uid and j.get("status") in
                      ("queued", "dispatched", "running", "starting") for j in jobs)
        out.append({
            "id": uid, "shots": shots, "seconds": sec,
            "frames": U.cell(r, "帧数").strip(),
            "cut": U.cell(r, "切点").strip(), "inner": shots,
            "refs": op.get("refs") or [], "audios": op.get("audios") or [],
            "chainFrom": op.get("chainFrom"), "zh": op.get("zh") or "",
            "done": done, "running": running,
        })
    return {"scene": scene, "source": f.name if f else "", "units": out}


def _split_assets(raw: str) -> list:
    """拆「C01-A；待补（AN04 …）」这类单元格：真实 ID 与待补分开。"""
    ids = []
    for seg in re.split(r"[；;]", raw or ""):
        seg = seg.strip()
        if not seg or seg in ("无", "—", "-") or "待补" in seg:
            continue
        for piece in re.split(r"[、，,\s]+", seg):
            piece = piece.strip()
            if piece and piece not in ("无", "—", "-"):
                ids.append(piece)
    return ids


def unit_refs(project: Path, scene: str) -> dict:
    """镜头 -> {images, assets}：由单元表的身份图/场景图（资产 ID）解析。"""
    import assetsdb
    rows, U = _units_rows(project, scene)
    if not rows:
        return {}
    try:
        bind = assetsdb.parse_bindings(project)
    except Exception:
        bind = {}
    out = {}
    for r in rows:
        shots = re.findall(r"SC\d{2}-S\d{3}", U.cell(r, "内部镜号") or "")
        imgs, aids = [], []
        for col in ("身份图", "场景图"):
            for aid in _split_assets(U.cell(r, col)):
                rec = bind.get(aid) or bind.get(aid.split("／")[0]) or {}
                img = (rec.get("image") or "").strip()
                if img and img not in imgs:
                    imgs.append(img)
                aid = str(aid).split("--")[-1]
                if aid not in aids:
                    aids.append(aid)
        for sid in shots:
            out[sid] = {"images": imgs, "assets": aids}
    return out


def _unit_map(project: Path, scene: str) -> dict:
    """units 表：镜头 -> 单元。"""
    rows, U = _units_rows(project, scene)
    out = {}
    for r in rows:
        uid = U.cell(r, "单元").strip()
        for sid in re.findall(r"SC\d{2}-S\d{3}", U.cell(r, "内部镜号") or ""):
            out[sid] = uid
    return out


# 工作台真正消费的字段：缺一个就等于静默读空，所以按契约必须是硬性要求
SHOT_REQUIRED = (
    "duration", "covers", "shot size", "camera position", "camera movement",
    "blocking", "performance beat", "composition", "lighting intention",
    "continuity dependencies", "priority",
)


def _storyboard_records(project: Path, scene: str, f: Path) -> list:
    txt = f.read_text(encoding="utf-8")
    umap = _unit_map(project, scene)
    out = []
    for m in re.finditer(r"^### Shot (SC\d{2}-S\d{3})\n(.*?)(?=^### Shot |\Z)", txt, re.S | re.M):
        sid, body = m.group(1), m.group(2)
        pairs = [(k.strip().lower(), v.strip())
                 for k, v in re.findall(r"^- ([A-Za-z][A-Za-z /]*?): (.+)$", body, re.M)]
        fields = {}
        dup = []
        for k, v in pairs:
            if k in fields:
                dup.append(k)
            fields[k] = v
        errors = []
        for k in SHOT_REQUIRED:
            if k not in fields or not fields[k]:
                errors.append(f"缺字段 {k}")
        for k in sorted(set(dup)):
            errors.append(f"字段重复 {k}")
        try:
            dur = float(re.search(r"[\d.]+", fields.get("duration", "")).group())
            if dur <= 0:
                errors.append("Duration 不是正数")
        except Exception:
            dur = 0.0
            if "duration" in fields and fields["duration"]:
                errors.append(f"Duration 无法解析：{fields['duration'][:20]}")
        title = fields.get("covers") or fields.get("narrative purpose") or sid
        out.append({
            "id": sid, "title": title[:40], "source": str(f.relative_to(project)),
            "duration": dur, "durationText": f"{dur:g}", "size": fields.get("shot size", ""),
            "camera": " · ".join(x for x in (fields.get("camera position", ""), fields.get("camera movement", "")) if x),
            "unit": umap.get(sid, ""),
            "action": fields.get("blocking", ""), "performance": fields.get("performance beat", ""),
            "composition": fields.get("composition", ""), "light": fields.get("lighting intention", ""),
            "firstFrame": "", "lastFrame": "",
            "assets": fields.get("continuity dependencies", ""),
            "priority": fields.get("priority", ""), "body": body.strip(),
            "fieldErrors": errors,
        })
    return out


def shot_details(project: Path, scene: str, path: Path = None) -> list:
    """08 镜头规划里的逐镜明细（新格式 storyboard，兼容旧 shot-plan）。

    path 传入时只解析这一份：登记校验必须看「正要登记的文件」，
    而不是当前确认版，否则新版的字段错误会被旧版掩盖。
    """
    if path is not None:
        return _storyboard_records(project, scene, Path(path))
    d = project / PLAN_DIR / scene
    if not d.is_dir():
        return []
    try:
        import gate
        cur = gate.current_storyboard_path(project, scene)
    except Exception:
        cur = None
    if cur:
        return _storyboard_records(project, scene, cur)
    boards = sorted(d.glob("storyboard-v*.md"))
    if boards:
        return _storyboard_records(project, scene, boards[-1])
    f = next(iter(sorted(d.glob("shot-plan*.md"))), None)
    if not f:
        return []
    txt = f.read_text(encoding="utf-8")

    table = {}
    for m in re.finditer(r"^\|\s*(SH\d{3})\s*\|([^\n]*)$", txt, re.M):
        cells = [c.strip() for c in m.group(2).split("|")]
        if len(cells) >= 5:
            table[m.group(1)] = {"purpose": cells[0], "size": cells[1],
                                 "camera": cells[2], "duration": cells[3], "unit": cells[4]}

    parts = re.split(r"^### (SH\d{3})｜([^\n]+)$", txt, flags=re.M)
    out = []
    for i in range(1, len(parts) - 2, 3):
        sid, title, body = parts[i], parts[i + 1].strip(), parts[i + 2]

        def grab(*labels):
            for lab in labels:
                m = re.search(rf"^- {lab}[：:](.+)$", body, re.M)
                if m:
                    return m.group(1).strip()
            return ""

        row = table.get(sid, {})
        raw = row.get("duration", "")
        try:
            dur = float(str(raw).replace("s", "").strip())
        except Exception:
            dur = 0.0
        out.append({
            "id": sid, "title": title, "source": str(f.relative_to(project)),
            "duration": dur, "durationText": str(raw), "size": row.get("size", ""),
            "camera": row.get("camera", ""), "unit": row.get("unit", ""),
            "action": grab("动作与节拍", "动作与表演"), "performance": grab("表演"),
            "composition": grab("构图"), "light": grab("光线"),
            "firstFrame": grab("首态", "首帧硬状态"), "lastFrame": grab("尾态", "尾帧硬状态"),
            "assets": grab("依据素材", "依据资产"), "priority": "",
            "body": body.strip(),
        })
    return out


def scene_status(project: Path, scene: str) -> dict:
    plan_dir = project / PLAN_DIR / scene
    vp = list((project / VP_DIR / scene).glob("*.md")) if (project / VP_DIR / scene).is_dir() else []
    results = list((project / RESULT_DIR / scene).rglob("*.mp4")) if (project / RESULT_DIR / scene).is_dir() else []
    return {
        "planned": plan_dir.is_dir(),
        "planFiles": len(list(plan_dir.glob("*.md"))) if plan_dir.is_dir() else 0,
        "videoPrompts": len(vp),
        "videos": len(results),
    }


def build(project: Path) -> dict:
    scenes = parse_lock_table(project)
    for s in scenes:
        shots = shot_details(project, s["id"])
        st = scene_status(project, s["id"])
        act = _acting_info(project, s["id"])
        s.update({
            "shots": len(shots),
            "duration": sum(x["duration"] for x in shots) if shots else 0,
            "shotList": [{"id": x["id"], "duration": x["duration"]} for x in shots],
            "acting": act,
            **st,
        })
        # 0 未开始 / 1 已写表演 / 2 已拆镜 / 3 已出片；UI 的 STAGE_STEPS 是 0-based
        if st["videos"]:
            s["stage"] = 3
        elif st["planned"]:
            s["stage"] = 2
        elif act:
            s["stage"] = 1
        else:
            s["stage"] = 0
    episodes = {}
    for s in scenes:
        episodes.setdefault(s["episode"], []).append(s["id"])
    return {
        "scenes": scenes,
        "episodes": [{"id": k, "scenes": v} for k, v in sorted(episodes.items())],
        "summary": {
            "scenes": len(scenes),
            "planned": sum(1 for s in scenes if s["planned"]),
            "withShots": sum(1 for s in scenes if s["shots"]),
            "withVideo": sum(1 for s in scenes if s["videos"]),
            "totalSeconds": sum(s["duration"] for s in scenes),
        },
    }
