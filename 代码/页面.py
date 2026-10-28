# -*- coding: utf-8 -*-
"""
页面.py —— 5ms 认出"我现在在哪一屏、这屏能做什么"

为什么必须做这个（2026-10-27 21:10 复盘）：
  82 分钟只做了 15 个动作，98% 的时间花在"我猜自己在哪、该点哪个"。
  游戏每个页面的**按钮集合**就是唯一指纹（比如有「1级建筑/2级建筑」必是建筑总览，
  有「刷新N/3」必是政务页），读一次 5ms，根本不用看图。

有了它，流程就能写成：
    while 目标没达成:
        页 = 页面.认(g)
        动作 = 表[页]
        执行(动作)

用法
    python 页面.py        # 打印当前页面 + 该做什么
"""
import json
import re
import sys

# 页面指纹：(页面名, 必须有的按钮关键词, 说明)
指纹 = [
    ("调兵面板",      ["已选择部队"],            "选部队 → 出发"),
    ("政务可交付",    ["交付任务"],              "点交付 → 领奖励"),
    ("政务任务详情",  ["接受任务"],              "点接受任务"),
    ("政务进行中",    ["放弃", "前往"],          "点前往去目标点"),
    ("政务页",        ["刷新"],                  "选任务 / 领奖"),
    ("建筑总览",      ["级建筑"],                "选建筑 → 点建设"),
    ("建设面板",      ["变更英雄"],              "点底部时间按钮"),
    ("奖励弹窗",      ["点击任意区域关闭"],      "点空白关掉"),
    ("战斗",          ["下一战"],                "点下一战 / 加速"),
]

# 认出页面后该干什么
动作表 = {
    "调兵面板":     "点「出发」",
    "政务可交付":   "点「交付任务」，然后点「领取奖励」",
    "政务任务详情": "点「接受任务」",
    "政务进行中":   "点底部「前往」（y>600）",
    "政务页":       "挑任务卡片；有「领取」就先领",
    "建筑总览":     "选一个未满级建筑 → 点底部「建设」",
    "建设面板":     "点「N分N秒 建设」（时间按钮，不花元宝）",
    "奖励弹窗":     "点(212,300)/(212,250)/(212,700) 关掉",
    "战斗":         "点「下一战」；有 x2 先开加速",
}


def 认(g):
    """返回 (页面名, 说明)。只读一次按钮列表，5ms。"""
    import 一键
    页 = 一键.标签(g)          # 不截图，15ms
    labels = [l for l, x, y in 页]
    ys = {l: y for l, x, y in 页}

    def 含(*ws):
        return all(any(w in l for l in labels) for w in ws)

    # 刷新1/3、刷新2/3 这类用正则
    if any(re.match(r"^刷新\d/\d$", l) for l in labels):
        if any("交付任务" == l for l in labels):
            return ("政务可交付", 动作表["政务可交付"])
        if any("接受任务" == l for l in labels):
            return ("政务任务详情", 动作表["政务任务详情"])
        return ("政务页", 动作表["政务页"])

    if any("已选择部队" in l for l in labels) or (("出发" in labels) and ("系统" in labels)):
        return ("调兵面板", 动作表["调兵面板"])

    if 含("级建筑"):
        return ("建筑总览", 动作表["建筑总览"])

    if 含("变更英雄"):
        return ("建设面板", 动作表["建设面板"])

    if any(l in ("放弃",) for l in labels) and any(l == "前往" and ys.get("前往", 0) > 600 for l in labels):
        return ("政务进行中", 动作表["政务进行中"])

    if any("下一战" == l for l in labels):
        return ("战斗", 动作表["战斗"])

    if any(x in labels for x in ("国家商店", "国力", "官职")):
        return ("国家页", "点左上返回主城；或点 tab（异邦来访/任务/仓库）")

    if "前往" in labels and "领取" in labels:
        return ("章节任务面板", "有「领取」先领；否则点某行的「前往」")

    if any("关闭" in l or "点击任意区域" in l for l in labels):
        return ("奖励弹窗", 动作表["奖励弹窗"])

    # 底栏词表：只剩底栏按钮 = 封地主城 / 世界地图
    底栏 = {"世界", "英雄", "征战", "仓库", "商店", "国家", "系统", "任务"}
    if not labels or set(labels) <= 底栏:
        return ("主城或地图", "点任务条(239,651)开任务面板；点建筑出操作条")

    return ("未识别(%s)" % ",".join(sorted(set(labels))[:4]), "需要人工看一眼")


def 主():
    import 连接
    import 一键
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        一键.装(g)
        名, 该做 = 认(g)
        print("当前页面：%s" % 名)
        print("该做什么：%s" % 该做)
        print("按钮明细：")
        for l, x, y, c, ok in 一键.页(g)[:12]:
            print("   %-10s (%3d,%3d) 色%-16s 像按钮=%s" % (l, x, y, str(c), ok))
    finally:
        g.close()


if __name__ == "__main__":
    主()


def 等到(g, 目标, 超时=6.0, 间隔=0.05):
    """轮询直到进入目标页面。替代 time.sleep(1.5) —— 界面一变就走，快 5~10 倍。"""
    import time as _t
    起 = _t.time()
    while _t.time() - 起 < 超时:
        if 认(g)[0] == 目标:
            return _t.time() - 起
        _t.sleep(间隔)
    return None


def 等变(g, 旧, 超时=6.0, 间隔=0.05):
    """轮询直到页面不再是 旧"""
    import time as _t
    起 = _t.time()
    while _t.time() - 起 < 超时:
        if 认(g)[0] != 旧:
            return 认(g)[0]
        _t.sleep(间隔)
    return None
