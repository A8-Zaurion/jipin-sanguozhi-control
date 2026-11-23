# -*- coding: utf-8 -*-
"""英雄全升.py —— 英雄板块「一个英雄一个英雄地过」：经验书 + 技能红点（2026-11-08 17:1x）

左总 2026-11-08 16:55：
    「你不用看这种，你基本就是先找红点，然后点击以后再用一些东西去升级，
      然后现在还有很多英雄等都可以升级，你慢慢搞吧」

流程（对每张已招募卡跑一遍）：
    ① 英雄列表页（已招募）扫卡：卡片容器 name = 6 位英雄 ID、196x250，
       子树里 `_red_check_img_` 可见 = 这张卡有红点
    ② 点卡片头部进详情
    ③ tab_0「属性」→ 英雄升级.用书（等级/经验书，升到上限或书用光）
    ④ tab_1「技能」→ 技能升级.跑（碎片够的才点，没变化就跳过，不空转）
    ⑤ 点左上 (50,155) 回列表，换下一张

页签坐标（详情页现扫得到，这里写的是实测值）：
    tab_0 (1,601) 106x61 / tab_1 (108,601) / tab_2 (214,601) / tab_3 (321,601)
    → 中心 x = 54 + 107*i，y = 631

★ 踩过的坑（2026-11-08 17:1x，别重犯）：
    同一个 eval 的 JS 里既要扫卡片、又要拼「英雄名」字符串字段、还要在末尾
    o.sort(...)，整段就返回 None（分段测过：去掉名字段/去掉 sort 就正常）。
    所以 —— 卡片 JS 只输出 [id,x,y,w,h,红点数,灰卡] 这几个字段，
    名字改在详情页读，排序在 Python 里做。

⚠ 只碰「已招募」。灰卡（未招募）归 英雄.py，不在这里招。
⚠ 名将 / 良才 永久不动：切品质前先确认只选中 传奇/巾帼/国士。

用法：
    python 英雄全升.py          只读：列卡 + 红点 + 页签红点
    python 英雄全升.py 做       真跑：把每张卡的属性 + 技能都过一遍
    python 英雄全升.py 做 赵云   只跑某一只（按名字，调试用）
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


def 去重(g):
    out = []
    for w in 字面(g):
        if w not in out:
            out.append(w)
    return out


def 元宝(g):
    import 扫表
    for o in 扫表.扫(g):
        t = (o.get("文") or "").strip()
        if o.get("显") and o["y"] < 120 and o["x"] < 50:
            m = re.match(r"^(\d+)", t)
            if m:
                return int(m.group(1))
    return None


def 战力(g):
    """详情页左侧那颗大数字（⚔ 7711）。读不到返回 None。

    位置实测：x<220、y 500~600，3~7 位数字。激活宿命加战力，用它当硬证据，
    比"按钮变没变"可靠（按钮渲染有延迟，战力数字是服务端回包后才变）。
    """
    import 扫表
    for o in 扫表.扫(g):
        t = (o.get("文") or "").strip()
        if o.get("显") and 500 < o["y"] < 600 and o["x"] < 220 \
                and t.isdigit() and 3 <= len(t) <= 7:
            return int(t)
    return None


# ---------------------------------------------------------------- 页面判定
def 在列表(g):
    return any("已招募(" in w for w in 字面(g))


def 在详情(g):
    """详情页判据：有「属性/技能/宿命」页签，且不在列表（列表有「已招募(」）。

    ⚠ 不能只认「等级:」——英雄详情会记住上次看的页签，停在「宿命」页时
      根本没有等级/经验那段文字，只认等级会误判成"没进详情"（2026-11-08 17:3x 踩过）。
    """
    W = 字面(g)
    if any("已招募(" in w for w in W):
        return False
    return ("宿命" in W and "属性" in W) or any(w.startswith("等级:") for w in W) or ("已学技能" in W)


def 英雄名(g):
    """详情页第一段汉字就是英雄名（赵云/貂蝉…）。"""
    W = 去重(g)
    for w in W[:4]:
        if 2 <= len(w) <= 4 and all("\u4e00" <= c <= "\u9fa5" for c in w):
            return w
    return "?"


def 进详情(g, 卡, 打印=True):
    import 调
    if 在详情(g):
        return True
    x, y, w, h = 卡[1], 卡[2], 卡[3], 卡[4]
    if 打印:
        print("   点开卡 id=%s (%d,%d)" % (卡[0], x + w // 2, y + 110), flush=True)
    调.鼠标点(g, x + w // 2, y + 110, 后等=2.2)
    time.sleep(1.0)
    if not 在详情(g):
        调.鼠标点(g, x + w // 2, y + 150, 后等=2.0)
        time.sleep(0.9)
    return 在详情(g)


def 回列表(g, 打印=True):
    import 调
    for _ in range(3):
        if 在列表(g):
            return True
        调.鼠标点(g, 50, 155, 后等=1.6)
        time.sleep(0.9)
    ok = 在列表(g)
    if 打印 and not ok:
        print("   🔴 回不到英雄列表 → 停", flush=True)
    return ok


def 切页(g, i, 打印=False):
    import 调
    调.鼠标点(g, 54 + 107 * i, 631, 后等=1.3)
    time.sleep(0.8)
    if 打印:
        print("   切到页签%d" % i, flush=True)


# ---------------------------------------------------------------- 卡片扫描
_JS_卡 = r"""(function(){var L=window.frames[1].Laya,o=[];
(function w(n,d){if(!n||d>60)return;
 try{var nm=String(n.name||'');
  if(/^[0-9]{6}$/.test(nm)){
   var p=n.localToGlobal(new L.Point(0,0));
   var ww=Math.round(n.width||0),hh=Math.round(n.height||0);
   if(ww<300&&hh<400&&p.y>150&&p.y<1060){
     var red=0,gray=false;
     (function k(q,dd){if(!q||dd>5)return;
       try{
        if(String(q.name||'')==='_red_check_img_'&&q.visible!==false)red=red+1;
        if(q.gray===true)gray=true;}catch(e){}
       var c=q._childs||q.children;if(c)for(var i=0;i<c.length;i++)k(c[i],dd+1);})(n,0);
     o.push([nm,Math.round(p.x),Math.round(p.y),ww,hh,red,gray?'G':'']);}}}
 catch(e){}
 var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);})(L.stage,0);
return JSON.stringify(o);})()"""


def 卡表(g):
    """[[id, x, y, w, h, 红点数, 'G'=灰卡]]，按行排好（排序在 Python 里做）。"""
    r = g.eval(_JS_卡)
    a = r if isinstance(r, list) else json.loads(r or "[]")
    return sorted(a, key=lambda c: (c[2], c[1]))


def 详情红点(g):
    """详情页贴在页签栏 (y≈601) 上的红点 → {页签序号: True}。"""
    JS = r"""(function(){var L=window.frames[1].Laya,o=[];
(function w(n,d){if(!n||d>60)return;
 try{if(String(n.name||'')==='_red_check_img_'&&n.visible!==false){
   var p=n.localToGlobal(new L.Point(0,0));
   if(p.y>593&&p.y<609)o.push(Math.round(p.x));}}
 catch(e){}
 var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);})(L.stage,0);
return JSON.stringify(o);})()"""
    r = g.eval(JS)
    xs = r if isinstance(r, list) else json.loads(r or "[]")
    out = {}
    for x in xs:
        for i in range(5):
            if abs(x - (1 + 107 * i + 106 - 22)) <= 12:
                out[i] = True
    return out


# ---------------------------------------------------------------- 单个英雄
def 过一遍(g, 卡, 打印=True):
    """一个英雄：属性页用书 + 技能页红点。"""
    import 英雄升级
    import 技能升级
    r = {"id": 卡[0], "名": "?", "书": 0, "技": 0}
    if not 进详情(g, 卡, 打印=打印):
        r["err"] = "进不了详情"
        return r
    r["名"] = 英雄名(g)
    if 打印:
        print("   === %s ===" % r["名"], flush=True)
    # ① 属性页：经验书
    切页(g, 0)
    a = 英雄升级.用书(g, 打印=打印)
    r["书"] = a.get("用", 0)
    r["等级"] = a.get("后")
    if 打印:
        print("   → 经验书 %d 次，等级 %s" % (r["书"], a.get("后")), flush=True)
    # ② 技能页：碎片够的才升
    切页(g, 1)
    b = 技能升级.跑(g, 打印=打印)
    r["技"] = len(b.get("成功", []))
    r["技明细"] = b.get("成功", [])
    if 打印:
        print("   → 技能升 %d 级 %s" % (r["技"], b.get("成功")), flush=True)
    # ③ 宿命页：按钮是金色「激活」就点（免费，实测 甄姬 +300 战力；灰钮=缺英雄，别点）
    r["宿命"] = 宿命(g, 打印=打印)
    return r


宿命位 = [(81, 734), (563, 734), (81, 888), (563, 888)]   # 左上 / 右上 / 左下 / 右下（94x94）
宿命位名 = ["左上", "右上", "左下", "右下"]


def 宿命(g, 打印=True):
    """宿命页：四个头像挨个点开，金色「激活」就点（免费）。返回激活成功的条数。

    ★ 2026-11-08 20:3x 修正（左总当场指出「这个地方你还没点呢」）：
      旧版只点"页面上当前显示的那一条"，另外三条永远没看过 —— 貂蝉明明有可激活的
      「飞将之侧」，却一直挂着红点。四格坐标是固定的，**对应哪条宿命随英雄变**
      （甄姬页上是 郭嘉/孙尚香/马云禄/貂蝉，貂蝉页上是 吕布/甄姬/张辽/孙尚香）。

    按钮三态（判据靠 可用()，别看颜色）：
        金色「激活」 → 可用()==ok        → 点，免费
        灰色「激活」+ 旁边「招募 XX 可激活」→ 可用()==disabled → 缺英雄，跳过
        绿色「已激活」→ 没有"激活"两字    → 可用()==none    → 已做过，跳过
    """
    import 调
    切页(g, 3)
    成 = 0
    for i, (x, y) in enumerate(宿命位):
        调.鼠标点(g, x, y, 后等=1.3)
        态 = 调.可用(g, "激活")
        if 态 != "ok":
            if 打印:
                print("   宿命·%s：%s → 跳过" % (宿命位名[i],
                      "缺英雄" if 态 == "disabled" else "已激活/无钮"), flush=True)
            continue
        w = 调.字位(g, "激活")
        if not w:
            continue
        战前 = 战力(g)
        调.鼠标点(g, w["x"] + w["w"] // 2, w["y"] + w["h"] // 2, 后等=2.0)
        time.sleep(1.2)
        战 = 战力(g)
        变了 = (战 is not None and 战前 is not None and 战 != 战前)
        if 变了 or 调.可用(g, "激活") != "ok":
            if 打印:
                print("   宿命·%s：✓ 激活成功 战力 %s → %s" % (宿命位名[i], 战前, 战), flush=True)
            成 += 1
        elif 打印:
            print("   宿命·%s：点了没反应，跳过" % 宿命位名[i], flush=True)
    return 成


def 跑(g, 只=None, 打印=True):
    import 英雄
    # 先保证站在英雄列表上：详情页就退回去，别让 进英雄页 在世界地图里乱跳
    if not 在列表(g):
        if 在详情(g):
            回列表(g, 打印=False)
        time.sleep(0.5)
    if not 在列表(g) and not 英雄.进英雄页(g, 打印=打印):
        return {"ok": False, "因": "没进英雄页"}
    关 = getattr(英雄, "关结果弹窗", None)
    if 关:
        关(g, 打印=False)
    time.sleep(0.8)

    初元宝 = 元宝(g)
    做过 = set()
    结果 = []
    for 轮 in range(1, 25):
        if 元宝(g) != 初元宝:
            if 打印:
                print("🔴 元宝变了 → 立刻停", flush=True)
            break
        卡 = 卡表(g)
        if 打印:
            print("轮%d 卡%d张 %s" % (轮, len(卡), [(c[0], "红%d" % c[5]) for c in 卡]), flush=True)
        待 = [c for c in 卡 if c[0] not in 做过 and c[6] != "G"]
        if 只:
            待 = [c for c in 待 if 英雄名(g) == 只] if 在详情(g) else 待
        if not 待:
            if 打印:
                print("没有待做的卡 → 收工", flush=True)
            break
        c = 待[0]
        结果.append(过一遍(g, c, 打印=打印))
        做过.add(c[0])
        if 只 and 结果[-1]["名"] == 只:
            回列表(g, 打印=False)
            break
        if not 回列表(g, 打印=打印):
            break
        time.sleep(0.6)

    return {"ok": True, "做了": 结果, "元宝": 元宝(g)}


# ---------------------------------------------------------------- CLI
def 主():
    a = sys.argv[1:]
    g = _连()
    try:
        if a and a[0] == "做":
            只 = a[1] if len(a) > 1 else None
            r = 跑(g, 只=只, 打印=True)
            print("\n共过 %d 个英雄，元宝 %s" % (len(r.get("做了", [])), r.get("元宝")), flush=True)
            for x in r.get("做了", []):
                print("   %-4s 经验书%d次 技能%d级 %s" %
                      (x["名"], x.get("书", 0), x.get("技", 0), x.get("err", "")), flush=True)
            return 0
        import 英雄
        英雄.进英雄页(g, 打印=True)
        关 = getattr(英雄, "关结果弹窗", None)
        if 关:
            关(g, 打印=False)
        time.sleep(0.6)
        卡 = 卡表(g)
        for c in 卡:
            print("   id=%s (%d,%d) 红点%d %s" %
                  (c[0], c[1], c[2], c[5], "灰卡" if c[6] == "G" else ""), flush=True)
        print("   共 %d 张，元宝 %s" % (len(卡), 元宝(g)), flush=True)
        return 0
    finally:
        g.close(quiet=True)


if __name__ == "__main__":
    sys.exit(主())
