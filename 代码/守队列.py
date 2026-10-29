# -*- coding: utf-8 -*-
"""守队列：建筑队列一空就立刻升下一栋，升成功就等下一轮。

为什么（左总 2026-10-28 21:33）：
    "遇到直接升级的就升级，遇到要时间升级的也直接升级，不管呀！"

现实：游戏只有 1 个建筑队列。辎重站在升级时，其余 26 栋点了「升级」也不会出现
「立刻升级」确认按钮（刚实测：27 栋挨个点，确认按钮一个都不存在）。
所以不是不点，是游戏不给。这个脚本的作用就是**盯着队列，一空就立刻升**，
不用人守，也不重复点同一栋。

用法：
    python 守队列.py            # 守 90 分钟
    python 守队列.py 30         # 守 30 分钟
"""
import sys
import time

import 建筑
import 认屏
import 服
import 看板
import 反馈


def 队列忙(g):
    """返回 (正在升级的名字, 队列满没满)。

    ★ 2026-10-28 23:07 起没有"有 1 栋在升就算忙"这回事了 ——
      爵位「调度」特性激活后队列是 2，可以同时开两栋（建筑.队列上限）。
    """
    在升, 上限, 满 = 建筑.队列(g)
    return (在升, 满)


def 升一栋(g, 跳过, 在升=()):
    """找一栋能升的，升成功就返回 True。在升名单里的（正在施工）跳过。"""
    d = 建筑.列(g)
    if not d.get("ok"):
        return False
    候选 = [o for o in (d.get("建筑") or [])
            if o.get("名") and o.get("可升级") and o["名"] not in set(在升)]
    # 低等级优先（更容易满足条件）
    def 级数(o):
        try:
            return int("".join(ch for ch in (o.get("级") or "") if ch.isdigit()) or 0)
        except Exception:
            return 0
    候选.sort(key=级数)

    for o in 候选:
        键 = (o["名"], o["级"], o["x"], o["y"])
        if 键 in 跳过:
            continue
        跳过.add(键)
        ok, _ = 建筑.开(g, 坐标=(o["x"], o["y"]))
        if not ok:
            continue
        time.sleep(0.8)
        点图标, _ = 建筑.点按钮(g, "升级", 66, 66)
        if not 点图标:
            continue
        time.sleep(1.0)
        # ★ 必须用 建筑.确认升级：面板有两种布局（「直接升级」/「1时」），
        #   而且这些按钮**没绑 click**，只能靠坐标点。原来写死「立刻升级」永远点不到。
        点确认, 用词, _ = 建筑.确认升级(g)
        if not 点确认:
            continue
        time.sleep(1.5)
        字 = 认屏.字面(g)
        # 判据一：出现"正在升级X"
        在升 = any(("正在升级" + o["名"]) in w for w in 字)
        # 判据二：这栋的等级真的变了（短时间升级会瞬间完成，"正在升级"抓不住）
        变了 = False
        try:
            d2 = 建筑.列(g)
            for q in (d2.get("建筑") or []):
                if (q.get("名") == o["名"] and abs(q.get("x", 0) - o["x"]) <= 6
                        and abs(q.get("y", 0) - o["y"]) <= 6):
                    if q.get("级") != o["级"]:
                        变了 = True
                    break
        except Exception:
            pass
        if 在升 or 变了:
            print("   ✅ 升起来了：%s %s → %s（用「%s」，%s）"
                  % (o["名"], o["级"], "等级已变" if 变了 else "排队中", 用词,
                     [w for w in 字 if "正在升级" in w][:1]))
            return True
    return False


def 主():
    分钟 = float(sys.argv[1]) if len(sys.argv) > 1 else 90
    # 第二个参数：最多升几栋。左总 2026-10-28 22:26 允许花元宝秒完成，
    # 但元宝只有 1261，按每栋 ~40 算，升 6 栋约 240，留够余量。
    最多升 = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    截止 = time.time() + 分钟 * 60
    g = 服.接()
    跳过 = set()
    总升 = 0

    print("守队列开始，最多守 %.0f 分钟" % 分钟)
    while time.time() < 截止:
        看板.回主城(g, 打印=False)
        在升, 满 = 队列忙(g)
        if 满:
            剩余 = int(截止 - time.time())
            print("   [%s] 队列满（%s）（还剩 %d 分钟守候）"
                  % (time.strftime("%H:%M:%S"), "、".join(在升), 剩余 // 60))
            time.sleep(30)
            continue
        print("   [%s] 队列有空位（在升：%s），开始升"
              % (time.strftime("%H:%M:%S"), "、".join(在升) or "无"))
        反馈.清前缀("升级")
        if 升一栋(g, 跳过, 在升):
            总升 += 1
            跳过 = set()          # 新一轮，重新放开所有建筑
            if 总升 >= 最多升:
                print("   ✅ 已经升了 %d 栋（到上限），收工" % 总升)
                break
            time.sleep(2)
            continue
        print("   [%s] 这一轮没有能升的了，等 60 秒再看" % time.strftime("%H:%M:%S"))
        time.sleep(60)
        if time.time() >= 截止:
            break

    print("守队列结束，共升了 %d 栋" % 总升)
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
