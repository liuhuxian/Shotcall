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


class UnitsError(ValueError):
    """units 表或资产绑定有问题。

    这里必须是 Exception 子类：服务端登记时会调 build_block，
    SystemExit 会绕过 except Exception 并把 HTTP 连接直接掐断，
    前台只能看到 TypeError: Failed to fetch。
    """


def parse_table(md: str) -> tuple[dict, list]:
    """返回 (header_map, rows)；只取第一张单元表。

    正文后面可能还有“帧级分镜”表（单元/镜号/帧范围…），不能再被当成单元行。
    """
    # 表格可能带首尾竖线，也可能写成「单元 | 内部镜号 | …」这种无边框形式；
    # 只要这一行有竖线且不是纯分隔行，就当成表格行。
    lines = []
    for l in md.splitlines():
        s = l.strip()
        if "|" not in s or re.fullmatch(r"[\|\-: ]+", s):
            continue
        lines.append(s if s.startswith("|") else "| " + s)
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
        raise UnitsError("找不到单元表头（需要包含「单元」和「帧数/内部镜号」的表格）")
    missing = [c for c in TABLE_COLS if c not in header and c not in ("时长", "风险顺序", "切点")]
    if missing:
        raise UnitsError("表头缺少列：" + "、".join(missing))

    rows = []
    for line in rest:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cells or not re.fullmatch(r"U\d{1,3}", cells[0] or ""):
            continue
        rows.append({name: (cells[idx] if idx < len(cells) else "") for name, idx in header.items()})
    if not rows:
        raise UnitsError("表头之后没有找到 U 开头的单元行")
    return header, rows


def cell(row: dict, name: str) -> str:
    """按列名前缀取值，兼容「时长(秒)」「切点(秒)」这类带单位的表头。"""
    if name in row:
        return row[name]
    for k, v in row.items():
        if k.startswith(name):
            return v
    return ""


PROMPT_HEAD_RE = re.compile(r"^### (U\d{1,3}(?:-[A-Z])?)(.*)$", re.M)


def prompt_units(txt: str) -> list:
    """解析 09 提示词正文里的单元块（流程校验与生成台共用同一套解析）。

    标题两种写法都认：
      `### U001｜7.291667秒｜SC01-S010｜175帧`（契约示例）
      `### U001` + 下面 `- 内部镜号: …` / `- 时长(秒): …` 列表（实际交付里常见）
    返回 [{id, seconds, shots, body, prompt}]；prompt 取块内第一个 ```text。
    """
    hits = list(PROMPT_HEAD_RE.finditer(txt))
    out = []
    for i, m in enumerate(hits):
        uid, tail = m.group(1), m.group(2)
        end = hits[i + 1].start() if i + 1 < len(hits) else len(txt)
        body = txt[m.end():end]
        seconds, shots = None, ""
        inline = re.match(r"\s*｜\s*(\d+(?:\.\d+)?)\s*秒\s*｜\s*([^｜\n]+)", tail)
        if inline:
            seconds, shots = float(inline.group(1)), inline.group(2).strip()
        else:
            d = re.search(r"^-\s*时长\(秒\)\s*[:：]\s*(\d+(?:\.\d+)?)", body, re.M)
            s = re.search(r"^-\s*内部镜号\s*[:：]\s*(.+)$", body, re.M)
            if d:
                seconds = float(d.group(1))
            if s:
                shots = s.group(1).strip()
        pm = re.search(r"```text\n(.*?)```", body, re.S)
        out.append({"id": uid, "seconds": seconds, "shots": shots, "body": body,
                    "prompt": (pm.group(1).strip() if pm else "")})
    return out



PENDING = "待补"


