# -*- coding: utf-8 -*-
"""
面板.py —— 关掉弹出来的面板（左总 2026-10-28 17:00 教的）

左总原话：「这里不是有一个箭头吗？可以点退」

为什么值得单独一个文件：
    游戏里大量面板（任务、充值、建筑、武馆…）的退出键是**纯图形**的 ——
    没有文字、没有 name，认屏和 点字 都看不见它。
    以前只能瞎试坐标，试一次错一次。

怎么找（不硬编码坐标，让 JS 自己指路）：
    左上角区域（x<160、y 100~300）里，同时满足：
        · 绑了 click 事件
        · 没有 clickHandler（有 clickHandler 的是页签按钮，不是返回键）
        · 没有文字
    的那个节点，就是返回箭头。取它的中心坐标去点。

    实测（2026-10-28 17:00）：
        任务面板返回箭头  框[0,115,131,175]  中心 (65,145)  ✓ 点完政务页→世界地图
        同区域那个 22×22 的 框[116,81,138,103] 只有 added/removed，是装饰红点，**点了没反应**
        —— 这就是为什么盲试坐标一直失败：看着像按钮的东西不是按钮。

用法
    import 面板
    面板.关(g)                  # 找左上角返回键，点掉，验证页面确实变了
    面板.返回坐标(g)            # 只问坐标，不点（调试用）
"""
import json

# 探针：找左上角那个"有 click 事件、无文字、不是页签"的节点
JS_找返回 = r"""
(function(最优x,最宽,最低,最高){
  var L = window.frames[1].Laya;
  var out = [];
  function 框(n){
    var w=n.width||0,h=n.height||0; if(w<=0||h<=0) return null;
    var a=n.localToGlobal(new L.Point(0,0)), b=n.localToGlobal(new L.Point(w,h));
    return [Math.min(a.x,b.x),Math.min(a.y,b.y),Math.max(a.x,b.x),Math.max(a.y,b.y)];
  }
  function walk(n,d){
    if(!n||d>40||out.length>8) return;
    if(n.visible===false) return;
    var r = 框(n);
    if (r){
      var ev=[]; try { if (n._events) ev = Object.keys(n._events); } catch(e){}
      var t = (typeof n.text==="string"?n.text:"") + (typeof n.label==="string"?n.label:"");
      if (ev.indexOf("click")>=0 && !n.clickHandler && !t &&
          r[0] < 最优x && (r[2]-r[0]) < 最宽 &&
          r[1] >= 最低 && r[1] <= 最高){
        out.push({x: Math.round((r[0]+r[2])/2), y: Math.round((r[1]+r[3])/2),
                  框: [Math.round(r[0]),Math.round(r[1]),Math.round(r[2]),Math.round(r[3])]});
      }
    }
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0,null);
  // 越靠上越像返回箭头（页签在下面）
  out.sort(function(a,b){ return a.y - b.y; });
  return JSON.stringify(out);
})
"""

# 探针失灵时的兜底坐标（2026-10-28 实测有效）
兜底 = [(65, 145), (59, 120)]

# 同一页面第二次起直接用上次点成功的坐标（教一次、抄很久）
_记住 = {}


def 返回坐标(g):
    """返回左上角返回键的舞台坐标列表（最可能的排前面）。"""
    try:
        r = g.eval("(%s)(160,400,100,300)" % JS_找返回.strip())
        d = json.loads(r) if r else []
        坐标 = [(x["x"], x["y"]) for x in d]
    except Exception:
        坐标 = []
    for c in 兜底:
        if c not in 坐标:
            坐标.append(c)
    return 坐标


def 关(g, 最多试=3, 打印=True):
    """找返回键点掉。返回 (是否成功, 说明)。成功 = 页面名或文字确实变了。

    ★ 2026-10-28 23:15 加硬保护：**已经在封地主城就直接返回，一个点都不发**。
      实测坑：在主城调这个函数，候选坐标 (134,130) 正好压在「爵位」入口上，
      点下去直接跳进爵位页；再点又跳到建筑操作条 —— 主城永远回不去。
      主城本来就是"该在的地方"，不需要"退出"。
    """
    import 认屏
    import 点字

    前 = 认屏.认(g)
    if 前 == "封地主城":
        return (True, "已经在封地主城，不点任何东西")
    try:
        前字 = set(认屏.字面(g))
    except Exception:
        前字 = set()

    for i, (x, y) in enumerate(返回坐标(g)[:最多试]):
        # ★ 这里**关掉落点校验**（2026-10-28 17:13 实测）：
        #   任务面板的任务列表是滚动容器，localToGlobal 算出来的框和实际点击区对不上，
        #   落点探针会把这个真实存在的返回键判成"没绑点击"→ 一个候选都点不了。
        #   退出是"必须有"的动作，宁可强制点一次、再用页面名验证结果。
        ok, d = 点字.点坐标(g, x, y, 超时=0.9, 要查落点=False)
        try:
            后字 = set(认屏.字面(g))
        except Exception:
            后字 = 前字
        变化 = len(后字 - 前字) + len(前字 - 后字)
        今 = 认屏.认(g)
        if 打印:
            print("  [面板] 试返回键 (%d,%d) → %s  文字变化 %d  %s"
                  % (x, y, 今, 变化, d.get("校验") or d.get("原因", ""))[:100], flush=True)
        # ★ 判据是"页面名真的变了"（2026-10-28 17:09 修）：
        #   面板内部切页签时文字变化也很大（+47/-14），但那不是退出。
        #   只有认屏结果变了，才算真的退出了这一层。
        if 今 != 前:
            return (True, "点了 (%d,%d)，%s → %s" % (x, y, 前, 今))
    return (False, "三个候选都没关掉（当前 %s）" % 前)


