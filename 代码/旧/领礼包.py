# -*- coding: utf-8 -*-
"""
领礼包.py —— 扫封地/地图上的金色「可领取」礼盒，点掉并关弹窗（左总 2026-10-27 15:45）

识别依据（2026-10-27 实测，别凭感觉改）
  礼盒外观：一个金色圆环 + 中间白色礼盒，下方白字「可领取」
  实测几何：物理 128×96，**金色填充率只有 0.03**（金色是细圆环，不是实心）
  位置：CSS(194,352)  ← 之前用 fill>0.25 过滤，所以一个都检不出来

  排除项：
    · 左列图标（七日嘉年华/精彩活动/福利兑换/首充特惠）在 CSS x<90，一律不碰
    · 底部任务条/聊天条/底栏在 CSS y>600，一律不碰
    · 出征类金宽条（进攻/出发）在 y 535~650，也用上面的 y 上限挡掉

用法
  python 领礼包.py             # 扫一轮，最多点 6 个
  python 领礼包.py 3           # 最多点 3 个
"""
import sys
import time

import numpy as np
from PIL import Image

from 连接 import Game
import 刷怪
import 找按钮

最多默认 = 6
x范围 = (90, 360)      # 排除左列图标
y范围 = (120, 600)     # 排除底部任务条/底栏


def 找可领取(a):
    """返回 [(css_x, css_y, 像素数), ...]，按面积降序"""
    出 = []
    for x0, y0, x1, y1, n in 找按钮.连通块(找按钮.金色掩码(a)):
        bw, bh = x1 - x0, y1 - y0
        if not (95 <= bw <= 175 and 70 <= bh <= 130):
            continue
        if not (0.5 <= bw / float(bh) <= 1.7):
            continue
        fill = n / float(bw * bh)
        if fill > 0.12:                 # 圆环是空心的，实心金块不是礼盒
            continue
        cx, cy = (x0 + x1) // 4, (y0 + y1) // 4
        if not (x范围[0] <= cx <= x范围[1] and y范围[0] <= cy <= y范围[1]):
            continue
        出.append((cx, cy, int(n)))
    出.sort(key=lambda c: -c[2])
    return 出


领奖y带 = (470, 520)   # 弹出框里的金色「领奖」，实测 CSS(204,494) 256×80


def _金宽条(a, 最小宽=150, 最小高=40, y带=None):
    出 = []
    for x0, y0, x1, y1, n in 找按钮.连通块(找按钮.金色掩码(a)):
        bw, bh = x1 - x0, y1 - y0
        if bw < 最小宽 or bh < 最小高 or bw > 320:
            continue
        cx, cy = (x0 + x1) // 4, (y0 + y1) // 4
        if y带 and not (y带[0] <= cy <= y带[1]):
            continue
        出.append((cx, cy, int(n)))
    出.sort(key=lambda c: -c[2])
    return 出


def 领弹窗(g, 最多=4):
    """礼盒点开后：先点金色「领奖」，再点金色「确定」，直到弹窗消失。
    ⚠ 15:47 血的教训：这里原来直接连点空白，把领取框关掉了，奖励白丢。
      这游戏的领奖按钮是**金色**，不是绿色（绿按钮是任务/活动里的领取）。"""
    记 = []
    for _ in range(最多):
        a = 刷怪.取图(g)
        if 刷怪.弹窗度(a) < 1.6:
            return ("+".join(记) if 记 else "无弹窗")
        钮 = _金宽条(a, y带=领奖y带)
        if 钮:
            x, y, _ = 钮[0]
            g.连点([(x, y, 1500)], hold_ms=26, 间隔_ms=45)
            记.append("领奖(%d,%d)" % (x, y))
            continue
        钮 = _金宽条(a)
        if 钮:
            x, y, _ = 钮[0]
            g.连点([(x, y, 1100)], hold_ms=26, 间隔_ms=45)
            记.append("确认(%d,%d)" % (x, y))
            continue
        # 实在没有金钮，才退化成点空白（可能只是提示框）
        g.连点([(200, 280, 500)], hold_ms=24, 间隔_ms=40)
        记.append("点空白")
    return "+".join(记)


def 扫(g, 最多=最多默认):
    已点 = []
    结果 = []
    for i in range(最多):
        a = 刷怪.取图(g)
        cand = [c for c in 找可领取(a) if (c[0], c[1]) not in 已点]
        if not cand:
            break
        x, y, n = cand[0]
        已点.append((x, y))
        g.连点([(x, y, 1400)], hold_ms=26, 间隔_ms=45)
        结果.append("礼盒(%d,%d) → %s" % (x, y, 领弹窗(g)))
    return 结果


def 主(最多=最多默认):
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    t0 = time.time()
    try:
        结果 = 扫(g, 最多)
        if not 结果:
            print("没找到「可领取」礼盒")
        else:
            for r in 结果:
                print("  " + r)
    finally:
        g.close()
        print("完成 %d 个，%.1fs" % (len(结果), time.time() - t0))
    return 0


if __name__ == "__main__":
    主(int(sys.argv[1]) if len(sys.argv) > 1 else 最多默认)
