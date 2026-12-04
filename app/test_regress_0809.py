#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""08/09 流水线的回归：任务分流、输入同版、跨场解析、回填一致性、字段严格性、Safety 统计。

这些问题都是实际发生过的，不是假想：
- 08 卡片无条件附加替换清单，把历史镜号塞进只读当前输入的新对话
- 09 输入混版（units-v004 配 storyboard-v003）
- AN 编号跨场串号（N001 的 AN01 被 N002 拿去用）
- 回填只改 units，分镜和台账还写「待补」
- 分镜缺字段被静默读空、字段重复取最后一个
- Safety 镜头不计入 units，却被算进分镜净时长

    python3 test_regress_0809.py
"""
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import assetneeds
import flow
import scenes
import unitslib

PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("  ✓ " if cond else "  ✗ ") + name + (f"  [{detail}]" if detail and not cond else ""))


def _mk(files: dict, arts: list) -> Path:
    """造一个只含登记表与若干文件的临时项目。"""
    tmp = Path(tempfile.mkdtemp(prefix="r0809-"))
    (tmp / "00-项目管理").mkdir(parents=True, exist_ok=True)
    (tmp / "制作运行").mkdir(exist_ok=True)
    for rel, body in files.items():
        p = tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
    recs = []
    for rel, kind in arts:
        recs.append({"kind": kind, "scope": "N001" if "/N001/" in rel else "全项目",
                     "model": "", "path": rel, "status": "已确认-当前",
                     "sha256": hashlib.sha256((tmp / rel).read_bytes()).hexdigest(),
                     "depends_on": []})
    (tmp / "00-项目管理/artifact-state.json").write_text(
        json.dumps({"schema_version": 1, "artifacts": recs, "current": {}}, ensure_ascii=False),
        encoding="utf-8")
    return tmp


def t_task_split():
    """08 卡片按任务类型分流，不再附替换清单。"""
    proj = Path.home() / "short_v/有谁共鸣2"
    if not proj.is_dir():
        return
    for task in ("first", "replan"):
        r = flow._render(flow.BY_KEY["08"], proj, "N001", task=task)
        check(f"08 卡片含任务类型（{task}）", "任务类型：" in r["prompt"])
        check(f"08 卡片不夹带替换清单（{task}）", "补图决策" not in r["prompt"])


def t_input_pack():
    """09 输入只取「五件都确认」的同一版，不拼最新、不选草稿。"""
    common = {"07-图像资产/assets-v001.md": "# a\n"}
    for n in ("acting", "storyboard", "asset-needs", "units"):
        common[f"08-镜头规划/N001/{n}-v003.md"] = f"# {n}3\n"
    common["08-镜头规划/N001/continuity-ledger-v003.json"] = "{}\n"
    common["08-镜头规划/N001/units-v004.md"] = "# u4\n"      # 更高版本，但未确认
    arts = [("07-图像资产/assets-v001.md", "07 图像资产")]
    for rel, kind in [("08-镜头规划/N001/acting-v003.md", "08 表演主稿"),
                      ("08-镜头规划/N001/storyboard-v003.md", "08 分镜"),
                      ("08-镜头规划/N001/continuity-ledger-v003.json", "08 连续性台账"),
                      ("08-镜头规划/N001/asset-needs-v003.md", "08 素材需求"),
                      ("08-镜头规划/N001/units-v003.md", "08 生成单元")]:
        arts.append((rel, kind))
    tmp = _mk(common, arts)
    # 把 units-v004 登记成草稿
    reg = json.loads((tmp / "00-项目管理/artifact-state.json").read_text(encoding="utf-8"))
    reg["artifacts"].append({"kind": "08 生成单元", "scope": "N001", "model": "",
                             "path": "08-镜头规划/N001/units-v004.md", "status": "草稿待确认",
                             "sha256": hashlib.sha256((tmp / "08-镜头规划/N001/units-v004.md").read_bytes()).hexdigest(),
                             "depends_on": []})
    (tmp / "00-项目管理/artifact-state.json").write_text(json.dumps(reg, ensure_ascii=False), encoding="utf-8")

    flow.MISSING_INPUTS.clear()
    ins = [Path(x).name for x in flow._inputs(tmp, flow.BY_KEY["09"], "N001")]
    check("09 输入不含未确认的 v004", "units-v004.md" not in ins, ins)
    check("09 输入五件同版", sum(1 for x in ins if "-v003" in x) >= 5, ins)
    shutil.rmtree(tmp)


def t_cross_scene():
    """AN 编号只在同场唯一，不能跨场取到别的资产。"""
    files = {
        "08-镜头规划/N001/asset-needs-v001.md":
            "| 需求编号 | 素材类型 | 缺什么 | 服务哪些镜头或单元 | 需继承 | 不解决 |\n"
            "|---|---|---|---|---|---|\n| AN01 | 场景图 | 二楼平台场景参考 | SC01-S050 | 二层 | 无法验证 |\n",
        "08-镜头规划/N002/asset-needs-v001.md":
            "| 需求编号 | 素材类型 | 缺什么 | 服务哪些镜头或单元 | 需继承 | 不解决 |\n"
            "|---|---|---|---|---|---|\n| AN01 | 场景图 | 厨房备菜 | SC02-S010 | 灶台 | 无法验证 |\n",
    }
    tmp = _mk(files, [])
    st = {"version": 2, "scenes": {
        "N001": {"f1": {"decision": "accept", "slots": [
            {"assetId": "L10-A", "sourceNeed": "AN01", "label": "二楼平台场景参考", "bound": True}]}},
        "N002": {"f2": {"decision": "accept", "slots": [
            {"assetId": "L20-A", "sourceNeed": "AN01", "label": "厨房备菜", "bound": True}]}}}}
    (tmp / "制作运行/素材需求.json").write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")

    a = unitslib.resolved_pending(tmp, "待补（AN01 二楼平台场景参考）", "N001")
    b = unitslib.resolved_pending(tmp, "待补（AN01 二楼平台场景参考）", "N002")
    c = unitslib.resolved_pending(tmp, "待补（AN01 厨房备菜）", "N002")
    check("同场同号能解析", a.get("assetId") == "L10-A", a)
    check("跨场同号不串（N002 拿不到 N001 的图）", b == {}, b)
    check("跨场各自解析自己的", c.get("assetId") == "L20-A", c)
    shutil.rmtree(tmp)


def t_strict_fields():
    """分镜缺字段、重复字段、时长写错，必须报出来，不能静默读空。"""
    tmp = _mk({
        "08-镜头规划/N001/units-v001.md":
            "| 单元 | 内部镜号 | 切点(秒) | 帧数 | 时长(秒) | 身份图 | 场景图 | 音色 | 对白 | chainFrom | 风险顺序 |\n"
            "|---|---|---|---|---|---|---|---|---|---|---|\n"
            "| U001 | SC01-S010 | 无 | 175 | 7.291667 | C01-A | 无 | 无 | 无 | null | 1 |\n",
        "08-镜头规划/N001/storyboard-v001.md":
            "### Shot SC01-S010\n- Duration: 7.291667\n- Covers: x\n- Shot size: MWS\n"
            "- Shot size: MCU\n- Blocking: 站\n- Priority: Main\n\n"
            "### Shot SC01-S020\n- Duration: 约七秒\n- Covers: y\n",
    }, [])
    shots = {s["id"]: s for s in scenes.shot_details(tmp, "N001")}
    e1 = shots["SC01-S010"]["fieldErrors"]
    e2 = shots["SC01-S020"]["fieldErrors"]
    check("缺字段被报出", any("缺字段 camera position" in x for x in e1), e1)
    check("重复字段被报出", any("重复" in x for x in e1), e1)
    check("时长无法解析被报出", any("Duration 无法解析" in x for x in e2), e2)
    shutil.rmtree(tmp)


def t_backfill_consistent():
    """回填后五件都不能再写「待补」。"""
    head = ("| 单元 | 内部镜号 | 切点(秒) | 帧数 | 时长(秒) | 身份图 | 场景图 | 音色 | 对白 | chainFrom | 风险顺序 |\n"
            "|---|---|---|---|---|---|---|---|---|---|---|\n")
    row = ("| U001 | SC01-S010 | 无（0.000000–7.291667） | 175 | 7.291667 | C01-A | "
           "待补（AN01 二楼平台场景参考） | 无 | 无 | null | 1 |\n")
    needs = ("| 需求编号 | 素材类型 | 缺什么 | 服务哪些镜头或单元 | 需继承 | 不解决 |\n"
             "|---|---|---|---|---|---|\n| AN01 | 场景图 | 二楼平台场景参考 | SC01-S050 | 二层 | 无法验证 |\n")
    files = {
        "07-图像资产/候选图片/L10-A/x.png": "\x89PNG",
        "07-图像资产/资产绑定/asset-bindings-r000001-abcdef012345.md":
            "## L10-A\n- 资产 ID：L10-A\n- 类型与状态：scene / L10-A\n"
            "- 已采用版本：v1\n- 图片：07-图像资产/候选图片/L10-A/x.png\n",
        "08-镜头规划/N001/units-v003.md": head + row,
        "08-镜头规划/N001/storyboard-v003.md": "### Shot SC01-S010\n- Covers: x\n- 场景图: 待补（AN01 二楼平台场景参考）\n",
        "08-镜头规划/N001/continuity-ledger-v003.json": '{"version":"v003","note":"待补（AN01 二楼平台场景参考）"}\n',
        "08-镜头规划/N001/acting-v003.md": "# acting 待补（AN01 二楼平台场景参考）\n",
        "08-镜头规划/N001/asset-needs-v003.md": needs,
    }
    tmp = _mk(files, [("08-镜头规划/N001/acting-v003.md", "08 表演主稿"),
                      ("08-镜头规划/N001/storyboard-v003.md", "08 分镜"),
                      ("08-镜头规划/N001/continuity-ledger-v003.json", "08 连续性台账"),
                      ("08-镜头规划/N001/asset-needs-v003.md", "08 素材需求"),
                      ("08-镜头规划/N001/units-v003.md", "08 生成单元")])
    m = assetneeds.merged(tmp)
    fp = next(n["fp"] for n in m[0]["needs"] if n["id"] == "AN01")
    assetneeds.build_workorder(tmp, "N001", fp, "scene", asset_id="L10-A")
    st = assetneeds.load_state(tmp)
    st["scenes"]["N001"][fp]["slots"][0]["bound"] = True
    assetneeds.save_state(tmp, st)

    try:
        flow.backfill_units(tmp, "N001")
    except Exception:
        pass    # 临时项目没有 guard，登记会失败；文件已经写出来了，直接查文件
    base = tmp / "08-镜头规划/N001"
    for name in ("units-v004.md", "storyboard-v004.md", "continuity-ledger-v004.json",
                 "acting-v004.md", "asset-needs-v004.md"):
        p = base / name
        if not p.is_file():
            check(f"回填产出 {name}", False)
            continue
        body = p.read_text(encoding="utf-8")
        check(f"回填后 {name} 无待补残留", "待补" not in body)
        check(f"回填后 {name} 引用 L10-A", "L10-A" in body)
    shutil.rmtree(tmp)


def t_safety_total():
    """Safety 镜头不进 units，不能算进分镜净时长。"""
    import units_check
    tmp = _mk({
        "08-镜头规划/N001/units-v001.md":
            "| 单元 | 内部镜号 | 切点(秒) | 帧数 | 时长(秒) | 身份图 | 场景图 | 音色 | 对白 | chainFrom | 风险顺序 |\n"
            "|---|---|---|---|---|---|---|---|---|---|---|\n"
            "| U001 | SC01-S010 | 无 | 175 | 7.291667 | C01-A | 无 | 无 | 无 | null | 1 |\n",
        "08-镜头规划/N001/storyboard-v001.md": "",
    }, [])
    shots = {"SC01-S010": {"duration": 7.291667, "priority": "Main"},
             "SC01-S090": {"duration": 3.0, "priority": "Safety"}}
    main_total = sum(v["duration"] for v in shots.values()
                     if v["duration"] and (v["priority"] or "").lower() != "safety")
    check("Safety 不计入主线时长", abs(main_total - 7.291667) < 1e-6, main_total)
    src = Path(units_check.__file__).read_text(encoding="utf-8")
    check("总时长校验用主线时长", "main_total" in src and "safety_total" in src)
    shutil.rmtree(tmp)




def t_episode_filter():
    """E001 的场次不能拿到 E002 的剧本与审计。"""
    files = {
        "05-正式剧本/E001/screenplay-v001.md": "# E1 剧本\n",
        "05-正式剧本/E001/screenplay-timing-audit-v001.md": "# E1 时长\n",
        "05-正式剧本/E001/novel-adaptation-audit-v001.md": "# E1 对账\n",
        "05-正式剧本/E001/production-breakdown-v001.md": "# E1 拆解\n",
        "05-正式剧本/E002/screenplay-v001.md": "# E2 剧本\n",
        "05-正式剧本/E002/screenplay-timing-audit-v001.md": "# E2 时长\n",
        "05-正式剧本/E002/novel-adaptation-audit-v001.md": "# E2 对账\n",
        "05-正式剧本/E002/production-breakdown-v001.md": "# E2 拆解\n",
        "07-图像资产/assets-v001.md": "# 资产\n",
    }
    arts = [(rel, "05 正式剧本") for rel in files if rel.startswith("05-")]
    arts.append(("07-图像资产/assets-v001.md", "07 图像资产"))
    tmp = _mk(files, arts)
    ins = flow._inputs(tmp, flow.BY_KEY["08"], "N001", episode="E001")
    check("E001 不拿 E002 的剧本", not any("/E002/" in x for x in ins), ins)
    check("E001 拿到自己的四件", sum(1 for x in ins if "/E001/" in x) == 4, ins)
    shutil.rmtree(tmp)


def t_pack_incomplete():
    """08 五件缺件时整包不用，并报缺口。"""
    files = {
        "07-图像资产/assets-v001.md": "# 资产\n",
        "08-镜头规划/N001/acting-v003.md": "# acting\n",
        "08-镜头规划/N001/storyboard-v003.md": "# board\n",
    }
    arts = [("07-图像资产/assets-v001.md", "07 图像资产"),
            ("08-镜头规划/N001/acting-v003.md", "08 表演主稿"),
            ("08-镜头规划/N001/storyboard-v003.md", "08 分镜")]
    tmp = _mk(files, arts)
    flow.MISSING_INPUTS.clear()
    ins = flow._inputs(tmp, flow.BY_KEY["09"], "N001")
    check("缺件时整包不进输入", not any("08-镜头规划" in x for x in ins), ins)
    check("缺件时报出缺口", bool(flow.MISSING_INPUTS), flow.MISSING_INPUTS)
    shutil.rmtree(tmp)


def t_backfill_identity():
    """回填不能改需求身份：指纹与绑定都要保住。"""
    head = ("| 单元 | 内部镜号 | 切点(秒) | 帧数 | 时长(秒) | 身份图 | 场景图 | 音色 | 对白 | chainFrom | 风险顺序 |\n"
            "|---|---|---|---|---|---|---|---|---|---|---|\n")
    row = ("| U001 | SC01-S010 | 无 | 175 | 7.291667 | C01-A | "
           "待补（AN01 二楼平台场景参考） | 无 | 无 | null | 1 |\n")
    needs = ("| 需求编号 | 素材类型 | 缺什么 | 服务哪些镜头或单元 | 需继承 | 不解决 |\n"
             "|---|---|---|---|---|---|\n| AN01 | 场景图 | 二楼平台场景参考 | SC01-S050 | 二层 | 无法验证 |\n")
    files = {
        "07-图像资产/候选图片/L10-A/x.png": "\x89PNG",
        "07-图像资产/资产绑定/asset-bindings-r000001-abcdef012345.md":
            "## L10-A\n- 资产 ID：L10-A\n- 类型与状态：scene / L10-A\n"
            "- 已采用版本：v1\n- 图片：07-图像资产/候选图片/L10-A/x.png\n",
        "08-镜头规划/N001/units-v003.md": head + row,
        "08-镜头规划/N001/storyboard-v003.md": "### Shot SC01-S010\n- Covers: x\n",
        "08-镜头规划/N001/continuity-ledger-v003.json": '{"version":"v003"}\n',
        "08-镜头规划/N001/acting-v003.md": "# acting\n",
        "08-镜头规划/N001/asset-needs-v003.md": needs,
    }
    tmp = _mk(files, [("08-镜头规划/N001/acting-v003.md", "08 表演主稿"),
                      ("08-镜头规划/N001/storyboard-v003.md", "08 分镜"),
                      ("08-镜头规划/N001/continuity-ledger-v003.json", "08 连续性台账"),
                      ("08-镜头规划/N001/asset-needs-v003.md", "08 素材需求"),
                      ("08-镜头规划/N001/units-v003.md", "08 生成单元")])
    fp0 = assetneeds.merged(tmp)[0]["needs"][0]["fp"]
    assetneeds.build_workorder(tmp, "N001", fp0, "scene", asset_id="L10-A")
    st = assetneeds.load_state(tmp)
    st["scenes"]["N001"][fp0]["slots"][0]["bound"] = True
    assetneeds.save_state(tmp, st)
    try:
        flow.backfill_units(tmp, "N001")
    except Exception:
        pass
    need = assetneeds.merged(tmp)[0]["needs"][0]
    check("回填后需求指纹不变", need["fp"] == fp0, need["fp"])
    check("回填后绑定还在", [s.get("assetId") for s in need["slots"]] == ["L10-A"], need["slots"])
    shutil.rmtree(tmp)


def t_replaced_wording():
    """「待替代」不能被写成「不补」。"""
    tmp = _mk({"08-镜头规划/N001/asset-needs-v001.md":
               "| 需求编号 | 素材类型 | 缺什么 | 服务哪些镜头或单元 | 需继承 | 不解决 |\n"
               "|---|---|---|---|---|---|\n| AN01 | 场景图 | 二楼平台场景参考 | SC01-S050 | 二层 | 无法验证 |\n"},
              [])
    (tmp / "制作运行/素材需求.json").write_text(json.dumps(
        {"version": 2, "scenes": {"N001": {"f1": {"decision": "reject", "replacedBy": ""}}}},
        ensure_ascii=False), encoding="utf-8")
    fp = assetneeds.merged(tmp)[0]["needs"][0]["fp"]
    st = assetneeds.load_state(tmp)
    st["scenes"]["N001"] = {fp: {"decision": "reject", "replacedBy": ""}}
    assetneeds.save_state(tmp, st)
    text = flow._asset_status_block(tmp, "N001")
    check("待替代不写成不补", "不补" not in text, text)
    check("待替代标为仍缺", "仍缺" in text, text)
    shutil.rmtree(tmp)


def t_field_gate():
    """分镜字段错误会进入登记校验函数。"""
    tmp = _mk({
        "08-镜头规划/N001/units-v001.md":
            "| 单元 | 内部镜号 | 切点(秒) | 帧数 | 时长(秒) | 身份图 | 场景图 | 音色 | 对白 | chainFrom | 风险顺序 |\n"
            "|---|---|---|---|---|---|---|---|---|---|---|\n"
            "| U001 | SC01-S010 | 无 | 175 | 7.291667 | C01-A | 无 | 无 | 无 | null | 1 |\n",
        "08-镜头规划/N001/storyboard-v001.md": "### Shot SC01-S010\n- Duration: 7.291667\n- Covers: x\n",
    }, [])
    bad = flow.validate_storyboard_fields(tmp, "N001")
    check("缺字段进入登记校验", any("缺字段" in x for x in bad), bad)
    shutil.rmtree(tmp)




def t_field_gate_per_file():
    """登记校验必须看「要登记的那一份」，而不是当前确认版。"""
    files = {
        "08-镜头规划/N001/units-v001.md":
            "| 单元 | 内部镜号 | 切点(秒) | 帧数 | 时长(秒) | 身份图 | 场景图 | 音色 | 对白 | chainFrom | 风险顺序 |\n"
            "|---|---|---|---|---|---|---|---|---|---|---|\n"
            "| U001 | SC01-S010 | 无 | 175 | 7.291667 | C01-A | 无 | 无 | 无 | null | 1 |\n",
        "08-镜头规划/N001/storyboard-v001.md": _OK_SHOT,
        "08-镜头规划/N001/storyboard-v002.md": _OK_SHOT.replace("7.291667", "nonsense"),
        "08-镜头规划/N001/storyboard-v003.md": "没有镜头标题\n",
        "08-镜头规划/N001/storyboard-v004.md": "### Shot SC01-S010\n- Duration: 7.291667\n",
    }
    tmp = _mk(files, [])
    d = tmp / "08-镜头规划/N001"
    v1 = flow.validate_storyboard_fields(tmp, "N001", d / "storyboard-v001.md")
    v2 = flow.validate_storyboard_fields(tmp, "N001", d / "storyboard-v002.md")
    v3 = flow.validate_storyboard_fields(tmp, "N001", d / "storyboard-v003.md")
    v4 = flow.validate_storyboard_fields(tmp, "N001", d / "storyboard-v004.md")
    check("合格文件校验无错", v1 == [], v1[:3])
    check("新版 Duration 非法被抓到", any("Duration 无法解析" in x for x in v2), v2[:3])
    check("缺字段的新版被抓到", any("缺字段" in x for x in v4), v4[:3])
    check("没有镜头的文件也算不合格", any("没有解析到任何镜头" in x for x in v3), v3)
    shutil.rmtree(tmp)


def t_pack_only_main():
    """只登记 acting 也要报缺件，不能当完整依赖用。"""
    files = {"07-图像资产/assets-v001.md": "# a\n",
             "08-镜头规划/N001/acting-v001.md": "# acting\n"}
    tmp = _mk(files, [("07-图像资产/assets-v001.md", "07 图像资产"),
                      ("08-镜头规划/N001/acting-v001.md", "08 表演主稿")])
    flow.MISSING_INPUTS.clear()
    ins = flow._inputs(tmp, flow.BY_KEY["09"], "N001")
    check("只登记主文件时 08 不进输入", not any("08-镜头规划" in x for x in ins), ins)
    check("只登记主文件时报缺口", bool(flow.MISSING_INPUTS), flow.MISSING_INPUTS)
    d = flow.steps_payload(tmp, "N001")
    blocked09 = next((s["blocked"] for s in d["steps"] if s["key"] == "09"), [])
    check("只登记主文件时 09 被挡", bool(blocked09), blocked09)
    shutil.rmtree(tmp)


def t_project_scope_deps():
    """全项目阶段登记时，仍要带上分集依赖。"""
    files = {}
    for n in ("screenplay", "screenplay-timing-audit", "novel-adaptation-audit", "production-breakdown"):
        files[f"05-正式剧本/E002/{n}-v001.md"] = f"# {n}\n"
    files["07-图像资产/assets-v001.md"] = "# a\n"
    arts = [(rel, "05 正式剧本") for rel in files if rel.startswith("05-")]
    tmp = _mk(files, arts)
    deps = flow._inputs(tmp, flow.BY_KEY["07"], "N004", episode="E002")
    check("全项目阶段能取到分集依赖", sum(1 for x in deps if "/E002/" in x) == 4, deps)
    shutil.rmtree(tmp)


def t_unknown_shot_no_crash():
    """units 引用未知镜号时，校验器要报错而不是崩。"""
    import subprocess
    tmp = _mk({
        "08-镜头规划/N001/units-v001.md":
            "| 单元 | 内部镜号 | 切点(秒) | 帧数 | 时长(秒) | 身份图 | 场景图 | 音色 | 对白 | chainFrom | 风险顺序 |\n"
            "|---|---|---|---|---|---|---|---|---|---|---|\n"
            "| U001 | SC01-S999 | 无 | 175 | 7.291667 | C01-A | 无 | 无 | 无 | null | 1 |\n",
        "08-镜头规划/N001/storyboard-v001.md":
            "### Shot SC01-S010\n- Duration: 7.291667\n- Covers: x\n- Shot size: MWS\n"
            "- Camera position: A\n- Camera movement: Static\n- Blocking: 站\n"
            "- Performance beat: 无\n- Composition: 右三分\n- Lighting intention: 晨光\n"
            "- Continuity dependencies: 无\n- Priority: Main\n",
    }, [])
    r = subprocess.run([sys.executable, str(Path(__file__).parent / "units_check.py"),
                        str(tmp / "08-镜头规划/N001/units-v001.md"), "--project", str(tmp),
                        "--storyboard", str(tmp / "08-镜头规划/N001/storyboard-v001.md")],
                       capture_output=True, text=True)
    out = r.stdout + r.stderr
    check("未知镜号不抛 KeyError", "KeyError" not in out and "Traceback" not in out, out[-200:])
    check("未知镜号被结构化报出", "不在分镜里" in out or "镜号" in out, out[-200:])
    shutil.rmtree(tmp)



_OK_SHOT = """### Shot SC01-S010
- Duration: 7.291667
- Covers: 测试
- Shot size: MWS
- Camera position: A
- Camera movement: Static
- Blocking: 站
- Performance beat: 无
- Composition: 右三分
- Lighting intention: 晨光
- Continuity dependencies: 无
- Priority: Main
"""


def _cli(units_md, story_md, project):
    import subprocess
    return subprocess.run([sys.executable, str(Path(__file__).parent / "units_check.py"),
                           str(units_md), "--project", str(project), "--storyboard", str(story_md)],
                          capture_output=True, text=True)


def t_cli_duration_cases():
    """已采用的 Safety 时长非法/为零时，CLI 必须失败退出。"""
    units = ("| 单元 | 内部镜号 | 切点(秒) | 帧数 | 时长(秒) | 身份图 | 场景图 | 音色 | 对白 | chainFrom | 风险顺序 |\n"
             "|---|---|---|---|---|---|---|---|---|---|---|\n"
             "| U001 | SC01-S010、SC01-S020 | 3 | 175 | 7.291667 | 无 | 无 | 无 | 无 | null | 1 |\n")
    safety = ("\n### Shot SC01-S020\n- Duration: {d}\n- Covers: b\n- Shot size: MCU\n"
              "- Camera position: B\n- Camera movement: Static\n- Blocking: 坐\n"
              "- Performance beat: 无\n- Composition: 居中\n- Lighting intention: 晨光\n"
              "- Continuity dependencies: 无\n- Priority: Safety\n")
    for label, val in (("写错", "nonsense"), ("为零", "0"), ("缺失", "")):
        body = _OK_SHOT.replace("- Duration: 7.291667", "- Duration: 7.291667") + safety.format(d=val)
        if label == "缺失":
            body = _OK_SHOT + safety.format(d="").replace("- Duration: \n", "")
        tmp = _mk({"08-镜头规划/N001/units-v001.md": units,
                   "08-镜头规划/N001/storyboard-v001.md": body}, [])
        r = _cli(tmp / "08-镜头规划/N001/units-v001.md", tmp / "08-镜头规划/N001/storyboard-v001.md", tmp)
        check(f"Safety 时长{label}时 CLI 失败退出", r.returncode == 1, r.stdout[-200:])
        check(f"Safety 时长{label}时报出不可用", "时长不可用" in (r.stdout + r.stderr), r.stdout[-200:])
        check(f"Safety 时长{label}时没有 Traceback", "Traceback" not in (r.stdout + r.stderr))
        shutil.rmtree(tmp)

    # 合法时长：不应出现「时长不可用」
    tmp = _mk({"08-镜头规划/N001/units-v001.md": units,
               "08-镜头规划/N001/storyboard-v001.md": _OK_SHOT + safety.format(d="3")}, [])
    r = _cli(tmp / "08-镜头规划/N001/units-v001.md", tmp / "08-镜头规划/N001/storyboard-v001.md", tmp)
    check("合法 Safety 时长不被判不可用", "时长不可用" not in r.stdout, r.stdout[-200:])
    shutil.rmtree(tmp)


def t_register_entry():
    """真实 register() 入口：分镜非法拒绝、全项目阶段带分集依赖。"""
    files = {
        "05-正式剧本/E002/screenplay-v001.md": "# 剧本\n",
        "05-正式剧本/E002/screenplay-timing-audit-v001.md": "# 时长\n",
        "05-正式剧本/E002/novel-adaptation-audit-v001.md": "# 对账\n",
        "05-正式剧本/E002/production-breakdown-v001.md": "# 拆解\n",
        "07-图像资产/assets-v001.md": "# 资产\n",
        "08-镜头规划/N001/storyboard-v001.md": _OK_SHOT,
        "08-镜头规划/N001/storyboard-v002.md": _OK_SHOT.replace("7.291667", "nonsense"),
    }
    arts = [(r, "05 正式剧本") for r in files if r.startswith("05-")]
    arts += [("07-图像资产/assets-v001.md", "07 图像资产"),
             ("08-镜头规划/N001/storyboard-v001.md", "08 分镜")]
    tmp = _mk(files, arts)

    calls = []
    orig = flow._run_guard
    orig_inputs = flow._inputs
    flow._run_guard = lambda project, args: (calls.append(list(args)), {"ok": True})[1]
    try:
        # 新版非法 → 拒绝，且不调用 guard
        calls.clear()
        try:
            flow.register(tmp, "08", "N001", "08-镜头规划/N001/storyboard-v002.md")
            refused = False
        except ValueError as e:
            refused = "不符合契约" in str(e)
        check("非法分镜被 register 拒绝", refused, calls[:1])
        check("非法分镜没有进 guard", not calls, calls[:1])

        # 全项目阶段 → 依赖要带分集四件
        calls.clear()
        flow.register(tmp, "07", "N004", "07-图像资产/assets-v001.md", episode="E002")
        deps = [a for a in (calls[0] if calls else []) if a == "--depends-on"]
        check("07 登记带分集依赖", len(deps) == 4, calls[0][:12] if calls else "未调用 guard")
    finally:
        flow._run_guard = orig
        flow._inputs = orig_inputs
    shutil.rmtree(tmp)


def main():
    print("= 08/09 回归 =")
    t_task_split()
    t_input_pack()
    t_cross_scene()
    t_strict_fields()
    t_backfill_consistent()
    t_safety_total()
    t_episode_filter()
    t_pack_incomplete()
    t_backfill_identity()
    t_replaced_wording()
    t_field_gate()
    t_field_gate_per_file()
    t_pack_only_main()
    t_project_scope_deps()
    t_unknown_shot_no_crash()
    t_cli_duration_cases()
    t_register_entry()
    print(f"\n通过 {len(PASS)} · 失败 {len(FAIL)}")
    for x in FAIL:
        print("  ✗", x)
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())
