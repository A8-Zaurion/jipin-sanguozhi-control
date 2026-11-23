# -*- coding: utf-8 -*-
"""沙盘.py —— 沙盘演义：找橙色据点 → 挑战 → 战斗 → 立刻撤退，循环打到没有为止。

2026-11-11 09:5x 真机验通（这一套是硬证据，别再猜坐标）：
  · 章节地图上**橙色高亮的骑马武将 + 左右箭头** = 当前可打的据点；
    灰白帐篷/红色旗帜 = 已通关或不可打。
  · 据点**没有 onClick**，全游戏靠坐标点；而且**只认鼠标事件**
    （Input.dispatchMouseEvent），触摸（dispatchTouchEvent）完全无反应。
  · 点中据点 → 面板（「大战张梁」等关卡名 + 获胜奖励 + 「挑战」）
    → 点「挑战」→ 战前确认（「战斗」）→ 点「战斗」→ **进战斗**
    → 按铁律立刻点左上 (70,99) 撤退 → 回章节地图。
  · 首通**不扣今日剩余次数**（实测：打穿「大战张梁」后次数仍 10、星星 3→6）。
  · 打完橙色据点会移到下一个位置，所以每次都重新找，不写死坐标。

找橙色据点用**截图取色**（引擎里没有颜色属性）：
    截全屏 → 只在地图区域找橙色像素簇 → 取最大簇中心 → 换算成舞台坐标。

用法：
    python run.py sand 看     只找橙色据点并报坐标，不点
    python run.py sand 做     打一个（找到→挑战→战斗→撤退）
    python run.py sand 到底   循环打到没有橙色据点 / 次数用完
"""
import time

# 橙色判据（帐篷高亮/光圈的橙金色）
橙 = dict(r_min=190, g_min=90, g_max=190, b_max=90)

# 地图区域（舞台坐标，避开顶部资源条和底部次数条）
区 = dict(x0=20, x1=620, y0=170, y1=940)


def _字(g):
    import 认屏
    return [w.strip() for w in 认屏.字面(g) if w.strip()]


def _点(g, sx, sy, 等=1.8):
    """沙盘只认鼠标事件。"""
    import time as _t
    import 坐标
    cx, cy = 坐标.转(sx, sy)
    cx, cy = round(float(cx), 2), round(float(cy), 2)
    g._call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": cx, "y": cy, "button": "none"})
    _t.sleep(0.08)
    g._call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": cx, "y": cy,
                                        "button": "left", "clickCount": 1})
    _t.sleep(0.06)
    g._call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": cx, "y": cy,
                                        "button": "left", "clickCount": 1})
    _t.sleep(等)



JS_帐篷 = r"""
(function(){
  var L = window.frames[1] && window.frames[1].Laya;
  if (!L) return JSON.stringify({ok:false});
  function 可见(n){ var q=n,k=0; while(q&&k++<60){ try{ if(q.visible===false) return false; }catch(e){} q=q.parent; } return true; }
  var out=[];
  function walk(n,d){
    if(!n||d>60) return;
    try{
      var nm=String(n.name||'');
      var w=Math.round(n.width||0), h=Math.round(n.height||0);
      // 沙盘据点的特征（2026-11-11 看页实测）：i 类型、无名、100x100 或 100x150、屏幕内
      var 尺寸ok = (w===100 && (h===100||h===150)) || (w===100 && h===120);
      if (尺寸ok && !nm && 可见(n)){
        var pt=null; try{ pt=n.localToGlobal(new L.Point(0,0)); }catch(e){}
        if (pt && pt.x>-20 && pt.x<660 && pt.y>150 && pt.y<950){
          out.push({x:Math.round(pt.x), y:Math.round(pt.y), w:w, h:h});
        }
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0);
  return JSON.stringify({ok:true, n:out.length, 点:out});
})()
"""


