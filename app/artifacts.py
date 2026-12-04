# -*- coding: utf-8 -*-
"""成果登记：只读解析项目的 00-项目管理/artifact-state.json，并核对文件现状。

约定：**本模块不写项目文件**。登记表由项目自己的工具维护，
我们只读取 + 计算"文件是否被改过 / 依赖是否失效"。
"""
import hashlib
import json
import re
from pathlib import Path

import stages

STATE_FILE = "00-项目管理/artifact-state.json"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_registry(project: Path) -> dict:
    f = project / STATE_FILE
    if not f.exists():
        return {"exists": False, "artifacts": [], "current": {}}
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except Exception as e:
        return {"exists": True, "error": f"{e}", "artifacts": [], "current": {}}
    arts = d.get("artifacts") or []
    # 同一份提示词曾被登记成「（音色版）」「（修台词版）」等不同 kind，
    # 导致每个都自称当前版；这里在读取时归一，避免界面出现多个当前。
    for a in arts:
        k = a.get("kind") or ""
        if k.startswith("09 视频提示词") and not k.startswith("09 视频提示词::"):
            a["kind"] = "09 视频提示词"
    return {"exists": True, "registryPath": STATE_FILE,
            "artifacts": arts, "current": d.get("current") or {},
            "schemaVersion": d.get("schema_version")}


SKIP_DIRS = ("生成结果", "候选图片", "资产绑定", "历史版本", "工作台", "_develop-work",
             "trailer", "废图", "旧版本", "聊天附件")
DOC_EXT = (".md", ".json", ".txt", ".yaml", ".yml")
VERSIONED = __import__("re").compile(r"-v(\d{3})(-\d+)?\.(?:md|json|txt|ya?ml)$")


REF2VA_NAME = __import__("re").compile(r"/minimax-h3-ref2va-v(\d{3})(-\d+)?\.md$")


def family_of(path: str) -> tuple:
    """把一个文件归到"同一份文档的第几版"：返回 (家族键, 版本号)。

    minimax-h3-ref2va-vNNN.md 与 minimax-h3-vNNN.md 是同一份提示词的两个命名，
    归并到同一家族，避免出现两个"当前版"。
    """
    norm = REF2VA_NAME.sub(r"/minimax-h3-v\1\2.md", path)
    m = VERSIONED.search(norm)
    if not m:
        return (norm, 0)
    return (VERSIONED.sub("", norm), int(m.group(1)))


def scan_unregistered(project: Path, known: set, known_versions: dict = None) -> list:
    """目录里有、登记表里没有的文档。

    只保留"比该文档当前最新登记版本更新"的文件；历史版本不再列出。
    家族从未登记过的（全新文档）一律保留。
    """
    known_versions = known_versions or {}
    out = []
    for s in stages.STAGES:
        d = project / s["dir"]
        if not d.is_dir():
            continue
        for f in d.rglob("*"):
            if not f.is_file() or f.suffix.lower() not in DOC_EXT:
                continue
            rel = str(f.relative_to(project))
            if rel in known:
                continue
            if any(part in rel for part in SKIP_DIRS):
                continue
            if f.name.startswith(("原生草稿", "manualDraft")):
                continue
            if not VERSIONED.search(f.name):      # 只认带版本号的成果文档
                continue
            fam, ver = family_of(rel)
            top = known_versions.get(fam)
            if top is not None and ver <= top:    # 比已登记的最新版旧或相同 → 不列
                continue
            out.append({
                "path": rel, "stage": s["no"], "name": f.name,
                "sizeKB": round(f.stat().st_size / 1024),
                "mtime": int(f.stat().st_mtime),
                "time": __import__("time").strftime("%m-%d %H:%M", __import__("time").localtime(f.stat().st_mtime)),
            })
    return sorted(out, key=lambda x: x["mtime"], reverse=True)


def signature(project: Path) -> str:
    """轻量指纹：只统计各阶段目录里文档的路径+大小+修改时间，不读内容。"""
    import hashlib
    parts = []
    for s in stages.STAGES:
        d = project / s["dir"]
        if not d.is_dir():
            continue
        for f in sorted(d.rglob("*")):
            if f.is_file() and f.suffix.lower() in DOC_EXT:
                st = f.stat()
                parts.append(f"{f.relative_to(project)}|{st.st_size}|{int(st.st_mtime)}")
    reg = project / STATE_FILE
    if reg.exists():
        st = reg.stat()
        parts.append(f"{STATE_FILE}|{st.st_size}|{int(st.st_mtime)}")
    return hashlib.sha1("\n".join(parts).encode()).hexdigest()[:16]


