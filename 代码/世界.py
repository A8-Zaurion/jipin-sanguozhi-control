# -*- coding: utf-8 -*-
"""世界：读世界地图上的城池，并点开它们（只开面板，不做军事动作）。

怎么点开的（2026-10-28 21:30 实测）：
    世界地图的点击靠 mousedown，**必须用真实触摸**（JS 派发 click 无效）。
    城池名是个文字标签，城池本体在标签**上方约 50 像素**。
    所以：拿标签中心 (cx, cy)，触摸 (cx, cy-50) 就能弹出城池面板
    （面板里是 前往 / 编组 / 详情 / 建设 这类按钮）。

安全边界：
    这个模块只负责"打开面板看内容"，**不会点面板里的任何按钮**。
    编组/前往 属于军事动作，必须人工确认。

用法：
    import 世界
    世界.列城(g)            # 屏幕上的城池名
    世界.开城(g, '濮阳')     # 点开城池面板，返回面板文字
"""
import time

import 点字
import 精准点
import 认屏

# 城池本体相对名字标签的垂直偏移（实测 -50 能命中）
本体偏移 = -50


def 回世界(g, 打印=False):
    """不管现在在哪，尽力回到世界地图。返回是否成功。"""
    import time
    import 面板
    for _ in range(5):
        页 = 认屏.认(g)
        if 页 == "世界地图":
            return True
        if 页 in ("封地主城",):
            if 点字.点(g, "世界", 超时=1.5)[0]:
                time.sleep(1.0)
                continue
        if 页 in ("任务面板", "仓库", "英雄列表", "武将详情", "商店",
                 "政务页", "建筑升级面板", "建筑操作条"):
            # 先试点空白关闭，再试返回键
            import 精准点
            精准点.点舞台(g, 320, 150)
            time.sleep(0.6)
            if 认屏.认(g) != 页:
                continue
            面板.关(g, 打印=False)
            time.sleep(0.6)
            continue
        点字.点(g, "封地", 超时=1.2)
        time.sleep(0.7)
    return 认屏.认(g) == "世界地图"


JS_视野 = r"""
(function(){
  var L=window.frames[1].Laya, 容器=null;
  // 世界地图和封地都有 mapGrid+tMap+bubbles，只有世界地图带 renderCity，用它区分
  function 找(n,d){ if(!n||d>45||容器) return;
    try{ if(n.mapGrid && n.tMap && n.bubbles && n.renderCity){ 容器=n; return; } }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) 找(c[i],d+1);
  }
  找(L.stage,0);
  if(!容器) return JSON.stringify({ok:false, err:"当前不是世界地图（找不到带 renderCity 的地图容器）"});
  var T=容器.tMap, 见={};
  function walk(n,d){ if(!n||d>45) return;
    try{
      if(typeof n.onClick==='function' && d>=6 && n.city){
        var nm=String(n.city.name||''); if(!nm) return;
        var sx=(n.x+T.viewPortX)*T.scale, sy=(n.y+T.viewPortY)*T.scale;
        if (sx>=20 && sx<=620 && sy>=220 && sy<=1080){
          if(!见[nm]) 见[nm]={minX:1e9,maxX:-1e9,minY:1e9,maxY:-1e9,n:0};
          var o=见[nm]; o.n++;
          if(sx<o.minX)o.minX=sx; if(sx>o.maxX)o.maxX=sx;
          if(sy<o.minY)o.minY=sy; if(sy>o.maxY)o.maxY=sy;
        }
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0);
  var arr=[];
  for (var k in 见){ var o=见[k];
    arr.push({名:k, x:Math.round((o.minX+o.maxX)/2), y:Math.round((o.minY+o.maxY)/2),
      块数:o.n, 左:Math.round(o.minX), 右:Math.round(o.maxX),
      上:Math.round(o.minY), 下:Math.round(o.maxY)});
  }
  arr.sort(function(a,b){ return a.x-b.x; });
  return JSON.stringify({ok:true, 城池:arr, 视口:[Math.round(T.viewPortX),Math.round(T.viewPortY)]});
})()
"""


