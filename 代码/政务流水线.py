# -*- coding: utf-8 -*-
"""政务流水线：自动做「零战斗」政务（支援城池 / 捐赠类），推到次数用完。

★ 为什么只做这一类（2026-11-11 16:4x 实测对比）：
    政务每天 5 次，分两种：
      ① 打敌人型（稽查私盐/追缴军械）—— 要先把部队调到目标城，行军 3~13 分钟，一趟 10 分钟起
      ② 捐献型（支援城池：捐赠 N 木材/生铁）—— 接受→前往→捐赠→交付，**一趟约 40 秒**
    同样推动「政务评级」，②的性价比是①的 15 倍以上。所以本脚本只挑②。

★ 完整链路（16:4x 真机跑通一条）：
    ① 点任务图标 (91,934) 打开政务面板
    ② 点任务行选中（「支援XX，捐赠至少N木材」这行）
    ③ 点「接受任务」(320,1055)  ← 剩余次数 3/5 → 2/5
    ④ 点「前往」(509,1060) → 镜头直接跳到目标城（游戏自带导航，比拖地图快 10 倍）
    ⑤ 点城下「捐赠」→ 弹「上缴资源」面板，**数量已预填达标值**，直接点金色「捐赠」(331,796)
    ⑥ 回政务面板 → 选中该任务 → 点**右边**那个「交付任务」(510,1060)
       ⚠ 左边还有一个「交付任务 50美言几句」—— 那是快捷完成，别点！
    ⑦ 完成后任务原地刷新成下一条（木材→生铁→…），可以继续同一套动作

用法：
    python 代码/政务流水线.py         # 默认跑 3 轮
    python 代码/政务流水线.py 5       # 跑 5 轮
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

g = 服.接()
if not 坐标.就绪():
    坐标.标定(g, 静默=True)

要跑 = int(sys.argv[1]) if len(sys.argv) > 1 else 3
打(f"[就绪] {time.time()-t0:.1f}s | {认屏.认(g)}")


def 扫():
    return json.loads(g.eval(看页.JS))["节点"]


def 字():
    return {w.strip() for w in 认屏.字面(g) if w.strip()}


def 屏内(o):
    return o["vis"] and 0 <= (o["x"] or -1) <= 640 and 0 <= (o["y"] or -1) <= 1096


def 找(关键词, 最小宽=60):
    """找屏内、文字含关键词的节点，按 y 升序返回 [(文字, 中心x, 中心y)]。"""
    out = []
    for o in 扫():
        if o["x"] is None or not 屏内(o):
            continue
        if 关键词 in (o["text"] or "") and (o["w"] or 0) >= 最小宽:
            out.append(((o["text"] or "")[:24], o["x"] + o["w"] // 2, o["y"] + o["h"] // 2))
    return sorted(out, key=lambda z: z[2])


def 按钮(文字=None):
    """底部/面板上的按钮，文字精确匹配。"""
    out = []
    for o in 扫():
        if o["x"] is None or not 屏内(o):
            continue
        t = (o["text"] or "")
        if 文字 is None or t == 文字:
            out.append((t, o["x"] + o["w"] // 2, o["y"] + o["h"] // 2))
    return out


def 开政务():
    """确保在政务面板。"""
    if 认屏.认(g) == "任务面板" and 找("政务奖励"):
        return True
    调.鼠标点(g, 91, 934, 后等=1.8)
    time.sleep(0.5)
    if not 找("加官进爵"):
        调.点字(g, "政务", 后等=1.5)
        time.sleep(0.4)
    return bool(找("政务奖励"))


def 做一轮(i):
    打("[第%d轮]" % i)
    if not 开政务():
        打("  ✗ 没打开政务面板")
        return False

    # 1) 找「支援」类任务（描述里带"捐赠"）
    行 = 找("捐赠至少")
    if not 行:
        打("  ✗ 没有捐献类任务（可能刷新了，或本日已做完）")
        return False
    描述, x, y = 行[0]
    打("  任务：%s" % 描述)

    # 2) 选中该任务行
    调.鼠标点(g, x, y, 后等=1.4)
    time.sleep(0.4)

    # 3) 接受（若已是"已接取"则没有接受按钮，直接前往）
    b = 按钮("接受任务")
    if b:
        打("  接受任务 (%.2fs)" % (time.time() - t0))
        调.鼠标点(g, b[0][1], b[0][2], 后等=2.0)
        time.sleep(0.6)

    # 4) 前往目标城
    b = 按钮("前往")
    if not b:
        打("  ✗ 没有「前往」按钮")
        return False
    调.鼠标点(g, b[0][1], b[0][2], 后等=2.8)
    time.sleep(1.2)
    打("  已跳到：%s" % 认屏.认(g))

    # 5) 城下「捐赠」
    捐 = [t for t in 按钮("捐赠")]
    if not 捐:
        打("  ✗ 城下没有「捐赠」按钮")
        return False
    调.鼠标点(g, 捐[0][1], 捐[0][2], 后等=2.4)
    time.sleep(0.8)
    if "上缴资源" not in "".join(字()) and "捐献" not in "".join(字()):
        打("  ✗ 没弹出上缴资源面板")
        return False

    # 6) 面板里的「捐赠」在最下面那颗，按 y 取最大值
    捐 = sorted(按钮("捐赠"), key=lambda z: -z[2])
    if not 捐:
        打("  ✗ 面板里没有「捐赠」按钮")
        return False
    调.鼠标点(g, 捐[0][1], 捐[0][2], 后等=2.8)
    time.sleep(1.0)
    打("  捐献完成（%.1fs）" % (time.time() - t0))
    for _ in range(3):
        if any("任意区域" in w for w in 字()):
            调.鼠标点(g, 320, 820, 后等=1.1)
        else:
            break

    # 7) 回政务面板交付
    if not 开政务():
        打("  ✗ 回不到政务面板")
        return False
    行 = 找("已捐赠") or 找("捐赠至少")
    if not 行:
        打("  ✗ 找不到刚做的任务行")
        return False
    调.鼠标点(g, 行[0][1], 行[0][2], 后等=1.4)
    time.sleep(0.4)
    # ★ 交付任务有两颗：左边「交付任务 50美言几句」、右边纯「交付任务」——只点右边
    交 = [t for t in 按钮("交付任务") if t[1] > 400]
    if not 交:
        打("  ✗ 没有可交付（进度可能没满）")
        return False
    调.鼠标点(g, 交[0][1], 交[0][2], 后等=3.0)
    time.sleep(1.2)
    剩余 = [w for w in 字() if "/ 5" in w]
    打("  ✅ 交付完成 | 剩余次数 %s | 用时 %.1fs" % (剩余[:1], time.time() - t0))
    for _ in range(3):
        if any("任意区域" in w for w in 字()):
            调.鼠标点(g, 320, 820, 后等=1.1)
        else:
            break
    return True


好 = 0
for i in range(1, 要跑 + 1):
    if 做一轮(i):
        好 += 1
    else:
        打("[停] 第%d轮没做成，收手" % i)
        break

打("[结果] 成功 %d 轮，总用时 %.1fs" % (好, time.time() - t0))
打("[图] %s" % (稳点.存图(g, "政务流水线"),))
