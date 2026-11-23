# -*- coding: utf-8 -*-
"""
坐标.py —— 唯一坐标权威（左总 2026-10-28 第三优先级：消灭换算时间）

以前有三套坐标混着用，每处都要现场换算，错一次就点偏：
    ① Laya 舞台坐标（JS 里 localToGlobal 给的，640×1085）
    ② 设备 CSS 坐标（Input.dispatchTouchEvent 要的，411×697 + 顶部标题栏偏移）
    ③ 截图坐标（像素，= CSS × 2，看图标百分比时用的）
  于是 找字.转() 换一次、Game.换算() 又换一次，靠"基准=视口"把第二次抵消掉，
  任何一处忘了设就先偏一次。这就是"点空了但校验说成功"的根因。

本模块立的规矩（全项目只准这一套）：
    1. 全项目只有一种坐标在流动：**Laya 舞台坐标**。
       JS 端直接返回舞台坐标，读到即可用，不做任何加工。
    2. 舞台 → 设备 的换算全项目只出现一次：连接.Game.tap/连点/拖拽 发指令前那一行。
    3. 换算系数在启动标定时算一次、存成全局常量，运行期一次都不再重算。
    4. 截图坐标只留给异常兜底（颜色找泡），且必须先经 反() 换回舞台坐标再点。
    5. 标定结果只由常驻进程（挂.py）持有；客户端（服.py）通过 几何() 同步，
       绝不自己再算一遍 —— 一个进程一套系数，不可能对不上。
"""

import json
import os
import time

# ---------------- 标定缓存（2026-10-29 期1：消灭"每次标定都要等截图"） ----------------
# 实测：一次全屏截图 10~13 秒，而标定只为拿"标题栏 45px 偏移"和"截图比 2.0"。
# 这两个值在同一个窗口布局下永远不变 → 存盘，命中就直接用，一次截图都不截。
# key 里带 画布尺寸 + 舞台尺寸 + 视口尺寸：窗口一改（拖动/缩放/换全屏）key 就不匹配 → 自动重标。
# 不信任旧缓存时：标定(g, 强制=True) 或 直接删掉 记忆/坐标缓存.json。
缓存文件 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "记忆", "坐标缓存.json")


def _键(cw, ch, sw, sh, d):
    return "%.1f|%.1f|%.1f|%.1f|%.1f|%.1f" % (
        cw, ch, sw, sh, float(d["inner"][0]), float(d["inner"][1]))


