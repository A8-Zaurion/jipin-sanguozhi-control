# -*- coding: utf-8 -*-
"""扫表.py —— 一次拿回当前页面所有可点元素，然后精确匹配（不再猜坐标）

为什么要有这个（左总 2026-10-28 22:45「太慢了，很多无效点击」）：

    今天最浪费时间的事，就是**猜坐标 → 点 → 没反应 → 换个坐标再点**。
    实测辎重站升级按钮：(445,819) 偏了 45 像素，(150,802) 正好在框里，
    但左边那个又是个"点了没反应"的元宝键 —— 光找对按钮就试了 5 次，2 分多钟。

    正确做法：**先一次性把页面上所有可点元素（文字 + 精确坐标 + 尺寸）全拿回来**，
    在 Python 里对着表精确匹配，然后点那个节点自己的中心。
    一次 eval 只要 15 毫秒，比"试 5 次 × 每次 2 秒"快 600 倍，而且一次就对。

用法：
    import 扫表
    全部 = 扫表.扫(g)                       # 列表 [{文,x,y,w,h,显,层}]
    命中 = 扫表.找(g, "升级", 宽=66, 高=66)   # 精确匹配（文字用 ==，不用 in）
    ok, d = 扫表.点(g, "升级", 宽=66, 高=66)  # 找到就点它自己的中心
"""

import json
import time

JS_扫 = r"""
(function(){
  var L = window.frames[1].Laya;
  if (!L) return JSON.stringify({ok:false, err:"没有 Laya"});
  var out = [];
  function 链可见(n){ var p=n,k=0; while(p&&k++<60){ if(p.visible===false) return false; p=p.parent; } return true; }
  function 文(n,d){ var s=''; if(!n||d>3) return s;
    try{ if(typeof n.text==='string'&&n.text) s+=n.text+' '; }catch(e){}
    var c=n._childs||n.children;
    if(c) for(var i=0;i<c.length;i++) s+=文(c[i],d+1);
    return s;
  }
  function walk(n,d){
    if(!n||d>45) return;
    try{
      var ev = n._events ? Object.keys(n._events) : [];
      var w = Math.round(n.width||0), h = Math.round(n.height||0);
      if (ev.indexOf('click')>=0 && w>0 && h>0){
        var pt=null;
        try{ pt = n.localToGlobal(new L.Point(0,0)); }catch(e){}
        if (pt){
          out.push({
            文: 文(n,0).replace(/\s+/g,' ').trim().slice(0,40),
            自文: (typeof n.text==='string' ? n.text : '').slice(0,30),
            x: Math.round(pt.x), y: Math.round(pt.y), w: w, h: h,
            显: 链可见(n),
            层: d
          });
        }
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0);
  return JSON.stringify({ok:true, 元素:out});
})()
"""


def 扫(g, 等稳=False, 最多=5, 间隔=0.02):
    """一次拿回所有可点元素。返回 [{文,自文,x,y,w,h,显,层}]

    等稳=True：连续两次扫出来的条数一致才返回（切页瞬间树是半截的）。

    为什么要等稳（2026-10-29 23:20 实测）：
        切页签后立刻扫，同一页一会儿是 9~10 个「领取」，一会儿是 0 个 ——
        不是游戏没画完，是这棵节点树在重建途中被读到一半。
        只差 10~20ms 的等待，却能让"有没有可领奖励"这种判断随机翻车。
        凡是拿扫描结果做判断的地方，都该用 等稳=True。
    """
    if not 等稳:
        try:
            raw = g.eval(JS_扫.strip())
            d = raw if isinstance(raw, dict) else json.loads(raw)
            return d.get("元素") or []
        except Exception:
            return []

    上一次 = None
    for i in range(最多):
        try:
            raw = g.eval(JS_扫.strip())
            d = raw if isinstance(raw, dict) else json.loads(raw)
            这次 = d.get("元素") or []
        except Exception:
            这次 = []
        if 上一次 is not None and len(这次) == len(上一次) and 这次:
            return 这次
        上一次 = 这次
        if i < 最多 - 1:
            time.sleep(间隔)
    return 上一次 or []


def 找(g, 文字, 宽=None, 高=None, 只要屏内=True, 只要可见=True):
    """在扫表结果里精确匹配一个元素。返回 dict 或 None

    匹配顺序（越来越宽松）：
      1. 自文 == 文字            （节点自己的 text 就是这个词，最准）
      2. 文 == 文字              （含子节点拼接后完全等于）
      3. 文 里以 文字 开头        （"升级 升级 升级农庄" 这种）
    """
    if 只要屏内:
        范围 = lambda o: -30 <= o["x"] <= 670 and -30 <= o["y"] <= 1130
    else:
        范围 = lambda o: True

    候选 = [o for o in 扫(g)
            if 范围(o) and (o["显"] or not 只要可见)
            and (宽 is None or o["w"] == 宽)
            and (高 is None or o["h"] == 高)]

    精确1 = [o for o in 候选 if o["自文"] == 文字]
    精确2 = [o for o in 候选 if o["文"] == 文字]
    前缀 = [o for o in 候选 if o["文"].startswith(文字)]

    for 组 in (精确1, 精确2, 前缀):
        if 组:
            组.sort(key=lambda o: -o["层"])      # 层越深越精确
            return 组[0]
    return None


def 点(g, 文字, 宽=None, 高=None, 打印=False, 后等=1.0):
    """找到就点**那个节点自己的中心**。返回 (成功, dict)

    和 建筑.点按钮 的区别：这个是"扫表 + 精确匹配 + 点自己的中心"，
    不会因为模糊匹配点到别的按钮，也不会坐标偏移。
    """
    import 精准点

    o = 找(g, 文字, 宽, 高)
    if not o:
        return (False, {"err": "表里没有「%s」%s" % (
            文字, "" if 宽 is None else "（%dx%d）" % (宽, 高))})

    cx = o["x"] + o["w"] / 2.0
    cy = o["y"] + o["h"] / 2.0
    ok, r = 精准点.点舞台(g, cx, cy, 后等=后等)
    if 打印:
        print("   [扫表] 「%s」(%d,%d) %dx%d → 点(%.0f,%.0f) %s"
              % (文字, o["x"], o["y"], o["w"], o["h"], cx, cy, "✓" if ok else "✗"))
    return (ok, {"元素": o, "点": (round(cx), round(cy))})


def 列出(g, 过滤=None):
    """把可点元素打出来看（调试用）。过滤=关键词，只显示文字含它的"""
    lst = 扫(g)
    if 过滤:
        lst = [o for o in lst if 过滤 in o["文"]]
    return lst


def 主():
    import 服
    import 认屏
    g = 服.接()
    print("页面：%s" % 认屏.认(g))
    t = time.time()
    lst = 扫(g)
    耗 = (time.time() - t) * 1000
    print("一次扫描拿到 %d 个可点元素，耗时 %.0f ms" % (len(lst), 耗))
    print()
    for o in sorted(lst, key=lambda o: (o["y"], o["x"]))[:30]:
        print("  (%4d,%4d) %3dx%-3d 显=%-5s 【%s】"
              % (o["x"], o["y"], o["w"], o["h"], o["显"], o["文"][:26]))
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
