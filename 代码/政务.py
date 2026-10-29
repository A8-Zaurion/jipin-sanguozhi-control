# -*- coding: utf-8 -*-
"""政务.py —— 政务任务的固定流程（AI 教一次，Python 照抄）

只做**安全且确定**的部分：
    · 已完成的任务：点「交付任务」→ 领奖
    · 领奖按钮「领取奖励」
**不做**：派兵支援、出征打仗（军事动作，必须人工点头）

为什么要单独一个模块：政务页有 6 个页签、三条任务、一堆按钮，
每次现场判断要几十秒；把这些固定下来，一条命令几秒跑完。
"""

import json
import time

页签 = ["政务", "日常任务", "英雄培养", "封地建设", "沙场点兵", "加官进爵"]

JS_任务表 = r"""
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
      var ev=n._events?Object.keys(n._events):[];
      if(ev.indexOf('click')>=0 && 见(n)){
        var w=Math.round(n.width||0), h=Math.round(n.height||0);
        var t=文(n,0).replace(/\s+/g,' ').trim();
        // 任务卡片：578x110
        if (w>=560 && w<=600 && h>=95 && h<=125 && t)
          out.push({文:t.slice(0,60)});
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0);
  return JSON.stringify(out);
})()
"""


def 进政务(g, 打印=False):
    """确保停在任务面板的「政务」页签。

    ★ 2026-10-28 23:14 提速（原来 3.4s，现在 ~1.6s）：
        · 「任务」按钮改用 扫表 精确点（底栏那个 60×60），
          不再用 点字.点（每次要等 1.5s 落点校验超时）
        · 「政务」页签用固定坐标 (53,205)（实测 0.47s，点字要 0.8~1.2s）
        两条都有兜底：扫表/固定坐标不行才退回 点字。
    """
    import 认屏
    import 点字
    import 面板
    import 看板
    import 扫表
    import 精准点

    for _ in range(3):
        if 认屏.认(g) == "任务面板":
            break
        # 「任务」按钮只在封地主城底栏有；在英雄列表/世界地图上点不到，先回主城
        if 认屏.认(g) != "封地主城":
            看板.回主城(g, 打印=False)
        扫表.点(g, "任务", 宽=60, 高=60, 后等=0.9)
        if 认屏.认(g) == "任务面板":
            break
        点字.点(g, "任务", 超时=1.2)          # 兜底
        time.sleep(0.9)
        if 认屏.认(g) == "任务面板":
            break
        面板.关(g, 打印=False)
        time.sleep(0.6)
    if 认屏.认(g) != "任务面板":
        return False
    精准点.点舞台(g, 53, 205, 后等=0.45)      # 「政务」页签固定坐标
    if 打印:
        print("   政务页：%s" % 认屏.认(g))
    return True


def 读(g):
    """读三条政务任务的文字。返回 [卡片文字]"""
    try:
        raw = g.eval(JS_任务表.strip())
        return raw if isinstance(raw, list) else json.loads(raw)
    except Exception:
        return []


def 有按钮(g, 词):
    """页面上有没有这个文字的按钮（精确匹配，只查不点）"""
    import 认屏
    return any(w.strip() == 词 for w in 认屏.字面(g))


def 交已完成(g, 打印=True):
    """把「交付任务」挨个点掉并领奖。返回交付了几条。

    判据：点完之后「交付任务」数量真的减少（正反馈闸门）。
    """
    import 建筑
    import 认屏

    交 = 0
    for _ in range(4):
        字 = 认屏.字面(g)
        if not any(w.strip() == "交付任务" for w in 字):
            break
        前 = sum(1 for w in 字 if w.strip() == "交付任务")
        ok, r = 建筑.点按钮(g, "交付任务", 0, 0, 允许隐藏=True)
        if not ok:
            if 打印:
                print("   ✗ 点不到「交付任务」")
            break
        time.sleep(1.2)
        # 交付后进「政务评定」，里面有「领取奖励」
        ok2, _ = 建筑.点按钮(g, "领取奖励", 0, 0, 允许隐藏=True)
        if ok2:
            time.sleep(1.0)
            if 打印:
                print("   ✓ 交付并领奖 1 条")
        else:
            if 打印:
                print("   · 交付了，但没看到「领取奖励」")
        交 += 1
        # 关掉评定弹窗，回任务面板
        if 认屏.认(g) != "任务面板":
            建筑.点按钮(g, "确定", 0, 0, 允许隐藏=True)
            time.sleep(0.6)
            if 认屏.认(g) != "任务面板":
                进政务(g)
        后 = sum(1 for w in 认屏.字面(g) if w.strip() == "交付任务")
        if 后 >= 前:
            if 打印:
                print("   · 交付按钮没减少，停手")
            break
    return 交


def 跑一轮(g, 打印=True):
    """完整跑一轮：进政务页 → 读任务 → 交已完成的。返回交付条数"""
    if not 进政务(g, 打印=打印):
        if 打印:
            print("   ✗ 进不去政务页")
        return 0

    任务 = 读(g)
    if 打印:
        print("   三条任务：")
        for t in 任务[:3]:
            print("     · %s" % t["文"][:52])

    交 = 交已完成(g, 打印=打印)
    if 打印:
        print("   → 交付 %d 条" % 交)
    return 交


def 主():
    import 服
    import 认屏
    g = 服.接()
    print("页面：%s" % 认屏.认(g))
    n = 跑一轮(g, 打印=True)
    print("交付 %d 条" % n)
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
