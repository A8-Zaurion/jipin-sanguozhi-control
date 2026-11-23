# -*- coding: utf-8 -*-
"""看页.py —— 一次把当前页面结构全导出来，别再一个个试坐标。

为什么有它（左总 2026-11-11 08:47 批评）：
    「第一做得太慢了，第二遇到不同的情况不会处理，第三有重复点击动作」
⇒ 慢的根源是我在线试错：点一个坐标 → 看一眼 → 再试下一个。
   正确做法 = **一次性把整页结构 dump 出来，离线读完再动手**。
   这个模块就是那个 dump：层级 / 类型 / 坐标 / 尺寸 / 可见 / 有没有 onClick /
   有没有事件监听 / 文字，一次全给你。

用法：
    python run.py 看页                  # 打印 + 存到 代码/runtime/页结构.json
    python run.py 看页 沙盘             # 只打印名字/文字里含「沙盘」的分支
    python run.py 看页 全部             # 连不可见的也导（默认可见的也含父链展开）

输出两段：
    ① 摘要：按「屏幕区域 / 可点 / 有字」分组，一眼看出哪些东西能点
    ② 全树：缩进树，每个节点一行，格式
       [类型] 名字 "文字" (x,y) wxh  点=onClick 监=事件数
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

JS = r"""
(function(){
  var L = window.frames[1] && window.frames[1].Laya;
  if (!L) return JSON.stringify({ok:false, err:"没有 Laya"});
  function 文(n,d){ var s=''; if(!n||d>2) return s;
    try{ if(typeof n.text==='string'&&n.text) s+=n.text+' '; }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) s+=文(c[i],d+1);
    return s; }
  function 可点(n){
    try{ if(typeof n.onClick==='function') return 1; }catch(e){}
    try{ var e=n._events; if(e && e.length) return 2; }catch(e){}
    return 0;
  }
  function 可见(n){
    var q=n,k=0; while(q&&k++<60){ try{ if(q.visible===false) return false; }catch(e){} q=q.parent; }
    return true;
  }
  var 序号=0;
  function walk(n,d,路径){
    if(!n||d>45) return [];
    var out=[];
    var pt=null; try{ pt=n.localToGlobal(new L.Point(0,0)); }catch(e){}
    var w=Math.round(n.width||0), h=Math.round(n.height||0);
    var t=''; try{ t=String(n.name||''); }catch(e){}
    var ty=''; try{ ty=String(n.constructor&&n.constructor.name||''); }catch(e){}
    var 字=文(n,0).trim().slice(0,40);
    var 点=可点(n), 显=可见(n);
    if (w>4 && h>4){
      out.push({i:序号++, d:d, path:路径, type:ty, name:t, text:字,
                x:pt?Math.round(pt.x):null, y:pt?Math.round(pt.y):null,
                w:w, h:h, vis:显, click:点});
    }
    var c=n._childs||n.children;
    if(c) for(var i=0;i<c.length;i++){
      var 子=walk(c[i], d+1, 路径 + '/' + (t||ty||'?'));
      for (var j=0;j<子.length;j++) out.push(子[j]);
    }
    return out;
  }
  var all = walk(L.stage, 0, 'stage');
  return JSON.stringify({ok:true, n:all.length, 节点:all});
})()
"""


def 主():
    参 = [a for a in sys.argv[1:] if a]
    过滤 = None
    要全部 = False
    for a in 参:
        if a in ("全部", "all"):
            要全部 = True
        else:
            过滤 = a

    import 通道
    if not 通道.服务活着():
        通道.起常驻服务(等就绪=90, 说=lambda s: print("  " + s))
    if not 通道.端口在听(通道.端口_CDP):
        print("✗ 62000 不在听")
        return 2

    import 服
    import 页
    import 认屏
    g = 服.接()
    门牌 = 页.态(g)
    认 = 认屏.认(g)
    print()
    print("  页面：门牌=%s｜认屏=%s" % (门牌, 认))

    r = g.eval(JS)
    try:
        d = json.loads(r)
    except Exception:
        print("✗ 解析失败：%r" % (str(r)[:120]))
        return 1
    if not d.get("ok"):
        print("✗ JS 失败：%s" % d)
        return 1

    全部 = d["节点"]
    if not 要全部:
        全部 = [o for o in 全部 if o["vis"]]
    节点 = 全部
    if 过滤:
        节点 = [o for o in 全部 if 过滤 in (o["name"] + o["text"] + o["path"])]

    # 存一份完整的，方便离线比对
    存 = os.path.join(HERE, "runtime", "页结构.json")
    os.makedirs(os.path.dirname(存), exist_ok=True)
    with open(存, "w", encoding="utf-8") as f:
        json.dump({"门牌": 门牌, "认屏": 认, "节点": 全部}, f, ensure_ascii=False, indent=1)

    # 摘要：屏幕内 + 可点
    屏内 = [o for o in 节点 if o["x"] is not None and -20 <= o["x"] <= 680
            and -20 <= o["y"] <= 1120 and o["w"] >= 30 and o["h"] >= 30]
    可点 = [o for o in 屏内 if o["click"]]
    print("  节点 %d 个（屏内 %d，其中可点 %d）｜完整结构已存 %s"
          % (len(节点), len(屏内), len(可点), 存))
    print()
    print("  ---------- 屏幕内可点的（按面积从大到小） ----------")
    for o in sorted(可点, key=lambda z: -(z["w"] * z["h"]))[:40]:
        print("   %-10s %-14s \"%s\" (%4d,%4d) %4dx%-4d 中心(%4d,%4d) %s"
              % (o["type"][:10], o["name"][:14] or "-", o["text"][:14] or "-",
                 o["x"], o["y"], o["w"], o["h"],
                 o["x"] + o["w"] // 2, o["y"] + o["h"] // 2,
                 "onClick" if o["click"] == 1 else "事件%d" % o["click"]))
    if not 可点:
        print("   （没有一个可点节点 —— 要么这页靠容器统一处理触摸，要么被弹窗盖着）")

    print()
    print("  ---------- 有字的（前 40，看这页到底有什么） ----------")
    有字 = [o for o in 屏内 if o["text"]]
    for o in 有字[:40]:
        print("   %-10s \"%s\" (%4d,%4d) %4dx%-4d%s"
              % (o["type"][:10], o["text"][:20], o["x"], o["y"], o["w"], o["h"],
                 "  可点" if o["click"] else ""))
    print()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(主())
    except KeyboardInterrupt:
        sys.exit(130)
