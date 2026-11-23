# -*- coding: utf-8 -*-
"""探.py —— 一个文件包办"看清现场 / 截图 / 找位图按钮 / 安全关弹窗"。
替代以前一堆 诊断_*.py / 探_*.py。

用法：
    python 探.py              # 打印页面+关键文字，并截图到 截图/探.png
    python 探.py 图 [名]       # 只截图
    python 探.py 关            # 安全关弹窗（强关→调关，绝不盲点坐标）
    python 探.py 找 <图路径>    # PIL 在截图里找底部亮色按钮，返回像素(x,y,w,h)
"""
import sys
import time
import io
import os


def _连():
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    return g


def 截(g, 名="探"):
    """截图存到 代码/截图/名.png，返回路径"""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "截图", 名 + ".png")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(g.截图())
    return p


def 状态(g=None, 存图=True):
    """页面 + 关键文字(去重) + 截图。返回 {页, 字, 图}"""
    import 认屏
    own = g is None
    if own:
        g = _连()
    try:
        页 = 认屏.认(g)
        字 = 认屏.字面(g)
        去重 = list(dict.fromkeys(字))
        print("页面：%s  文字 %d 条" % (页, len(字)))
        print(" | ".join(去重[:40]))
        p = None
        if 存图:
            p = 截(g, "探")
            print("截图：%s" % p)
        return {"页": 页, "字": 去重, "图": p}
    finally:
        if own:
            g.close()


JS_浮层 = r"""
(function(){
  var L=window.frames[1].Laya, r={标题:[],关钮:[]};
  function s(v){try{return (v===undefined||v===null)?'':String(v);}catch(e){return '?';}}
  function 见(n){var p=n,k=0;while(p&&k++<60){try{if(p.visible===false)return false;}catch(e){}p=p.parent;}return true;}
  (function w(n,d){
    if(!n||d>45) return;
    try{
      var t=(typeof n.text==='string')?n.text:'';
      // ★ 只认「升级+建筑名」(≥4字) 才是浮层面板标题；
      //   光「升级」两个字是建筑操作条上那颗按钮，不是浮层（2026-10-30 20:5x 踩过）
      if(t.indexOf('升级')===0 && t.length>3 && t.length<=10) r.标题.push(t);
    }catch(e){}
    try{
      // ★ 通用关闭键：所有面板左上角那颗 × 的 skin 都是 ui/btn_close.png，
      //   name 是 btn_close（2026-10-30 21:5x 实测，一把钥匙开所有面板）
      var sk=s(n.skin), nm=s(n.name);
      if((sk.indexOf('btn_close')>=0 || nm==='btn_close') && 见(n)){
        var p=n.localToGlobal(new L.Point(0,0));
        r.关钮.push({x:Math.round(p.x),y:Math.round(p.y),
                     w:Math.round(n.width||0),h:Math.round(n.height||0)});
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) w(c[i],d+1);
  })(L.stage,0);
  return JSON.stringify(r);
})()
"""


def 浮层(g):
    """读当前浮层：{'标题':['升级珍宝阁'...], '关钮':[{x,y,w,h}...]}"""
    import json
    try:
        raw = g.eval(JS_浮层)
        return raw if isinstance(raw, dict) else json.loads(raw)
    except Exception:
        return {"标题": [], "关钮": []}


# 「盖在最表层、必须点一下才消失」的模态弹窗特征词（左总 2026-11-04 明确指出）：
#   「升级成功」那一屏、获得奖励、政务完成、捐献成功…… 它们挡在最上层，
#   不关掉的话后续每一次点击都会被它吃掉 —— 表现就是"点了没反应""好像重复点了"。
弹词 = ("点击任意区域关闭", "升级成功", "获得奖励", "捐献成功", "政务完成",
        "恭喜获得", "恭喜主公")


def 关弹层(g, 最多=3, 打印=False):
    """把盖在最表层的模态弹窗点掉。返回 True=已经干净。

    ★ 左总 2026-11-04：「一旦有页面覆盖到第一层，你点击的时候就会多点击一次，
      导致操作缓慢，甚至还觉得自己在重复点击。」→ 任何动作前后都该先跑这个。

    只认 弹词 里的特征；点屏幕中间 (320,540) 一次，然后**只读复核**是否消失。
    """
    import time
    import 调
    import 认屏
    for i in range(最多):
        try:
            L = 认屏.字面(g)
        except Exception:
            return True
        if not any(any(k in w for k in 弹词) for w in L):
            if 打印 and i:
                print("   [弹层] 关了 %d 次" % i)
            return True
        # ★ 2026-11-04 20:2x 实测：不同弹窗的"空区"不一样 ——
        #   「获得奖励」那屏点 (320,540) 会点在**奖励图标**上，关不掉；
        #   要在 (320,626)（就是"点击任意区域关闭"那行字的位置）才关得掉。
        #   所以两个点轮流点，谁生效算谁。
        位 = (320, 626) if i % 2 == 0 else (320, 540)
        调.鼠标点(g, 位[0], 位[1], 后等=0.7)
        time.sleep(0.35)
    try:
        L = 认屏.字面(g)
        return not any(any(k in w for k in 弹词) for w in L)
    except Exception:
        return True


