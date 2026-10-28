# -*- coding: utf-8 -*-
"""
点字.py —— 直接触发控件事件，不模拟触摸、不用坐标（左总 19:00：JS 往深了做）

思路：
  找到文字节点 → 往上找"挂了 click 事件"的祖先（按钮本体）→ 直接 node.event('click')
  好处：不受窗口尺寸、相机、坐标换算影响；地图上的对象理论上也能点。

用法
  python 点字.py 征战            # 只探测：这颗字挂在哪个可点祖先上
  python 点字.py 征战 --点        # 直接触发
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
    if (!nd || d > 60 || hit || n > 40000) return;
    n++;
    if (typeof nd.text === "string" && nd.text.indexOf(kw) >= 0 && nd.visible !== false){
      hit = nd; return;
    }
    var ch = nd._childs || nd.children;
    if (ch) for (var i = 0; i < ch.length; i++){ walk(ch[i], d+1); if (hit) return; }
  }
  walk(L.stage, 0);
  if (!hit) return JSON.stringify({err:"notFound"});
  var out = [], nd = hit, clicked = null;
  for (var k = 0; k < 6 && nd; k++){
    var has = false;
    try { has = !!(nd.hasListener && nd.hasListener("click")); } catch(e){ has = false; }
    out.push({lvl:k, type:(nd.constructor&&nd.constructor.name)||"?",
              w:Math.round(nd.width||0), h:Math.round(nd.height||0), 可点:has});
    if (has && !clicked && doClick){
      try { nd.event("click"); clicked = k; } catch(e){ clicked = "err:" + e.message; }
    }
    nd = nd.parent;
  }
  return JSON.stringify({chain: out, clicked: clicked});
})
"""


def 点字(g, 关键字, 触发=False):
    js = "(%s)(%s,%s)" % (JS.strip(), json.dumps(关键字, ensure_ascii=False),
                          "true" if 触发 else "false")
    return json.loads(g.eval(js))


def 主():
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        触发 = "--点" in sys.argv
        kw = sys.argv[1] if len(sys.argv) > 1 else "征战"
        d = 点字(g, kw, 触发)
        if d.get("err"):
            print("失败:", d["err"])
            return 1
        for c in d["chain"]:
            print("  L%d %-16s %dx%d %s" % (c["lvl"], c["type"][:16], c["w"], c["h"],
                                           "★可点" if c["可点"] else ""))
        print("触发结果:", d.get("clicked"))
    finally:
        g.close()
    return 0


if __name__ == "__main__":
    sys.exit(主())
