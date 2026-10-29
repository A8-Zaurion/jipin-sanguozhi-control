# -*- coding: utf-8 -*-
"""
执行器.py —— 让"我"只出一次力，Python 连跑几十步（左总 2026-10-28 11:20）

左总的疑问：「固定化流程这么多、游戏内容这么杂，写不完吧？」
对，写不完。所以**流程不预先写死，我现场生成**，Python 只负责把它跑完。

三层分工：
    目标层（人）      说"把开放粮仓做完"
    计划层（AI）      现场生成一小段动作序列（几行 JSON），只出这一次力
    执行层（本文件）  连续执行动作、每步校验、失败即停，把现场带回来

执行层只有 8 个动作，就能表达几乎所有界面操作 —— 这就是"固定"的部分：
    点 / 点坐标 / 等 / 等页 / 有 / 没有 / 重复 / 记

为什么不怕游戏"杂"：
    动作是通用的（点文字、等页面），不依赖具体任务；
    流程是现场生成的（今天要做的和昨天不一样，就生成不同的序列）；
    每步都重新认屏，所以弹窗、网络延迟、页面跳转都能被发现，失败就停、不瞎试。

序列示例（这才是要我写的东西，不是几百行 Python）：
    [
      {"有": "前往"},                       # 前提检查
      {"点": "前往"},                        # 点一个按钮（自带双层校验）
      {"等页": "调兵面板", "超时": 3},        # 等页面出现
      {"点": "出发"},
      {"等到": {"没有": "前往"}, "最多": 20}, # 循环到条件满足
      {"记": "完成"}
    ]

用法
    import 执行器
    执行器.跑(g, 序列)          # 返回 {"ok","步","失败","页面"}
"""
import json
import time

# 单步最长等多久（秒）；超过就判失败，绝不无限等
默认超时 = 3.0


def _取(d, *键, 默认=None):
    for k in 键:
        if k in d:
            return d[k]
    return 默认


def _页面不对(步, 当前页):
    """步里声明了「页面」而当前不在那一页 → 返回原因，否则 None。

    为什么要这一条（左总 2026-10-28 15:40「拒绝点错」）：
        老版本只校验"这个点在不在、能不能点"，不校验"该不该在这一页点"。
        弹窗一延迟、页面一抖，照样能在错的页面上点到同名按钮 —— 那是点错，不是点空。
        招式库里每一步都带着当时所在页面，回放时逐跳核对。
    当前页 为 None 表示调用方没给（老调用路径），此时不拦，保持老行为。
    """
    要页 = 步.get("页面")
    if 要页 and 当前页 and 当前页 != 要页:
        return "这一步只能在「%s」上做，现在在「%s」" % (要页, 当前页)
    return None


def _动作(g, 步, 说, 当前页=None):
    """执行一条动作，返回 (成功, 说明)。不抛异常，失败就说清楚为什么。"""
    import 点字
    import 认屏

    why = _页面不对(步, 当前页)
    if why:
        说("✗ 拒跑：" + why)
        return (False, "页面不对：" + why)

    if "记" in 步:
        说(str(步["记"]))
        return (True, "记")

    # 关面板：退出键是没有文字的图形箭头，交给 面板.关 用 JS 现场找（左总 2026-10-28）
    if "关面板" in 步:
        import 面板
        ok, 说明 = 面板.关(g, 打印=False)
        说(("✓ " if ok else "✗ ") + "关面板：" + 说明)
        return (ok, 说明)

    if "点自身" in 步:
        kw = 步["点自身"]
        ok, d = 点字.点(g, kw, 点自身=True,
                        超时=float(_取(步, "超时", 默认=0.8)),
                        期望=_取(步, "期望"))
        说明 = d.get("校验") or d.get("原因") or ""
        说(("✓ " if ok else "✗ ") + "点「%s」(按文字框) %s" % (kw, 说明))
        return (ok, 说明)

    if "点" in 步:
        kw = 步["点"]
        ok, d = 点字.点(g, kw,
                        序号=int(_取(步, "序号", 默认=0)),
                        超时=float(_取(步, "超时", 默认=0.8)),
                        期望=_取(步, "期望"),
                        允许模糊=bool(_取(步, "允许模糊", 默认=True)),
                        允许遮挡=bool(_取(步, "允许遮挡", 默认=False)))
        说明 = d.get("校验") or d.get("原因") or d.get("err") or ""
        说(("✓ " if ok else "✗ ") + "点「%s」 %s" % (kw, 说明))
        return (ok, 说明)

    if "点坐标" in 步:
        x, y = 步["点坐标"][0], 步["点坐标"][1]
        ok, d = 点字.点坐标(g, x, y, 超时=float(_取(步, "超时", 默认=0.8)))
        说明 = d.get("校验") or d.get("原因") or ""
        说(("✓ " if ok else "✗ ") + "点坐标(%.0f,%.0f) %s" % (x, y, 说明))
        return (ok, 说明)

    if "有" in 步:
        kw = 步["有"]
        d = 点字.找(g, kw)
        ok = bool(d.get("ok")) and not d.get("屏外")
        说(("✓ " if ok else "✗ ") + "界面有「%s」= %s" % (kw, ok))
        return (ok, "有=%s" % ok)

    if "没有" in 步:
        kw = 步["没有"]
        d = 点字.找(g, kw)
        ok = not (d.get("ok") and not d.get("屏外"))
        说(("✓ " if ok else "✗ ") + "界面没有「%s」= %s" % (kw, ok))
        return (ok, "没有=%s" % ok)

    if "等" in 步:
        kw = 步["等"]
        截止 = time.time() + float(_取(步, "超时", 默认=默认超时))
        while time.time() < 截止:
            if 点字.找(g, kw).get("ok"):
                说("✓ 等到「%s」" % kw)
                return (True, "出现")
            time.sleep(0.05)
        说("✗ 等「%s」超时" % kw)
        return (False, "超时未见")

    if "等页" in 步:
        名 = 步["等页"]
        截止 = time.time() + float(_取(步, "超时", 默认=默认超时))
        while time.time() < 截止:
            当前 = 认屏.认(g)
            if 当前 == 名:
                说("✓ 已到「%s」" % 名)
                return (True, "到了")
            time.sleep(0.06)
        说("✗ 等页面「%s」超时，现在是「%s」" % (名, 认屏.认(g)))
        return (False, "页面不对")

    if "重复" in 步:
        子 = 步.get("做") or []
        n = int(_取(步, "重复", 默认=1))
        for i in range(n):
            for s2 in 子:
                ok, why = _动作(g, s2, 说, 当前页)
                if not ok:
                    return (False, "第%d轮：%s" % (i + 1, why))
        return (True, "重复%d轮完成" % n)

    if "等到" in 步:
        子 = 步.get("做") or []
        条件 = 步["等到"]
        最多 = int(_取(步, "最多", 默认=15))
        for i in range(最多):
            okc, _ = _动作(g, 条件, lambda *_: None, 当前页)     # 静默判条件
            if okc:
                说("✓ 条件满足（第 %d 轮）" % (i + 1))
                return (True, "条件满足")
            for s2 in 子:
                ok, why = _动作(g, s2, 说, 当前页)
                if not ok:
                    return (False, "第%d轮：%s" % (i + 1, why))
        说("✗ 循环 %d 轮后条件仍未满足" % 最多)
        return (False, "循环用尽")

    return (False, "不认识的动作：%s" % json.dumps(步, ensure_ascii=False))


