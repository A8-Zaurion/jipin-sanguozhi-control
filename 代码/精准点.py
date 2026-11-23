# -*- coding: utf-8 -*-
"""精准点：按【舞台坐标】点，点击前先发 touchStart 再回读 stage.mouseX/Y 核对。

为什么需要这个模块（2026-10-28 20:05 实测）：
    舞台坐标 → CSS 的换算公式在“地图/建筑”这类多层容器上会差一百多像素，
    盲发 touchEnd 就打偏（实测打到了商店）。而引擎收到 touchStart 后会把坐标
    写进 stage.mouseX/mouseY —— 回读一次就知道自己有没有打准。
    准了才抬手，不准就按偏差修正重发，最多试 3 次。

用法：
    import 精准点
    精准点.点舞台(g, 495, 657)          # 按舞台坐标点
    精准点.实体(g, '可领取')             # 按文字找地图实体（用 localToGlobal 定位）
    精准点.列实体(g)                     # 列当前可见/可点的地图实体
"""
import json
import time

# 坐标.py 里维护的换算系数（舞台 → CSS）
# ⚠ 2026-10-29 起这两个常量**只作历史参考，不再参与换算**。
#   原因：硬编码 比例=0.6171875 / 标题栏=45 与 坐标.转() 的动态标定不一致，
#   实测偏差 9~12 像素（小按钮会打偏）。现在全项目只剩 坐标.转() 一份换算。
比例 = 0.6171875
标题栏 = 45.0


def _转(g, x, y):
    """舞台坐标 → 设备 CSS 坐标。唯一入口：坐标.转()（没标定就先标定）。

    2026-10-29 修：以前这里算 x*比例, y*比例+标题栏，是抄来的死值。
    窗口/缩放一变就打偏，而且和 连接.tap 用的那套不是同一个公式 —— 同一次点击
    在两条路径下落到不同像素，排查时最难发现。现在强制统一。
    """
    import 坐标
    if not 坐标.就绪():
        坐标.标定(g)          # 拿不到几何/截图时会抛异常 —— 宁可报错，不许盲点
    return 坐标.转(x, y)

JS_实体 = r"""
(function(){
  var L = window.frames[1].Laya;
  if (!L) return JSON.stringify({ok:false, err:"没有 Laya"});
  var 容器=null;
  function walk(n,d){
    if(!n||d>40||容器) return;
    try{ if(n.mapGrid && n.mapGrid.grids && n.bubbles){ 容器=n; return; } }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0);
  if(!容器) return JSON.stringify({ok:false, err:"当前页面没有地图容器"});
  function 取文(n,d){
    var s=''; if(!n||d>6) return s;
    try{ if(typeof n.text==='string'&&n.text) s+=n.text; }catch(e){}
    try{ if(typeof n.label==='string'&&n.label) s+=n.label; }catch(e){}
    var c=n._childs||n.children;
    if(c) for(var i=0;i<c.length;i++) s+=' '+取文(c[i],d+1);
    return s;
  }
  var B=容器.bubbles, out=[];
  for (var i=0;i<B.length;i++){
    var b=B[i];
    if(!b || b.visible===false) continue;
    var x=null,y=null;
    try{ var pt=b.localToGlobal(new L.Point(0,0)); x=Math.round(pt.x); y=Math.round(pt.y); }catch(e){}
    out.push({i:i, 文:取文(b,0).replace(/\s+/g,' ').trim().slice(0,40),
              x:x, y:y, 宽:Math.round(b.width||0), 高:Math.round(b.height||0),
              可点: b.mouseEnabled!==false,
              有clickHandler: !!b.clickHandler});
  }
  return JSON.stringify({ok:true, 舞台:[Math.round(L.stage.width),Math.round(L.stage.height)],
                         实体: out});
})()
"""


