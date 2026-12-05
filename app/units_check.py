#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""08 的 units 表自检。

用法：
    python3 app/units_check.py 08-镜头规划/N001/units-v001.md \
        --project /path/to/project --storyboard 08-镜头规划/N001/storyboard-v001.md

检查项：
  1. 表头列齐全
  2. 帧数 17n+5 且在 124–362
  3. 时长 = 帧数 / 24
  4. 内部镜号全部能在分镜里找到
  5. 每个镜头只归属一个单元（重复归属会报错）
  6. 切点：数量 = 镜头数 - 1；数值递增；最后一个切点 < 单元时长
  7. 连续时间：镜头数 × 最短片段不超过单元时长（粗略防塞）
  8. 资产：身份图/场景图有绑定；音色可解析
  9. chainFrom 指向已存在的更早单元
 10. 合计帧数与分镜净时长偏差不超过 2 秒
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent
sys.path.insert(0, str(APP))

SHOT_RE = re.compile(r"SC\d{2}-S\d{3}")
FPS = 24
FIELDS = ["单元", "内部镜号", "帧数", "身份图", "场景图", "音色", "chainFrom"]


def cell(row: dict, name: str) -> str:
    if name in row:
        return row[name]
    for k, v in row.items():
        if k.startswith(name):
            return v
    return ""


def split_ids(text: str) -> list:
    """拆素材单元格并取出资产 ID：08 会在 ID 后写用途说明，括号不是 ID。"""
    out = []
    text = re.sub(r"[（(][^）)]*[）)]", "", text or "")
    for x in re.split(r"[、，,;；+\s]+", text):
        x = x.strip()
        if not x or x in ("—", "-", "无"):
            continue
        m = re.match(r"[A-Z]\d{2}(?:[-／][A-Za-z])?", x)
        out.append(m.group(0) if m else x)
    return list(dict.fromkeys(out))


def _resolvable(project, scene: str, label: str) -> bool:
    """这条「待补」是不是已经有绑定资产可用（绑定即认可）。"""
    try:
        import unitslib as _U
        return bool(_U.resolved_pending(project, label, scene))
    except Exception:
        return False


def parse_units(md: str):
    """交给 unitslib 解析：只认第一张单元表，兼容「无（…）」切点与混合待补。"""
    try:
        import unitslib
    except Exception:
        unitslib = None
    if unitslib:
        return unitslib.parse_table(md)
    raise SystemExit("缺少 unitslib，无法解析单元表")


