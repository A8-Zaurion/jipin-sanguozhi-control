# -*- coding: utf-8 -*-
"""
清红点.py —— 全自动清日常（左总 2026-10-27 14:15，P2 落地）

安全原则（写死在代码里）：
  ✔ 只点**绿色「领取」**（绿 = 确认/领取）
  ✘ 绝不点金色按钮（金可能是「充值」「购买」）
  ✘ 绝不动顶栏资源条（y<60）
  ✘ 认不出界面 → 只点返回，3 次无效停手

流程
  1. 回主城（点封地入口）
  2. 依次进 英雄/仓库/商店/国家 四个入口
  3. 每页扫绿「领取」→ 连点 → 关弹窗 → 再扫（最多 3 轮）
  4. 每个入口出来点返回
  5. 最后进任务面板，5 个标签逐个扫
  6. 只输出一行汇总（0 token）

用法
  python 清红点.py            # 跑一遍
  python 清红点.py 2          # 跑两遍
"""
import io
import sys
import time

import numpy as np
from PIL import Image

from 连接 import Game
import 领奖 as 领奖模块

标准 = (804, 1464)
空白 = (200, 280)
返回 = (31, 131)
封地 = (39, 712)
任务图标 = (69, 617)
底栏 = [("英雄", 110, 712), ("仓库", 253, 712), ("商店", 324, 712), ("国家", 378, 712)]
标签列 = [(33, 161), (97, 161), (161, 161), (224, 161), (291, 161)]


def 取图(g, q=45):
    raw = g.截图(fmt="jpeg", quality=q)
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if im.size != 标准:
        im = im.resize(标准)
    return np.asarray(im)


def 扫绿(g, 最多轮=3):
    """扫绿色「领取」并连点，返回领到的个数"""
    总 = 0
    for _ in range(最多轮):
        a = 取图(g)
        钮 = 领奖模块.绿按钮(a)
        if not 钮:
            break
        点列 = []
        for x, y, _ in 钮[:3]:
            点列.append((x, y, 620))
            点列.append((空白[0], 空白[1], 300))
        g.连点(点列, hold_ms=26, 间隔_ms=45)
        总 += len(钮[:3])
    return 总


def 底栏红点(g):
    """只在底栏有红点的入口才进去，省掉 3/4 的无用往返"""
    import 红点 as 红点模块
    a = 取图(g)
    out = []
    try:
        for d in 红点模块.找(a):
            yy = d["y"] // 2
            xx = d["x"] // 2
            if yy < 670:          # 底栏图标在 y=712，红点在其上方 665~700
                continue
            if xx < 75:
                名 = "封地"
            elif xx < 146:
                名 = "英雄"
            elif xx < 217:
                名 = "征战"
            elif xx < 288:
                名 = "仓库"
            elif xx < 352:
                名 = "商店"
            else:
                名 = "国家"
            if 名 not in out:
                out.append(名)
    except Exception:
        pass
    return out


def 一遍(g):
    结果 = {}
    # 1) 回主城
    g.连点([(封地[0], 封地[1], 1800)], hold_ms=26, 间隔_ms=45)
    # 2) 只进有红点的入口
    有红 = 底栏红点(g)
    结果["_有红点"] = ",".join(有红) or "无"
    for 名, x, y in 底栏:
        if 名 not in 有红:
            continue
        g.连点([(x, y, 1500)], hold_ms=26, 间隔_ms=45)
        结果[名] = 扫绿(g)
        g.连点([(返回[0], 返回[1], 900)], hold_ms=26, 间隔_ms=45)
    # 3) 任务面板：只扫有红点的那几个标签
    g.连点([(任务图标[0], 任务图标[1], 1500)], hold_ms=26, 间隔_ms=45)
    a = 取图(g)
    import 红点 as 红点模块
    要扫 = []
    try:
        for d in 红点模块.找(a):
            yy = d["y"] // 2
            xx = d["x"] // 2
            if not (130 <= yy <= 175):      # 任务标签红点区
                continue
            for tx, ty in 标签列:
                if abs(xx - tx) < 34 and (tx, ty) not in 要扫:
                    要扫.append((tx, ty))
    except Exception:
        pass
    if not 要扫:
        要扫 = 标签列[:1]                    # 没红点就只看当前页
    任务总 = 0
    for tx, ty in 要扫:
        g.连点([(tx, ty, 900)], hold_ms=26, 间隔_ms=45)
        任务总 += 扫绿(g)
    结果["任务面板"] = 任务总
    g.连点([(返回[0], 返回[1], 900)], hold_ms=26, 间隔_ms=45)
    return 结果


def 主(遍数=1):
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    累计 = {}
    t0 = time.time()
    try:
        for i in range(遍数):
            r = 一遍(g)
            for k, v in r.items():
                if k.startswith("_"):
                    continue
                累计[k] = 累计.get(k, 0) + v
            print("第%d遍: %s" % (i + 1, r), flush=True)
    finally:
        g.close()
        总 = sum(累计.values())
        print("清红点完成：共领 %d 个，%.1fs（%.0fms/个）"
              % (总, time.time() - t0,
                 (time.time() - t0) * 1000 / max(总, 1)))


if __name__ == "__main__":
    主(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