def 关升级成功(g, 打印=False):
    """【左总 2026-11-08 09:15 现场定规】「升级成功」那一屏必须多点一下屏幕才关得掉。

    为什么单独一个函数：
      那屏的「升级成功」四个字是**整张图片**，节点树里读不到，`关弹层()` 的
      弹词命中不了 → 它以为画面是干净的 → 不点 → 弹层一直盖在最上层，
      后面每一次点击都被它吃掉（2026-11-08 封地一轮卡死 420 秒的真因）。

    ★ 2026-11-08 10:4x 真机定稿（左总 09:15 口述 → 10:4x 连升时验证）：
      **点一下主屏幕 (320,220) 就能关掉那张整屏横条，且升级面板会留着**。
      旧实现点 (500,780)/(320,780) 两下 + 清场()，是没验证过的猜法，而且
      🔴 `清场()` 会把升级面板一起关掉 —— 封地.升级一栋() 成功后调它，
      会把「连续升级」的面板弄没，直接和新建连升.py 打架。已删掉。

    规矩：只在刚完成一次升级之后调用；**不做清场**，要回干净状态由调用方自己决定。
      ① 先按文字型弹窗走一遍 关弹层（覆盖「获得奖励」等有字的弹层）
      ② 点主屏幕 (320,220) 一次 —— 面板标题上方的遮罩区，避开左右切换箭头
      ③ 只读复核：面板里的「直接升级/立刻升级」按钮还在 = 面板没被误关

    返回 (是否干净, 说明)
    """
    import time
    import 调

    关弹层(g, 最多=2)
    调.鼠标点(g, 320, 220, 后等=0.8)
    time.sleep(0.5)
    if 打印:
        print("   [升级成功] 点主屏幕 (320,220)", flush=True)
    try:
        import 扫表
        有面板 = any(
            o.get("显") and (o.get("文") or "").strip().startswith(("直接升级", "立刻升级"))
            and o["w"] >= 120 for o in 扫表.扫(g))
    except Exception:
        有面板 = False
    return (有面板, "点主屏幕关横条；升级面板保留=%s（不清场，供连续升级）" % 有面板)


