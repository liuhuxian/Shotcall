#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""场次索引：当前确认版 units、按单元明细、stage/acting。"""
import os
from pathlib import Path

import scenes

P = Path(os.environ.get("SHOTCALL_REAL_PROJECT", "/users/huxian/short_v/有谁共鸣2"))
if not (P / "08-镜头规划/N001").is_dir():
    print("scenes-v2 FAIL: no N001 project")
    raise SystemExit(2)

d = scenes.unit_details(P, "N001")
assert d["source"] == scenes._latest_units_path(P, "N001").name, d["source"]
# 不写死单元数：场次会随 08 重跑变化，这里只验证「解析与回链成立」。
assert len(d["units"]) >= 1, len(d["units"])
by = {u["id"]: u for u in d["units"]}
shots = {s["id"]: s for s in scenes.shot_details(P, "N001")}
# 每个单元声明的镜号，都能在分镜明细里回链到它自己
for uid, u in by.items():
    for sid in [x.strip() for x in u["shots"].replace("/", "；").split("；") if x.strip()]:
        if sid in shots:
            assert shots[sid]["unit"] == uid, (sid, shots[sid]["unit"], uid)
linked = [sid for sid, s in shots.items() if s.get("unit")]
assert linked, "没有任何镜头回链到单元"

b = scenes.build(P)["scenes"]
n1 = next(s for s in b if s["id"] == "N001")
assert n1["acting"]["version"].startswith("v"), n1.get("acting")
expected_stage = 3 if n1.get("videos") else 2
assert n1["stage"] == expected_stage, n1["stage"]
print("scenes-v2 ok")
