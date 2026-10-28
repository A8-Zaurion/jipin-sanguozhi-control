# -*- coding: utf-8 -*-
"""
升级.py —— 自动把所有武将的等级拉满（初级经验书）

为什么需要它：英雄列表按战力重排，固定坐标会点到已满级的人。
这里用「点一次经验书，看数量区域像素变不变」来判断能不能升，
不用看图、不用 OCR。

用法：
    python 升级.py            # 从英雄列表开始，遍历 9 个卡位
    python 升级.py --dry      # 只检查，不点经验书
"""
import sys, os, json, time
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import 自动 as AUTO

# 九宫格卡位（820x1466 窗口实测）
CARDS = [(58, 253), (186, 253), (313, 253),
         (58, 418), (186, 418), (313, 418),
         (58, 580), (186, 580), (313, 580)]

BTN_UP = (163, 487)      # 英雄详情「升级」
CLOSE = (29, 273)        # 升级弹窗关闭
BACK = (31, 135)         # 返回
BOOK = (57, 404)         # 初级经验书

# 经验书数量小区域（按图片比例，窗口变化也能用）
BOOK_BOX = (0.17, 0.565, 0.26, 0.615)
# 满级提示黄字区域
WARN_BOX = (0.20, 0.775, 0.90, 0.830)


def crop_ratio(img, box):
    W, H = img.size
    return img.crop((int(box[0] * W), int(box[1] * H), int(box[2] * W), int(box[3] * H)))


def has_yellow_warning(img):
    """满级时弹窗底部会出黄字「无法升级,需要突破」"""
    a = np.asarray(crop_ratio(img, WARN_BOX).convert("RGB")).astype(int)
    if a.size == 0:
        return False
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    yellow = (r > 170) & (g > 130) & (b < 110)
    return yellow.sum() > 60


def book_sig(img):
    """经验书数量区域的像素指纹"""
    return np.asarray(crop_ratio(img, BOOK_BOX).convert("L")).astype(np.int16)


def popup_open(a):
    """升级弹窗打开时画面有半透明遮罩，平均亮度明显下降（实测 67 → 44）"""
    a.identify()
    return getattr(a, "bright", 99.0) < 55.0


def main():
    dry = "--dry" in sys.argv
    a = AUTO.Auto()
    log = []
    try:
        # 起点归位：先关掉可能开着的弹窗，再确保在英雄列表
        if popup_open(a):
            a.tap(*CLOSE)
            time.sleep(0.25)
        ui, d = a.identify()
        if not ui.startswith("英雄列表"):
            a.tap(*BACK)
            a.wait_for("英雄列表", 3.0)
            ui, d = a.identify()
        print("起点界面:", ui)

        for idx, (cx, cy) in enumerate(CARDS, 1):
            t0 = time.time()
            a.tap(cx, cy)
            ui, d, _ = a.wait_for("英雄详情", 2.5)
            if not ui.startswith("英雄详情"):
                print("卡位%d (%d,%d): 没进详情(当前 %s)，跳过" % (idx, cx, cy, ui))
                a.tap(*BACK)
                a.wait_for("英雄列表", 2.0)
                continue

            a.tap(*BTN_UP)
            time.sleep(0.35)
            if not popup_open(a):
                print("卡位%d: 升级弹窗没开（可能已满级）" % idx)
                a.tap(*BACK)
                a.wait_for("英雄列表", 2.0)
                log.append({"card": idx, "result": "无弹窗"})
                continue

            if dry:
                print("卡位%d: 可升级（dry 不点）" % idx)
                a.tap(*CLOSE)
                time.sleep(0.2)
                a.tap(*BACK)
                a.wait_for("英雄列表", 2.0)
                log.append({"card": idx, "result": "可升级"})
                continue

            # 连续点经验书，直到数量区域不再变化（用完 / 满级）
            used = 0
            prev = book_sig(a.grab(force=True))
            for _ in range(14):
                a.tap(*BOOK)
                time.sleep(0.04)
                img = a.grab(force=True)
                cur = book_sig(img)
                if cur.shape != prev.shape or not np.array_equal(cur, prev):
                    used += 1
                    prev = cur
                    if has_yellow_warning(img):
                        break
                else:
                    time.sleep(0.2)
                    if np.array_equal(book_sig(a.grab(force=True)), prev):
                        break
            el = time.time() - t0
            print("卡位%d: 使用经验书 %d 本，耗时 %.1fs" % (idx, used, el))
            log.append({"card": idx, "result": "升级", "books": used, "s": round(el, 1)})

            a.tap(*CLOSE)
            time.sleep(0.25)
            a.tap(*BACK)
            a.wait_for("英雄列表", 2.5)

        print("\n=== 汇总 ===")
        for r in log:
            print(r)
    finally:
        a.close()


if __name__ == "__main__":
    main()
