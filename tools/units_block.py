#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""units 表 → shotcall-units 数据块。

用法：
    python3 tools/units_block.py <units-vNNN.md> [--project 项目根] [--check 提示词.md]

设计要点：
- 08 的 units-vNNN.md 是唯一事实源；提示词里的 shotcall-units 由本脚本生成，禁止手写。
- 图与音色写资产 ID；图片经绑定表解析成路径，音色按 voices.json 或命名约定解析。
- --check 会重新生成并与提示词里的块逐字节比对，用于登记前硬校验。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"
sys.path.insert(0, str(APP))

TABLE_COLS = ["单元", "内部镜号", "切点", "帧数", "时长", "身份图", "场景图", "音色", "对白", "chainFrom", "风险顺序"]
SHOT_RE = re.compile(r"SC\d{2}-S\d{3}")
FPS = 24
MODEL = "minimax-h3"
FORMAT = "MiniMax H3"


def parse_table(md: str) -> tuple[dict, list]:
    """返回 (header_map, rows)；header_map 是 列名 -> 列序号。"""
    lines = [l for l in md.splitlines() if l.strip().startswith("|")]
    header = None
    for i, line in enumerate(lines):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if "单元" in cells and ("帧数" in cells or "内部镜号" in cells):
            header = {c: j for j, c in enumerate(cells)}
            rest = lines[i + 1:]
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
    if explicit:
        return Path(explicit).resolve()
    hits = sorted(scene_dir.glob("storyboard-v*.md")) or sorted(scene_dir.parent.glob("storyboard-v*.md"))
    if not hits:                       # 测试目录里可能叫 06-shot-list.md
        hits = sorted(scene_dir.parent.rglob("0*-shot-list.md"))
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

        images, roles = [], []
        for aid in split_ids(cell(r, "身份图")) + split_ids(cell(r, "场景图")):
            img = resolve_image(project, aid, bindings)
            if img in images:
                continue
            images.append(img)
            roles.append({"index": len(images), "label": aid, "assetId": aid.replace("／", "--"), "role": role_of(aid)})

        audios, aroles = [], []
        for aid in split_ids(cell(r, "音色")):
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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("units_md")
    ap.add_argument("--project", default=None)
    ap.add_argument("--check", default=None, help="提示词文件；重新生成并比对其中的 shotcall-units 块")
    ap.add_argument("--storyboard", default=None, help="分镜文件；默认在同目录或上级目录找 storyboard-v*.md")
    args = ap.parse_args()

    units_md = Path(args.units_md).resolve()
    project = Path(args.project).resolve() if args.project else units_md.parents[1]
    blk = build_block(project, units_md, args.storyboard)
    text = normalize(blk)

    if args.check:
        prompt = Path(args.check).read_text(encoding="utf-8")
        m = re.search(r"```shotcall-units\n(\{.*?\})\n```", prompt, re.S)
        if not m:
            print("✗ 提示词里没有 shotcall-units 块", file=sys.stderr)
            return 1
        embedded = normalize(json.loads(m.group(1)))
        if embedded != text:
            print("✗ 数据块与 units 表不一致；请重新运行本脚本并替换", file=sys.stderr)
            import difflib
            for line in list(difflib.unified_diff(embedded.splitlines(), text.splitlines(),
                                                  "提示词块", "由 units 生成", lineterm=""))[:40]:
                print(line, file=sys.stderr)
            return 1
        print("✓ 数据块与 units 表一致", file=sys.stderr)
        return 0

    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