def resolved_pending(project: Path, label: str, scene: str = "") -> dict:
    """把 units 里的「待补（AN01 …）」按素材需求解析成已绑定的资产。

    作者的规则是「绑定即认可」：图一绑，这条需求就算落地，
    不需要回写 units 的文字。所以解析放在生成数据块这一步。

    AN 编号只在「同一场」里唯一：N001 的 AN01 是二楼平台，
    N002 的 AN01 可能是厨房。所以必须按场次 + 名称一起匹配。
    """
    m = re.search(r"(AN\d+)", label or "")
    if not m:
        return {}
    inner = re.search(r"[（(]([^）)]+)[）)]", label or "")
    raw = inner.group(1) if inner else (label or "")
    want_title = re.sub(r"^\s*AN\d+\s*", "", raw).strip()
    try:
        import assetneeds
        for sc in assetneeds.merged(project):
            if scene and sc.get("scene") != scene:
                continue
            hits = [n for n in (sc.get("needs") or []) if n.get("id") == m.group(1)]
            if not hits:
                continue
            # 名称优先精确匹配，其次前缀匹配（新版会在标题后补用途说明），
            # 都匹配不到才退回同场同号的唯一一条。
            exact = [n for n in hits if (n.get("title") or "").strip() == want_title]
            prefix = [n for n in hits if want_title and (n.get("title") or "").startswith(want_title)]
            # 标题对不上就不是同一条需求：宁可不解析，也不能把别的场景图当成本镜的。
            # 只有标签里根本没写名称（「待补（AN01）」）时，才允许退回同场同号的唯一一条。
            chosen = exact or prefix or (hits if (not want_title and len(hits) == 1) else [])
            for n in chosen:
                for s in n.get("slots") or []:
                    if not s.get("bound"):
                        continue
                    aid = str(s.get("assetId") or "")
                    if aid:
                        return {"assetId": aid, "title": n.get("title") or "",
                                "type": s.get("type") or n.get("type") or ""}
                break
    except Exception:
        return {}
    return {}


def is_pending(text: str) -> bool:
    return PENDING in (text or "")


ASSET_ID_RE = re.compile(r"[A-Z]\d{2}(?:[-／][A-Za-z])?")


def clean_id(token: str) -> str:
    """从「L02-A（仅后门／走廊材质辅助）」里取出资产 ID。

    08 现在会在 ID 后面写用途说明，括号内容不是 ID 的一部分。
    """
    tok = (token or "").strip()
    m = ASSET_ID_RE.match(tok)
    return m.group(0) if m else tok


def split_ids(cell_text: str) -> list:
    out = []
    # 先去掉括号注解：「L11-A（作者已修同路径当前图，hash见台账）」
    # 括号里的逗号会把注解切成碎词，最后被当成资产 ID 去解析。
    clean_text = re.sub(r"[（(][^）)]*[）)]", "", cell_text or "")
    for x in re.split(r"[、，,;；+\s]+", clean_text):
        x = x.strip()
        if not x or x in ("—", "-", "无"):
            continue
        out.append(clean_id(x))
    # 去重保序
    return list(dict.fromkeys(out))


def load_voices(project: Path) -> dict:
    p = project / "00-项目管理/工作台/voices.json"
    if p.is_file():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def asset_short_id(aid: str) -> str:
    """复合写法归一成状态 ID：L02--L02-A / C01／C01-A → 后者。"""
    return (aid or "").split("--")[-1].split("／")[-1].strip()


def binding_for(bindings: dict, aid: str) -> dict:
    """按资产 ID 取绑定；bindings 里短 ID 是主键（见 assetsdb.parse_bindings）。

    08 的 units 表会出现「稳定ID--状态ID」的复合写法（如 L02--L02-A），
    不能只按原文查，否则明明绑了图也会被当成没绑。
    """
    for key in (aid, asset_short_id(aid), (aid or "").split("／")[0]):
        if key and key in bindings:
            return bindings[key]
    return {}


def resolve_image(project: Path, aid: str, bindings: dict) -> str:
    rec = binding_for(bindings, aid)
    img = (rec.get("image") or "").strip()
    if not img:
        raise UnitsError(f"资产 {aid} 没有绑定图；先在资产页绑定，或在 units 表里换成有图的资产")
    if not (project / img).is_file():
        raise UnitsError(f"资产 {aid} 的绑定文件不存在：{img}")
    return img


