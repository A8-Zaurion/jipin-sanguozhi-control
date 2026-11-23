# -*- coding: utf-8 -*-
"""天下时局 → 找「前往」→ 打敌国刷战功。"""
import json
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
import 稳点
import 看页

g = 服.接()
if not 坐标.就绪():
    坐标.标定(g, 静默=True)
打("[就绪] %.1fs | %s" % (time.time() - t0, 认屏.认(g)))


def 扫():
    return json.loads(g.eval(看页.JS))["节点"]


def 找文(文, 屏内=True):
    out = []
    for o in 扫():
        if not o["vis"] or o["x"] is None:
            continue
        if 文 in (o["text"] or "") or 文 in str(o["name"] or ""):
            if 屏内 and not (0 <= o["x"] <= 640 and 0 <= o["y"] <= 1096):
                continue
            out.append((o["x"] + o["w"] // 2, o["y"] + o["h"] // 2))
    return out


# 1) 点「天下时局」
b = 找文("天下时局")
打("[天下时局按钮] %s" % (b[:2],))
if b:
    调.鼠标点(g, b[0][0], b[0][1], 后等=2.2)
    time.sleep(0.6)

W = list(dict.fromkeys([w.strip() for w in 认屏.字面(g) if w.strip()]))
打("[认屏] %s | 字面 %d" % (认屏.认(g), len(W)))
打("[全部字面]")
for i, s in enumerate(W[:30]):
    打("   %2d | %r" % (i, s))

打("[图] %s" % (稳点.存图(g, "时局界面"),))
打("[总] %.1fs" % (time.time() - t0))
