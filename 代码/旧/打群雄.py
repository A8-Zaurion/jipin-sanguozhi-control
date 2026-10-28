# -*- coding: utf-8 -*-
"""
打群雄.py —— 群雄逐鹿自动开打（左总 18:04：直接做，不解释）

分工（实测结论）：
  UI 层（面板/按钮/任务/数值）→ 用 找字 的文字坐标，5ms，准
  地图层（马贼/城池的 3D 场景）→ 文字坐标不跟相机，只能用截图找红色标签

流程：
  任务面板 → 群雄行「前往」→ 落世界地图 → 截图找红标签 → 点开
  → 面板里找「挑战/进攻/出征」文字按钮 → 点 → 找「出发」→ 点 → 战斗连点「下一战」
"""
import io
import sys
import time

import numpy as np
from PIL import Image

import 连接
import 找字
import 刷怪
import 领礼包
import 找按钮


def 开任务面板(g, 第几个=0):
    """回封地/世界后打开章节任务。返回是否成功"""
    for kw in ["任务"]:
        h = [t for t in 找字.找(g, kw, 上限=30) if 找字.在视口(g, t)]
        if h:
            x, y = 找字.转(h[第几个]["x"] + h[第几个]["w"] // 2,
                            h[第几个]["y"] + h[第几个]["h"] // 2)
            g.tap(x, y, hold_ms=80, 后等=0)
            time.sleep(0.7)
            return True
    return False


def 点前往(g, 关键字="群雄"):
    """在章节任务面板里，点含该关键字的行的「前往」。
    行的标题在左侧(x≈13)，按钮在右侧(x≈360)，y 基本一致。"""
    标题 = [t for t in 找字.找(g, 关键字, 上限=10) if 找字.在视口(g, t)]
    if not 标题:
        return None
    x0, y0 = 找字.转(标题[0]["x"] + 标题[0]["w"] // 2, 标题[0]["y"] + 标题[0]["h"] // 2)
    # 前往按钮在所有可见「前往」里挑 y 最接近这一行的
    按 = [t for t in 找字.找(g, "前往", 上限=40) if 找字.在视口(g, t)]
    if not 按:
        return None
    def 距(t):
        _, y = 找字.转(t["x"], t["y"] + t["h"] // 2)
        return abs(y - y0)
    按.sort(key=距)
    t = 按[0]
    x, y = 找字.转(t["x"] + t["w"] // 2, t["y"] + t["h"] // 2)
    g.tap(x, y, hold_ms=80, 后等=0)
    time.sleep(0.9)
    return (x, y)


def 截图找红标签(g):
    """地图层只能用截图找：红色「民情/切磋/马贼」标签。返回 CSS 点击点列表。"""
    a = np.asarray(Image.open(io.BytesIO(g.截图(fmt="jpeg", quality=70))).convert("RGB"),
                   dtype=np.int16)
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    红 = (R > 110) & (G < 120) & (B < 120) & ((R - G) > 40)
    出 = []
    for x0, y0, x1, y1, n in 找按钮.连通块(红, 最小点=20):
        bw, bh = x1 - x0, y1 - y0
        if not (24 <= bw <= 170 and 14 <= bh <= 64):
            continue
        cx, cy = (x0 + x1) // 4, (y0 + y1) // 4
        if not (40 <= cx <= 380 and 110 <= cy <= 620):
            continue
        块 = a[y0:y1, x0:x1]
        白 = int(((块[:, :, 0] > 175) & (块[:, :, 1] > 175) & (块[:, :, 2] > 165)).sum())
        if 白 < 12:
            continue
        出.append((cx, cy - 26, 白))       # 标签上方的图标就是点击点
    出.sort(key=lambda c: -c[2])
    return 出


def 打一场(g, 波数=6):
    if not 开任务面板(g):
        return "找不到「任务」按钮"
    点前往(g, "群雄")
    时 = time.time()
    标 = []
    while time.time() - 时 < 6:
        标 = 截图找红标签(g)
        if 标:
            break
        time.sleep(0.4)
    if not 标:
        return "地图上没扫到红标签（3D 地图只能用截图，可能没刷出来）"
    x, y, _ = 标[0]
    g.tap(x, y, hold_ms=90, 后等=0)
    time.sleep(1.0)
    钮 = None
    for kw in ["挑战", "进攻", "出征", "前往", "讨伐", "单挑"]:
        h = [t for t in 找字.找(g, kw, 上限=20) if 找字.在视口(g, t)]
        if h:
            t = h[0]
            钮 = (kw, 找字.转(t["x"] + t["w"] // 2, t["y"] + t["h"] // 2))
            break
    if not 钮:
        return "点开标记后没找到 挑战/进攻 类按钮"
    g.tap(钮[1][0], 钮[1][1], hold_ms=90, 后等=0)
    time.sleep(1.4)
    # 出征确认：优先找「出发」文字
    h = [t for t in 找字.找(g, "出发", 上限=10) if 找字.在视口(g, t)]
    if h:
        t = h[0]
        x2, y2 = 找字.转(t["x"] + t["w"] // 2, t["y"] + t["h"] // 2)
        g.tap(x2, y2, hold_ms=90, 后等=0)
    else:
        out = 刷怪.找出发按钮(np.asarray(Image.open(io.BytesIO(
            g.截图(fmt="jpeg", quality=70))).convert("RGB")))
        if not out:
            return "没找到「出发」（不盲点）"
        g.tap(out[0], out[1], hold_ms=90, 后等=0)
    time.sleep(2.0)
    for _ in range(波数):
        g.连点([(380, 705, 4200)], hold_ms=26, 间隔_ms=45)
    return "打完：标记(%d,%d) → %s(%d,%d)" % (x, y, 钮[0], 钮[1][0], 钮[1][1])


def 主(场=1):
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        找字.自标定(g)
        for i in range(场):
            print("第%d场：%s" % (i + 1, 打一场(g)), flush=True)
            time.sleep(1.5)
    finally:
        g.close()


if __name__ == "__main__":
    主(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