def 找帐篷(g, 打印=True):
    """按引擎节点找沙盘据点（比取色可靠：背景沙漠也是黄褐色，取色会误判）。"""
    import json
    r = g.eval(JS_帐篷)
    try:
        d = json.loads(r)
    except Exception:
        return []
    pts = d.get("点") or []
    # 去重（父子两层会重复报同一个位置）
    见 = set()
    结果 = []
    for o in pts:
        k = (o["x"] // 10, o["y"] // 10)
        if k in 见:
            continue
        见.add(k)
        结果.append((o["x"] + o["w"] // 2, o["y"] + o["h"] // 2))
    结果.sort(key=lambda t: t[1])
    if 打印:
        print("   据点候选 %d 个：" % len(结果))
        for x, y in 结果:
            print("     (%3d,%3d)" % (x, y))
    return 结果

def 找橙(g, 打印=True):
    """截图取色找橙色据点，返回舞台坐标列表（最可信的排前面）。"""
    import io
    import 坐标
    try:
        from PIL import Image
    except Exception as e:
        if 打印:
            print("   ✗ 没有 PIL，找不了橙色：%s" % e)
        return []
    raw = g.截图(fmt="png", quality=90)
    if isinstance(raw, str):
        import base64
        raw = base64.b64decode(raw)
    # ★ 必须先标定：截图 804x1464 是 2 倍，但舞台↔CSS 的 sx/oy 只有标定后才有真值。
    #   没标定时 sx 是默认 0.6422、oy=0，换算出来的坐标全是错的（本轮踩过）。
    if not 坐标.就绪():
        坐标.标定(g, 静默=True)
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    W, H = im.size
    快 = 坐标.快照()
    sx = 快.get("sx") or 0
    oy = 快.get("oy") or 0
    if not sx:
        return []
    px = im.load()
    点 = []
    # 采样步长 3：够快，也不漏
    for y in range(0, H, 3):
        for x in range(0, W, 3):
            r, gg, b = px[x, y]
            if r >= 橙["r_min"] and 橙["g_min"] <= gg <= 橙["g_max"] and b <= 橙["b_max"]:
                # 屏像素 → CSS → 舞台
                cx, cy = x / 2.0, y / 2.0          # 截图是 2 倍
                wx = cx / sx
                wy = (cy - oy) / sx
                if 区["x0"] <= wx <= 区["x1"] and 区["y0"] <= wy <= 区["y1"]:
                    点.append((wx, wy))
    if not 点:
        if 打印:
            print("   没有橙色像素（可能都打完了，或弹窗挡住了）")
        return []
    # 简单聚簇：网格 40px 归并，取每簇点数
    簇 = {}
    for wx, wy in 点:
        k = (int(wx // 40), int(wy // 40))
        簇.setdefault(k, []).append((wx, wy))
    排 = sorted(簇.values(), key=len, reverse=True)
    结果 = []
    for c in 排[:3]:
        mx = sum(p[0] for p in c) / len(c)
        my = sum(p[1] for p in c) / len(c)
        结果.append((round(mx), round(my), len(c)))
    if 打印:
        print("   橙色簇 %d 个，前 3：" % len(排))
        for mx, my, n in 结果:
            print("     舞台(%3d,%3d)  像素 %d" % (mx, my, n))
    return 结果


def 打一个(g, 打印=True):
    """打一场：找橙色 → 点 → 挑战 → 战斗 → 撤退。返回 (ok, 说明)"""
    import 弹窗
    # 优先用引擎节点找据点（确定性强）；找不到再退回取色
    帐篷 = 找帐篷(g, 打印=打印)
    找 = [(x, y, 0) for x, y in 帐篷]
    if not 找:
        找 = 找橙(g, 打印=打印)
    if not 找:
        return (False, "没有找到任何据点")
    # ★ 橙色簇里混着别的东西（右侧那个指向「涿郡破贼」的大黄箭头也会被当成橙色）。
    #   所以不认死第一个：按像素数从多到少逐个试，弹出面板就停，最多试 4 个。
    #   点闸会拦住同一坐标的重复点击，不会因此变成连点。
    弹了 = False
    for x, y, n in 找[:8]:
        if 打印:
            print("   试据点 (%d,%d) 像素%d" % (x, y, n))
        _点(g, x, y, 等=1.9)
        if 弹窗.有付费(g):
            弹窗.关付费(g)
            continue
        if any("挑战" == w for w in _字(g)):
            弹了 = True
            break
    if not 弹了:
        return (False, "试了 %d 个据点都没弹出面板" % min(8, len(找)))
    import 调
    r = 调.点字(g, "挑战", 后等=2.2)
    time.sleep(1.0)
    W = _字(g)
    if not any("战斗" == w for w in W):
        return (False, "点挑战没出现「战斗」")
    调.点字(g, "战斗", 后等=3.0)
    time.sleep(2.0)
    if 弹窗.有付费(g):
        弹窗.关付费(g)
        return (False, "战斗按钮点到付费页，已关闭")
    进战斗 = any(k in "".join(_字(g)) for k in ("回合", "倍速", "离开"))
    if 打印:
        print("   战斗=%s → 等战斗结束拿奖励" % 进战斗)

    # ★★ 铁律（左总 2026-11-11 09:50 两次明确）：「只要开始打了就退出」
    #   —— 不等战报、不等奖励页、不等结算。战斗后台自己跑，脚本不留在画面里。
    #   旧的「等 100 秒拿到三星奖励再关」是错的，已作废。
    调.鼠标点(g, 70, 99, 后等=2.0)
    time.sleep(1.0)
    # 战报页如果还盖着，再退一次（最多两次，不连点）
    for _ in range(2):
        if 认屏.认(g) in ("沙盘演义页", "世界地图", "征战页"):
            break
        调.鼠标点(g, 70, 99, 后等=2.2)
        time.sleep(1.2)
    当前 = 认屏.认(g)
    return (True, "打完立刻退出（进战斗=%s，现页=%s）" % (进战斗, 当前))


def 到底(g, 最多=10, 打印=True):
    """循环打到没有橙色据点为止。"""
    好 = 0
    记 = []
    for i in range(最多):
        if 打印:
            print(" [第 %d 场]" % (i + 1))
        ok, 说 = 打一个(g, 打印=打印)
        记.append(说)
        if not ok:
            break
        好 += 1
    return (好, "；".join(记))


if __name__ == "__main__":
    import os
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import 通道
    if not 通道.服务活着():
        通道.起常驻服务(等就绪=90, 说=print)
    import 服
    g = 服.接()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "看"
    if cmd == "看":
        找橙(g)
    elif cmd == "做":
        print(打一个(g))
    else:
        print(到底(g))
