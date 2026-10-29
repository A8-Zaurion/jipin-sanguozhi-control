# -*- coding: utf-8 -*-
"""日常：一条命令做完"收取 + 升级"，并打印每一步耗时。

为什么要这个（左总 2026-10-28）：
    要的效果是"AI 教一次，Python 之后自己抄"。这个文件就是"抄"的那一半——
    不需要 AI 参与，直接跑。

用法：
    python 日常.py            # 收取 + 升级，打印耗时
    python 日常.py 只收        # 只收取
    python 日常.py 只升        # 只升级
"""
import time

import 建筑
import 反馈
import 领取
import 领任务
import 认屏
import 服


def 跑(模式="全部", 打印=True):
    结果 = {"收取": None, "任务奖励": None, "升级": None, "页": None, "耗时": None}
    t0 = time.time()
    g = 服.接()

    if 打印:
        print("当前页面：%s" % 认屏.认(g))

    # 开跑前先回封地主城：建筑/绿环数据只在主城有，卡在别的页面整轮都会空转
    try:
        import 看板
        看板.回主城(g, 打印=打印)
    except Exception:
        pass
    if 打印:
        print("起始页：%s" % 认屏.认(g))

    if 模式 in ("全部", "只收"):
        t = time.time()
        if 打印:
            print("\n[收取]（有正反馈才算数）")

        # 绿环会随时间再产出，所以只要现在真的有可领的，就把之前"无效"的记录解封
        try:
            r = 领取.列(g)
            现可领 = len([o for o in (r.get("可领") or []) if o.get("有click") and o.get("显")])
            if 现可领 > 0:
                反馈.清前缀("领取")
        except Exception:
            现可领 = 0

        def 收():
            n, 明细 = 领取.全领(g, 打印=False)
            return (n > 0, {"领到": n, "明细": 明细})

        ok, 明细, 有反馈 = 反馈.做(g, "领取绿环", 收, 打印=打印)
        数 = 明细.get("领到", 0) if isinstance(明细, dict) else 0
        if 打印 and 有反馈:
            print("   收了 %d 个：%s" % (数, 明细.get("明细")))
        结果["收取"] = {"个数": 数, "有反馈": 有反馈, "秒": round(time.time() - t, 2)}

    if 模式 in ("全部", "只任务"):
        t = time.time()
        if 打印:
            print("\n[任务奖励]")
        数 = 0
        try:
            数 = 领任务.领全部(g, 打印=打印) or 0
        except Exception as e:
            if 打印:
                print("  任务奖励出错：%s" % e)
        结果["任务奖励"] = {"份数": 数, "秒": round(time.time() - t, 2)}

    if 模式 in ("全部", "只升"):
        t = time.time()
        if 打印:
            print("\n[升级]")
        # 领完任务会停在任务面板，升级必须回主城再做
        try:
            import 看板
            看板.回主城(g, 打印=打印)
        except Exception:
            pass
        数, 明细 = 建筑.升级全部(g, 打印=打印)
        if 打印:
            print("  升级 %d 个：%s（%.1fs）" % (数, 明细, time.time() - t))
        结果["升级"] = {"个数": 数, "明细": 明细, "秒": round(time.time() - t, 2)}

    结果["页"] = 认屏.认(g)
    结果["耗时"] = round(time.time() - t0, 2)
    if 打印:
        print("\n完成，停在「%s」，总耗时 %.2fs" % (结果["页"], 结果["耗时"]))
    return 结果


def 主():
    import sys
    模式 = "全部"
    if len(sys.argv) > 1:
        if "收" in sys.argv[1]:
            模式 = "只收"
        elif "升" in sys.argv[1]:
            模式 = "只升"
        elif "任" in sys.argv[1]:
            模式 = "只任务"
    跑(模式)
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
