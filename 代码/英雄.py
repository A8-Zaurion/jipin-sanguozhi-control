# -*- coding: utf-8 -*-
"""英雄.py —— 世界地图底栏第二格「英雄」板块（2026-11-08 11:1x 实测）

★ 板块边界（左总 2026-11-08 10:53 强调过一次，这里同样适用）：
   这是**世界地图 / 英雄**板块，不是封地。封地那五条（day/build/res/train/lottery）
   与这里互不隶属。本模块**不进 日常.bat**，也不冒充跨板块总调度。

已跑通（真机 11:1x）：
    招募灰色英雄卡 11 张：已招募 20 → 31，每轮「+1」硬证据，元宝 1741 全程没动。

★ 左总 2026-11-08 15:14 两条拍板（别自己改）：
    ① 「只升前 3 类」= 按页签从左到右 传奇 → 巾帼 → 国士（理解确认无误）
    ② 「名将 / 良才」**暂时永久不动**，不是等前 3 类升完再说；没新指令一次都不碰

只做了只读识别，代码里**没有自动化**：
    · 五个品质页签（传奇/巾帼/国士/名将/良才）= 按品质筛选英雄
    · 详情页结构：属性「升级/突破」、兵种两颗「1000」、技能/宿命页签红点
🔴 消耗型按钮（「1000」兵种训练 /「32000」技能升级 / 经验书）今天全部点不动：
   第一次明确报「网络无法连接，请查看网络是否正常」，之后鼠标点与引擎派发都静默无反应。
   别当成已自动化，也别照截图猜坐标硬写。等服务端恢复再复验。

用法：
    python 英雄.py          只读：门牌 / 已招募 / 未招募 / 灰卡数 / 元宝
    python 英雄.py 做       招募所有灰色卡（每轮 +1 硬证据，元宝一变立刻停）
"""
import sys
import re
import time
import json

sys.path.insert(0, __file__.rsplit("\\", 1)[0] if "\\" in __file__ else ".")


# ---------------------------------------------------------------- 连接与只读
def _连():
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    return g


def 字面(g):
    import 认屏
    return [w.strip() for w in 认屏.字面(g) if w.strip()]


def 招募数(g, 词="已招募"):
    for w in 字面(g):
        m = re.search(r"%s\((\d+)\)" % 词, w)
        if m:
            return int(m.group(1))
    return None


def 元宝(g):
    """顶栏最左那格是元宝（x<50, y<120）。返回 int，读不到返回 None。

    ⚠ 节点文字是「1741 1741」重复两遍（封地/世界地图都这样），必须用「以数字开头」
      取第一段，不能用 fullmatch —— 实测踩过。
    """
    import 扫表
    for o in 扫表.扫(g):
        t = (o.get("文") or "").strip()
        if o.get("显") and o["y"] < 120 and o["x"] < 50:
            m = re.match(r"^(\d+)", t)
            if m:
                return int(m.group(1))
    return None


def 是英雄页(g):
    return any("已招募(" in w for w in 字面(g))


def 进英雄页(g, 打印=True):
    """世界地图 → 底栏「英雄」。已经在了就不重复点。"""
    import 仓库
    import 页
    if 是英雄页(g):
        return True
    if 页.态(g) != "世界地图":
        if 打印:
            print("   不在世界地图，先回世界地图", flush=True)
        页.到(g, "世界地图")
        # 2026-11-09 快版：盯门牌，到了就走（上限仍 1.2s）
        截止 = time.time() + 1.2
        while time.time() < 截止 and 页.态(g) != "世界地图":
            time.sleep(0.05)
    仓库.底栏(g, "英雄", 打印=打印)
    # 2026-11-09 实测推翻旧结论：「英雄页渲染慢，实测 2.5s 才稳」不成立 ——
    # 点完底栏 4ms 就能读到「已招募(」。改成轮询特征文字，上限仍 2.2s。
    截止 = time.time() + 2.2
    while time.time() < 截止 and not 是英雄页(g):
        time.sleep(0.05)
    ok = 是英雄页(g)
    if 打印:
        print("   进英雄页：%s" % ("成" if ok else "没读到「已招募」，判定失败"), flush=True)
    return ok


