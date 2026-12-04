# N001 TDD 红→绿记录

实现遵循“先失败、再实现、再全绿”。以下是关键红跑记录（不是事后补测）。

| 测试 | 红跑 | 失败原因 | 绿跑 |
|---|---|---|---|
| `app/test_gate_v2.py` | `python3 app/test_gate_v2.py` → exit 1 | `ModuleNotFoundError: No module named 'gate'` | `gate-v2 ok`，exit 0 |
| `app/test_scenes_v2.py` | `python3 app/test_scenes_v2.py` → exit 1 | `AttributeError: module 'scenes' has no attribute 'unit_details'` | `scenes-v2 ok`，exit 0 |
| `app/test_firstframe_v2.py` | `python3 app/test_firstframe_v2.py` → exit 1 | `first_for_unit` 对 `SC01-S010` 返回 None | `firstframe-v2 ok`，exit 0 |
| `app/test_director_api.py` | `python3 app/test_director_api.py` → exit 1 | `/api/scenes` 缺 `reviewState` | `director-api ok`，exit 0 |
| `app/e2e_n001.py` | `python3 app/e2e_n001.py` → exit 1 | 首屏 URL 缺 `scene=N001`（旧 boot 不写 URL） | `e2e n001 ok`，exit 0 |

后续 gate 行为测试（场次证据、镜头 revise/hold/未审、units 版本、08/09 不同版、重复活动、只勾绿单元）均在实现前后逐项运行；最终 `python3 app/test_all.py --fast` = 57 通过 / 0 失败 / 2 跳过，`e2e_n001.py` 连续多次 exit 0。
