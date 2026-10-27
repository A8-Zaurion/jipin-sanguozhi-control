# -*- coding: utf-8 -*-
"""
安全.py —— 点击前的护栏（2026-10-27 20:05 左总批评后必须有的东西）

左总的原话：「你就是在乱点，你根本就没有看上。你这个都知道是充钱，你还点进去！」
那次实际发生的事：商店页 → 连试 3 个候选坐标 → 其中一下点开了充值页（¥6~¥1998）。
虽然没点任何档位、没有付款，但这条口子绝对不能再开。

本模块做三件事：
  1. 截图偏移自动算：截图含顶部标题栏，点击坐标是页面坐标（不含标题栏），
     偏移 = 截图CSS高 − 画布高。以前不知道这件事，所有截图系点击都偏 45 像素 → 乱点点空点错。
  2. 危险页识别：充值页 / 支付页 / 缺元宝提示，一律视为危险，只允许"关闭"。
  3. 点击前守卫：危险状态下拒绝任何非关闭类点击，并记日志。

用法
    import 安全
    安全.装(g)                      # 连上后调一次，算截图偏移
    if 安全.危险(g): 安全.退出(g); continue
    安全.准点(g, "挑战")            # 危险页会直接拒绝
"""
import json
import time

# 出现这些词 = 高危页面（充值、支付、元宝不足）
危险词 = ("充值", "赠送 国家红包", "支付", "微信支付", "元宝不足", "余额不足",
          "确认购买", "立即购买", "去充值")

# 危险页里唯一允许点的东西
允许危险页操作 = ("关闭", "取消", "返回")


def 装(g):
    """算出「截图坐标 → 页面坐标」的偏移，存到 g.截图偏。"""
    try:
        import 标定
        d = 标定.取几何(g)
        cr = d["canvasRect"]
        # 截图高（CSS）与画布高之差 = 顶部标题栏
        import io
        from PIL import Image
        im = Image.open(io.BytesIO(g.截图(fmt="jpeg", quality=30)))
        截高 = im.size[1] / 2.0
        g.截图偏 = (0.0, 截高 - cr["h"])
        g.视口 = (cr["w"], cr["h"])
        return g.截图偏
    except Exception as e:
        g.截图偏 = (0.0, 0.0)
        return (0.0, 0.0, str(e))


def 页面坐标(g, x, y):
    """截图里量出来的坐标 → 真正能点的页面坐标"""
    ox, oy = getattr(g, "截图偏", (0.0, 0.0))
    return int(round(x - ox)), int(round(y - oy))


def 危险(g):
    """当前是否处于充值/支付类高危页面"""
    try:
        import 操作
        s = " ".join(操作.快照(g).keys())
        return any(w in s for w in 危险词)
    except Exception:
        return False


def 退出(g, 试=3):
    """从危险页退出来。只点左上角关闭区（页面坐标 y≈59），不碰任何档位。"""
    候选 = [(24, 59), (24, 45), (24, 30)]
    for i in range(试):
        for pt in 候选:
            g.tap(pt[0], pt[1], hold_ms=90, 后等=0)
            time.sleep(0.9)
            if not 危险(g):
                return True
    return not 危险(g)


def 准点(g, *a, **kw):
    """带护栏的点击：危险页一律拒绝"""
    if 危险(g):
        import 操作
        操作.记("拒绝点击：处于充值/支付页")
        return (0, False)
    import 操作
    return 操作.点(g, *a, **kw)


def 主():
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        print("截图偏移", 装(g))
        print("危险页?", 危险(g))
    finally:
        g.close()


if __name__ == "__main__":
    主()
