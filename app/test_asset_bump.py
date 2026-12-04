#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""资产总表换版后的过期判定：按成果实际引用的资产比对，而不是整表白换版就全红。

回归背景（2026-12-03）：每次绑定/采用一张候选图都会生成新的 assets-vNNN，
artifact_guard 会把所有依赖旧版的成果级联标成「已过期-禁止使用」，
连跟图片无关的 07 音色参考也中招。这里锁住：
  1. 新表只改了本成果没引用的资产 → 自动恢复为「已确认-当前」，依赖指向新表；
  2. 用到的资产绑定真的变了 → 仍保持过期，必须重跑；
  3. 音色资产不依赖候选图，换图不该把它打红。
"""
import json
import sys
from pathlib import Path
from tempfile import mkdtemp

sys.path.insert(0, str(Path(__file__).resolve().parent))

import artifacts
import assetsdb
import flow

PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ✓ " if ok else "  ✗ ") + name + ("" if ok else f"  ← {detail}"))


def bind_block(rows) -> str:
    lines = [assetsdb.BIND_BEGIN, "## 当前绑定（机器生成，勿手改）", "",
             "| 资产 | 名称 | 当前图 | 版本 | 场次 |", "|---|---|---|---|---|"]
    for aid, img in rows:
        cell = f"`{img}`" if img else "—"
        lines.append(f"| {aid} | {aid} | {cell} | v1 | — |")
    lines += ["", assetsdb.BIND_END]
    return "\n".join(lines)


UNITS = """# units

