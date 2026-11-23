# -*- coding: utf-8 -*-
"""训练.py —— 兵营训练部队 + 训练加速（左总 2026-11-08 09:56 教，10:4x 真机打通）

链路（全部真机实测）：
    ① 建筑.开(名字=兵营) 只是**移镜头+选中**，必须再点一次气泡才弹操作条
    ② 操作条三颗 66×66 按 x 排序：第1=升级/加速、第2=训练、第3=研究
       实测 [218,583] [287,594] [356,583]，文字节点「升级」「训练」「研究」都读得到
    ③ 点「训练」→ 训练面板：数量默认 2300、消耗 25300 粮草，底部两颗
       左「元宝24」(禁) / 右「23分30秒」(沙漏+时间，点这个)
    ④ 点时间钮 → 硬证据「正在训练步兵 23分25秒」
    ⑤ 训练中操作条第一颗变成「加速」→ 引擎按文字触发 → 训练加速面板
       白银募令 71 / 黄金募令 37 / 沙漏 0；右「使用」(416,713)，左「元宝N」禁
    ⑥ 点「使用」→ 实测剩余 1297秒 → 95秒，元宝 1741 全程没动

铁律：左「元宝N」永不点；元宝余额一掉立刻停；没正反馈就停，不空转。

用法：
    python 训练.py          只看（读当前训练状态，不点）
    python 训练.py 做        训练一轮 + 加速一轮
"""
import sys
import time
import re

危险词 = ("确认购买", "支付", "元宝不足", "立即完成")

JS_操作条按钮 = r"""
(function(){
 var L=window.frames[1].Laya,o=[];
 (function w(n,d){if(!n||d>45)return;
  try{var e=n._events?Object.keys(n._events):[];
      if(e.indexOf('click')>=0&&Math.abs((n.width||0)-66)<=14&&Math.abs((n.height||0)-66)<=14){
        var p=n.localToGlobal(new L.Point(0,0));
        if(p.x>100&&p.x<500&&p.y>450&&p.y<800)
          o.push({x:Math.round(p.x),y:Math.round(p.y),w:Math.round(n.width)});
      }}catch(e){}
  var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);})(L.stage,0);
 o.sort(function(a,b){return a.x-b.x;});return JSON.stringify(o);
})()"""

JS_触发文字 = r"""
(function(want){
 var L=window.frames[1].Laya,hits=[];
 (function w(n,d){if(!n||d>50)return;
  try{if(typeof n.text==='string'&&n.text.trim()===want&&(n.width||0)>0){
     var q=n,k=0,clk=null;
     while(q&&k++<8){try{if(!clk&&q._events&&Object.keys(q._events).indexOf('click')>=0)clk=q;}catch(e){}q=q.parent;}
     if(clk){var p=n.localToGlobal(new L.Point(0,0));hits.push({n:clk,x:Math.round(p.x),y:Math.round(p.y)});}
  }}catch(e){}
  var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);})(L.stage,0);
 if(!hits.length)return 'none';
 hits.sort(function(a,b){return b.y-a.y;});
 var t=hits[0];
 try{t.n.event('click',{type:'click',target:t.n,currentTarget:t.n,
                        stopPropagation:function(){},preventDefault:function(){}});
     return 'ok@'+t.x+','+t.y+'/'+hits.length;}catch(e){return 'err:'+e.message;}
})('%s')"""


def _连():
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    return g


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


def 道具数(g, 词):
    import 扫表
    for o in 扫表.扫(g):
        文 = (o.get("文") or "").strip()
        if o.get("显") and 词 in 文:
            m = re.match(r"^(\d+)", 文)
            if m:
                return int(m.group(1))
    return 0


def 面板剩余秒(g):
    """只读训练加速面板顶部的剩余时间（y<250 的分秒节点），不取地图上别的倒计时。"""
    import 扫表
    for o in 扫表.扫(g):
        文 = (o.get("文") or "").strip()
        if not o.get("显") or o["y"] > 260 or o["x"] > 300:
            continue
        m = re.match(r"^(\d+)分(\d+)秒", 文)
        if m:
            return int(m.group(1)) * 60 + int(m.group(2))
    return None


def 开操作条(g, 兵营="步兵营", 打印=True):
    """建筑.开 只移镜头+选中，**必须再点一次气泡**才弹操作条。返回三颗按钮坐标。"""
    import json
    import 建筑
    import 调
    import 页
    import 探

    def 说(t):
        if 打印: print("   " + t, flush=True)

    探.清场(g)
    页.到(g, "封地")
    ok, r = 建筑.开(g, 名字=兵营)
    if not ok:
        return []
    b = (r.get("建筑") or {})
    time.sleep(1.9)
    真 = 建筑._重读坐标(g, b)
    if 真:
        b["屏x"], b["屏y"] = 真.get("屏x"), 真.get("屏y")
    if b.get("屏x") is None:
        return []
    调.鼠标点(g, int(b["屏x"]), int(b["屏y"]), 后等=1.8)
    time.sleep(1.2)
    a = g.eval(JS_操作条按钮)
    a = a if isinstance(a, list) else json.loads(a or "[]")
    说("操作条 %d 颗：%s" % (len(a), [(o["x"], o["y"]) for o in a]))
    return a


