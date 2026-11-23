# -*- coding: utf-8 -*-
"""英雄升级.py —— 英雄详情「属性」页：用经验书把等级顶到不能再升（2026-11-08 16:5x 实测）

左总 2026-11-08 16:55 原话：
    「还有这种也可以直接点击升级…经验书只要有就用」

闭环：
    ① 属性页点「升级」(94x45，自身带 click) → 弹出经验书面板
    ② 面板里 4 张书卡：name = book_0 初级 / book_1 中级 / book_2 高级 / book_3 特级，
       每张 136x150，右下角数字 = 剩余本数（现扫，不写死）
    ③ 从低级到高级，哪本还有货就点哪本 → **点一次消耗 1 本**，等级/经验立刻变
    ④ 每点一次复读「等级:x/y」「经验:a/b」+ 书数，没变化就当这本用不了，换下一本
    ⑤ 4 本全空 / 等级到上限 → 点 btn_close (8,349 75x41) 关面板

实测 16:5x（貂蝉·巾帼）：点一次初级经验书 → 等级 15→16、经验 310/720→90/740。
    初级书 20→19 本，说明 1 本初级 = 500 经验，溢出带进下一级。

⚠ 别点的那两个：弹窗里 (506,400) 111x37 的可点块和 reportTag 都不碰；
  面板标题上的「升级」是纯文字（自身无 click），点它没用 —— 用 width 过滤掉。

用法：
    python 英雄升级.py        只读：等级/经验/4 本书数量
    python 英雄升级.py 做     真跑：把 4 本书用到一本不剩（等级满就停）
"""
import sys
import re
import time
import json

sys.path.insert(0, __file__.rsplit("\\", 1)[0] if "\\" in __file__ else ".")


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


# ---------------------------------------------------------------- 只读
def 等级经验(g):
    """返回 (等级, 上限, 经验, 需求)；读不到给 None。"""
    lv = mx = ex = need = None
    for w in 字面(g):
        m = re.match(r"^等级:(\d+)/(\d+)$", w)
        if m:
            lv, mx = int(m.group(1)), int(m.group(2))
            continue
        m = re.match(r"^经验:(\d+)/(\d+)$", w)
        if m:
            ex, need = int(m.group(1)), int(m.group(2))
    return (lv, mx, ex, need)


_JS_书 = r"""(function(){var L=window.frames[1].Laya,o=[];
(function w(n,d){if(!n||d>60)return;
 try{var nm=String(n.name||'');
  if(/^book_\d+$/.test(nm)){
   var p=n.localToGlobal(new L.Point(0,0)),cnt=null;
   (function k(q,dd){if(!q||dd>6||cnt!==null)return;
     try{var s=(typeof q.text==='string')?q.text.trim():'';
      if(/^\d{1,5}$/.test(s))cnt=parseInt(s,10);}catch(e){}
     var c=q._childs||q.children;if(c)for(var i=0;i<c.length;i++)k(c[i],dd+1);})(n,0);
   o.push([nm,Math.round(p.x),Math.round(p.y),Math.round(n.width||0),Math.round(n.height||0),cnt]);}}
 catch(e){}
 var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);})(L.stage,0);
o.sort(function(a,b){return a[0]<b[0]?-1:(a[0]>b[0]?1:0);});return JSON.stringify(o);})()"""

_JS_升级钮 = r"""(function(){var L=window.frames[1].Laya,o=[];
(function w(n,d){if(!n||d>60)return;
 try{var t=(typeof n.text==='string')?n.text.trim():'';
  var ww=Math.round(n.width||0),hh=Math.round(n.height||0);
  // ⚠ 这颗钮**自身没有 click 事件**（点它靠父级命中区），别用 click 过滤，会漏。
  //   用尺寸区分：属性页那颗 94x45；经验书弹窗标题那颗 200x36，被这个范围排掉。
  if(t==='升级' && ww>=70 && ww<=130 && hh>=30 && hh<=70){
   var p=n.localToGlobal(new L.Point(0,0));
   o.push([Math.round(p.x),Math.round(p.y),ww,hh]);}}
 catch(e){}
 var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);})(L.stage,0);
return JSON.stringify(o);})()"""


def 书表(g):
    """[(name, x, y, w, h, 剩余本数)]，按 book_0 → book_3 排（初级→特级）。"""
    r = g.eval(_JS_书)
    return r if isinstance(r, list) else json.loads(r or "[]")


def 升级钮(g):
    r = g.eval(_JS_升级钮)
    a = r if isinstance(r, list) else json.loads(r or "[]")
    return a[0] if a else None


def 弹窗开(g):
    return bool(书表(g))


