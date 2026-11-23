# -*- coding: utf-8 -*-
"""驿馆.py —— 驿馆抽奖（封地主城那栋 3 级驿馆）

玩法（2026-11-04 20:0x 实测跑通）：
    封地 → 选中「驿馆」→ 点**气泡上方那颗图标**（不是建筑本体！本体点了没反应）
    → 打开抽奖页，三档：
        箪食  2000 铜钱  每日 4 次   ← **只抽这个**
        茶会  10 个绿珠  买东西送碎片
        盛宴  1 个金器   买必送国士或名将
    → 点「2000(x/4)」抽一次，抽完页面变成**结果页**（三张碎片），
      同一颗按钮会移到屏幕下方 (≈320,972)，再点就继续抽。

为什么单独一个文件（左总 2026-11-04）：
    「这个封地里面的很多东西你都没看到……可以点开这里面的一馆进行抽奖，只要不用元宝，
      这每天都有免费刷新的几次」
    之前我只扫"文字按钮"，压根看不到气泡，所以漏了整套玩法。

用法：
    python 驿馆.py            # 进封地→驿馆→把箪食次数抽完
    python 驿馆.py 看          # 只打开抽奖页，读次数，不抽

纪律：
    · **只抽箪食**（铜钱）；茶会/盛宴要消耗珠子/器皿，未经左总同意不点
    · 每次抽完只认「x/4 的数字变小」这个硬证据；两次不变就停手
    · 抽奖结果弹窗要先关掉，否则下一次点击会被吃掉
"""
import re
import sys
import time


def _连():
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    return g


def 次数(g):
    """读箪食剩余次数：「2000(3/4)」→ 3；读不到返回 None"""
    import 认屏
    for w in 认屏.字面(g):
        m = re.search(r"2000\((\d+)/(\d+)\)", w)
        if m:
            return int(m.group(1))
    return None


def 钮(g):
    """当前「箪食」按钮的真实位置（列表页和结果页位置不同，所以必须现扫）"""
    import 扫表
    c = [(o["x"], o["y"], o["w"], o["h"]) for o in 扫表.扫(g)
         if o["显"] and o["文"].strip().startswith("2000(") and o["w"] >= 100]
    return sorted(c, key=lambda z: z[1])[-1] if c else None


def 进抽奖(g, 打印=False):
    """封地 → 开驿馆 → 点气泡图标进抽奖页。返回 (ok, 说明)"""
    import 建筑
    import 探
    import 页
    import 调

    def 说(t):
        if 打印:
            print("   " + t)

    if 页.态(g) != "封地":
        页.到(g, "封地")
    探.关弹层(g)
    探.清场(g)
    ok, r = 建筑.开(g, 名字="驿馆")
    if not ok:
        return (False, "开不了驿馆：%s" % r)
    b = (r.get("建筑") or {})
    屏x, 屏y = int(b.get("屏x") or 320), int(b.get("屏y") or 564)
    # ★ 抽奖入口 = 气泡上方那颗图标，实测偏移 (0, -94)；点建筑本体没反应
    说("驿馆 屏(%d,%d) → 点气泡图标 (%d,%d)" % (屏x, 屏y, 屏x + 6, 屏y - 94))
    调.鼠标点(g, 屏x + 6, 屏y - 94, 后等=2.0)
    time.sleep(1.0)
    if 次数(g) is None:
        return (False, "没进抽奖页（读不到 2000(x/4)）")
    return (True, "已进驿馆抽奖页，箪食剩余 %d 次" % 次数(g))


def 抽完(g, 打印=True, 最多=6):
    """把箪食次数抽完。返回 (抽了几次, 说明)"""
    import 探
    import 调

    def 说(t):
        if 打印:
            print("   " + t)

    ok, 说0 = 进抽奖(g, 打印=打印)
    说(说0)
    if not ok:
        return (0, 说0)

    n0 = 次数(g) or 0
    抽了 = 0
    空转 = 0
    for i in range(最多):
        探.关弹层(g, 最多=2)          # 抽奖结果弹窗会吃掉下一次点击
        n = 次数(g)
        if n is None:
            说("读不到次数，停")
            break
        if n <= 0:
            说("箪食已抽完")
            break
        t = 钮(g)
        if not t:
            说("找不到箪食按钮，停")
            break
        cx, cy = t[0] + t[2] // 2, t[1] + t[3] // 2
        调.鼠标点(g, cx, cy, 后等=1.8)
        time.sleep(0.9)
        m = 次数(g)
        if m == n:                     # 一次没成 → 关弹窗补一次，仍不动就停
            探.关弹层(g, 最多=2)
            调.鼠标点(g, cx, cy, 后等=1.8)
            time.sleep(0.9)
            m = 次数(g)
        if m == n:
            空转 += 1
            说("点了没变（%d/4），%s" % (n, "停手" if 空转 >= 2 else "再试一次"))
            if 空转 >= 2:
                break
            continue
        空转 = 0
        抽了 += 1
        说("第%d次 @(%d,%d)：%d/4 → %d/4" % (抽了, cx, cy, n, m))
        if m == 0:
            break
    return (抽了, "箪食 从 %d 次抽到 %s 次" % (n0, 次数(g)))


