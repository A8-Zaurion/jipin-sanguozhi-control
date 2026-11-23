# -*- coding: utf-8 -*-
"""点了没反应就自动截屏 —— 替代「盲试点坐标」。

★ 来源：左总 2026-11-11 10:1x 批评「点不动就看一下屏幕呗」。
   我这两天一遇到点不动就换下一个坐标试，试了十几轮，
   而真相往往是一层弹窗盖着（国战表彰 / 政务完成 / 英雄管理）。
   现在把「看屏幕」变成机制，不是靠人记：

用法：
    import 稳点
    ok, 说 = 稳点.点(g, 320, 640)              # 点完自动校验，没变化就截图报警
    ok, 说 = 稳点.点字(g, "前往")                # 按文字点 + 同样校验
    ok, 说 = 稳点.点并等(g, 320, 640, 期望="挑战")  # 要求点完出现某个词才算成功

判据（不要改松，改松就退回到盲试）：
    认屏换了 或 字面集合变了 或 期望词出现 → 成功
    三者都没有 → 失败：截图存 截图/点不动_<时间>.png，打印「点不动，已截图」，
               并把「有弹窗」写进日志，提示先 弹窗.清 / 检查遮挡。
"""

import os
import time

_根 = os.path.dirname(os.path.abspath(__file__))
_截图目录 = os.path.join(_根, "截图")


def _字面集(g):
    import 认屏
    try:
        return {w.strip() for w in 认屏.字面(g) if w.strip()}
    except Exception:
        return set()


def _认(g):
    import 认屏
    try:
        return 认屏.认(g)
    except Exception:
        return "?"


def 存图(g, 标签="点不动"):
    """截一张图存盘，返回路径。失败返回 None（不抛，别把业务打断）。"""
    try:
        import base64
        os.makedirs(_截图目录, exist_ok=True)
        名 = "%s_%s.png" % (标签, time.strftime("%m%d_%H%M%S"))
        路 = os.path.join(_截图目录, 名)
        raw = g.截图(fmt="png", quality=88)
        open(路, "wb").write(raw if isinstance(raw, bytes) else base64.b64decode(raw))
        return 路
    except Exception:
        return None


def 点(g, x, y, 后等=1.2, 期望=None, 打印=True):
    """鼠标点（含 mousemove，沙盘/地图必须这样点才生效），点完立刻校验。"""
    import 调
    前认, 前字 = _认(g), _字面集(g)
    调.鼠标点(g, x, y, 后等=后等)
    time.sleep(0.12)
    后认, 后字 = _认(g), _字面集(g)
    变了 = (后认 != 前认) or (后字 != 前字)
    有期望 = (期望 is None) or any(期望 in w for w in 后字)

    if 变了 and 有期望:
        if 打印:
            print("   ✓ 点(%d,%d) 生效（%s → %s）" % (x, y, 前认, 后认), flush=True)
        return (True, "生效：%s → %s" % (前认, 后认))

    # 没变化 —— 先看屏幕，别再换坐标试
    路 = 存图(g, "点不动")
    if 打印:
        print("   🔴 点(%d,%d) 没反应 → 已截图：%s" % (x, y, 路 or "截图失败"), flush=True)
        print("      别换坐标试！先看这张图有没有弹窗/遮罩盖住。", flush=True)
    return (False, "没反应（弹窗遮挡？截图 %s）" % (路 or "-"))


def 点字(g, 文字, 后等=1.2, 期望=None, 打印=True):
    """按文字点 + 同样校验。文字必须是唯一可见的那一个，多个同名会拒绝（避免点错列）。"""
    import 调
    前认, 前字 = _认(g), _字面集(g)
    r = 调.点字(g, 文字, 后等=后等)
    ok0 = bool(r[0]) if isinstance(r, tuple) else bool(r)
    if not ok0:
        if 打印:
            print("   ⚠ 找不到唯一「%s」：%s" % (文字, r), flush=True)
        return (False, "找不到唯一「%s」" % 文字)
    time.sleep(0.12)
    后认, 后字 = _认(g), _字面集(g)
    变了 = (后认 != 前认) or (后字 != 前字)
    有期望 = (期望 is None) or any(期望 in w for w in 后字)
    if 变了 and 有期望:
        if 打印:
            print("   ✓ 点「%s」生效（%s → %s）" % (文字, 前认, 后认), flush=True)
        return (True, "生效：%s → %s" % (前认, 后认))
    路 = 存图(g, "点不动")
    if 打印:
        print("   🔴 点「%s」没反应 → 已截图：%s" % (文字, 路 or "截图失败"), flush=True)
    return (False, "没反应（截图 %s）" % (路 or "-"))


def 点并等(g, x, y, 期望, 后等=2.2, 打印=True):
    """点完必须出现「期望」词才算成功，否则截图报警。"""
    return 点(g, x, y, 后等=后等, 期望=期望, 打印=打印)
