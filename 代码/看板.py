# -*- coding: utf-8 -*-
"""看板：只读，一眼看清现在有什么能领、什么能升、仓库有什么。

纯读取，不做任何点击（除了必要的切页面读数据，全部是"打开看一眼"）。
左总 2026-10-28：AI 学、Python 读。

用法：
    python 看板.py
"""
import 建筑
import 领取
import 认屏
import 服


def 读(g):
    看 = {"页面": 认屏.认(g)}

    # 建筑：名字/等级/可升级
    d = 建筑.列(g)
    if d.get("ok"):
        建 = [o for o in (d.get("建筑") or []) if o.get("名")]
        看["建筑数"] = len(建)
        看["可升级"] = ["%s%s" % (o["名"], o["级"]) for o in 建 if o.get("可升级")]
    else:
        看["建筑数"] = None
        看["可升级"] = []

    # 绿环：只有 visible=true 的才是真能领的
    r = 领取.列(g)
    if r.get("ok"):
        全 = [o for o in (r.get("可领") or []) if o.get("有click")]
        看["可领取绿环"] = [o["数"] for o in 全 if o.get("显")]
        看["失效残留"] = len([o for o in 全 if not o.get("显")])
    else:
        看["可领取绿环"] = []
        看["失效残留"] = 0
    return 看


def 回主城(g, 打印=True):
    """不在封地主城就先退回去（建筑/绿环数据只在主城地图上有）。"""
    import time
    import 面板
    for _ in range(4):
        if 认屏.认(g) == "封地主城":
            return True
        面板.关(g, 打印=False)
        time.sleep(0.5)
    if 认屏.认(g) != "封地主城":
        # 有些页面用图形返回键
        try:
            import 点字
            点字.点(g, "封地", 超时=1.2)
            time.sleep(0.6)
        except Exception:
            pass
    ok = 认屏.认(g) == "封地主城"
    if 打印 and not ok:
        print("（注意：现在停在「%s」，不是主城，建筑和绿环读不到）" % 认屏.认(g))
    return ok


def 主():
    g = 服.接()
    回主城(g)
    看 = 读(g)

    print("=" * 52)
    print("  当前页面：%s" % 看["页面"])
    print("=" * 52)

    print("\n【建筑】共 %s 栋" % (看["建筑数"] if 看["建筑数"] is not None else "读不到"))
    可 = 看["可升级"]
    if 可:
        print("  带升级标记 %d 栋：%s" % (len(可), "、".join(可[:12])))
        if len(可) > 12:
            print("  …还有 %d 栋" % (len(可) - 12))
    else:
        print("  没有带升级标记的")

    print("\n【绿环（建筑产出）】")
    绿 = 看["可领取绿环"]
    if 绿:
        print("  能领 %d 个：%s" % (len(绿), 绿))
    else:
        print("  现在没有能领的")
    if 看["失效残留"]:
        print("  （另有 %d 条失效残留，是之前领过的，不用管）" % 看["失效残留"])
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
