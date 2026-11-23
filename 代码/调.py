# -*- coding: utf-8 -*-
"""
调.py —— 直接调用节点事件（左总 2026-10-29 21:30「点一下就要动」）

为什么不再靠模拟触摸：
    实测同一个坐标 (60,1037)，触摸发出去、回读落点完全正确，游戏却不响应；
    换 节点.event('click') 171ms 直接跳页，100% 生效。
    触摸要过 CDP → WMPF 输入队列 → Laya 分发三道，任何一道丢事件就白点，
    白点就得重试，重试就是"慢"的真正来源。事件直调不经过输入队列，也不吃坐标。

    ⚠ 坐标换算（坐标.py）和触摸（连接.tap）继续留着 —— 有些控件只认真实触摸
    （拖地图、长按），那些地方还得用。这里只是把"能调就不点"立为默认。

用法：
    import 调
    调.点(g, "封地")                       # 按文字找节点 → 触发 click
    调.点(g, "前往", 校验="任务面板")        # 触发后等页面变成指定页
    调.多步(g, [("封地", "封地主城"), ("任务", "任务面板")])
    调.列(g)                               # 看当前有哪些能直调的节点（排查用）
"""
import json
import time

# 找节点并触发 click。返回的信息尽量全，方便上层判断"到底点没点成"。
JS_调 = r"""
(function(文字, 只报不点){
  var L = window.frames[1].Laya;
  if (!L) return JSON.stringify({e: "no Laya"});
  function 链可见(n){ var p=n,k=0; while(p&&k++<80){ if(p.visible===false) return false; p=p.parent; } return true; }
  function 拼文(n,d){ var s=''; if(!n||d>3) return s;
    if(typeof n.text==='string'&&n.text) s+=n.text+' ';
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) s+=拼文(c[i],d+1);
    return s.replace(/\s+/g,' ').trim();
  }
  var 候选 = [];
  (function walk(n,d){
    if(!n||d>45) return;
    try{
      var ev = n._events ? Object.keys(n._events) : [];
      var 有调 = ev.indexOf('click')>=0 || n.clickHandler;
      // ★ 必须有尺寸：w/h 为 0 的是"全屏空容器"（它的拼接文字里带着所有子节点文字），
      //   按文字找很容易先命中它 —— 2026-10-29 实测就点了个 (320,547) 0x0 的空壳，
      //   看起来"点成功"，实际什么都没发生，正反馈当然是 0。
      var 有尺寸 = (n.width||0) > 0 && (n.height||0) > 0;
      if(有调 && 有尺寸 && 链可见(n)){
        var 自 = (typeof n.text==='string') ? n.text : '';
        var 全 = 拼文(n,0);
        if((自 && 自.indexOf(文字)>=0) || (全 && 全.indexOf(文字)>=0)){
          var pt=null; try{ pt=n.localToGlobal(new L.Point(0,0)); }catch(e){}
          候选.push({n:n, 自:自, 全:全, 层:d, 深:候选.length,
                     x: pt?Math.round(pt.x):null, y: pt?Math.round(pt.y):null,
                     w: Math.round(n.width||0), h: Math.round(n.height||0),
                     有click: ev.indexOf('click')>=0, 有handler: !!n.clickHandler});
        }
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  })(L.stage,0);

  if(!候选.length) return JSON.stringify({e: "没找到可调用的「"+文字+"」"});
  // 优先级：节点自己的文字就是它 > 拼接文字完全等于 > 层级更深（更具体）
  候选.sort(function(a,b){
    var sa = (a.自===文字)?0:((a.全===文字)?1:2);
    var sb = (b.自===文字)?0:((b.全===文字)?1:2);
    if(sa!==sb) return sa-sb;
    return b.层-a.层;
  });
  var 中 = 候选[0];
  if(只报不点){
    return JSON.stringify({ok:true, 只报:true, 数:候选.length, 自:中.自, 全:中.全.slice(0,40),
                           x:中.x, y:中.y, w:中.w, h:中.h});
  }
  var t0 = performance.now();
  try{
    if(中.有click){
      var 假 = {type:'click', target:中.n, currentTarget:中.n,
                stopPropagation:function(){}, preventDefault:function(){}};
      中.n.event('click', 假);
    } else {
      中.n.clickHandler.run();
    }
  }catch(e){ return JSON.stringify({e: "调用失败："+e, 自:中.自}); }
  var t1 = performance.now();
  return JSON.stringify({ok:true, 耗时:Math.round((t1-t0)*10)/10, 自:中.自,
                         全:中.全.slice(0,40), x:中.x, y:中.y, w:中.w, h:中.h});
})
"""