# ---------------------------------------------------------------- 灰卡判定
_JS_灰卡 = r"""(function(){var L=window.frames[1].Laya,o=[];
(function w(n,d){if(!n||d>55)return;
 try{var nm=String(n.name||'');
  if(/^\d{6}$/.test(nm)){
   var p=n.localToGlobal(new L.Point(0,0)),gg=false;
   (function k(q,dd){if(!q||dd>4||gg)return;
     try{if(q.gray===true)gg=true;}catch(e){}
     var c=q._childs||q.children;if(c)for(var i=0;i<c.length;i++)k(c[i],dd+1);
   })(n,0);
   if(gg && p.x>=-5 && p.x<640 && p.y>=150 && p.y<1000)
     o.push([nm,Math.round(p.x),Math.round(p.y)]);}}
 catch(e){}
 var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);
})(L.stage,0);return JSON.stringify(o);})()"""


def 灰卡(g):
    """灰色 = 未招募且可招。判据：卡片容器（name 是 6 位英雄 ID）的子树里有 gray=true。

    ⚠ 必须先关掉结果弹窗！「点击任意区域关闭」那层遮罩会让**所有卡**都带 gray，
      实测点完一次招募后灰卡数从 2 虚涨到 10，就是这个坑。
    """
    r = g.eval(_JS_灰卡)
    return r if isinstance(r, list) else json.loads(r or "[]")


def 有结果弹窗(g):
    return any("点击任意区域关闭" in w for w in 字面(g))


def 关结果弹窗(g, 最多=4, 打印=True):
    """招募结果整屏页（「获得新英雄 XXX」）→ 点屏幕关掉。左总 11:11 原话：
    「点一下英雄头像就招募了，然后再点一下屏幕关闭」。"""
    import 调
    for i in range(最多):
        if not 有结果弹窗(g):
            return True
        调.鼠标点(g, 320, 540, 后等=0.9)
        time.sleep(0.7)
    ok = not 有结果弹窗(g)
    if 打印 and not ok:
        print("   🔴 结果弹窗关不掉 → 停，不空点", flush=True)
    return ok


# ---------------------------------------------------------------- 招募
def 招募(g, 最多=15, 打印=True):
    """循环招募所有灰卡。每轮硬证据 = 已招募 +1；元宝一变 / 数字不涨立刻停。"""
    import 调
    if not 进英雄页(g, 打印=打印):
        return {"ok": False, "招": 0, "因": "没进到英雄页"}
    关结果弹窗(g, 打印=打印)
    time.sleep(0.8)

    初元宝 = 元宝(g)
    成功 = 0
    日志 = []
    for 轮 in range(1, 最多 + 1):
        if 元宝(g) != 初元宝:
            日志.append("🔴 元宝变了 → 立刻停")
            break
        灰 = 灰卡(g)
        if 打印:
            print("   轮%d 灰卡%d个 %s" % (轮, len(灰), 灰[:3]), flush=True)
        if not 灰:
            日志.append("没有灰卡 → 招募收工")
            break
        前 = 招募数(g)
        t = 灰[0]
        cx, cy = t[1] + 98, t[2] + 100       # 点头像（卡片 196x250 的上半部）
        if 打印:
            print("   点头像 id=%s (%d,%d)" % (t[0], cx, cy), flush=True)
        调.鼠标点(g, cx, cy, 后等=2.0)
        time.sleep(1.4)
        后 = 招募数(g)
        if 打印:
            print("   已招募 %s → %s | 元宝 %s → %s" %
                  (前, 后, 初元宝, 元宝(g)), flush=True)
        if 前 is None or 后 is None or 后 <= 前:
            日志.append("🔴 已招募数字没涨 → 停，不空点")
            break
        if 元宝(g) != 初元宝:
            日志.append("🔴 元宝变了 → 停")
            break
        成功 += 1
        if not 关结果弹窗(g, 打印=打印):
            break
        time.sleep(0.9)

    return {"ok": 成功 > 0 or not 灰卡(g), "招": 成功,
            "已招募": 招募数(g), "元宝": 元宝(g), "日志": 日志}


