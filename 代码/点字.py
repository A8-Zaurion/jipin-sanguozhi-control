# -*- coding: utf-8 -*-
"""
点字.py —— 通用原子操作：点字(g, "任务")

解决的问题（2026-10-28 左总指出）：
  文字位置 ≠ 真实按钮。实测差 13~20px 很常见，导致点空、点错。
  以前每次都要「读文字 → 扫周边 → 猜按钮」，多出两次往返。

本函数内部一次做完五件事：
  1. 遍历 Laya 节点树，找 text 匹配的节点（优先精确等于，其次包含）
  2. 顺着父节点往上找，直到找到 mouseEnabled=true、有宽高、挂了事件的真实按钮
  3. 校验：是否可见 / 是否被遮罩盖住（用 hitTest 反查最上层是不是它自己或子孙）
  4. 校验通过才点击（点按钮的几何中心，不是文字中心）
  5. 点完等一帧，对比界面文字集，确认状态真的变了

用法
    点字.点(g, "任务")              # 最常用
    点字.点(g, "前往", 序号=1)      # 同名多处取第 2 个
    点字.点(g, "系统", 验证=False)  # 不验证（有些点击本来就不改界面）
    点字.找(g, "领取")              # 只看，不点
"""
import json

JS = r"""
(function(kw, idx){
  var L = window.frames[1].Laya, P = L.Point;
  var SW = L.stage.width, SH = L.stage.height;

  function vis(n){
    return n && n.visible !== false && n.alpha !== 0;
  }
  function 可点(n){
    try {
      if (!n || n.mouseEnabled === false) return false;
      var w = n.width || 0, h = n.height || 0;
      if (w <= 0 || h <= 0) return false;
      var ev = (n._events && Object.keys(n._events).length) || n.clickHandler;
      return !!ev;
    } catch(e){ return false; }
  }
  function 框(n){
    var w = n.width || 0, h = n.height || 0;
    var a = n.localToGlobal(new P(0,0));
    var b = n.localToGlobal(new P(w,h));
    return [Math.min(a.x,b.x), Math.min(a.y,b.y), Math.max(a.x,b.x), Math.max(a.y,b.y)];
  }
  function 含(n, x, y){
    try {
      var w = n.width||0, h = n.height||0;
      if (w <= 0 || h <= 0) return false;
      var a = n.localToGlobal(new P(0,0)), b = n.localToGlobal(new P(w,h));
      return x >= Math.min(a.x,b.x) && x <= Math.max(a.x,b.x) &&
             y >= Math.min(a.y,b.y) && y <= Math.max(a.y,b.y);
    } catch(e){ return false; }
  }
  function pick(n, x, y, d){
    if (!n || d > 40 || !vis(n)) return null;
    if (!含(n,x,y)) return null;
    var ch = n._childs || n.children || [];
    for (var i = ch.length-1; i >= 0; i--){ var q = pick(ch[i], x, y, d+1); if (q) return q; }
    return n;
  }
  function 是祖先(anc, n){
    var p = n;
    while (p){ if (p === anc) return true; p = p.parent; }
    return false;
  }
  function 有事件(n){
    try { return !!((n._events && Object.keys(n._events).length) || n.clickHandler); }
    catch(e){ return false; }
  }
  function 是容器(n){
    var w = n.width || 0, h = n.height || 0;
    return w >= SW * 0.9 && h >= SH * 0.9;   // 页面底板/蒙层这类全屏节点
  }

  // ---- 1) 收集文字节点，同时记住"往上第一个可点的祖先" ----
  var 精确 = [], 模糊 = [];
  function walk(n, d, 可点祖先){
    if (!n || d > 40) return;
    if (!vis(n)) return;
    var 本可点 = 可点(n) ? n : 可点祖先;
    var t = n.text;
    if (typeof t === "string" && t){
      if (t === kw) 精确.push({文: t, 目标: 本可点 || n, 自身: n});
      else if (t.indexOf(kw) >= 0) 模糊.push({文: t, 目标: 本可点 || n, 自身: n});
    }
    var ch = n._childs || n.children;
    if (ch) for (var i = 0; i < ch.length; i++) walk(ch[i], d+1, 本可点);
  }
  walk(L.stage, 0, null);

  var 列表 = 精确.length ? 精确 : 模糊;
  if (!列表.length)
    return JSON.stringify({ok: false, err: "找不到文字：" + kw,
                           精确数: 精确.length, 模糊数: 模糊.length});

  // 优先挑「框在舞台内」的候选：同一个名字常有多份（隐藏页里也有一份），
  // 隐藏那份坐标会跑到 y>舞台高，选它必然点空。这就是今天政务页「前往」踩的坑。
  var 屏内 = 列表.filter(function(it){
    var r = 框(it.目标);
    var mx = (r[0] + r[2]) / 2, my = (r[1] + r[3]) / 2;
    return mx > 0 && mx < SW && my > 0 && my < SH;
  });
  var 用屏外 = false;
  if (屏内.length) 列表 = 屏内;
  else 用屏外 = true;

  var it = 列表[Math.min(idx, 列表.length-1)];
  var 目标 = it.目标;
  var r = 框(目标);
  var cx = (r[0] + r[2]) / 2, cy = (r[1] + r[3]) / 2;

  // ---- 3) 遮挡校验：这个点上，最上层"会接收点击"的节点，是不是目标本身或子孙 ----
  var tops = L.stage._childs || L.stage.children || [];
  var 顶层 = null;
  for (var i = tops.length-1; i >= 0; i--){
    var q = pick(tops[i], cx, cy, 0);
    if (q && q.mouseEnabled !== false){ 顶层 = q; break; }
  }
  // 只有「会吃点击、不是目标祖先、也不是全屏底板」的层才算真遮挡。
  // 全屏底板本身就是当前页面（它的子节点才是内容），不能算遮挡 ——
  // 今天政务页「前往」的舞台 y=1100 已超出 stage 高，hitTest 只能返回底板，
  // 按老逻辑就误判成"被盖住"，其实按钮就在屏幕底部、用户点得到。
  var 遮挡 = 顶层 ? (!是容器(顶层) && 有事件(顶层) && !是祖先(顶层, 目标)) : true;

  return JSON.stringify({
    ok: true,
    文字: it.文, 精确: it.文 === kw,
    类: (目标.constructor && 目标.constructor.name) || "?",
    框: [Math.round(r[0]), Math.round(r[1]), Math.round(r[2]), Math.round(r[3])],
    尺寸: [Math.round(目标.width||0), Math.round(目标.height||0)],
    可点: 可点(目标), 遮挡: 遮挡,
    屏外: 用屏外,
    顶层类: 顶层 ? ((顶层.constructor && 顶层.constructor.name) || "?") : "",
    总数: 列表.length
  });
})
"""