# ---------------------------------------------------------------- 动作
def 开弹窗(g, 打印=True):
    """属性页点「升级」。已经在弹窗里就直接返回 True。"""
    import 调
    if 弹窗开(g):
        return True
    b = 升级钮(g)
    if not b:
        if 打印:
            print("   🔴 没扫到属性页的「升级」钮 → 停", flush=True)
        return False
    x, y, w, h = b
    if 打印:
        print("   点「升级」(%d,%d)" % (x + w // 2, y + h // 2), flush=True)
    调.鼠标点(g, x + w // 2, y + h // 2, 后等=1.6)
    time.sleep(1.0)
    ok = 弹窗开(g)
    if 打印:
        print("   弹窗：%s" % ("打开" if ok else "没打开"), flush=True)
    return ok


def 关弹窗(g, 打印=True):
    """点 btn_close (8,349 75x41)。关不掉不算错，但要说出来。"""
    import 调
    if not 弹窗开(g):
        return True
    for _ in range(3):
        调.鼠标点(g, 45, 369, 后等=1.0)
        time.sleep(0.7)
        if not 弹窗开(g):
            return True
    if 打印:
        print("   🔴 经验书面板关不掉（book_* 还在）→ 停，不空点", flush=True)
    return False


def 用书(g, 最多=120, 打印=True):
    """把 4 本书全部用光或等级顶满。返回统计。"""
    import 调
    lv0, mx0, ex0, need0 = 等级经验(g)
    if lv0 is not None and mx0 is not None and lv0 >= mx0:
        if 打印:
            print("   等级已满 %d/%d，不用书" % (lv0, mx0), flush=True)
        return {"ok": True, "用": 0, "前": (lv0, mx0, ex0, need0),
                "后": (lv0, mx0, ex0, need0), "元宝": 元宝(g), "因": "已满级"}
    if not 开弹窗(g, 打印=打印):
        return {"ok": False, "用": 0, "因": "打不开经验书面板"}

    初元宝 = 元宝(g)
    初 = 等级经验(g)
    用量 = {}
    共 = 0
    卡住 = set()

    for 轮 in range(1, 最多 + 1):
        if 元宝(g) != 初元宝:
            if 打印:
                print("🔴 元宝变了 → 立刻停", flush=True)
            break
        lv, mx, ex, need = 等级经验(g)
        if lv is not None and mx is not None and lv >= mx:
            if 打印:
                print("   等级已到上限 %d/%d → 收工" % (lv, mx), flush=True)
            break
        books = [b for b in 书表(g) if (b[5] or 0) > 0 and b[0] not in 卡住]
        if not books:
            if 打印:
                print("   4 本书都用光了 → 收工", flush=True)
            break
        nm, x, y, w, h, cnt = books[0]
        cx, cy = x + w // 2, y + 70
        before = (lv, ex, cnt)
        if 打印:
            print("轮%d 点 %s（剩%d本）(%d,%d) 前 %s" % (轮, nm, cnt, cx, cy, before), flush=True)
        调.鼠标点(g, cx, cy, 后等=0.85)
        time.sleep(0.45)
        lv2, mx2, ex2, need2 = 等级经验(g)
        after_cnt = None
        for b in 书表(g):
            if b[0] == nm:
                after_cnt = b[5]
        if (lv2, ex2, after_cnt) == (lv, ex, cnt):
            卡住.add(nm)
            if 打印:
                print("   → 没变化（%s 用不了），换下一本，不空点" % nm, flush=True)
            continue
        用量[nm] = 用量.get(nm, 0) + max(1, (cnt or 0) - (after_cnt or 0))
        共 += 1
        if 打印:
            print("   → 等级 %s→%s 经验 %s→%s 书 %s→%s"
                  % (lv, lv2, ex, ex2, cnt, after_cnt), flush=True)

    末 = 等级经验(g)
    关弹窗(g, 打印=打印)
    return {"ok": 共 > 0, "用": 共, "用量": 用量, "前": 初, "后": 末,
            "元宝": 元宝(g), "卡住": 卡住}


def 跑(g, 打印=True):
    return 用书(g, 打印=打印)


def 主():
    a = sys.argv[1:]
    g = _连()
    try:
        if a and a[0] == "做":
            r = 用书(g, 打印=True)
            print("\n共点 %d 次，等级 %s → %s，元宝 %s，用不了 %s"
                  % (r.get("用", 0), r.get("前"), r.get("后"), r.get("元宝"), r.get("卡住")),
                  flush=True)
            return 0
        print("   等级/经验:", 等级经验(g), flush=True)
        if 等级经验(g)[0] is None:
            print("   ⚠ 当前不在英雄「属性」页（只读模式不会自己跳）→ 先进某个英雄详情再跑",
                  flush=True)
        print("   弹窗:", "开" if 弹窗开(g) else "关", flush=True)
        for b in 书表(g):
            print("   %-8s 剩 %s 本  (%d,%d)" % (b[0], b[5], b[1], b[2]), flush=True)
        print("   元宝:", 元宝(g), flush=True)
        return 0
    finally:
        g.close(quiet=True)


if __name__ == "__main__":
    sys.exit(主())
