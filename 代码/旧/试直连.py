# -*- coding: utf-8 -*-
"""试点字2：绕过 Laya 的 event API，直接调按钮自己的 clickHandler。"""
import json
import sys

import 连接

JS = """
(function(kw){
  var L = window.frames[1].Laya;
  var hit = null, n = 0;
  function walk(nd, d){
    if (!nd || d > 60 || hit || n > 40000) return;
    n++;
    if (typeof nd.text === "string" && nd.text.indexOf(kw) >= 0 && nd.visible !== false){ hit = nd; return; }
    var ch = nd._childs || nd.children;
    if (ch) for (var i = 0; i < ch.length; i++){ walk(ch[i], d+1); if (hit) return; }
  }
  walk(L.stage, 0);
  if (!hit) return JSON.stringify({err:"notFound"});
  var info = [], nd = hit.parent, done = "none";
  for (var k = 0; k < 4 && nd; k++){
    var t = (nd.constructor && nd.constructor.name) || "?";
    var hasCH = !!nd.clickHandler, hasEv = !!(nd._events && Object.keys(nd._events).length);
    info.push({lvl:k, type:t, clickHandler:hasCH, events:hasEv});
    if (done === "none"){
      if (hasCH && nd.clickHandler && typeof nd.clickHandler.run === "function"){
        try { nd.clickHandler.run(); done = "clickHandler@L" + k; }
        catch(e){ done = "err1:" + e.message; }
      } else if (hasEv){
        try { nd.event("click"); done = "event@L" + k; }
        catch(e){ done = "err2:" + e.message; }
      }
    }
    nd = nd.parent;
  }
  return JSON.stringify({chain: info, done: done});
})
"""


def 主():
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        kw = sys.argv[1] if len(sys.argv) > 1 else "征战"
        import 找字
        前 = 找字.文本快照(g)
        d = json.loads(g.eval("(%s)(%s)" % (JS.strip(), json.dumps(kw, ensure_ascii=False))))
        print("链路:", d.get("chain"))
        print("执行:", d.get("done"))
        import time
        time.sleep(1.2)
        后 = 找字.文本快照(g)
        print("文字 前%d 后%d 新增:%s" % (len(前), len(后), list(后 - 前)[:6]))
    finally:
        g.close()


if __name__ == "__main__":
    主()
