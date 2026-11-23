# -*- coding: utf-8 -*-
"""技能升级.py —— 英雄详情页「技能」页：按左侧分类清红点（2026-11-08 17:4x 打通）

左总定规：**只点带红点的、碎片够的技能，其他不用管，不需要分析**；
17:36 追加：**前 3 类英雄的红点必须销完**。

页面骨架（现扫，别写死坐标以外的假设）：
    左侧分类导航 x=8 / 宽 99 / 高 59，
        y = 696 已学技能、757 英雄技（文官叫「方士技」）、818 步兵技、
            879 弓兵技、940 辅助技、1001 内政技
        点中心 (57, y+29) → 右侧只显示这一类
    右侧技能卡两列 x=115 / 376，行距 101（695/796/897/998/1099），卡 246×96
        图标区 = (x+40, y+45)  ← 点这里才开浮层，点中心只会折叠面板

三个关键机制（都是实测，别猜）：
    ① 标签后面的 `x/y` = **已学个数 / 已解锁技能位**。
       满位时（如弓兵技 3/3）即使碎片够也学不了，顶部会写「下一技能位：英雄35级」。
    ② **分类标签红点 = 该类里有技能「碎片 >= 需求」**。
       所以销红点只有一个办法：把该类技能练到碎片不够，红点自己就灭。
    ③ 技能等级上限 25 级；每级消耗 5 碎片 + 铜钱（1 级 10000，每级 +10000）。

闭环（每个分类）：
    点分类 → 现扫该类卡片 → 找 碎片>=需求 → 点图标 → 点底部金色钮
    → 关浮层 → 重扫验收（等级+1 或碎片-5）→ 没变化记进「跳过」→ 下一张
    → 直到该类没有可操作的卡

用法：
    python 技能升级.py        只读：列出当前页 6 类的卡片与可操作项
    python 技能升级.py 做     真跑：把 6 类全部练到碎片不够
"""
import sys
import re
import time
import json

sys.path.insert(0, __file__.rsplit("\\", 1)[0] if "\\" in __file__ else ".")

# (显示名, 标签 y)。实际文案可能不同（方士技/英雄技），只用 y 定位
分类 = [("已学技能", 696), ("英雄技", 757), ("步兵技", 818),
        ("弓兵技", 879), ("辅助技", 940), ("内政技", 1001)]

_JS红 = r"""(function(){var L=window.frames[1].Laya,o=[];
(function w(n,d){if(!n||d>60)return;
 try{if(String(n.name||'')==='_red_check_img_'&&n.visible!==false){var p=n.localToGlobal(new L.Point(0,0));
  if(p.x<100&&p.y>600&&p.y<1140)o.push(Math.round(p.y));}}
 catch(e){}
 var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);})(L.stage,0);
return JSON.stringify(o);})()"""

_JS_数钮 = r"""(function(){var L=window.frames[1].Laya,o=[];
(function w(n,d){if(!n||d>60)return;
 try{var e=n._events?Object.keys(n._events):[];var p=n.localToGlobal(new L.Point(0,0));
  if(e.indexOf('click')>=0 && p.x>=200 && p.y>=840 && p.y<960 && (n.width||0)>=150){
   var t='';(function k(q,dd){if(!q||dd>3||t)return;
    try{var s=(typeof q.text==='string')?q.text:'';
     if(/^\d{4,7}$/.test(s.trim()))t=s.trim();}catch(e){}
    var c=q._childs||q.children;if(c)for(var i=0;i<c.length;i++)k(c[i],dd+1);})(n,0);
   if(t)o.push([Math.round(p.x),Math.round(p.y),Math.round(n.width),Math.round(n.height),t]);}}
 catch(e){}
 var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);})(L.stage,0);
return JSON.stringify(o);})()"""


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
    import 扫表
    for o in 扫表.扫(g):
        t = (o.get("文") or "").strip()
        if o.get("显") and o["y"] < 120 and o["x"] < 50:
            m = re.match(r"^(\d+)", t)
            if m:
                return int(m.group(1))
    return None


def 有浮层(g):
    return any("专属" in w or "来源" in w for w in 字面(g))


def 关浮层(g, 打印=True):
    """★ 只能点屏幕最底部 (320,1060)：左上 X / 顶栏 / 右外都关不掉。"""
    import 调
    for _ in range(3):
        if not 有浮层(g):
            return True
        调.鼠标点(g, 320, 1060, 后等=1.0)
        time.sleep(0.9)
    ok = not 有浮层(g)
    if 打印 and not ok:
        print("   🔴 浮层关不掉 → 停", flush=True)
    return ok


