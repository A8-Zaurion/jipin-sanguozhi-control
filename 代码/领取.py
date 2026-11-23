# -*- coding: utf-8 -*-
"""领取：把封地地图上「带数字的绿环气泡」全部点掉（建筑产出收取）。

原理（2026-10-28 20:40 实测）：
    scene.bubbles 里有一批 0x0 大小、文字是纯数字（1820 / 12000 / 20800…）
    且绑了 click 事件的节点 —— 它们就是建筑头顶的"可领取"绿环。
    直接对节点派发 Laya.Event.CLICK 就会收取，**不需要坐标、不受镜头位置影响**。
    实测：点 1800 后，步兵营库存从 0/8000 变成 1800/8000。

用法：
    import 领取
    领取.列(g)        # 看现在有几个能领（数字=可领数量）
    领取.全领(g)       # 全部领掉，返回领了几个
"""
import json

JS_列 = r"""
(function(){
  var L = window.frames[1].Laya;
  if (!L) return JSON.stringify({ok:false, err:"没有 Laya"});
  var 容器=null;
  function 找(n,d){ if(!n||d>40||容器) return;
    try{ if(n.mapGrid && n.bubbles){ 容器=n; return; } }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) 找(c[i],d+1);
  }
  找(L.stage,0);
  if(!容器) return JSON.stringify({ok:false, err:"当前页面不是封地地图"});
  function 文(n,d){ var s=''; if(!n||d>3) return s;
    try{ if(typeof n.text==='string'&&n.text) s+=n.text+' '; }catch(e){}
    var c=n._childs||n.children;
    if(c) for(var i=0;i<c.length;i++) s+=文(c[i],d+1);
    return s;
  }
  var B=容器.bubbles||[], out=[];
  for (var i=0;i<B.length;i++){
    var b=B[i]; if(!b) continue;
    var t=文(b,0).replace(/\s+/g,' ').trim();
    if(!/^\d+$/.test(t)) continue;
    var ev=[]; try{ ev = b._events?Object.keys(b._events):[]; }catch(e){}
    // ★ click 可能绑在祖先上（实测农庄头顶那个「3000」：自己是文字，
    //   祖先是个 0×0 的容器，click 在容器上）。只看自己会漏掉这一类。
    var 有祖先click=false, p=b, k=0;
    while(p && k++<8){
      try{ var e2=p._events?Object.keys(p._events):[]; if(e2.indexOf('click')>=0){ 有祖先click=true; break; } }catch(e){}
      p=p.parent;
    }
    var pt=null; try{ pt=b.localToGlobal(new L.Point(0,0)); }catch(e){}
    out.push({i:i, 数:parseInt(t,10), 显:b.visible!==false,
      x:Math.round(b.x||0), y:Math.round(b.y||0),
      屏x: pt?Math.round(pt.x):null, 屏y: pt?Math.round(pt.y):null,
      宽:Math.round(b.width||0), 高:Math.round(b.height||0),
      可点:b.mouseEnabled!==false,
      有click: ev.indexOf('click')>=0 || 有祖先click});
  }
  window.__领取 = B;
  return JSON.stringify({ok:true, 可领: out});
})()
"""

JS_点一个 = r"""
(function(序号){
  var L = window.frames[1].Laya;
  var B = window.__领取;
  if(!B) return JSON.stringify({ok:false, err:"先调 领取.列()"});
  var b = B[序号];
  if(!b) return JSON.stringify({ok:false, err:"序号越界"});
  try{
    var ev = new L.Event();
    ev.setTo(L.Event.CLICK, b, b);
    var r = b.event(L.Event.CLICK, ev);
    return JSON.stringify({ok:true, 派发:String(r)});
  }catch(e){
    return JSON.stringify({ok:false, err:String(e)});
  }
})(%d)
"""


def 列(g):
    """列出当前可领取的绿环。返回 dict：ok / 可领[{i,数}]"""
    try:
        raw = g.eval(JS_列.strip())
        return raw if isinstance(raw, dict) else json.loads(raw)
    except Exception as e:
        return {"ok": False, "err": str(e)}


def 点一个(g, 序号):
    try:
        raw = g.eval(JS_点一个 % 序号)
        return raw if isinstance(raw, dict) else json.loads(raw)
    except Exception as e:
        return {"ok": False, "err": str(e)}


