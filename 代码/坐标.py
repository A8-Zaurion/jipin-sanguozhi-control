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

# ---------------- 全局常量（标定一次，全程复用） ----------------
_态 = {
    "sx": 0.6422,     # 舞台 x → CSS x
    "sy": 0.6422,     # 舞台 y → CSS y
    "ox": 0.0,        # CSS x 偏移
    "oy": 0.0,        # CSS y 偏移（顶部微信标题栏，约 57）
    "SW": 640.0,      # 舞台宽
    "SH": 1085.0,     # 舞台高
    "截比": 2.0,      # 截图像素 / CSS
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


def 标定(g, 静默=True):
    """算一次换算常量并存全局。整个过程约 250ms（含一次截图），启动时调一次即可。

    优先级：
      · g 是客户端代理（有 几何()）→ 直接用常驻进程算好的常量，绝不自己重算
      · g 是真实连接 → 从画布/iframe 几何算，并用截图高度校验标题栏偏移
    """
    # 客户端：问常驻进程要，保证两个进程用同一套系数
    if hasattr(g, "几何"):
        try:
            d = g.几何()
            if d and d.get("就绪"):
                return _存({k: d[k] for k in ("sx", "sy", "ox", "oy", "SW", "SH", "截比")},
                           "常驻进程")
        except Exception:
            pass
        return 快照()

    d = json.loads(g.eval(JS_几何.strip() + "()"))
    if not d.get("ok"):
        raise RuntimeError("取几何失败：%s" % d.get("err"))

    cw, ch = float(d["canvas"]["w"]), float(d["canvas"]["h"])
    sw, sh = float(d["stage"][0]), float(d["stage"][1])
    sx, sy = cw / sw, ch / sh                                # 舞台 → CSS
    ox = float(d["iframe"]["x"]) + float(d["canvas"]["x"])
    oy_几何 = float(d["iframe"]["y"]) + float(d["canvas"]["y"])

    # 顶部标题栏：微信把画布往下推了一段，但 iframe 的 rect 有时不含这段（实测 rect.y=0）。
    # 这种情况下用"截图高 − 画布高"补，这是经过实测点中验证的（截图坐标 = 设备坐标）。
    oy = oy_几何
    截高 = None
    截比 = 2.0
    try:
        import io
        from PIL import Image
        with Image.open(io.BytesIO(g.截图(fmt="jpeg", quality=25))) as im:
            px_w, px_h = im.size
        截比 = px_w / float(d["inner"][0]) if d["inner"][0] else 2.0
        截高 = px_h / 截比
        if oy_几何 < 4.0 and (截高 - ch) > 4.0:
            oy = 截高 - ch
    except Exception:
        pass

    r = _存({"sx": sx, "sy": sy, "ox": ox, "oy": oy,
             "SW": sw, "SH": sh, "截比": 截比}, "画布实测")

    # 让老代码仍能读到视口（只做展示，不参与换算）
    try:
        g.视口 = (float(d["inner"][0]), float(d["inner"][1]))
    except Exception:
        pass

    if not 静默:
        print("[坐标] 舞台 %.0fx%.0f → CSS ×%.4f/%.4f 偏(%.1f,%.1f)  "
              "画布 %.0fx%.0f  标题栏 %.1f  截图比 ×%.1f"
              % (sw, sh, sx, sy, ox, oy, cw, ch, oy, 截比), flush=True)
        if abs(sx - sy) > 0.01:
            print("[坐标] ⚠ 两轴系数不等（%.4f vs %.4f），标定可能有误" % (sx, sy), flush=True)
    return r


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
