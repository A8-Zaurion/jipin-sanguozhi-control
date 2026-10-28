# -*- coding: utf-8 -*-
"""
在游戏画面里自动找地图标记（民情感叹号 / 可领取气泡 / 金色圆标）
用法：
    python 找标记.py               # 抓当前画面并找
    python 找标记.py 截图/x.png    # 指定图片

输出：候选标记的物理坐标和 CSS 坐标（按 y 从上到下排序）
"""
import sys, os, json, subprocess
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8"))
VP = CFG["cdp"]["viewport"]


def grab(path):
    """抓当前游戏窗口；用 抓屏.py shot 保证与 CDP 坐标一致"""
    out = path or os.path.join(ROOT, "截图", "_找标记.png")
    subprocess.run([sys.executable, os.path.join(ROOT, "抓屏.py"), "shot", os.path.basename(out)], capture_output=True)
    return Image.open(out).convert("RGB")


def label_mask(mask):
    """简单连通分量（4邻域），返回 [(ys, xs), ...]"""
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    comps = []
    ys, xs = np.where(mask)
    for sy, sx in zip(ys, xs):
        if seen[sy, sx]:
            continue
        stack = [(sy, sx)]
        seen[sy, sx] = True
        cy, cx = [], []
        while stack:
            y, x = stack.pop()
            cy.append(y); cx.append(x)
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        comps.append((np.array(cy), np.array(cx)))
    return comps


def find_gold_badges(img, y_min=250, y_max=None):
    """找金色圆标（民情感叹号的边框、可领取气泡）"""
    a = np.asarray(img).astype(int)
    H, W, _ = a.shape
    y_max = y_max or int(H * 0.86)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    gold = (r > 195) & (g > 130) & (g < 220) & (b < 95) & ((r - b) > 110)
    gold[:y_min, :] = False
    gold[y_max:, :] = False
    comps = label_mask(gold)
    out = []
    for cy, cx in comps:
        if len(cy) < 120:
            continue
        h = cy.max() - cy.min() + 1
        w = cx.max() - cx.min() + 1
        if not (28 <= h <= 130 and 28 <= w <= 130):
            continue
        fill = len(cy) / float(h * w)
        if fill < 0.06:
            continue
        mx, my = int(cx.mean()), int(cy.mean())
        out.append({
            "px": mx, "py": my,
            "x": int((mx - VP["originX"]) / VP["dpr"]),
            "y": int((my - VP["originY"]) / VP["dpr"]),
            "w": w, "h": h, "n": len(cy),
        })
    out.sort(key=lambda d: d["py"])
    return out, (W, H)


def main():
    img = grab(sys.argv[1] if len(sys.argv) > 1 else None)
    res, size = find_gold_badges(img)
    print("窗口 %dx%d  候选金色标记 %d 个" % (size[0], size[1], len(res)))
    for i, d in enumerate(res, 1):
        print("  %d) 物理(%d,%d) 尺寸%dx%d 像素%d  ->  CSS(%d,%d)"
              % (i, d["px"], d["py"], d["w"], d["h"], d["n"], d["x"], d["y"]))


if __name__ == "__main__":
    main()