JS_按坐标 = r"""
(function(cx, cy, 只报不点){
  var L = window.frames[1].Laya;
  if (!L) return JSON.stringify({e: "no Laya"});
  function 链可见(n){ var p=n,k=0; while(p&&k++<80){ if(p.visible===false) return false; p=p.parent; } return true; }
  var 中 = null, 最深 = -1;
  (function walk(n,d){
    if(!n||d>45) return;
    try{
      var ev = n._events ? Object.keys(n._events) : [];
      if((ev.indexOf("click")>=0 || n.clickHandler) && 链可见(n)){
        var pt=null; try{ pt=n.localToGlobal(new L.Point(0,0)); }catch(e){}
        var w=n.width||0, h=n.height||0;
        if(pt && w>0 && h>0 && cx>=pt.x && cx<=pt.x+w && cy>=pt.y && cy<=pt.y+h){
          if(d>最深){ 最深=d; 中=n; }
        }
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  })(L.stage,0);
  if(!中) return JSON.stringify({e:"("+cx+","+cy+") 这一点上没有可点节点"});
  var info = {ok:true, 层:最深, w:Math.round(中.width||0), h:Math.round(中.height||0),
              文:((typeof 中.text==="string")?中.text:"").slice(0,20)};
  if(只报不点) return JSON.stringify(info);
  try{
    var t0 = performance.now();
    // ★ 2026-10-29 22:30：顺序照 bubble 自己的回调抄 —— 先跑 clickHandler，再派发 click。
    //   Laya 的 Button 把业务回调挂在 clickHandler 上，_events.click 只是内部状态机。
    //   只派发 click 会出现"ok 返回了、业务没动"的假成功（实测点升级按钮就是这样）。
    if(中.clickHandler && typeof 中.clickHandler.run === "function") 中.clickHandler.run();
    if(中._events && 中._events["click"]){
      var 假={type:"click", target:中, currentTarget:中,
              stopPropagation:function(){}, preventDefault:function(){}};
      中.event("click", 假);
    }
    info.耗时 = Math.round((performance.now()-t0)*10)/10;
  }catch(e){ info.e = "调用失败："+e; info.ok = false; }
  return JSON.stringify(info);
})
"""


def 列(g):
    """当前能直调 click 的节点（只看不点）"""
    try:
        import 扫表
        return [o for o in 扫表.扫(g) if o["显"]]
    except Exception:
        return []


def 点(g, 文字, 校验=None, 超时=1.5, 后等=0.0):
    """按文字直接触发 click。返回 (成功, 说明dict)

    校验=None  → 触发成功即算成功（游戏侧没抛异常）
    校验="页面名" → 触发后等页面变成它，才算成功（推荐：这一条才算"真点成了"）
    """
    t0 = time.time()
    try:
        raw = g.eval(JS_调.strip() + '("%s", false)' % 文字.replace('"', '\\"'))
        d = raw if isinstance(raw, dict) else json.loads(raw)
    except Exception as e:
        return (False, {"文字": 文字, "原因": "eval 失败：%s" % str(e)[:60]})
    if not d.get("ok"):
        return (False, {"文字": 文字, "原因": d.get("e") or "没找到"})

    d["往返ms"] = round((time.time() - t0) * 1000, 1)
    if 后等:
        time.sleep(后等)

    if 校验:
        import 认屏
        截止 = time.time() + 超时
        while time.time() < 截止:
            页 = 认屏.认(g)
            if 页 == 校验:
                d["页面"] = 页
                return (True, d)
            time.sleep(0.05)
        d["页面"] = 认屏.认(g)
        d["期望"] = 校验
        d["原因"] = "触发成功但页面没变成「%s」" % 校验
        return (False, d)

    return (True, d)