UNITS_BLOCK = re.compile(r"```shotcall-units\n(.*?)\n```", re.S)


def _prompt_block_units(project: Path, rel: str) -> str:
    """提示词数据块里记录的来源 units 路径（sourceGenerationUnits）。"""
    try:
        txt = (project / rel).read_text(encoding="utf-8")
    except Exception:
        return ""
    m = UNITS_BLOCK.search(txt)
    if not m:
        return ""
    try:
        raw = json.loads(m.group(1))
    except Exception:
        return ""
    units = raw.get("units") if isinstance(raw, dict) else raw
    srcs = {u.get("sourceGenerationUnits") for u in (units or [])
            if isinstance(u, dict) and u.get("sourceGenerationUnits")}
    if not srcs:
        return ""
    return sorted(srcs)[-1]


def build(project: Path) -> dict:
    """返回 {stages:[...], artifacts:[...], summary:{...}}"""
    reg = load_registry(project)
    raw = reg["artifacts"]

    known = {}
    for a in raw:
        p = a.get("path") or ""
        f = project / p
        now_sha = None
        exists = f.exists()
        if exists:
            try:
                now_sha = _sha256(f)
            except Exception:
                now_sha = None
        recorded = a.get("sha256")
        if not exists:
            file_state = "missing"
        elif now_sha and recorded and now_sha != recorded:
            file_state = "modified"
        else:
            file_state = "ok"

        known[p] = {
            "path": p,
            "kind": a.get("kind", ""),
            "scope": a.get("scope", ""),
            "status": stages.STATUS_MAP.get(a.get("status", ""), "unknown"),
            "statusText": a.get("status", ""),
            "sha256": recorded,
            "shaNow": now_sha,
            "fileState": file_state,
            "exists": exists,
            "sizeKB": round(f.stat().st_size / 1024) if exists else 0,
            "mtime": f.stat().st_mtime if exists else None,
            "dependsOn": a.get("depends_on") or [],
            "createdAt": a.get("created_at"),
            "confirmedAt": a.get("confirmed_at"),
            "stage": stages.stage_of_kind(a.get("kind", "")) or stages.stage_of_path(p),
        }

    # 同族旧草稿自动视为历史已替代：例如 09b 已确认 v012 后，v010/v011 不再算待确认
    confirmed_max = {}
    for item in known.values():
        fam, ver = family_of(item["path"])
        if item["status"] == "confirmed":
            confirmed_max[fam] = max(confirmed_max.get(fam, 0), ver)
    for item in known.values():
        fam, ver = family_of(item["path"])
        top = confirmed_max.get(fam, 0)
        if ver >= top or not top:
            continue
        # 同族已有更高版本被确认：旧版一律是历史，不该继续算「上游过期」
        # （否则侧栏会把早就不用的 v002 统计成"4 上游过期"，作者以为当前成果出问题）
        item["status"] = "superseded"
        item["statusText"] = "历史已替代"
        item["supersededBy"] = "同族更高版本已确认"
        item["staleDeps"] = []

    # 依赖失效判定：缺失 / 改动 / 仍是草稿 / 上游已更新到新版本（含传递）
    fam_max = {}
    for pth in known:
        fam, ver = family_of(pth)
        fam_max[fam] = max(fam_max.get(fam, 0), ver)

    memo = {}

    def stale_of(item, stack=()):
        pth = item["path"]
        if pth in memo:
            return memo[pth]
        if pth in stack:                     # 环：不算过期，避免死循环
            return []
        out_reasons = []
        for dep_path in item.get("dependsOn") or []:
            dep = known.get(dep_path)
            if not dep:
                out_reasons.append({"path": dep_path, "reason": "未登记"})
                continue
            if not dep.get("exists"):
                out_reasons.append({"path": dep_path, "reason": "文件缺失"})
                continue
            if dep.get("fileState") == "modified":
                out_reasons.append({"path": dep_path, "reason": "上游已改动"})
                continue
            fam, ver = family_of(dep_path)
            top = fam_max.get(fam, ver)
            if top > ver:
                out_reasons.append({"path": dep_path,
                                    "reason": f"上游已更新到 v{top:03d}"})
                continue
            if dep.get("status") == "draft":
                out_reasons.append({"path": dep_path, "reason": "上游仍是草稿"})
                continue
            if stale_of(dep, stack + (pth,)):     # 传递：上游的上游过期
                out_reasons.append({"path": dep_path, "reason": "上游的上游已过期"})
        memo[pth] = out_reasons
        return out_reasons

    for item in known.values():
        item["staleDeps"] = stale_of(item)
        # 历史版本不再参与「当前成果」的告警（上面的清空会被这行覆盖，必须放后面）
        if item["status"] == "superseded":
            item["staleDeps"] = []

    # 09 内容来源检查：认可上游只改依赖指向，不改文件内容。
    # 提示词块里记着它是从哪版 units 编译的；和当前确认的 units 不一致就该重跑 09，
    # 否则界面会显示「已确认-当前」，却still 用着上一版（待补）的参考图。
    units_by_scene = {}
    for pth, it in known.items():
        if it.get("kind") != "08 生成单元" or it.get("status") != "confirmed":
            continue
        sc = it.get("scope") or ""
        _fam, ver = family_of(pth)
        if sc not in units_by_scene or ver > units_by_scene[sc][0]:
            units_by_scene[sc] = (ver, pth)
    for it in known.values():
        if not str(it.get("kind") or "").startswith("09") or it.get("status") != "confirmed":
            continue
        cur = units_by_scene.get(it.get("scope") or "")
        if not cur:
            continue
        src = _prompt_block_units(project, it.get("path") or "")
        if src and src != cur[1]:
            it["recompileNote"] = (f"提示词仍从 {Path(src).name} 编译，当前已确认的是 "
                                   f"{Path(cur[1]).name}；需要重跑 09 才会用上新场景图")

    arts = sorted(known.values(), key=lambda x: (x["stage"], x["path"]))
    known_versions = {}
    for pth in known:
        fam, ver = family_of(pth)
        known_versions[fam] = max(known_versions.get(fam, 0), ver)
    unreg = scan_unregistered(project, set(known.keys()), known_versions)

    out_stages = []
    for s in stages.STAGES:
        items = [a for a in arts if a["stage"] == s["no"]]
        counts = {"draft": 0, "confirmed": 0, "superseded": 0, "conclusion": 0, "expired": 0}
        for a in items:
            if a["status"] in counts:
                counts[a["status"]] += 1
        d = project / s["dir"]
        out_stages.append({
            "no": s["no"], "name": s["name"], "dir": s["dir"], "desc": s["desc"],
            "exists": d.exists(),
            "fileCount": sum(1 for _ in d.rglob("*") if _.is_file()) if d.exists() else 0,
            "artifacts": len({(a.get("kind", ""), a.get("model", "")) for a in items}),
            "counts": counts,
            "staleDeps": sum(1 for a in items
                             if a["staleDeps"] and a["status"] != "superseded"),
            "modifiedFiles": sum(1 for a in items if a["fileState"] == "modified"),
            "missingFiles": sum(1 for a in items if a["fileState"] == "missing"),
            # 阶段状态：有确认就算推进过；有草稿未确认则"待确认"
            "state": ("blocked" if any(a["fileState"] == "missing" for a in items)
                      else "draft" if counts["draft"]
                      else "confirmed" if counts["confirmed"]
                      else "conclusion" if counts["conclusion"]
                      else "empty" if not items
                      else "superseded"),
        })

    summary = {
        "unregistered": len(unreg),
        "total": len(arts),
        "draft": sum(1 for a in arts if a["status"] == "draft"),
        "confirmed": sum(1 for a in arts if a["status"] == "confirmed"),
        "superseded": sum(1 for a in arts if a["status"] == "superseded"),
        "conclusion": sum(1 for a in arts if a["status"] == "conclusion"),
        "expired": sum(1 for a in arts if a["status"] == "expired"),
        "modified": sum(1 for a in arts if a["fileState"] == "modified"),
        "missing": sum(1 for a in arts if a["fileState"] == "missing"),
        "staleDeps": sum(1 for a in arts
                         if a["staleDeps"] and a["status"] != "superseded"),
    }
    return {"exists": reg["exists"], "registryPath": STATE_FILE,
            "stages": out_stages, "artifacts": arts,
            "unregistered": unreg, "summary": summary}