def _读缓存():
    try:
        with open(缓存文件, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def _写缓存(键, 几何):
    try:
        os.makedirs(os.path.dirname(缓存文件), exist_ok=True)
        with open(缓存文件, "w", encoding="utf-8") as f:
            json.dump({"键": 键, "几何": 几何, "时间": time.strftime("%Y-%m-%d %H:%M:%S")},
                      f, ensure_ascii=False)
    except Exception:
        pass

# ---------------- 全局常量（标定一次，全程复用） ----------------
_态 = {
    "sx": 0.6422,     # 舞台 x → CSS x
    "sy": 0.6422,     # 舞台 y → CSS y
    "ox": 0.0,        # CSS x 偏移
    "oy": 0.0,        # CSS y 偏移（顶部微信标题栏，约 45）
    "SW": 640.0,      # 舞台宽
    "SH": 1085.0,     # 舞台高
    "截比": 2.0,      # 截图像素 / CSS
    "视口W": 0.0,     # 标定时的 innerWidth（用来发现窗口尺寸变了）
    "视口H": 0.0,
    "可靠": False,    # 标题栏偏移是否经截图确认过
    "就绪": False,
    "来源": "默认",
}

JS_几何 = r"""
(function(){
  var out = {ok:false};
  try {
    var w = window.frames[1], L = w.Laya;
    var doc = w.document;
    var c = doc.getElementById("layaCanvas") || doc.querySelector("canvas");
    var cr = c.getBoundingClientRect();
    // iframe 在顶层页面里的位置：按 contentWindow 精确匹配，找不到再退回第 2 个
    var ifs = document.querySelectorAll("iframe"), f = null;
    for (var i = 0; i < ifs.length; i++){
      try { if (ifs[i].contentWindow === w) { f = ifs[i]; break; } } catch(e){}
    }
    if (!f && ifs.length > 1) f = ifs[1];
    var fr = f ? f.getBoundingClientRect() : {left:0, top:0, width:0, height:0};
    out.canvas = {x: cr.left, y: cr.top, w: cr.width, h: cr.height};
    out.canvasPx = [c.width, c.height];
    out.iframe = {x: fr.left, y: fr.top, w: fr.width, h: fr.height, 找到: !!f};
    out.stage = [L.stage.width, L.stage.height];
    out.scaleMode = L.stage.scaleMode;
    out.inner = [window.innerWidth, window.innerHeight];
    out.dpr = window.devicePixelRatio || 1;
    out.ok = true;
  } catch(e){ out.err = String(e); }
  return JSON.stringify(out);
})
"""


def _存(d, 来源):
    _态.update(d)
    _态["就绪"] = True
    _态["来源"] = 来源
    return 快照()


def 快照():
    """当前换算常量（诊断 / 日志 / 客户端同步用）"""
    return dict(_态)


def 就绪():
    return _态["就绪"]


def 舞台():
    """舞台尺寸 (SW, SH) —— 判断控件是否在屏内用这个，不用截图"""
    return (_态["SW"], _态["SH"])


def 标定(g, 静默=True, 允许无截图=False, 强制=False):
    """算一次换算常量并存全局。整个过程约 250ms（含一次截图），启动时调一次即可。

    优先级：
      · g 是客户端代理（有 几何()）→ 直接用常驻进程算好的常量，绝不自己重算
      · g 是真实连接 → 从画布/iframe 几何算，并用截图高度校验标题栏偏移

    ⚠ 以前截图失败会静默走 oy=0，结果整屏点偏 45 CSS（≈78 舞台像素），而且"就绪=True"
      没人发现。现在改成：拿不到截图就抛异常让上层重试（默认），确实拿不到才允许无截图。
    """
    # 客户端：问常驻进程要，保证两个进程用同一套系数
    if hasattr(g, "几何"):
        try:
            d = g.几何()
            if d and d.get("就绪"):
                # 用 get 兜底：老版本常驻进程没有新字段时也不至于 KeyError
                取 = {k: d.get(k, _态[k]) for k in ("sx", "sy", "ox", "oy", "SW", "SH",
                                                    "截比", "视口W", "视口H", "可靠")}
                return _存(取, d.get("来源", "常驻进程"))
        except Exception:
            pass
        return 快照()

    d = json.loads(g.eval(JS_几何.strip() + "()"))
    if not d.get("ok"):
        raise RuntimeError("取几何失败：%s" % d.get("err"))

    cw, ch = float(d["canvas"]["w"]), float(d["canvas"]["h"])
    sw, sh = float(d["stage"][0]), float(d["stage"][1])
    # 画布没布局好时给 0 —— 这时候标定出来的系数是垃圾，必须拒绝
    if cw < 10 or ch < 10 or sw < 10 or sh < 10:
        raise RuntimeError("画布/舞台尺寸异常：画布 %.0fx%.0f 舞台 %.0fx%.0f（游戏还没画出来？）"
                           % (cw, ch, sw, sh))

    # ★ 缓存命中就直接返回：几何只花了 10ms，省下的是一次 10 秒的截图。
    #   只有"从未标定过 / 窗口尺寸变了 / 手动强制"才会走到下面的截图分支。
    键 = _键(cw, ch, sw, sh, d)
    if not 强制:
        c = _读缓存()
        if c and c.get("键") == 键 and (c.get("几何") or {}).get("可靠"):
            旧 = c["几何"]
            r = _存({k: 旧[k] for k in ("sx", "sy", "ox", "oy", "SW", "SH",
                                        "截比", "视口W", "视口H", "可靠")}, "缓存")
            if not 静默:
                print("[坐标] 缓存命中（%s），0 截图：×%.4f 偏(%.1f,%.1f)"
                      % (c.get("时间", "?"), 旧["sx"], 旧["ox"], 旧["oy"]), flush=True)
            return r
    sx, sy = cw / sw, ch / sh                                # 舞台 → CSS
    ox = float(d["iframe"]["x"]) + float(d["canvas"]["x"])
    oy_几何 = float(d["iframe"]["y"]) + float(d["canvas"]["y"])

    # 顶部标题栏：微信把画布往下推了一段，但 iframe 的 rect 有时不含这段（实测 rect.y=0）。
    # 这种情况下用"截图高 − 画布高"补，这是经过实测点中验证的（截图坐标 = 设备坐标）。
    oy = oy_几何
    截比 = 2.0
    可靠 = False
    try:
        import io
        from PIL import Image
        with Image.open(io.BytesIO(g.截图(fmt="jpeg", quality=25))) as im:
            px_w, px_h = im.size
        if px_w < 10 or px_h < 10:
            raise RuntimeError("截图尺寸异常 %dx%d" % (px_w, px_h))
        # 截比 = 设备像素 / 视口CSS = dpr（实测 740/370 = 2.0，精确）。
        # 不要用 px_w/画布宽：画布比视口窄 1px（370 vs 369），那样算出来是 2.0054，
        # 会把"1px 边距"当成缩放，右侧累计偏 2px。innerW 拿不到才退回画布宽。
        截比 = px_w / float(d["inner"][0]) if float(d["inner"][0]) > 0 else px_w / cw
        截高 = px_h / 截比
        可靠 = True
        if oy_几何 < 4.0 and (截高 - ch) > 4.0:
            oy = 截高 - ch
    except Exception as e:
        if not 允许无截图:
            raise RuntimeError("标定需要一次截图确认顶部标题栏，但截图失败：%s" % e)
        oy = 0.0

    结果 = {"sx": sx, "sy": sy, "ox": ox, "oy": oy,
            "SW": sw, "SH": sh, "截比": 截比,
            "视口W": float(d["inner"][0]), "视口H": float(d["inner"][1]),
            "可靠": 可靠}
    r = _存(结果, "画布实测")
    # 只缓存"经截图确认过"的结果。没确认的（oy 按 0 处理）存进去就是把错值固化，
    # 下次反而更难查 —— 宁可下次再标一次。
    if 可靠:
        _写缓存(键, 结果)


    # 让老代码仍能读到视口（只做展示，不参与换算）。
    # 客户端（服.代理）不写：给代理设属性要多一次 socket 往返，纯浪费。
    if not hasattr(g, "几何"):
        try:
            g.视口 = (float(d["inner"][0]), float(d["inner"][1]))
        except Exception:
            pass

    if not 静默:
        print("[坐标] 舞台 %.0fx%.0f → CSS ×%.4f/%.4f 偏(%.1f,%.1f)  "
              "画布 %.0fx%.0f  标题栏 %.1f  截图比 %.3f%s"
              % (sw, sh, sx, sy, ox, oy, cw, ch, oy, 截比,
                 "" if 可靠 else "  ⚠ 未经验证"), flush=True)
        if abs(sx - sy) > 0.01:
            print("[坐标] ⚠ 两轴系数不等（%.4f vs %.4f），标定可能有误" % (sx, sy), flush=True)
        if not 可靠:
            print("[坐标] ⚠ 没截到图，标题栏偏移按 0 处理；"
                  "若实际有标题栏，点击会整体偏下约 %.0f 舞台像素"
                  % (45.0 / (sx or 0.5766)), flush=True)
    return r


def 尺寸变了(g):
    """窗口尺寸变了没有（1 次 eval，约 10ms）。变了就必须重标，否则整屏点偏。

    常驻进程每 10 秒抽查一次；客户端不用调。
    """
    if not _态["就绪"] or not _态["视口W"]:
        return True
    try:
        v = str(g.eval("window.innerWidth + ',' + window.innerHeight"))
        w, h = [float(x) for x in v.split(",")]
    except Exception:
        return False            # 读不到就当没变，不折腾
    return abs(w - _态["视口W"]) > 0.5 or abs(h - _态["视口H"]) > 0.5


def 越界(x, y, 边距=0):
    """舞台坐标是否在舞台外（诊断用；不拦截，因为有些按钮框会略微超界但仍然可点）"""
    return not (边距 <= x <= _态["SW"] - 边距 and 边距 <= y <= _态["SH"] - 边距)


def 转(x, y):
    """舞台坐标 → 设备 CSS 坐标。**全项目只允许在这里换一次。**"""
    return (_态["ox"] + x * _态["sx"], _态["oy"] + y * _态["sy"])


def 反(cx, cy):
    """设备 CSS 坐标 → 舞台坐标。只给截图兜底用（颜色找泡、按比例点）。"""
    return ((cx - _态["ox"]) / _态["sx"], (cy - _态["oy"]) / _态["sy"])


def 图转舞台(px, py):
    """截图像素坐标 → 舞台坐标（截图 = CSS × 截比，再减标题栏偏移）"""
    n = _态["截比"] or 2.0
    return 反(px / n, py / n)


if __name__ == "__main__":
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        标定(g, 静默=False)
        print(json.dumps(快照(), ensure_ascii=False, indent=2))
        for pt in [(320, 540), (0, 0), (640, 1085)]:
            css = 转(*pt)
            print("  舞台%-12s → CSS(%.1f,%.1f) → 反算%s" % (pt, css[0], css[1], 反(*css)))
    finally:
        g.close()
