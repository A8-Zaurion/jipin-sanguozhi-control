# -*- coding: utf-8 -*-
"""弹窗.py —— 自动清掉游戏弹出来的运营弹窗（左总 2026-11-11 09:0x「老是跳一些东西出来」）

游戏每天会自己弹一堆东西：国战表彰、活动预告、限时礼包、充值页、签到提醒……
以前的做法是**碰到了再说**，于是表现成「点不动 / 走错页 / 莫名其妙进了充值页」。

三层处理，顺序不能乱：
  ① 付费页（字面含 充值 / 赠送 / ￥ / 确认支付 / 首充）→ **只点 btn_close**，
     绝不点任何购买/确认按钮。这是硬红线。
  ② 有免费奖励页（国战表彰 / 获得奖励 / 点击任意区域关闭）→ 先领再关。
  ③ 其它浮层 → 找 name 含 close 的按钮点掉；没有就点屏幕空白处。

接口：
    弹窗.有付费(g)          -> bool
    弹窗.关付费(g)          -> (ok, 说明)     只点 close，别的一概不碰
    弹窗.清(g, 最多=5)      -> (关掉几个, 说明)
用法：进场后、每条流程开始前各调一次 弹窗.清(g)。

节点事实（2026-11-11 09:0x 实测）：
    · 关闭按钮 name = `btn_close`，无文字，尺寸约 75x41；
    · 整个游戏**没有 onClick**，全部靠坐标点（鼠标事件），触摸对地图无效。
"""
import time

# ★ 2026-11-11 10:1x 收窄：原来把「赠送」也算付费词，结果**武将详情页**里
#   有「赠送」两个字就被判成付费页，误报「在付费页但找不到 btn_close」。
#   现在只认真正只在充值页出现的强特征，宁可漏判也不误判（漏判由「有 ￥」兜住）。
付费词 = ("充值", "￥", "确认支付", "首充", "立即购买", "支付订单")

JS_关 = r"""
(function(){
  var L = window.frames[1] && window.frames[1].Laya;
  if (!L) return JSON.stringify({ok:false});
  function 可见(n){ var q=n,k=0; while(q&&k++<60){ try{ if(q.visible===false) return false; }catch(e){} q=q.parent; } return true; }
  var 找=[];
  function walk(n,d){
    if(!n||d>60) return;
    try{
      var nm=String(n.name||'');
      if(/close/i.test(nm) && 可见(n) && n.width>10 && n.height>10){
        var pt=null; try{ pt=n.localToGlobal(new L.Point(0,0)); }catch(e){}
        if(pt) 找.push({nm:nm, x:Math.round(pt.x), y:Math.round(pt.y),
                        w:Math.round(n.width), h:Math.round(n.height)});
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0);
  // 取最靠上的那颗（弹窗关钮通常在左上，y 最小）
  找.sort(function(a,b){ return a.y - b.y; });
  return JSON.stringify({ok:true, n:找.length, 按钮:找.slice(0,4)});
})()
"""


def _字(g):
    import 认屏
    return [w.strip() for w in 认屏.字面(g) if w.strip()]


def 有付费(g):
    """当前页面是不是真的付费/充值页（只判字面，不动任何东西）。

    ★ 2026-11-11 10:1x 两次修误判，教训写在这：
      ① 不能用「赠送」——武将详情页里也有，误报；
      ② 不能用单个词「首充」——**世界地图左侧活动栏常驻「首充特惠」入口**，
         一判就永远「在付费页」，守卫会乱关东西。
      ⇒ 判据改成组合：有 ￥ / 确认支付 / 支付订单 直接算；
        或者「充值」和「带数字的元价位」同时出现才算。宁可漏判，不可误判。
    """
    W = _字(g)
    合 = "".join(W)
    if "￥" in 合 or "确认支付" in 合 or "支付订单" in 合:
        return True
    if "充值" in 合:
        for w in W:
            if "元" in w and any(c.isdigit() for c in w):
                return True
    return False


def _关钮(g):
    import json
    r = g.eval(JS_关)
    try:
        d = json.loads(r)
    except Exception:
        return []
    return d.get("按钮") or []


def _点(g, sx, sy, 后等=1.4):
    import 坐标
    坐标.标定(g)
    cx, cy = 坐标.转(sx, sy)
    cx, cy = round(float(cx), 2), round(float(cy), 2)
    g._call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": cx, "y": cy, "button": "none"})
    time.sleep(0.06)
    g._call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": cx, "y": cy,
                                        "button": "left", "clickCount": 1})
    time.sleep(0.06)
    g._call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": cx, "y": cy,
                                        "button": "left", "clickCount": 1})
    time.sleep(后等)


def 关付费(g):
    """只在付费页里点关闭按钮，别的一概不碰。返回 (ok, 说明)"""
    if not 有付费(g):
        return (True, "不是付费页")
    钮 = _关钮(g)
    if not 钮:
        return (False, "🔴 在付费页但找不到 btn_close —— 停手，等人工处理")
    b = 钮[0]
    _点(g, b["x"] + b["w"] // 2, b["y"] + b["h"] // 2, 后等=1.6)
    还在 = 有付费(g)
    return (not 还在, "点 %s(%d,%d) → %s" % (b["nm"], b["x"], b["y"],
                                            "已关掉" if not 还在 else "🔴 没关掉"))


def 清(g, 最多=5, 打印=True):
    """把当前浮层清干净。返回 (关掉次数, 说明)。

    ★ 遇付费页优先、且只点 close（红线）；领奖页先领再关；其余点 close。
    """
    关掉 = 0
    记 = []
    for i in range(最多):
        if 有付费(g):
            ok, 说 = 关付费(g)
            记.append("付费页：" + 说)
            if 打印:
                print("   [弹窗] 🔴 " + 说, flush=True)
            if not ok:
                break
            关掉 += 1
            continue
        钮 = _关钮(g)
        if not 钮:
            break
        b = 钮[0]
        _点(g, b["x"] + b["w"] // 2, b["y"] + b["h"] // 2, 后等=1.3)
        关掉 += 1
        记.append("关 %s(%d,%d)" % (b["nm"], b["x"], b["y"]))
        if 打印:
            print("   [弹窗] 关 %s @(%d,%d)" % (b["nm"], b["x"], b["y"]), flush=True)
    说 = "；".join(dict.fromkeys(记)) or "没有可关的浮层"
    return (关掉, 说)


def 领并关(g, 打印=True):
    """国战表彰 / 获得奖励 这类「有奖励还有关闭」的弹窗：先领，再关。"""
    import 调
    W = _字(g)
    领过 = False
    if any("领取奖励" == w for w in W):
        ok, d = 调.点字(g, "领取奖励", 后等=2.0)
        if 打印:
            print("   [弹窗] 领国战表彰：%s" % ("成功" if ok else "没点到"), flush=True)
        领过 = bool(ok)
    n, 说 = 清(g, 打印=打印)
    return (领过 or n > 0, "领=%s；清=%s" % (领过, 说))