def 全领(g, 打印=True, 最多=20):
    """把当前【屏幕内】的绿环领掉。返回 (领了几个, 明细列表)。

    三条要点（都是实测踩出来的）：
    1. 每次都要重新列 —— 领一个之后 bubbles 会重建，缓存序号必错。
    2. **必须只点屏幕内的**（visible=true）。屏幕外的气泡事件派发不生效：
       实测点下去「没变化」，因为引擎先做了视口裁剪。直接调它的
       checkBuildingFunc(model,-1) 也不是收取，只会开建筑功能面板。
    3. 判成功的依据是"候选数量变少"，不是"点了没报错"。
    """
    import time
    明细 = []
    领到 = 0
    上次 = None
    没进展 = 0
    屏外 = 0
    for _ in range(最多):
        d = 列(g)
        if not d.get("ok"):
            if 打印:
                print("  ✗ %s" % d.get("err"))
            break
        全部 = [o for o in (d.get("可领") or []) if o.get("有click")]
        # ★ 不能用 o["显"] 过滤：Laya 里有些气泡 visible=false 但**屏幕上确实画着**
        #   （实测农庄头顶那个「3000」，截图明明有绿环，visible 却是 false）。
        #   改成"屏幕坐标落在可视区内"来判断，这才是它真的在不在视野里。
        可领 = [o for o in 全部
                if o.get("屏x") is not None
                and -20 <= o["屏x"] <= 660 and 150 <= o["屏y"] <= 1100]
        屏外 = len(全部) - len(可领)
        if not 可领:
            if 打印 and 屏外:
                # 这些 visible=false 的，绝大多数是"已经领过、残留的失效条目"，
                # 实测把镜头移过去它也不会变可见（点也没用）。所以只报告，不折腾镜头。
                print("  · 另有 %d 个不可见的条目（多半是已领过的残留）" % 屏外)
            break
        现状 = tuple(o["数"] for o in 可领)
        if 现状 == 上次:
            没进展 += 1
            if 没进展 >= 2:
                if 打印:
                    print("  · 点了没变化，停手（剩 %d 个点不动）" % len(可领))
                break
        else:
            没进展 = 0
        上次 = 现状

        首个 = 可领[0]
        r = 点一个(g, 首个["i"])
        time.sleep(0.35)
        if not r.get("ok"):
            if 打印:
                print("  ✗ 点 %s 失败：%s" % (首个["数"], r.get("err")))
            break
        d2 = 列(g)
        剩 = [o for o in (d2.get("可领") or []) if o.get("有click") and o.get("显")] \
            if d2.get("ok") else []
        if len(剩) < len(可领):
            领到 += 1
            明细.append(首个["数"])
            if 打印:
                print("  ✓ 领了 %s（第 %d 个，屏内还剩 %d）" % (首个["数"], 领到, len(剩)))
        else:
            没进展 += 1
            if 打印:
                print("  · 点了 %s 但没变化" % 首个["数"])
            if 没进展 >= 2:
                break
    return 领到, 明细


