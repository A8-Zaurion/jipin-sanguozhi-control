# -*- coding: utf-8 -*-
"""武将.py —— 武将列表的精确操作（真机验证 2026-10-28 22:00）

为什么单独做一个模块（这是"教 Python"的核心）：
    以前用 `点字.点(g, '黄忠', 点自身=True)` 点武将卡片，**经常点到别人**
    （点马超打开貂蝉、点许褚还是黄忠）。原因是卡片是滚动列表里的网格，
    文字标签的坐标和卡片本体对不上，点标签等于点偏了。

正确做法（实测一按就准）：
    武将卡片是 `196×250` 的 `i` 节点，**自带 click 事件**。
    找到名字匹配的那张卡，直接 `卡.event(Laya.Event.CLICK, ev)`，
    不用坐标、不管滚动到哪、不会点错。
    打开后再用「详情页里有没有这个名字」二次核对，对不上就报失败。

列表布局（已实测）：
    3 列：x = 10 / 222 / 434
    行距：260；卡片 196×250
    首屏渲染 12 张（4 行）。没渲染的（马超/赵云/许褚…）需要滚动。
    ⚠ 2026-11-08 15:24 左总提醒「所有移动界面都是拖拽，没有滑动」+ 实测：
      旧结论「滚动没找到稳定办法」是用 touch 版 `连接.拖拽()` 试出来的，已作废。
      改用 `调.拖拽()`（CDP 鼠标按住多步移动），英雄列表实测能滚（位移 492px）。
      目前只验通「从下往上推」一个方向，回顶部靠取消再重选页签重置。
      `列()` 仍只返回**已渲染**的，别自动扩大范围。
"""

import json
import os
import time

# 经验书格子的扫描：4 个格子（初级/中级/高级/特级），文字形如 "10 10 中级经验书 中级经验书"
# 第一段数字是**剩余数量**。必须动态挑有货的那一格 ——
# 写死坐标会踩坑：2026-10-28 初级经验书用完（0 个），长按它一点反应都没有。
JS_经验书 = r"""
(function(){
  var L=window.frames[1].Laya, out=[];
  function 见(n){ var p=n,k=0; while(p&&k++<60){ if(p.visible===false) return false; p=p.parent; } return true; }
  function 文(n,d){ var s=''; if(!n||d>2) return s;
    try{ if(typeof n.text==='string'&&n.text) s+=n.text+' '; }catch(e){}
    var c=n._childs||n.children;
    if(c) for(var i=0;i<c.length;i++) s+=文(c[i],d+1);
    return s;
  }
  function walk(n,d){ if(!n||d>45) return;
    try{
      var w=Math.round(n.width||0), h=Math.round(n.height||0);
      if(w>=120 && w<=155 && h>=135 && h<=175 && 见(n)){
        var t=文(n,0).replace(/\s+/g,' ').trim();
        var m=t.match(/^(\d+)\s+\d+\s+(\S*经验书)/);
        if(m){
          var pt=n.localToGlobal(new L.Point(0,0));
          out.push({数:parseInt(m[1],10), 名:m[2],
            中心x:Math.round(pt.x+w/2), 中心y:Math.round(pt.y+h/2),
            左上x:Math.round(pt.x), 左上y:Math.round(pt.y)});
        }
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0);
  return JSON.stringify(out);
})()
"""


def 经验书清单(g):
    """当前经验书面板里 4 格各有多少。返回 [{数,名,中心x,中心y}]"""
    try:
        raw = g.eval(JS_经验书.strip())
        return raw if isinstance(raw, list) else json.loads(raw)
    except Exception:
        return []

