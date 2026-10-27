# -*- coding: utf-8 -*-
"""
日常.py —— 一条命令跑完整个游戏循环（左总 2026-10-27 15:50）

循环顺序（每轮）：
  1. 回世界地图
  2. 有金标记（民情/野怪）→ 打
  3. 清红点领奖（只进有红点的入口，只点绿「领取」）
  4. 封地里有绿↑箭头 → 升建筑
  5. 有经验书 → 升武将
  6. 一行汇总

安全（写死）
  ✘ 金色按钮不点（可能充值）→ 只有出征流程里的「出发/进攻」允许点
  ✘ 地图底部聊天条（y 600~640）不点
  ✘ 战斗里只点「下一战」(372,673)，聊天图标紧邻，不碰
  ✘ 认不出界面 → 只点返回

用法
  python 日常.py 1800          # 跑 30 分钟
  python 日常.py 600 1         # 10 分钟，每场只打 1 波（试跑）
"""
import io
import sys
import time

import numpy as np
from PIL import Image

from 连接 import Game
import 找标记 as 标记模块
import 刷怪 as 刷怪模块
import 清红点 as 清红点模块
import 找升级 as 升级模块

世界 = (41, 712)
封地 = (41, 712)
标准 = (804, 1464)

_上支箭 = None       # 上一轮点的绿箭头坐标（跨轮保持，用来发现"点了没反应"）
_连无效 = 0          # 同一支箭连续无效次数


def 取图(g, q=72):
    raw = g.截图(fmt="jpeg", quality=q)
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if im.size != 标准:
        im = im.resize(标准)
    return np.asarray(im)


def 一轮(g, 波数=16):
    录 = []
    # 1) 有怪就打
    a = 取图(g)
    标 = 刷怪模块.找标记(a)
    if 标:
        r = 刷怪模块.打一场(g, 波数)
        录.append("打怪:" + r)
    else:
        录.append("打怪:无标记")
    # 2) 清红点领奖
    try:
        结果 = 清红点模块.一遍(g)
        领 = sum(v for k, v in 结果.items() if not k.startswith("_"))
        录.append("领奖:%d" % 领)
    except Exception as e:
        录.append("领奖:异常(%s)" % str(e)[:20])
    # 3) 有绿箭头就升建筑（只在无弹窗时；同一点连续无效 3 次就停手）
    try:
        a = 取图(g)
        if 刷怪模块.弹窗度(a) >= 1.6:
            录.append("升建筑:有面板先退出")
            g.tap(31, 131, hold_ms=50, 后等=1.2)
        else:
            箭 = 升级模块.找箭头(a)
            if not 箭:
                录.append("升建筑:无绿箭头")
            else:
                x, y = int(箭[0]["css"][0]), int(箭[0]["css"][1])
                global _上支箭, _连无效
                if (x, y) == _上支箭:
                    _连无效 += 1
                else:
                    _上支箭, _连无效 = (x, y), 1
                if _连无效 >= 3:
                    录.append("升建筑:同点(%d,%d)连续无效,停手" % (x, y))
                else:
                    g.连点([(x, y, 1600)], hold_ms=26, 间隔_ms=45)
                    录.append("升建筑:点箭头(%d,%d)" % (x, y))
    except Exception as e:
        录.append("升建筑:异常(%s)" % str(e)[:20])
    return " | ".join(录)


def 主(时长=1800, 波数=16):
    global _上支箭, _连无效
    _上支箭, _连无效 = None, 0
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    t0 = time.time()
    轮 = 0
    try:
        while time.time() - t0 < 时长:
            轮 += 1
            r = 一轮(g, 波数)
            print("[%s] 第%d轮 %s" % (time.strftime("%H:%M:%S"), 轮, r), flush=True)
            time.sleep(3)
    finally:
        g.close()
        print("日常结束：%d 轮，%.1f 分钟，禁点区拦截 %d 次"
              % (轮, (time.time() - t0) / 60, g.拦截数))


if __name__ == "__main__":
    主(int(sys.argv[1]) if len(sys.argv) > 1 else 1800,
       int(sys.argv[2]) if len(sys.argv) > 2 else 16)
