# -*- coding: utf-8 -*-
"""
点字.py —— 唯一的"点一个东西"原子函数（左总 2026-10-28 第二 + 第四优先级）

解决的问题
  文字位置 ≠ 真实按钮（实测差 13~20px）；hitTest 会把被盖住的按钮判成可点；
  点空了却没人知道，就当成成功继续往下跑 —— 这才是"无效点击"和"假通过"的来源。

两层校验，缺一不可
  点击前（JS 端只读，一次往返）：
      visible 整条祖先链都开着 / 有效 alpha > 0.5 / mouseEnabled !== false / w,h > 0 /
      真的挂了点击事件 / 该点最上层不是"别的会吃点击的层"（全屏底板和 mouseEnabled=false 不算遮挡）
      任何一条不过 → 不点，直接返回原因。**绝不换坐标盲试。**
  点击后（Python 端轮询，最多 超时 秒）：
      读界面指纹（text+label+skin 的哈希，约 15ms）→ 与点击前比对；
      也可以用 期望="升级中" 这种更硬的判据（指定文字必须出现）。
      状态真的变了才算成功；没变就是失败，不掩盖、不重试。

用法
    点字.点(g, "任务")                    # 最常用，返回 (OK, 详情)
    点字.点(g, "前往", 序号=1)            # 同名多处取第 2 个
    点字.点(g, "领取", 期望="恭喜")        # 点完必须出现"恭喜"才算成功
    点字.点(g, "系统", 验证=False)        # 有些点击本来就不改界面
    点字.点框(g, [x0,y0,x1,y1])           # 已经拿到框，直接点框中心 + 同样校验
    点字.找(g, "领取")                    # 只看，不点

坐标：全程舞台坐标。tap 内部换算一次（坐标.py），本文件不做任何换算。
"""
import json
import time

JS = r"""
(function(kw, idx){
  var L = window.frames[1].Laya, P = L.Point;
  if (!L) return JSON.stringify({ok:false, err:"no Laya"});
  var SW = L.stage.width, SH = L.stage.height;

  // ---- 有效可见性：把祖先链的 visible/alpha 一起乘下来，父层半透明子层也算半透明 ----
  function 有效(n){
    var a = 1.0, p = n;
    for (var k = 0; k < 60 && p; k++){
      if (p.visible === false) return 0;
      var v = (typeof p.alpha === "number") ? p.alpha : 1;
      a *= v;
      if (a <= 0.001) return 0;
      p = p.parent;
    }
    return a;                     // 返回有效 alpha
  }
  function 有事件(n){
    try { return !!((n._events && Object.keys(n._events).length) || n.clickHandler); }
    catch(e){ return false; }
  }
  function 可点(n){
    try {
      if (!n || n.mouseEnabled === false) return false;
      var w = n.width || 0, h = n.height || 0;
      if (w <= 0 || h <= 0) return false;
      return 有事件(n);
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
    if (!n || d > 40 || n.visible === false) return null;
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
  function 是容器(n){
    var w = n.width || 0, h = n.height || 0;
    return w >= SW * 0.9 && h >= SH * 0.9;   // 页面底板/蒙层这类全屏节点
  }

  // ---- 1) 收集文字节点，同时记住"往上第一个可点的祖先" ----
  var 精确 = [], 模糊 = [];
  function walk(n, d, 可点祖先){
    if (!n || d > 40) return;
    if (!有效(n)) return;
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

  // 优先挑「框在舞台内」的候选：同名常有多份（隐藏页里也有一份），
  // 隐藏那份坐标会跑到 y>舞台高，选它必然点空。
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

  // ---- 2) 点击前校验：这个点上最上层"会吃点击"的是谁 ----
  var tops = L.stage._childs || L.stage.children || [];
  var 顶层 = null;
  for (var i = tops.length-1; i >= 0; i--){
    var q = pick(tops[i], cx, cy, 0);
    if (q && q.mouseEnabled !== false && 有效(q)){ 顶层 = q; break; }
  }
  // 只有「会吃点击、不是目标祖先、也不是全屏底板」的层才算真遮挡。
  // 全屏底板本身就是当前页面（它的子节点才是内容），不能算遮挡 ——
  // 政务页「前往」舞台 y=1100 超出 stage 高，hitTest 只能返回底板，
  // 按老逻辑就误判成"被盖住"，其实按钮就在屏幕底部、用户点得到。
  var 遮挡 = 顶层 ? (!是容器(顶层) && 有事件(顶层) && !是祖先(顶层, 目标)) : true;
  var 有效alpha = 有效(目标);

  return JSON.stringify({
    ok: true,
    文字: it.文, 精确: it.文 === kw,
    类: (目标.constructor && 目标.constructor.name) || "?",
    框: [Math.round(r[0]*10)/10, Math.round(r[1]*10)/10,
         Math.round(r[2]*10)/10, Math.round(r[3]*10)/10],
    尺寸: [Math.round(目标.width||0), Math.round(目标.height||0)],
    可点: 可点(目标), 遮挡: 遮挡, 屏外: 用屏外,
    透明度: Math.round(有效alpha * 100) / 100,
    顶层类: 顶层 ? ((顶层.constructor && 顶层.constructor.name) || "?") : "",
    总数: 列表.length
  });
})
"""