JS_列 = r"""
(function(){
  var L=window.frames[1].Laya, out=[];
  // 必须整条祖先链可见：英雄列表关掉后，卡片节点还残留在树里（visible 可能是 true），
  // 不筛就会在封地主城也"看到 12 个武将"，然后在错误页面上乱点。
  function 链可见(n){ var p=n,k=0; while(p&&k++<60){ if(p.visible===false) return false; p=p.parent; } return true; }
  function 文(n,d){ var s=''; if(!n||d>2) return s;
    try{ if(typeof n.text==='string'&&n.text) s+=n.text+' '; }catch(e){}
    var c=n._childs||n.children;
    if(c) for(var i=0;i<c.length;i++) s+=文(c[i],d+1);
    return s;
  }
  function walk(n,d){ if(!n||d>45) return;
    try{
      var w=Math.round(n.width||0), h=Math.round(n.height||0);
      if(w===196 && h===250 && 链可见(n)){
        var t=文(n,0).replace(/\s+/g,' ').trim();
        if(t){
          var p=t.split(' ');
          var pt=n.localToGlobal(new L.Point(0,0));
          out.push({名:p[0], 文:t.slice(0,26),
            x:Math.round(pt.x), y:Math.round(pt.y), w:w, h:h});
        }
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0);
  return JSON.stringify(out);
})()
"""

JS_开 = r"""
(function(名){
  var L=window.frames[1].Laya, 卡=null;
  function 链可见(n){ var p=n,k=0; while(p&&k++<60){ if(p.visible===false) return false; p=p.parent; } return true; }
  function 文(n,d){ var s=''; if(!n||d>2) return s;
    try{ if(typeof n.text==='string'&&n.text) s+=n.text+' '; }catch(e){}
    var c=n._childs||n.children;
    if(c) for(var i=0;i<c.length;i++) s+=文(c[i],d+1);
    return s;
  }
  function walk(n,d){ if(!n||d>45||卡) return;
    try{
      var w=Math.round(n.width||0), h=Math.round(n.height||0);
      if(w===196 && h===250 && 链可见(n)){
        var t=文(n,0).replace(/\s+/g,' ').trim();
        if(t.split(' ')[0]===名) 卡=n;
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0);
  if(!卡) return JSON.stringify({ok:false, err:"列表里没有「"+名+"」（可能还没滚动出来）"});
  var ev=new L.Event(); ev.setTo(L.Event.CLICK, 卡, 卡);
  try{ 卡.event(L.Event.CLICK, ev); return JSON.stringify({ok:true}); }
  catch(e){ return JSON.stringify({ok:false, err:String(e)}); }
})(%s)
"""


def 确保列表(g, 打印=False):
    """确保停在英雄列表。不在就回主城点「英雄」。"""
    import 认屏
    import 点字
    import 看板
    for _ in range(3):
        if 在列表吗(g):
            return True
        if 认屏.认(g) == "武将详情":
            回列表(g)
            continue
        看板.回主城(g, 打印=False)
        点字.点(g, "英雄", 超时=1.5)
        time.sleep(1.3)
        if 打印:
            print("   进英雄列表：%s（卡片 %d 张）" % (认屏.认(g), len(列(g))))
    return 在列表吗(g)


def 列(g):
    """当前已渲染的武将卡片。返回 [{名,x,y,w,h,文}]"""
    try:
        raw = g.eval(JS_列.strip())
        return raw if isinstance(raw, list) else json.loads(raw)
    except Exception:
        return []


def 名字表(g):
    return [o["名"] for o in 列(g)]


def 等级(g):
    """详情页里读 (当前, 上限)。读不到返回 (None, None)"""
    import 认屏
    for w in 认屏.字面(g):
        if w.startswith("等级:") and "/" in w:
            try:
                当前, 上限 = w.split(":", 1)[1].split("/")
                return int(当前), int(上限)
            except Exception:
                pass
    return None, None


