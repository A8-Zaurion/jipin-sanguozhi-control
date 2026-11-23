# -*- coding: utf-8 -*-
"""建筑：封地主城地图上的建筑，读状态 + 打开操作条 + 点按钮。

为什么要有这个模块（2026-10-28 20:30 实测）：
    封地主城的地图是"整页处理器"，格子(clickEntitys)在运行中是空的 → 任何按
    坐标的点击（CDP 触摸 / 鼠标 / 系统鼠标 / onClickHandler）都点不中建筑。
    但建筑本体是 topLayer 下一个个带 onClick() 的节点，里面挂着 entityBuild.model。
    直接调 节点.onClick() 就能打开「建筑操作条」，再用 JS 派发点「升级 / 可领取」
    就能进「建筑升级面板」。全程不需要坐标，也不受镜头位置影响。

建筑名/等级从 scene.bubbles 里取（建筑节点自己的 name_txt 读不到），
按坐标就近配对：建筑节点比名字气泡高约 45，横向同一列。

用法：
    import 建筑
    建筑.列(g)                      # [{名,级,可升级,可领取,x,y}]
    建筑.开(g, '铸币厂')             # 打开该建筑的操作条
    建筑.点(g, '升级')               # 点操作条上的按钮（JS 派发）
    建筑.升级(g, '铸币厂')           # 开操作条 + 点升级
"""
import json

# 建筑队列上限。
# 2026-10-28 23:07 之前是 1（只能同时施工一栋）；爵位页「调度」特性
# 「封地建筑队列+1」激活后变成 2，实测可同时施工辎重站 + 武馆。
队列上限 = 2

JS_列 = r"""
(function(){
  var L = window.frames[1].Laya;
  if (!L) return JSON.stringify({ok:false, err:"没有 Laya"});
  // 世界地图和封地地图都有 mapGrid+bubbles，必须挑"气泡里带 name_txt"的那个（只有封地有）
  var 容器=null;
  function 链可见(n){ var p=n,k=0; while(p&&k++<60){ if(p.visible===false) return false; p=p.parent; } return true; }
  function 有建筑气泡(n){
    try{
      var B=n.bubbles||[];
      for (var i=0;i<B.length;i++){ if(B[i] && B[i].name_txt) return true; }
    }catch(e){}
    return false;
  }
  function 找容器(n,d){ if(!n||d>40||容器) return;
    try{ if(n.mapGrid && n.bubbles && 链可见(n) && 有建筑气泡(n)){ 容器=n; return; } }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) 找容器(c[i],d+1);
  }
  找容器(L.stage,0);
  if(!容器) return JSON.stringify({ok:false, err:"当前页面不是封地地图（找不到带建筑气泡的地图容器）"});

  var 节点们=[];
  function walk(n,d){
    if(!n||d>45) return;
    try{ if(typeof n.onClick==='function' && n.entityBuild && d>=6) 节点们.push(n); }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0);

  function 子文(n,d){ var s=''; if(!n||d>4) return s;
    try{ if(typeof n.text==='string'&&n.text) s+=n.text+' '; }catch(e){}
    var c=n._childs||n.children;
    if(c) for(var i=0;i<c.length;i++) s+=子文(c[i],d+1);
    return s;
  }
  // 建筑展示气泡：带 name_txt / level_txt / up_img，名字和"可升级箭头"都在这里
  var B=容器.bubbles||[], 气=[];
  for (var i=0;i<B.length;i++){
    var b=B[i]; if(!b) continue;
    var 名='', 级='';
    try{ 名 = b.name_txt ? String(b.name_txt.text||'') : ''; }catch(e){}
    try{ 级 = b.level_txt ? String(b.level_txt.text||'') : ''; }catch(e){}
    if(!名 && !级) continue;
    var 可升=false, 有图标=false;
    try{ if(b.up_img){ 有图标=true; 可升 = b.up_img.visible!==false; } }catch(e){}
    var 可领=false;
    try{ 可领 = /可领取/.test(子文(b,0)); }catch(e){}
    气.push({x:Math.round(b.x||0), y:Math.round(b.y||0), 名:名, 级:级,
             可升级:可升, 有图标:有图标, 可领取:可领});
  }

  var out=[];
  for (var i=0;i<节点们.length;i++){
    var n=节点们[i];
    var nx=Math.round(n.x||0), ny=Math.round(n.y||0);
    // 标签气泡在建筑节点下方约 45~90
    var 最佳=null, 最短=1e9;
    for (var j=0;j<气.length;j++){
      var q=气[j];
      if (Math.abs(q.x-nx) > 30) continue;
      var dy=Math.abs(q.y-(ny+45));
      if (dy<130 && dy<最短){ 最短=dy; 最佳=q; }
    }
    var pt=null; try{ pt=n.localToGlobal(new L.Point(0,0)); }catch(e){}
    out.push({i:i,
      名: 最佳?最佳.名:'', 级: 最佳?最佳.级:'',
      可升级: !!(最佳&&最佳.可升级), 有升级图标: !!(最佳&&最佳.有图标),
      可领取: !!(最佳&&最佳.可领取),
      x: nx, y: ny, 屏x: pt?Math.round(pt.x):null, 屏y: pt?Math.round(pt.y):null});
  }
  window.__建筑 = 节点们;
  return JSON.stringify({ok:true, 建筑: out});
})()
"""

JS_开 = r"""
(function(i){
  var A = window.__建筑;
  if(!A) return JSON.stringify({ok:false, err:"还没扫描过，先调 建筑.列()"});
  var n = A[i];
  if(!n) return JSON.stringify({ok:false, err:"序号越界，一共 "+A.length+" 个"});
  try{
    n._enabled = true;
    n.onClick();
    return JSON.stringify({ok:true});
  }catch(e){
    return JSON.stringify({ok:false, err:String(e)});
  }
})(%d)
"""


def 列(g):
    """列出所有建筑。返回 dict：ok / 建筑[{i,名,级,可升级,可领取,x,y}]"""
    try:
        raw = g.eval(JS_列.strip())
        return raw if isinstance(raw, dict) else json.loads(raw)
    except Exception as e:
        return {"ok": False, "err": str(e)}


def 开(g, 名字=None, 序号=None, 坐标=None):
    """打开建筑操作条。返回 (成功, 说明dict)

    坐标=(x,y) 时按地图坐标精确定位，这是最可靠的方式 —— 同名建筑（比如 7 个冶炼厂）
    只能靠坐标区分，按"等级最高的那个"会升错房子。
    """
    d = 列(g)
    if not d.get("ok"):
        return (False, d)
    建筑 = d.get("建筑") or []
    if not 建筑:
        return (False, {"err": "当前页面没有建筑（可能不在封地主城）"})

    if 坐标:
        命中 = [o for o in 建筑
                if abs(o.get("x", 0) - 坐标[0]) <= 6 and abs(o.get("y", 0) - 坐标[1]) <= 6]
        if not 命中:
            return (False, {"err": "坐标 %s 上没有建筑" % (坐标,)})
        目标 = 命中[0]
    elif 序号 is None:
        if not 名字:
            return (False, {"err": "要么给名字，要么给序号/坐标"})
        命中 = [o for o in 建筑 if o.get("名") and 名字 in o["名"]]
        if not 命中:
            名单 = sorted({o["名"] for o in 建筑 if o.get("名")})
            return (False, {"err": "没找到「%s」，现有：%s" % (名字, "、".join(名单[:14]))})

        def 级数(o):
            try:
                return int("".join(ch for ch in (o.get("级") or "") if ch.isdigit()) or 0)
            except Exception:
                return 0
        命中.sort(key=级数, reverse=True)
        目标 = 命中[0]
    else:
        if 序号 >= len(建筑):
            return (False, {"err": "序号 %s 越界（共 %d 个）" % (序号, len(建筑))})
        目标 = 建筑[序号]

    try:
        raw = g.eval(JS_开 % 目标["i"])
        r = raw if isinstance(raw, dict) else json.loads(raw)
    except Exception as e:
        return (False, {"err": str(e)})
    r["建筑"] = {"名": 目标["名"], "级": 目标["级"],
                 "可升级": 目标["可升级"], "可领取": 目标["可领取"],
                 "屏x": 目标.get("屏x"), "屏y": 目标.get("屏y")}
    return (bool(r.get("ok")), r)


# ★ 升级图标的通用定位（2026-10-30 20:2x 实测钉死）
#   建筑点开后，操作条里的「升级」图标是一颗 66×66、**完全没有 text/label** 的纯事件节点
#   （cls=e，只有 mouseover/mousedown/click），所以任何"按文字找"的路子必然失败。
#   只有辎重站碰巧带文字才被 调.点字 点中，武馆/方士营/锯木厂/农庄全都找不到 —— 这就是
#   "能升级但升不动"的真因。
#
#   规律（锯木厂实测）：图标中心 = 建筑节点屏幕坐标 +(0, +64)，尺寸 66×66。
#   所以按"离 (屏x, 屏y+64) 最近的 66×66 可点节点"定位，与建筑种类/名称无关，通吃。
JS_升级图标 = r"""
(function(tx,ty){
  var L=window.frames[1].Laya, out=[];
  (function w(n,d){
    if(!n||d>45) return;
    try{
      var ev = n._events?Object.keys(n._events):[];
      if(ev.indexOf('click')>=0 && Math.abs(n.width-66)<=16 && Math.abs(n.height-66)<=16){
        var p=n.localToGlobal(new L.Point(0,0));
        out.push({x:Math.round(p.x),y:Math.round(p.y),w:Math.round(n.width),h:Math.round(n.height)});
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) w(c[i],d+1);
  })(L.stage,0);
  if(!out.length) return JSON.stringify(null);
  function d2(o){ var cx=o.x+o.w/2-tx, cy=o.y+o.h/2-ty; return cx*cx+cy*cy; }
  out.sort(function(a,b){ return d2(a)-d2(b); });
  var o=out[0]; o.距=Math.round(Math.sqrt(d2(o))); o.候选=out.length;
  return JSON.stringify(o);
})(%d,%d)
"""


