# -*- coding: utf-8 -*-
"""新建连升.py —— 空地上的绿色牌匾（新建建筑）+ 连续升级
（左总 2026-11-08 09:56 教 / 10:22 当场纠正是我看漏了 / 10:4x 真机打通）

★ 我上一轮的错，写在这里免得再犯：
  我说「今天地图上没出现绿色牌匾」是错的。它一直在，只是
  ① 节点是 ui/icon_paopao01.png (66×66) 里套 later/home_06.png（浅绿牌匾图），
     我把它当成操作条按钮底板跳过了；② 当时它在屏幕外 (187,1391)，镜头一变就进来了。
  节点坐标实测 (280,659)，截图里就在画面中央偏下。

★ 关键：这颗气泡**只吃真实鼠标事件**，引擎派发 click 无效（实测派发 ok 但画面没变）。
  必须用节点树给的真实坐标 调.鼠标点()。（资源气泡相反，派发有效。）

链路（全真机）：
    ① 鼠标点绿牌 (313,692) → 升级面板「升级锯木厂 等级 0→1 / 立刻升级」
    ② 点「立刻升级」(320,805) → 锯木厂 1 级 + 「升级成功」整屏横条
    ③ **点一下主屏幕** (320,220) 关横条 → 面板变成 1→2、左「直接升级」右「5秒」
    ④ 点左「直接升级」(130,805) → 2 级；再点主屏幕、再点，可连续升
    ⑤ 实测连升 4 级（0→1→2→3→4），第 5 轮没有「直接升级」按钮 → 收工

硬证据：面板「消耗」行三个数字每升一级都变
    600/300/600 → 900/1800/1800 → 1200/2400/2400 → 1500/3000/3000 → 1800/3600/3600
    （「等级 N→N+1」是图片，节点读不到，别拿它当判据；
      也别读地图上同名建筑的等级，会读到另一栋 8 级的，误判「没涨」。）

铁律：元宝按钮永不点；元宝余额一掉立刻停；没正反馈就停，不空转。

用法：
    python 新建连升.py        只找绿牌、读状态，不点
    python 新建连升.py 做      点绿牌开面板 + 连续升级
"""
import sys
import time
import json

JS_找绿牌 = r"""
(function(){
 var L=window.frames[1].Laya,o=[];
 (function w(n,d){if(!n||d>50)return;
  try{
   if(String(n.skin||'').indexOf('home_06')>=0&&(n.width||0)>0){
     var p=n.localToGlobal(new L.Point(0,0));
     o.push({x:Math.round(p.x),y:Math.round(p.y),w:Math.round(n.width),h:Math.round(n.height)});
   }
  }catch(e){}
  var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);})(L.stage,0);
 return JSON.stringify(o);
})()"""

主屏幕点 = (320, 220)      # 关「升级成功」横条：面板标题上方遮罩区，避开左右切换箭头


def _连():
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    return g


def 找绿牌(g):
    r = g.eval(JS_找绿牌)
    a = r if isinstance(r, list) else json.loads(r or "[]")
    return a


def 元宝(g):
    import 扫表
    a = []
    for o in 扫表.扫(g):
        if o.get("显") and o["y"] < 110 and o["w"] < 160:
            p = (o.get("文") or "").strip().split()
            if p and p[0].isdigit() and int(p[0]) < 100000:
                a.append((o["x"], int(p[0])))
    a.sort()
    return a[0][1] if a else None


def 消耗(g):
    """面板「消耗」行三个数字。这是本模块唯一可靠的升级硬证据。"""
    import 扫表
    a = []
    for o in 扫表.扫(g):
        文 = (o.get("文") or "").strip()
        if o.get("显") and 630 <= o["y"] <= 700 and 100 <= o["x"] <= 500 and o["w"] <= 140:
            p = 文.split()
            if p and p[0].isdigit():
                a.append(int(p[0]))
    return tuple(sorted(a))


def 升级按钮(g):
    import 扫表
    c = []
    for o in 扫表.扫(g):
        文 = (o.get("文") or "").strip()
        if o.get("显") and (文.startswith("直接升级") or 文.startswith("立刻升级")) and o["w"] >= 120:
            c.append((o["x"], o["y"], o["w"], o["h"], 文[:12]))
    return c