def 页里名字(g):
    """详情页里显示的武将名（用来核对有没有点错人）

    ★ 只能在详情页用。在主城调用会把**世界频道/聊天里的玩家名**当成武将名
      （实测主城能匹配出 赵云/马超/许褚/貂蝉/甄姬/黄忠），这是假证据。
      所以调用方必须同时确认「有等级:xx/xx」。
    """
    import 认屏
    常见 = ("赵云", "马超", "许褚", "貂蝉", "甄姬", "黄忠", "张辽", "张飞",
            "张郃", "甘宁", "法正", "徐庶", "周泰", "鲁肃", "曹仁", "太史慈",
            "诸葛亮", "司马懿", "关羽", "吕布", "夏侯惇", "典韦", "姜维")
    字 = set(认屏.字面(g))
    return [n for n in 常见 if n in 字]


def 在列表吗(g):
    """在武将列表？用「有没有可见的卡片」判断，比认屏可靠（认屏会被地图文字带偏）。"""
    return len(列(g)) > 0


def 回列表(g, 试=3):
    """从详情页退回英雄列表。返回是否成功。

    ★ 两个坑：
      1. 不许盲点 3 次返回键 —— 之前把页面一路退到封地主城，升级流程就断在那里。
      2. **经验书面板盖着时，列表卡片会变成不可见**，这时"卡片不可见"不代表"不在列表"，
         直接点返回键就会退过头。所以进来先把经验书面板关掉再判断。
    """
    import 认屏
    import 面板
    if 经验书清单(g):
        面板.关(g, 打印=False)
        time.sleep(0.7)
    for _ in range(试):
        if 在列表吗(g):
            return True
        if 认屏.认(g) == "封地主城":
            return False          # 已经退过头了，别继续退
        面板.关(g, 打印=False)
        time.sleep(0.7)
    return 在列表吗(g)


def 开(g, 名, 试=2, 打印=False):
    """精确打开某个武将详情。返回 (成功, {名字, 等级, 说明})

    点名之后**一定核对详情页里是不是这个人**，对不上就不算成功。
    """
    import 认屏
    for i in range(试):
        if not 在列表吗(g):
            回列表(g)
        if not 在列表吗(g):
            return (False, {"err": "当前不在英雄列表（%s）" % 认屏.认(g)})
        raw = g.eval(JS_开.strip() % json.dumps(名, ensure_ascii=False))
        r = raw if isinstance(raw, dict) else json.loads(raw)
        if not r.get("ok"):
            return (False, {"err": r.get("err")})
        time.sleep(1.2)
        当前, 上限 = 等级(g)
        名们 = 页里名字(g)
        # 名字对上了但没等级 → 多半停在「技能/宝物/宿命」页签（那几页没有等级数字）。
        # 先切回「属性」页签再读，否则会被误判成"打开失败"。
        if 当前 is None and 名 in 名们:
            try:
                import 建筑
                建筑.点按钮(g, "属性", 106, 61)
                time.sleep(0.9)
                当前, 上限 = 等级(g)
            except Exception:
                pass
        # 硬判据：**有等级数字 + 名字对得上**，缺一条都不算打开成功。
        # 只看名字会被世界频道的玩家名骗到（主城也能匹配出"赵云/马超"）。
        if 当前 is not None and 名 in 名们:
            return (True, {"名字": 名, "等级": 当前, "上限": 上限, "页面": 认屏.认(g)})
        if 打印:
            print("   · 想开「%s」，实际是 %s（等级 %s），重试" % (名, 名们 or "?", 当前))
        回列表(g)
    return (False, {"err": "打开「%s」核对不上（详情页 %s，等级 %s）" % (名, 名们, 当前)})


