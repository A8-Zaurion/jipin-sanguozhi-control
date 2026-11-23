# -*- coding: utf-8 -*-
"""自动讨伐异族据点（刷功勋 / 军械）。

★ 链路已在 2026-11-11 13:0x 真机验证：
   小地图(525,215) →「天下时局」(320,145) → 右下「部队」(577,1071)
   → 菜单「异族」(574,857) → 点红色「入侵」标签 →「异族入侵」面板
   →「进攻」(320,812) → 部队面板选卡片 →「出发」(320,919)
   → 自动战斗（累计击败 x/11，右下 x2）→ 中央「离开」(309,576)
   → 据点变「可领取」→ 点它 →「获得奖励」→ 点任意区域关闭

用法：
    python 代码/打异族.py          # 打 1 个
    python 代码/打异族.py 2        # 打 2 个
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(HERE)

t0 = time.time()


def 打(*a):
    print(*a, flush=True)


import 通道
if not 通道.服务活着():
    通道.起常驻服务(等就绪=60, 说=lambda s: None)

import 服
import 页
import 认屏
import 坐标
import 调
import 稳点
import 看页
import 精准点

g = 服.接()
if not 坐标.就绪():
    坐标.标定(g, 静默=True)

要打 = int(sys.argv[1]) if len(sys.argv) > 1 else 1
打(f"[就绪] {time.time()-t0:.1f}s | {认屏.认(g)}")


def 扫():
    return json.loads(g.eval(看页.JS))["节点"]


def 找文(文, 屏内=True, y最少=0, y最多=1096):
    out = []
    for o in 扫():
        if not o["vis"] or o["x"] is None:
            continue
        t = (o["text"] or "")
        if 文 in t:
            if 屏内 and not (0 <= o["x"] <= 640 and y最少 <= o["y"] <= y最多):
                continue
            out.append((o["x"] + o["w"] // 2, o["y"] + o["h"] // 2, o["w"], o["h"]))
    return out


def 字():
    return {w.strip() for w in 认屏.字面(g) if w.strip()}


def 在地图():
    """只检查：当前视野里有没有「入侵」标签。

    ★ 13:2x 踩坑：原来这里会自动点小地图→天下时局→部队菜单→异族，
      结果把镜头和界面全搞乱，反而让本来就在地图上的「入侵」标签消失，
      脚本连续两次报「拖了 8 次也没找到」。
      ⇒ 「入侵」标签是世界地图上**常驻可见**的，根本不需要进异族模式。
        这里只做检查，不做任何点击。
    """
    ok = "入侵" in "".join(字())
    打("  [视野] 有入侵标签=%s" % ok)
    return ok


def 找入侵(最多拖=4, 打印=True):
    """找「入侵」大图标（imgPanel 76x106）；在屏幕外就朝它的方向拖进来。

    ★ 13:2x 三次踩坑，教训写死在这：
      ① 不能按宽度过滤 —— 「入侵」文字节点只有 30x16，imgPanel 才是 76x106
      ② 不能只看屏内 —— 标签经常就在屏幕**边缘外**（实测 (-145,-57)），
         字面能读到它，但屏内过滤一卡就等于「找不到」
      ③ 不能盲目上下乱拖 —— 必须按它的 y 反推要拖多少：目标 y≈400
    """
    import 地图
    for i in range(最多拖):
        all_ = [n for n in 扫() if "入侵" in ((n["text"] or "")) and n["x"] is not None and n["w"] >= 70]
        屏内 = [n for n in all_ if n["vis"] and 0 <= n["x"] <= 640 and 0 <= n["y"] <= 1096]
        if 屏内:
            屏内.sort(key=lambda n: n["y"])
            if 打印:
                打("  入侵图标在屏内 (%d,%d) %dx%d" % (屏内[0]["x"], 屏内[0]["y"], 屏内[0]["w"], 屏内[0]["h"]))
            # ★ 点**左上角 +8px**，不是中心：13:0x 真机成功那次，
            #   引擎报 imgPanel (321,434) 76x106，点的就是 (321,434) 这个左上角。
            #   点中心 (359,487) 反而没反应。
            return [(n["x"] + 8, n["y"] + 8, n["w"], n["h"]) for n in 屏内]
        if not all_:
            if 打印:
                打("  视野内外都没有入侵图标")
            return []
        n = all_[0]
        dy = max(-400, min(400, 400 - n["y"]))
        if 打印:
            打("  入侵在屏外 (%d,%d) → 拖 %+d" % (n["x"], n["y"], dy))
        地图.拖(g, 0, dy)
        time.sleep(0.8)
    return []


def 打一个(i):
    打("[第%d个] 找入侵标签" % i)
    tags = 找入侵()
    if not tags:
        打("  ✗ 拖了 8 次也没找到入侵标签")
        return False
    # imgPanel 中心比文字低约 20px
    x, y = tags[0][0], tags[0][1]
    调.鼠标点(g, x, y, 后等=1.6)
    time.sleep(0.4)
    if "剩余部队" not in "".join(字()):
        打("  ✗ 没弹出异族入侵面板")
        return False

    b = 找文("进攻")
    if not b:
        打("  ✗ 没找到进攻按钮")
        return False
    调.鼠标点(g, b[0][0], b[0][1], 后等=1.8)
    time.sleep(0.5)
    # 部队面板：先点第一张卡片，确保选中
    调.鼠标点(g, 309, 414, 后等=0.8)
    time.sleep(0.2)
    b = 找文("出发")
    if not b:
        打("  ✗ 没找到出发按钮")
        return False
    调.鼠标点(g, b[0][0], b[0][1], 后等=1.5)
    time.sleep(1.0)
    打("  [出兵] %s" % 认屏.认(g))

    # 等战斗：出现「离开」或 累计击败 x/11 且 x==11
    截止 = time.time() + 90
    while time.time() < 截止:
        W = 字()
        if "离开" in W:
            break
        for w in W:
            if w.startswith("累计击败部队") and "/" in w:
                try:
                    a, b2 = w.split("：")[-1].split("/")
                    if int(a.strip()) >= int(b2.strip()):
                        time.sleep(1.0)
                except Exception:
                    pass
        time.sleep(2.0)

    W = 字()
    打("  [战斗结束] 离开=%s 字面=%d" % ("离开" in W, len(W)))
    # 只有真的出现「离开」才点，避免空点
    if "离开" in W:
        调.鼠标点(g, 309, 576, 后等=2.2)
        time.sleep(1.0)
    # 领奖
    W = 字()
    if "可领取" in W:
        for x, y, w, h in 找文("可领取"):
            调.鼠标点(g, x, y, 后等=1.6)
            break
        time.sleep(0.5)
        for _ in range(3):
            W = 字()
            if any("任意区域" in w for w in W):
                调.鼠标点(g, 320, 820, 后等=1.2)
            else:
                break
    打("  [完成] %s" % 认屏.认(g))
    return True


好 = 0
for i in range(1, 要打 + 1):
    if 打一个(i):
        好 += 1
    else:
        break
    进异族()

W = 字()
打("[总] 打了 %d 个，用时 %.1fs" % (好, time.time() - t0))
打("[图] %s" % (稳点.存图(g, "打异族收尾"),))
