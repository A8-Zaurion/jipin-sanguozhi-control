# -*- coding: utf-8 -*-
"""
截图对比工具 —— 判断"点一下有没有生效"，不用人看图。

用法：
  python 对比.py <图1> <图2>            输出差异百分比 + 差异区域
  python 对比.py 截图/前.png 截图/后.png

输出示例：
  差异 12.3%   差异区域 x 260..560 y 1140..1220
  => 界面有明显变化（阈值 3%）

用途：每次点击后抓图，用它判断是否生效，替代"人眼查看"。
"""
import sys

import numpy as np
from PIL import Image


def load(p):
    im = Image.open(p).convert("RGB")
    return im, np.asarray(im).astype(np.int16)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    p1, p2 = sys.argv[1], sys.argv[2]
    im1, a = load(p1)
    im2, b = load(p2)

    if a.shape != b.shape:
        print("尺寸不同: %s vs %s  => 窗口尺寸变了" % (a.shape[:2], b.shape[:2]))
        return 0

    d = np.abs(a - b).sum(2)
    mask = d > 45
    ratio = mask.sum() / mask.size * 100

    print("差异 %.2f%%" % ratio)
    if mask.sum() > 0:
        ys, xs = np.where(mask)
        print("差异区域: x %d..%d  y %d..%d  像素 %d"
              % (xs.min(), xs.max(), ys.min(), ys.max(), mask.sum()))
        cy, cx = int(ys.mean()), int(xs.mean())
        print("差异中心: 物理(%d,%d) -> CSS(%d,%d)" % (cx, cy, int((cx - 12) / 2), int((cy + 1) / 2)))

    if ratio > 3:
        print("=> 界面有明显变化，操作大概率生效")
    elif ratio > 0.5:
        print("=> 有轻微变化（可能是动画/倒计时）")
    else:
        print("=> 几乎无变化，操作大概率没生效")
    return 0


if __name__ == "__main__":
    sys.exit(main())
