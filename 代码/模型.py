# -*- coding: utf-8 -*-
"""
模型.py —— 直接调游戏业务模型（左总 2026-10-29 22:15「必须先想出来办法」）

为什么 UI 点击对地图层永远无效（已实测，别再试了）：
    地图上的气泡（bubble）宽度/高度都是 **0×0**，而 Laya 的命中检测就是矩形判断
    （见 InputManager：sp 的 (0,0,width,height) 矩形包含鼠标点才算命中）。
    0×0 的矩形包含不了任何点 → CDP 发 touch、发 mouse、发完整 touch 序列，全部点不中。
    这不是坐标不准，是它压根不在命中范围里。

真正的入口（从它自己的回调源码读出来的）：
    bubble 的 click 回调是
        function(){ this.clickHandler && this.clickHandler.run();
                    this.sceneMain && (wn.instance.isDown=!1,
                                       this.sceneMain.event("clickBubble", this)) }
    也就是说"点一下"最终作的事情，就是让业务层处理这个 bubble。

    而 bubble.model 就是业务模型，方法名直接暴露意图：
        在线奖励：canReward / getReward / getRewardCB / remainTime / rewardIndex
    实测：canReward=true 时调 model.getReward() → 0.6ms 完成，
          canReward 变 false、rewardIndex 0→1、remainTime 重置。

所以这个文件只做一件事：**按气泡找到 model，直接调它的方法**。
比 UI 点击快三个数量级，而且"该不该做"和"做成没有"都能从模型属性上直接读 —— 这就是正反馈。

用法：
    import 模型
    模型.列(g)                                  # 看地图上每个气泡的模型能干什么
    模型.读(g, "可领取", "canReward")             # 该不该领
    模型.调(g, "可领取", "getReward")             # 领（返回调用耗时）
    模型.有(g, "可领取")                          # 在不在
"""
import json


JS_基底 = r"""
__BASE__
"""

# 公共部分：找地图容器 + 找目标气泡。用 ASCII 变量名，避免语法坑。
JS_找 = r"""
(function(kw){
  var L = window.frames[1].Laya, C = null;
  (function w(x,d){
    if(!x||d>45||C) return;
    try{ if(x.mapGrid&&x.mapGrid.grids&&x.bubbles){ C=x; return; } }catch(e){}
    var c=x._childs||x.children; if(c) for(var i=0;i<c.length;i++) w(c[i],d+1);
  })(L.stage,0);
  if(!C) return JSON.stringify({e:"no map container"});
  function txt(n,d){
    if(!n||d>5) return "";
    var s="";
    if(typeof n.text==="string"&&n.text) s+=n.text+" ";
    if(typeof n.label==="string"&&n.label) s+=n.label+" ";
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) s+=txt(c[i],d+1);
    return s;
  }
  var B=C.bubbles, hit=null, idx=-1;
  if(typeof kw==="number"){ hit=B[kw]; idx=kw; }
  else {
    for(var i=0;i<B.length;i++){
      var b=B[i]; if(!b||b.visible===false) continue;
      var t=txt(b,0).replace(/\s+/g," ").trim();
      if(t.indexOf(kw)>=0){ hit=b; idx=i; break; }
    }
  }
  if(!hit) return JSON.stringify({e:"地图上没有含「"+kw+"」的气泡"});
  __TAIL__
})
"""


def _跑(g, kw, tail):
    js = JS_找.replace("__TAIL__", tail).strip()
    if isinstance(kw, int):
        expr = js + "(%d)" % kw
    else:
        expr = js + '("%s")' % str(kw).replace('"', '\\"')
    raw = g.eval(expr)
    return json.loads(raw) if isinstance(raw, str) else raw


def 有(g, 文字):
    d = _跑(g, 文字, "return JSON.stringify({ok:true, i:idx, 文:txt(hit,0).slice(0,30)});")
    return bool(d.get("ok")), d


def 列(g):
    """地图上每个气泡：文字 + 模型类名 + 可调方法（这是"这层能干什么"的清单）"""
    tail = r"""
  var out=[], seen={};
  for(var i=0;i<B.length;i++){
    var b=B[i]; if(!b||b.visible===false) continue;
    var t=txt(b,0).replace(/\s+/g," ").trim();
    if(!t) continue;
    var m=b.model, cls="", proto=[];
    if(m){
      try{ cls=(m.constructor&&m.constructor.name)||""; }catch(e){}
      try{
        proto=Object.getOwnPropertyNames(Object.getPrototypeOf(m)).filter(function(k){
          return k!=="constructor" && k.indexOf("_$")!==0 && k.indexOf("__")!==0;
        }).slice(0,14);
      }catch(e){}
    }
    var key=t.slice(0,12)+"|"+cls;
    if(seen[key]) continue;
    seen[key]=1;
    out.push({i:i, 文:t.slice(0,26), 类:cls, 方法:proto});
  }
  return JSON.stringify({ok:true, 数:out.length, 气泡:out});
"""
    d = _跑(g, 0, tail)
    return d.get("气泡") or []


def 读(g, 文字, 属性名):
    """读模型上的一个属性（canReward / remainTime / rewardIndex …）"""
    tail = r"""
  var m=hit.model;
  if(!m) return JSON.stringify({e:"这个气泡没有 model"});
  try{ var v=m["__PROP__"]; return JSON.stringify({ok:true, v:v}); }
  catch(e){ return JSON.stringify({e:"读不到 __PROP__："+e}); }
""".replace("__PROP__", 属性名)
    return _跑(g, 文字, tail)


def 调(g, 文字, 方法, 参数=None):
    """调模型上的方法。返回 (成功, 说明dict) —— 说明里带 JS 侧耗时。"""
    if 参数 is None:
        tail = r"""
  var m=hit.model;
  if(!m) return JSON.stringify({e:"这个气泡没有 model"});
  if(typeof m["__M__"]!=="function") return JSON.stringify({e:"模型上没有方法 __M__"});
  var t0=performance.now();
  try{ var r=m["__M__"](); }
  catch(e){ return JSON.stringify({e:"调用失败："+e}); }
  return JSON.stringify({ok:true, 方法:"__M__", 耗时:Math.round((performance.now()-t0)*10)/10,
                         返回是对象:(r&&typeof r==="object")});
""".replace("__M__", 方法)
    else:
        tail = r"""
  var m=hit.model;
  if(!m) return JSON.stringify({e:"这个气泡没有 model"});
  var args=__ARGS__;
  var t0=performance.now();
  try{ var r=m["__M__"].apply(m, args); }
  catch(e){ return JSON.stringify({e:"调用失败："+e}); }
  return JSON.stringify({ok:true, 方法:"__M__", 耗时:Math.round((performance.now()-t0)*10)/10,
                         返回是对象:(r&&typeof r==="object")});
""".replace("__M__", 方法).replace("__ARGS__", json.dumps(参数, ensure_ascii=False))
    d = _跑(g, 文字, tail)
    return (bool(d.get("ok")), d)


def 主():
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        import 认屏
        print("当前页面：%s" % 认屏.认(g))
        lst = 列(g)
        print("地图气泡 %d 类：" % len(lst))
        for o in lst:
            print("  #%-3d %-12s 类=%-4s 方法=%s"
                  % (o["i"], o["文"][:12], o["类"], ",".join(o["方法"][:8])))
    finally:
        try:
            g.close()
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
