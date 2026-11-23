# -*- coding: utf-8 -*-
"""兵种.py —— 属性页底部「1000」按钮升兵种（消耗万能碎片）

左总 2026-11-08 17:36 明确授权：**600 万能碎片可以用**。

要点（实测 11:2x / 17:2x）：
    · 两颗「1000」= 后军方士 / 前军步兵，200×60，name=`type10000`，y=1016，x=65 / 377
    · **鼠标点不动**，必须引擎派发 click 到该节点才会弹「万能碎片」确认框
    · 确认框写「拥有 2300 / 本次消耗通用道具 xxx」，
      🔴 确定中心 **(481,672)**、取消中心 **(161,672)**（两颗 200×60）
      旧注释写的「确定 (320,621)」是错的 —— 320 正好落在两钮中间空档，点了等于没点

用法：
    python 兵种.py        只读：报当前页面 + 两颗按钮位置 + 碎片余量
    python 兵种.py 做     真跑：点两颗各一次，消耗确认后继续
"""
import sys
import time
import json

sys.path.insert(0, __file__.rsplit("\\", 1)[0] if "\\" in __file__ else ".")

_JS_钮 = r"""(function(){var L=window.frames[1].Laya,o=[];
(function w(n,d){if(!n||d>60)return;
 try{if(String(n.name||'')==='type10000'){
   var p=n.localToGlobal(new L.Point(0,0));
   o.push([Math.round(p.x),Math.round(p.y),Math.round(n.width||0),Math.round(n.height||0)]);}}
 catch(e){}
 var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);})(L.stage,0);
return JSON.stringify(o);})()"""

_JS_派发 = r"""(function(){var L=window.frames[1].Laya,hit=[];
(function w(n,d){if(!n||d>60)return;
 try{if(String(n.name||'')==='type10000'){
   var p=n.localToGlobal(new L.Point(0,0));
   if(Math.abs(p.x-%d)<40&&Math.abs(p.y-%d)<40){
     n.event('click',{target:n});hit.push([Math.round(p.x),Math.round(p.y)]);}}}
 catch(e){}
 var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);})(L.stage,0);
return JSON.stringify(hit);})()"""


def _连():
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    return g


def 字面(g):
    import 认屏
    return [w.strip() for w in 认屏.字面(g) if w.strip()]


def 按钮表(g):
    r = g.eval(_JS_钮)
    return r if isinstance(r, list) else json.loads(r or "[]")


def 派发(g, x, y):
    r = g.eval(_JS_派发 % (x, y))
    return r if isinstance(r, list) else json.loads(r or "[]")


def 确认框在(g):
    return any("万能碎片" in w or "通用道具" in w for w in 字面(g))


_JS_确定 = r"""(function(){var L=window.frames[1].Laya,o=[];
(function w(n,d){if(!n||d>60)return;
 try{var t=(typeof n.text==='string')?n.text.trim():'';
  if(t==='确定'){
   var p=n.localToGlobal(new L.Point(0,0));
   var ww=Math.round(n.width||0),hh=Math.round(n.height||0);
   if(ww>0&&hh>0)o.push([Math.round(p.x),Math.round(p.y),ww,hh]);}}
 catch(e){}
 var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);})(L.stage,0);
return JSON.stringify(o);})()"""


def 确定位(g):
    """现扫「确定」按钮，返回点击中心。扫不到退回实测值 (481,672)。"""
    r = g.eval(_JS_确定)
    a = r if isinstance(r, list) else json.loads(r or "[]")
    if not a:
        return (481, 672)
    # 多个「确定」时取最靠下、最靠右的那颗（弹窗里的那颗）
    a = sorted(a, key=lambda t: (t[1], t[0]))
    x, y, w, h = a[-1]
    return (x + w // 2, y + h // 2)


def 主():
    a = sys.argv[1:]
    g = _连()
    try:
        btns = 按钮表(g)
        print("1000 按钮:", btns, flush=True)
        if not btns:
            print("❌ 当前页没有 1000 按钮（要先在英雄详情·属性页）", flush=True)
            return 1
        if not (a and a[0] == "做"):
            print("只读模式，加「做」才动", flush=True)
            return 0
        for i, b in enumerate(sorted(btns, key=lambda c: c[0])):
            x, y, w, h = b[0] + b[2] // 2, b[1] + b[3] // 2, b[2], b[3]
            print("→ 派发第 %d 颗 (%d,%d)" % (i + 1, x, y), flush=True)
            派发(g, b[0], b[1])
            time.sleep(2.2)
            if not 确认框在(g):
                print("   没弹确认框，停", flush=True)
                break
            print("   弹框了，点确定", flush=True)
            import 调
            确定 = 确定位(g)
            print("   确定钮:", 确定, flush=True)
            调.鼠标点(g, 确定[0], 确定[1], 后等=2.2)
            time.sleep(1.8)
            print("   还在框里?", 确认框在(g), "| 字面:", [w for w in 字面(g) if "碎片" in w or "不足" in w][:3], flush=True)
        print("收工，元宝/字面:", [w for w in 字面(g) if w.isdigit()][:6], flush=True)
        return 0
    finally:
        g.close(quiet=True)


if __name__ == "__main__":
    sys.exit(主())