if __name__ == "__main__":
    import sys
    import 服
    g = 服.接()
    if len(sys.argv) > 1 and sys.argv[1] == "看":
        print("候选坐标：", 返回坐标(g))
    else:
        print(关(g))

JS_强关 = r"""
(function(){
  var L=window.frames[1].Laya, 中=null;
  function 见(n){ var p=n,k=0; while(p&&k++<60){ if(p.visible===false) return false; p=p.parent; } return true; }
  function walk(n,d){ if(!n||d>45||中) return;
    try{ if(typeof n.click_closeScenes==='function' && 见(n) && Math.round(n.width)>=600) 中=n; }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0);
  if(!中) return JSON.stringify({ok:false, err:"没有带 click_closeScenes 的整屏容器"});
  try{ 中.click_closeScenes(); return JSON.stringify({ok:true}); }
  catch(e){ return JSON.stringify({ok:false, err:String(e)}); }
})()
"""


def 强关(g, 打印=False):
    """用游戏自己的 `click_closeScenes()` 关掉整屏面板。

    为什么需要它（2026-10-28 22:40 实测）：
        「七日登录」这类活动页会**自己弹出来**，而且没有文字关闭键、返回箭头也点不掉。
        但它身上有 `click_closeScenes` 方法，直接调就干净关掉，一次成功。

    返回 (成功, 说明)
    """
    import json
    try:
        raw = g.eval(JS_强关.strip())
        r = raw if isinstance(raw, dict) else json.loads(raw)
    except Exception as e:
        return (False, str(e))
    if 打印:
        print("   [强关] %s" % r)
    return (bool(r.get("ok")), r.get("err") or "已关闭")

JS_底栏 = r"""
(function(名){
  var L=window.frames[1].Laya, 中=null, 文=null;
  function 见(n){ var p=n,k=0; while(p&&k++<60){ if(p.visible===false) return false; p=p.parent; } return true; }
  function walk(n,d){ if(!n||d>45) return;
    try{
      if(typeof n.text==='string' && n.text===名 && 见(n)){
        var pt=n.localToGlobal(new L.Point(0,0));
        if (pt.y > 960 && !文) 文={x:Math.round(pt.x+(n.width||0)/2), y:Math.round(pt.y+(n.height||0)/2),
                                    tx:Math.round(pt.x), ty:Math.round(pt.y),
                                    tw:Math.round(n.width||0), th:Math.round(n.height||0)};
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0);
  if(!文) return JSON.stringify({err:"底栏没有「"+名+"」"});
  // ★ 真能点的是**图标本身**，文字只是下面的标签（2026-10-30 20:5x 实测：
  //   按文字中心 (80,1103) 点"世界"毫无反应，点图标 (44,1068) 立刻切到世界地图）。
  //   图标中心 ≈ 文字左边缘 +10，纵向在文字顶部再往上 40。
  中 = {x: 文.tx + 10, y: 文.ty - 40, 中x: 文.x, 中y: 文.ty - 40, 文: 文};
  return JSON.stringify(中);
})(%s)
"""


def 点底栏(g, 名, 打印=False):
    """点底部导航（世界/英雄/征战/仓库/商店/国家）。

    为什么单独写：这些按钮用 `node.event(CLICK)` 派发**没反应**（实测点仓库、
    点七日嘉年华都没用），必须按**文字节点的真实中心坐标**触摸才生效。
    返回 (成功, 说明)
    """
    import json
    import time
    import 精准点
    try:
        raw = g.eval(JS_底栏.strip() % json.dumps(名, ensure_ascii=False))
        d = raw if isinstance(raw, dict) else json.loads(raw)
    except Exception as e:
        return (False, str(e))
    if "x" not in d:
        return (False, d.get("err", "没找到"))
    import 认屏
    前 = 认屏.认(g)
    # 图标位置优先；不行再试文字中心（两者相差 ~36px，实测差别就是"能切/切不动"）
    候选 = [(d["x"], d["y"])]
    if "中x" in d:
        候选.append((d["中x"], d["中y"]))
    后 = 前
    for (cx, cy) in 候选:
        精准点.点舞台(g, cx, cy, 后等=1.0)
        time.sleep(0.6)
        后 = 认屏.认(g)
        if 后 != 前:
            d["x"], d["y"] = cx, cy
            break
    # ★ 不能信 点舞台 的返回值：页面一切换，回读 stage.mouseX 就失真了，
    #   会出现"实际点成功、函数却报 False"。用**页面名变了**当判据。
    ok = (后 != 前)
    if 打印:
        print("   [底栏] 「%s」(%d,%d)：%s → %s  %s"
              % (名, d["x"], d["y"], 前, 后, "✓" if ok else "·没变化"))
    return (ok, d)