def 多步(g, 步骤, 打印=True):
    """一个连接内连做多个动作：步骤 = [(文字, 期望页面), ...]

    每一步都验页面；某步失败就停，不带着错误的上下文继续往下点。
    """
    记 = {"成功": [], "失败": None, "步数": 0}
    for 文字, 期望 in 步骤:
        ok, d = 点(g, 文字, 校验=期望)
        记["步数"] += 1
        if 打印:
            print("   [调] %-8s → %-10s %s  %sms"
                  % (文字, 期望, "✓" if ok else "✗ " + str(d.get("原因", ""))[:30],
                     d.get("往返ms", "?")))
        if ok:
            记["成功"].append(文字)
        else:
            记["失败"] = {"文字": 文字, "期望": 期望, "说明": d}
            break
    return 记


def 点坐标(g, 舞台x, 舞台y, 期望变化=False, 超时=1.2):
    """按舞台坐标找"这一点上最深的那颗可点节点"并触发 click。

    为什么需要它：关面板那个箭头是**没有文字的图形按钮**，按文字找不到，
    只能按位置找。但它同样不需要摸屏幕 —— 找到节点后照样是 event('click')。

    期望变化=True → 以"页面名变了"作为成功判据（关面板就该这样）。
    """
    import 认屏
    前 = 认屏.认(g) if 期望变化 else None
    t0 = time.time()
    try:
        raw = g.eval(JS_按坐标.strip() + "(%d, %d, false)" % (int(舞台x), int(舞台y)))
        d = raw if isinstance(raw, dict) else json.loads(raw)
    except Exception as e:
        return (False, {"坐标": (舞台x, 舞台y), "原因": "eval 失败：%s" % str(e)[:60]})
    if not d.get("ok"):
        return (False, {"坐标": (舞台x, 舞台y), "原因": d.get("e") or "没命中"})
    d["往返ms"] = round((time.time() - t0) * 1000, 1)

    if 期望变化:
        截止 = time.time() + 超时
        while time.time() < 截止:
            页 = 认屏.认(g)
            if 页 != 前:
                d["页面"] = "%s → %s" % (前, 页)
                return (True, d)
            time.sleep(0.05)
        d["页面"] = "%s（没变）" % 前
        d["原因"] = "点了但页面没变"
        return (False, d)
    return (True, d)


def 关(g, 打印=True, 最多=5):
    """关掉当前面板（事件直调版）。

    用 面板.返回坐标() 给候选位置（它已经知道返回键在哪几个地方），
    再按坐标直调 —— 不走触摸，所以不会再出现"点了没反应 / 越点越偏"。
    """
    import 认屏
    import 面板
    前 = 认屏.认(g)
    if 前 == "封地主城":
        return (True, "已经在封地主城，不动")
    try:
        候选 = 面板.返回坐标(g)[:最多]
    except Exception as e:
        return (False, "拿不到返回键候选：%s" % e)
    for i, (x, y) in enumerate(候选):
        ok, d = 点坐标(g, x, y, 期望变化=True, 超时=0.9)
        if 打印:
            print("   关面板 候选%d (%d,%d) %s  %sms"
                  % (i + 1, x, y, "✓ " + str(d.get("页面", "")) if ok
                     else "✗ " + str(d.get("原因", ""))[:20], d.get("往返ms", "?")))
        if ok:
            return (True, d.get("页面", ""))
    return (False, "候选都没关掉（当前 %s）" % 认屏.认(g))


