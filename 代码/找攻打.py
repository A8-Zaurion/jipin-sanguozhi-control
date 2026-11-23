# -*- coding: utf-8 -*-
"""找出征/攻打入口 —— 一条命令跑完：回地图 → 找目标城 → 拖到可点区 → 点城 → 详情 → 列按钮。

★ 2026-11-11 11:5x 左总「熟悉的场景做快一点，点击间隔更少」
  ⇒ 本脚本一次进程内连续做完所有步骤，**不再每条命令重复起服务、重复标定**。
  起服务 3s × 往返 8 次 ≈ 25s 的浪费，压成一次 3s。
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
打("[起服务] %.2fs" % (time.time() - t0))

import 服
import 页
import 认屏
import 坐标
import 调
import 地图
import 稳点
import 弹窗

g = 服.接()
if not 坐标.就绪():
    坐标.标定(g, 静默=True)
打("[连接+标定] %.2fs | 门牌=%s 认屏=%s" % (time.time() - t0, 页.态(g), 认屏.认(g)))

目标 = sys.argv[1] if len(sys.argv) > 1 else "汝南"

打("[回到地图] %s" % (页.到(g, "世界地图"),))
弹窗.清(g, 打印=False)

p = 地图.找(g, 目标)
打("[找 %s] %s" % (目标, p))
if not p:
    for 备 in ("汝南", "官渡", "邯郸"):
        p = 地图.找(g, 备)
        if p:
            目标 = 备
            打("[改用] %s -> %s" % (备, p))
            break
if not p:
    打("✗ 地图上找不到目标城")
    sys.exit(1)

if not (260 <= p[1] <= 820):
    地图.拖到(g, 目标)
    p = 地图.找(g, 目标)
    打("[拖完] %s -> %s" % (目标, p))

if p:
    x, y = p[0], p[1]
    打("[点城] (%d,%d)" % (x, y))
    调.鼠标点(g, x, y, 后等=1.0)
    W = set(w.strip() for w in 认屏.字面(g) if w.strip())
    按钮 = [w for w in W if w in ("详情", "前往", "建设", "编组", "拜访", "攻击", "出征", "讨伐", "攻打")]
    打("[城下按钮] %s" % (按钮,))

if "详情" in set(w.strip() for w in 认屏.字面(g)):
    调.点字(g, "详情", 后等=1.2)
    time.sleep(0.4)
    W = list(dict.fromkeys([w.strip() for w in 认屏.字面(g) if w.strip()]))
    打("[详情面板] 字面 %d 条：" % len(W))
    for i, s in enumerate(W[:26]):
        打("   %2d | %r" % (i, s))
else:
    打("✗ 没点出城下按钮")

打("[总耗时] %.2fs" % (time.time() - t0))
打("[图] %s" % (稳点.存图(g, "攻打入口"),))