def 升级图标位置(g, 屏x, 屏y):
    """定位这栋建筑操作条上的「升级」图标（66×66 无文字节点）。返回 dict 或 None"""
    try:
        raw = g.eval(JS_升级图标 % (int(屏x), int(屏y) + 64))
        o = raw if isinstance(raw, dict) else json.loads(raw)
    except Exception:
        return None
    if not o:
        return None
    # 距离太远说明根本没弹操作条 / 建筑不在屏幕上，不敢乱点
    if o.get("距", 999) > 110:
        return None
    return o


JS_点按钮 = r"""
(function(文字, 宽, 高, 允许隐藏){
  var L = window.frames[1].Laya, 可见中=null, 隐藏中=null, 可见数=0, 隐藏数=0;
  function 链可见(n){ var p=n,k=0; while(p&&k++<60){ if(p.visible===false) return false; p=p.parent; } return true; }
  function 真渲染(n){
    // "隐藏"的按钮里有一部分其实是真的（Laya 会把面板祖先设成 visible=false，
    // 但子节点照样渲染、照样响应）。用 alpha 和 _displayedInStage 兜底判断。
    try{ if(n._displayedInStage === false) return false; }catch(e){}
    var p=n,k=0;
    while(p&&k++<60){
      try{ if(p.alpha !== undefined && p.alpha <= 0.01) return false; }catch(e){}
      p=p.parent;
    }
    return true;
  }
  function 文(n,d){ var s=''; if(!n||d>4) return s;
    try{ if(typeof n.text==='string'&&n.text) s+=n.text+'|'; }catch(e){}
    var c=n._childs||n.children;
    if(c) for(var i=0;i<c.length;i++) s+=文(c[i],d+1);
    return s;
  }
  function walk(n,d){ if(!n||d>45) return;
    try{
      var ev=n._events?Object.keys(n._events):[];
      if(ev.indexOf('click')>=0){
        var ok = true;
        if(宽>0 && Math.round(n.width)!==宽) ok=false;
        if(高>0 && Math.round(n.height)!==高) ok=false;
        if(ok && 文(n,0).indexOf(文字)>=0){
          if(链可见(n)){ 可见中=n; 可见数++; }
          else if(允许隐藏 && 真渲染(n)){ 隐藏中=n; 隐藏数++; }
        }
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0);
  var 中 = 可见中 || 隐藏中;
  if(!中) return JSON.stringify({ok:false, err:"没有可点的按钮「"+文字+"」"+(允许隐藏?"":"（隐藏的不算）")});
  var ev=new L.Event(); ev.setTo(L.Event.CLICK, 中, 中);
  try{ 中.event(L.Event.CLICK, ev);
    return JSON.stringify({ok:true, 可见:!!可见中, 命中数:可见数+隐藏数});
  }catch(e){ return JSON.stringify({ok:false, err:String(e)}); }
})(%s,%d,%d,%s)
"""


def 点按钮(g, 文字, 宽=0, 高=0, 允许隐藏=True):
    """点按钮。**先用扫表精确匹配**（快 100 倍、不会点错），失败再退回 JS 派发。

    为什么改（左总 2026-10-28 22:45「太慢了，很多无效点击」）：
        老办法是"JS 里 indexOf 模糊找 + 事件派发"，找不到就白点一次，一次 1-2 秒。
        扫表是一次 8ms 拿回全页 105 个可点元素，在 Python 里精确匹配，
        然后点**那个节点自己的中心**——不会偏 45 像素，也不会点到"点了没反应"的假按钮。
    """
    import json
    import 扫表
    import 精准点

    o = 扫表.找(g, 文字,
                宽 if 宽 else None, 高 if 高 else None,
                只要可见=not 允许隐藏)
    if o:
        cx = o["x"] + o["w"] / 2.0
        cy = o["y"] + o["h"] / 2.0
        ok, r = 精准点.点舞台(g, cx, cy, 后等=0.8)
        return (ok, {"ok": ok, "方式": "扫表", "点": (round(cx), round(cy)),
                     "尺寸": (o["w"], o["h"]), "文": o["文"][:20]})

    # 兜底：老的 JS 事件派发（扫表里没有，可能是隐藏节点）
    try:
        raw = g.eval(JS_点按钮 % (json.dumps(文字, ensure_ascii=False), 宽, 高,
                                  "true" if 允许隐藏 else "false"))
        r = raw if isinstance(raw, dict) else json.loads(raw)
        r["方式"] = "事件派发"
        return (bool(r.get("ok")), r)
    except Exception as e:
        return (False, {"ok": False, "err": str(e)})

def _找时间钮(g):
    """找升级面板里"排队等时间"那个按钮（文字形如 5秒 / 40分 / 1时，金色，在右下角）

    为什么不写死坐标：面板位置会漂。今天「创建部队」按钮从 y=634 漂到 703、
    任务页签从 205 漂到 105 —— 这里同理，读真值才稳。
    """
    import json
    # ★ 2026-10-30 21:0x：真正能点的按钮是**文字的父节点**（200×60），
    #   文字自己只有 150×16。所以扫到「40分/3时52分」后要向上找那颗按钮祖先，
    #   点文字本身是点不动的（之前"点了时间按钮没反应"就是点的文字）。
    JS = r'''(function(){
      var L=window.frames[1].Laya,out=[];
      (function w(n,d){
        if(!n||d>45)return;
        try{
          var t=(typeof n.text==="string")?n.text:"";
          if(/^\d+\s*[秒分时]/.test(t)){
            // 向上找按钮祖先：宽≥150 且 高≥40（文字自己 150×16 不合格）
            var q=n,anc=null;
            for(var k=0;k<5&&q;k++){
              if((q.width||0)>=150 && (q.height||0)>=40){ anc=q; break; }
              q=q.parent;
            }
            var pt=(anc||n).localToGlobal(new L.Point(0,0));
            var bw=anc?Math.round(anc.width):Math.round(n.width||0);
            var bh=anc?Math.round(anc.height):Math.round(n.height||0);
            out.push({t:t,x:Math.round(pt.x),y:Math.round(pt.y),w:bw,h:bh,有祖:!!anc});
          }
        }catch(e){}
        var c=n._childs||n.children; if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);
      })(L.stage,0);
      return JSON.stringify(out);
    })()'''
    try:
        raw = g.eval(JS)
        a = raw if isinstance(raw, list) else (json.loads(raw) if raw else [])
    except Exception:
        return None
    if not a:
        return None
    # 只认真的按钮祖先（有祖=True 且尺寸像按钮）；同时对"在面板底部"的优先
    按钮 = [o for o in a if o.get("有祖") and 160 <= o["w"] <= 260 and 45 <= o["h"] <= 90]
    if not 按钮:
        # ★ 实测：真按钮是 200×60，位置几乎固定。向上找祖先容易命中 300×100 的背景容器，
        #   所以这里不再冒险用大容器，直接返回 None 交给 确认升级 的固定坐标兜底
        #   （右下 (490,802) = 排队时间；左下 (173,819) = 直接升级）。
        return None
    o = max(按钮, key=lambda t: t["y"])
    o["文"] = o.pop("t")
    return o


