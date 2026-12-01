# -*- coding: utf-8 -*-
"""units 表解析与 shotcall-units 生成（库）。

08 的 units-vNNN.md 是唯一事实源；提示词里的块由这里生成。
CLI 见 tools/units_block.py。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

TABLE_COLS = ["单元", "内部镜号", "切点", "帧数", "时长", "身份图", "场景图", "音色", "对白", "chainFrom", "风险顺序"]
SHOT_RE = re.compile(r"SC\d{2}-S\d{3}")
FPS = 24
MODEL = "minimax-h3"
FORMAT = "MiniMax H3"
TABLE_COLS = ["单元", "内部镜号", "切点", "帧数", "时长", "身份图", "场景图", "音色", "对白", "chainFrom", "风险顺序"]
SHOT_RE = re.compile(r"SC\d{2}-S\d{3}")
FPS = 24
MODEL = "minimax-h3"
FORMAT = "MiniMax H3"


def parse_table(md: str) -> tuple[dict, list]:
    """返回 (header_map, rows)；只取第一张单元表。

    正文后面可能还有“帧级分镜”表（单元/镜号/帧范围…），不能再被当成单元行。
    """
    lines = [l for l in md.splitlines() if l.strip().startswith("|")]
    header = None
    rest = []
    for i, line in enumerate(lines):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if "单元" in cells and "内部镜号" in cells and "帧数" in cells:
            header = {c: j for j, c in enumerate(cells)}
            for l2 in lines[i + 1:]:
                c2 = [c.strip() for c in l2.strip().strip("|").split("|")]
                if c2 and re.fullmatch(r"U\d{1,3}", c2[0] or ""):
                    rest.append(l2)
                elif rest:
                    break
            break
    if header is None:
        raise SystemExit("找不到单元表头（需要包含「单元」和「帧数/内部镜号」的表格）")
    missing = [c for c in TABLE_COLS if c not in header and c not in ("时长", "风险顺序", "切点")]
    if missing:
        raise SystemExit("表头缺少列：" + "、".join(missing))

    rows = []
    for line in rest:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cells or not re.fullmatch(r"U\d{1,3}", cells[0] or ""):
            continue
        rows.append({name: (cells[idx] if idx < len(cells) else "") for name, idx in header.items()})
    if not rows:
        raise SystemExit("表头之后没有找到 U 开头的单元行")
    return header, rows


def cell(row: dict, name: str) -> str:
    """按列名前缀取值，兼容「时长(秒)」「切点(秒)」这类带单位的表头。"""
    if name in row:
        return row[name]
    for k, v in row.items():
        if k.startswith(name):
            return v
    return ""


PENDING = "待补"


def is_pending(text: str) -> bool:
    return PENDING in (text or "")


def split_ids(cell_text: str) -> list:
    return [x.strip() for x in re.split(r"[、，,;；+\s]+", cell_text or "") if x.strip() and x.strip() not in ("—", "-", "无")]


def load_voices(project: Path) -> dict:
    p = project / "00-项目管理/工作台/voices.json"
    if p.is_file():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def resolve_image(project: Path, aid: str, bindings: dict) -> str:
    rec = bindings.get(aid) or bindings.get(aid.split("／")[0]) or {}
    img = (rec.get("image") or "").strip()
    if not img:
        raise SystemExit(f"资产 {aid} 没有绑定图；先在资产页绑定，或在 units 表里换成有图的资产")
    if not (project / img).is_file():
        raise SystemExit(f"资产 {aid} 的绑定文件不存在：{img}")
    return img


def resolve_voice(project: Path, aid: str, voices: dict, names: dict = None) -> str:
    if "/" in aid:                       # 直接写路径
        if not (project / aid).is_file():
            raise SystemExit(f"音色文件不存在：{aid}")
        return aid
    hit = voices.get(aid) or voices.get(aid.split("／")[0])
    if hit:
        if not (project / hit).is_file():
            raise SystemExit(f"音色映射指向的文件不存在：{hit}")
        return hit
    # 约定回退：资产名里的角色名 + "音色参考.wav"
    name = ((names or {}).get(aid) or "").split("·")[0].strip()
    if name:
        cand = f"07-图像资产/角色音色/{name}音色参考.wav"
        if (project / cand).is_file():
            print(f"[提示] {aid} 未配置 voices.json，按命名约定解析为 {cand}", file=sys.stderr)
            return cand
    raise SystemExit(f"音色 {aid} 无法解析：请在 00-项目管理/工作台/voices.json 里写 {{\"{aid}\": \"路径.wav\"}}")


def role_of(aid: str) -> str:
    return "identity" if aid.upper().startswith("C") else "scene"


def find_storyboard(scene_dir: Path, explicit: str = None):
    """只在同目录找 storyboard；跨目录时用 --storyboard 显式指定。

    不做 rglob：units 文件若在临时目录，上级可能是根目录，会扫全盘。
    """
    if explicit:
        return Path(explicit).resolve()
    hits = sorted(scene_dir.glob("storyboard-v*.md"))
    return hits[0] if hits else None


def build_block(project: Path, md_path: Path, storyboard_hint: str = None) -> dict:
    import assetsdb

    md = md_path.read_text(encoding="utf-8")
    _, rows = parse_table(md)
    bindings = assetsdb.parse_bindings(project)
    voices = load_voices(project)
    try:
        data = assetsdb.build(project)
        names = {str(a.get("id", "")).split("／")[0]: a.get("name", "") for a in data.get("assets") or []}
    except Exception:
        names = {}

    scene_dir = md_path.parent
    storyboard = find_storyboard(scene_dir, storyboard_hint)
    def rel(p: Path) -> str:
        try:
            return str(p.relative_to(project))
        except ValueError:
            return str(p)

    rel_units = rel(md_path)
    rel_board = rel(storyboard) if storyboard else rel_units

    units, errors = [], []
    for r in rows:
        uid = cell(r, "单元").strip()
        shots = SHOT_RE.findall(cell(r, "内部镜号") or "")
        if not shots:
            errors.append(f"{uid}: 内部镜号为空或格式不是 SC01-S010")
        try:
            frames = int(re.sub(r"[^\d]", "", cell(r, "帧数")) or 0)
        except ValueError:
            frames = 0
        if not frames:
            errors.append(f"{uid}: 帧数无法解析")
            continue
        if (frames - 5) % 17 != 0 or not (124 <= frames <= 362):
            errors.append(f"{uid}: 帧数 {frames} 不是 17n+5 或不在 124–362")
        duration = round(frames / FPS, 6)
        claimed = cell(r, "时长")
        m = re.search(r"[\d.]+", claimed or "")
        if m and abs(float(m.group()) - duration) > 0.01:
            errors.append(f"{uid}: 表里时长 {m.group()} 与帧数算出的 {duration:.3f} 不一致")

        images, roles, pending = [], [], []
        for slot, col in (("identity", "身份图"), ("scene", "场景图")):
            raw = cell(r, col)
            for seg in re.split(r"[；;]", raw or ""):
                seg = seg.strip()
                if not seg or seg in ("无", "—", "-"):
                    continue
                if is_pending(seg):
                    pending.append({"slot": slot, "label": seg})
                    continue
                for aid in split_ids(seg):
                    img = resolve_image(project, aid, bindings)
                    if img in images:
                        continue
                    images.append(img)
                    roles.append({"index": len(images), "label": aid,
                                  "assetId": aid.replace("／", "--"), "role": role_of(aid)})

        audios, aroles = [], []
        for seg in re.split(r"[；;]", cell(r, "音色") or ""):
            seg = seg.strip()
            if not seg or seg in ("无", "—", "-"):
                continue
            if is_pending(seg):
                pending.append({"slot": "voice", "label": seg})
                continue
            aid = seg.split("--")[-1].strip()
            aud = resolve_voice(project, aid, voices, names)
            audios.append(aud)
            aroles.append({"index": len(audios), "label": aid, "assetId": aid.replace("／", "--"), "role": "voice-identity"})

        cf = (cell(r, "chainFrom") or "").strip()
        units.append({
            "id": uid,
            "shotIds": shots,
            "duration": duration,
            "modelId": MODEL,
            "promptFormat": FORMAT,
            "promptStatus": "compiled",
            "aspectRatio": "16:9",
            "referenceImages": images,
            "pendingAssets": pending,
            "referenceImageRoles": roles,
            "referenceAudios": audios,
            "referenceAudioRoles": aroles,
            "chainFrom": None if cf in ("", "null", "—", "-", "无") else cf,
            "continuation": "state-only; no video continuation input",
            "sourceShotPlan": rel_board,
            "sourceGenerationUnits": rel_units,
        })

    if errors:
        raise SystemExit("units 表有问题：\n  " + "\n  ".join(errors))
    total = sum(u["duration"] for u in units)
    print(f"[units] {len(units)} 个单元，合计 {round(total,3)} 秒", file=sys.stderr)
    return {"schemaVersion": 1, "units": units}


def normalize(blk: dict) -> str:
    return json.dumps(blk, ensure_ascii=False, indent=2)