def 找(g, 文字, 序号=0):
    """只查不点。返回 dict：文字/类/框/尺寸/可点/遮挡/总数"""
    raw = g.eval("(%s)(%s,%d)" % (JS.strip(), json.dumps(文字, ensure_ascii=False), int(序号)))
    if not raw:
        return {"ok": False, "err": "eval 返回空"}
    return json.loads(raw)


def 点(g, 文字, 序号=0, 验证=True, 等=0.35, 允许模糊=True, 允许遮挡=False):
    """点一个"文字所属的真实按钮"。

    返回 (是否成功, 详情 dict)。详情里带 文字/框/尺寸/遮挡，便于排查。
    失败时不点，直接返回原因 —— 这就是"不点空"的保证。
    """
    import time
    import 找字

    d = 找(g, 文字, 序号)
    if not d.get("ok"):
        return (False, d)
    if not 允许模糊 and not d.get("精确"):
        d["原因"] = "只找到模糊匹配「%s」，拒绝点击" % d.get("文字")
        return (False, d)
    if not d.get("可点"):
        d["原因"] = "找到文字，但往上没有可点按钮"
        return (False, d)
    if d.get("屏外"):
        d["原因"] = "只找到屏幕外的「%s」（隐藏页里的重复项），点了必然空" % d.get("文字")
        return (False, d)
    if d.get("遮挡") and not 允许遮挡:
        d["原因"] = "按钮被其它层盖住（最上层是 %s），点了不会有反应" % d.get("顶层类")
        return (False, d)

    框 = d["框"]
    cx = (框[0] + 框[2]) / 2.0
    cy = (框[1] + 框[3]) / 2.0
    点x, 点y = 找字.转(cx, cy)
    d["点"] = (点x, 点y)

    if not 验证:
        g.tap(点x, 点y, hold_ms=110)
        return (True, d)

    # ---- 5) 点完等一帧，确认界面真的变了 ----
    前 = 找字.文本快照(g) if hasattr(找字, "文本快照") else None
    g.tap(点x, 点y, hold_ms=110)
    time.sleep(等)
    后 = 找字.文本快照(g) if 前 is not None else None
    if 前 is not None and 后 is not None:
        d["变化"] = (前 != 后)
        if 前 == 后:
            d["原因"] = "点了但界面文字没变化（可能按钮无响应）"
            return (False, d)
    return (True, d)


def 文本(g):
    """当前界面全部可见文字（用于验证/调试）"""
    import 找字
    if hasattr(找字, "文本快照"):
        return 找字.文本快照(g)
    return frozenset(x["text"] for x in 找字.找(g, "", 上限=3000))