def 鼠标点(g, 舞台x, 舞台y, 后等=0.5, 校验=None, 超时=1.5):
    """画布/地图对象的正确点击方式（2026-10-29 23:26 实测出来的，别再试别的）。

    mousedown → 60ms → mouseup，**两次坐标必须完全相同，中间绝对不能有 mousemove**。
        · 用 touch 事件：地图完全不响应（但 stage.mouseX 会被更新，特别容易误以为点到了）
        · 中间插 1px 的 mousemove：被判定成拖拽，刚弹出的面板会立刻关掉
        · 同点按下抬起：成功弹出面板（实测点马贼弹出阵地信息、点创建弹出编组面板）

    校验：给页面文字，点完等它出现才算成功。
    """
    import 点闸 as _点闸
    if not _点闸.记(舞台x, 舞台y, "调.鼠标点"):
        return (False, {"err": "重复点击被闸门拦下（同一位置 2.5 秒内点了第二次）"})
    import 坐标
    if not 坐标.就绪():
        坐标.标定(g)
    cx, cy = 坐标.转(舞台x, 舞台y)
    cx, cy = round(float(cx), 2), round(float(cy), 2)
    # ★ 2026-10-31 修：经「常驻服务代理」连进去时，代理对象没有 _即发（那是 连接.Game 独有的快发通道），
    #   以前直接 g._即发(...) 会抛 AttributeError: '代理' object has no attribute '_即发'，
    #   整条 鼠标点 链路（含 探.回封地 / 日常跑.巡检 里的关面板）都会崩。
    #   现在按 精准点.py 的老办法兼容两种连接：有 _即发 就用，没有就走代理的 _call。
    def _发(方法, 参数):
        快 = getattr(g, "_即发", None)
        if callable(快):
            return 快(方法, 参数)
        return g._call(方法, 参数)

    # ★ 2026-11-11 11:5x 左总「熟悉的场景做快一点，点击间隔更少」
    #   按下→抬起 60ms → **20ms**。这游戏判点击只看坐标相同，20ms 一样认，
    #   一次点击省 40ms，一天几百次点击就是十几秒。
    _发("Input.dispatchMouseEvent",
        {"type": "mousePressed", "x": cx, "y": cy, "button": "left", "clickCount": 1})
    time.sleep(0.02)
    _发("Input.dispatchMouseEvent",
        {"type": "mouseReleased", "x": cx, "y": cy, "button": "left", "clickCount": 1})
    if 后等:
        time.sleep(后等)
    if 校验:
        return 等字(g, 校验, 超时)
    return (True, {"点": (舞台x, 舞台y)})


def 拖拽(g, x1, y1, x2, y2, 步数=14, 每步=0.035, 后等=1.4):
    """鼠标按住拖拽 —— 左总 2026-11-08 15:24：「这游戏的所有移动界面都是拖拽，没有滑动」。

    用法：列表往下看 = 手指从下往上推，例如 拖拽(g, 320, 850, 320, 300)。

    ★ 别用 `连接.拖拽()`：那个发的是 touchStart/touchMove/touchEnd，
      这游戏**不吃 touch**（调.鼠标点 的注释里早写过「用 touch 事件：地图完全不响应」）。
      历史文档里「拖地图不生效」的结论就是这么来的，别再照它写。
      正确姿势 = CDP mousePressed → 多步 mouseMoved(buttons=1) → mouseReleased。

    实测 15:2x（英雄列表，全部 31 张）：
      拖前首张 赵云 y=243 → 拖后 徐庶/夏侯惇/黄月英 y=735、法正/周泰/典韦 y=995，
      卡片换了一批、位移 492px = 列表真滚了。

    ⚠ 限制（如实标，别当成全通）：只验通了**从下往上推**这一次。
      滚到底后再拖、以及反向（从上往下）拖回顶部，三次尝试卡片都没动，
      原因未定（可能是虚拟列表到底、或 mousedown 被卡片吃掉）。
      要回到顶部，目前靠**取消再重选品质页签**让列表重置，别硬拖。
    """
    import 坐标
    if not 坐标.就绪():
        坐标.标定(g)
    a1, b1 = 坐标.转(x1, y1)
    a2, b2 = 坐标.转(x2, y2)
    a1, b1, a2, b2 = [round(float(v), 2) for v in (a1, b1, a2, b2)]

    def _发(方法, 参数):
        快 = getattr(g, "_即发", None)
        return 快(方法, 参数) if callable(快) else g._call(方法, 参数)

    _发("Input.dispatchMouseEvent", {"type": "mousePressed", "x": a1, "y": b1,
        "button": "left", "buttons": 1, "clickCount": 1})
    time.sleep(0.12)
    for i in range(1, 步数 + 1):
        _发("Input.dispatchMouseEvent", {"type": "mouseMoved",
            "x": round(a1 + (a2 - a1) * i / 步数, 2),
            "y": round(b1 + (b2 - b1) * i / 步数, 2),
            "button": "left", "buttons": 1})
        time.sleep(每步)
    time.sleep(0.12)
    _发("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": a2, "y": b2,
        "button": "left", "buttons": 0, "clickCount": 1})
    if 后等:
        time.sleep(后等)
    return (True, {"从": (x1, y1), "到": (x2, y2), "步": 步数})


