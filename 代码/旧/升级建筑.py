# -*- coding: utf-8 -*-
"""
升级建筑.py —— 建筑升级的连续循环（左总 16:35 问"为什么不能连续操作"的答案）

为什么写成脚本而不是我一步步点：
  我每一步都是「截图 → 模型判断 → 调接口 → 回话」一个来回，天然断续（一轮就交还控制权）。
  把循环搬进 Python：截图/判定/点击全在一秒内自己跑完，我只在下命令和看结论时出现。
  这就是 零看/套路 存在的意义 —— 判定用代码，不用模型。

已实测的界面事实（2026-10-27 16:30）
  官邸操作条：点官邸建筑 → 出现 升级/爵位/幕府/史册
  点「升级」→ 升级官邸面板：等级 5→6，前置条件「任意冶炼厂5级」「任意锯木厂5级」+ 蓝色「前往」
  点「前往」→ 直接切到该建筑的升级面板：等级 N→N+1，绿「直接升级」+ 金「N秒」加速
  升级后可能弹「完成/加速」框 → 需要点金色按钮关掉

用法
  python 升级建筑.py 锯木厂 5      # 把锯木厂一路升到 5 级
  python 升级建筑.py 冶炼厂 5
  python 升级建筑.py 官邸 6
"""
import sys
import time

import numpy as np
from PIL import Image

from 连接 import Game
import 刷怪
import 领奖
import 领礼包


def 绿钮(a):
    """绿色「直接升级」——比领奖的绿按钮窄一点，单独放宽阈值"""
    R = a[:, :, 0].astype(np.int16)
    G = a[:, :, 1].astype(np.int16)
    B = a[:, :, 2].astype(np.int16)
    绿 = (G > 105) & ((G - R) > 25) & ((G - B) > 30)
    出 = []
    for x0, y0, x1, y1, n in 领奖.连通块(绿, 最小点=200):
        bw, bh = x1 - x0, y1 - y0
        if bw < 120 or bh < 40 or bw > 320:
            continue
        出.append(((x0 + x1) // 4, (y0 + y1) // 4, int(n)))
    出.sort(key=lambda c: -c[2])
    return 出


def 点金关弹窗(g, 试=3):
    """升级后弹的完成框：点最大的金色按钮关掉"""
    for _ in range(试):
        a = 刷怪.取图(g)
        if 刷怪.弹窗度(a) < 2.1:
            return True
        bars = [b for b in 领礼包._金宽条(a, 最小宽=110, 最小高=36)]
        if not bars:
            g.tap(200, 300, hold_ms=110, 后等=1.0)
            continue
        x, y, _ = bars[0]
        g.tap(x, y, hold_ms=140, 后等=1.4)
    return 刷怪.弹窗度(刷怪.取图(g)) < 2.1


def 升到(g, 目标=5, 最多=12, 等=1.9):
    """当前建筑面板里，反复点绿色「直接升级」直到没有绿钮（或到次数上限）"""
    次 = 0
    for i in range(最多):
        a = 刷怪.取图(g)
        if 刷怪.弹窗度(a) > 2.1:          # 完成/加速弹窗，先关
            点金关弹窗(g)
            continue
        钮 = 绿钮(a)
        if not 钮:
            # 没有绿钮 → 面板上通常是「元宝立即(蓝) + 等待N分(金)」两个按钮。
            # 左总 16:55 明确：**金色时间按钮直接点，不花元宝**。
            bars = [b for b in 领礼包._金宽条(a, 最小宽=110, 最小高=34) if b[1] > 420]
            if bars:
                x, y, _ = bars[0]
                g.tap(x, y, hold_ms=150, 后等=1.8)
                b2 = 刷怪.取图(g)
                # 左总 16:56：「XX 未处于空闲状态」这种提示 = 这个建筑占着，直接跳过，别反复点
                if 刷怪.弹窗度(b2) > 2.0 and 绿钮(b2) == []:
                    print("    ⚠ 提示「未处于空闲状态」→ 跳过这个建筑，不再点", flush=True)
                    return -1
                print("    点了时间按钮(%d,%d)，已排队升级" % (x, y), flush=True)
                return 次 + 1
            break
        x, y, _ = 钮[0]
        g.tap(x, y, hold_ms=150, 后等=等)
        次 += 1
        print("    第%d次直接升级 (%d,%d)" % (次, x, y), flush=True)
    点金关弹窗(g)
    return 次


def 主(建筑="锯木厂", 目标=5):
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    t0 = time.time()
    try:
        if not 刷怪.回世界(g):
            print("回不到世界地图")
            return 1
        # 进封地 → 官邸 → 升级面板
        到封地(g)
        # 官邸本体：优先用游戏自己的引导框定位，找不到再退回实测坐标
        import 找按钮
        a0 = 刷怪.取图(g)
        框 = 找按钮.找引导框(a0)
        点 = 框 or (179, 272)
        print("  官邸定位：%s" % ("引导框 %s" % (框,) if 框 else "兜底坐标 %s" % (点,)), flush=True)
        g.tap(点[0], 点[1], hold_ms=160, 后等=2.2)
        g.tap(141, 330, hold_ms=160, 后等=2.2)         # 操作条「升级」
        a = 刷怪.取图(g)
        if 刷怪.弹窗度(a) < 1.6:
            print("官邸升级面板没打开（弹窗度 %.2f）" % 刷怪.弹窗度(a))
            return 1
        # 蓝色「前往」：第1个=冶炼厂，第2个=锯木厂
        蓝 = _蓝钮(a)
        if not 蓝:
            print("没找到前置条件的「前往」按钮")
            return 1
        idx = 0 if "冶炼" in 建筑 else 1
        if idx >= len(蓝):
            print("没有第%d个前往按钮" % (idx + 1))
            return 1
        x, y, _, _ = 蓝[idx]
        g.tap(x, y, hold_ms=160, 后等=2.6)
        print("已进入「%s」升级面板：开始连点" % 建筑, flush=True)
        次 = 升到(g, 目标)
        if 次 < 0:
            print("跳过：%s 当前不空闲（或不可升级），用时 %.1fs" % (建筑, time.time() - t0))
        else:
            print("完成：%s 处理 %d 次，用时 %.1fs" % (建筑, 次, time.time() - t0))
    finally:
        g.close()
    return 0


def 到封地(g, 最多=4):
    """确保人在封地。判据：封地亮度 > 95（世界地图 ~88-91），且没有底部聊天条。"""
    for i in range(最多):
        a = 刷怪.取图(g)
        亮 = float(a.mean())
        if 亮 > 95 and not 刷怪.找聊天条(a):
            print("  已在封地（亮 %.1f）" % 亮, flush=True)
            return True
        g.tap(41, 703, hold_ms=120, 后等=2.0)
    return False


def _蓝钮(a):
    出 = []
    R = a[:, :, 0].astype(np.int16)
    G = a[:, :, 1].astype(np.int16)
    B = a[:, :, 2].astype(np.int16)
    蓝 = (B > 120) & ((B - R) > 45) & (G > 60)
    for x0, y0, x1, y1, n in 领奖.连通块(蓝, 最小点=40):
        bw, bh = x1 - x0, y1 - y0
        if bw < 80 or bh < 30 or bw > 260:
            continue
        出.append(((x0 + x1) // 4, (y0 + y1) // 4, bw, bh))
    出.sort(key=lambda c: c[1])
    return 出


if __name__ == "__main__":
    建筑 = sys.argv[1] if len(sys.argv) > 1 else "锯木厂"
    目标 = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    sys.exit(主(建筑, 目标))
