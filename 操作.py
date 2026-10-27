# -*- coding: utf-8 -*-
"""
操作.py —— 通用游戏操作器（左总 19:12：别做单点脚本，把整体跑起来）

三个原语，全部不截图、不看画面：
  快照(g)      读 UI 树 → {文字: 点击坐标}，5ms
  点(g, 文字)  从快照取坐标 → 模拟触摸 → 立刻重读校验
  有(g, 文字)  判断界面里有没有某个字（用来认界面、看进度）

所有坐标都在**同一次快照里**取，绝不跨图复用（跨图是今天点空的唯一原因）。

用法
  python 操作.py 看                  # 打印当前所有可点文字 + 坐标
  python 操作.py 点 征战              # 点一次
  python 操作.py 链 "任务,前往"       # 连续点一串
"""
import sys
import time

import 连接
import 找字


def 快照(g):
    """{文字: (x, y)} —— 只收可见且在视口内的"""
    出 = {}
    for t in 找字.找(g, "", 上限=3000):
        s = t["text"].strip()
        if not s or not 找字.在视口(g, t):
            continue
        x, y = 找字.转(t["x"] + t["w"] // 2, t["y"] + t["h"] // 2)
        出.setdefault(s, (x, y))
    return 出


def 有(g, 文字):
    return 文字 in 快照(g)


def 点(g, 文字, 校验=True, 等秒=0.05):
    """点一次。返回 (耗时ms, 是否确认生效)"""
    t0 = time.time()
    m = 快照(g)
    if 文字 not in m:
        return (0, False)
    x, y = m[文字]
    g.tap(x, y, hold_ms=70, 后等=0)
    if not 校验:
        return ((time.time() - t0) * 1000, True)
    # 校验：界面文字集合变了就算生效（最多等 1.2s）
    旧 = frozenset(m)
    while time.time() - t0 < 1.2:
        time.sleep(等秒)
        if frozenset(快照(g)) != 旧:
            return ((time.time() - t0) * 1000, True)
    return ((time.time() - t0) * 1000, False)


def 链(g, 文字列):
    录 = []
    for kw in 文字列:
        ms, ok = 点(g, kw)
        录.append("%s %s %.0fms" % (kw, "✓" if ok else "✗", ms))
        if not ok:
            break
    return " | ".join(录)


def 主():
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        找字.自标定(g)
        cmd = sys.argv[1] if len(sys.argv) > 1 else "看"
        if cmd == "看":
            m = 快照(g)
            print("可点文字 %d 条（5ms 读的，没截图）" % len(m))
            for k, v in list(m.items())[:40]:
                print("  %-14s %s" % (k[:14], v))
        elif cmd == "点" and len(sys.argv) > 2:
            print(点(g, sys.argv[2]))
        elif cmd == "链" and len(sys.argv) > 2:
            print(链(g, [x for x in sys.argv[2].split(",") if x]))
    finally:
        g.close()


if __name__ == "__main__":
    主()