def 清场(g, 最多=6):
    """把叠在画面上的浮层面板全部关掉，回干净可交互状态。返回 (是否干净, 说明)

    为什么必须做（2026-10-30 20:4x 血泪）：
        游戏面板是独立浮层，Laya.Dialog.closeAll() 关不掉它们。一旦残留就盖住
        地图、拦住下面的点击 —— 表现就是"点了建筑没反应""点了升级图标不弹面板"。
        我在这个上面白折腾了一小时。

    通用钥匙：所有面板左上角那颗 × 的 skin 都是 ui/btn_close.png（name=btn_close）。
        扫它 → 点最靠上那颗 → 重扫，直到一个不剩（2026-10-30 21:5x 实测）。
    """
    import time
    import 调
    说明 = []
    try:
        g.eval("(function(){try{window.frames[1].Laya.Dialog.closeAll()}catch(e){}return 1})()")
        说明.append("closeAll")
    except Exception:
        pass
    time.sleep(0.3)
    上轮 = None
    for i in range(最多):
        f = 浮层(g)
        钮 = f.get("关钮") or []
        if not 钮:
            return (True, "；".join(说明) + "；已干净")
        # ★ 2026-10-31 修「僵尸浮层」：有些面板关掉后节点不销毁（实测「升级珍宝阁」），
        #   浮层列表里永远挂着同一颗 ×，且点它毫无反应。老逻辑会一直返回 False，
        #   上层所有"先清场再做"的动作全被这道闸门拦住 —— 白卡一整天。
        #   判据：连点两次后 关钮集合与上一轮**完全相同** → 判定为僵尸残留，放行。
        当前 = tuple(sorted((o["x"], o["y"], o["w"], o["h"]) for o in 钮))
        if 上轮 == 当前:
            return (True, "；".join(说明) + "；疑似僵尸浮层（%s）点不掉，已放行"
                    % (f.get("标题") or ["?"])[0])
        上轮 = 当前
        钮 = sorted(钮, key=lambda o: (o["y"], o["x"]))
        o = 钮[0]
        调.鼠标点(g, o["x"] + o["w"] // 2, o["y"] + o["h"] // 2, 后等=0.85)
        说明.append("点×(%d,%d)" % (o["x"], o["y"]))
        time.sleep(0.45)
    f = 浮层(g)
    剩 = len(f.get("关钮") or [])
    if 剩:
        return (False, "；".join(说明) + "；还剩 %d 颗×（%s）" % (剩, f.get("标题")))
    return (True, "；".join(说明) + "；已干净")


def 回封地(g, 试=3):
    """确保当前在封地主城。返回 (是否在封地, 说明)

    底栏第一格是「世界 / 封地」二选一：在封地主城时它写「世界」，在世界地图时写「封地」。
    两个方向都是点同一颗图标 **舞台 (44,1068)**（点文字中心 (80,1103) 完全没反应）。

    ★ 判据用「能不能读到建筑」而不是 认屏.认()：认屏对没见过的画面一律返回"未知"，
      会把明明在封地主城的情况误判成不在，然后反复点底栏把界面点乱（踩过）。
    """
    import time
    import 调
    import 建筑
    import 面板
    for i in range(试):
        if (建筑.列(g) or {}).get("ok"):
            return (True, "已在封地主城")
        # 1) 关浮层：直接在"商店/礼包"这类全屏页上点 (44,1068) 会点到页面内容
        面板.强关(g)
        清场(g, 最多=2)
        time.sleep(0.35)
        if (建筑.列(g) or {}).get("ok"):
            return (True, "已在封地主城")
        # 2) 全屏面板（任务/英雄/精彩活动）底栏是隐藏的，先点通用返回 (38,128)
        调.鼠标点(g, 38, 128, 后等=1.0)
        time.sleep(0.5)
        if (建筑.列(g) or {}).get("ok"):
            return (True, "已在封地主城")
        # 3) 再到地图上切：底栏图标 (44,1068) 在 世界 / 封地 之间切换
        调.鼠标点(g, 44, 1068, 后等=1.5)
        time.sleep(0.9)
    ok = (建筑.列(g) or {}).get("ok")
    return (bool(ok), "试了 %d 次，%s" % (试, "已到封地" if ok else "仍不在封地"))


def 关弹窗(g=None, 最多=3):
    """安全关弹窗：只做两件安全的事 —— 领结算奖励(具体按钮) + 面板.强关(click_closeScenes)。
    ⚠ 绝不盲点固定坐标 / 绝不在无弹窗时乱点（世界地图左上角是主公信息头像，一盲点就误开）。
    强关关不掉就返回 False，交人工/截图判断，不冒进。返回 (是否安全处理, 说明)"""
    import 验
    import 面板
    import 调
    own = g is None
    if own:
        g = _连()
    try:
        for _ in range(2):                       # 只领结算奖励（唯一该点的具体按钮）
            if 验.有(g, "领取奖励"):
                try:
                    import 政务
                    o = 政务._字位含(g, "领取奖励", -1)
                except Exception:
                    o = None
                if o:
                    调.鼠标点(g, o["x"] + o["w"] // 2, o["y"] + o["h"] // 2, 后等=0.8)
                else:
                    调.点字(g, "领取奖励", 后等=0.8)
                time.sleep(0.4)
            else:
                break
        说明 = []
        for _ in range(最多):
            ok, _msg = 面板.强关(g)
            说明.append("强关:%s" % ok)
            if not ok:
                # 关不掉就停手，交人工确认；不盲点调.关（会误伤）
                return (False, "；".join(说明) + "；强关无容器，未盲点，需人工确认")
            time.sleep(0.4)
        return (True, "；".join(说明))
    finally:
        if own:
            g.close()


def 找亮按钮(raw或路径, 区域=(0.50, 0.92, 0.15, 0.85)):
    """PIL 在截图里找底部亮色(浅灰/浅蓝)按钮，返回 (像素x,y,w,h) 或 None。
    用于位图文字按钮（如城池总览底部「建设」）的定位。"""
    from PIL import Image
    im = (Image.open(raw或路径) if isinstance(raw或路径, str)
          else Image.open(io.BytesIO(raw或路径)))
    im = im.convert("RGB")
    W, H = im.size
    px = im.load()
    y0, y1 = int(H * 区域[0]), int(H * 区域[1])
    x0, x1 = int(W * 区域[2]), int(W * 区域[3])

    def 亮(r, g, b):
        return r > 150 and g > 150 and b > 150 and abs(r - g) < 40 and abs(g - b) < 45

    rows = [(y, sum(1 for x in range(x0, x1, 2) if 亮(*px[x, y]))) for y in range(y0, y1)]
    mx = max(c for _, c in rows) if rows else 0
    thr = max(6, int(mx * 0.25))
    band = [y for y, c in rows if c >= thr]
    if not band:
        return None
    by0, by1 = min(band), max(band)
    cols = [x for x in range(x0, x1) if 亮(*px[x, (by0 + by1) // 2])]
    if not cols:
        return None
    bx0, bx1 = min(cols), max(cols)
    return ((bx0 + bx1) // 2, (by0 + by1) // 2, bx1 - bx0 + 1, by1 - by0 + 1)


def 主():
    a = sys.argv[1:]
    if not a:
        状态()
        return 0
    if a[0] == "图":
        g = _连()
        try:
            print(截(g, a[1] if len(a) > 1 else "探"))
        finally:
            g.close()
        return 0
    if a[0] == "关":
        print(关弹窗())
        return 0
    if a[0] == "找" and len(a) > 1:
        print(找亮按钮(a[1]))
        return 0
    状态()
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
