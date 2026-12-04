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
assert len(d["units"]) == 5, len(d["units"])
by = {u["id"]: u for u in d["units"]}
assert by["U005"]["shots"] == "SC01-S065；SC01-S070", by["U005"]
shots = {s["id"]: s for s in scenes.shot_details(P, "N001")}
assert shots["SC01-S065"]["unit"] == "U005", shots["SC01-S065"]

b = scenes.build(P)["scenes"]
n1 = next(s for s in b if s["id"] == "N001")
assert n1["acting"]["version"].startswith("v"), n1.get("acting")
expected_stage = 3 if n1.get("videos") else 2
assert n1["stage"] == expected_stage, n1["stage"]
print("scenes-v2 ok")
