# -*- coding: utf-8 -*-
"""章节.py —— 章节任务领奖（左总 2026-11-11 09:59 发图指出的漏项）

左总原话：「如果有这个也要及时领取哟」——图上是世界地图顶部那条
「厉兵秣马 / 进行15次沙盘演义(15/15)」的进度条，满了就该领。

真机事实（2026-11-11 10:0x）：
  · 世界地图左下有个「任务」图标（舞台 61,904 / 66,948）；
  · 顶部那条章节进度横条在 (131,903) 412x65，中心 (337,935)，**点它**打开章节任务面板；
  · 面板标题「章节任务」，右上「第6章 厉兵秣马」，底下是任务清单：
      进行15次沙盘演义 (15/15)   → 金色「领取」可领
      完成官渡所有民情 (0/1)     → 「前往」
      进行1次问道 (0/1)         → 灰色「前往」
      激活3个特权 (3/3)         → 绿章「已领取」
      升级官邸到9级 (1/1)        → 绿章「已领取」
  · 顶部还有个「章节奖励 2/5」的「领取」——那是**要 5 条全完成**才领得动，
    点了没反应属正常，别当失败、别连点。
  · 领到会弹「获得奖励（点击任意区域关闭）」，点一下屏幕就关。

做法：进面板 → 把所有 text=="领取" 的按钮逐个点一遍（领不到的没反应，无害）
     → 有关奖励层就点掉 → 关面板回地图。
"""
import sys
import time


def _点(g, sx, sy, 等=1.7):
    import 坐标
    坐标.标定(g)
    cx, cy = 坐标.转(sx, sy)
    cx, cy = round(float(cx), 2), round(float(cy), 2)
    g._call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": cx, "y": cy, "button": "none"})
    time.sleep(0.07)
    g._call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": cx, "y": cy,
                                        "button": "left", "clickCount": 1})
    time.sleep(0.06)
    g._call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": cx, "y": cy,
                                        "button": "left", "clickCount": 1})
    time.sleep(等)


def _字(g):
    import 认屏
    return [w.strip() for w in 认屏.字面(g) if w.strip()]


def _关奖励(g, 打印=True):
    """点掉「获得奖励 / 点击任意区域关闭」。"""
    关 = 0
    for _ in range(4):
        W = _字(g)
        if not any(("任意区域" in w) or ("获得奖励" in w) for w in W):
            break
        _点(g, 320, 820, 1.5)
        关 += 1
    if 打印 and 关:
        print("   关掉奖励层 %d 层" % 关)
    return 关


def 领(g, 打印=True):
    """打开章节任务面板，把能领的都领了。返回 (领到几个, 说明)。"""
    import 弹窗
    import 页
    import 认屏
    页.到(g, "世界地图")
    弹窗.清(g, 打印=False)

    W = _字(g)
    if not any("厉兵" in w or "章节" in w or "任务" in w for w in W):
        if 打印:
            print("   世界地图上没看到章节任务条（可能已完成或换了章节）")
    # 点章节进度横条（真机实测坐标）
    _点(g, 337, 935, 2.2)
    W = _字(g)
    if not any("章节" in w for w in W):
        return (0, "点章节横条没打开面板（当前 %s）" % 认屏.认(g))

    # 收集所有「领取」按钮位置（可能有多个：顶部章节奖励 + 每条任务）
    import json
    JS = r"""
    (function(){
      var L = window.frames[1] && window.frames[1].Laya;
      if (!L) return JSON.stringify({ok:false});
      function 可见(n){ var q=n,k=0; while(q&&k++<60){ try{ if(q.visible===false) return false; }catch(e){} q=q.parent; } return true; }
      var out=[];
      function walk(n,d){
        if(!n||d>60) return;
        try{
          if(String(n.text||'')==='领取' && 可见(n) && n.width>20){
            var pt=n.localToGlobal(new L.Point(0,0));
            out.push({x:Math.round(pt.x+n.width/2), y:Math.round(pt.y+n.height/2)});
          }
        }catch(e){}
        var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
      }
      walk(L.stage,0);
      return JSON.stringify({ok:true, 点:out});
    })()
    """
    try:
        d = json.loads(g.eval(JS))
    except Exception:
        d = {}
    钮 = d.get("点") or []
    if 打印:
        print("   找到 %d 个「领取」按钮" % len(钮))

    领到 = 0
    for i, o in enumerate(钮[:6]):
        _点(g, o["x"], o["y"], 2.0)
        W = _字(g)
        有奖 = any(("任意区域" in w) or ("获得奖励" in w) for w in W)
        if 有奖:
            领到 += 1
            if 打印:
                print("   第 %d 个领到奖励" % (i + 1))
            _关奖励(g, 打印=打印)
    return (领到, "点了 %d 个领取按钮，领到 %d 个" % (len(钮[:6]), 领到))


def 主():
    import os
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import 通道
    if not 通道.服务活着():
        通道.起常驻服务(等就绪=90, 说=print)
    import 服
    g = 服.接()
    print("章节任务领奖：", 领(g))


if __name__ == "__main__":
    try:
        sys.exit(主())
    except KeyboardInterrupt:
        sys.exit(130)