def 用经验书(g, 次=1, 打印=False):
    """在详情页点「升级」→ **长按有库存的那本经验书**。返回 (成功, 说明)

    两个坑都在这一个函数里踩过，记下来：
     1. 经验书必须**长按**才生效（面板写着"长按可连续使用"）。单击只会选中，零变化。
     2. 四种经验书分别有库存，初级用完了（0 个）你再长按它就是空的、毫无反应。
        → 必须**动态挑第一个「数>0」的**，不许写死坐标。
    """
    import 建筑
    import 精准点

    ok, r = 建筑.点按钮(g, "升级", 0, 0, 允许隐藏=True)
    if not ok:
        return (False, "详情页没有「升级」按钮")
    time.sleep(1.4)

    清单 = 经验书清单(g)
    if 打印:
        显示 = ["%s:%d" % (o["名"], o["数"]) for o in 清单] or "读不到"
        print("   经验书库存：%s" % 显示)
    if not 清单:
        return (False, "经验书面板没打开（读不到 4 个格子）")
    有货 = [o for o in 清单 if o.get("数", 0) > 0]
    if not 有货:
        return (False, "四种经验书都是 0，没得用了")
    目标 = 有货[0]          # 清单按 x 从左到右 = 初级→特级，先用最低级的，不浪费
    if 打印:
        print("   用「%s」（剩 %d 个）长按 %d 次" % (目标["名"], 目标["数"], 次))

    命中 = 0
    for i in range(次):
        ok2, 说 = 精准点.长按(g, 目标["中心x"], 目标["中心y"], 秒=1.6)
        if ok2:
            命中 += 1
        time.sleep(0.7)

    # 长按完经验书面板可能还开着，盖住列表 → 后面回列表会误判。先关掉它。
    import 面板
    for _ in range(3):
        if not 经验书清单(g):
            break
        面板.关(g, 打印=False)
        time.sleep(0.6)
    return (命中 > 0, "长按「%s」%d 次" % (目标["名"], 命中))


def 升级(g, 名, 次=1, 打印=True):
    """给某个武将用经验书升级。返回 (成功, 明细)

    判成功的标准（正反馈闸门）：**等级数字真的变了**。
    等级没变就是无效动作，如实报失败。
    """
    确保列表(g, 打印=打印)
    ok, d = 开(g, 名, 打印=打印)
    if not ok:
        return (False, d)
    前级, 上限 = d.get("等级"), d.get("上限")
    if 前级 is None:
        return (False, {"err": "读不到等级"})
    if 上限 and 前级 >= 上限:
        return (False, {"err": "%s 已满级 %s/%s" % (名, 前级, 上限)})

    ok2, 说 = 用经验书(g, 次=次, 打印=打印)
    if not ok2:
        return (False, {"err": 说})

    # 回详情页核对等级（经验书用完后会自动关面板）
    time.sleep(0.6)
    回列表(g)
    ok3, d2 = 开(g, 名, 打印=False)
    if not ok3:
        return (False, {"err": "升级后打不开详情核对"})
    后级 = d2.get("等级")
    if 后级 is not None and 前级 is not None and 后级 != 前级:
        return (True, {"名": 名, "前": 前级, "后": 后级, "上限": 上限})
    return (False, {"err": "%s 等级没变（%s → %s），经验书可能不够了" % (名, 前级, 后级)})


def 探测经验书(g, 名, 打印=False):
    """进一个武将详情，把四种经验书库存读出来。返回总本数（读不到返回 None）。

    ★ 2026-10-28 23:20 加（老板监督抓出来的第 3 个傻）：
        原来要升到**第二个**武将才发现"四本书都是 0"。第一个黄忠是满级，
        满级就直接跳过、根本不读书 —— 于是白花了 9.4 秒才得出"没书可升"。

    读完把经验书面板关掉、退回列表，不留痕迹。
    """
    import 建筑
    import 面板

    if not 开(g, 名, 打印=False):
        return None
    ok, _ = 建筑.点按钮(g, "升级", 0, 0, 允许隐藏=True)
    if not ok:
        回列表(g)
        return None
    time.sleep(1.4)
    清单 = 经验书清单(g)
    总 = sum(o.get("数", 0) for o in 清单) if 清单 else None
    if 打印 and 清单:
        print("   经验书库存：%s（共 %d 本）"
              % (["%s:%d" % (o["名"], o["数"]) for o in 清单], 总))
    for _ in range(3):
        if not 经验书清单(g):
            break
        面板.关(g, 打印=False)
        time.sleep(0.6)
    回列表(g)
    return 总