禁词 = ("元宝不足", "确认购买", "元宝", "充值", "首充")


def _元宝(g):
    """读元宝余额（顶栏第一个「数字 数字」且 < 10万）"""
    import 认屏
    for w in 认屏.字面(g):
        p = w.strip().split()
        if len(p) == 2 and p[0] == p[1] and p[0].isdigit() and int(p[0]) < 100000:
            return int(p[0])
    return None


def _有禁(g):
    import 认屏
    文 = " ".join(认屏.字面(g))
    return [k for k in 禁词 if k in 文]


def 档位按钮(g, 档="茶会"):
    """现扫某一档的按钮位置。茶会=第二张卡(y 600~880)，盛宴=第三张(y 880~1100)"""
    import 扫表
    区 = (880, 1120) if 档 == "盛宴" else (600, 890)
    c = [(o["x"], o["y"], o["w"], o["h"]) for o in 扫表.扫(g)
         if o["显"] and o["w"] >= 100 and 区[0] <= o["y"] <= 区[1]]
    if not c:
        return None
    c.sort(key=lambda z: z[1])
    t = c[0]
    return (t[0] + t[2] // 2, t[1] + t[3] // 2)


def 抽多次(g, 档="茶会", 次数=3, 打印=True):
    """抽 N 次（每次：列表页点按钮 → 结果页 → 返回列表 → 再来）。

    ★ 2026-11-04 20:0x 左总当场纠正：「3 个人物出来了就不用点了呀」。
      我之前在**结果页**上连点那颗绿珠按钮，80 下全是空点 —— 结果页出来这一次就结束了，
      想再抽必须**先返回列表**再点。所以：连点只用于列表页按钮，结果页只做"确认+返回"。
    """
    import time
    import 探
    import 调

    def 说(t):
        if 打印:
            print("   " + t)

    抽 = 0
    for i in range(次数):
        探.关弹层(g, 最多=2)
        # 结果页（有碎片）→ 先返回列表
        if any("碎片" in w for w in __import__("认屏").字面(g)):
            说("结果页 → 返回列表")
            退出(g)
            time.sleep(0.8)
            if 次数(g) is None:      # 不在列表页就重新进一次
                进抽奖(g)
        t = 档位按钮(g, 档)
        if not t:
            说("列表页找不到「%s」按钮 → 停" % 档)
            break
        # ★ 2026-11-04 20:0x 左总截图实证：绿珠抽完后，同一颗按钮会变成 **元宝 360**。
        #   文字上不写"元宝"，只能靠**数字突变**识别：茶会一次 10 个绿珠，
        #   一旦读到 > 50 的数字就是元宝价 → 立刻停，绝不点。
        标签 = 档位按钮标签(g, 档)
        if 标签 is not None and 标签 > 50:
            说("🔴 「%s」按钮已变成 %d（元宝价，绿珠用完了）→ 停手" % (档, 标签))
            break
        before = tuple(sorted({w.strip() for w in __import__("认屏").字面(g) if "/10" in w}))
        调.鼠标点(g, t[0], t[1], 后等=1.6)
        time.sleep(1.2)
        after = tuple(sorted({w.strip() for w in __import__("认屏").字面(g) if "/10" in w}))
        if after == before and not any("碎片" in w for w in __import__("认屏").字面(g)):
            说("点了没出结果 → 停")
            break
        抽 += 1
        说("第%d次出结果（碎片 %s）" % (抽, "、".join(after[:3]) or "?"))
        if _有禁(g):
            说("🔴 出现禁词，停手")
            break
    return (抽, "抽了 %d 次" % 抽)


def 档位按钮标签(g, 档="茶会"):
    """读某一档按钮上的数字（绿珠=10 / 元宝=360 这种）。读不到返回 None"""
    import re
    import 扫表
    区 = (880, 1120) if 档 == "盛宴" else (600, 890)
    for o in 扫表.扫(g):
        if not o["显"] or o["w"] < 100:
            continue
        if not (区[0] <= o["y"] <= 区[1]):
            continue
        m = re.match(r"^(\d{1,6})", o["文"].strip())
        if m:
            return int(m.group(1))
    return None


def 连抽(g, 档="茶会", 秒=20.0, 间隔=0.16, 打印=True):
    """⚠ 已作废（2026-11-04 20:0x）：连点会在**结果页**上空转，左总当场纠正。
    请用 `抽多次(g, 档, 次数)`。保留此函数只作参考。

    **连点抽奖**：左总 2026-11-04「抽的时候会出得非常慢，你连点可以让它快一点」。

    做法：
      · 每 8 次点击重新扫一次按钮位置（抽完会切"结果页"，按钮会移动，不能写死）
      · 两次都扫不到按钮 → 立刻停（绝不回落到坐标盲点，那是元宝按钮可能出现的位置）
      · 每隔十几下检查一次禁词（元宝/确认购买/充值），一出现立刻停手

    返回 (点击数, 说明)
    """
    import time
    import 调

    def 说(t):
        if 打印:
            print("   " + t)

    t0 = time.time()
    点 = 0
    空 = 0
    位置 = None
    初 = _元宝(g)          # 起始元宝，全程盯住不许掉
    while time.time() - t0 < 秒:
        if 位置 is None or 点 % 8 == 0:
            新 = 档位按钮(g, 档)
            if 新 is None and 点 > 0:
                # 抽过之后页面变「结果页」：只剩一颗大按钮在屏幕下方 (320,972)，
                # 不管抽的是哪一档都是它。所以第一次之后允许回落到这里。
                新 = (320, 972)
            if 新 is None:
                空 += 1
                if 空 >= 2:
                    说("扫不到「%s」按钮了（次数可能用尽）→ 停" % 档)
                    break
                time.sleep(0.3)
                continue
            空 = 0
            位置 = 新
        调.鼠标点(g, 位置[0], 位置[1], 后等=0.0)
        点 += 1
        time.sleep(间隔)
        if 点 % 12 == 0:
            k = _有禁(g)
            if k:
                说("🔴 出现禁词 %s，立刻停手" % k)
                break
            # ★ 左总铁律：绝不动元宝。绿珠抽完时按钮可能变成"用元宝买"，
            #   文字里不一定写"元宝"，所以这里直接盯**元宝余额**：一掉立刻停。
            现 = _元宝(g)
            if 现 is not None and 初 is not None and 现 < 初:
                说("🔴 元宝 %d → %d，扣到元宝了，立刻停手" % (初, 现))
                break
    说("连点 %d 下（%.1fs）" % (点, time.time() - t0))
    return (点, "连点 %d 次" % 点)


def 退出(g):
    """退出抽奖页回封地。

    ★ 2026-11-04 20:1x 实测：抽奖页的返回键（skin=btn_back.png, (0,115) 131×60）
      **鼠标点 (65,145) / (38,128) 全都没反应**；`hit.event('click')` 也会报
      "Cannot read properties of undefined (reading 'type')"。
      正解 = 带事件对象派发：`hit.event('click', new L.Event('click'))` → 一次回封地。
    """
    import 认屏
    try:
        # ★ 2026-11-08 09:5x：事件对象换成完整版（与 队列图标.py / 民情快.py 一致）。
        #   `new L.Event('click')` 有时不生效；带 type/target/currentTarget 那套才稳。
        r = g.eval("""(function(){var L=window.frames[1].Laya,hit=null;
          (function w(n,d){if(!n||d>60)return;
            try{if((n.skin||'').indexOf('btn_back')>=0) hit=n;}catch(e){}
            var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);})(L.stage,0);
          if(!hit) return 'no node';
          try{
            hit.event('click',{type:'click',target:hit,currentTarget:hit,
                               stopPropagation:function(){},preventDefault:function(){}});
            return 'ok';
          }catch(e){ return 'err:'+e; }})()""")
    except Exception as e:
        return "err:%s" % e
    if r != "ok":
        return "失败(%s)" % r
    # ★ 复核改成「读不到 2000(x/4) = 已经不在抽奖页」，
    #   原来只认「官邸」两个字，页面还在渲染时就误报"派发了但没回去"。
    for _ in range(6):
        time.sleep(0.5)
        L = [w.strip() for w in 认屏.字面(g) if w.strip()]
        if not any("2000(" in w for w in L):
            return "已回封地" if "官邸" in L else "已离开抽奖页"
    return "派发了但还在抽奖页"


# ================================================================ 抽到满
# 左总 2026-11-08 09:21 定规：
#   「这些抽奖可以抽到满，直到开始使用元宝时停手」
#   · 箪食（铜钱 2000，每日 4 次）抽满
#   · 茶会（绿珠 10）一直抽；绿珠用完按钮会变成 360 元宝 → 立刻停
#   · 盛宴（1500 元宝）永远不点
# 左总 2026-11-08 09:31 纠正（★ 重要）：
#   之前每抽一次茶会就「退出→回封地→回世界地图→再点回封地→再开驿馆」，
#   纯属多此一举。正确做法是**全程留在驿馆抽奖页**，结果页（三张碎片卡）
#   点一下屏幕关掉，回三档列表页继续点，直到按钮变元宝价才退出。
#   ⚠ 「点空白关结果页」这一步 2026-11-08 当天的抽奖次数已用尽，未能在真机上复验；
#     明天次数刷新后第一次跑 `python 驿馆.py` 即可验证。代码里保留硬证据复核，
#     一步没成立刻停，绝不空转。

结果页空白点 = ((320, 300), (320, 850))


def _是结果页(g):
    """是不是抽奖结果页（三张碎片卡）。

    ★ 2026-11-10 15:5x 改判据：原来只判「字面里有『碎片』」，但**三档列表页本身
      也带碎片字样**（箪食卡「赠送 x6」、材料名），于是刚关掉结果页仍被判定
      「还在结果页」→ 连点两个空白点、白等 6 秒、报「结果页关不掉」停手。
      实测那一刻页面早就回列表了（箪食 2000(3/4) 正常可读）。
      现在 = 有「碎片」**且没有「查看掉率」**：三档列表页必有三处「查看掉率」，结果页没有。
    """
    import 认屏
    W = [w.strip() for w in 认屏.字面(g)]
    return any("碎片" in w for w in W) and "查看掉率" not in W


def _是列表页(g):
    import 认屏
    W = [w.strip() for w in 认屏.字面(g) if w.strip()]
    return "查看掉率" in W and any("2000(" in w for w in W)


def _顶栏元宝(g):
    """顶栏最左边那颗数字 = 元宝（实测 1741）。全程盯住，一掉立刻停。"""
    import 扫表
    a = []
    for o in 扫表.扫(g):
        if o.get("显") and o["y"] < 110 and o["w"] < 160:
            p = (o.get("文") or "").strip().split()
            if p and p[0].isdigit() and int(p[0]) < 100000:
                a.append((o["x"], int(p[0])))
    a.sort()
    return a[0][1] if a else None


def 关结果页(g, 打印=True):
    """结果页（三张碎片卡）→ 点空白回三档列表页。**不退出、不重进**。

    ★ 2026-11-08 09:5x 实测纠错：原来只 sleep 0.5 秒就复核，
      页面其实已经回列表了、节点还没刷出来，于是误判「关不掉」直接停手
      （`run.py lottery` 真跑时复现过一次，收工原因写成"茶会结果页关不掉"）。
      现在：① 本来就不在结果页 → 直接 True；② 每点一下轮询最多 3 秒；
      ③ 一旦已经回列表，绝不点第二下（点在列表页上会误触发抽奖）。
    """
    import 调

    def 干净():
        return not _是结果页(g) and _是列表页(g)

    if 干净():
        return True
    for x, y in 结果页空白点:
        if 干净():
            return True
        调.鼠标点(g, x, y, 后等=0.8)
        for _ in range(6):          # 最多等 3 秒，别急着判失败
            time.sleep(0.5)
            if 干净():
                if 打印:
                    print("   结果页 → 点屏幕 (%d,%d) 回列表页" % (x, y))
                return True
    return False


def 抽到满(g, 打印=True, 最多箪食=8, 最多茶会=20):
    """留在驿馆里把箪食抽满、茶会抽到变元宝价。返回汇总 dict。"""
    import 调
    import 探

    def 说(t):
        if 打印:
            print("   " + t, flush=True)

    汇总 = {"箪食": 0, "茶会": 0, "元宝始": None, "元宝终": None, "收工": ""}

    # 进抽奖页（页面切换慢，重试 3 次）
    ok, 说0 = (False, "")
    for _ in range(3):
        ok, 说0 = 进抽奖(g, 打印=打印)
        if ok:
            break
        time.sleep(2.0)
    说(说0)
    if not ok:
        汇总["收工"] = "进不了驿馆抽奖页：" + 说0
        return 汇总

    初 = _顶栏元宝(g)
    汇总["元宝始"] = 初

    def 守卫():
        现 = _顶栏元宝(g)
        if 现 is not None and 初 is not None and 现 < 初:
            return "🔴 元宝 %d→%d，扣到元宝了，立刻停" % (初, 现)
        k = _有禁(g)
        if k:
            return "🔴 禁词 %s，停" % k
        return ""

    # ① 箪食（铜钱，每日 4 次）—— 实测时序：点完等 1.8s，再等 1.5s 让结果页渲染完
    for i in range(最多箪食):
        k = 守卫()
        if k:
            汇总["收工"] = k; break
        if _是结果页(g) and not 关结果页(g, 打印=打印):
            汇总["收工"] = "箪食结果页关不掉 → 停（不空转）"; break
        n = 次数(g)
        if n is None or n <= 0:
            说("箪食已抽满（%s）" % n)
            break
        t = 钮(g)
        if not t:
            汇总["收工"] = "找不到箪食按钮 → 停"; break
        cx, cy = t[0] + t[2] // 2, t[1] + t[3] // 2
        调.鼠标点(g, cx, cy, 后等=1.8)
        time.sleep(1.5)
        m = 次数(g)
        if m is None or m >= n:
            # ★ 2026-11-10 15:5x 补重试：实测「刚从结果页回列表就立刻点箪食」会被吞一次
            #   （run.py lottery 连跑两次都卡在这，收工写「次数没变小 2→2」；
            #    手动隔几秒再点，0.8 秒就 2/4→1/4，说明是页面没稳住、不是按钮坏）。
            #   只补一次，仍不变才停 —— 判据没放松，仍然只认「次数变小」。
            说("   点了没变小（%s→%s），页面可能没稳住，重试一次" % (n, m))
            time.sleep(0.6)
            t2 = 钮(g)
            if t2:
                cx, cy = t2[0] + t2[2] // 2, t2[1] + t2[3] // 2
                调.鼠标点(g, cx, cy, 后等=1.8)
                time.sleep(1.5)
                m = 次数(g)
        if m is None or m >= n:
            汇总["收工"] = "点了箪食次数没变小（%s→%s）→ 停" % (n, m); break
        汇总["箪食"] += 1
        说("箪食 第%d次 @(%d,%d)：%d→%d" % (汇总["箪食"], cx, cy, n, m))

    # ② 茶会（绿珠）—— 一直抽到按钮变元宝价（数字 > 50）
    if not 汇总["收工"]:
        for i in range(最多茶会):
            k = 守卫()
            if k:
                汇总["收工"] = k; break
            if _是结果页(g) and not 关结果页(g, 打印=打印):
                汇总["收工"] = "茶会结果页关不掉 → 停（不空转）"; break
            标签 = 档位按钮标签(g, "茶会")
            if 标签 is None:
                汇总["收工"] = "读不到茶会按钮 → 停"; break
            if 标签 > 50:
                汇总["收工"] = "茶会按钮变 %d（元宝价，绿珠用完了）→ 收手" % 标签
                说("🔴 " + 汇总["收工"])
                break
            t = 档位按钮(g, "茶会")
            if not t:
                汇总["收工"] = "找不到茶会按钮 → 停"; break
            调.鼠标点(g, t[0], t[1], 后等=2.0)
            time.sleep(1.8)
            if not _是结果页(g):
                汇总["收工"] = "点了茶会没出结果 → 停（不空转）"; break
            汇总["茶会"] += 1
            说("茶会 第%d次 @(%d,%d)" % (汇总["茶会"], t[0], t[1]))

    汇总["元宝终"] = _顶栏元宝(g)
    if not 汇总["收工"]:
        汇总["收工"] = "抽到上限，停"
    说("结果：箪食 %d 次 / 茶会 %d 次；元宝 %s→%s" % (
        汇总["箪食"], 汇总["茶会"], 汇总["元宝始"], 汇总["元宝终"]))
    return 汇总


def 主():
    a = sys.argv[1:]
    g = _连()
    try:
        if a and a[0] in ("看", "ls"):
            print(进抽奖(g, 打印=True))
            return 0
        if a and a[0] in ("老", "箪食", "one"):
            r = 抽完(g, 打印=True)      # 旧行为：只抽箪食
            print(r)
            print(退出(g))
            return 0
        # 默认 = 抽到满（箪食抽满 + 茶会抽到元宝价才停）
        r = 抽到满(g, 打印=True)
        print("=" * 40)
        for k in ("箪食", "茶会", "元宝始", "元宝终", "收工"):
            print("  %s: %s" % (k, r.get(k)))
        print(退出(g))
        return 0
    finally:
        g.close()


if __name__ == "__main__":
    raise SystemExit(主())
