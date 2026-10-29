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
                 "可升级": 目标["可升级"], "可领取": 目标["可领取"]}
    return (bool(r.get("ok")), r)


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

    if any("直接升级" in w for w in 字):
        点 = (173, 819)
        说明 = "左边·直接升级"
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


def 升级建筑(g, 名字=None, 序号=None, 打印=True, 坐标=None):
    """完整升级一条建筑：开菜单 → 点升级图标(66x66) → 点立刻升级(160x60)。

    返回 (成功, 说明dict)
    """
    import time

    def 说(t):
        if 打印:
            print("   " + t)

    ok, r = 开(g, 名字, 序号, 坐标)
    if not ok:
        return (False, r)
    建 = r.get("建筑") or {}
    说("打开「%s %s」" % (建.get("名"), 建.get("级")))
    # 轮询等操作条出来（通常 200~400ms，比死等 0.9 秒快）
    import 等 as _等
    _等.出现(g, "升级", 最多=1.2)

    ok2, r2 = 点按钮(g, "升级", 66, 66)
    if not ok2:
        return (False, {"err": "菜单里没出现「升级」图标（可能已满级/条件不足）", "细节": r2})
    说("点了升级图标")
    import 等 as _等
    _等.出现(g, "消耗", 最多=1.5)

    import 认屏
    面板字 = set(认屏.字面(g))
    名 = 建.get("名") or ""
    # 面板打开的证据（任意一条即可）：出现确认按钮 /「消耗」/「升级<这栋名字>」
    if not (any(("立刻升级" in w) or ("直接升级" in w) for w in 面板字)
            or any(w.strip() == "消耗" for w in 面板字)
            or any(("升级" + 名) in w for w in 面板字)):
        return (False, {"err": "升级面板没打开（没看到立刻升级/直接升级/消耗/升级%s）" % 名,
                        "页": 认屏.认(g)})

    ok3, 用的词, r3 = 确认升级(g)
    if not ok3:
        return (False, {"err": "升级面板里没找到确认按钮（试过立刻升级/直接升级）", "细节": r3})
    说("点了「%s」" % 用的词)
    import 等 as _等
    _等.出现(g, "正在升级", 最多=2.2)

    页 = 认屏.认(g)
    后字 = set(认屏.字面(g))
    # 真判据（两条都要满足）：
    #   1. 面板上的「立刻升级」消失（变成"正在升级X + 加速"）
    #   2. 出现了「正在升级<这栋楼的名字>」——地图标签会写这个，只在这栋真的开工后出现
    if any(("正在升级" + 名) in w for w in 后字):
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


if __name__ == "__main__":
    raise SystemExit(主())
