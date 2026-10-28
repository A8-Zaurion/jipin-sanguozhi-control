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
  // ⚠ 必须同时看 text 和 label：Laya 的 Button 把文字放在 label 里，
  //   只读 text 会"看不见按钮"（钮.py 早就踩过这个坑，点字这里以前也漏了）。
  //   同一个节点 text 和 label 可能相同，所以每个节点只判一次，不做双重入列。
  var 精确 = [], 模糊 = [];
  function walk(n, d, 可点祖先){
    if (!n || d > 40) return;
    if (!有效(n)) return;
    var 本可点 = 可点(n) ? n : 可点祖先;
    var t = (typeof n.text === "string") ? n.text : "";
    var lb = (typeof n.label === "string") ? n.label : "";
    var 命中文 = "";
    if (t && t.indexOf(kw) >= 0) 命中文 = t;
    else if (lb && lb.indexOf(kw) >= 0) 命中文 = lb;
    if (命中文){
      var it = {文: 命中文, 目标: 本可点 || n, 自身: n, 来源: (命中文 === t ? "text" : "label")};
      if (命中文 === kw) 精确.push(it); else 模糊.push(it);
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
  var r自身 = 框(it.自身);
  var cx = (r[0] + r[2]) / 2, cy = (r[1] + r[3]) / 2;

  // ---- 2) 点击前校验：这个点上最上层"会吃点击"的是谁 ----
  var tops = L.stage._childs || L.stage.children || [];
  var 顶层 = null;
  for (var i = tops.length-1; i >= 0; i--){
    var q = pick(tops[i], cx, cy, 0);
    if (q && q.mouseEnabled !== false && 有效(q)){ 顶层 = q; break; }
  }
  // 实机发现的第三种页面写法：**整页一个处理器**。
  // 登录页/公告页所有节点 mouseEnabled 都是 false，由一层全屏容器统一接触摸，
  // 按钮只是"画"上去的。这种页面按老逻辑会算出"没有可接点击的层"→判成被遮挡 → 一次都点不了。
  // 所以：找不到顶层时，再看有没有"全屏且挂了事件"的容器；有就说明这一页自己处理触摸。
  var 无处理器 = false, 容器层 = "";
  if (!顶层){
    无处理器 = true;
    for (var i2 = tops.length-1; i2 >= 0; i2--){
      var q2 = pick(tops[i2], cx, cy, 0);
      if (q2 && 是容器(q2) && 有事件(q2)){ 容器层 = (q2.constructor && q2.constructor.name) || "?"; break; }
    }
  }
  // 只有「会吃点击、不是目标祖先、也不是全屏底板」的层才算真遮挡。
  // 全屏底板本身就是当前页面（它的子节点才是内容），不能算遮挡 ——
  // 政务页「前往」舞台 y=1100 超出 stage 高，hitTest 只能返回底板，
  // 按老逻辑就误判成"被盖住"，其实按钮就在屏幕底部、用户点得到。
  var 遮挡 = 顶层 ? (!是容器(顶层) && 有事件(顶层) && !是祖先(顶层, 目标)) : false;
  var 有效alpha = 有效(目标);

  return JSON.stringify({
    ok: true,
    文字: it.文, 精确: it.文 === kw, 来源: it.来源,
    类: (目标.constructor && 目标.constructor.name) || "?",
    框: [Math.round(r[0]*10)/10, Math.round(r[1]*10)/10,
         Math.round(r[2]*10)/10, Math.round(r[3]*10)/10],
    尺寸: [Math.round(目标.width||0), Math.round(目标.height||0)],
    自身框: [Math.round(r自身[0]*10)/10, Math.round(r自身[1]*10)/10,
             Math.round(r自身[2]*10)/10, Math.round(r自身[3]*10)/10],
    可点: 可点(目标), 遮挡: 遮挡, 屏外: 用屏外,
    透明度: Math.round(有效alpha * 100) / 100,
    顶层类: 顶层 ? ((顶层.constructor && 顶层.constructor.name) || "?") : "",
    顶层可点: 顶层 ? 有事件(顶层) : false,
    顶层全屏: 顶层 ? 是容器(顶层) : false,
    整页处理: 无处理器, 容器层类: 容器层,
    总数: 列表.length
  });
})
"""


# ============ 安全护栏（2026-10-28 12:20，支付页事故后加在"点"这一层） ============
# 为什么放在这里：以前只有 任务.跑 里查危险词，我绕过它直接调 点字.点 就点进了充值页。
# 护栏必须在最底层，任何调用路径都拦得住。
强危险 = ("微信支付", "支付宝", "确认购买", "立即购买", "付款方式",
          "确认支付", "余额不足", "元宝不足", "订单号")
弱危险 = ("充值", "赠送 国家红包", "首充", "礼包", "特惠")

# 弱危险页面里，只禁"花钱/被引导去支付"的动作；点升级、前往、确定这些照常
花钱词 = ("领取", "购买", "充值", "抽取", "寻宝", "祈福", "夺宝", "首充", "买")

大框上限 = 150      # 超过这个尺寸的"文字目标"多半是多行合并卡片，不是按钮


def 危险等级(g):
    """返回 (等级, 命中词)。等级："强" / "弱" / ""

    强 = 支付/订单层，一律不许点任何东西
    弱 = 有充值入口的页面，只许点关闭/返回
    """
    try:
        import 认屏
        字 = 认屏.字面(g)
    except Exception:
        return ("", [])
    强 = [w for w in 强危险 if any(w in x for x in 字)]
    if 强:
        return ("强", 强)
    弱 = [w for w in 弱危险 if any(w in x for x in 字)]
    if 弱:
        return ("弱", 弱)
    return ("", [])


def 找(g, 文字, 序号=0):
    """只查不点。返回 dict：文字/类/框/尺寸/可点/遮挡/透明度/总数（框是舞台坐标）"""
    raw = g.eval("(%s)(%s,%d)" % (JS.strip(), json.dumps(文字, ensure_ascii=False), int(序号)))
    if not raw:
        return {"ok": False, "err": "eval 返回空"}
    return json.loads(raw)


def _指纹(g):
    import 找字
    return 找字.指纹(g)


def _等变化(g, 前, 超时, 期望, 间隔=0.035, 自变=False):
    """点后校验：轮询指纹，等到"状态真的变了"或"期望文字出现"。返回 (成功, 说明)

    两道保险：
      1. 变化要"稳得住"：再读一次，如果又变回点击前的样子（动画抖动/瞬时高亮），不算成功。
      2. 如果界面本来就在自己变（倒计时之类），变化不能证明是点击造成的 → 如实标注，
         不硬说成功（除非调用方给了 期望 这种与点击强相关的判据）。
    """
    import 找字
    t0 = time.time()
    while time.time() - t0 < 超时:
        if 期望:
            words = [期望] if isinstance(期望, str) else list(期望)
            # 用 点字.找 判定，这样 label 型按钮（文字在 label 里）也算数
            if all(找(g, w).get("ok") for w in words):
                return (True, "出现「%s」" % "/".join(words))
        else:
            今 = _指纹(g)
            if 今 != 前:
                time.sleep(0.09)
                if _指纹(g) == 前:
                    return (False, "变化是瞬时的（又变回去了）")
                if 自变:
                    return (True, "界面变化 %s→%s（但界面本来就在动，未证实是点击造成）"
                            % (前[0], 今[0]))
                return (True, "界面变化 %s→%s" % (前[0], 今[0]))
        time.sleep(间隔)
    # 超时后再宽限一次：有些按钮响应慢（服务端确认/网络），0.8s 不够就白判失败
    time.sleep(0.25)
    if 期望:
        words = [期望] if isinstance(期望, str) else list(期望)
        if all(找(g, w).get("ok") for w in words):
            return (True, "出现「%s」（宽限期内）" % "/".join(words))
    elif _指纹(g) != 前:
        return (True, "宽限期后才变化")
    return (False, "等了 %.1fs 界面没变" % (超时 + 0.25))


def _点舞台(g, cx, cy, 验证, 超时, 期望, hold_ms=70):
    """真正的点击 + 后校验。cx, cy 是舞台坐标。"""
    if not 验证:
        g.tap(cx, cy, hold_ms=hold_ms, 后等=0)
        time.sleep(0.12)
        return (True, "未校验")
    前 = _指纹(g)
    time.sleep(0.06)
    自变 = (_指纹(g) != 前)      # 界面本来就在动？（倒计时、动画）
    g.tap(cx, cy, hold_ms=hold_ms, 后等=0)
    ok, 说明 = _等变化(g, 前, 超时, 期望, 自变=自变)
    return (ok, 说明)


def 点(g, 文字, 序号=0, 验证=True, 超时=0.8, 期望=None, 允许模糊=True,
      允许遮挡=False, hold_ms=70, 点自身=False, 页面=None):
    """点一个"文字所属的真实按钮"。返回 (是否成功, 详情 dict)。

    成功 = 点击前校验全过 + 点击后游戏状态确实变了。失败直接返回原因，
    **绝不换坐标重试**（盲试正是以前点开充值页、点空的原因）。

    · 序号 是「屏内候选」里的序号：屏幕外的隐藏页副本会先被过滤掉，
      所以同名多处时 序号=1 指的是屏幕上第 2 个，不是 UI 树里第 2 个。
    · 文字同时匹配 text 和 label（Laya 的 Button 文字放在 label 里）。
    · 超时到点后还会宽限 0.25s 再复核一次（有些按钮要等服务端确认）。
    """
    # ---- 护栏 0：页面守卫（左总 2026-10-28 12:40 定的铁律）----
    # "不在指定页面就不要点，点了就是无效、甚至可能点到充值"。
    # 所以每个动作都可以声明它只属于哪个页面；页面不对，一次都不发。
    if 页面:
        try:
            import 认屏
            现在 = 认屏.认(g)
        except Exception:
            现在 = "未知"
        if 现在 != 页面:
            return (False, {"ok": False, "当前页面": 现在,
                            "原因": "当前在「%s」，不是指定的「%s」，不点" % (现在, 页面)})

    # ---- 护栏 1：危险页一律不点（强危险什么都不点，弱危险只许离开）----
    等级, 命中 = 危险等级(g)
    if 等级 == "强":
        return (False, {"ok": False, "原因": "支付/订单页（命中：%s），拒绝任何点击"
                        % "、".join(命中[:3])})
    # 弱危险页面（有"首充/特惠"角标）**不直接拒**：主城也挂着这种角标，
    # 一棍子打死会连正常「领取」都点不了（实测踩过）。
    # 真正该看的是"屏幕是不是白底的支付/活动页" —— 交给下面的白底检测决定。

    # ---- 护栏 2：花钱类动作前，先截图确认屏幕上没有原生白底弹层 ----
    # 微信的支付/订单面板不在 Laya 里，字面读不到。只能靠"白底占比"认出来。
    # 实测游戏页 5~15%，支付页 64%，活动页 66% —— 阈值 25%（在 原生层.py 里）。
    # 只在"会花钱"的字上付这 400ms，普通点击不付。
    if any(w in 文字 for w in 花钱词):
        try:
            import 原生层
            是, 比例 = 原生层.是支付层(g)
            if 是:
                d0 = {"ok": False, "白占比": round(比例 * 100, 1),
                      "原因": "屏幕上有白底弹层（白占比 %.0f%%，多半是支付/活动页），拒绝点「%s」"
                              % (比例 * 100, 文字)}
                return (False, d0)
        except Exception:
            pass

    d = 找(g, 文字, 序号)
    if not d.get("ok"):
        return (False, d)
    if not 允许模糊 and not d.get("精确"):
        d["原因"] = "只找到模糊匹配「%s」，拒绝点击" % d.get("文字")
        return (False, d)
    if not d.get("可点") and not d.get("整页处理"):
        d["原因"] = "找到文字，但往上没有可点按钮（没挂点击事件）"
        return (False, d)
    if not d.get("可点") and d.get("整页处理"):
        d["说明"] = "整页由 %s 统一处理器接管，按坐标点" % (d.get("容器层类") or "全屏容器")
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
    尺寸 = d.get("尺寸") or [0, 0]
    if 尺寸[0] > 大框上限 and 尺寸[1] > 大框上限:
        d["原因"] = ("目标框 %dx%d 太大（多半是多行合并的卡片，不是按钮），拒绝点击"
                     % (尺寸[0], 尺寸[1]))
        return (False, d)
    # 点自身=True：按"文字自己的框"点。地图上的建筑名就是这种情况 ——
    # 它的可点祖先是整页容器（框 = 全屏），按目标中心点会点到屏幕正中。
    if 点自身 and d.get("自身框"):
        框 = d["自身框"]
        d["用了自身框"] = True
    cx = (框[0] + 框[2]) / 2.0
    cy = (框[1] + 框[3]) / 2.0
    d["点"] = (round(cx, 1), round(cy, 1))

    ok, 说明 = _点舞台(g, cx, cy, 验证, 超时, 期望, hold_ms)
    d["校验"] = 说明
    if not ok:
        d["原因"] = "点了但" + 说明 + "（不换位置硬试）"
    return (ok, d)


def 点框(g, 框, 验证=True, 超时=0.8, 期望=None, hold_ms=70):
    """已经拿到控件框（舞台坐标 [x0,y0,x1,y1]）时直接点框中心 + 同样校验。"""
    cx = (框[0] + 框[2]) / 2.0
    cy = (框[1] + 框[3]) / 2.0
    ok, 说明 = _点舞台(g, cx, cy, 验证, 超时, 期望, hold_ms)
    return (ok, {"点": (round(cx, 1), round(cy, 1)), "校验": 说明,
                 "原因": "" if ok else "点了但" + 说明})


def 点坐标(g, cx, cy, 验证=True, 超时=0.8, 期望=None, hold_ms=70):
    """只有坐标（舞台）时的最后手段 —— 仍然带后校验，点空了会如实报 False。"""
    ok, 说明 = _点舞台(g, cx, cy, 验证, 超时, 期望, hold_ms)
    return (ok, {"点": (round(cx, 1), round(cy, 1)), "校验": 说明})


def 文本(g):
    """当前界面全部可见文字（用于验证/调试）"""
    import 找字
    return 找字.文本快照(g)
