# -*- coding: utf-8 -*-
"""突破.py —— 英雄突破：碎片够就只花「碎片 + 铜钱」，绝不碰元宝

2026-11-08 20:1x 实测打通（甄姬 1 星 → 5 星，元宝 941 一分没动）

★ 核心规则（跟 17:2x 那次扣 800 元宝不矛盾，是两种档位）：
    碎片 >= 需求（页面写「碎片:N/M」，N>=M）
        → 弹窗**只有一颗按钮**，数字是铜钱：20000 → 30000 → 40000 → 50000
          每次 碎片 -10、铜钱 -2万起，星级 +1
        → 这一档只吃碎片 + 铜钱，**不花元宝**
    碎片 < 需求
        → 弹窗变成**两颗按钮**：左 800（实测扣元宝，17:2x 1741→941）、右 10000
          底部写「使用黄金突破不消耗英雄碎片」
        → 这一档一律不点，直接关窗

    5 星满 / 到顶：按钮变 80000，下面写「需要大夫军爵特权」→ 停

★ 突破效果：星级 +1、兵种攻/防/兵力全涨、战力大涨（甄姬 8179→8424→…）
   ⚠ 但**英雄等级上限不变**（突破到 5 星仍是 27/27），
     技能位要的「英雄 30 级」靠突破开不了 —— 别再指望这条路销技能红点

用法：
    python 突破.py        只读：当前英雄碎片 / 星级 / 突破档位
    python 突破.py 做     真跑：碎片够就一路突破到 5 星或到顶
"""
import sys
import time
import json

sys.path.insert(0, __file__.rsplit("\\", 1)[0] if "\\" in __file__ else ".")

_JS_钮 = r"""(function(){var L=window.frames[1].Laya,o=[];
(function w(n,d){if(!n||d>60)return;
 try{if(String(n.name||'')==='type10000'){var p=n.localToGlobal(new L.Point(0,0));
  var ww=Math.round(n.width||0),hh=Math.round(n.height||0);
  if(p.y<900)o.push([Math.round(p.x),Math.round(p.y),ww,hh]);}}
 catch(e){}
 var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);})(L.stage,0);
return JSON.stringify(o);})()"""

# 铜钱档（碎片够时才出现），以及元宝档的禁词
元宝档 = ("800", "10000")


def _连():
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    return g


def 字面(g):
    import 认屏
    return [w.strip() for w in 认屏.字面(g) if w.strip()]


def 元宝(g):
    """顶部左上角那颗元宝数字（y<120 且 x<50）。跟 英雄全升.元宝 同一套判据。"""
    import re
    import 扫表
    for o in 扫表.扫(g):
        t = (o.get("文") or "").strip()
        if o.get("显") and o["y"] < 120 and o["x"] < 50:
            m = re.match(r"^(\d+)", t)
            if m:
                return int(m.group(1))
    return -1


def 碎片(g):
    """返回 (有, 需)，读「碎片:131/10」这种。"""
    for w in 字面(g):
        if w.startswith("碎片:") and "/" in w:
            try:
                a, b = w[3:].split("/")
                return int(a), int(b)
            except Exception:
                pass
    return -1, -1


def 按钮(g):
    r = g.eval(_JS_钮)
    return r if isinstance(r, list) else json.loads(r or "[]")


def 开弹窗(g):
    import 调
    调.鼠标点(g, 578, 710, 后等=2.4)
    time.sleep(1.6)
    return any("英雄突破" in w for w in 字面(g))


def 关弹窗(g):
    import 调
    调.鼠标点(g, 45, 300, 后等=1.4)
    time.sleep(0.8)


def 档位(g):
    """弹窗里那颗按钮的数字（字符串）。到顶返回 '到顶'，元宝档返回 '元宝档'。"""
    W = 字面(g)
    if any("大夫军爵" in w for w in W):
        return "到顶"
    nums = [w for w in W if w.isdigit() and len(w) <= 6]
    # 弹窗里的铜钱档：>=20000；元宝档：800 / 10000
    if any(n in 元宝档 for n in nums) and not any(int(n) >= 20000 for n in nums):
        return "元宝档"
    big = sorted([int(n) for n in nums if int(n) >= 20000])
    return str(big[0]) if big else "?"


def 跑(g, 最多=8, 打印=True):
    """碎片够就一路突破。返回 {'突破': 次数, '星级前':, '星级后':, '碎片':, '元宝':}"""
    import 调
    b = 元宝(g)
    前, 需 = 碎片(g)
    if 打印:
        print("   碎片 %d/%d ｜ 元宝 %d" % (前, 需, b), flush=True)
    次 = 0
    for i in range(最多):
        if not 开弹窗(g):
            if 打印:
                print("   ✗ 突破弹窗没打开，停", flush=True)
            break
        d = 档位(g)
        x, y = 碎片(g)
        if d == "到顶":
            if 打印:
                print("   ⛔ 到顶了（需要大夫军爵特权），停", flush=True)
            关弹窗(g)
            break
        if d == "元宝档":
            if 打印:
                print("   ⛔ 碎片不够（%d/%d），只剩 800/10000 元宝档 → 不点，关窗" % (x, y), flush=True)
            关弹窗(g)
            break
        a = 按钮(g)
        if not a:
            if 打印:
                print("   ✗ 扫不到按钮，停", flush=True)
            关弹窗(g)
            break
        t = max(a, key=lambda c: c[0])
        cx, cy = t[0] + t[2] // 2, t[1] + t[3] // 2
        if 打印:
            print("   → 铜钱档 %s，点 (%d,%d)" % (d, cx, cy), flush=True)
        调.鼠标点(g, cx, cy, 后等=2.8)
        time.sleep(2.2)
        后, _ = 碎片(g)
        if 元宝(g) != b:
            if 打印:
                print("   🔴 元宝变了 %d → %d，立刻停" % (b, 元宝(g)), flush=True)
            break
        if 后 == x:
            if 打印:
                print("   ✗ 碎片没变（%d→%d），停" % (x, 后), flush=True)
            break
        次 += 1
    return {"突破": 次, "元宝": 元宝(g), "碎片": 碎片(g)}


def 主():
    a = sys.argv[1:]
    g = _连()
    try:
        x, y = 碎片(g)
        print("碎片 %d/%d ｜ 元宝 %d ｜ 档位 %s"
              % (x, y, 元宝(g), (开弹窗(g) and 档位(g)) or "弹窗没开"), flush=True)
        if not (a and a[0] == "做"):
            关弹窗(g)
            print("只读模式，加「做」才动", flush=True)
            return 0
        r = 跑(g, 打印=True)
        print("收工:", r, flush=True)
        return 0
    finally:
        g.close(quiet=True)


if __name__ == "__main__":
    sys.exit(主())