def 视野城池(g):
    """视野内的城池，带**真实屏幕坐标**（按 tMap 视口算，不靠文字标签）。
    返回 dict：ok / 城池[{名,x,y,块数,左,右,上,下}] / 视口"""
    import json
    try:
        raw = g.eval(JS_视野.strip())
        return raw if isinstance(raw, dict) else json.loads(raw)
    except Exception as e:
        return {"ok": False, "err": str(e)}


def 列城(g):
    """列出界面上的所有城池名（从文字标签里挑看起来像地名的）。"""
    字 = 认屏.字面(g)
    出 = []
    for w in 字:
        w = w.strip()
        if not w or w in 出:
            continue
        # 过滤掉明显不是地名的
        if any(ch in w for ch in ("秒", "分", "%", "：")):
            continue
        if w.isdigit():
            continue
        出.append(w)
    return 出


JS_同名 = r"""
(function(名){
  var L=window.frames[1].Laya, out=[];
  function 可见(n){ var p=n,k=0; while(p&&k++<60){ if(p.visible===false) return false; p=p.parent; } return true; }
  function walk(n,d){ if(!n||d>45) return;
    try{
      if(typeof n.text==='string' && n.text===名 && 可见(n)){
        var pt=null; try{ pt=n.localToGlobal(new L.Point(0,0)); }catch(e){}
        if(pt) out.push({x:Math.round(pt.x), y:Math.round(pt.y),
          w:Math.round(n.width||0), h:Math.round(n.height||0)});
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0);
  return JSON.stringify(out);
})(%s)
"""


def 找城(g, 名):
    """返回城池标签的位置。{ok, 中心:(x,y)}

    同名文字可能有好几处（顶部资源栏、聊天、地图标签），所以自己扫全部同名节点，
    只留落在屏幕内、且在 y>200（避开顶部资源栏）的，取离屏幕中心最近的。
    """
    import json
    try:
        raw = g.eval(JS_同名 % json.dumps(名, ensure_ascii=False))
        全部 = raw if isinstance(raw, list) else json.loads(raw)
    except Exception as e:
        return {"ok": False, "err": str(e)}
    合格 = []
    for o in 全部:
        cx, cy = o["x"] + o["w"] / 2.0, o["y"] + o["h"] / 2.0
        if 0 <= cx <= 640 and 200 <= cy <= 1099:
            合格.append((abs(cx - 320) + abs(cy - 600), cx, cy))
    if not 合格:
        return {"ok": False, "err": "「%s」不在可点区域（屏幕外或在顶部栏）" % 名,
                "同名数": len(全部)}
    合格.sort()
    _, cx, cy = 合格[0]
    return {"ok": True, "中心": (cx, cy), "候选数": len(合格)}


def 开城(g, 名, 后等=1.4):
    """点开城池面板。返回 (成功, 面板文字列表)。不点面板里的任何按钮。"""
    d = 找城(g, 名)
    if not d.get("ok"):
        return (False, [d.get("err")])
    cx, cy = d["中心"]
    前 = set(认屏.字面(g))
    ok, r = 精准点.点舞台(g, cx, cy + 本体偏移, 后等=后等)
    time.sleep(0.7)
    后 = set(认屏.字面(g))
    新 = [w for w in (后 - 前) if "秒" not in w and "分" not in w and "时" not in w]
    if not ok:
        return (False, [str(r)])
    return (bool(新), 新)


def 主():
    import sys
    import 服
    g = 服.接()
    print("当前页面：%s" % 认屏.认(g))
    if len(sys.argv) >= 3 and sys.argv[1] == "开":
        名 = sys.argv[2]
        ok, 新 = 开城(g, 名)
        print("开「%s」 ok=%s" % (名, ok))
        for w in 新:
            print("   " + w[:60])
        return 0
    print("屏幕上的城池名：")
    for w in 列城(g):
        if any(k in w for k in ("城", "阳", "鹿", "昌", "渡", "留", "原", "都", "郡")):
            print("   " + w)
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