def 确认升级(g, 允许隐藏=True, 用元宝=False):
    """点升级面板里的确认按钮 —— 只走"排队等时间"那条，不花元宝。

    面板两种布局 + 按钮真实坐标（2026-10-28 22:45 真机实测钉死的）：

    ┌ 情况 A：升级时间短（农庄 5 秒）────────────────────────┐
    │  [ 直接升级 ]绿色·左              [ 5秒 ]金色·右        │
    │  左按钮框 (50,772) 200×60 → 中心 (150,802)             │
    │  ✅ 点左边 (173,819) 有效                               │
    └───────────────────────────────────────────────────────┘
    ┌ 情况 B：升级时间长（辎重站 1 小时）──────────────────┐
    │  [ 30 ]金色·左(元宝)              [ 1时 ]金色·右        │
    │  左按钮框 (50,772) 200×60   右按钮框 (390,772) 200×60   │
    │  ❌ 点左边 (150,802) **没反应**（实测点了面板直接关）    │
    │  ✅ 点右边 (490,802) 有效 → 出现「正在升级辎重站」       │
    └───────────────────────────────────────────────────────┘

    所以：有「直接升级」→ 点左 (173,819)；否则 → 点右 (490,802)。
    坐标不能写成 (445,819)，那个位置偏出按钮框，点了没反应。
    """
    import 认屏
    import 精准点
    字 = set(认屏.字面(g))

    # ★ 2026-10-30 21:0x 修正：以前这里会先点「升级<建筑名>」——那是**面板标题**不是按钮，
    #   点它命中全屏容器，纯无效动作（老Memory里就记着这条，代码没跟上）。
    #   直接找右下角那颗「40分 / 1时」时间按钮即可。

    # 读"时间按钮"的真实位置点它（排队等时间，不花元宝）
    try:
        import 调
        钮 = _找时间钮(g)
        if 钮:
            ok, r = 调.鼠标点(g, 钮["x"] + 钮["w"] // 2, 钮["y"] + 钮["h"] // 2, 后等=1.5)
            if ok:
                return (True, "时间按钮·真值(%s)" % 钮.get("文", ""), r)
    except Exception:
        pass

    # ★ 左总 2026-11-08 09:56 截图：新建建筑(0→1)那颗按钮写作「立刻升级」，
    #   连升第二级起才写「直接升级」。两个词都要认，否则会把新建当成"没有直升"。
    if any(("直接升级" in w) or ("立刻升级" in w) for w in 字):
        点 = (173, 819)
        说明 = "左边·直接升级/立刻升级"
    else:
        点 = (490, 802)
        说明 = "右边·1时/时间键"

    try:
        ok, r = 精准点.点舞台(g, 点[0], 点[1], 后等=1.5)
        if ok:
            return (True, 说明, r)
    except Exception:
        pass

    # 兜底：文字派发（只认明确的确认词）
    for 词, 宽, 高 in 确认候选:
        ok, r = 点按钮(g, 词, 宽, 高, 允许隐藏=允许隐藏)
        if ok:
            return (True, 词, r)
    return (False, None, {})


def 队列(g):
    """看建筑队列：返回 (正在升级的名字列表, 上限, 满没满)

    ★ 2026-10-28 23:07 起上限是 2 不是 1 ——
      爵位页「调度」特性「封地建筑队列+1」已激活（花 2500 功勋 + 32000 铜钱）。
      实测：辎重站施工中，又成功开了武馆 4→5，字面同时出现两条「正在升级」。

    以前一看到"正在升级"就整轮跳过，等于白白浪费掉第二条队列。
    """
    import 认屏
    字 = 认屏.字面(g)
    在升 = sorted({w.replace("正在升级", "").strip()
                   for w in 字 if "正在升级" in w and w.strip() != "正在升级"})
    return (在升, 队列上限, len(在升) >= 队列上限)


def _重读坐标(g, 建):
    """开() 之后重新读这栋建筑的**真实**屏幕坐标（镜头已经跟过来了）。

    为什么要重读（2026-11-07 17:1x 实测）：
        开() 的语义是"把这栋建筑移到屏幕中间"，所以**开之前的坐标全部作废**。
        冶炼厂实测：开前 屏(-21,829) → 开后 屏(320,558)。
        拿旧坐标去框操作条，必然框不到 → 后续全错。

    匹配策略：同 名（+同 级）的候选里，取**最接近屏幕中心 (320,558)** 的那一栋。
    这条判据与序号无关，不怕序号漂移（坑 TOP3 说的就是序号会变）。
    返回 {屏x,屏y,级} 或 None。
    """
    try:
        d = 列(g) or {}
        名, 级 = 建.get("名"), 建.get("级")
        候 = [o for o in (d.get("建筑") or [])
              if o.get("名") == 名 and o.get("屏x") is not None
              and (not 级 or o.get("级") == 级)]
        if not 候:
            return None
        return min(候, key=lambda o: abs(o["屏x"] - 320) + abs((o.get("屏y") or 0) - 558))
    except Exception:
        return None


def _视野闸(建):
    """在不在可视区。返回 (ok, 说明)。

    只做**粗筛**（真判据永远是"点完有没有正反馈"），范围放到 15~625 / 70~1010，
    留出边缘余量，避免把"勉强看得到"的也拦掉。
    """
    try:
        x, y = int(建.get("屏x") or 0), int(建.get("屏y") or 0)
    except Exception:
        return (True, "")
    if 15 <= x <= 625 and 70 <= y <= 1010:
        return (True, "")
    return (False, "「%s」不在视野内(%d,%d)" % (建.get("名"), x, y))


def _等面板(g, 名, 最多=6.0):
    """等升级面板画出来。返回 (是否出来, 面板字集合, 类型)。

    类型：
        '正常' —— 有「消耗」/「立刻升级」/「直接升级」/「升级<这栋名>」，可以继续点确认
        '前置' —— 出现「前往」+「达到…级」，= 前置不足（多半是官邸等级不够）
        None   —— 没等到

    为什么不再只用 等.出现("消耗")：冶炼厂 18→19 这种被官邸卡住的面板里**没有「消耗」**，
    只有条件行，老判据会把它误判成"面板没打开"，白白重试。
    """
    import time
    import 认屏

    截止 = time.time() + 最多
    while True:
        L = set(认屏.字面(g))
        # ★ 2026-11-07 17:2x 左总（截图）：「没有空闲的升级队列」= 队列已满，这一支到头了。
        #   弹这个的时候面板根本不会打开，继续等下去纯浪费时间。
        if any("没有空闲的升级队列" in w for w in L):
            return (True, L, "队列满")
        条件行 = [w for w in L if ("达到" in w and ("等级" in w or "级" in w))]
        有前往 = any(w.strip() == "前往" for w in L)
        if 条件行 and 有前往:
            return (True, L, "前置")
        if (any(("立刻升级" in w) or ("直接升级" in w) for w in L)
                or any(w.strip() == "消耗" for w in L)
                or (名 and any(("升级" + 名) in w for w in L))):
            return (True, L, "正常")
        if time.time() >= 截止:
            return (False, L, None)
        time.sleep(0.3)


def 升级建筑(g, 名字=None, 序号=None, 打印=True, 坐标=None):
    """完整升级一条建筑：开菜单 → 点升级图标(66x66) → 点立刻升级(160x60)。

    返回 (成功, 说明dict)
    """
    import time

    def 说(t):
        if 打印:
            print("   " + t)

    # ★ 先清场：残留的「升级<某建筑>」浮层会盖住地图、拦住建筑 click，
    #   表现就是"点了建筑没反应 / 点了升级图标不弹面板"（2026-10-30 20:4x 栽在这）
    try:
        import 探
        _okc, _msgc = 探.清场(g)
        说("清场：%s" % _msgc)
        if not _okc:
            return (False, {"err": "有浮层关不掉，不敢继续点（会白点）", "细节": _msgc})
    except Exception as _e:
        说("清场跳过：%s" % _e)

    ok, r = 开(g, 名字, 序号, 坐标)
    if not ok:
        return (False, r)
    建 = r.get("建筑") or {}
    import 认屏
    说("打开「%s %s」" % (建.get("名"), 建.get("级")))
    # ★ 等视角把该建筑移到屏幕中央（实测要 1.5~2s）。等短了会点到上一栋建筑的
    #   残留操作条 / 屏幕外的旧节点，表现就是"点了升级图标没反应"（2026-10-30 21:0x 栽过）
    time.sleep(1.9)

    # ★★★ 2026-11-07 17:1x 决定性修正：开() **会把镜头移过去**，开之前读到的坐标全部作废。
    #   实测 冶炼厂：开前 屏y=829 → 开后 屏y=558，差 271 像素。
    #   老代码拿旧 屏y 去框操作条 → 一个按钮都框不到 → 退回 点字("升级")
    #   → 命中底部章节任务条「升级 官邸 到 9 级」→ 弹出「章节任务面板」
    #   → 回头判"升级面板没打开"。台账里那 7 次失败全是这一条链。
    #   现在：先重读真坐标，再用真坐标做视野闸和几何兜底。
    真 = _重读坐标(g, 建)
    if 真:
        建["屏x"], 建["屏y"] = 真.get("屏x"), 真.get("屏y")
    在视野, 视野说 = _视野闸(建)
    if not 在视野:
        return (False, {"err": 视野说 + "，先不动它", "不在视野": True})

    ok2, r2 = 点升级图标(g, 后等=1.6, 屏y=建.get("屏y"), 屏x=建.get("屏x"))
    if not ok2:
        return (False, {"err": "菜单里没出现「升级」图标（可能已满级/条件不足）", "细节": r2})
    说("点了升级按钮（%s）" % r2.get("方式"))

    名 = 建.get("名") or ""
    # ★ 面板要 5 秒左右才画出来。三级补救，从便宜到贵：
    #   ① 原地再点一次同一颗按钮（面板经常被吞一次，成本 1.6s）
    #   ② 关掉整栋重开一次（成本 ~8s）
    #   ③ 都不行 → 如实报失败，拉黑交给上层
    面板ok, 面板字, 类型 = _等面板(g, 名, 最多=4.0)
    if not 面板ok:
        # 🔴 2026-11-10 21:4x 左总当场质疑「你为啥又开始重复点击了？奖励、正反馈机制跑哪里去了」
        #   旧版三级补救（原地再点一次 → 关掉整栋重开再点一次）真机白跑 27 秒，
        #   日志就是「面板没弹 → 原地再点一次 → 还不弹 → 关掉整栋重开」三连击。
        #   正反馈铁律：**面板没弹就是没成。最多重试一次；还不弹立刻停手、如实报失败**，
        #   不许关掉整栋再点第三次，也不许换目标接着试。
        说("面板没弹 → 重试一次（只此一次）")
        ok2, r2 = 点升级图标(g, 后等=1.6, 屏y=建.get("屏y"), 屏x=建.get("屏x"))
        if ok2:
            面板ok, 面板字, 类型 = _等面板(g, 名, 最多=4.0)
        if not 面板ok:
            return (False, {"err": "升级面板没弹（已重试 1 次，按铁律停手不重复点）",
                            "页": 认屏.认(g)})

    # ★ 2026-11-07 17:2x 左总（截图）：「没有空闲的升级队列」→ 建筑这一支到此结束，
    #   不是这栋建筑的问题，别拉黑、别重试、别换目标。
    if 类型 == "队列满":
        return (False, {"err": "没有空闲的升级队列（队列已满）", "队列满": True,
                        "页": 认屏.认(g)})

    # ★ 2026-11-04 19:4x：面板里出现「官邸等级达到11级 / 前往」= **前置没满足**
    #   （冶炼厂 18→19 就是这样：气泡上有绿箭头，但被官邸等级卡住）→ 判不可升级，别再点。
    if 类型 == "前置":
        条件行 = [w for w in 面板字 if ("达到" in w and ("等级" in w or "级" in w))]
        return (False, {"err": "前置条件未满足：%s" % (条件行[0][:24] if 条件行 else "?"),
                        "不可升级": True, "前置": True, "页": 认屏.认(g)})

    # ★ 2026-10-31 顺序对调：**先引擎派发，再鼠标点**。
    #   原因：确认升级 里那条鼠标点时间钮会"返回成功但什么也没发生"
    #   （官邸 4时按钮：鼠标点 (490,808) 面板零变化；引擎 event('click') 立刻出现「正在升级官邸」），
    #   先鼠标点就会拿到假成功、白白失败一轮。
    ok3, r3 = 点时间钮(g)
    用的词 = "时间钮·引擎派发"
    if not ok3:
        ok3, 用的词, r3 = 确认升级(g)
    if not ok3:
        return (False, {"err": "升级面板里没找到确认按钮（试过 引擎派发/鼠标点/立刻升级）", "细节": r3})
    说("点了「%s」" % 用的词)
    import 等 as _等
    _等.出现(g, "正在升级", 最多=2.2)

    页 = 认屏.认(g)
    后字 = set(认屏.字面(g))
    # 真判据（两条都要满足）：
    #   1. 面板上的「立刻升级」消失（变成"正在升级X + 加速"）
    #   2. 出现了「正在升级<这栋楼的名字>」——地图标签会写这个，只在这栋真的开工后出现
    if any(("正在升级" + 名) in w for w in 后字):
        # ★ 2026-11-04：升级成功会弹一整屏「升级成功 冶炼厂 7→8」，
        #   不关掉的话后面每次点击都被它吃掉（左总：会多点击一次、像在重复点）。
        try:
            import 探 as _探
            _探.关弹层(g)
        except Exception:
            pass
        return (True, {"结果": "已开始升级", "页": 页})
    return (False, {"结果": "点了但没看到升级开始的证据（不记成功）", "页": 页})


def 升级全部(g, 打印=True, 最多=8, 连败上限=2):
    """把所有能升级的建筑挨个升一遍，**每一步都过正反馈闸门**。返回 (成功数, 明细)

    闸门（左总 2026-10-28 21:22 要求）：
        每栋升级前取状态快照，升完再取一次。只有"建筑等级上涨"或"出现正在升级X"
        才算成功。什么都没变 → 判为无效动作，记进台账；同一栋连续无效 2 次以后
        直接跳过，不再浪费动作。

    其它纪律：
        · 同一栋只试一次（按 名字+等级+地图坐标 认）
        · 「菜单里没出现升级图标」= 这栋本身不能升 → 跳过，不算失败
        · 连续 2 次「连面板都打不开」才停手
    """
    import time
    import 反馈

    # 队列满了才跳过；还有空位就继续升（2026-10-28 23:07 队列上限 1→2）
    在升, 上限, 满 = [], 队列上限, False
    try:
        在升, 上限, 满 = 队列(g)
        if 满:
            if 打印:
                print("   · 队列满了（%d/%d：%s），这轮跳过"
                      % (len(在升), 上限, "、".join(在升)))
            return 0, []
        if 在升 and 打印:
            print("   · 队列还有空位（%d/%d 在施工：%s），继续升"
                  % (len(在升), 上限, "、".join(在升)))
        # 队列有空位 → 之前"因队列满而无效"的记录作废，可以重试
        清掉 = 反馈.清前缀("升级")
        if 清掉 and 打印:
            print("   （队列有空位，清掉 %d 条旧的无效记录，可以重试）" % 清掉)
    except Exception:
        pass

    明细 = []
    成功 = 0
    试过 = set()
    不能升 = set()
    真失败 = 0

    for _ in range(最多):
        # 正在施工的那栋跳过 —— 它没有「升级」图标，点了只会白跑一趟
        在升, 上限, 满 = 队列(g)
        if 满:
            if 打印:
                print("   · 队列满了（%s），收手" % "、".join(在升))
            break
        d = 列(g)
        if not d.get("ok"):
            break
        候选 = [o for o in (d.get("建筑") or [])
                if o.get("可升级") and o.get("名")
                and o["名"] not in set(在升)]
        候选 = [o for o in 候选
                if (o["名"], o["级"], o["x"], o["y"]) not in 试过
                and (o["名"], o["级"]) not in 不能升]
        if not 候选:
            if 打印:
                print("   没有可以尝试的建筑了")
            break

        def 级数(o):
            try:
                return int("".join(ch for ch in (o.get("级") or "") if ch.isdigit()) or 0)
            except Exception:
                return 0
        候选.sort(key=级数)
        目标 = 候选[0]
        试过.add((目标["名"], 目标["级"], 目标["x"], 目标["y"]))
        动作名 = "升级%s%s@%d,%d" % (目标["名"], 目标["级"], 目标["x"], 目标["y"])

        def 干(目标=目标):
            return 升级建筑(g, 坐标=(目标["x"], 目标["y"]), 打印=打印)

        # 先探一次"这栋楼有没有升级按钮"，避免把"本身不能升"记成无效动作
        # ★ 2026-10-28 23:00：开建筑 / 点图标 / 点确认 三步各自留一张图，
        #   老板（AI）事后能一张张看"到底哪一步点空了"。
        import 监督 as _监督
        ok0, r0 = _监督.步(g, "开:" + 目标["名"],
                           lambda: 开(g, 坐标=(目标["x"], 目标["y"])),
                           后等=0.9, 图=True)
        if ok0:
            ok图标, _ = _监督.步(g, "点升级图标:" + 目标["名"],
                                lambda: 点按钮(g, "升级", 66, 66, 允许隐藏=True),
                                后等=1.0, 图=True)
            if not ok图标:
                不能升.add((目标["名"], 目标["级"]))
                if 打印:
                    print("   · %s %s 这栋没有升级入口，跳过" % (目标["名"], 目标["级"]))
                continue
            面板字 = set(__import__("认屏").字面(g))
            有面板 = (any(("立刻升级" in w) or ("直接升级" in w) for w in 面板字)
                      or any(w.strip() == "消耗" for w in 面板字)
                      or any(("升级" + 目标["名"]) in w for w in 面板字))
            if 有面板:
                def 干确认():
                    okc, 词c, rc = 确认升级(g, 允许隐藏=True)
                    return (okc, {"按钮": 词c})
                ok3, r3, 有反馈 = 反馈.做(
                    g, 动作名,
                    lambda: _监督.步(g, "点确认:" + 目标["名"], 干确认,
                                     后等=0.4, 图=True),
                    打印=打印)
                if 有反馈:
                    成功 += 1
                    真失败 = 0
                    明细.append("%s %s" % (目标["名"], 目标["级"]))
                    continue
                else:
                    真失败 += 1
                    if 打印:
                        print("   → %s %s 没有正反馈，记一次失败（%d/%d）"
                              % (目标["名"], 目标["级"], 真失败, 连败上限))
                    if 真失败 >= 连败上限:
                        if 打印:
                            print("   连续 %d 次没有正反馈，停手（再点也是白点）" % 真失败)
                        break
            else:
                真失败 += 1
                if 打印:
                    print("   ✗ %s %s 升级面板没打开" % (目标["名"], 目标["级"]))
                if 真失败 >= 连败上限:
                    if 打印:
                        print("   连续 %d 次打不开面板，停手" % 真失败)
                    break
        time.sleep(0.6)

    # 收尾：把可能留在屏幕上的升级面板点空白关掉，别让下一个动作踩到它
    try:
        import 认屏
        if 认屏.认(g) == "建筑升级面板":
            import 精准点
            精准点.点舞台(g, 320, 150)
            time.sleep(0.6)
    except Exception:
        pass

    return 成功, 明细


def 点(g, 按钮):
    """在已打开的操作条/面板上点按钮（JS 事件派发，不用坐标）。返回 dict。"""
    import 点字
    return 点字.JS点(g, 按钮)


def 列可升级(g):
    d = 列(g)
    if not d.get("ok"):
        return []
    return [o for o in (d.get("建筑") or []) if o.get("可升级")]


def 主():
    import sys
    import 服
    import 认屏
    g = 服.接()
    print("当前页面：%s" % 认屏.认(g))
    if len(sys.argv) >= 3 and sys.argv[1] in ("开", "升级"):
        ok, r = (开(g, sys.argv[2]) if sys.argv[1] == "开" else 升级建筑(g, sys.argv[2]))
        print("%s「%s」ok=%s %s" % (sys.argv[1], sys.argv[2], ok,
                                   json.dumps(r, ensure_ascii=False)))
        print("现在：%s" % 认屏.认(g))
        return 0
    if len(sys.argv) >= 2 and sys.argv[1] == "全升":
        n, 明细 = 升级全部(g)
        print("升级成功 %d 个：%s" % (n, 明细))
        return 0
    d = 列(g)
    if not d.get("ok"):
        print("列建筑失败：%s" % d.get("err"))
        return 1
    建筑 = [o for o in (d.get("建筑") or []) if o.get("名")]
    print("有名字的建筑 %d 个：" % len(建筑))
    for o in 建筑:
        print("  [%2d] %-8s %-4s 可升级=%-5s 可领取=%-5s 地图(%5d,%5d)"
              % (o["i"], o["名"][:8], o["级"], o["可升级"], o["可领取"], o["x"], o["y"]))
    print("小计：可升级 %d 个，可领取 %d 个"
          % (sum(1 for o in 建筑 if o.get("可升级")),
             sum(1 for o in 建筑 if o.get("可领取"))))
    return 0


def 训练兵(g, 兵营="步兵营", 打印=True):
    """在某个兵营里训练一批兵。返回 (成功, 明细)

    招式（2026-10-30 夜实测，硬证据「正在训练步兵」）：
        清场 → 开兵营（视角自动居中）→ 点「训练」66×66 → 面板默认数量已够
        → 点右下角那颗时间按钮（40分/19分9秒…）→ 队列出现「正在训练X」

    坑：
        · 「训练」按钮有时 调.点字 会命中 640×1119 全屏容器（父链可点判据失效），
          所以失败就按兵营居中后的固定坐标 (320,634) 点——实测就是中间那颗「训练」。
        · 兵营居中位置固定 (320,560)，三颗按钮在下方一行：升级 / 训练 / 研究。
    """
    import time
    import 调
    import 探
    import 认屏
    import 验

    def 说(t):
        if 打印:
            print("   " + t)

    # ★ 2026-10-30 23:2x：**已经在封地就不要清场**。
    #   实测在封地图上调 探.清场（哪怕它返回"已干净"）也会让页面切走 ——
    #   `Dialog.closeAll()` 会把封地场景一起关掉，后面的 开() 就报"不是封地地图"。
    if not (列(g) or {}).get("ok"):
        okc, msgc = 探.清场(g)
        说("清场：%s" % msgc)
        if not okc:
            return (False, {"err": "有浮层关不掉", "细节": msgc})
        # 回封地：只点底栏图标，不再清场
        import 调 as _调2
        for _i in range(3):
            if (列(g) or {}).get("ok"):
                break
            _调2.鼠标点(g, 38, 128, 后等=1.0)
            if (列(g) or {}).get("ok"):
                break
            _调2.鼠标点(g, 44, 1068, 后等=1.5)
            time.sleep(0.8)
        if not (列(g) or {}).get("ok"):
            return (False, {"err": "回不到封地主城"})

    # 不再点"空地"清操作条 —— 实测 (320,250) 这个位置会误开上面的东西，
    # 直接把页面带走，后面 开() 就报"不是封地地图"。开建筑本身会替换掉上一条操作条。

    ok, r = 开(g, 名字=兵营)
    if not ok:
        return (False, {"err": "打不开「%s」" % 兵营, "细节": r})
    说("打开「%s %s」" % (r["建筑"].get("名"), r["建筑"].get("级")))
    time.sleep(1.9)   # 等视角把这个兵营移到屏幕中央（实测要 1.9s，短了会点到残留节点）

    # ★ 兵营居中后操作条固定三颗 66×66（2026-10-30 22:5x 逐颗实测）：
    #     左 (218,590)=升级   中 (287,601)=训练   右 (356,590)=研究
    #   但视角偶发没完全居中，写死 (320,634) 会点空 → 改成扫真实位置再点。
    目标 = (320, 634)
    try:
        _raw = g.eval(JS_升级图标 % (320, 570))
        _o = _raw if isinstance(_raw, dict) else json.loads(_raw) if _raw else None
        if _o and _o.get("距", 999) <= 90:
            目标 = (_o["x"] + _o["w"] // 2, _o["y"] + _o["h"] // 2)
            说("扫到训练按钮真实位置 (%d,%d)" % 目标)
    except Exception:
        pass
    调.鼠标点(g, 目标[0], 目标[1], 后等=1.8)
    time.sleep(1.1)

    字 = set(认屏.字面(g))
    if not any(("选择训练数量" in w) or ("兵种属性" in w) for w in 字):
        return (False, {"err": "训练面板没打开（可能点成了升级/研究）", "页": 认屏.认(g)})
    说("训练面板已开")

    钮 = _找时间钮(g)
    if 钮:
        说("时间按钮：%s (%d,%d)" % (钮.get("文"), 钮["x"], 钮["y"]))
        调.鼠标点(g, 钮["x"] + 钮["w"] // 2, 钮["y"] + 钮["h"] // 2, 后等=1.6)
    else:
        # ★ 通用兜底：升级/训练面板的「排队时间」按钮位置几乎固定 —— 右下 200×60，
        #   中心 (490,802~817)（2026-10-30 21:1x 实测两次都点这个才成）。
        说("时间按钮没扫到，用固定坐标 (490,812)")
        调.鼠标点(g, 490, 812, 后等=1.6)
    time.sleep(1.2)

    后字 = set(认屏.字面(g))
    if any(("正在训练" in w) for w in 后字):
        return (True, {"结果": "已开始训练", "兵营": 兵营})
    return (False, {"结果": "点了时间按钮但没看到「正在训练X」", "页": 认屏.认(g)})


def 加速训练(g, 兵营="方士营", 打印=True, 最多=4):
    """把某个兵营正在进行的训练用道具加速到完成。返回 (成功, 明细)

    ★ 2026-10-30 22:0x 实测（左总"只要能加速的就随便用"）：
        建筑操作条 → 点「加速」(252,598) 66×66，中心 (285,631)
        → 弹「训练加速」面板 → 点右下「使用」(496,750)
        → 1 个道具减约 20 分钟，13 分钟的训练点一次就清零。

    ⚠ 安全边界：面板**底部左边那个带元宝图标的「N」绝不能点**（那是花元宝），
      只点右下「使用」——它消耗的是白银募令/黄金沙漏这类道具。

    坑：点 (285,631) 偶发不开面板，要点第二次（所以循环里重试）。
    """
    import time
    import 调
    import 认屏

    def 说(t):
        if 打印:
            print("   " + t)

    ok, r = 开(g, 名字=兵营)
    if not ok:
        return (False, {"err": "打不开「%s」" % 兵营, "细节": r})
    time.sleep(1.9)

    面板开了 = False
    for _ in range(3):
        调.鼠标点(g, 285, 631, 后等=1.4)
        time.sleep(0.7)
        if any("训练加速" in w for w in 认屏.字面(g)):
            面板开了 = True
            break
    说("训练加速面板：%s" % 面板开了)
    if not 面板开了:
        return (False, {"err": "加速面板没打开（可能这栋没在训练）"})

    用了几次 = 0
    for i in range(最多):
        if not any("使用" in w for w in 认屏.字面(g)):
            break
        调.鼠标点(g, 496, 750, 后等=1.5)
        time.sleep(1.0)
        用了几次 += 1
        还在训 = any(("正在训练") in w for w in 认屏.字面(g))
        说("第%d次使用 → 还在训练=%s" % (i + 1, 还在训))
        if not 还在训:
            break
    return (True, {"用了次数": 用了几次})


def 加速建设(g, 打印=False):
    """在「升级XXX」面板里加速建设。**免费优先，其次道具**。

    ★ 实测（2026-10-30 23:4x，左总亲自指出的正解）：
      面板底部有两个按钮，位置不同、代价不同：
        「免费加速」(240,720) 160×60 中心 **(320,750)** —— 免费，一次约减 30 分钟，优先用它
        「使用」    (416,720) 160×60 中心 **(496,750)** —— 消耗沙漏/募令，一次约减 10 分钟
      之前只点「使用」，一次只减 10 分钟，白烧道具。**免费加速点一次就把 25 分钟的辎重站直接建完**。

    ★ 纪律：扫不到按钮就立刻停，绝不按坐标盲点（盲点 = 无效点击）。
    返回 (ok, 说明)。
    """
    import time
    import json
    import 认屏
    import 调

    def 时间():
        L = 认屏.字面(g)
        return [w for w in L if (("分" in w and "秒" in w) or ("时" in w and "分" in w))]

    记 = {"免费": 0, "道具": 0, "时间前": 时间()}
    for 轮 in range(6):
        免费 = [o for o in _扫钮(g, "免费加速") if o["anc"] and not o["灰"]]
        if 免费:
            o = 免费[0]
            调.鼠标点(g, o["ax"] + o["aw"] // 2, o["ay"] + o["ah"] // 2, 后等=1.6)
            time.sleep(1.2)
            记["免费"] += 1
            if 打印:
                print("   [加速] 免费加速×%d → %s" % (记["免费"], 时间()[:2]))
            continue
        道具 = [o for o in _扫钮(g, "使用") if o["anc"] and not o["灰"]]
        if 道具:
            o = 道具[0]
            调.鼠标点(g, o["ax"] + o["aw"] // 2, o["ay"] + o["ah"] // 2, 后等=1.5)
            time.sleep(1.0)
            记["道具"] += 1
            if 打印:
                print("   [加速] 道具使用×%d → %s" % (记["道具"], 时间()[:2]))
            continue
        if 打印:
            print("   [加速] 没有可用加速按钮了（免费%d 道具%d）" % (记["免费"], 记["道具"]))
        break
    记["时间后"] = 时间()
    记["ok"] = (记["免费"] + 记["道具"]) > 0
    return (记["ok"], 记)


def 加速队列项(g, 行=0, 打印=False):
    """在「升级官邸」面板里按行加速队列建设。免费优先。

    ★ 关键区别（2026-10-30 23:5x 实测，别再搞错）：
      · 官邸升级面板里每行一个「加速」按钮：(503,522)=第1行 / (503,592)=第2行，各 100×45。
        点它 → 打开**该建筑**的加速面板 → 点「免费加速」→ 一次减约 30 分钟
        （实测：辎重站 25分52秒 一次免费加速直接建完）。
      · 建筑操作条上的「加速」图标 (287,741) 66×66 **不要用来做队列加速**：
        它打开的面板默认选中队列第 1 项，减的是别人；实测连点 5 次每次只减 6 秒，
        等于白点（那就是"无效点击"）。
    行号从 0 开始。返回 (ok, 记)。
    """
    import time
    import 认屏
    import 调

    坐标 = {0: (553, 544), 1: (553, 614), 2: (553, 684)}
    记 = {"行": 行, "前": None, "后": None, "免费次数": 0}
    ok, 说 = 升级官邸面板(g, 打印=打印)
    if not ok:
        return (False, {"err": "官邸升级面板打不开", "细节": 说})

    def 时间():
        L = 认屏.字面(g)
        return [w for w in L if ("分" in w and "秒" in w) or ("时" in w and "分" in w)]

    记["前"] = 时间()
    if 行 not in 坐标:
        return (False, {"err": "行号超范围（面板最多 3 行）"})
    调.鼠标点(g, 坐标[行][0], 坐标[行][1], 后等=1.8)
    time.sleep(1.2)
    for i in range(3):
        免 = [o for o in _扫钮(g, "免费加速") if o["anc"] and not o["灰"]]
        if not 免:
            break
        o = 免[0]
        调.鼠标点(g, o["ax"] + o["aw"] // 2, o["ay"] + o["ah"] // 2, 后等=1.8)
        time.sleep(1.4)
        记["免费次数"] += 1
        if 打印:
            print("   [加速队列] 第%d行 免费加速×%d" % (行 + 1, 记["免费次数"]))
    记["后"] = 时间()
    记["队列"] = 队列(g)
    记["ok"] = (记["免费次数"] > 0) or (记["前"] != 记["后"])
    return (记["ok"], 记)


def 点升级图标(g, 后等=1.6, 屏y=None, 屏x=None):
    """点建筑操作条上那颗「升级」按钮，返回 (ok, 说明)。

    ★★ 2026-11-07 17:1x 重写（左总给出决定性线索：**气泡上绿色↑ = 可升级**）

    实测真因（三条，缺一条都解释不了台账那 7 次失败）：
      ① 操作条那颗 66×66 按钮**自带文字「升级」**（贴图 later/home_04.png），
         老实现却完全不看文字，只按"y 区间里最左那颗"猜；
      ② 那个 y 区间用的是 **开建筑之前** 的旧屏y —— 开() 会把镜头移过去，
         旧坐标直接作废（实测 冶炼厂 开前 y=829、开后 y=558，差 271 像素）；
      ③ 猜空以后退回 点字("升级")，而底部章节任务条正好写着「升级 官邸 到 9 级」，
         于是"点升级"点出了「章节任务面板」→ 面板当然打不开。

    现在三级顺序，越靠前越硬：
      ① 扫表按 **文字「升级」+ 66×66** 精确找（按钮自带文字，与坐标无关）
      ② 几何：按**重读后的真坐标**取操作条那一排最左那颗
      ③ 坐标兜底 (屏x, 屏y+62)
    已删除 点字("升级") 兜底 —— 它只会命中底部任务条，纯害。
    """
    import 扫表
    import 精准点
    import 调

    # ① 文字精确匹配（最稳，不依赖任何坐标）
    try:
        o = 扫表.找(g, "升级", 66, 66)
        if o:
            cx, cy = o["x"] + o["w"] / 2.0, o["y"] + o["h"] / 2.0
            ok, r = 精准点.点舞台(g, cx, cy, 后等=后等)
            if ok:
                return (True, {"方式": "扫表·文字升级66x66",
                               "点": (round(cx), round(cy)), "文": (o["文"] or "")[:12]})
    except Exception:
        pass

    # ② 几何：操作条那一排（真坐标下方 10~120），最左那颗
    try:
        by = int(屏y) if 屏y else 560
        排 = [(x["x"], x["y"], x["w"], x["h"]) for x in 扫表.扫(g)
              if x["显"] and 55 <= (x["w"] or 0) <= 85 and 55 <= (x["h"] or 0) <= 85
              and (by + 10) <= (x["y"] + x["h"] // 2) <= (by + 120)]
        if 排:
            t = min(排, key=lambda c: c[0])
            ok, r = 精准点.点舞台(g, t[0] + t[2] / 2.0, t[1] + t[3] / 2.0, 后等=后等)
            if ok:
                return (True, {"方式": "几何·操作条最左",
                               "点": (t[0] + t[2] // 2, t[1] + t[3] // 2)})
    except Exception:
        pass

    # ③ 坐标兜底（只兜坐标，不再用文字派发）
    if 屏y:
        try:
            ok, d = 调.鼠标点(g, int(屏x) if 屏x else 320, int(屏y) + 62, 后等=后等)
            if ok:
                return (True, {"方式": "坐标(屏x,屏y+62)", "细节": d})
        except Exception:
            pass
    return (False, {"err": "找不到操作条上的「升级」按钮（文字与几何都没命中）"})


def 升级官邸面板(g, 打印=False):
    """打开「升级官邸」面板（开官邸 → 点升级）。返回 (ok, 说明)

    面板里有用的东西（实测）：
      「加速」两行按钮 (503,522) / (503,592)，各 100×45，中心 (553,544) / (553,614)
      条件行文字：任意冶炼厂等级达到7级 / 任意锯木厂等级达到7级
      消耗：72000 / 96000 / 56000
    """
    import time
    import 调
    import 认屏
    ok, r = 开(g, 名字="官邸")
    if not ok:
        return (False, "开不了官邸：%s" % r)
    time.sleep(1.9)
    ok2, d2 = 点升级图标(g, 后等=1.6)
    time.sleep(1.2)
    L = 认屏.字面(g)
    ok3 = any("升级官邸" in w for w in L) or any("任意" in w and "等级达到" in w for w in L)
    if 打印:
        print("   [官邸] 面板打开=%s 条件=%s" % (ok3, [w for w in L if "等级达到" in w][:2]))
    return (ok3, {"面板打开": ok3, "条件": [w for w in L if "等级达到" in w]})


def _扫钮(g, 文字):
    """通用：扫某个文字的按钮实例（含灰态）"""
    import json
    JS = r'''(function(want){
      var L=window.frames[1].Laya,o=[];
      (function w(n,d){
        if(!n||d>45)return;
        try{
          var t=(typeof n.text==="string")?n.text:"";
          var lb=(typeof n.label==="string")?n.label:"";
          if((t||lb)===want){
            var q=n,anc=null,灰=false;
            for(var k=0;k<6&&q;k++){
              try{if(q.gray===true||q.disabled===true)灰=true;}catch(e){}
              var ev=q._events?Object.keys(q._events):[];
              if(anc===null&&ev.indexOf('click')>=0&&q.width>=40){anc=q;}
              q=q.parent;
            }
            if(anc){var a=anc.localToGlobal(new L.Point(0,0));
              o.push({ax:Math.round(a.x),ay:Math.round(a.y),aw:Math.round(anc.width),ah:Math.round(anc.height),灰:灰,anc:true});}
          }
        }catch(e){}
        var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) w(c[i],d+1);
      })(L.stage,0);
      return JSON.stringify(o);
    })'''
    r = g.eval(JS + "(" + json.dumps(文字, ensure_ascii=False) + ")")
    return r if isinstance(r, list) else (json.loads(r) if r else [])


JS_引擎点 = r"""(function(want){
  var L=window.frames[1].Laya,hit=null;
  (function w(n,d){
    if(!n||d>50||hit)return;
    try{
      var t=(typeof n.text==='string')?n.text:'';
      if(t===want){
        var q=n,anc=null;
        for(var k=0;k<6&&q;k++){
          var ev=q._events?Object.keys(q._events):[];
          if(ev.indexOf('click')>=0 && (q.width||0)>=60){anc=q;break;}
          q=q.parent;
        }
        if(anc) hit=anc;
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) w(c[i],d+1);
  })(L.stage,0);
  if(!hit) return JSON.stringify({ok:false,err:"no-clickable"});
  // ★ 2026-10-31 修：以前用 JSON 桩对象 {type:'click',...} 派发，遇到一部分面板按钮会抛
  //   TypeError: Cannot read properties of undefined (reading 'type')
  //   （免费加速、幕府、史册 都中过）。改用**真实 Laya.Event 实例**就不再报错。
  try{
    var E = new L.Event('click');
    E.target = hit; E.currentTarget = hit; E.data = null;
    hit.event('click', E);
  }
  catch(err){ return JSON.stringify({ok:false,err:String(err)}); }
  return JSON.stringify({ok:true,w:Math.round(hit.width||0),h:Math.round(hit.height||0)});
})(%s)"""


def 引擎点(g, 文字, 后等=1.4):
    """在浮层面板上「派发 click 事件」而不是发鼠标坐标。返回 (ok, 详情)

    ★ 2026-10-31 实测得出的一条硬结论（今天最大的坑）：
      官邸/加速这类浮层面板上的按钮，**鼠标坐标点（mousePressed+Released）打不动**：
        · 官邸面板「4时」时间钮：鼠标点 (490,808) → 面板毫无变化
        · 同一颗按钮：引擎 `node.event('click')` → 立刻开队列，出现「正在升级冶炼厂」
      所以面板按钮优先走这个函数；地图/画布对象才用 调.鼠标点。
      （底层原因：这些按钮的命中区被父级容器/遮罩接管，坐标命中被判到别处，
        而 event('click') 直接触发它自己挂的回调，绕开命中检测。）
    """
    import json
    import time
    try:
        raw = g.eval(JS_引擎点 % json.dumps(文字, ensure_ascii=False))
        d = raw if isinstance(raw, dict) else json.loads(raw or "{}")
    except Exception as e:
        return (False, {"err": str(e)})
    if d.get("ok") and 后等:
        time.sleep(后等)
    return (bool(d.get("ok")), d)


JS_点时间钮 = r"""(function(){
  var L=window.frames[1].Laya,cand=[];
  (function w(n,d){
    if(!n||d>50)return;
    try{
      var t=(typeof n.text==='string')?n.text:'';
      if(/^\d+\s*[秒分时]/.test(t)){
        var q=n,anc=null;
        for(var k=0;k<6&&q;k++){
          if((q.width||0)>=150 && (q.width||0)<=300 && (q.height||0)>=45 && (q.height||0)<=95){ anc=q; break; }
          q=q.parent;
        }
        if(anc){
          var p=anc.localToGlobal(new L.Point(0,0));
          // ★ 必须落在面板底部那条（y 700~870）而且**在屏幕内**（x 0~640）。
          //   2026-10-31 踩过：地图上被移出屏幕的建筑倒计时也在 y~708，x=-340，
          //   不过滤就会点到屏幕外的残留节点，点了等于没点。
          if(p.x>=0 && p.x<=640 && p.y>=700 && p.y<=870){
            cand.push({n:anc,x:p.x,y:p.y});
          }
        }
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) w(c[i],d+1);
  })(L.stage,0);
  if(!cand.length) return JSON.stringify({ok:false,err:"no-time-btn"});
  cand.sort(function(a,b){return b.y-a.y;});
  var hit=cand[0].n;
  try{
    var E = new L.Event('click');
    E.target = hit; E.currentTarget = hit; E.data = null;
    hit.event('click', E);
  }
  catch(err){ return JSON.stringify({ok:false,err:String(err)}); }
  return JSON.stringify({ok:true,x:Math.round(cand[0].x),y:Math.round(cand[0].y),
                         w:Math.round(hit.width||0),h:Math.round(hit.height||0),
                         候选:cand.length});
})()"""


def 点时间钮(g, 后等=1.8):
    """点升级面板右下那颗「排队等时间」按钮（文字形如 40分 / 4时 / 5秒）。

    ★ 2026-10-31 实测结论：这颗按钮**鼠标坐标点不动**（点 (490,808) 面板毫无变化），
      但引擎 `event('click')` 立刻生效（→ 出现「正在升级冶炼厂」）。
      所以这里只走引擎派发，不再退回坐标点击 —— 避免"点了没反应还反复点"。
    返回 (ok, 详情)
    """
    import json
    import time
    try:
        raw = g.eval(JS_点时间钮)
        d = raw if isinstance(raw, dict) else json.loads(raw or "{}")
    except Exception as e:
        return (False, {"err": str(e)})
    if d.get("ok") and 后等:
        time.sleep(后等)
    return (bool(d.get("ok")), d)


JS_按skin点 = r"""(function(key){
  var L=window.frames[1].Laya,cand=[];
  (function w(n,d){
    if(!n||d>50)return;
    try{
      var sk=(n.skin||'');
      var ev=n._events?Object.keys(n._events):[];
      if(sk.indexOf(key)>=0 && ev.indexOf('click')>=0){
        var p=n.localToGlobal(new L.Point(0,0));
        if(p.x>=0 && p.x<=640 && p.y>=0 && p.y<=1120){
          cand.push({n:n,x:p.x,y:p.y,w:n.width||0,h:n.height||0,area:(n.width||0)*(n.height||0)});
        }
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) w(c[i],d+1);
  })(L.stage,0);
  if(!cand.length) return JSON.stringify({ok:false,err:"no-skin"});
  cand.sort(function(a,b){return a.area-b.area;});
  var hit=cand[0].n;
  try{
    var E = new L.Event('click');
    E.target = hit; E.currentTarget = hit; E.data = null;
    hit.event('click', E);
  }
  catch(err){ return JSON.stringify({ok:false,err:String(err)}); }
  return JSON.stringify({ok:true,x:Math.round(cand[0].x),y:Math.round(cand[0].y),
                         w:Math.round(cand[0].w),h:Math.round(cand[0].h),候选:cand.length});
})(%s)"""


def 按skin点(g, skin片段, 后等=0.5):
    """按 skin 文件名片段点按钮（引擎派发 click）。返回 (ok, 详情)

    为什么需要它：加速面板里不少按钮是**纯位图**，没文字、坐标还随面板尺寸漂，
    `调.点字` 找不到、`调.鼠标点` 又常因为差几十像素点空。
    实测可用 skin（2026-10-31）：
        ui/btn_plus.png   加速面板滑动条「+」（数值 +1）
        ui/btn_down.png   「-」
        ui/btn_ok.png     「使用」/「出战」这类金色确认钮
        ui/btn_yes.png    「免费加速」/「立刻升级」绿色钮
        ui/btn_no.png     带元宝数字的「立即完成」（**禁碰**）
        icon_paopao01.png 建筑操作条上的唯一按钮（建造中转「加速」/ 平常是「升级」）
    """
    import json
    import time
    try:
        raw = g.eval(JS_按skin点 % json.dumps(skin片段, ensure_ascii=False))
        d = raw if isinstance(raw, dict) else json.loads(raw or "{}")
    except Exception as e:
        return (False, {"err": str(e)})
    if d.get("ok") and 后等:
        time.sleep(后等)
    return (bool(d.get("ok")), d)


def 加速面板(g):
    """当前是否开着「加速」面板，返回 '免费' / '道具' / None

    ★ 2026-10-31 实测：同一个加速面板有**两种形态**，按钮位置完全不同，认错了就点空：
      形态A（还有免费额度）：底部只有一颗绿色「免费加速」，中心 (318,721)，一次减 30 分钟
      形态B（免费用完）    ：底部两颗——左「元宝N」(约 140,710，**禁碰**) + 右「使用」(496,746)
                             「使用」消耗沙漏：1 个白银沙漏 = 减 10 分钟
      面板顶部还有：剩余时间、📗两张沙漏卡（白银/黄金，绿勾=选中）、滑块(− 按钮在左、+ 在右)
    """
    import 认屏
    L = 认屏.字面(g)
    if any("免费加速" in w for w in L):
        return "免费"
    if any(w.strip() == "使用" for w in L) or any("白银沙漏" in w for w in L):
        return "道具"
    return None


def 加速一次(g, 打印=False):
    """对当前加速面板点一次加速。返回 (形态, 说明)

    ★ 2026-11-07 17:12 左总定规（加速面板截图实证）：
        面板底部**两颗**（左「元宝60」／右「使用」）→ **点「使用」**，用白银沙漏加速；
        面板里**没有「使用」** → 直接把面板关掉，不点、不盲猜坐标。
        左那颗带元宝数字的**永远不点**（禁词铁律）。
    """
    import 调
    import 扫表
    import 精准点

    形 = 加速面板(g)
    if 形 is None:
        return (None, {"err": "当前不在加速面板"})
    if 形 == "免费":
        # 先试文字节点（有文字时最准），失败再按扫表取那颗按钮自己的中心
        ok, d = 调.点字(g, "免费加速", 后等=1.6)
        if not ok:
            o = None
            for x in 扫表.扫(g):
                if x["显"] and "免费加速" in (x["文"] or ""):
                    o = x
                    break
            if o:
                ok, d = 精准点.点舞台(g, o["x"] + o["w"] / 2.0, o["y"] + o["h"] / 2.0, 后等=1.6)
        if 打印:
            print("   [加速] 免费加速 ok=%s" % ok)
        return ("免费", {"ok": ok, "细节": d})

    # 道具形态：只认面板底部（y≥600）那颗「使用」，点它自己的中心
    钮 = None
    for x in 扫表.扫(g):
        if not x["显"]:
            continue
        文 = (x["文"] or "").strip()
        if 文.startswith("使用") and (x.get("y") or 0) >= 600:
            if 钮 is None or x["y"] > 钮["y"]:
                钮 = x
    if not 钮:
        return ("无使用", {"ok": False, "err": "面板底部没有「使用」按钮"})
    ok, d = 精准点.点舞台(g, 钮["x"] + 钮["w"] / 2.0, 钮["y"] + 钮["h"] / 2.0, 后等=1.6)
    if 打印:
        print("   [加速] 使用沙漏 ok=%s 点(%d,%d)" % (ok, 钮["x"] + 钮["w"] // 2, 钮["y"] + 钮["h"] // 2))
    return ("道具", {"ok": ok, "细节": d})


def 能加速吗(g):
    """加速面板里还有没有能用的漏斗。返回 (能, 说明)。

    ★ 2026-11-07 17:2x 左总（加速面板截图实证）：
        面板底部两颗（左「元宝75」／右「使用」），但**白银沙漏 0 / 黄金沙漏 0**，
        「使用」按钮变灰 → 没漏斗可加速 → **直接点左上角 × 退出**，别再点「使用」。

    判据用「使用」按钮的**灰态**（节点 gray / disabled），比去数沙漏上的数字稳：
        数字是独立文本节点、位置还随面板漂，而灰态是按钮自己的状态。
    """
    try:
        钮 = _扫钮(g, "使用")
    except Exception:
        钮 = []
    if not 钮:
        return (False, "面板里没有「使用」按钮")
    if all(o.get("灰") for o in 钮):
        return (False, "沙漏为 0，「使用」是灰的")
    return (True, "")


def 加速完成(g, 序号=None, 名字=None, 最多=12, 打印=True, 道具上限=3):
    """把一栋**正在建造**的建筑用加速推到完工。返回 (ok, 记)

    ★★ 2026-11-04 19:3x 重写（左总当场指出两个傻操作）：
      · 「明明都要加速了，你又把页面叉掉了，去做别的任务」
      · 「你一点免费加速就左上角叉叉退出，然后再次点进来点免费加速，很傻很傻」
      老实现是 **每轮都 清场 → 重开建筑 → 重点加速 → 再进面板**，一栋要重开三四次。
      现在：**只打开一次面板，然后在面板里连续点**，直到
        ① 队列里没有它了（完工）→ 顺手关掉「升级成功」那一屏；
        ② 剩余时间不再变化 → 停手，不再重开面板。

    ★★ 2026-11-07 17:12 左总改规（加速面板截图实证）：
      面板底部出现「元宝60 + 使用」两颗 → **点「使用」烧沙漏**（不再"免费没了就停"）；
      面板里没有「使用」→ **直接把面板关掉**，不点、不盲猜坐标。
      带元宝数字的那颗永远不点。道具上限默认 3 次（≈3 小时加速），到上限就停。

    纪律：
      · 每轮只认「剩余时间下降」或「队列里没它了」这两个硬证据
    """
    import time
    import 探
    import 调
    import 认屏

    记 = {"轮": [], "ok": False}

    def 剩余():
        L = 认屏.字面(g)
        return sorted({w for w in L if ("分" in w and "秒" in w) or w.strip().endswith("分")})

    if 名字 and not 建筑队列里有(g, 名字):
        return (False, {"err": "队列里没有「%s」，不用加速" % 名字})
    # ★ 2026-11-07 17:1x：这里原来有个"开之前查视野"的闸，是错的 ——
    #   开() 会把镜头移过去，开之前的坐标本来就在屏幕外，等于把所有需要移镜头的建筑全拦掉。
    #   真正的坐标问题在 升级建筑 里按"重读真坐标"解决了；加速这边靠扫「加速」文字，与坐标无关。

    # ---------- 只打开一次加速面板 ----------
    探.关弹层(g)
    探.清场(g)
    打开了 = False
    if 序号 is not None:
        轮 = [("序号", 序号)]
    else:
        # ★★ 2026-11-07 17:2x 修（冶炼厂 17 栋同名，实测栽在这）：
        #   老实现只读一次 列()、把序号存下来挨个试。但**镜头一动节点顺序就变**（坑 TOP3），
        #   序号漂走后一直在开错的那几栋 → 加速面板永远打不开，报"加速没成"还不给原因。
        #   现在每一轮都重新读列、按名字取第 k 栋，按**新鲜序号**去开。
        #   上限 8 栋：再多就不值得（同名建筑逐个开一次 ≈ 3s/栋），超过就如实报失败。
        轮 = [("第k栋", k) for k in range(8)]
    for 方式, 值 in 轮:
        探.关弹层(g)
        if 方式 == "序号":
            序 = 值
        else:
            全 = (列(g) or {}).get("建筑") or []
            候建 = [o for o in 全 if o.get("名") == 名字]
            if 值 >= len(候建):
                break
            序 = 候建[值]["i"]
        ok1, r1 = 开(g, 序号=序)
        if not ok1:
            continue
        if 名字 and ((r1 or {}).get("建筑") or {}).get("名") != 名字:
            continue
        by = 560
        try:
            by = int(((r1 or {}).get("建筑") or {}).get("屏y") or 560)
        except Exception:
            pass
        # ★ 2026-11-04 20:1x：条件等待「加速」按钮出现，通常 0.6~1.0s
        候 = []
        for _w in range(8):
            time.sleep(0.4)
            try:
                import 扫表
                候 = [(o["x"], o["y"], o["w"], o["h"]) for o in 扫表.扫(g)
                      if o["显"] and (o["文"] or "").strip().startswith("加速") and o["w"] <= 90]
            except Exception:
                候 = []
            if 候:
                break
        if not 候:
            # 这栋没有「加速」按钮 = 不是在建那栋 → 换下一栋，绝不盲点坐标
            if 打印:
                print("   [加速] 第%s栋没有「加速」按钮，换下一栋" % (值 if 方式 == "序号" else 值 + 1))
            continue
        t = min(候, key=lambda c: abs((c[1] + c[3] // 2) - (by + 62)))
        调.鼠标点(g, t[0] + t[2] // 2, t[1] + t[3] // 2, 后等=1.4)
        for _w in range(16):
            if 加速面板(g):
                打开了 = True
                break
            time.sleep(0.4)
        if 打开了:
            break
    if not 打开了:
        记["面板没开"] = True
        记["err"] = "打不开加速面板（同名建筑逐栋试过，都没有「加速」按钮）"
        return (False, 记)

    # ---------- 面板里连续点，不退出 ----------
    # ★★ 2026-11-07 17:2x 左总（加速面板截图）：沙漏数量显示 0、底部「使用」是灰的
    #   = **没有漏斗可加速** → 直接点 × 退出，不点「使用」、不重试、不报一堆错。
    能, 为啥 = 能加速吗(g)
    if not 能:
        探.清场(g)              # 点面板左上那颗 ×（skin=ui/btn_close.png）
        记["无漏斗"] = True
        记["err"] = "没漏斗可加速（%s）→ 已点 × 退出" % 为啥
        return (False, 记)

    道具已用 = 0
    for i in range(最多):
        形 = 加速面板(g)
        if 形 is None:
            记["err"] = "面板自己关了（可能已完工）"
            break
        if 形 == "道具":
            if 道具已用 >= 道具上限:
                记["err"] = "沙漏加速已到上限（%d 次），停手" % 道具上限
                记["免费用完"] = True
                break
            道具已用 += 1
        前 = 剩余()
        形态, 细 = 加速一次(g, 打印=打印)
        if 形态 == "无使用":
            # 左总 17:12：没有「使用」就直接擦掉面板，别盲点
            探.清场(g)
            记["无漏斗"] = True
            记["err"] = "面板底部没有「使用」按钮 → 已点 × 退出"
            break
        time.sleep(1.0)
        后 = 剩余()
        还在 = 建筑队列里有(g, 名字)
        记["轮"].append({"轮": i + 1, "形态": 形, "前": 前, "后": 后, "还在队列": 还在})
        if 打印:
            print("   [加速] 第%d轮 %s：%s → %s（队列里还有=%s）"
                  % (i + 1, 形, 前, 后, 还在))
        if not 还在:
            探.关弹层(g)          # 关掉「升级成功」那一屏
            记["ok"] = True
            return (True, 记)
        if 前 and 后 and 前 == 后:
            记["err"] = "剩余时间没变化，停手（不重复点）"
            break
    if 名字 and not 建筑队列里有(g, 名字):
        探.关弹层(g)
        记["ok"] = True
    return (记["ok"], 记)


def 建筑队列里有(g, 名字=None):
    """队列里是否还有这栋（按名字前缀判断；名字为空则只看队列非空）"""
    try:
        队, _上限, _满 = 队列(g)
    except Exception:
        return False
    if not 名字:
        return bool(队)
    return any(str(名字) in str(x) for x in 队)


if __name__ == "__main__":
    raise SystemExit(主())


def 直接升级(g, 序号=None, 名字=None, 打印=True):
    """用面板上的「**直接升级**」一步升完（不排队、不用加速）。返回 (ok, 说明)

    ★ 2026-11-04 20:2x 实测打通（左总："这个也可以点开直接就升级完了"）：
      升级面板底部有两颗：
          「直接升级」(50,787) 200×60 中心 **(150,817)**  ← 立刻完成
          「5秒」      (390,787) 200×60 中心 (490,817)  ← 进队列等 5 秒
      点「直接升级」后该建筑立刻 +1 级（实测 冶炼厂 1级 → 2级，队列没变、没花元宝）。

    只认硬证据：**这一栋（按序号）的等级 +1**。没变就算失败。
    """
    import time
    import 探
    import 调
    import 扫表

    def 说(t):
        if 打印:
            print("   " + t, flush=True)

    探.关弹层(g)
    探.清场(g)
    ok, r = (开(g, 序号=序号) if 序号 is not None else 开(g, 名字=名字))
    if not ok:
        return (False, r)
    b = (r.get("建筑") or {})
    前级 = str(b.get("级") or "")
    说("打开「%s %s」" % (b.get("名"), 前级))
    time.sleep(1.9)

    # ★ 2026-11-07 17:1x：同 升级建筑 —— 开() 会移镜头，坐标必须重读后再用
    真 = _重读坐标(g, b)
    if 真:
        b["屏x"], b["屏y"] = 真.get("屏x"), 真.get("屏y")

    ok2, r2 = 点升级图标(g, 后等=1.4, 屏y=b.get("屏y"), 屏x=b.get("屏x"))
    if not ok2:
        return (False, {"err": "点不到升级图标"})

    # 等面板底部的「直接升级」出现
    # ★ 2026-11-04 20:3x 实测：刚 清场+开建筑 之后，升级面板要 **5 秒左右**才画出来，
    #   原来只等 2.8s → 扫不到「直接升级」→ 误判"这栋没有直接升级"然后退回去排队（白跑）。
    钮 = None
    for _ in range(16):
        time.sleep(0.4)
        # ⚠ 节点文字是「直接升级 直接升级」（重复两遍），必须用 startswith，不能 == ！
        # ★ 左总 09:56：新建 0→1 那颗写作「立刻升级」，两个词都要认。
        c = [(o["x"], o["y"], o["w"], o["h"]) for o in 扫表.扫(g)
             if o["显"] and (o["文"].strip().startswith("直接升级")
                             or o["文"].strip().startswith("立刻升级"))
             and o["w"] >= 120]
        if c:
            钮 = min(c, key=lambda z: abs(z[1] - 787))
            break
    if not 钮:
        # ★ 2026-11-07 17:1x：先分两种"没有直接升级"——
        #   ① 前置不足（面板里有「前往」+「达到…级」）：这栋就是升不了，要拉黑，别再来；
        #   ② 单纯没有这颗按钮（5 级以上）：交回上层走排队。
        import 认屏 as _r0
        _L = set(_r0.字面(g))
        _条件 = [w for w in _L if ("达到" in w and ("等级" in w or "级" in w))]
        if _条件 and any(w.strip() == "前往" for w in _L):
            探.关弹层(g)
            return (False, {"err": "前置条件未满足：%s" % _条件[0][:24],
                            "不可升级": True, "前置": True, "无直升": True})
        return (False, {"err": "这个面板没有「直接升级」按钮", "无直升": True})

    # 元宝守卫（左总铁律：绝不花元宝）
    def _元宝():
        import 认屏 as _r
        for w in _r.字面(g):
            p = w.strip().split()
            if len(p) == 2 and p[0] == p[1] and p[0].isdigit() and int(p[0]) < 100000:
                return int(p[0])
        return None

    b0 = _元宝()
    cx, cy = 钮[0] + 钮[2] // 2, 钮[1] + 钮[3] // 2
    说("点「直接升级」(%d,%d)" % (cx, cy))
    调.鼠标点(g, cx, cy, 后等=2.2)
    time.sleep(1.5)

    # ★★ 2026-11-04 21:4x：**不能再用"序号"核对等级** ——
    #   建筑序号是"当前视野内"的编号，镜头一动编号就变，实测读回来是 None（误判失败）。
    #   改成认**硬信号「升级成功」弹窗**：点完直接升级，游戏必弹「升级成功 X级→Y级」。
    import 认屏 as _认屏
    文 = " ".join(_认屏.字面(g))
    b1 = _元宝()
    if b0 is not None and b1 is not None and b1 < b0:
        探.关弹层(g)
        return (False, {"err": "🔴 这次点了扣元宝（%d→%d），以后不许再点这个按钮" % (b0, b1)})
    成功 = "升级成功" in 文
    探.关弹层(g)
    说("升级成功弹窗：%s" % ("有" if 成功 else "没有"))
    return (成功, {"前": 前级, "弹窗": 成功})
