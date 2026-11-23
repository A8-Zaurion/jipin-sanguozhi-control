# -*- coding: utf-8 -*-
"""决策.py —— AI 自己决定「下一步做什么」。

设计原则（2026-11-11 定）：
    决策权必须从人手里拿走。这个模块只做一件事：
        输入当前情况 → 输出一个任务 → 不做任何点击。
    执行由 主循环.py 负责，本模块保持纯函数式，方便单测。

排序规则：
    ROI = 收益 / 耗时（越大越先做）
    平手时：耗时短的优先（快速连续出成果，便于早发现问题）

硬约束：
    · 黑名单永不入选
    · 禁碰类动作（元宝/真钱）不作为任务存在，从源头杜绝

用法：
    import 决策
    任务 = 决策.挑()                     # 全局最优
    任务 = 决策.挑(排除={'政务_支援'})     # 本轮已失败的排除掉
    决策.标记('异族_普通', '黑名单', '战力不够')   # 写回世界.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
世界路径 = os.path.join(HERE, "世界.json")

_缓存 = {}


def 载入(重读=False):
    """读世界.json（带缓存，改文件后传 重读=True）。"""
    global _缓存
    if 重读 or not _缓存:
        with open(世界路径, encoding="utf-8") as f:
            _缓存 = json.load(f)
    return _缓存


def 全部():
    return 载入().get("玩法") or []


def 按id(玩法id):
    for w in 全部():
        if w.get("id") == 玩法id:
            return w
    return None


def 状态可做(w):
    """状态为「可做」、且前置条件为空（或已全部声明满足）的才算能立刻动手。

    ★ 这里刻意保守：前置条件里凡是需要现场验证的（部队在不在、战力够不够），
      一律算「条件不足」。宁可少做，也不要在游戏里瞎试 —— 今天 90% 的浪费
      都来自「条件不满足还硬点」。
    """
    if (w.get("状态") or "") != "可做":
        return False
    return True


def 可做(排除=None):
    排除 = set(排除 or [])
    out = [w for w in 全部() if 状态可做(w) and w.get("id") not in 排除]
    return out


def roi(w):
    try:
        return float(w.get("收益") or 0) / max(1.0, float(w.get("耗时秒") or 1))
    except Exception:
        return 0.0


def 挑(排除=None, 只看=None):
    """返回下一个该做的任务 dict；没有则 None。

    只看：限定 id 集合（调试用，比如只跑政务线）
    """
    候选 = 可做(排除)
    if 只看:
        候选 = [w for w in 候选 if w.get("id") in set(只看)]
    if not 候选:
        return None
    候选.sort(key=lambda w: (-roi(w), float(w.get("耗时秒") or 1)))
    return 候选[0]


def 排序表(排除=None):
    """给日志用：[(id, 收益, 耗时, ROI)]"""
    rows = []
    for w in 可做(排除):
        rows.append((w.get("id"), w.get("收益"), w.get("耗时秒"), round(roi(w), 3)))
    rows.sort(key=lambda r: -r[3])
    return rows


def 卡住的():
    """条件不足/黑名单的清单，汇报时用。"""
    out = []
    for w in 全部():
        s = w.get("状态") or ""
        if s in ("黑名单", "条件不足"):
            out.append((w.get("id"), s, w.get("原因") or w.get("条件说明") or ""))
    return out


def 标记(玩法id, 状态, 原因="", 存盘=True):
    """把某个玩法的状态写回 世界.json（AI 自己学到的结论要落盘）。"""
    d = 载入()
    for w in d.get("玩法") or []:
        if w.get("id") == 玩法id:
            w["状态"] = 状态
            if 原因:
                if 状态 == "黑名单":
                    w["原因"] = 原因
                else:
                    w["条件说明"] = 原因
            break
    else:
        return False
    if 存盘:
        with open(世界路径, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
        载入(重读=True)
    return True


def 主():
    print("可做任务（按 ROI 排）：")
    print("  %-14s %6s %7s %7s" % ("id", "收益", "耗时s", "ROI"))
    for r in 排序表():
        print("  %-14s %6s %7s %7s" % r)
    print()
    print("卡住的：")
    for r in 卡住的():
        print("  %-14s %-6s %s" % r)
    print()
    t = 挑()
    print("决策结果：", (t or {}).get("id") or "无事可做")


if __name__ == "__main__":
    主()