书档案 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "记忆", "经验书.json")


def 读书档(有效秒=600):
    """上次读到的经验书总数。超过 有效秒 或读不到 → None（不确定，别乱猜）。"""
    try:
        with open(书档案, "r", encoding="utf-8") as f:
            d = json.load(f)
        if time.time() - float(d.get("t", 0)) > 有效秒:
            return None
        return int(d.get("总"))
    except Exception:
        return None


def 记书档(总):
    try:
        os.makedirs(os.path.dirname(书档案), exist_ok=True)
        with open(书档案, "w", encoding="utf-8") as f:
            json.dump({"t": time.time(), "总": 总}, f, ensure_ascii=False)
    except Exception:
        pass


def 批量(g, 打印=True, 最多=12):
    """把列表里每个没满级的武将都用经验书升一次。返回 (成功数, 明细)

    纪律：
      · 每个只升一次（用经验书）；等级没变就记失败，不重复试
      · 满级/读不到等级的跳过
      · 成功一个就继续下一个，不贪多
      · ★ 进门先探一次书：0 本立刻整批撤（10 分钟内查过的直接用缓存）
    """
    import time as _t

    # ① 缓存：10 分钟内查过是 0 本 → 连英雄列表都不用进
    缓存 = 读书档()
    if 缓存 == 0:
        if 打印:
            print("  · 10 分钟内查过：经验书 0 本，整批跳过（省一次进出）")
        return 0, ["经验书全0(缓存)"]

    成功 = 0
    明细 = []
    确保列表(g, 打印=打印)
    名字们 = 名字表(g)
    if 打印:
        print("列表里 %d 个武将：%s" % (len(名字们), 名字们))
    if not 名字们:
        return 0, []

    # ② 先探一次书，0 本就不做任何升级尝试
    总书 = 探测经验书(g, 名字们[0], 打印=打印)
    if 总书 is not None:
        记书档(总书)
    if 总书 == 0:
        if 打印:
            print("  · 经验书 0 本，整批跳过（不做任何升级尝试）")
        return 0, ["经验书全0"]

    for 名 in 名字们[:最多]:
        ok, d = 升级(g, 名, 次=1, 打印=打印)
        if ok:
            成功 += 1
            明细.append("%s %s→%s" % (名, d["前"], d["后"]))
            if 打印:
                print("  ✓ %s %s → %s" % (名, d["前"], d["后"]))
        else:
            原因 = d.get("err", "")
            明细.append("✗%s:%s" % (名, 原因))
            if 打印:
                print("  · %s 跳过（%s）" % (名, 原因))
            # 第一个就说经验书是 0 → 后面 11 个再试也是白试，直接停，省 70 秒
            if "经验书都是 0" in 原因 or "经验书都没" in 原因:
                if 打印:
                    print("  ⏹ 经验书用完了，整批停止（不再一个个白试）")
                break
        回列表(g)
    return 成功, 明细


def 主():
    import sys
    import 服
    import 认屏
    g = 服.接()

    if len(sys.argv) > 1 and sys.argv[1] in ("升", "升级"):
        if len(sys.argv) > 2:
            名 = sys.argv[2]
            ok, d = 升级(g, 名, 次=1, 打印=True)
            print(("✓ " if ok else "✗ ") + json.dumps(d, ensure_ascii=False))
            return 0 if ok else 1
        成, 明细 = 批量(g, 打印=True)
        print("\n成功 %d 个：%s" % (成, 明细))
        return 0

    print("页面：%s" % 认屏.认(g))
    确保列表(g, 打印=True)
    列出 = 列(g)
    print("已渲染 %d 个武将：" % len(列出))
    for o in 列出:
        print("  %-6s (%3d,%3d)  %s" % (o["名"], o["x"], o["y"], o["文"]))
    return 0


if __name__ == "__main__":
    import 认屏  # noqa
    raise SystemExit(主())