def 训练(g, 兵营="步兵营", 打印=True):
    """开训练面板 → 点右边「时间钮」→ 硬证据「正在训练X」。返回 (ok, 说明)"""
    import 扫表
    import 认屏
    import 调

    def 说(t):
        if 打印: print("   " + t, flush=True)

    初元宝 = 元宝(g)
    a = 开操作条(g, 兵营, 打印)
    if len(a) < 2:
        return (False, "操作条没打开（按钮 %d 颗）" % len(a))
    t = a[1]     # 第 2 颗 = 训练
    调.鼠标点(g, t["x"] + t["w"] // 2, t["y"] + t["w"] // 2, 后等=2.0)
    time.sleep(2.0)

    c = []
    for o in 扫表.扫(g):
        文 = (o.get("文") or "").strip()
        if (o.get("显") and "分" in 文 and "秒" in 文
                and 140 <= o["w"] <= 260 and 40 <= o["h"] <= 90):
            c.append((o["x"], o["y"], o["w"], o["h"], 文[:20]))
    if not c:
        return (False, "训练面板里没找到时间钮 → 停手（不猜坐标）")
    t2 = max(c, key=lambda z: (z[1], z[0]))
    调.鼠标点(g, t2[0] + t2[2] // 2, t2[1] + t2[3] // 2, 后等=2.0)
    time.sleep(1.8)
    W = [w.strip() for w in 认屏.字面(g) if w.strip()]
    证 = [w for w in W if "正在训练" in w]
    if not 证:
        return (False, "点了时间钮没出现「正在训练」→ 停")
    if 元宝(g) is not None and 初元宝 is not None and 元宝(g) < 初元宝:
        return (False, "🔴 元宝掉了，停")
    return (True, "已开始训练：%s" % 证[0])


def 加速(g, 打印=True, 最多=4):
    """引擎触发文字「加速」→ 训练加速面板 → 有募令就点「使用」→ 时间下降才算数。"""
    import 扫表
    import 认屏
    import 调
    import 探

    def 说(t):
        if 打印: print("   " + t, flush=True)

    初元宝 = 元宝(g)
    r = g.eval(JS_触发文字 % "加速")
    说("触发「加速」：%s" % r)
    if not str(r).startswith("ok"):
        return (0, "没触发到「加速」（当前可能没有训练中项）")
    time.sleep(2.0)
    W = [w.strip() for w in 认屏.字面(g) if w.strip()]
    if "白银募令" not in W and "黄金募令" not in W:
        return (0, "没打开训练加速面板 → 停")

    用 = 0
    for i in range(最多):
        if 元宝(g) is not None and 初元宝 is not None and 元宝(g) < 初元宝:
            说("🔴 元宝掉了 → 停"); break
        募 = sum(道具数(g, k) for k in ("白银募令", "黄金募令", "白银沙漏", "黄金沙漏"))
        if 募 <= 0:
            说("道具用完 → 关掉面板"); break
        c = [(o["x"], o["y"], o["w"], o["h"]) for o in 扫表.扫(g)
             if o.get("显") and (o.get("文") or "").strip() == "使用"
             and 130 <= o["w"] <= 200 and 45 <= o["h"] <= 80]
        if not c:
            说("没有「使用」→ 停"); break
        t = c[0]
        前 = 面板剩余秒(g)
        募前 = 募
        调.鼠标点(g, t[0] + t[2] // 2, t[1] + t[3] // 2, 后等=1.8)
        time.sleep(1.4)
        后 = 面板剩余秒(g)
        # 🔴 2026-11-10 21:4x 左总当场质疑「正反馈机制跑哪里去了」：
        #   旧代码只有「前后都读得到 且 后>=前」才停，读不到（None→None）时
        #   直接 `用 += 1` 记 ✅ —— 等于**没拿到任何证据也报成功**，日志里就出现
        #   「第1次使用：剩余 None→None 秒」。三条硬证据必须至少中一条才算用过：
        #   ① 剩余时间下降（读得到才算）；② 募令/沙漏数量减少；③ 面板出现变化。
        if 前 is not None and 后 is not None:
            if 后 >= 前:
                说("点了时间没降（%s→%s）→ 停，不空转" % (前, 后)); break
            用 += 1
            说("✅ 第%d次使用：剩余 %s→%s 秒" % (用, 前, 后))
            continue
        募后 = sum(道具数(g, k) for k in ("白银募令", "黄金募令", "白银沙漏", "黄金沙漏"))
        if 募后 < 募前:
            用 += 1
            说("✅ 第%d次使用：道具 %d→%d（时间读不到，按道具减少算）" % (用, 募前, 募后))
            continue
        说("点了但时间读不到、道具也没少（%s→%s）→ 停，无正反馈不记成功"
           % (募前, 募后))
        break
    探.清场(g, 最多=3)
    return (用, "用了 %d 次训练加速（元宝 %s→%s）" % (用, 初元宝, 元宝(g)))


def 主():
    g = _连()
    try:
        import 页
        import 认屏
        W = [w.strip() for w in 认屏.字面(g) if w.strip()]
        训练中 = [w for w in W if "正在训练" in w]
        print("门牌:", 页.态(g))
        print("训练中:", 训练中[:4] or "无")
        if not (len(sys.argv) > 1 and sys.argv[1] in ("做", "run")):
            print("（只看不点，加「做」才真跑）")
            return 0
        if 训练中:
            n, 说 = 加速(g)
            print("加速：", 说)
        else:
            ok, 说 = 训练(g)
            print("训练：", 说)
            if ok:
                n, 说2 = 加速(g)
                print("加速：", 说2)
        return 0
    finally:
        g.close()


if __name__ == "__main__":
    raise SystemExit(主())