# ---------------------------------------------------------------- 品质页签（只读）
品质 = ("传奇", "巾帼", "国士", "名将", "良才")
# 左总 2026-11-08 15:14 两次拍板：
#   ① 「只升前 3 类」= 按页签从左到右 传奇 → 巾帼 → 国士（理解确认无误）
#   ② 「名将 / 良才」**暂时永久不动**，不是等前 3 类升完再说；没新指令一次都不碰
可升级 = ("传奇", "巾帼", "国士")

_JS_钮 = r"""(function(want,minw){var L=window.frames[1].Laya,o=[];
(function w(n,d){if(!n||d>50)return;
 try{var t=(typeof n.text==='string')?n.text:'';var lb=(typeof n.label==='string')?n.label:'';
  if(t===want||lb===want){var q=n,anc=null;
   for(var k=0;k<6&&q;k++){var e=q._events?Object.keys(q._events):[];
    if(anc===null&&e.indexOf('click')>=0&&q.width>=minw)anc=q;q=q.parent;}
   if(anc){var p=anc.localToGlobal(new L.Point(0,0));
    o.push([Math.round(p.x),Math.round(p.y),Math.round(anc.width),Math.round(anc.height)]);}}}
 catch(e){}
 var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);
})(L.stage,0);return JSON.stringify(o);})"""


def 页签位(g, 名):
    r = g.eval(_JS_钮 + "(" + json.dumps(名, ensure_ascii=False) + ",60)")
    a = r if isinstance(r, list) else json.loads(r or "[]")
    return a[0] if a else None


def 切品质(g, 名, 打印=True):
    """点底部某个品质页签（只切页，不消耗任何东西）。返回是否点到了。

    ⚠ 顶部「已招募(N)/未招募(M)」与品质页签的对应关系**今天没校准**：
      连读三次虽稳定，但五个页签读出的数字串位（巾帼读出全部的 31/29、
      良才读出巾帼的 3/7）。所以这里**不返回数字**，别拿没验准的数字做决策。
      实测可靠的是切页动作本身：11:1x 传奇 → 0/2、巾帼 → 3/7（招募前）。
    """
    import 调
    if 名 not in 品质:
        return False
    a = 页签位(g, 名)
    if not a:
        if 打印:
            print("   「%s」没扫到可点页签" % 名, flush=True)
        return False
    x, y, w, h = a
    调.鼠标点(g, x + w // 2, y + h // 2, 后等=1.8)
    time.sleep(2.0)
    if 打印:
        print("   已切「%s」(品质优先序 %d/5，%s)" %
              (名, 品质.index(名) + 1, "可升级" if 名 in 可升级 else "永久不动"), flush=True)
    return True


# ---------------------------------------------------------------- 只读状态
def 看(g, 打印=True):
    import 页
    if not 进英雄页(g, 打印=打印):
        return {"页": 页.态(g), "err": "没进英雄页"}
    d = {"页": "英雄", "已招募": 招募数(g, "已招募"),
         "未招募": 招募数(g, "未招募"), "元宝": 元宝(g),
         "结果弹窗": 有结果弹窗(g),
         "注": "已招募/未招募 是「当前品质页签」筛选后的数字，不是全英雄总数"}
    if d["结果弹窗"]:
        d["灰卡"] = "弹窗未关，不判灰卡"
    else:
        a = 灰卡(g)
        d["灰卡"] = len(a)
        d["灰卡ID"] = [x[0] for x in a[:6]]
    if 打印:
        for k, v in d.items():
            print("   %s: %s" % (k, v), flush=True)
    return d


# ---------------------------------------------------------------- CLI
def 主():
    a = sys.argv[1:]
    g = _连()
    try:
        if a and a[0] == "做":
            r = 招募(g, 打印=True)
            print("\n结果: 招募 %d 个，已招募=%s，元宝=%s" %
                  (r["招"], r.get("已招募"), r.get("元宝")), flush=True)
            for s in r.get("日志", []):
                print("   " + s, flush=True)
            return 0
        if a and a[0] in ("品质", "tabs"):
            名 = a[1] if len(a) > 1 else "传奇"
            if not 进英雄页(g, 打印=True):
                return 2
            切品质(g, 名, 打印=True)
            看(g, 打印=True)
            return 0
        看(g, 打印=True)
        return 0
    finally:
        g.close(quiet=True)


if __name__ == "__main__":
    sys.exit(主())
