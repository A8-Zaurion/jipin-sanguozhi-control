# -*- coding: utf-8 -*-
"""
进游戏.py —— 死流程（固定状态机 + 固定坐标 + 模板比对）
目标：从「游戏刚打开/任意前置界面」一路推到主城，全程不做 AI 看图。

判定：一次截图 → 4 个固定区域灰度比对（MAE） → 取最小者 = 当前状态
每步耗时都会打印，用于持续提速。

用法:
    python 进游戏.py            # 推进到主城
    python 进游戏.py --测速     # 只测截图/判定耗时，不点击
"""
import io
import sys
import time

import numpy as np
from PIL import Image

from 连接 import Game

模版目录 = "模板/进游戏/"

# 状态 -> (模板文件, 裁切框(768x1428 坐标系), 该状态下要点的 CSS 坐标)
状态表 = {
    "主城": ("状态_主城_底栏.png", (0, 1362, 768, 1428), None),
    "公告": ("状态_公告_朕已阅.png", (250, 1340, 520, 1425), (193, 690)),
    "登录": ("状态_登录_进入游戏.png", (240, 975, 530, 1055), (193, 487)),
    "活动页": ("状态_活动页_标题.png", (250, 235, 530, 305), (32, 130)),
}
未知处理 = (192, 300)      # 认不出时：点屏幕中部（多半是立绘/弹窗，点一下会关）
未知阈值 = 20.0            # 最小 MAE 超过它就认为"认不出"

_模板缓存 = {}


def 载模板():
    if _模板缓存:
        return _模板缓存
    for 名, (文件, 框, _) in 状态表.items():
        _模板缓存[名] = np.asarray(Image.open(模版目录 + 文件).convert("L"), dtype=np.int16)
    return _模板缓存


def 判定(gray):
    """返回 (状态名, MAE)。gray 为 768x1428 灰度数组"""
    最佳, 最佳分 = None, 1e9
    for 名, (文件, 框, _) in 状态表.items():
        tpl = _模板缓存[名]
        x0, y0, x1, y1 = 框
        cur = gray[y0:y1, x0:x1]
        if cur.shape != tpl.shape:
            continue
        mae = float(np.abs(cur - tpl).mean())
        if mae < 最佳分:
            最佳, 最佳分 = 名, mae
    if 最佳分 > 未知阈值:
        return "未知", 最佳分
    return 最佳, 最佳分


_原始尺寸 = [804, 1464]


def 取图(g):
    """JPEG q40 全图；检测统一归一到 768x1428，点击坐标按原始尺寸换算"""
    raw = g.截图(fmt="jpeg", quality=40)
    img = Image.open(io.BytesIO(raw)).convert("L")
    _原始尺寸[0], _原始尺寸[1] = img.size
    if img.size != (768, 1428):
        img = img.resize((768, 1428))
    return np.asarray(img, dtype=np.int16), len(raw)


def 归一坐标转CSS(nx, ny):
    """归一图(768x1428)坐标 -> 真实 CSS 坐标"""
    return (nx * _原始尺寸[0] / 768.0 / 2.0,
            ny * _原始尺寸[1] / 1428.0 / 2.0)


def 主流程(测速=False):
    t0 = time.time()
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    t连 = time.time() - t0

    载模板()
    步数 = 0
    记录 = []
    for i in range(12):
        t = time.time()
        gray, n = 取图(g)
        t截 = time.time() - t
        t = time.time()
        状态, 分 = 判定(gray)
        t判 = time.time() - t
        记录.append((i, 状态, 分, t截, t判))
        print("  #%d %-4s MAE=%.1f 截图=%.0fms 判定=%.1fms"
              % (i, 状态, 分, t截 * 1000, t判 * 1000), flush=True)
        if 状态 == "主城" or 测速:
            break
        坐标 = 状态表[状态][2] if 状态 in 状态表 else 未知处理
        cx, cy = 归一坐标转CSS(*坐标)
        g.tap(cx, cy)
        步数 += 1
        time.sleep(0.45)

    g.close()
    总 = time.time() - t0
    print("\n连接=%.2fs  总耗时=%.2fs  点击步数=%d" % (t连, 总, 步数))
    if 记录:
        均截 = sum(r[3] for r in 记录) / len(记录) * 1000
        均判 = sum(r[4] for r in 记录) / len(记录) * 1000
        print("平均：截图 %.0fms  判定 %.1fms" % (均截, 均判))
    return 记录[-1][1] == "主城" if 记录 else False


if __name__ == "__main__":
    ok = 主流程(测速="--测速" in sys.argv)
    print("结果:", "主城 ✅" if ok else "未到主城 ❌")