def 开面板(g, 打印=True):
    """鼠标点绿牌 → 升级面板。返回 (ok, 说明)"""
    import 调
    a = 找绿牌(g)
    if not a:
        return (False, "当前没有绿色牌匾（没有可建空地）")
    t = a[0]
    cx, cy = t["x"] + t["w"] // 2, t["y"] + t["h"] // 2
    # ★ 10:47 复盘发现：绿牌坐标会随镜头漂（实测从 (280,659) 漂到 (190,1399)），
    #   而它只吃真实鼠标事件、引擎派发无效 → 屏幕外点了也是空点。
    #   宁可明确停手，也不盲点屏幕外坐标。等有可靠的挪镜头办法再补。
    if not (20 <= cx <= 620 and 150 <= cy <= 1000):
        return (False, "绿牌在屏幕外 (%d,%d)，鼠标点不到 → 停手（不盲点）；"
                       "需要先挪镜头回主城中心" % (cx, cy))
    if 打印:
        print("   点绿牌 (%d,%d)" % (cx, cy), flush=True)
    调.鼠标点(g, cx, cy, 后等=2.0)
    time.sleep(2.0)
    if not 升级按钮(g):
        return (False, "点了绿牌但没出现升级按钮 → 停手")
    return (True, "已打开升级面板，消耗 %s" % (消耗(g),))


def 连升(g, 最多=8, 打印=True):
    """点主屏幕关横条 → 点左「直接升级/立刻升级」→ 消耗数字变化 = 成功。"""
    import 调
    import 认屏

    def 说(t):
        if 打印: print("   " + t, flush=True)

    初元宝 = 元宝(g)
    升了 = 0
    for i in range(最多):
        if 元宝(g) is not None and 初元宝 is not None and 元宝(g) < 初元宝:
            说("🔴 元宝掉了 → 停"); break

        # ① 关「升级成功」横条（图片，读不到；左总：点一下主屏幕）
        调.鼠标点(g, 主屏幕点[0], 主屏幕点[1], 后等=0.8)
        time.sleep(0.6)

        W = [w.strip() for w in 认屏.字面(g) if w.strip()]
        if any("前往" in w for w in W) and any("达到" in w and "级" in w for w in W):
            说("前置不足（前往 + 达到X级）→ 收工"); break

        c = 升级按钮(g)
        前 = 消耗(g)
        说("轮%d 按钮=%s 消耗=%s" % (i + 1, [(z[0], z[4]) for z in c], 前))
        if not c:
            说("没有「直接升级/立刻升级」→ 收工（不硬点）"); break

        t = min(c, key=lambda z: abs(z[1] - 790))
        调.鼠标点(g, t[0] + t[2] // 2, t[1] + t[3] // 2, 后等=2.2)
        time.sleep(1.8)
        后 = 消耗(g)
        if 前 and 后 and 后 == 前:
            说("消耗没变（%s→%s）→ 停，不空转" % (前, 后)); break
        升了 += 1
        说("✅ 第%d次：消耗 %s → %s" % (升了, 前, 后))
    return {"升了": 升了, "元宝始": 初元宝, "元宝终": 元宝(g)}


def 主():
    g = _连()
    try:
        import 页
        print("门牌:", 页.态(g))
        a = 找绿牌(g)
        print("绿色牌匾 %d 个：%s" % (len(a), [(o["x"], o["y"]) for o in a]))
        print("当前面板消耗:", 消耗(g))
        if not (len(sys.argv) > 1 and sys.argv[1] in ("做", "run")):
            print("（只看不点，加「做」才真跑）")
            return 0
        if not a and not 升级按钮(g):
            print("没有绿牌、也没有已开的升级面板 → 收工")
            return 0
        if a:
            ok, 说 = 开面板(g)
            print("开面板:", 说)
            if not ok:
                return 0
        r = 连升(g)
        print("=" * 36)
        print("  连升 %d 级；元宝 %s → %s" % (r["升了"], r["元宝始"], r["元宝终"]))
        return 0
    finally:
        g.close()


if __name__ == "__main__":
    raise SystemExit(主())
