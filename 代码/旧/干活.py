# -*- coding: utf-8 -*-
"""
干活.py —— 目标驱动执行器（治"反复点同一点"的傻）

纪律：
1. 先声明目标（例：完成民情 0/1），按固定步骤推进
2. **每一步必须让画面发生变化**，没变化 = 这一步失败 → 重试 1 次 → 仍失败就**整轮停止**并报原因
3. 同一坐标全程最多点 2 次（防止原地狂点）
4. 全程计时，失败可回放（每步存图）

用法:
    python 干活.py 民情
"""
import io
import os
import sys
import time

import numpy as np
from PIL import Image

from 连接 import Game

变化阈值 = 1.5          # 画面变化百分比，低于它 = 这步没生效
单步重试 = 1
单坐标上限 = 2


def 图(g):
    raw = g.截图(fmt="jpeg", quality=45, scale=0.5)
    return Image.open(io.BytesIO(raw)).convert("RGB")


def 差(a, b):
    x = np.asarray(a.convert("L").resize((100, 182)), dtype=np.int16)
    y = np.asarray(b.convert("L").resize((100, 182)), dtype=np.int16)
    return float((np.abs(x - y) > 12).mean() * 100)


class 执行器:
    def __init__(self, g, 目标):
        self.g = g
        self.目标 = 目标
        self.计数 = {}
        self.日志 = []
        os.makedirs("截图/干活", exist_ok=True)

    def 步(self, 名, x, y, 等=0.35):
        """执行一步，返回是否成功（画面有变化）"""
        if self.计数.get((x, y), 0) >= 单坐标上限:
            self.日志.append((名, "拒绝：该坐标已点%d次" % 单坐标上限, 0))
            return False
        for 试 in range(1 + 单步重试):
            前 = 图(self.g)
            self.g.tap(x, y, hold_ms=40, 后等=等)
            后 = 图(self.g)
            d = 差(前, 后)
            self.计数[(x, y)] = self.计数.get((x, y), 0) + 1
            if d >= 变化阈值:
                self.日志.append((名, "OK 变化%.1f%%" % d, 试 + 1))
                后.save("截图/干活/%s_%s.png" % (self.目标, 名))
                return True
            self.日志.append((名, "无效 变化%.1f%%" % d, 试 + 1))
            time.sleep(0.15)
        return False

    def 报告(self):
        print("\n== %s 执行报告 ==" % self.目标)
        for 名, 结果, 次数 in self.日志:
            print("  %-14s %-22s 尝试%d" % (名, 结果, 次数))
        失败 = [l for l in self.日志 if not l[1].startswith("OK")]
        print("  结论：%s" % ("全部步骤生效 ✅" if not 失败 else "在「%s」中断 ❌" % 失败[0][0]))


def 民情():
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    执 = 执行器(g, "民情")
    t0 = time.time()
    # 固定步骤（坐标来自实测）
    步骤 = [
        ("点民情图标", 209, 302, 1.0),
        ("推进对话",   360, 566, 0.9),
        ("欣然接受",   201, 472, 1.0),
        ("前往",       298, 472, 1.2),
        ("选部队",     163, 111, 0.4),
        ("出发",       200, 682, 1.2),
    ]
    for 名, x, y, 等 in 步骤:
        if not 执.步(名, x, y, 等):
            break          # 关键：一步不生效就停，不硬点
    图(g).save("截图/干活/民情_结束.png")
    g.close()
    执.报告()
    print("  总耗时 %.1fs" % (time.time() - t0))


if __name__ == "__main__":
    目标 = sys.argv[1] if len(sys.argv) > 1 else "民情"
    if 目标 == "民情":
        民情()
    else:
        print("未知目标:", 目标)
