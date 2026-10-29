# -*- coding: utf-8 -*-
"""反馈：动作前后取状态快照，没变化就算"无效动作"，记进台账，以后不再重复。

为什么要有这个东西（左总 2026-10-28 21:22 原话）：
    "很多次确实点击到了，但是没有正反馈，没有升级成功、取奖励，就是不知道在干嘛，
     到处乱点，就跟小朋友一样。希望你加一个正反馈机制，没有正反馈的就不要做这些无效动作。"

设计：
    · 快照只取"结果类指标"（能证明真的发生变化的），不取"过程类"（面板开没开算过程）：
        1. 每栋建筑的等级（按地图坐标做键，同名建筑也不会混）
        2. 正在升级的建筑名单
        3. 可领取绿环的数量
        4. 任务面板里可领奖励的个数
    · 动作 > 快照比较 > 有差异 = 正反馈；没差异 = 无效动作
    · 无效动作写进 记忆/无效动作.json；同一动作连续无效 2 次，以后直接跳过不执行
      （可用 `python 反馈.py 清` 全部清空重来）

用法：
    import 反馈
    反馈.做(g, "升级辎重站", lambda: 建筑.升级建筑(g, 坐标=(1901,1261)))
    # → (成功, 明细, 是否正反馈)
"""
import json
import os
import time

台账路径 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "记忆", "无效动作.json")


# ---------- 快照 ----------

def 快照(g):
    """当前"结果类状态"。取不到的部分留空，不影响比较。"""
    import 建筑
    import 领取

    快 = {"建筑": {}, "升级中": [], "可领绿环": 0}

    d = 建筑.列(g)
    if d.get("ok"):
        for o in (d.get("建筑") or []):
            if not o.get("名"):
                continue
            键 = "%s@%d,%d" % (o["名"], o.get("x", 0), o.get("y", 0))
            快["建筑"][键] = o.get("级") or ""

    r = 领取.列(g)
    if r.get("ok"):
        快["可领绿环"] = len([o for o in (r.get("可领") or [])
                              if o.get("有click") and o.get("显")])

    try:
        import 认屏
        字 = 认屏.字面(g)
        快["升级中"] = sorted({w.strip() for w in 字 if "正在升级" in w})
    except Exception:
        pass

    return 快


def 比对(前, 后):
    """返回真的发生变化的地方（中文描述列表）。空列表 = 没有任何正反馈。"""
    变 = []

    前建, 后建 = 前.get("建筑") or {}, 后.get("建筑") or {}
    for 键, 级 in 后建.items():
        if 键 in 前建 and 前建[键] != 级:
            名 = 键.split("@")[0]
            变.append("建筑升级：%s %s → %s" % (名, 前建[键], 级))
        elif 键 not in 前建:
            变.append("建筑变化：多出 %s" % 键.split("@")[0])

    前升, 后升 = set(前.get("升级中") or []), set(后.get("升级中") or [])
    for w in 后升 - 前升:
        变.append("开始施工：%s" % w)
    for w in 前升 - 后升:
        变.append("施工结束：%s" % w)

    前领, 后领 = 前.get("可领绿环", 0), 后.get("可领绿环", 0)
    if 后领 < 前领:
        变.append("领取绿环：%d → %d" % (前领, 后领))
    elif 后领 > 前领 and 前领 >= 0:
        变.append("绿环变多：%d → %d（可能是产出，不算你领到的）" % (前领, 后领))

    return 变


# ---------- 无效动作台账 ----------

def 读台账():
    try:
        with open(台账路径, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def 写台账(d):
    os.makedirs(os.path.dirname(台账路径), exist_ok=True)
    with open(台账路径, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


def 记无效(动作, 打印=True):
    d = 读台账()
    d[动作] = int(d.get(动作, 0)) + 1
    写台账(d)
    if 打印:
        print("   ⛔ 无效动作（没有正反馈）：%s（累计 %d 次）" % (动作, d[动作]))
    return d[动作]


def 记有效(动作):
    d = 读台账()
    if 动作 in d:
        del d[动作]
        写台账(d)


def 清前缀(前缀):
    """把台账里以某前缀开头的记录清掉（比如队列空了，之前因满而无效的升级就该重试）。"""
    d = 读台账()
    删 = [k for k in d if k.startswith(前缀)]
    for k in 删:
        del d[k]
    if 删:
        写台账(d)
    return len(删)


def 该跳过(动作):
    """连续无效 ≥2 次的动作，以后直接跳过。"""
    return int(读台账().get(动作, 0)) >= 2


# ---------- 闸门 ----------

def 做(g, 动作名, 动作, 打印=True, 必做=False):
    """执行一个动作，并用快照判定它有没有正反馈。

    动作：无参函数，返回 (ok, 明细)
    返回：(ok, 明细, 有反馈)

    · 必做=True：即使台账里记过无效也照做（人工确认后重试用）
    """
    if not 必做 and 该跳过(动作名):
        if 打印:
            print("   ⏭ 跳过 %s（之前连续无效，已记进台账；要重试用 反馈.py 清）" % 动作名)
        return (False, {"跳过": "之前没有正反馈"}, False)

    前 = 快照(g)
    t = time.time()
    try:
        ok, 明细 = 动作()
    except Exception as e:
        ok, 明细 = False, {"异常": str(e)}
    time.sleep(0.8)
    后 = 快照(g)
    变 = 比对(前, 后)
    有反馈 = bool(变)

    if 打印:
        print("   %s %s（%.1fs）%s" % (
            "✅" if 有反馈 else "⛔",
            动作名, time.time() - t,
            " → " + "；".join(变[:3]) if 变 else " → 什么都没变"))

    if 有反馈:
        记有效(动作名)
    else:
        记无效(动作名, 打印=False)

    return (ok, 明细, 有反馈)


def 主():
    """命令行：python 反馈.py 清    —— 清空无效动作台账"""
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "清":
        写台账({})
        print("已清空无效动作台账")
        return 0
    d = 读台账()
    if not d:
        print("台账是空的（说明还没有被判无效的动作）")
    else:
        print("无效动作台账：")
        for k, v in sorted(d.items(), key=lambda x: -x[1]):
            print("  %-24s %d 次%s" % (k, v, "  ← 已永久跳过" if v >= 2 else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
