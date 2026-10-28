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
        x, y = 找字.中心(t)
        出.setdefault(s, (x, y))
    return 出


def 多点(g):
    """[(文字, x, y)] —— 保留同名多处的全部位置（地图上和面板上可能有同名）"""
    出 = []
    for t in 找字.找(g, "", 上限=3000):
        s = t["text"].strip()
        if not s or not 找字.在视口(g, t):
            continue
        x, y = 找字.中心(t)
        出.append((s, x, y))
    return 出


def 有(g, 文字):
    return 文字 in 快照(g)


def 点(g, 文字, 校验=True, 等秒=0.05, x范围=None, y范围=None, 序=0, 最下=False, y偏移=0):
    """点一次。返回 (耗时ms, 是否确认生效)

    同名多处时的选择器（今天踩的坑：地图上也有「挑战」「切磋」，点错了会跳回地图）：
      x范围/y范围  只在这些像素范围里挑
      最下         取最靠下的那个（列表按钮通常在下方）
      序           第几个（默认 0）
    """
    t0 = time.time()
    当前 = 界面(g)
    允许 = 屏控件.get(当前)
    候 = [(x, y) for s, x, y in 多点(g) if s == 文字]
    if (允许 is not None and 文字 not in 允许
            and not any(w in 文字 for w in 通用)):
        候 = []          # 当前屏不该有这个按钮 → 不点（防止点到隐藏层/隔壁页的按钮）
    if x范围:
        候 = [c for c in 候 if x范围[0] <= c[0] <= x范围[1]]
    if y范围:
        候 = [c for c in 候 if y范围[0] <= c[1] <= y范围[1]]
    if not 候:
        return (0, False)
    候.sort(key=lambda c: c[1])
    x, y = 候[-1] if 最下 else 候[min(序, len(候) - 1)]
    y += y偏移                      # 卡片类是"文字在标题、可点区在下方"，用 y偏移 点主体
    m = 快照(g)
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


# 各屏"该有什么"，跨屏按钮一律不点（今天点错的第二类原因：地图隐藏节点混进来了）
# 通用放行：这些按钮在任何页面都允许点（返回/关闭类、确认类、最常见的任务动作）
通用 = ["返回", "关闭", "确定", "取消", "领取", "前往", "接受任务", "交付",
        "跳过", "撤退", "刷新对手", "建设", "升级"]

屏控件 = {
    "主界面": ["世界", "封地", "英雄", "征战", "仓库", "商店", "国家", "任务", "资源总览"],
    "世界地图": ["入侵", "切磋", "民情", "马贼", "村落", "牧场", "农田", "矿场", "林场", "港口"],
    "征战页": ["演武场", "武馆", "探险", "过关斩将", "沙盘演义", "群雄逐鹿", "比武大会", "蓬莱寻宝"],
    "群雄列表": ["挑战", "刷新对手", "剩余挑战次数", "排名"],
    "任务面板": ["前往", "领取", "章节任务", "章节奖励", "接受任务", "交付", "放弃"],
    "战斗": ["下一战", "撤退", "跳过"],
    "商店": ["名士拜访", "书商来访", "竞技商店", "购买", "确定"],
}


def 界面(g):
    """用文字组合判断"我现在在哪一屏"（5ms，不截图）。
    这是状态机的核心：先认清位置，再决定动作，避免"不知道点哪里"。"""
    m = 快照(g)
    k = set(m)
    def 含(*ws):
        return all(w in k for w in ws)
    if 含("剩余挑战次数") or ("挑战" in k and "刷新对手" in k):
        return "群雄列表"
    if 含("章节任务") or 含("章节奖励") or any(x.startswith("第") and "章" in x for x in k):
        return "任务面板"
    if 含("每日5:00刷新") or (含("商店") and any("碎片" in x for x in k)):
        return "商店"
    if 含("演武场") and 含("探险"):
        return "征战页"
    if 含("下一战"):
        return "战斗"
    if 含("世界") and 含("征战") and 含("英雄"):
        return "主界面"
    if 含("入侵") or 含("村落") or 含("牧场"):
        return "世界地图"
    return "未知"


def 主():
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        找字.自标定(g)
        cmd = sys.argv[1] if len(sys.argv) > 1 else "看"
        if cmd == "哪":
            print("当前界面:", 界面(g), "| 文字", len(快照(g)), "条")
            return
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
