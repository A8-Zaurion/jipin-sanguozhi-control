# -*- coding: utf-8 -*-
"""
群雄.py —— 群雄逐鹿连打（左总 18:56：慢慢做，跑通闭环）

一场的链路（全部用"截图 → 立即点"，不用跨截图的旧坐标）：
  对手列表「挑战」(金色宽条) → 对战确认「战斗」(金色宽条) → 战斗页「下一战」×7 → 回列表

窗口尺寸每次都变（776/822/824…），所以坐标只在**同一张截图内**使用，绝不跨图复用。
"""
import io
import sys
import time

import numpy as np
from PIL import Image

import 连接
import 领礼包
import 找字


def 图(g):
    return Image.open(io.BytesIO(g.截图(fmt="png"))).convert("RGB")


def 金条(im, 最小宽=120, 最小高=40, y下限=0.20, y上限=0.82):
    """按比例取 y 范围（今天页面高度变过 697→742，写死像素必然失效）"""
    a = np.asarray(im)
    h = a.shape[0] / 2.0                      # 物理→CSS
    lo, hi = y下限 * h, y上限 * h
    出 = [(x, y, n) for x, y, n in 领礼包._金宽条(a, 最小宽=最小宽, 最小高=最小高)
          if lo <= y <= hi]
    出.sort(key=lambda c: c[1])
    return 出


def 确保在列表(g, 试=4):
    """每场开始前先确认自己在对手列表。不在就先点返回/关弹窗，别硬打。"""
    for i in range(试):
        if 金条(图(g), y下限=180, y上限=560):
            return True
        # 依次试：左上返回 → 弹窗右上关闭区 → 点空白
        for pt in [(34, 70), (34, 58), (200, 300)]:
            g.tap(pt[0], pt[1], hold_ms=90, 后等=0)
            time.sleep(1.0)
            if 金条(图(g), y下限=180, y上限=560):
                return True
    return False


def 打一场(g, 波数=7):
    if not 确保在列表(g):
        return "不在对手列表（返回/关闭都试过）"
    挑 = 金条(图(g), y下限=180, y上限=560)
    if not 挑:
        return "列表上没找到「挑战」"
    x, y, _ = 挑[0]
    g.tap(x, y, hold_ms=110, 后等=0)
    # 确认页有时加载慢，轮询等它出现（最多 4 秒），不要一次没看到就放弃
    战 = []
    起 = time.time()
    while time.time() - 起 < 4.0:
        time.sleep(0.5)
        战 = 金条(图(g), 最小宽=140, y下限=350, y上限=700)
        if 战:
            break
    if not 战:
        return "确认页没找到「战斗」"
    bx, by, _ = 战[-1]                      # 确认页里最靠下的金条是「战斗」
    g.tap(bx, by, hold_ms=120, 后等=0)
    time.sleep(2.6)
    for _ in range(波数):
        g.连点([(374, 684, 4000)], hold_ms=26, 间隔_ms=45)
    time.sleep(1.8)
    # 战后会停在「排名」页，必须点左上返回才回到对手列表（实测返回在 (34,70)）
    for pt in [(34, 70), (34, 58)]:
        g.tap(pt[0], pt[1], hold_ms=100, 后等=0)
        time.sleep(1.3)
        if 金条(图(g), y下限=180, y上限=560):
            return "打完（挑战 %d,%d → 战斗 %d,%d）" % (x, y, bx, by)
    return "打完但没回到列表"


def 读次数(g):
    h = 找字.找(g, "剩余挑战次数", 上限=6)
    if not h:
        return None
    a = np.asarray(图(g))
    # 次数是位图数字，读不到就返回 None（不瞎猜）
    return "有次数面板"


def 主(场=4):
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        for i in range(场):
            t0 = time.time()
            r = 打一场(g)
            print("第%d场：%s（%.0fs）" % (i + 1, r, time.time() - t0), flush=True)
            if "没找到" in r:
                break
            time.sleep(1.2)
    finally:
        g.close()


if __name__ == "__main__":
    主(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
