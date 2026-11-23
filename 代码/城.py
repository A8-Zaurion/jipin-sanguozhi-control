# -*- coding: utf-8 -*-
"""点城池 → 重扫城下按钮 → 点「详情」→ 返回面板文字。

★ 2026-11-11 11:5x 踩过的坑：点完城池后，城下那三个按钮（详情/前往/建设）
  **坐标是重新生成的**，沿用点城前的旧坐标会点到地图上（表现为镜头跳走）。
  正确顺序：点城 → **重新扫一遍** → 再点详情。

★ 坐标来源（左总 2026-11-11 定的两类规律）：
  · 城池本体在地图上 → 用 地图.找()；找不到就用调用方给的截图坐标
  · 详情/前往/建设 是 UI 浮层 → 用引擎节点，准

用法：
    python 代码/城.py 汝南
    python 代码/城.py 汝南 299 495      # 直接给城池的舞台坐标（截图算出来的）
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(HERE)

t0 = time.time()


def 打(*a):
    print(*a, flush=True)


import 通道
if not 通道.服务活着():
    通道.起常驻服务(等就绪=60, 说=lambda s: None)

import 服
import 页
import 认屏
import 坐标
import 调
import 地图
import 稳点
import 看页
import json

g = 服.接()
if not 坐标.就绪():
    坐标.标定(g, 静默=True)
打("[就绪] %.1fs | %s" % (time.time() - t0, 认屏.认(g)))

城名 = sys.argv[1] if len(sys.argv) > 1 else "汝南"
坐标给定 = None
if len(sys.argv) >= 4:
    坐标给定 = (int(sys.argv[2]), int(sys.argv[3]))


def 屏内按钮(文字):
    """扫当前页，返回该文字在屏幕内的节点中心（UI 浮层用，准）。"""
    d = json.loads(g.eval(看页.JS))
    out = []
    for o in d["节点"]:
        if o["vis"] and o["text"] == 文字 and o["x"] is not None and 0 <= o["x"] <= 640 and 0 <= o["y"] <= 1096:
            out.append((o["x"] + o["w"] // 2, o["y"] + o["h"] // 2, o["w"], o["h"]))
    return out


点 = 坐标给定 or (地图.找(g, 城名) or (None, None, None))[:2]
打("[城池坐标] %s" % (点,))
if not 点 or 点[0] is None:
    打("✗ 找不到「%s」，请用「%s x y」直接给舞台坐标（截图 ×1.03/×1.01）" % (城名, sys.argv[0]))
    sys.exit(1)

调.鼠标点(g, int(点[0]), int(点[1]), 后等=1.0)
time.sleep(0.25)

# ★ 关键：重新扫，别用旧坐标
btns = 屏内按钮("详情")
打("[城下按钮] 详情 x%d %s" % (len(btns), btns[:2]))
if not btns:
    W = list(dict.fromkeys([w.strip() for w in 认屏.字面(g) if w.strip()]))
    打("✗ 没点出城下按钮，当前字面里有的按钮：%s"
      % [w for w in W if w in ("详情", "前往", "建设", "编组", "拜访", "攻击", "出征", "讨伐")])
    sys.exit(1)

x, y, _, _ = btns[0]
调.鼠标点(g, x, y, 后等=1.2)
time.sleep(0.3)

W = list(dict.fromkeys([w.strip() for w in 认屏.字面(g) if w.strip()]))
打("[详情面板] %d 条：" % len(W))
for i, s in enumerate(W[:30]):
    打("   %2d | %r" % (i, s))
打("[总] %.1fs" % (time.time() - t0))
打("[图] %s" % (稳点.存图(g, "城详情_" + 城名),))
