# -*- coding: utf-8 -*-
"""N001 审核门禁：场次证据、逐镜审批、单元覆盖、重复提交。

这个模块只做“判断”，不写创作文件；审批落账仍走 approvals.py。
所有路径都按 project 参数解析，测试可指向临时项目。
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import approvals
import artifacts
import vjobs

SHOT_RE = re.compile(r"^SC\d{2}-S\d{3}$")
LEGACY_SHOT_RE = re.compile(r"^SH\d{3}$")
UNIT_FILE_RE = re.compile(r"^units-v(\d{3})\.md$")
ACTIVE_STATUSES = ("queued", "dispatched", "running", "starting")


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _version(path: Path | None) -> str:
    if not path:
        return ""
    m = re.search(r"-v(\d{3})(?:-\d+)?\.(?:md|json)$", path.name)
    return f"v{m.group(1)}" if m else ""


def _meta(project: Path, path: Path | None) -> dict | None:
    if not path or not path.is_file():
        return None
    return {"path": str(path.relative_to(project)), "sha256": _sha(path),
            "version": _version(path)}


def _registry_current(project: Path, kind: str, scope: str) -> Path | None:
    try:
        reg = artifacts.load_registry(project)
        recs = [a for a in (reg.get("artifacts") or [])
                if a.get("kind") == kind and a.get("scope") == scope
                and a.get("status") == "已确认-当前" and a.get("path")]
        recs.sort(key=lambda a: a.get("path") or "")
        for rec in reversed(recs):
            p = project / rec["path"]
            if p.is_file():
                return p
    except Exception:
        pass
    return None


def _latest_glob(project: Path, scene: str, prefix: str) -> Path | None:
    d = project / "08-镜头规划" / scene
    if not d.is_dir():
        return None
    best = None
    pat = re.compile(rf"^{re.escape(prefix)}-v(\d{{3}})(?:-\d+)?\.(?:md|json)$")
    for f in d.glob(prefix + "-v*"):
        m = pat.match(f.name)
        if not m or not f.is_file():
            continue
        key = int(m.group(1))
        if best is None or key > best[0]:
            best = (key, f)
    return best[1] if best else None


def current_units_path(project: Path, scene: str) -> Path | None:
    return (_registry_current(project, "08 生成单元", scene)
            or _latest_glob(project, scene, "units"))


def current_storyboard_path(project: Path, scene: str) -> Path | None:
    return (_registry_current(project, "08 分镜", scene)
            or _latest_glob(project, scene, "storyboard"))


def current_acting_path(project: Path, scene: str) -> Path | None:
    return (_registry_current(project, "08 表演主稿", scene)
            or _latest_glob(project, scene, "acting"))


def script_path(project: Path, scene: str = "N001") -> Path | None:
    """05 锁定表：根目录是当前全剧稿；E001 目录是历史/分集稿兜底。"""
    roots = [project / "05-正式剧本/screenplay-v001.md"]
    m = re.match(r"N(\d{3})", scene or "")
    if m:
        n = int(m.group(1))
        ep = "E001" if n <= 3 else "E002" if n <= 6 else "E003"
        roots.append(project / f"05-正式剧本/{ep}/screenplay-v001.md")
    return next((p for p in roots if p.is_file()), None)


def scene_evidence(project: Path, scene: str) -> dict:
    return {
        "script": _meta(project, script_path(project, scene)),
        "acting": _meta(project, current_acting_path(project, scene)),
        "shotPlan": _meta(project, current_storyboard_path(project, scene)),
        "units": _meta(project, current_units_path(project, scene)),
    }


def shot_evidence(project: Path, scene: str) -> dict:
    return {
        "storyboard": _meta(project, current_storyboard_path(project, scene)),
        "units": _meta(project, current_units_path(project, scene)),
    }


def _state(status: str, level: str, block: bool, reason: str,
           record=None, evidence=None) -> dict:
    return {"status": status, "level": level, "block": block,
            "reason": reason, "record": record, "evidence": evidence or {}}


def scene_state(project: Path, scene: str) -> dict:
    st = approvals.state(project, "scene", f"scene:{scene}")
    rec = st.get("record")
    if not rec:
        return _state("unreviewed", "red", True, "场次未审核")
    if rec.get("verdict") == "revise":
        return _state("revise", "red", True, "场次需修改", rec, rec.get("evidence"))
    if rec.get("verdict") == "hold":
        return _state("hold", "amber", True, "场次待定", rec, rec.get("evidence"))
    if rec.get("verdict") != "pass":
        return _state("unreviewed", "red", True, "场次不是通过", rec, rec.get("evidence"))
    # 场次只对 05+acting 负责；units/storyboard 变更不应把场次拖成待复核。
    ev = rec.get("evidence") or {}
    missing = [k for k in ("script", "acting") if not (ev.get(k) or {}).get("path")]
    if missing:
        return _state("pending", "amber", True,
                      "旧审批只绑 05，缺 08 表演证据：" + "、".join(missing),
                      rec, ev)
    now = scene_evidence(project, scene)
    for key in ("script", "acting"):
        cur = now.get(key) or {}
        old = ev.get(key) or {}
        if not cur or cur.get("sha256") != old.get("sha256"):
            return _state("pending", "amber", True,
                          f"场次证据已变：{key}", rec, ev)
    return _state("pass", "green", False, "场次通过", rec, ev)


def _shot_targets(scene: str, shot: str) -> list[str]:
    return [f"shot:{scene}/{shot}", f"{scene}/{shot}"]


def shot_state(project: Path, scene: str, shot: str) -> dict:
    st = {"record": None, "stale": False, "reason": "无审批记录"}
    for target in _shot_targets(scene, shot):
        cur = approvals.state(project, "shot", target)
        if cur.get("record"):
            st = cur
            break
    rec = st.get("record")
    if not rec:
        return _state("unreviewed", "amber", False, "镜头未审核", None, {})
    if rec.get("verdict") == "revise":
        return _state("revise", "red", True, "镜头需修改", rec, rec.get("evidence"))
    if rec.get("verdict") == "hold":
        return _state("hold", "red", True, "镜头待定", rec, rec.get("evidence"))
    if rec.get("verdict") != "pass":
        return _state("unreviewed", "amber", False, "镜头不是通过", rec, rec.get("evidence"))
    # 镜头只对 storyboard 负责；units 变更由覆盖关系重算，不让镜头直接 stale。
    ev = rec.get("evidence") or {}
    old_sb = (ev.get("storyboard") or {})
    if not old_sb.get("path") or not old_sb.get("sha256"):
        return _state("pending", "amber", True,
                      "镜头记录缺 storyboard 证据，需重审", rec, ev)
    if old_sb.get("path"):
        cur = _meta(project, current_storyboard_path(project, scene))
        if not cur or (old_sb.get("sha256") and cur.get("sha256") != old_sb.get("sha256")):
            return _state("stale", "red", True, "镜头分镜已变，需重审", rec, ev)
    return _state("pass", "green", False, "镜头通过", rec, ev)


def valid_shot_ids(project: Path, scene: str) -> list[str]:
    f = current_storyboard_path(project, scene)
    if not f:
        return []
    return re.findall(r"^### Shot (SC\d{2}-S\d{3})", f.read_text(encoding="utf-8"), re.M)


def unit_coverage(project: Path, scene: str) -> list[dict]:
    f = current_units_path(project, scene)
    if not f:
        return []
    import unitslib
    _header, rows = unitslib.parse_table(f.read_text(encoding="utf-8"))
    out = []
    for r in rows:
        uid = unitslib.cell(r, "单元").strip()
        shots_text = unitslib.cell(r, "内部镜号").strip()
        sec = unitslib.cell(r, "时长").strip()
        try:
            sec = float(sec)
        except Exception:
            sec = None
        out.append({
            "unit": uid,
            "shots": re.findall(r"SC\d{2}-S\d{3}", shots_text),
            "shotsText": shots_text,
            "frames": unitslib.cell(r, "帧数").strip(),
            "seconds": sec,
            "cut": unitslib.cell(r, "切点").strip(),
            "source": f.name,
        })
    return out


def _unit_obj(item: dict) -> dict:
    if not isinstance(item, dict):
        return {}
    u = item.get("unit") if isinstance(item.get("unit"), dict) else item
    return u if isinstance(u, dict) else {}


def _prompt_coverage(project: Path, scene: str) -> dict[str, list[str]]:
    try:
        return {str(u.get("id")): re.findall(r"SC\d{2}-S\d{3}", u.get("shots") or "")
                for u in vjobs.parse_units(project, scene)}
    except Exception:
        return {}


def _prompt_version_mismatch(project: Path, scene: str) -> bool:
    """09 的 shotcall-units 必须指向当前 08 storyboard/units 版本。"""
    d = project / vjobs.VP_DIR / scene
    try:
        f = vjobs.latest_prompt_file(d)
        if not f:
            return False
        units, err = vjobs.shots_block(f.read_text(encoding="utf-8"))
    except Exception:
        return False
    if err or not units:
        return False
    cur_u = current_units_path(project, scene)
    cur_s = current_storyboard_path(project, scene)
    rel_u = str(cur_u.relative_to(project)) if cur_u else ""
    rel_s = str(cur_s.relative_to(project)) if cur_s else ""
    for u in units:
        sg = str(u.get("sourceGenerationUnits") or "").replace("\\", "/")
        sp = str(u.get("sourceShotPlan") or "").replace("\\", "/")
        if sg and rel_u and sg != rel_u:
            return True
        if sp and rel_s and sp != rel_s:
            return True
    return False


def _active_by_unit(project: Path) -> dict[str, int]:
    out = {}
    try:
        for j in vjobs.list_jobs(project=project):
            if j.get("status") in ACTIVE_STATUSES and j.get("unit"):
                out[j["unit"]] = out.get(j["unit"], 0) + 1
    except Exception:
        pass
    return out


def review_gate(project: Path, scene: str, units: list, allow_duplicate: bool = False) -> dict:
    """场次 + 镜头 + units 版本 + 重复活动；返回可提交与否。"""
    reasons: list[dict] = []
    ss = scene_state(project, scene)
    scene_block = bool(ss.get("block"))
    if scene_block:
        reasons.append({"code": "SCENE_" + str(ss.get("status", "unknown")).upper(),
                        "level": ss.get("level", "red"), "block": True,
                        "message": ss.get("reason") or f"场次未通过：{scene}",
                        "scene": scene})

    cov = unit_coverage(project, scene)
    if not cov:
        # 兼容旧 prompt/旧项目：没有 08 units 时不套 N001 新门禁；
        # 但如果已有场次审批且是 revise/pending，仍必须拦住。
        reasons = []
        if ss.get("record") and ss.get("block"):
            reasons.append({"code": "SCENE_" + str(ss.get("status", "unknown")).upper(),
                            "level": ss.get("level", "red"), "block": True,
                            "message": ss.get("reason") or "场次未通过",
                            "scene": scene})
        return {"ok": not reasons, "canSubmit": not reasons, "scene": ss,
                "reasons": reasons, "units": [], "warnings": []}
    cov_by = {u["unit"]: u for u in cov}
    prompt_cov = _prompt_coverage(project, scene)
    mismatch = ((bool(prompt_cov) and ({u["unit"]: u["shots"] for u in cov} != prompt_cov))
                or _prompt_version_mismatch(project, scene))
    if mismatch:
        reasons.append({"code": "UNITS_PROMPT_MISMATCH", "level": "red", "block": True,
                        "message": "08 units 与 09 提示词覆盖不一致，禁止生成"})
    active = _active_by_unit(project)
    out_units = []
    for item in units or []:
        u = _unit_obj(item)
        uid = str(u.get("id") or "")
        actual = re.findall(r"SC\d{2}-S\d{3}", u.get("shots") or "")
        expected = (cov_by.get(uid) or {}).get("shots") or []
        unit_reasons = []
        level = "green"
        ok = True

        if not cov:
            unit_reasons.append({"code": "UNITS_MISSING", "level": "red", "block": True,
                                 "message": "没有可读的当前 units"})
        elif uid not in cov_by:
            unit_reasons.append({"code": "UNIT_UNKNOWN", "level": "red", "block": True,
                                 "message": f"单元 {uid} 不在当前 units"})
        elif set(actual) != set(expected):
            unit_reasons.append({"code": "UNIT_COVERAGE_MISMATCH", "level": "red", "block": True,
                                 "message": f"{uid} 覆盖不一致：08={expected} 提交={actual}"})

        for sid in (expected or actual):
            st = shot_state(project, scene, sid)
            if st.get("block"):
                unit_reasons.append({"code": "SHOT_" + str(st.get("status", "blocked")).upper(),
                                     "level": "red", "block": True,
                                     "message": f"{sid}：{st.get('reason')}",
                                     "shot": sid})
            elif st.get("status") == "unreviewed":
                unit_reasons.append({"code": "SHOT_UNREVIEWED", "level": "amber", "block": False,
                                     "message": f"{sid} 未审核（黄灯）", "shot": sid})

        if active.get(uid) and not allow_duplicate:
            unit_reasons.append({"code": "DUPLICATE_ACTIVE", "level": "red", "block": True,
                                 "message": f"{uid} 已有 {active[uid]} 条活动任务"})
        if scene_block:
            unit_reasons.insert(0, {"code": "SCENE_BLOCK", "level": "red", "block": True,
                                    "message": ss.get("reason") or "场次未通过"})

        if any(r.get("level") == "red" and r.get("block") for r in unit_reasons):
            level, ok = "red", False
        elif any(r.get("level") == "amber" for r in unit_reasons):
            level, ok = "amber", True
        reasons.extend([{**r, "unit": uid} for r in unit_reasons])
        out_units.append({"unit": uid, "ok": ok, "level": level,
                          "reasons": [r["code"] for r in unit_reasons]})

    blocked = any(r.get("block") for r in reasons) or any(not u["ok"] for u in out_units)
    return {
        "ok": not blocked,
        "canSubmit": not blocked,
        "scene": ss,
        "reasons": reasons,
        "units": out_units,
        "warnings": [r for r in reasons if r.get("level") == "amber" and not r.get("block")],
    }
