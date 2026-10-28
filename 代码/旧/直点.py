# -*- coding: utf-8 -*-
"""
直点.py —— 不截图、不算坐标、不模拟触摸，直接触发控件事件（左总 19:06 定方向）

链路对比
  旧：截图(92ms) → 模型看图(1~3s) → 算坐标 → 模拟触摸
  新：读 UI 树(5ms) → 找文字 → 触发 click(≈0ms)
  少的正是"看图"这一步。

用法
  python 直点.py 征战            # 只探测，不点
  python 直点.py 征战 --点       # 触发并校验界面是否变化
"""
import json
import sys
import time

import 连接

JS = r"""
(function(kw, doClick){
  var L = window.frames[1].Laya;
  if (!L) return JSON.stringify({err:"noLaya"});
  var hit = null, n = 0;
  function walk(nd, d){
    if (!nd || d > 60 || hit || n > 50000) return;
    n++;
    if (typeof nd.text === "string" && nd.text.indexOf(kw) >= 0 && nd.visible !== false){
      hit = nd; return;
    }
    var ch = nd._childs || nd.children;
    if (ch) for (var i = 0; i < ch.length; i++){ walk(ch[i], d+1); if (hit) return; }
  }
  walk(L.stage, 0);
  if (!hit) return JSON.stringify({err:"notFound"});

  var info = [], nd = hit, fired = "none", cand = null, done = "none";
  for (var k = 0; k < 5 && nd; k++){
    var hasEv = !!(nd._events && Object.keys(nd._events).length);
    info.push({lvl:k, type:(nd.constructor&&nd.constructor.name)||"?",
               w:Math.round(nd.width||0), h:Math.round(nd.height||0), ev:hasEv});
    if (hasEv && !cand) cand = nd;
    nd = nd.parent;
  }
  if (doClick && cand){
    // 优先直接跑 Button 自带的点击回调（最接近"真点了"）
    try {
      if (cand.clickHandler && typeof cand.clickHandler.run === "function"){
        cand.clickHandler.run();
        done = "clickHandler.run()";
        return JSON.stringify({chain: info, fired: done});
      }
    } catch(e0){}
    // 其次：mousedown → mouseup → click 三连（Laya Button 常按这个顺序响应）
    try {
      var mk = function(t){ var e = new L.Event(t); e.touchId = 1; e.target = cand; return e; };
      cand.event("mousedown", mk("mousedown"));
      cand.event("mouseup", mk("mouseup"));
      cand.event("click", mk("click"));
      return JSON.stringify({chain: info, fired: "down+up+click"});
    } catch(e5){}
  }
  if (false){
    var ev = null;
    try { ev = new L.Event("click"); } catch(e){ ev = null; }
    if (!ev) { try { ev = new L.Event(L.Event.CLICK); } catch(e){} }
    if (ev){
      try { ev.touchId = 1; ev.target = cand; } catch(e){}
      try { cand.event("click", ev); fired = "event(click, Event)"; }
      catch(e1){
        try { cand.event(ev); fired = "event(Event)"; }
        catch(e2){
          try { cand.event("click"); fired = "event(\"click\")"; }
          catch(e3){ fired = "err:" + e3.message; }
        }
      }
    }
    // 再兜底：直接跑 Button 的 clickHandler
    if (fired.indexOf("err") === 0 || fired === "none"){
      try {
        if (cand.clickHandler && typeof cand.clickHandler.run === "function"){
          cand.clickHandler.run(); fired = "clickHandler.run()";
        }
      } catch(e4){ fired += " | ch:" + e4.message; }
    }
  }
  return JSON.stringify({chain: info, fired: fired});
})
"""


def 主():
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        import 找字
        找字.自标定(g)
        触发 = "--点" in sys.argv
        kw = sys.argv[1] if len(sys.argv) > 1 else "征战"
        前 = 找字.文本快照(g)
        d = json.loads(g.eval("(%s)(%s,%s)" % (JS.strip(),
                                               json.dumps(kw, ensure_ascii=False),
                                               "true" if 触发 else "false")))
        if d.get("err"):
            print("失败:", d["err"])
            return 1
        for c in d["chain"]:
            print("  L%d %-14s %3dx%-3d %s" % (c["lvl"], str(c["type"])[:14],
                                              c["w"], c["h"], "★有事件" if c["ev"] else ""))
        print("触发方式:", d.get("fired"))
        if 触发:
            time.sleep(1.2)
            后 = 找字.文本快照(g)
            print("文字 %d → %d，新增 %s" % (len(前), len(后), list(后 - 前)[:6]))
    finally:
        g.close()
    return 0


if __name__ == "__main__":
    sys.exit(主())