def 等字(g, 词, 超时=2.0, 间隔=0.05):
    """等到某段文字出现"""
    import 验
    return 验.等(g, 词, 超时=超时, 间隔=间隔)


JS_可用 = r"""(function(want){
  var L = window.frames[1].Laya, hit = null;
  function gpos(n){ var x=0,y=0,p=n; while(p){ x+=(p.x||0); y+=(p.y||0); p=p.parent; } return {x:x,y:y}; }
  function walk(n, d, vis){
    if (!n || d > 45 || hit) return;
    if (!vis || n.visible === false) return;
    if (typeof n.text === "string" && n.text === want){
      var gp = gpos(n);
      // ★ 只认舞台内的节点：跳过 (x,y) 在舞台外的文字残留（关闭面板的 label / 被裁切文字）
      var inView = gp.x > -30 && gp.x < 690 && gp.y > -30 && gp.y < 1170;
      if (inView){ hit = n; return; }
    }
    var c = n._childs || n.children;
    if (c) for (var i = 0; i < c.length; i++) walk(c[i], d + 1, true);
  }
  walk(L.stage, 0, true);
  if (!hit) return "none";
  // 往上 4 层找看起来像按钮的节点（有尺寸且带 gray / disabled 属性）
  var p = hit, 灰 = false, 禁 = false, 有钮 = false;
  for (var k = 0; k < 4 && p; k++){
    try {
      if ((p.width > 40 && p.height > 20) && ("gray" in p || "disabled" in p)) {
        有钮 = true;
        if (p.gray === true) 灰 = true;
        if (p.disabled === true) 禁 = true;
      }
    } catch(e){}
    p = p.parent;
  }
  if (!有钮) return "nobtn";
  if (灰 || 禁) return "disabled";
  return "ok";
})(%s)"""


def 可用(g, 文字):
    """这个按钮现在能不能点：'ok' / 'disabled' / 'nobtn' / 'none'

    为什么要它：点灰按钮就是纯无效点击（左总明确批评过）。
        实测城墙施工期间「城池建筑总览」底部的「建设」是 gray=true，
        那时候点多少次都不会有反应 —— 事先读出来，干脆别点。
    """
    import json
    try:
        r = g.eval(JS_可用 % json.dumps(文字, ensure_ascii=False))
    except Exception:
        return "none"
    return r if isinstance(r, str) else "none"



JS_字位 = r'''(function(want){
  var L = window.frames[1].Laya, cands = [];
  function gpos(n){ var x=0,y=0,p=n; while(p){ x+=(p.x||0); y+=(p.y||0); p=p.parent; } return {x:x,y:y}; }
  function clickable(n){ return !!(n && ((n._events&&n._events.click) || (typeof n.onClick==="function") || n.clickHandler)); }
  // 真正按钮：父可点 且 尺寸像按钮（≥40×20）。过滤 0 尺寸文字父 / 全屏遮罩。
  function likeBtn(n){ return n && n.width >= 40 && n.height >= 20 && clickable(n); }
  function walk(n, d, vis){
    if (!n || d > 50) return;
    if (!vis || n.visible === false) return;
    if (typeof n.text === "string" && n.text === want){
      var gp = gpos(n), inView = gp.x > -30 && gp.x < 690 && gp.y > -30 && gp.y < 1170;
      if (inView){
        var p = n.parent, best = null;
        for (var k = 0; k < 4 && p; k++){ if (likeBtn(p)){ best = p; break; } p = p.parent; }
        if (best) cands.push(best);
      }
    }
    var c = n._childs || n.children;
    if (c) for (var i = 0; i < c.length; i++) walk(c[i], d + 1, true);
  }
  walk(L.stage, 0, true);
  if (!cands.length) return "none";
  // 多个候选时选最靠近舞台中心(320,568)的，通常就是当前可点按钮
  cands.sort(function(a,b){
    var ga=gpos(a), gb=gpos(b);
    var da=Math.abs(ga.x+a.width/2-320)+Math.abs(ga.y+a.height/2-568);
    var db=Math.abs(gb.x+b.width/2-320)+Math.abs(gb.y+b.height/2-568);
    return da-db;
  });
  var hit = cands[0];
  var pt = hit.localToGlobal(new L.Point(0,0));
  return JSON.stringify({x: Math.round(pt.x), y: Math.round(pt.y),
                         w: Math.round(hit.width||0), h: Math.round(hit.height||0)});
})(%s)'''


