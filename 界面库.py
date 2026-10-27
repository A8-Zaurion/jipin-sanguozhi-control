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
import base64
import io
import json
import os
import sys
import time

import numpy as np
from PIL import Image

库文件 = "记忆/界面库.jsonl"
阈值 = 0.96


def 量化(v):
    """576 维 float → int8 → base64。体积从 ~15KB/条 降到 ~800B/条（约 20 倍）。
    向量本来就是 L2 归一化的（每维在 -1~1），int8 精度 1/127，余弦误差 <1e-3，
    对 0.96 阈值的匹配没有实际影响。"""
    q = np.round(np.asarray(v, dtype=np.float32) * 127.0).astype(np.int8)
    return base64.b64encode(q.tobytes()).decode("ascii")


def 还原(s):
    q = np.frombuffer(base64.b64decode(s), dtype=np.int8).astype(np.float32)
    v = q / 127.0
    n = np.linalg.norm(v)
    return (v / n).tolist() if n > 1e-6 else v.tolist()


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
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            # 兼容三种存法：q(int8压缩) / 向量 / v256(旧)
            if "q" in r:
                r["向量"] = 还原(r["q"])
            elif "向量" not in r and "v256" in r:
                r["向量"] = r["v256"]
            out.append(r)
    return out


def 存库(库):
    os.makedirs("记忆", exist_ok=True)
    with open(库文件, "w", encoding="utf-8") as f:
        for r in 库:
            r = dict(r)
            if "向量" in r:
                r["q"] = 量化(r["向量"])
                del r["向量"]
            r.pop("v256", None)
            f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")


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


def 学(名, 动作="", im=None, 追加=True, 步骤=None):
    """默认追加样本（同一界面存多张，应对动态元素）；追加=False 时覆盖旧样本
    步骤=[[x,y,等ms], ...] 时，这条界面就带上固定流程，套路.跑流程() 可以直接连点到底"""
    im = im or 取当前图()
    库 = 载库()
    if not 追加:
        库 = [r for r in 库 if r["名"] != 名]
    else:
        # 同名已有 5 条就不再追加（防库膨胀）
        if sum(1 for r in 库 if r["名"] == 名) >= 5:
            库 = [r for r in 库 if r["名"] != 名]
    条 = {"名": 名, "向量": 指纹(im), "动作": 动作, "次数": 1}
    if 步骤:
        条["步骤"] = [list(s) for s in 步骤]
    库.append(条)
    存库(库)
    return 名


def 认记录(im=None, 库=None):
    """认界面并返回整条记录（含 步骤），给 套路.跑流程() 用。"""
    名, 分, _, 耗 = 认(im, 库)
    if not 名:
        return None, 分, 耗
    库 = 库 if 库 is not None else 载库()
    for r in 库:
        if r.get("名") == 名:
            return r, 分, 耗
    return None, 分, 耗


def 压缩():
    """把现有库整体重写为 int8 压缩格式，并顺手清掉同名超量的重复样本"""
    库 = 载库()
    前 = os.path.getsize(库文件) if os.path.exists(库文件) else 0
    # 同名最多留 5 条，保留次数最高的
    计数 = {}
    保 = []
    for r in sorted(库, key=lambda x: -x.get("次数", 0)):
        n = r["名"]
        计数[n] = 计数.get(n, 0) + 1
        if 计数[n] <= 5:
            保.append(r)
    存库(保)
    后 = os.path.getsize(库文件)
    print("界面库压缩：%d 条保留 %d 条，%.1f KB → %.1f KB（%.0f%%）"
          % (len(库), len(保), 前 / 1024.0, 后 / 1024.0,
             (100.0 * 后 / 前) if 前 else 0))
    return 保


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
        print("库内 %d 条，%.1f KB" % (len(库),
              os.path.getsize(库文件) / 1024.0 if os.path.exists(库文件) else 0))
        for r in 库:
            print("  %-16s 次数%2d 动作=%s 步骤=%s"
                  % (r["名"], r.get("次数", 0), r.get("动作", ""),
                     "有%d步" % len(r["步骤"]) if r.get("步骤") else "无"))
    elif cmd == "压缩":
        压缩()


if __name__ == "__main__":
    主()