def 跑(g, 序列, 打印=True, 上屏=False, 记页=False, 最长时间=0.0):
    """把一段动作序列连续执行完。任一步失败立即停，不往下猜。

    记页=True：每步执行前认一次屏，把"当时在哪一页"记进 页迹，
               并把它当页面守卫（步里写了「页面」就必须对得上）。
               学招式时用它；平时别开，每步多花约 30ms。
    最长时间：整段序列的总时长上限（秒，0=不限）。防"卡在半路慢慢磨"。

    返回 {"ok", "步": [每步行], "失败", "页面", "耗时", "页迹"}
    """
    import 认屏
    行 = []
    页迹 = []

    def 说(t):
        行.append(t)
        if 打印:
            print("   " + t, flush=True)
        if 上屏:
            try:
                g.日志(t)
            except Exception:
                pass

    t0 = time.time()
    for i, 步 in enumerate(序列):
        # 总时长保险丝：卡住不动也不许一直耗下去（拒绝死循环）
        if 最长时间 and (time.time() - t0) > 最长时间:
            return {"ok": False, "步": 行, "页迹": 页迹,
                    "失败": "第%d步前已超总时长 %.0fs，停手" % (i + 1, 最长时间),
                    "页面": 认屏.认(g), "耗时": round(time.time() - t0, 2)}
        当前页 = None
        if 记页:
            try:
                当前页 = 认屏.认(g)
            except Exception:
                当前页 = "未知"
            页迹.append(当前页)
        try:
            ok, why = _动作(g, 步, 说, 当前页)
        except Exception as e:
            ok, why = False, "异常：%s" % e
            if 打印:
                print("   ✗ 第%d步异常：%s" % (i + 1, e), flush=True)
        if not ok:
            return {"ok": False, "步": 行, "失败": "第%d步 %s" % (i + 1, why),
                    "页面": 认屏.认(g), "耗时": round(time.time() - t0, 2),
                    "页迹": 页迹}
    结束 = 认屏.认(g)
    说("完成 %d 步，用时 %.2fs，停在「%s」" % (len(序列), time.time() - t0, 结束))
    return {"ok": True, "步": 行, "失败": None, "页面": 结束,
            "耗时": round(time.time() - t0, 2), "页迹": 页迹}


if __name__ == "__main__":
    import sys
    序列 = json.loads(sys.argv[1]) if len(sys.argv) > 1 else []
    if not 序列:
        print(__doc__)
        sys.exit(1)
    try:
        import 服
        g = 服.接()
    except Exception:
        import 连接
        g = 连接.Game(verbose=False)
        g.port = 62000
        g.connect()
    import 找字
    找字.自标定(g)
    r = 跑(g, 序列)
    print(json.dumps(r, ensure_ascii=False))
    sys.exit(0 if r["ok"] else 2)
