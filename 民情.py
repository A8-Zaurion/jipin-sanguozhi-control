# -*- coding: utf-8 -*-
"""
民情.py —— 民情任务标准流程（死坐标，认字即点，不思考）

路径（左总手工验证）：
  民情图标(感叹号) → 「前往」/「调兵前往」 → 前往平原面板 → 选部队 → 出发

坐标基于 402×732 CSS 视口（804×1464 窗口）。
"""
import time

from 连接 import Game

# (名称, x, y, 等待秒)
步骤 = [
    ("民情图标", 160, 271, 0.8),
    ("前往",     298, 476, 0.9),   # 民情面板主按钮
    ("调兵前往", 202, 588, 0.9),   # 若上一步没走到，靠这个兜底
    ("选部队",   163, 111, 0.35),  # 第一支部队卡（马超）
    ("出发",     200, 682, 0.4),
]


def 主(只测前两步=False):
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    t0 = time.time()
    日志 = []
    for 名, x, y, 等 in 步骤:
        t = time.time()
        g.tap(x, y, hold_ms=40, 后等=等)
        日志.append((名, (time.time() - t) * 1000))
        if 只测前两步 and 名 == "调兵前往":
            break
    open("截图/民情_结果.jpg", "wb").write(g.截图(fmt="jpeg", quality=85))
    g.close()
    for 名, ms in 日志:
        print("  %-8s %5.0f ms" % (名, ms))
    print("总计 %.0f ms" % ((time.time() - t0) * 1000))


if __name__ == "__main__":
    主()
