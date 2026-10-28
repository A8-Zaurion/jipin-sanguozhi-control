# -*- coding: utf-8 -*-
"""
连打.py —— 状态机驱动的群雄逐鹿连打（2026-10-27 19:40）

三条铁律（今天用血换的）：
  1. 坐标只来自"当前这次快照"，绝不跨图复用
  2. 中心点用包围盒两角点算（Laya 文字节点有 pivot，再加 w/2 会偏 12px）
  3. 只点当前屏白名单里的按钮；每步之后用 界面() 重新定位

链路：征战 → 武馆 → 群雄逐鹿(y+45 点卡片主体) → 挑战 → 战斗 → 下一战×N → 返回
"""
import sys
import time

import 连接
import 操作
import 群雄


弹窗特征 = ("主公信息", "官邸", "爵位", "史册", "产业")


def 有弹窗(g):
    m = 操作.快照(g)
    return sum(1 for k in 弹窗特征 if k in m) >= 2


def 关弹窗(g):
    """弹窗会整个盖住列表（实测「主公信息」盖住时一个金按钮都找不到，不是检测问题）。"""
    关 = [(25, 141), (30, 145), (25, 130), (20, 150)]
    for pt in 关:
        g.tap(pt[0], pt[1], hold_ms=90, 后等=0)
        import time as _t
        _t.sleep(0.7)
        if not 有弹窗(g) or 群雄.金条(群雄.图(g)):
            return True
    return not 有弹窗(g)


def 到列表(g, 最多=8):
    for _ in range(最多):
        if 有弹窗(g):
            关弹窗(g)
        cur = 操作.界面(g)
        if cur == "群雄列表" and 群雄.金条(群雄.图(g)):
            return True
        if cur == "主界面":
            操作.点(g, "征战", 校验=False)
        elif cur == "征战页":
            操作.点(g, "武馆", 校验=False)
            操作.点(g, "群雄逐鹿", 校验=False, y偏移=45)
        else:
            操作.点(g, "返回", 校验=False)
        time.sleep(1.2)
    return 操作.界面(g) == "群雄列表"


def 一场(g, 最多波=8):
    if not 到列表(g):
        return "到不了列表"
    # ⚠ 实测：群雄逐鹿点「挑战」是**直接开战**，没有对战确认页、没有「战斗」按钮。
    # 所以不要再找「战斗」，点完挑战直接跟「下一战」。
    # 挑战/战斗 用"同一张截图里的金色宽条"定位（文字节点坐标在这两处不准）
    挑 = 群雄.金条(群雄.图(g), y下限=0.22, y上限=0.80)
    if not 挑:
        return "点不到挑战"
    g.tap(挑[0][0], 挑[0][1], hold_ms=110, 后等=0)
    time.sleep(1.5)
    战 = []
    起 = time.time()
    while time.time() - 起 < 5.0:          # 确认页加载慢，轮询等它出现
        time.sleep(0.5)
        战 = 群雄.金条(群雄.图(g), 最小宽=140, y下限=0.40, y上限=0.98)
        if 战:
            break
    if not 战:
        return "点不到战斗"
    g.tap(战[-1][0], 战[-1][1], hold_ms=120, 后等=0)
    time.sleep(2.6)
    波 = 0
    for _ in range(最多波):
        m = 操作.快照(g)
        if "下一战" not in m:
            break
        x, y = m["下一战"]
        g.tap(x, y, hold_ms=40, 后等=0)
        波 += 1
        time.sleep(3.4)
    time.sleep(1.2)
    s = " ".join(操作.快照(g))
    赢 = ("恭喜" in s) or ("胜利" in s)
    操作.点(g, "返回", 校验=False)
    time.sleep(1.0)
    return ("赢(%d波)" % 波) if 赢 else ("打完(%d波)" % 波)


def 主(场=4):
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        import 找字
        找字.自标定(g)
        for i in range(场):
            t0 = time.time()
            r = 一场(g)
            print("第%d场 %s  总%.0fs" % (i + 1, r, time.time() - t0), flush=True)
            if "到不了" in r or "点不到" in r:
                break
    finally:
        g.close()


if __name__ == "__main__":
    主(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
