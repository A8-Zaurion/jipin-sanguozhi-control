# -*- coding: utf-8 -*-
"""等.py —— 用"轮询"代替"死等"，页面一变就立刻继续

为什么（左总 2026-10-28 22:45「太慢了」）：

    原来每步都写死 `time.sleep(1.5)`，不管游戏有没有准备好都在干等。
    实测：开建筑面板通常 300~500ms 就好了，停 1.5 秒等于白等 1 秒。
    一栋建筑升一次要等 4 次（开面板/图标/确认/验证），白等 4 秒 ×N 栋。

    轮询版：每 40ms 查一次，出现了立刻走。查一次只要 4ms（认屏.字面）。
    最坏情况和死等一样，最好情况快 3 倍。

用法：
    import 等
    等.出现(g, "升级辎重站", 最多=2.0)   # 等某段文字出现
    等.消失(g, "立刻升级", 最多=2.0)     # 等某段文字消失
    等.页变(g, "封地主城", 最多=2.0)     # 等页面名变化
    等.稳定(g, 次数=2, 最多=1.5)         # 等界面稳定（连续两次文字一样）
"""

import time


def _字(g):
    try:
        import 认屏
        return 认屏.字面(g)
    except Exception:
        return []


def 出现(g, 关键词, 最多=2.0, 间隔=0.04):
    """轮询等某段文字出现。出现立刻返回 (True, 用时)。"""
    t0 = time.time()
    while time.time() - t0 < 最多:
        for w in _字(g):
            if 关键词 in w:
                return (True, round((time.time() - t0) * 1000))
        time.sleep(间隔)
    return (False, round((time.time() - t0) * 1000))


def 消失(g, 关键词, 最多=2.0, 间隔=0.04):
    """轮询等某段文字消失。消失立刻返回 (True, 用时)。"""
    t0 = time.time()
    while time.time() - t0 < 最多:
        命中 = any(关键词 in w for w in _字(g))
        if not 命中:
            return (True, round((time.time() - t0) * 1000))
        time.sleep(间隔)
    return (False, round((time.time() - t0) * 1000))


def 页变(g, 前页, 最多=2.0, 间隔=0.04):
    """轮询等页面名变化。变了立刻返回 (True, 新页面, 用时)。"""
    import 认屏
    t0 = time.time()
    while time.time() - t0 < 最多:
        今 = 认屏.认(g)
        if 今 != 前页:
            return (True, 今, round((time.time() - t0) * 1000))
        time.sleep(间隔)
    return (False, 前页, round((time.time() - t0) * 1000))


def 稳定(g, 次数=2, 最多=1.5, 间隔=0.06):
    """等界面稳定：连续 次数 次读到的文字完全一样，说明动画走完了。"""
    t0 = time.time()
    上次 = None
    连 = 0
    while time.time() - t0 < 最多:
        今 = tuple(sorted(set(_字(g))))
        if 今 and 今 == 上次:
            连 += 1
            if 连 >= 次数 - 1:
                return (True, round((time.time() - t0) * 1000))
        else:
            连 = 0
        上次 = 今
        time.sleep(间隔)
    return (False, round((time.time() - t0) * 1000))


def 主():
    """自测：量一下轮询 vs 死等 差多少"""
    import 服
    import 认屏
    g = 服.接()
    print("页面：%s" % 认屏.认(g))

    t = time.time()
    ok, ms = 出现(g, "封地", 最多=1.0)
    print("轮询等「封地」：%s  %dms" % (ok, ms))

    t = time.time()
    time.sleep(1.0)
    print("死等：1000ms")
    print("→ 轮询省了约 %d ms" % (1000 - ms))
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
