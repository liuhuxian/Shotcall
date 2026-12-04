#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""首帧 SC 链路：候选目录、采用、按单元取帧、vjobs.firstFrame。"""
import os
import tempfile
from pathlib import Path
from unittest import mock

_tmp = Path(tempfile.mkdtemp(prefix="ff-v2-"))
os.environ["SHOTCALL_VJOBS_FILE"] = str(_tmp / "vjobs.json")
import firstframe
import vjobs

P = _tmp
(P / "制作运行/首帧候选/N001/SC01-S010").mkdir(parents=True)
(P / "制作运行/首帧候选/N001/SH001").mkdir(parents=True)
(P / "制作运行/首帧候选/N001/SC01-S010/a.png").write_bytes(b"x")
(P / "制作运行/首帧候选/N001/SH001/old.png").write_bytes(b"y")
firstframe.store.state_dir = lambda p: p / "制作运行"

rec = firstframe.adopt(P, "N001", "SC01-S010",
                       "制作运行/首帧候选/N001/SC01-S010/a.png")
assert rec["shot"] == "SC01-S010", rec
assert firstframe.first_for_unit(P, "N001", "SC01-S010") == rec["file"]
assert firstframe.first_for_unit(P, "N001", "SC01-S065；SC01-S070") is None

unit = {"id": "U001", "shots": "SC01-S010", "seconds": 1, "prompt": "p",
        "refs": [], "source": "x.md"}
with mock.patch.object(vjobs.sched, "submit"):
    out = vjobs.submit(P, "N001", [{"unit": unit, "count": 1}], seed=1, steps=6)
job = vjobs._jobs[out["jobs"][0]]
assert job.get("firstFrame") == rec["file"], job.get("firstFrame")

print("firstframe-v2 ok")