def 字位(g, 文字):
    """读某段文字（按钮）的**真实当前位置**。返回 {x,y,w,h} 或 None

    为什么要它：面板每次弹出的位置会变（实测「创建部队」按钮昨天在 y=634，今天在 y=703）。
    写死坐标就会点到面板外面，把面板关掉、还以为“点了没反应”。
    """
    import json
    try:
        r = g.eval(JS_字位 % json.dumps(文字, ensure_ascii=False))
    except Exception:
        return None
    if not r or r == "none":
        return None
    try:
        return json.loads(r)
    except Exception:
        return None


def 点字(g, 文字, 后等=0.3, 校验=None, 超时=1.5):
    """按文字点按钮：**先读它现在的真实位置，再鼠标点**。返回 (成功, 明细)

    这是所有“面板上的按钮”的推荐点法，能根治坐标漂移：
        · 「创建部队」昨天 y=634、今天 y=703 —— 写死就点空
        · 读节点位置 + 鼠标同点，实测点「进攻」456ms 弹出选择部队面板
    """
    o = 字位(g, 文字)
    if not o:
        return (False, {"原因": "找不到可见文字「%s」" % 文字})
    # ★ 2026-10-30 09:00：点之前先看是不是灰的。灰按钮点了等于无效点击（左总批评过）。
    #   只在明确 disabled 时拦；nobtn/none 说明读不到按钮壳（很多文字标签没有 gray 属性），放行。
    if 可用(g, 文字) == "disabled":
        return (False, {"原因": "「%s」当前是灰的（不可点），已跳过" % 文字, "灰": True})
    cx = o["x"] + o["w"] // 2
    cy = o["y"] + o["h"] // 2
    ok, d = 鼠标点(g, cx, cy, 后等=后等, 校验=校验, 超时=超时)
    if isinstance(d, dict):
        d["文字"] = 文字
        d["真实位置"] = (o["x"], o["y"], o["w"], o["h"])
    return (ok, d)



# ---------- 统一点法入口（2026-10-30 晚，回答"为什么图集按钮点不动"）----------
# Laya 节点两类，以前不分类型一律鼠标点，对 B 类必无效 → 误判成"必须真实手势"：
#   A. 普通按钮：_events 含 mousedown/mouseup/click，mouseEnabled=true → CDP 鼠标/触摸能点
#   B. 实体/自定义：只有 onClick 函数、_events 无鼠标事件、常 mouseEnabled=false → 必须调 n.onClick()
JS_节点信息 = r'''(function(硬文,x,y){var L=window.frames[1].Laya,最佳=null,最深=-1;
  function 见(n){var p=n,k=0;while(p&&k++<60){if(p.visible===false)return false;p=p.parent;}return true;}
  function 可点(n){return !!(n&&((n._events&&n._events.click)||(typeof n.onClick==='function')||n.clickHandler));}
  (function w(n,d){if(!n||d>50)return;
    try{
      if(可点(n)&&见(n)&&n.width>0&&n.height>0){
        if(硬文!==null){var t=(typeof n.text==='string')?n.text:'',lb=(typeof n.label==='string')?n.label:'';
          if((t===硬文||lb===硬文)&&d>最深){最深=d;最佳=n;}}
        else{var r=n.localToGlobal(new L.Point(0,0));
          if(x>=r.x&&x<=r.x+n.width&&y>=r.y&&y<=r.y+n.height&&d>最深){最深=d;最佳=n;}}
      }}catch(e){}
    var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);})(L.stage,0);
  if(!最佳)return JSON.stringify({ok:false,err:"没找到节点"});
  var pt=最佳.localToGlobal(new L.Point(0,0));
  var EV=最佳._events?Object.keys(最佳._events):[];
  var p=最佳,灰=false,禁=false;
  for(var k=0;k<4&&p;k++){try{if(p.gray===true)灰=true;if(p.disabled===true)禁=true;}catch(e){}p=p.parent;}
  window.__点目标=最佳;
  return JSON.stringify({ok:true,x:Math.round(pt.x),y:Math.round(pt.y),w:Math.round(最佳.width),h:Math.round(最佳.height),
    mEn:(最佳.mouseEnabled!==false),hasClick:EV.indexOf('click')>=0,hasDown:EV.indexOf('mousedown')>=0,
    hasHandler:!!最佳.clickHandler,hasOnClick:typeof 最佳.onClick==='function',灰:灰,禁:禁});})()'''