| 单元 | 内部镜号 | 切点(秒) | 帧数 | 时长(秒) | 身份图 | 场景图 | 音色 | 对白 | chainFrom | 风险顺序 |
|---|---|---|---|---|---|---|---|---|---|---|
| U001 | SC01-S010 | 无 | 175 | 7.291667 | C01-A | L02-A | 无 | 无 | null | 无 |
"""

BLOCK = {"schemaVersion": 1, "units": [{
    "id": "U001", "shotIds": ["SC01-S010"], "duration": 7.291667,
    "referenceImages": ["07-图像资产/候选图片/c01.png", "07-图像资产/候选图片/l02.png"],
    "referenceImageRoles": [
        {"index": 1, "label": "C01--C01-A", "assetId": "C01--C01-A", "role": "identity"},
        {"index": 2, "label": "L02--L02-A", "assetId": "L02--L02-A", "role": "scene"},
    ],
    "referenceAudios": [],
    "sourceGenerationUnits": "08-镜头规划/N001/units-v003.md",
    "sourceShotPlan": "08-镜头规划/N001/storyboard-v003.md",
}]}


def make_project(new_rows, old_rows=(("C01-A", "07-图像资产/候选图片/c01.png"),
                                     ("L02-A", "07-图像资产/候选图片/l02.png"))):
    p = Path(mkdtemp(prefix="asset-bump-"))
    for d in ("07-图像资产/候选图片", "07-图像资产", "08-镜头规划/N001",
              "09-镜头与视频提示词/视频提示词/N001", "00-项目管理", "制作运行"):
        (p / d).mkdir(parents=True, exist_ok=True)
    for name in ("c01.png", "l02.png", "c02.png"):
        (p / "07-图像资产/候选图片" / name).write_bytes(b"\x89PNG\r\n\x1a\n")
    (p / "07-图像资产/assets-v039.md").write_text(
        "# 图像资产\n\n状态：已确认-当前\n\n" + bind_block(old_rows), encoding="utf-8")
    (p / "07-图像资产/assets-v040.md").write_text(
        "# 图像资产\n\n状态：已确认-当前\n\n" + bind_block(new_rows), encoding="utf-8")
    (p / "07-图像资产/音色参考-v001.md").write_text("# 音色参考\n", encoding="utf-8")
    (p / "08-镜头规划/N001/units-v003.md").write_text(UNITS, encoding="utf-8")
    (p / "08-镜头规划/N001/acting-v003.md").write_text("# 表演\n", encoding="utf-8")
    (p / "09-镜头与视频提示词/视频提示词/N001/minimax-h3-v001.md").write_text(
        "### U001｜7.291667秒｜SC01-S010｜175帧\n\n```text\nbody\n```\n\n"
        "```shotcall-units\n" + json.dumps(BLOCK, ensure_ascii=False) + "\n```\n", encoding="utf-8")
    (p / "09-镜头与视频提示词/视频提示词/N001/minimax-h3-v001.zh.md").write_text(
        "### U001｜7.291667秒｜SC01-S010｜175帧\n\n中文正文\n", encoding="utf-8")
    arts = [
        {"kind": "07 Lira 图像资产", "scope": "全项目", "path": "07-图像资产/assets-v039.md",
         "status": "历史已替代", "depends_on": []},
        {"kind": "07 Lira 图像资产", "scope": "全项目", "path": "07-图像资产/assets-v040.md",
         "status": "已确认-当前", "depends_on": []},
        {"kind": "07 音色资产", "scope": "N001", "path": "07-图像资产/音色参考-v001.md",
         "status": "已过期-禁止使用", "depends_on": ["07-图像资产/assets-v039.md"],
         "stale_reason": "上游已替换：07-图像资产/assets-v039.md"},
        {"kind": "08 生成单元", "scope": "N001", "path": "08-镜头规划/N001/units-v003.md",
         "status": "已过期-禁止使用", "depends_on": ["07-图像资产/assets-v039.md"],
         "stale_reason": "上游已替换：07-图像资产/assets-v039.md"},
        {"kind": "08 表演主稿", "scope": "N001", "path": "08-镜头规划/N001/acting-v003.md",
         "status": "已过期-禁止使用", "depends_on": ["07-图像资产/assets-v039.md"],
         "stale_reason": "上游已替换：07-图像资产/assets-v039.md"},
        {"kind": "09 视频提示词", "scope": "N001",
         "path": "09-镜头与视频提示词/视频提示词/N001/minimax-h3-v001.md",
         "status": "已过期-禁止使用",
         "depends_on": ["08-镜头规划/N001/units-v003.md", "07-图像资产/assets-v039.md"],
         "stale_reason": "上游已替换：08-镜头规划/N001/units-v003.md"},
        {"kind": "09 中文审核稿", "scope": "N001",
         "path": "09-镜头与视频提示词/视频提示词/N001/minimax-h3-v001.zh.md",
         "status": "已过期-禁止使用", "depends_on": ["07-图像资产/assets-v039.md"],
         "stale_reason": "上游已替换：08-镜头规划/N001/units-v003.md"},
        {"kind": "08 素材需求", "scope": "N001", "path": "08-镜头规划/N001/asset-needs-v003.md",
         "status": "已过期-禁止使用", "depends_on": ["08-镜头规划/N001/units-v003.md"],
         "stale_reason": "上游尚未确认：08-镜头规划/N001/units-v003.md（已过期-禁止使用）"},
    ]
    (p / "00-项目管理/artifact-state.json").write_text(
        json.dumps({"artifacts": arts, "current": {}}, ensure_ascii=False, indent=1), encoding="utf-8")
    return p


def statuses(p):
    d = json.loads((p / "00-项目管理/artifact-state.json").read_text(encoding="utf-8"))
    return {a["path"]: a["status"] for a in d["artifacts"]}


def main():
    print("= 换版只改了无关资产 =")
    p = make_project([("C01-A", "07-图像资产/候选图片/c01.png"),
                      ("L02-A", "07-图像资产/候选图片/l02.png"),
                      ("L10-A", "07-图像资产/候选图片/c02.png")])   # 新增 L10-A，与成果无关
    got = flow.repair_after_assets_bump(p, "07-图像资产/assets-v040.md")
    st = statuses(p)
    check("无关资产换版：units 自动恢复", st["08-镜头规划/N001/units-v003.md"] == "已确认-当前", st)
    check("无关资产换版：08 散文件跟着恢复", st["08-镜头规划/N001/acting-v003.md"] == "已确认-当前", st)
    check("无关资产换版：09 恢复", st["09-镜头与视频提示词/视频提示词/N001/minimax-h3-v001.md"] == "已确认-当前", st)
    check("无关资产换版：音色资产恢复", st["07-图像资产/音色参考-v001.md"] == "已确认-当前", st)
    d = json.loads((p / "00-项目管理/artifact-state.json").read_text(encoding="utf-8"))
    units = next(a for a in d["artifacts"] if a["path"].endswith("units-v003.md"))
    check("依赖已指向新表", units["depends_on"] == ["07-图像资产/assets-v040.md"], units["depends_on"])
    check("写了自动认可审计", "auto" in (p / "制作运行/upstream-acks.jsonl").read_text(encoding="utf-8"),
          (p / "制作运行/upstream-acks.jsonl").read_text(encoding="utf-8")[:120])
    check("中文审核稿跟着恢复",
          st["09-镜头与视频提示词/视频提示词/N001/minimax-h3-v001.zh.md"] == "已确认-当前", st)
    check("只因上游临时过期而变红的也恢复",
          st["08-镜头规划/N001/asset-needs-v003.md"] == "已确认-当前", st)
    check("恢复数量对得上", len(got) == 6, got)

    print("= 用到的图真的换了 =")
    p2 = make_project([("C01-A", "07-图像资产/候选图片/c02.png"),   # C01-A 换了图
                       ("L02-A", "07-图像资产/候选图片/l02.png")])
    flow.repair_after_assets_bump(p2, "07-图像资产/assets-v040.md")
    st2 = statuses(p2)
    check("换了自己用的图：units 保持过期", st2["08-镜头规划/N001/units-v003.md"] == "已过期-禁止使用", st2)
    check("换了自己用的图：09 保持过期",
          st2["09-镜头与视频提示词/视频提示词/N001/minimax-h3-v001.md"] == "已过期-禁止使用", st2)
    check("换了自己用的图：音色资产仍恢复", st2["07-图像资产/音色参考-v001.md"] == "已确认-当前", st2)

    print("= 一键认可 =")
    p3 = make_project([("C01-A", "07-图像资产/候选图片/c01.png"),
                       ("L02-A", "07-图像资产/候选图片/l02.png")])
    state = json.loads((p3 / "00-项目管理/artifact-state.json").read_text(encoding="utf-8"))
    state["current"] = {
        "08 生成单元::N001::": {"confirmed": "08-镜头规划/N001/units-v003.md",
                             "status": "已确认-当前", "draft": None},
        "08 表演主稿::N001::": {"confirmed": "08-镜头规划/N001/acting-v003.md",
                             "status": "已确认-当前", "draft": None},
        "09 视频提示词::N001::": {"confirmed": "09-镜头与视频提示词/视频提示词/N001/minimax-h3-v001.md",
                               "status": "已确认-当前", "draft": None},
    }
    (p3 / "00-项目管理/artifact-state.json").write_text(
        json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    targets = ["08-镜头规划/N001/units-v003.md", "08-镜头规划/N001/acting-v003.md",
               "09-镜头与视频提示词/视频提示词/N001/minimax-h3-v001.md"]
    out = flow.ack_many(p3, targets)
    st3 = statuses(p3)
    check("一键认可：三份都恢复", len(out["acked"]) == 3 and all(st3[t] == "已确认-当前" for t in targets), out)
    d3 = json.loads((p3 / "00-项目管理/artifact-state.json").read_text(encoding="utf-8"))
    check("一键认可：依赖指到新表",
          d3["artifacts"][3]["depends_on"] == ["07-图像资产/assets-v040.md"], d3["artifacts"][3]["depends_on"])
    again = flow.ack_many(p3, targets)
    check("一键认可：再点一次不会重复改", not again["acked"] and len(again["skipped"]) == 3, again)

    print("= 认可下游会先修上游 =")
    p4 = make_project([("C01-A", "07-图像资产/候选图片/c01.png"),
                       ("L02-A", "07-图像资产/候选图片/l02.png")])
    led = "08-镜头规划/N001/continuity-ledger-v003.json"
    (p4 / led).write_text("{}", encoding="utf-8")
    st4 = json.loads((p4 / "00-项目管理/artifact-state.json").read_text(encoding="utf-8"))
    st4["artifacts"].append({"kind": "08 连续性台账", "scope": "N001", "path": led,
                             "status": "已过期-禁止使用",
                             "depends_on": ["07-图像资产/assets-v039.md"],
                             "stale_reason": "上游已替换：07-图像资产/assets-v039.md"})
    units = next(a for a in st4["artifacts"] if a["kind"] == "08 生成单元")
    units["status"] = "已确认-当前"
    units.pop("stale_reason", None)
    units["depends_on"] = ["07-图像资产/assets-v040.md"]
    nine = next(a for a in st4["artifacts"] if a["kind"] == "09 视频提示词")
    nine["depends_on"] = ["08-镜头规划/N001/units-v003.md", led, "07-图像资产/assets-v039.md"]
    nine["status"] = "已过期-禁止使用"
    nine["stale_reason"] = f"上游尚未确认：{led}（已过期-禁止使用）"
    st4["current"] = {
        "09 视频提示词::N001::": {"confirmed": nine["path"], "status": "已过期-禁止使用", "draft": None},
        "08 连续性台账::N001::": {"confirmed": led, "status": "已过期-禁止使用", "draft": None},
    }
    (p4 / "00-项目管理/artifact-state.json").write_text(
        json.dumps(st4, ensure_ascii=False, indent=1), encoding="utf-8")
    out4 = flow.ack_upstream(p4, "09", "N001", nine["path"])
    st5 = statuses(p4)
    check("认可下游时先恢复上游台账", st5[led] == "已确认-当前", st5)
    check("下游 09 随之恢复", st5[nine["path"]] == "已确认-当前", st5)
    check("返回里带上游认可清单", led in (out4.get("upstream") or []), out4)

    print("= 09 内容来源检查 =")
    p5 = make_project([("C01-A", "07-图像资产/候选图片/c01.png"),
                       ("L02-A", "07-图像资产/候选图片/l02.png")])
    (p5 / "08-镜头规划/N001/units-v004.md").write_text(UNITS, encoding="utf-8")
    st5 = json.loads((p5 / "00-项目管理/artifact-state.json").read_text(encoding="utf-8"))
    st5["artifacts"].append({"kind": "08 生成单元", "scope": "N001",
                             "path": "08-镜头规划/N001/units-v004.md",
                             "status": "已确认-当前", "depends_on": []})
    nine5 = next(a for a in st5["artifacts"] if a["kind"] == "09 视频提示词")
    nine5["status"] = "已确认-当前"
    nine5["depends_on"] = ["08-镜头规划/N001/units-v004.md"]
    (p5 / "00-项目管理/artifact-state.json").write_text(
        json.dumps(st5, ensure_ascii=False, indent=1), encoding="utf-8")
    arts5 = artifacts.build(p5)["artifacts"]
    item5 = next(a for a in arts5 if a["path"] == nine5["path"])
    check("提示词仍从旧版 units 编译会被标出",
          "units-v003" in (item5.get("recompileNote") or ""), item5.get("recompileNote"))
    s9 = next(x for x in flow.steps_payload(p5, "N001")["steps"] if x["key"] == "09")
    check("09 卡片给出重跑提示",
          "重跑 09" in (s9.get("recompileNote") or ""), s9.get("recompileNote"))
    path9 = p5 / nine5["path"]
    path9.write_text(path9.read_text(encoding="utf-8").replace("units-v003.md", "units-v004.md"),
                     encoding="utf-8")
    arts6 = artifacts.build(p5)["artifacts"]
    item6 = next(a for a in arts6 if a["path"] == nine5["path"])
    check("数据块对齐后不再提示", not item6.get("recompileNote"), item6.get("recompileNote"))

    print(f"\n通过 {len(PASS)} · 失败 {len(FAIL)}")
    return 0 if not FAIL else 1


if __name__ == "__main__":
    raise SystemExit(main())
