# -*- coding: utf-8 -*-
"""
界面库.py —— 轻量界面指纹库（先不上模型，用 256 维灰度指纹 + 余弦匹配）

为什么不用 embedding 模型：实测瓶颈是取帧(61ms)和点击(183ms)，
识别本身只要 0.4ms；小模型 CPU 推理 10~50ms 反而更慢。
样本 <200 时，指纹匹配的准确率不低于 embedding。

数据库：记忆/界面库.jsonl   每行 {名, 向量[256], 动作, 次数, 耗时ms}
匹配：余弦相似度，numpy 一次算完（几百条 <1ms）
未命中（相似度<阈值）自动新建条目 + 记一条"待命名"

用法:
    python 界面库.py 学 <名字> [动作]     # 用当前画面学一条
    python 界面库.py 认                   # 认当前界面
    python 界面库.py 列表
"""
import io
import json
import os
import sys
import time

import numpy as np
from PIL import Image

库文件 = "记忆/界面库.jsonl"
阈值 = 0.96


def 指纹(im):
    """3x3 分块指纹（每块 8x8 = 576 维），顶栏/底栏权重高于中间地图区。
    为什么：全图 16x16 会把"封地"和"世界地图"混成一个（都是地图+底栏），
    实测误判过 0.965。分块加权后顶栏文字差异能拉开。"""
    g = im.convert("L")
    W, H = g.size
    # (x起, y起, x止, y止, 权重)
    块表 = [
        (0.00, 0.00, 0.33, 0.30, 1.4), (0.33, 0.00, 0.67, 0.30, 1.0),
        (0.67, 0.00, 1.00, 0.30, 1.4),
        (0.00, 0.30, 0.33, 0.62, 0.7), (0.33, 0.30, 0.67, 0.62, 0.5),
        (0.67, 0.30, 1.00, 0.62, 0.7),
        (0.00, 0.62, 0.33, 0.90, 0.9), (0.33, 0.62, 0.67, 0.90, 0.6),
        (0.67, 0.62, 1.00, 0.90, 0.9),
        (0.00, 0.90, 0.50, 1.00, 1.6), (0.50, 0.90, 1.00, 1.00, 1.6),
    ]
    段 = []
    for x0, y0, x1, y1, w in 块表:
        box = (int(x0 * W), int(y0 * H), max(int(x1 * W), 1), max(int(y1 * H), 1))
        c = np.asarray(g.crop(box).resize((8, 8), Image.BILINEAR),
                       dtype=np.float32).reshape(-1)
        c = c - c.mean()
        n = np.linalg.norm(c)
        段.append((c / n if n > 1e-6 else c) * w)
    v = np.concatenate(段)
    n = np.linalg.norm(v)
    return (v / n if n > 1e-6 else v).tolist()


def 载库():
    if not os.path.exists(库文件):
        return []
    out = []
    with open(库文件, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except Exception:
                    pass
    return out


def 存库(库):
    os.makedirs("记忆", exist_ok=True)
    with open(库文件, "w", encoding="utf-8") as f:
        for r in 库:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def 取当前图():
    from 连接 import Game
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    raw = g.截图(fmt="jpeg", quality=80)
    g.close()
    return Image.open(io.BytesIO(raw))


def 认(im=None, 库=None):
    im = im or 取当前图()
    库 = 库 if 库 is not None else 载库()
    if not 库:
        return None, 0.0, None, 0.0
    v = np.asarray(指纹(im), dtype=np.float32)
    有效 = [r for r in 库 if r.get("向量") or r.get("v256")]
    for r in 有效:
        if "向量" not in r:
            r["向量"] = r.get("v256")
    if not 有效:
        return None, 0.0, None, 0.0
    库 = 有效
    M = np.asarray([r["向量"] for r in 库], dtype=np.float32)
    t = time.time()
    分 = M @ v
    耗 = (time.time() - t) * 1000
    # 同一界面可能存了多个样本（画面动态变化），按名字取最高分
    最好 = {}
    for i, r in enumerate(库):
        n = r["名"]
        if n not in 最好 or 分[i] > 最好[n][0]:
            最好[n] = (float(分[i]), i)
    名, (最高分, 序) = max(最好.items(), key=lambda kv: kv[1][0])
    return ((名, 最高分, 库[序].get("动作"), 耗) if 最高分 >= 阈值
            else (None, 最高分, None, 耗))


def 学(名, 动作="", im=None, 追加=True):
    """默认追加样本（同一界面存多张，应对动态元素）；追加=False 时覆盖旧样本"""
    im = im or 取当前图()
    库 = 载库()
    if not 追加:
        库 = [r for r in 库 if r["名"] != 名]
    else:
        # 同名已有 5 条就不再追加（防库膨胀）
        if sum(1 for r in 库 if r["名"] == 名) >= 5:
            库 = [r for r in 库 if r["名"] != 名]
    库.append({"名": 名, "向量": 指纹(im), "动作": 动作, "次数": 1})
    存库(库)
    return 名


def 主():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd = sys.argv[1]
    if cmd == "学":
        名 = sys.argv[2]
        动作 = sys.argv[3] if len(sys.argv) > 3 else ""
        print("已学:", 学(名, 动作))
    elif cmd == "认":
        名, 分, 动作, 耗 = 认()
        print("认出: %s 相似度 %.4f 动作=%s 匹配耗时 %.2fms" % (名, 分, 动作, 耗))
    elif cmd == "列表":
        库 = 载库()
        print("库内 %d 条" % len(库))
        for r in 库:
            print("  %-16s 次数%2d 动作=%s" % (r["名"], r.get("次数", 0), r.get("动作", "")))


if __name__ == "__main__":
    主()
