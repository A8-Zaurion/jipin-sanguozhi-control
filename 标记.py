# -*- coding: utf-8 -*-
"""
标记.py —— 自动找地图上的「民情」感叹号

判据（比纯金色检测稳）：
  1. 金色圆环（r 高、b 低）
  2. 圆环内部有白色感叹号笔画
两者同时满足才算，避免把地名标签、宝箱、装饰误判。

用法：
    python 标记.py                # 抓当前画面找
    python 标记.py 截图/x.png      # 指定图片
"""
import sys, os, json
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8"))
VP = CFG["cdp"]["viewport"]


def label_mask(mask):
    """4 邻域连通分量"""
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


def find(img, y_min_ratio=0.10, y_max_ratio=0.88, verbose=False):
    """返回 [(css_x, css_y, px, py, score), ...]"""
    a = np.asarray(img.convert("RGB")).astype(np.int16)
    H, W, _ = a.shape
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]

    gold = (r > 190) & (g > 135) & (g < 230) & (b < 105) & ((r - b) > 105)
    white = (r > 222) & (g > 222) & (b > 210)

    band = np.zeros_like(gold)
    band[int(H * y_min_ratio):int(H * y_max_ratio), :] = True
    gold = gold & band

    out = []
    for cy, cx in label_mask(gold):
        if len(cy) < 90:
            continue
        h = cy.max() - cy.min() + 1
        w = cx.max() - cx.min() + 1
        if not (34 <= h <= 115 and 34 <= w <= 115):
            continue
        if not (0.55 <= w / float(h) <= 1.75):     # 接近圆形
            continue
        y0, y1 = cy.min(), cy.max()
        x0, x1 = cx.min(), cx.max()
        # 内部白色笔画数量
        inner = white[y0:y1 + 1, x0:x1 + 1]
        wn = int(inner.sum())
        if wn < 12:
            continue
        fill = len(cy) / float(h * w)
        if fill > 0.75:          # 实心金块（宝箱等），不是环
            continue
        mx, my = int(cx.mean()), int(cy.mean())
        out.append({
            "px": mx, "py": my,
            "x": int((mx - VP["originX"]) / VP["dpr"]),
            "y": int((my - VP["originY"]) / VP["dpr"]),
            "w": w, "h": h, "white": wn, "fill": round(fill, 2),
        })
    out.sort(key=lambda d: d["py"])
    return out


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else None
    if path and os.path.exists(path):
        img = Image.open(path).convert("RGB")
    else:
        import 自动 as AUTO
        a = AUTO.Auto()
        try:
            img = a.grab(force=True)
        finally:
            a.close()
    res = find(img, verbose=True)
    print("图 %dx%d  找到候选 %d 个" % (img.size[0], img.size[1], len(res)))
    for i, d in enumerate(res, 1):
        print("  %d) 物理(%d,%d) %dx%d 白%d 填充%.2f -> CSS(%d,%d)"
              % (i, d["px"], d["py"], d["w"], d["h"], d["white"], d["fill"], d["x"], d["y"]))


if __name__ == "__main__":
    main()
