# -*- coding: utf-8 -*-
"""
玩.py —— 统一操作入口（点击 + 自动测反应耗时 + 记录）

核心：每次点击后连续截图，测两个数
  首响 = 从抬起手指到画面第一次有变化的毫秒数
  稳定 = 到画面不再变化的毫秒数
结果写入 记忆/点击耗时.jsonl，之后同类点击直接用实测均值当等待时间。

子命令:
  python 玩.py shot [名字]        截图到 截图/
  python 玩.py tap x y            点击(CSS坐标) + 测耗时
  python 玩.py tapw x y           同上，但用实测均值等待
  python 玩.py drag x1 y1 x2 y2   拖拽 + 测耗时
  python 玩.py 进游戏              死流程推进到主城
  python 玩.py 统计                看历史点击耗时统计
"""
import io
import json
import os
import sys
import time

import numpy as np
from PIL import Image

from 连接 import Game

耗时文件 = os.path.join("记忆", "点击耗时.jsonl")
阈值变化 = 2.0      # 灰度 MAE 超过它 = 画面开始变
阈值稳定 = 0.8      # 低于它 = 画面静止


def 灰度(raw):
    im = Image.open(io.BytesIO(raw)).convert("L")
    if im.size != (768, 1428):
        im = im.resize((768, 1428))
    return np.asarray(im, dtype=np.int16)


def 取灰(g):
    return 灰度(g.截图(fmt="jpeg", quality=40))


def 记一行(rec):
    os.makedirs("记忆", exist_ok=True)
    with open(耗时文件, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def 测反应(g, 动作, 超时=2.5):
    """动作：callable，内部执行点击/拖拽。返回 (首响ms, 稳定ms)"""
    base = 取灰(g)
    t0 = time.time()
    动作()
    t发 = time.time()
    首响 = None
    稳定 = None
    上一帧 = base
    静帧计数 = 0
    while time.time() - t发 < 超时:
        帧 = 取灰(g)
        mae = float(np.abs(帧 - base).mean())
        逐帧 = float(np.abs(帧 - 上一帧).mean())
        上一帧 = 帧
        if 首响 is None and mae > 阈值变化:
            首响 = (time.time() - t发) * 1000
        if 首响 is not None:
            if 逐帧 < 阈值稳定:
                静帧计数 += 1
                if 静帧计数 >= 2:
                    稳定 = (time.time() - t发) * 1000
                    break
            else:
                静帧计数 = 0
        time.sleep(0.02)
    if 稳定 is None:
        稳定 = (time.time() - t发) * 1000
    return 首响, 稳定


def 点击测(g, x, y, 记录=True, 标签=""):
    首响, 稳定 = 测反应(g, lambda: g.tap(x, y, 后等=0.0))
    rec = {"t": time.strftime("%H:%M:%S"), "x": x, "y": y,
           "首响ms": None if 首响 is None else round(首响),
           "稳定ms": round(稳定), "标签": 标签}
    if 记录:
        记一行(rec)
    print("  点击(%d,%d)  首响=%s ms  稳定=%d ms"
          % (x, y, "无变化" if 首响 is None else "%d" % 首响, 稳定), flush=True)
    return 首响, 稳定


def 统计():
    if not os.path.exists(耗时文件):
        print("还没有记录")
        return
    rows = []
    with open(耗时文件, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    稳定s = [r["稳定ms"] for r in rows]
    首响s = [r["首响ms"] for r in rows if r.get("首响ms")]
    print("样本 %d 条" % len(rows))
    if 稳定s:
        print("稳定：均值 %.0f ms  中位 %.0f ms  最小 %d  最大 %d"
              % (sum(稳定s) / len(稳定s), sorted(稳定s)[len(稳定s) // 2],
                 min(稳定s), max(稳定s)))
    if 首响s:
        print("首响：均值 %.0f ms  中位 %.0f ms  最小 %d  最大 %d"
              % (sum(首响s) / len(首响s), sorted(首响s)[len(首响s) // 2],
                 min(首响s), max(首响s)))
    for r in rows[-10:]:
        print("  %s (%s,%s) 首响=%s 稳定=%s %s"
              % (r["t"], r["x"], r["y"], r.get("首响ms"), r["稳定ms"], r.get("标签", "")))


def 读历史():
    if not os.path.exists(耗时文件):
        return []
    rows = []
    with open(耗时文件, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass
    return rows


def 学习等待(标签, 默认=700, 样本=5):
    """按同一标签最近 N 次实测的稳定时间，给出下次该等待多少毫秒"""
    vals = [r["稳定ms"] for r in 读历史()
            if r.get("标签") == 标签 and r.get("稳定ms")]
    if not vals:
        return 默认, 0
    vals = vals[-样本:]
    return max(250, min(2200, sum(vals) / len(vals))), len(vals)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    cmd = sys.argv[1]
    if cmd == "统计":
        统计()
        return 0

    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        if cmd == "shot":
            名 = sys.argv[2] if len(sys.argv) > 2 else "shot"
            raw = g.截图(fmt="jpeg", quality=80)
            open("截图/%s.jpg" % 名, "wb").write(raw)
            print("已保存 截图/%s.jpg (%dKB)" % (名, len(raw) // 1024))
        elif cmd in ("tap", "taps"):
            x, y = int(sys.argv[2]), int(sys.argv[3])
            标签 = sys.argv[4] if len(sys.argv) > 4 else ""
            if cmd == "taps":
                等待, n = 学习等待(标签)
                t0 = time.time()
                g.tap(x, y, 后等=等待 / 1000.0)
                print("  点击(%d,%d) 标签=%s 等待=%.0fms（学自 %d 次）总耗时=%.0fms"
                      % (x, y, 标签, 等待, n, (time.time() - t0) * 1000 + 80 + 62))
                记一行({"t": time.strftime("%H:%M:%S"), "x": x, "y": y,
                        "首响ms": None, "稳定ms": round(等待), "标签": 标签})
            else:
                点击测(g, x, y, 标签=标签)
        elif cmd == "drag":
            x1, y1, x2, y2 = (int(v) for v in sys.argv[2:6])
            首响, 稳定 = 测反应(g, lambda: g.拖拽(x1, y1, x2, y2))
            print("  拖拽(%d,%d)->(%d,%d) 首响=%s ms 稳定=%d ms"
                  % (x1, y1, x2, y2, 首响, 稳定))
            记一行({"t": time.strftime("%H:%M:%S"), "拖拽": [x1, y1, x2, y2],
                    "首响ms": None if 首响 is None else round(首响),
                    "稳定ms": round(稳定)})
        elif cmd == "进游戏":
            import 进游戏
            print("结果:", "主城" if 进游戏.主流程() else "未到主城")
    finally:
        g.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
