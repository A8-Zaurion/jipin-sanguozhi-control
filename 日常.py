# -*- coding: utf-8 -*-
"""
日常.py —— 一条命令把「每天能免费拿的」全部扫一遍

2026-10-27 22:55 重写：彻底不用截图。
上一版（15:50）靠"截图 + 灰度 + 金条检测"，慢且会看错；
这一版只用今晚打通的三样东西，全部来自游戏内存：

    一键.扫屏(g)   42ms 列出屏幕上所有真实控件（文字/图标/自绘按钮）
    一键.做/做完   一条命令一个动作（内含 hitTest 校准落点）
    安全.危险(g)   充值/支付页拒绝一切点击并自动退出

流程
  1. 回主城
  2. 打开任务 → 6 条任务线逐个进去，把「领取」点光
  3. 主城里收资源气泡（paopao01/02/03）
  4. 输出每步耗时与收获

用法
  python 日常.py
"""
import time

import 连接
import 一键
import 页面
import 安全
import 图标

标签 = [("政务", 34, 142), ("日常任务", 103, 142), ("英雄培养", 172, 142),
        ("封地建设", 241, 142), ("沙场点兵", 310, 142), ("加官进爵", 379, 142)]


def 回主城(g, 最多=6):
    """以「任务图标存在」为准 —— 页面.认 会把英雄搜索页也判成主城，靠它不可靠。"""
    import 找字
    for _ in range(最多):
        if 找字.找(g, "任务", 上限=1):
            return True
        一键.做(g, "返回", 校验=False)
    return bool(找字.找(g, "任务", 上限=1))


def 清弹窗(g):
    for pt in [(212, 300), (212, 250), (212, 700)]:
        g.tap(pt[0], pt[1], hold_ms=60, 后等=0)
        time.sleep(0.25)


def 主():
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    总 = 0
    try:
        一键.装(g)
        t0 = time.time()
        print("起点：%s" % 页面.认(g)[0], flush=True)

        回主城(g)
        print("回主城：%s (%.1fs)" % (页面.认(g)[0], time.time() - t0), flush=True)

        # 打开任务面板：先按名字点，失败就用实测过的兜底坐标
        if not 一键.做(g, "任务", 校验=False):
            g.tap(59, 665, hold_ms=140, 后等=0)
        time.sleep(1.4)
        if 页面.认(g)[0] == "主城或地图":
            g.tap(59, 665, hold_ms=140, 后等=0)
            time.sleep(1.4)
        print("任务面板：%s" % 页面.认(g)[0], flush=True)

        for 名, tx, ty in 标签:
            if 安全.危险(g):
                print("  ⛔ 危险页，退出", flush=True)
                安全.退出(g)
                break
            g.tap(tx, ty, hold_ms=100, 后等=0)
            time.sleep(1.2)
            n = 一键.做完(g, "领取", 最多=5)
            总 += n
            print("  %-5s 领 %d 个  (%.1fs)" % (名, n, time.time() - t0), flush=True)

        回主城(g)
        收 = 0
        for sk, cx, cy in 图标.查(g, "资源气泡"):
            g.tap(cx, cy, hold_ms=110, 后等=0)
            time.sleep(1.0)
            清弹窗(g)
            收 += 1
        print("收资源气泡 %d 处" % 收, flush=True)

        print("\n合计：领奖 %d 个、资源 %d 处，总耗时 %.1fs（0 次截图）"
              % (总, 收, time.time() - t0))
    finally:
        g.close()


if __name__ == "__main__":
    主()
