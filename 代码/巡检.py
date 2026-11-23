# -*- coding: utf-8 -*-
"""巡检.py —— 把地图上能进的功能挨个走一遍，找出「能领的钱」和「能做的建设」。

用法：
    python 巡检.py 探        # 只读：进每个入口看一眼，打印页面文字，一个按钮都不点
    python 巡检.py 领        # 领：进每个入口，点掉明确的「领取/一键领取/领奖/领取奖励」
    python 巡检.py 入口      # 只列出已知入口坐标（速查）

为什么要有它（左总 2026-10-31：到处翻一翻，很多建设和领钱的东西）：
    以前每个入口都要人肉试一次才知道里面有什么，现在一次跑完、一次留痕。
    规矩不变：
      · 禁词页（元宝/充值/购买/消费/招募/礼包/首充/特惠/广告）→ 立刻退出，记台账
      · 只点「领取」类按钮，不点「前往」（那只是关面板+定位地图，不是执行）
      · 一次连接跑完全程，不跨脚本（跨脚本游戏会自己退回主城）
"""
import sys
import time

import 连接
import 探
import 调
import 验
import 认屏
import 建筑

# 已知入口（世界地图 / 封地主城，舞台坐标，2026-10-31 实测）
入口 = [
    # 名称,      进法,                    说明
    ("精彩活动", (40, 277), "左侧活动栏最上那颗（每日许愿在里面）"),
    ("任务", (61, 920), "任务面板（政务/日常/英雄/封地/沙场/加官进爵）"),
    ("征战", (277, 1076), "底栏：过关斩将/沙盘演义/群雄逐鹿"),
    ("仓库", (381, 1076), "底栏：一键使用"),
    ("国家", (589, 1076), "底栏：国家相关"),
    ("英雄", (173, 1076), "底栏：英雄列表"),
]

禁词 = ("元宝", "充值", "购买", "消费", "招募", "礼包", "首充", "特惠", "广告")
领词 = ("一键领取", "领取奖励", "领取", "领奖")


def 连():
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    return g


def 回地图(g):
    """回到能看见底栏的世界地图；回不去就返回 False（不乱点）"""
    import 仓库
    if 仓库.在世界地图(g):
        return True
    if (建筑.列(g) or {}).get("ok"):
        调.鼠标点(g, 44, 1068, 后等=1.8)
        time.sleep(0.9)
        return 仓库.在世界地图(g)
    return 仓库.退到地图(g)[0]


def 有禁词(g):
    L = 认屏.字面(g)
    return [w for w in L if any(k in w for k in 禁词)]


def 进(g, 名, 坐标):
    """按名字进入口：任务面板那颗要按文字找（坐标点会落在地图任务条上，进不去）"""
    if 名 == "任务":
        ok, _d = 调.点(g, "任务")
        if not ok:
            调.鼠标点(g, 坐标[0], 坐标[1], 后等=2.0)
        time.sleep(1.4)
        return
    调.鼠标点(g, 坐标[0], 坐标[1], 后等=2.2)
    time.sleep(1.2)


def 探一个(g, 名, 坐标):
    """进一个入口看一眼。返回 dict（不点任何按钮）"""
    if not 回地图(g):
        return {"入口": 名, "结果": "回不到地图"}
    进(g, 名, 坐标)
    L = list(dict.fromkeys(认屏.字面(g)))
    领 = [w for w in L if any(k in w for k in 领词)]
    禁 = 有禁词(g)
    记 = {"入口": 名, "字": L[:18], "可领": 领[:6], "禁词": 禁[:3]}
    # 关掉：先返回键，再强关
    for _ in range(2):
        探.清场(g)
        调.鼠标点(g, 38, 128, 后等=1.1)
        time.sleep(0.5)
        if 回地图(g):
            break
    return 记


def 领一个(g, 名, 坐标, 最多=6):
    """进一个入口，把「领取」类按钮点掉。返回 dict"""
    if not 回地图(g):
        return {"入口": 名, "结果": "回不到地图"}
    进(g, 名, 坐标)
    if 有禁词(g):
        for _ in range(2):
            探.清场(g)
            调.鼠标点(g, 38, 128, 后等=1.0)
        return {"入口": 名, "结果": "命中禁词，已退出", "禁词": 有禁词(g)}
    领到 = 0
    明细 = []
    for _ in range(最多):
        L = list(dict.fromkeys(认屏.字面(g)))
        候 = [w for w in L if any(k in w for k in ("一键领取", "领取奖励", "领取", "领奖"))]
        if not 候:
            break
        前 = len([w for w in L if w == "领取"])
        ok, d = 调.点(g, 候[0], 后等=1.4)
        if not ok:
            ok, d = 调.点字(g, 候[0], 后等=1.4)
        明细.append({"词": 候[0], "ok": ok})
        if not ok:
            break
        领到 += 1
        time.sleep(0.8)
        # 领完常弹「获得奖励（点击任意区域关闭）」
        if 验.有(g, "点击任意区域关闭") or 验.有(g, "获得奖励"):
            调.鼠标点(g, 320, 540, 后等=0.7)
            time.sleep(0.4)
        后 = len([w for w in dict.fromkeys(认屏.字面(g)) if w == "领取"])
        if 后 >= 前 and 前 > 0:
            break          # 数量没减少 = 没领到，别硬点
    for _ in range(2):
        探.清场(g)
        调.鼠标点(g, 38, 128, 后等=1.0)
        time.sleep(0.4)
        if 回地图(g):
            break
    return {"入口": 名, "领到": 领到, "明细": 明细}


def 探路(g=None):
    own = g is None
    if own:
        g = 连()
    try:
        探.清场(g)
        out = []
        for 名, 坐标, _说 in 入口:
            记 = 探一个(g, 名, 坐标)
            out.append(记)
            print("【%s】%s" % (名, " / ".join(记.get("字") or [])[:150]))
            if 记.get("可领"):
                print("    可领按钮：%s" % 记["可领"])
            if 记.get("禁词"):
                print("    ⚠ 禁词：%s（不碰）" % 记["禁词"])
        return out
    finally:
        if own:
            g.close()


def 领取(g=None):
    own = g is None
    if own:
        g = 连()
    try:
        探.清场(g)
        总 = 0
        for 名, 坐标, _说 in 入口:
            记 = 领一个(g, 名, 坐标)
            if 记.get("领到"):
                总 += 记["领到"]
            print("【%s】%s" % (名, 记))
        print("合计领到 %d 次" % 总)
        return 总
    finally:
        if own:
            g.close()


def 主():
    a = sys.argv[1:] or ["探"]
    if a[0] == "入口":
        for 名, c, 说 in 入口:
            print("%-5s %s  %s" % (名, c, 说))
        return 0
    g = 连()
    try:
        if a[0] == "探":
            探路(g)
        elif a[0] == "领":
            领取(g)
        else:
            print("用法：python 巡检.py 探|领|入口")
        return 0
    finally:
        g.close()


if __name__ == "__main__":
    raise SystemExit(主())
