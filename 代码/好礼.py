# -*- coding: utf-8 -*-
"""好礼.py —— 在线好礼（封地地图上那个挂着的礼盒）

2026-11-04 20:1x 实测跑通（左总指出"中间这么大一个领取"）：
    封地地图上会浮一个**礼盒气泡**（90×120，底部写「可领取」）。
    点礼盒 → 弹「在线好礼」面板 → 中间一颗「领奖」(220,696) 200×60 中心 (320,726)
    → 点它 → 领到「10000 银两 + 中级经验书×2」，弹「获得奖励」屏（点任意处关）。

★ 冷却：领完会变成「**29分30秒后可领取奖励**」——说明是**每 30 分钟一次**的在线奖励。
   所以脚本必须先读这句话，冷却中就不要去点（点了也只是弹窗浪费）。

★ 礼盒位置不固定：它跟着镜头走。若不在屏幕内，先用 `建筑.开()` 把附近建筑开到中间，
   镜头一动它就进屏幕了（实测：开关一次左侧活动页，礼盒从 (985,514) 变到 (264,476)）。

用法：
    python 好礼.py            # 领一次（冷却中就跳过）
    python 好礼.py 看          # 只读：是否冷却中、礼盒在不在屏幕里
"""
import sys
import time


def _连():
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    return g


def 冷却(g):
    """返回冷却剩余文字（如 "29分30秒后可领取奖励"）；可领返回 None"""
    import 认屏
    for w in 认屏.字面(g):
        if "后可领取" in w:
            return w.strip()
    return None


def 礼盒(g):
    """读礼盒（90×120、含「可领取」）的屏幕位置，返回 [(x,y)]"""
    import json
    js = r"""(function(){var L=window.frames[1].Laya,o=[];
      function 子(n,d){var s='';if(!n||d>3)return s;try{if(typeof n.text==='string'&&n.text)s+=n.text;}catch(e){}var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)s+=子(c[i],d+1);return s;}
      (function w(n,d){if(!n||d>70)return;
        try{ if(子(n,0).indexOf('可领取')>=0 && n.width==90 && n.height==120){
          var p=n.localToGlobal(new L.Point(0,0)); o.push([Math.round(p.x),Math.round(p.y)]);} }catch(e){}
        var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);})(L.stage,0);
      return JSON.stringify(o);})()"""
    try:
        r = g.eval(js)
        return r if isinstance(r, list) else json.loads(r or "[]")
    except Exception:
        return []


def 领(g, 打印=True):
    """领在线好礼。返回 (ok, 说明)"""
    import 调
    import 探
    import 扫表
    import 页
    import 建筑

    def 说(t):
        if 打印:
            print("   " + t, flush=True)

    if 页.态(g) != "封地":
        页.到(g, "封地")
    探.关弹层(g)

    cd = 冷却(g)
    if cd:
        说("冷却中：%s → 跳过" % cd)
        return (False, "冷却中：%s" % cd)

    pos = 礼盒(g)
    if not pos:
        # 礼盒跑出屏幕了：开一栋楼把镜头带过去
        说("屏幕内没有礼盒 → 开一栋楼把镜头拉回来")
        b = (建筑.列(g) or {}).get("建筑") or []
        # ★ 2026-11-04 20:2x：礼盒是挂在**建造中**那栋楼上的（左总截图实证）——
        #   所以优先开"正在升级"的那栋，镜头过去礼盒就跟过来了。
        在升 = []
        try:
            在升 = (建筑.队列(g) or [[]])[0]
        except Exception:
            pass
        选 = None
        for o in b:
            if 在升 and (o.get("名") in 在升):
                选 = o
                break
        if 选 is None and b:
            选 = b[0]
        if 选:
            建筑.开(g, 序号=选.get("i"))
            time.sleep(1.4)
            pos = 礼盒(g)
    if not pos:
        return (False, "地图上找不到礼盒（也不在屏幕内）")

    x, y = pos[0]
    说("点礼盒 (%d,%d)" % (x + 45, y + 45))
    调.鼠标点(g, x + 45, y + 45, 后等=2.0)
    time.sleep(1.2)

    # 面板里的「领奖」按钮（实测 (220,696) 200×60）
    c = [(o["x"], o["y"], o["w"], o["h"]) for o in 扫表.扫(g)
         if o["显"] and o["文"].strip() == "领奖" and o["w"] >= 100 and o["y"] > 400]
    if not c:
        说("没弹在线好礼面板（找不到「领奖」）")
        return (False, "没弹面板")
    t = min(c, key=lambda z: z[1])
    调.鼠标点(g, t[0] + t[2] // 2, t[1] + t[3] // 2, 后等=2.0)
    time.sleep(1.2)

    L = " ".join(__import__("认屏").字面(g))
    拿到 = ("获得奖励" in L) or ("银两" in L) or ("经验书" in L)
    if 拿到:
        说("领到了（获得奖励屏）")
    探.关弹层(g, 最多=3)
    return (bool(拿到), "已领奖" if 拿到 else "点了领奖但没看到奖励屏")


def 主():
    a = sys.argv[1:]
    g = _连()
    try:
        if a and a[0] in ("看", "ls"):
            print("冷却:", 冷却(g) or "可领")
            print("礼盒位置:", 礼盒(g))
            return 0
        print(领(g, 打印=True))
        return 0
    finally:
        g.close()


if __name__ == "__main__":
    raise SystemExit(主())