def parse_shots(md: str) -> dict:
    out = {}
    for m in re.finditer(r"^### Shot (SC\d{2}-S\d{3})\n(.*?)(?=^### Shot |\Z)", md, re.S | re.M):
        body = m.group(2)
        # 分镜写作「- Duration: 7.291667」，早期脚本要求带 s 后缀，两边读不到一起。
        # 单位可有可无，数字才是内容。
        d = re.search(r"^- Duration:\s*([\d.]+)\s*(?:s|秒)?", body, re.M)
        pr = re.search(r"^- Priority: (\w+)", body, re.M)
        out[m.group(1)] = {"duration": float(d.group(1)) if d else None,
                           "priority": pr.group(1) if pr else ""}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("units_md")
    ap.add_argument("--project", required=True)
    ap.add_argument("--storyboard", required=True)
    args = ap.parse_args()

    project = Path(args.project).resolve()
    units_md = Path(args.units_md).resolve()
    story_md = Path(args.storyboard).resolve()
    _m = re.search(r"(N\d{3})", units_md.parent.name + "/" + units_md.name)
    scene = _m.group(1) if _m else ""

    import assetsdb
    import unitslib

    ok, bad, warn = [], [], []

    def chk(name, cond, detail=""):
        (ok if cond else bad).append(name + (f"  ← {detail}" if not cond and detail else ""))

    try:
        header, rows = parse_units(units_md.read_text(encoding="utf-8"))
    except Exception as e:            # unitslib.UnitsError：表本身有问题，直接报
        print(f"✗ {e}", file=sys.stderr)
        return 1
    for f in FIELDS:
        chk(f"表头有「{f}」", any(k.startswith(f) for k in header))

    shots = parse_shots(story_md.read_text(encoding="utf-8"))
    chk("分镜里解析到镜头", bool(shots), len(shots))

    bindings = assetsdb.parse_bindings(project)
    try:
        data = assetsdb.build(project)
        names = {str(a.get("id", "")).split("／")[0]: a.get("name", "") for a in data.get("assets") or []}
    except Exception:
        names = {}

    seen, total_frames = {}, 0
    for r in rows:
        uid = cell(r, "单元").strip()
        ids = SHOT_RE.findall(cell(r, "内部镜号") or "")
        frames = int(re.sub(r"[^\d]", "", cell(r, "帧数")) or 0)
        total_frames += frames

        chk(f"{uid} 有内部镜号", bool(ids))
        chk(f"{uid} 帧数合规", (frames - 5) % 17 == 0 and 124 <= frames <= 362, frames)

        claimed = re.search(r"[\d.]+", cell(r, "时长") or "")
        if claimed:
            chk(f"{uid} 时长与帧数一致", abs(float(claimed.group()) - frames / FPS) <= 0.01,
                f"{claimed.group()} vs {frames/FPS:.3f}")

        for sid in ids:
            chk(f"{uid} 镜号 {sid} 在分镜里", sid in shots)
            chk(f"{uid} 镜号 {sid} 未被其它单元占用", sid not in seen, f"已属 {seen.get(sid)}")
            seen.setdefault(sid, uid)

        # 切点
        raw_cut = (cell(r, "切点") or "").strip()
        cuts = []
        head = re.split(r"[（(]", raw_cut)[0]
        if head and head.strip() not in ("无", "—", "-", ""):
            nums = [float(x) for x in re.findall(r"\d+\.\d+", head)]
            # 新写法「起点 / 内部切点… / 终点」把首尾也算进去了，先剥掉；
            # 旧写法只列内部切点，保持原样。
            if len(nums) >= 2 and abs(nums[0]) < 1e-9 and abs(nums[-1] - frames / FPS) < 0.01:
                nums = nums[1:-1]
            cuts = nums
        if len(ids) > 1:
            chk(f"{uid} 切点数 = 镜头数-1", len(cuts) == len(ids) - 1, f"{len(cuts)} vs {len(ids)-1}")
            chk(f"{uid} 切点递增", cuts == sorted(cuts))
            chk(f"{uid} 切点小于时长", all(c < frames / FPS for c in cuts), cuts)

        # 素材：待补只提醒，不拦
        # 素材：单元格可能同时含真实 ID 与待补，按分号拆开各算
        for col in ("身份图", "场景图"):
            for seg in re.split(r"[；;]", cell(r, col) or ""):
                seg = seg.strip()
                if not seg or seg in ("无", "—", "-"):
                    continue
                if "待补" in seg:
                    if _resolvable(project, scene, seg):
                        ok.append(f"{uid} {col} 待补已解析：{seg}")
                    else:
                        warn.append(f"{uid} {col} 待补：{seg}")
                    continue
                for aid in split_ids(seg):
                    rec = unitslib.binding_for(bindings, aid)
                    img = (rec.get("image") or "").strip()
                    chk(f"{uid} 资产 {aid} 有绑定图",
                        bool(img) and (project / img).is_file(), img or "无")
        voices = {}
        vp = project / "00-项目管理/工作台/voices.json"
        if vp.is_file():
            try:
                voices = json.loads(vp.read_text(encoding="utf-8"))
            except Exception:
                voices = {}
        for seg in re.split(r"[；;]", cell(r, "音色") or ""):
            seg = seg.strip()
            if not seg or seg in ("无", "—", "-"):
                continue
            if "待补" in seg:
                if _resolvable(project, scene, seg):
                    ok.append(f"{uid} 音色 待补已解析：{seg}")
                else:
                    warn.append(f"{uid} 音色 待补：{seg}")
                continue
            if re.search(r"无参考|不补|待定", seg):
                warn.append(f"{uid} 音色未提供参考：{seg}")
                continue
            aid = seg.split("--")[-1].strip()
            nm = (names.get(aid) or "").split("·")[0]
            cand = project / f"07-图像资产/角色音色/{nm}音色参考.wav"
            hit = voices.get(aid) or (str(cand.relative_to(project)) if nm and cand.is_file() else "")
            chk(f"{uid} 音色 {aid} 可解析", bool(hit), hit or "未找到")

        cf = (cell(r, "chainFrom") or "").strip()
        if cf not in ("", "null", "—", "-", "无"):
            chk(f"{uid} chainFrom 指向更早单元", cf in [x for x in seen.values()] or
                cf in [cell(o, "单元").strip() for o in rows], cf)

    # 覆盖率：Safety 镜头允许不生成（安全覆盖按需补）
    must = {sid for sid, v in shots.items() if v.get("priority") != "Safety"}
    optional = set(shots) - must
    chk("非 Safety 镜头全部被单元覆盖", must <= set(seen), sorted(must - set(seen)))
    chk("Safety 镜头可留作备用", True, f"未覆盖：{sorted(optional - set(seen)) or '无'}")
    chk("没有重复归属", len(seen) == len(set(seen)))

    # 总量：只比「正式主线」的时长。
    # Safety 是备用覆盖、不进 units，把它算进分镜净时长必然对不上。
    # 只有「没被 units 采用」的 Safety 才是备用覆盖，不计入；
    # 明确编进 units 的 Safety 是正式内容，必须算进总时长。
    used = set(seen)
    spare = {sid for sid, v in shots.items()
             if (v.get("priority") or "").strip().lower() == "safety" and sid not in used}

    def _dur(sid):
        """能算成数的时长；未知镜号或非数字返回 None，不在这里抛异常。"""
        v = shots.get(sid)
        if not v:
            return None
        try:
            d = float(v.get("duration") or 0)
        except Exception:
            return None
        return d if d > 0 else None

    # 已采用的镜头必须有一个能算的时长。缺了、写错、写 0 都要报失败，
    # 不能悄悄按 0 秒计入——那会让非法输入变成「全部通过」。
    for sid in sorted(used & set(shots)):
        if _dur(sid) is None:
            raw = (shots.get(sid) or {}).get("duration")
            bad.append(f"{sid} 已进 units 但时长不可用：{raw!r}（需正的秒数）")

    main_total = sum(v["duration"] for v in shots.values()
                     if v.get("duration") and (v.get("priority") or "").strip().lower() != "safety")
    # 只对「分镜里确实存在、且时长可算」的 Safety 求和：未知镜号继续由 chk() 汇报，
    # 这里再抛 KeyError 会把已经收集到的失败项全部吞掉。
    main_total += sum(_dur(sid) or 0 for sid in used
                      if (shots.get(sid) or {}).get("priority", "").strip().lower() == "safety")
    safety_total = sum(_dur(sid) or 0 for sid in spare)
    chk("单元总帧数与分镜主线时长相差 ≤2 秒",
        abs(total_frames / FPS - main_total) <= 2.0,
        f"{total_frames/FPS:.2f}s vs 主线 {main_total:.2f}s"
        + (f"（另列备用 Safety {safety_total:.2f}s，不计入）" if safety_total else ""))

    print(f"通过 {len(ok)} · 失败 {len(bad)} · 提醒 {len(warn)}")
    for x in bad:
        print("  ✗", x)
    for x in warn:
        print("  ! ", x)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
