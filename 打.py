# -*- coding: utf-8 -*-
"""
打.py —— 纯文字驱动的战斗循环（左总 19:12：整条实操，别单点）

不用截图、不看画面，每步只有两个动作：
  快照(5ms，读 UI 树的文字+坐标) → 点一下 → 再快照确认

一场：挑战 → 战斗 → 下一战×N → 返回
"""
import sys
import time

import 连接
import 操作


def 进场(g):
    """确保在对手列表：没有「挑战」就先点征战"""
    if "挑战" in 操作.快照(g):
        return 0
    ms, ok = 操作.点(g, "征战")
    return ms if ok else -1


def 打一场(g, 最多波=8):
    录 = []
    ms = 进场(g)
    if ms < 0:
        return "进不了对手列表", 录
    录.append("进场%0.fms" % ms)
    ms, ok = 操作.点(g, "挑战")
    if not ok:
        return "点不到「挑战」", 录
    录.append("挑战%0.fms" % ms)
    ms, ok = 操作.点(g, "战斗")
    if not ok:
        return "点不到「战斗」", 录
    录.append("战斗%0.fms" % ms)
    波 = 0
    for _ in range(最多波):
        m = 操作.快照(g)
        if "下一战" not in m:
            break
        x, y = m["下一战"]
        g.tap(x, y, hold_ms=40, 后等=0)
        波 += 1
        time.sleep(3.4)
    录.append("波次%d" % 波)
    time.sleep(1.0)
    m = 操作.快照(g)
    赢 = ("恭喜" in " ".join(m)) or ("胜利" in " ".join(m))
    if "返回" in m:
        操作.点(g, "返回")
        time.sleep(0.8)
    录.append("胜" if 赢 else "结果未知")
    return ("赢了" if 赢 else "打完"), 录


def 主(场=1):
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        import 找字
        找字.自标定(g)
        for i in range(场):
            t0 = time.time()
            r, 录 = 打一场(g)
            print("第%d场 %s | %s | 总%.1fs" % (i + 1, r, " ".join(录), time.time() - t0), flush=True)
    finally:
        g.close()


if __name__ == "__main__":
    主(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
