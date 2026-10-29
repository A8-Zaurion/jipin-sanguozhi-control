# -*- coding: utf-8 -*-
"""领任务奖励：把任务面板 6 个页签里"已完成"的奖励全领掉。

安全边界（左总三条铁律）：
  · 只点文字正好是「领取」的按钮，**绝不点** 前往 / 放弃 / 一键领取 / 详情
  · 每个坐标只试一次，试过就记下来，不会来回点
  · 一个页签最多成功 4 次、失败 2 次就停
  · 领完弹出奖励框（界面上会写"点击任意区域关闭"），统一点空白处关掉
  · 每个"领取"都要看到按钮真的消失才算成功，不看"点了没报错"

用法：
    python 领任务.py
"""
import time

import 认屏
import 点字
import 精准点
import 服

页签 = ["政务", "日常任务", "英雄培养", "封地建设", "沙场点兵", "加官进爵"]

# ★ 2026-10-28 23:12 实测钉死的页签坐标（任务面板是固定布局，不用每次找）
#   每个页签框 106×61，y=175，x 依次 0/107/214/321/428/535 → 中心如下。
#   为什么不用 点字.点：那个每次要等落点校验超时（0.8~1.2s），6 个页签白花 4 秒。
#   实测固定坐标 0.47s/个，点字 0.80~1.19s/个，省一半以上。
页签座 = {"政务": (53, 205), "日常任务": (160, 205), "英雄培养": (267, 205),
         "封地建设": (374, 205), "沙场点兵": (481, 205), "加官进爵": (588, 205)}


def 切页签(g, 名, 打印=False, 前=None):
    """切到某个页签。先按固定坐标点（0.47s），不动再退回 点字（慢但保险）。

    返回 (切过去了没有, 切换后的页面文字集合) —— 把"后"返回出去，
    下一轮当"前"用，省掉一次字面读取。

    判据：内容区文字真的换了（变化 ≥4 条才算切过去）——
    不能用「页签名出现」当判据，页签文字是一直挂着的。
    """
    if 前 is None:
        前 = set(认屏.字面(g))

    if 名 in 页签座:
        x, y = 页签座[名]
        精准点.点舞台(g, x, y, 后等=0.42)
        后 = set(认屏.字面(g))
        if len(后 - 前) + len(前 - 后) >= 4:
            if 打印:
                print("   切到「%s」（固定坐标）" % 名)
            return (True, 后)

    点字.点(g, 名, 超时=0.9)
    time.sleep(0.45)
    后 = set(认屏.字面(g))
    好 = len(后 - 前) + len(前 - 后) >= 4
    if 打印:
        print("   切到「%s」（点字兜底）%s" % (名, "✓" if 好 else "✗"))
    return (好, 后)

JS_领取 = r"""
(function(){
  var L=window.frames[1].Laya, out=[];
  function 可见(n){ var p=n,k=0; while(p&&k++<60){ if(p.visible===false) return false; p=p.parent; } return true; }
  function walk(n,d){ if(!n||d>45) return;
    try{
      if(typeof n.text==='string' && n.text==='领取' && 可见(n)){
        var pt=n.localToGlobal(new L.Point(0,0));
        var 可点=null, p=n, k=0;
        while(p&&k++<5){ var ev=p._events?Object.keys(p._events):[]; if(ev.indexOf('click')>=0){ 可点=p; break; } p=p.parent; }
        out.push({x:Math.round(pt.x), y:Math.round(pt.y), 有按钮:!!可点});
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0);
  return JSON.stringify(out);
})()
"""

JS_点领取 = r"""
(function(tx, ty){
  var L=window.frames[1].Laya, 中=null;
  function walk(n,d){ if(!n||d>45||中) return;
    try{
      if(typeof n.text==='string' && n.text==='领取'){
        var pt=n.localToGlobal(new L.Point(0,0));
        if (Math.abs(pt.x-tx)<8 && Math.abs(pt.y-ty)<8){
          var p=n,k=0;
          while(p&&k++<5){ var ev=p._events?Object.keys(p._events):[]; if(ev.indexOf('click')>=0){ 中=p; return; } p=p.parent; }
        }
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0);
  if(!中) return JSON.stringify({ok:false, err:"这个坐标上没有可点的领取"});
  var ev=new L.Event(); ev.setTo(L.Event.CLICK, 中, 中);
  try{ 中.event(L.Event.CLICK, ev); return JSON.stringify({ok:true}); }
  catch(e){ return JSON.stringify({ok:false, err:String(e)}); }
})(%d,%d)
"""