def 列实体(g, 只要可点=False, 只要屏内=False):
    """列出地图上的实体（建筑、领取气泡、库存条）。返回 dict。"""
    try:
        raw = g.eval(JS_实体.strip())
        d = raw if isinstance(raw, dict) else json.loads(raw)
    except Exception as e:
        return {"ok": False, "err": str(e)}
    if not d.get("ok"):
        return d
    实体 = d.get("实体") or []
    宽, 高 = (d.get("舞台") or [640, 1099])[:2]
    for o in 实体:
        o["屏内"] = bool(o.get("x") is not None and 0 <= o["x"] <= 宽 and 0 <= o["y"] <= 高)
    if 只要可点:
        实体 = [o for o in 实体 if o.get("可点")]
    if 只要屏内:
        实体 = [o for o in 实体 if o.get("屏内")]
    d["实体"] = 实体
    return d


def 实体(g, 文字, 序号=0, 只屏内=True):
    """按文字找地图实体。返回 dict：ok / x / y / 文 / 序号。"""
    d = 列实体(g)
    if not d.get("ok"):
        return d
    候选 = [o for o in d.get("实体", [])
            if 文字 in (o.get("文") or "") and (not 只屏内 or o.get("屏内"))]
    if not 候选:
        return {"ok": False, "err": "地图上没找到「%s」%s" % (文字, "（屏内）" if 只屏内 else "")}
    if 序号 >= len(候选):
        return {"ok": False, "err": "「%s」只有 %d 个，要第 %d 个" % (文字, len(候选), 序号 + 1)}
    o = 候选[序号]
    return {"ok": True, "x": o["x"], "y": o["y"], "文": o["文"], "宽": o.get("宽"),
            "高": o.get("高"), "候选数": len(候选)}


def _发(g, 类型, 点=None):
    """发一条输入事件。兼容两种连接对象：直连 Game 有 _即发（不等回包），
    常驻服务的代理只有 _call。"""
    参 = {"type": 类型, "touchPoints": ([点] if 点 else [])}
    快速 = getattr(g, "_即发", None)
    if callable(快速):
        return 快速("Input.dispatchTouchEvent", 参)
    return g._call("Input.dispatchTouchEvent", 参)


def 长按(g, 舞台x, 舞台y, 秒=1.5, 回读校验=True):
    """按住不放，for 经验书这类"长按可连续使用"的控件。

    流程：touchStart → 回读 stage.mouseX/Y 核对打准了 → 持续按住 秒 → touchEnd。
    返回 (成功, 说明dict)
    """
    x, y = float(舞台x), float(舞台y)
    目标 = (round(x, 1), round(y, 1))
    JS读 = "(function(){var S=window.frames[1].Laya.stage;return JSON.stringify({x:S.mouseX,y:S.mouseY});})()"

    css_x, css_y = _转(g, x, y)
    try:
        _发(g, "touchStart", {"x": round(css_x, 1), "y": round(css_y, 1)})
    except Exception as e:
        return (False, {"原因": "发 touchStart 失败：%s" % e})
    time.sleep(0.06)

    if 回读校验:
        try:
            raw = g.eval(JS读)
            d = raw if isinstance(raw, dict) else json.loads(raw)
            偏x = 目标[0] - float(d.get("x", 目标[0]))
            偏y = 目标[1] - float(d.get("y", 目标[1]))
            if abs(偏x) > 6 or abs(偏y) > 6:
                # 没打准：收掉重来一次（只重试一次，长按重试代价高）
                _发(g, "touchEnd")
                time.sleep(0.08)
                css_x, css_y = _转(g, x + 偏x, y + 偏y)
                _发(g, "touchStart", {"x": round(css_x, 1), "y": round(css_y, 1)})
                time.sleep(0.06)
        except Exception:
            pass

    time.sleep(max(0.2, float(秒)))
    try:
        _发(g, "touchEnd")
    except Exception as e:
        return (False, {"点": 目标, "原因": "发 touchEnd 失败：%s" % e})
    return (True, {"点": 目标, "按住秒": 秒})