def 找(g, 文字, 序号=0):
    """只查不点。返回 dict：文字/类/框/尺寸/可点/遮挡/透明度/总数（框是舞台坐标）"""
    raw = g.eval("(%s)(%s,%d)" % (JS.strip(), json.dumps(文字, ensure_ascii=False), int(序号)))
    if not raw:
        return {"ok": False, "err": "eval 返回空"}
    return json.loads(raw)


def _指纹(g):
    import 找字
    return 找字.指纹(g)


def _等变化(g, 前, 超时, 期望, 间隔=0.05):
    """点后校验：轮询指纹，等到"状态真的变了"或"期望文字出现"。返回 (成功, 说明)

    变化还要"稳得住"：再读一次，如果又变回点击前的样子（动画抖动/瞬时高亮），
    就不算成功 —— 这是防"假通过"的第二道锁。
    """
    import 找字
    t0 = time.time()
    while time.time() - t0 < 超时:
        if 期望:
            words = [期望] if isinstance(期望, str) else list(期望)
            if all(找字.找(g, w, 上限=1) for w in words):
                return (True, "出现「%s」" % "/".join(words))
        else:
            今 = _指纹(g)
            if 今 != 前:
                time.sleep(0.09)
                if _指纹(g) == 前:
                    return (False, "变化是瞬时的（又变回去了）")
                return (True, "界面变化 %s→%s" % (前[0], 今[0]))
        time.sleep(间隔)
    return (False, "等了 %.1fs 界面没变" % 超时)


def _点舞台(g, cx, cy, 验证, 超时, 期望, hold_ms=110):
    """真正的点击 + 后校验。cx, cy 是舞台坐标。"""
    前 = _指纹(g) if 验证 else None
    g.tap(cx, cy, hold_ms=hold_ms, 后等=0)
    if not 验证:
        time.sleep(0.12)
        return (True, "未校验")
    ok, 说明 = _等变化(g, 前, 超时, 期望)
    return (ok, 说明)


def 点(g, 文字, 序号=0, 验证=True, 超时=0.8, 期望=None, 允许模糊=True,
      允许遮挡=False, hold_ms=110):
    """点一个"文字所属的真实按钮"。返回 (是否成功, 详情 dict)。

    成功 = 点击前校验全过 + 点击后游戏状态确实变了。失败直接返回原因，
    **绝不换坐标重试**（盲试正是以前点开充值页、点空的原因）。
    """
    d = 找(g, 文字, 序号)
    if not d.get("ok"):
        return (False, d)
    if not 允许模糊 and not d.get("精确"):
        d["原因"] = "只找到模糊匹配「%s」，拒绝点击" % d.get("文字")
        return (False, d)
    if not d.get("可点"):
        d["原因"] = "找到文字，但往上没有可点按钮（没挂点击事件）"
        return (False, d)
    if d.get("透明度", 1) <= 0.5:
        d["原因"] = "按钮有效透明度 %.2f ≤ 0.5（视觉上是隐藏的）" % d.get("透明度", 0)
        return (False, d)
    if d.get("屏外"):
        d["原因"] = "只找到屏幕外的「%s」（隐藏页里的重复项），点了必然空" % d.get("文字")
        return (False, d)
    if d.get("遮挡") and not 允许遮挡:
        d["原因"] = "按钮被其它层盖住（最上层 %s），点了不会有反应" % d.get("顶层类")
        return (False, d)

    框 = d["框"]
    cx = (框[0] + 框[2]) / 2.0
    cy = (框[1] + 框[3]) / 2.0
    d["点"] = (round(cx, 1), round(cy, 1))

    ok, 说明 = _点舞台(g, cx, cy, 验证, 超时, 期望, hold_ms)
    d["校验"] = 说明
    if not ok:
        d["原因"] = "点了但" + 说明 + "（不换位置硬试）"
    return (ok, d)


def 点框(g, 框, 验证=True, 超时=0.8, 期望=None, hold_ms=110):
    """已经拿到控件框（舞台坐标 [x0,y0,x1,y1]）时直接点框中心 + 同样校验。"""
    cx = (框[0] + 框[2]) / 2.0
    cy = (框[1] + 框[3]) / 2.0
    ok, 说明 = _点舞台(g, cx, cy, 验证, 超时, 期望, hold_ms)
    return (ok, {"点": (round(cx, 1), round(cy, 1)), "校验": 说明,
                 "原因": "" if ok else "点了但" + 说明})


def 点坐标(g, cx, cy, 验证=True, 超时=0.8, 期望=None, hold_ms=110):
    """只有坐标（舞台）时的最后手段 —— 仍然带后校验，点空了会如实报 False。"""
    ok, 说明 = _点舞台(g, cx, cy, 验证, 超时, 期望, hold_ms)
    return (ok, {"点": (round(cx, 1), round(cy, 1)), "校验": 说明})


def 文本(g):
    """当前界面全部可见文字（用于验证/调试）"""
    import 找字
    return 找字.文本快照(g)