def 列领取(g):
    try:
        raw = g.eval(JS_领取.strip())
        return raw if isinstance(raw, list) else __import__("json").loads(raw)
    except Exception:
        return []


def 点领取(g, x, y):
    import json
    try:
        raw = g.eval(JS_点领取 % (int(x), int(y)))
        return raw if isinstance(raw, dict) else json.loads(raw)
    except Exception as e:
        return {"ok": False, "err": str(e)}


def 关弹窗(g):
    """奖励框会写"点击任意区域关闭"。点上面的空白区把它关掉。"""
    字 = 认屏.字面(g)
    if any("点击任意区域关闭" in w for w in 字):
        精准点.点舞台(g, 320, 160)
        time.sleep(0.6)
        return True
    return False


def 领一个页签(g, 页签名, 打印=True, 最多成功=4, 最多失败=2):
    成功 = 0
    失败 = 0
    试过 = set()
    for _ in range(最多成功 + 最多失败):
        候 = [o for o in 列领取(g) if o.get("有按钮")]
        剩 = [o for o in 候 if (o["x"], o["y"]) not in 试过]
        if not 剩:
            break
        目标 = 剩[0]
        试过.add((目标["x"], 目标["y"]))
        前数 = len(候)

        r = 点领取(g, 目标["x"], 目标["y"])
        time.sleep(0.9)
        关弹窗(g)

        后数 = len([o for o in 列领取(g) if o.get("有按钮")])
        if r.get("ok") and 后数 < 前数:
            成功 += 1
            if 打印:
                print("   ✓ 领到 1 份（剩 %d 个可领）" % 后数)
        else:
            失败 += 1
            if 打印:
                print("   ✗ 这个领取点不动（多半是条件没满足）")
            if 失败 >= 最多失败:
                break
    return 成功


def 领全部(g, 打印=True):
    """把 6 个页签的奖励都领一遍，返回领到的份数。

    进来先确保任务面板是开的 —— 之前调用方直接进来，结果 6 个页签全部"切页失败"，
    一整轮白跑。页面不对就别硬往下走。
    """
    import time as _t
    if 认屏.认(g) != "任务面板":
        # 「任务」按钮只在封地主城底栏，别的页面先回去
        try:
            import 看板
            if 认屏.认(g) != "封地主城":
                看板.回主城(g, 打印=False)
        except Exception:
            pass
        点字.点(g, "任务", 超时=1.5)
        _t.sleep(1.2)
        if 认屏.认(g) != "任务面板":
            if 打印:
                print("   打不开任务面板（当前 %s），跳过领奖" % 认屏.认(g))
            return 0
    总计 = 0
    当前 = "政务"                       # 进政务 已经停在这一页，第一页不用再切
    前 = set(认屏.字面(g))
    for 名 in 页签:
        if 名 != 当前:
            # 切页签内部已经有"固定坐标不行 → 点字"的兜底，外层不再重试
            好, 前 = 切页签(g, 名, 打印=打印, 前=前)
            if not 好:
                if 打印:
                    print("【%s】切页失败，跳过" % 名)
                continue
            当前 = 名
        if 认屏.认(g) != "任务面板":
            if 打印:
                print("【%s】切页后面板没了，停" % 名)
            break
        if 打印:
            print("\n【%s】" % 名)
        n = 领一个页签(g, 名, 打印=打印)
        总计 += n
        if n == 0 and 打印:
            print("   没有可领的（或都点不动）")
    return 总计


def 主():
    g = 服.接()
    print("起始页面：%s" % 认屏.认(g))
    if 认屏.认(g) != "任务面板":
        ok, _ = 点字.点(g, "任务", 超时=1.5)
        time.sleep(0.9)
        if 认屏.认(g) != "任务面板":
            print("打不开任务面板，停")
            return 1
        print("已打开任务面板")

    总计 = 领全部(g, 打印=True)
    print("\n合计领到 %d 份奖励" % 总计)
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