def 点舞台(g, 舞台x, 舞台y, 回读校验=True, 最多试=3, 后等=0.0):
    """按舞台坐标点击。发 touchStart 后回读 stage.mouseX/Y 核对，准了才抬手。

    返回 (成功, 说明dict)
    """
    x, y = float(舞台x), float(舞台y)
    目标 = (round(x, 1), round(y, 1))
    JS读 = "(function(){var S=window.frames[1].Laya.stage;return JSON.stringify({x:S.mouseX,y:S.mouseY});})()"

    for 次 in range(最多试):
        css_x, css_y = _转(g, x, y)
        css_x, css_y = round(float(css_x), 2), round(float(css_y), 2)
        try:
            _发(g, "touchStart", {"x": round(css_x, 1), "y": round(css_y, 1)})
        except Exception as e:
            return (False, {"原因": "发 touchStart 失败：%s" % e})
        time.sleep(0.05)

        if not 回读校验:
            break
        实得 = None
        try:
            raw = g.eval(JS读)
            d = raw if isinstance(raw, dict) else json.loads(raw)
            实得 = (float(d.get("x", -1)), float(d.get("y", -1)))
        except Exception:
            实得 = None

        if 实得 is None:
            break
        偏x, 偏y = 目标[0] - 实得[0], 目标[1] - 实得[1]
        if abs(偏x) <= 6 and abs(偏y) <= 6:
            break        # 打准了
        # 没打准 → 先把这次按下的收掉，免得粘住
        try:
            _发(g, "touchEnd")
        except Exception:
            pass
        time.sleep(0.05)
        # ★ 2026-10-29 实测：stage.mouseX/Y 会读到脏值。
        #   目标 (60,1037) 发出去，读回来是 (506,1058)，差 446 像素 —— 这不可能是一次触摸的落点，
        #   是"上一帧残留 / 有别的层刚改写过"的脏数据。老代码拿它做修正 (x+偏x)，
        #   结果目标被带到 (506,1058) 再点下去，越试越远、点到完全无关的地方。
        #   所以：偏差 > 60 舞台像素一律判为脏数据 —— 不修正，按原坐标重发。
        if abs(偏x) > 60 or abs(偏y) > 60:
            if 次 == 最多试 - 1:
                break
            continue
        x, y = x + 偏x, y + 偏y
        if 次 == 最多试 - 1:
            return (False, {"点": 目标, "实得": 实得, "原因": "试了 %d 次都没打准" % 最多试})

    try:
        _发(g, "touchEnd")
    except Exception as e:
        return (False, {"点": 目标, "原因": "发 touchEnd 失败：%s" % e})
    if 后等:
        time.sleep(后等)
    return (True, {"点": 目标})


def 点实体(g, 文字, 序号=0, 只屏内=True, 后等=0.0):
    """找到地图实体并点它。返回 (成功, 说明dict)"""
    d = 实体(g, 文字, 序号=序号, 只屏内=只屏内)
    if not d.get("ok"):
        return (False, d)
    ok, r = 点舞台(g, d["x"], d["y"], 后等=后等)
    r.update({"文": d["文"], "实体坐标": (d["x"], d["y"]), "候选数": d.get("候选数")})
    return (ok, r)


def 主():
    import sys
    import 服
    import 认屏
    g = 服.接()
    print("当前页面：%s" % 认屏.认(g))
    if len(sys.argv) >= 3 and sys.argv[1] == "点":
        ok, r = 点实体(g, sys.argv[2], 后等=1.0)
        print("点「%s」ok=%s %s" % (sys.argv[2], ok, json.dumps(r, ensure_ascii=False)))
        print("现在：%s" % 认屏.认(g))
        return 0
    d = 列实体(g, 只要屏内=True)
    if not d.get("ok"):
        print("列实体失败：%s" % d.get("err"))
        return 1
    print("舞台 %s，屏内实体 %d 个：" % (d.get("舞台"), len(d.get("实体", []))))
    for o in d.get("实体", [])[:40]:
        print("  [%3d] %-34s (%4s,%4s) %3dx%-3d 可点=%s"
              % (o["i"], o["文"][:34], o["x"], o["y"], o["宽"], o["高"], o["可点"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