def resolve_voice(project: Path, aid: str, voices: dict, names: dict = None) -> str:
    if "/" in aid:                       # 直接写路径
        if not (project / aid).is_file():
            raise UnitsError(f"音色文件不存在：{aid}")
        return aid
    hit = voices.get(aid) or voices.get(aid.split("／")[0])
    if hit:
        if not (project / hit).is_file():
            raise UnitsError(f"音色映射指向的文件不存在：{hit}")
        return hit
    # 约定回退：资产名里的角色名 + "音色参考.wav"
    name = ((names or {}).get(aid) or "").split("·")[0].strip()
    if name:
        cand = f"07-图像资产/角色音色/{name}音色参考.wav"
        if (project / cand).is_file():
            print(f"[提示] {aid} 未配置 voices.json，按命名约定解析为 {cand}", file=sys.stderr)
            return cand
    raise UnitsError(f"音色 {aid} 无法解析：请在 00-项目管理/工作台/voices.json 里写 {{\"{aid}\": \"路径.wav\"}}")


def role_of(aid: str) -> str:
    return "identity" if aid.upper().startswith("C") else "scene"


def _file_version(name: str) -> int:
    m = re.search(r"-v(\d{3})(?:-\d+)?", name)
    return int(m.group(1)) if m else 0


def find_storyboard(scene_dir: Path, explicit: str = None, prefer: str = None):
    """只在同目录找 storyboard；跨目录时用 --storyboard 显式指定。

    不做 rglob：units 文件若在临时目录，上级可能是根目录，会扫全盘。
    默认取最新版；给了 prefer（units 文件名）时优先同版本，
    否则数据块会把 units-v003 指到 storyboard-v002，登记时被判「指向旧版本」。
    """
    if explicit:
        return Path(explicit).resolve()
    hits = sorted(scene_dir.glob("storyboard-v*.md"),
                  key=lambda p: (_file_version(p.name), p.stat().st_mtime))
    if not hits:
        return None
    want = _file_version(prefer) if prefer else 0
    if want:
        same = [h for h in hits if _file_version(h.name) == want]
        if same:
            return same[-1]
    return hits[-1]


def build_block(project: Path, md_path: Path, storyboard_hint: str = None) -> dict:
    import assetsdb

    md = md_path.read_text(encoding="utf-8")
    m_scene = re.search(r"(N\d{3})", md_path.parent.name + "/" + md_path.name)
    scene = m_scene.group(1) if m_scene else ""
    _, rows = parse_table(md)
    bindings = assetsdb.parse_bindings(project)
    voices = load_voices(project)
    try:
        data = assetsdb.build(project)
        names = {str(a.get("id", "")).split("／")[0]: a.get("name", "") for a in data.get("assets") or []}
    except Exception:
        names = {}

    scene_dir = md_path.parent
    storyboard = find_storyboard(scene_dir, storyboard_hint, md_path.name)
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
                    got = resolved_pending(project, seg, scene)
                    if got and got.get("type") != "voice":
                        img = resolve_image(project, got["assetId"], bindings)
                        if img and img not in images:
                            images.append(img)
                            roles.append({"index": len(images), "label": got["assetId"],
                                          "assetId": got["assetId"], "role": role_of(got["assetId"]),
                                          "fromNeed": got.get("title") or ""})
                        continue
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
                got = resolved_pending(project, seg, scene)
                if got and got.get("type") == "voice":
                    aud = resolve_voice(project, got["assetId"], voices, names)
                    if aud:
                        audios.append(aud)
                        aroles.append({"index": len(audios), "label": got["assetId"],
                                       "assetId": got["assetId"], "role": "voice-identity"})
                        continue
                pending.append({"slot": "voice", "label": seg})
                continue
            # 作者决定不补音色时，08 会写「C06无参考（作者决定不补）」这种说明，
            # 不能当成资产 ID 去解析，否则整张表都会失败。
            if re.search(r"无参考|不补|待定", seg):
                aroles.append({"index": 0, "label": seg, "assetId": "", "role": "voice-missing"})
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
        raise UnitsError("units 表有问题：\n  " + "\n  ".join(errors))
    total = sum(u["duration"] for u in units)
    print(f"[units] {len(units)} 个单元，合计 {round(total,3)} 秒", file=sys.stderr)
    return {"schemaVersion": 1, "units": units}


def normalize(blk: dict) -> str:
    return json.dumps(blk, ensure_ascii=False, indent=2)
