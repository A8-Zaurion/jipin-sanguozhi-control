# -*- coding: utf-8 -*-
"""队列图标.py —— 封地右上角两颗建造队列图标（左总 2026-11-08 09:35 亲授）

左总原话要点：
    封地右上方有两个建筑图标。
    · 一颗在打 ZZZ（休息动画）= 这个队列**空闲**，点它游戏会自动跳转到
      一栋该升级的建筑上，直接升级那栋就行。
    · 另一颗正在工作、下面挂着时长（如「2时13分」）= 在建；
      时间走完它变成 ZZZ，就可以回来再点继续建。

★ 定规（左总 09:37）：**以后不需要再在地图上找建筑进行升级**。
    旧做法：建筑.列() 扫全图 → 挑带绿箭头、等级最低的一栋 → 开() 移镜头。
    新做法：只看这两颗图标 → 有 ZZZ 就点 → 游戏自己把镜头带过去。

节点树实测（2026-11-08 09:3x，队列 2/2 满）：
    name=ItemBuild_0  (530,185) 100x90  带 click   文字「1时26分」
    name=ItemBuild_1  (530,275) 100x90  带 click   文字「1时47分」
    两颗都有时长 = 都在建 → 没有 ZZZ，不能点。

⚠ 尚未复验的部分：今天队列一直是满的，没出现过 ZZZ 图标，
   「点空闲图标 → 自动跳转 → 升级那栋」的完整链路**还没在真机上跑过**。
   本模块只保证「识别 + 触发」这两步；跳转后的动作由 封地.py 处理并校验。

用法：
    import 队列图标
    队列图标.列(g)      # [{'名','x','y','时长','空闲'}]  只读
    队列图标.点空闲(g)  # (ok, 说明)  引擎派发 click（带事件对象，别省）
"""
import json

JS_列 = r"""
(function(){
  var L=window.frames[1].Laya, out=[];
  function vis(n){var p=n,k=0;while(p&&k++<60){if(p.visible===false)return false;p=p.parent;}return true;}
  function 文字(n,d){
    var s='';
    if(!n||d>8)return s;
    try{ if(typeof n.text==='string') s+=n.text+' '; }catch(e){}
    var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)s+=文字(c[i],d+1);
    return s;
  }
  function walk(n,d){
    if(!n||d>48)return;
    try{
      var nm=String(n.name||'');
      if(nm.indexOf('ItemBuild_')===0 && vis(n)){
        var p=n.localToGlobal(new L.Point(0,0));
        out.push({名:nm, x:Math.round(p.x), y:Math.round(p.y),
                  w:Math.round(n.width||0), h:Math.round(n.height||0),
                  文:文字(n,0).trim().slice(0,80)});
      }
    }catch(e){}
    var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)walk(c[i],d+1);
  }
  walk(L.stage,0);
  return JSON.stringify(out);
})()"""

JS_点 = r"""
(function(want){
  var L=window.frames[1].Laya, hit=null;
  function vis(n){var p=n,k=0;while(p&&k++<60){if(p.visible===false)return false;p=p.parent;}return true;}
  function walk(n,d){
    if(!n||d>48)return;
    try{ if(String(n.name||'')===want && vis(n)) hit=n; }catch(e){}
    var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)walk(c[i],d+1);
  }
  walk(L.stage,0);
  if(!hit)return 'none';
  var q=hit,k=0,clk=null;
  while(q&&k++<8){
    try{var ev=q._events?Object.keys(q._events):[];
        if(ev.indexOf('click')>=0){clk=q;break;}}catch(e){}
    q=q.parent;
  }
  if(!clk)return 'no click handler';
  try{
    clk.event('click',{type:'click',target:clk,currentTarget:clk,
                       stopPropagation:function(){},preventDefault:function(){}});
    return 'ok';
  }catch(e){return 'err:'+e.message;}
})('%s')"""


def 列(g):
    """只读：两颗图标各自的状态。空闲 = 子树里读不到「X时X分 / X分X秒」时长。"""
    import re
    try:
        r = g.eval(JS_列)
        a = r if isinstance(r, list) else json.loads(r or "[]")
    except Exception:
        return []
    out = []
    for o in a:
        文 = o.get("文") or ""
        m = re.search(r"\d+\s*时\s*\d+\s*分|\d+\s*分\s*\d+\s*秒|\d+\s*时|\d+\s*分", 文)
        时长 = m.group(0) if m else None
        out.append({"名": o.get("名"), "x": o.get("x"), "y": o.get("y"),
                    "时长": 时长, "空闲": 时长 is None, "原文": 文[:40]})
    out.sort(key=lambda z: z["名"] or "")
    return out


def 点空闲(g, 打印=False):
    """点第一颗空闲（ZZZ）图标。返回 (ok, 说明)。

    ★ 引擎派发必须带事件对象，只写 node.event('click') 会报
      `Cannot read properties of undefined (reading 'type')`（民情那次踩过）。
    """
    import time
    图 = 列(g)
    空 = [o for o in 图 if o["空闲"]]
    if 打印:
        print("   [队列图标] " + " / ".join(
            "%s:%s" % (o["名"], o["时长"] or "ZZZ空闲") for o in 图))
    if not 空:
        return (False, "两颗图标都在建（%s），没有 ZZZ 空闲图标" %
                "、".join(o["时长"] or "?" for o in 图))
    目标 = 空[0]["名"]
    try:
        r = g.eval(JS_点 % 目标)
    except Exception as e:
        return (False, "派发失败：%s" % e)
    if r != "ok":
        return (False, "派发 %s 返回 %s" % (目标, r))
    time.sleep(2.0)      # 等镜头跳到那栋建筑
    return (True, "点了 %s（ZZZ 空闲），镜头已跳到该升级的建筑" % 目标)