JS_调onClick = r'''(function(){var n=window.__点目标;if(!n||typeof n.onClick!=='function')return JSON.stringify({ok:false});
  try{n._enabled=true;n.onClick();return JSON.stringify({ok:true});}catch(e){return JSON.stringify({ok:false,err:String(e)});}})()'''

JS_派发click = r'''(function(){var n=window.__点目标;if(!n)return JSON.stringify({ok:false});
  try{var EV=n._events?Object.keys(n._events):[];
    if(n.clickHandler&&typeof n.clickHandler.run==='function')n.clickHandler.run();
    if(EV.indexOf('click')>=0){var 假={type:'click',target:n,currentTarget:n,stopPropagation:function(){},preventDefault:function(){}};n.event('click',假);}
    return JSON.stringify({ok:true});}catch(e){return JSON.stringify({ok:false,err:String(e)});}})()'''


def 点智能(g, 目标, 后等=0.5):
    """统一点法入口：按节点类型自动选方法，并拒绝灰/禁用。
    目标 = 文字(str) 或 (x,y)。这是"为什么图集按钮点不动"的通用解——不再一律鼠标点。
    返回 (ok, 明细dict)；明细含"方式"(onClick/事件/鼠标)。
    """
    import json
    import time
    if isinstance(目标, (tuple, list)):
        文 = None
        参 = "%s,%d,%d" % ("null", int(目标[0]), int(目标[1]))
    else:
        文 = 目标
        参 = "%s,0,0" % json.dumps(目标, ensure_ascii=False)
    try:
        raw = g.eval(JS_节点信息 % 参)
        info = raw if isinstance(raw, dict) else json.loads(raw)
    except Exception as e:
        return (False, {"原因": "eval失败:%s" % str(e)[:60]})
    if not info.get("ok") and 文 is not None:
        # 文字在子节点、按钮在父节点：用 字位 拿到可点祖先的框，再按中心坐标查类型
        o = 字位(g, 文)
        if o:
            try:
                raw = g.eval(JS_节点信息 % ("null,%d,%d" % (o["x"] + o["w"] // 2, o["y"] + o["h"] // 2)))
                info = raw if isinstance(raw, dict) else json.loads(raw)
            except Exception:
                pass
    if not info.get("ok"):
        return (False, {"原因": info.get("err") or "没找到"})
    if info.get("灰") or info.get("禁"):
        return (False, {"原因": "按钮灰/禁用，已拒绝", "灰": info.get("灰"), "禁": info.get("禁"), "节点": info})

    if info.get("hasOnClick") and not info.get("hasClick") and not info.get("hasDown"):
        方式 = "onClick"
        r = g.eval(JS_调onClick)
        r = r if isinstance(r, dict) else json.loads(r or "{}")
    elif (not info.get("mEn")) and (info.get("hasClick") or info.get("hasHandler")):
        方式 = "事件(鼠标禁用)"
        r = g.eval(JS_派发click)
        r = r if isinstance(r, dict) else json.loads(r or "{}")
    else:
        方式 = "鼠标"
        鼠标点(g, info["x"] + info["w"] // 2, info["y"] + info["h"] // 2, 后等=后等)
        r = {"ok": True}
    if 后等 and 方式 != "鼠标":
        time.sleep(后等)
    d = dict(info)
    d["方式"] = 方式
    return (bool(r.get("ok", True)), d)


def 主():
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        import 认屏
        print("当前页面：%s" % 认屏.认(g))
        lst = 列(g)
        print("可直调节点 %d 个：" % len(lst))
        for o in lst[:25]:
            print("  (%4d,%4d) %3dx%-3d 【%s】" % (o["x"], o["y"], o["w"], o["h"], o["文"][:24]))
    finally:
        g.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