def 标签红点(g):
    """左侧分类标签上的红点 y 坐标列表。"""
    r = g.eval(_JS红)
    return r if isinstance(r, list) else json.loads(r or "[]")


def 切分类(g, y):
    import 调
    调.鼠标点(g, 57, y + 29, 后等=1.6)
    time.sleep(1.1)


def 卡表(g):
    """当前分类下的卡：[(名, 等级(0=未学), 拥有碎片, 需求, x, y)]"""
    import 扫表
    out = []
    for o in 扫表.扫(g):
        t = (o.get("文") or "").strip()
        if not (o.get("显") and o["x"] >= 100 and 600 < o["y"] < 1140):
            continue
        m = re.search(r"(\d+)\s*/\s*(\d+)\s*([\u4e00-\u9fa5]{2,4})", t)
        if not m:
            continue
        m2 = re.match(r"^(\d+)\s+\d+\s", t)
        out.append((m.group(3), int(m2.group(1)) if m2 else 0,
                    int(m.group(1)), int(m.group(2)), o["x"], o["y"]))
    return out


def 右侧数字钮(g):
    r = g.eval(_JS_数钮)
    return r if isinstance(r, list) else json.loads(r or "[]")


def 练分类(g, y, 最多=30, 打印=True):
    """把一个分类里碎片够的技能练到不够。返回 (升级次数, 残留可操作名)。"""
    import 调
    切分类(g, y)
    升 = 0
    跳过 = set()
    for 轮 in range(1, 最多 + 1):
        关浮层(g, 打印=False)
        time.sleep(0.5)
        可 = [c for c in 卡表(g) if c[2] >= c[3] and c[0] not in 跳过]
        if not 可:
            break
        名, 级, 有, 需, x, yy = 可[0]
        调.鼠标点(g, x + 40, yy + 45, 后等=1.6)
        time.sleep(1.3)
        if not 右侧数字钮(g):
            跳过.add(名)
            continue
        调.鼠标点(g, 320, 914, 后等=2.0)
        time.sleep(1.7)
        关浮层(g, 打印=False)
        time.sleep(0.8)
        后 = [c for c in 卡表(g) if c[0] == 名]
        if 后 and (后[0][1] != 级 or 后[0][2] != 有):
            升 += 1
            if 打印:
                print("     ✓ %s %d→%d 级 碎片 %d/%d" %
                      (名, 级, 后[0][1], 后[0][2], 后[0][3]), flush=True)
        else:
            跳过.add(名)
            if 打印:
                print("     ✗ %s 点了没变化 → 跳过（多因技能位满）" % 名, flush=True)
    余 = [c[0] for c in 卡表(g) if c[2] >= c[3]]
    return 升, 余


def 跑(g, 最多=30, 打印=True):
    """当前英雄技能页：6 个分类全部练到碎片不够。"""
    初 = 元宝(g)
    明细 = []
    总 = 0
    for 名, y in 分类:
        升, 余 = 练分类(g, y, 最多=最多, 打印=打印)
        总 += 升
        明细.append((名, 升, 余))
        if 打印:
            print("  %s: 升 %d 级，残留可操作 %s" % (名, 升, 余), flush=True)
        if 元宝(g) != 初:
            if 打印:
                print("🔴 元宝变了 → 立刻停", flush=True)
            break
    return {"升": 总, "明细": 明细, "元宝": 元宝(g), "标签红点": 标签红点(g)}


def 主():
    a = sys.argv[1:]
    g = _连()
    try:
        if a and a[0] == "做":
            r = 跑(g, 打印=True)
            print("\n共升 %d 级，元宝 %s，残留标签红点 y=%s" %
                  (r["升"], r["元宝"], r["标签红点"]), flush=True)
            return 0
        for 名, y in 分类:
            切分类(g, y)
            print("=== %s ===" % 名, flush=True)
            for c in 卡表(g):
                print("   %-6s 等级%-3d 碎片 %d/%d  %s" %
                      (c[0], c[1], c[2], c[3], "可操作" if c[2] >= c[3] else "不够"), flush=True)
        print("   标签红点 y:", 标签红点(g), "元宝:", 元宝(g), flush=True)
        return 0
    finally:
        g.close(quiet=True)


if __name__ == "__main__":
    sys.exit(主())
