# -*- coding: utf-8 -*-
"""世界地图拖动 —— 把屏幕外的城池/敌人拖到可点区域。

★ 来源：2026-11-11 10:3x
   左总说「官渡民情」「邯郸稽查私盐」「五丈原军械」三个政务/章节任务都要去特定城池，
   但 `看页` 导出显示：
       官渡  y=1081（屏幕高 1096，被底栏压住）
       邯郸  y=  73（被顶栏压住）
   这类「要素在屏幕边缘被 UI 盖住」的情况，正确做法是**拖地图**，
   不是去点屏幕外坐标，也不是换一堆坐标试。

用法：
    import 地图
    地图.拖到(g, "官渡")          # 自动判断方向并拖到屏幕中间
    地图.看到(g, "官渡东")        # 只判断这个地名在不在可点区，不拖
"""

import time

_中区上, _中区下 = 260, 820      # 可点安全区（避开顶栏 ~250 和底栏 ~900）


def _节点(g):
    """拿当前页所有节点（含屏幕外），返回 [(文, x, y, w, h)]。

    复用 看页.JS —— 不另写一套扫描，避免两处判据不一致。
    """
    import json as _json
    import 看页
    try:
        d = _json.loads(g.eval(看页.JS))
    except Exception:
        return []
    out = []
    for o in (d.get("节点") or []):
        if o.get("x") is None:
            continue
        out.append((o.get("text") or "", o["x"], o["y"], o.get("w") or 0, o.get("h") or 0))
    return out


def 找(g, 名):
    """返回该地名的图标节点中心 (x, y, w)，找不到 None。

    ★ 判据放宽过：一开始要求 w/h 在 60~90（城池图标的典型尺寸），
      结果拖动后地图重绘、图标尺寸变了就「找不到」，白白多试两轮。
      现在只要求「文字以该名开头 且 尺寸像个图标(30~140)」，
      同名的取最大那个（大的是主图标，小的是标签）。
    """
    best = None
    for t, x, y, w, h in _节点(g):
        if t.startswith(名) and 30 <= w <= 140 and 20 <= h <= 140:
            if best is None or w > best[2]:
                best = (x + w // 2, y + h // 2, w)
    return best


def 拖(g, dx, dy, 步=8):
    """按舞台坐标拖动地图（dx/dy 为手指移动量，负值 = 内容上移/左移）。"""
    import 坐标
    x0, y0 = 320, 520
    cx, cy = 坐标.转(x0, y0)
    g._call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": cx, "y": cy, "button": "none"})
    time.sleep(0.1)
    g._call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": cx, "y": cy, "button": "left", "clickCount": 1})
    time.sleep(0.12)
    for i in range(1, 步 + 1):
        ex, ey = 坐标.转(x0 + dx * i / 步, y0 + dy * i / 步)
        g._call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": ex, "y": ey, "button": "left"})
        time.sleep(0.05)
    ex, ey = 坐标.转(x0 + dx, y0 + dy)
    g._call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": ex, "y": ey, "button": "left", "clickCount": 1})
    time.sleep(1.2)


def 拖到(g, 名, 最多=4, 打印=True):
    """把地名拖进可点安全区。返回 (ok, 说明)。

    判据是「拖完之后这个地名的 y 落在 260~820」——不是「拖了一下就算成功」。
    """
    for i in range(最多):
        p = 找(g, 名)
        if p is None:
            return (False, "地图上根本找不到「%s」的图标节点" % 名)
        x, y, w = p
        if _中区上 <= y <= _中区下:
            if 打印:
                print("   ✓ 「%s」已在可点区 (%d,%d)" % (名, x, y), flush=True)
            return (True, "%s 在 (%d,%d)" % (名, x, y))
        # 目标在下方 → 内容上移；在上方 → 内容下移。一次最多移 420，避免拖飞。
        dy = max(-420, min(420, 520 - y))
        if 打印:
            print("   「%s」在 y=%d（屏幕外/被挡），拖 %+d" % (名, y, dy), flush=True)
        拖(g, 0, dy)
    p = 找(g, 名)
    if p and _中区上 <= p[1] <= _中区下:
        return (True, "%s 在 (%d,%d)" % (名, p[0], p[1]))
    return (False, "拖了 %d 次「%s」还在 y=%s" % (最多, 名, p[1] if p else "-"))