JS_扫头顶 = r"""
(function(){
  var L = window.frames[1].Laya;
  if (!L) return JSON.stringify({ok:false, err:"没有 Laya"});
  var 容器=null;
  function 找(n,d){ if(!n||d>40||容器) return;
    try{ if(n.mapGrid && n.bubbles){ 容器=n; return; } }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) 找(c[i],d+1);
  }
  找(L.stage,0);
  if(!容器) return JSON.stringify({ok:false, err:"当前页面不是封地地图"});
  function 文(n,d){ var s=''; if(!n||d>3) return s;
    try{ if(typeof n.text==='string'&&n.text) s+=n.text+' '; }catch(e){}
    var c=n._childs||n.children;
    if(c) for(var i=0;i<c.length;i++) s+=文(c[i],d+1);
    return s;
  }
  // 收集这棵子树里所有 skin（"头顶是图案"就是这个）
  function skins(n,d,acc){ if(!n||d>4) return acc;
    try{ var sk=n.skin; if(sk && String(sk).length) acc.push(String(sk).slice(-24)); }catch(e){}
    var c=n._childs||n.children;
    if(c) for(var i=0;i<c.length;i++) skins(c[i],d+1,acc);
    return acc;
  }
  var B=容器.bubbles||[], out=[];
  for (var i=0;i<B.length;i++){
    var b=B[i]; if(!b) continue;
    var t=文(b,0).replace(/\s+/g,' ').trim();
    var ev=[]; try{ ev=b._events?Object.keys(b._events):[]; }catch(e){}
    var 有祖先click=false,p=b,k=0;
    while(p && k++<8){
      try{ var e2=p._events?Object.keys(p._events):[]; if(e2.indexOf('click')>=0){ 有祖先click=true; break; } }catch(e){}
      p=p.parent;
    }
    var pt=null; try{ pt=b.localToGlobal(new L.Point(0,0)); }catch(e){}
    var sk=[]; try{ sk=skins(b,0,[]); }catch(e){}
    out.push({i:i, 文:t.slice(0,20), 数字:/^\d+$/.test(t)?parseInt(t,10):null,
      skin:sk.slice(0,4), 自己skin:String(b.skin||'').slice(-24),
      w:Math.round(b.width||0), h:Math.round(b.height||0),
      屏x: pt?Math.round(pt.x):null, 屏y: pt?Math.round(pt.y):null,
      显:b.visible!==false, 可点:b.mouseEnabled!==false,
      有click: ev.indexOf('click')>=0 || 有祖先click});
  }
  return JSON.stringify({ok:true, 共:out.length, 气泡:out});
})()
"""


def 扫头顶(g):
    """把封地所有建筑头顶气泡的**原始信息**列出来（只读，不点任何东西）。

    为什么要有它（左总 2026-10-31：建筑的"可领取"是**图案标准**）：
        老的 `列()` 只认"文字是纯数字"的气泡（绿环上的 1800/3000 那种）。
        如果改版后头顶换成了纯图案（没有数字文字），`列()` 就会返回 0 个，
        表现就是"明明有可领取却领不到"。这个函数把 文字 / skin / 尺寸 / 屏坐标 /
        有没有 click 全打出来，一眼就能看出该按什么判据抓。
    """
    try:
        raw = g.eval(JS_扫头顶.strip())
        return raw if isinstance(raw, dict) else json.loads(raw)
    except Exception as e:
        return {"ok": False, "err": str(e)}


def 主():
    import sys
    import 服
    import 认屏
    g = 服.接()
    print("当前页面：%s" % 认屏.认(g))
    if len(sys.argv) >= 2 and sys.argv[1] == "扫":
        d = 扫头顶(g)
        if not d.get("ok"):
            print("失败：%s" % d.get("err"))
            return 1
        print("气泡共 %d 个：" % d["共"])
        for o in d["气泡"]:
            标 = "数字" if o["数字"] is not None else ("图案" if o["skin"] else "空")
            print("  #%-3d %-4s 文=%-12s skin=%-26s %dx%d 屏(%s,%s) 显=%s 可点=%s click=%s"
                  % (o["i"], 标, o["文"] or "-", (o["skin"] or ["-"])[0], o["w"], o["h"],
                     o["屏x"], o["屏y"], o["显"], o["可点"], o["有click"]))
        return 0
    if len(sys.argv) >= 2 and sys.argv[1] == "领":
        前 = 认屏.字面(g)
        领到, 明细 = 全领(g)
        print("共领了 %d 个：%s" % (领到, 明细))
        print("现在：%s" % 认屏.认(g))
        后 = 认屏.字面(g)
        新 = [w for w in 后 if w not in 前 and "/" in w]
        if 新:
            print("库存变化：%s" % "、".join(新[:10]))
        return 0
    d = 列(g)
    if not d.get("ok"):
        print("失败：%s" % d.get("err"))
        return 1
    全部 = [o for o in (d.get("可领") or []) if o.get("有click")]
    可领 = [o for o in 全部 if o.get("显")]
    print("现在能领 %d 个：%s" % (len(可领), [o["数"] for o in 可领]))
    残 = [o["数"] for o in 全部 if not o.get("显")]
    if 残:
        print("另有 %d 个失效残留（已领过，点不动）：%s" % (len(残), 残))
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
