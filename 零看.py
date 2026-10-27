# -*- coding: utf-8 -*-
"""
零看.py —— 零截图自动驾驶（左总 2026-10-27 12:30）

问题：之前每 1~2 个动作就截图 + 让 AI 看图 + 写分析，一张图 = 一次多模态调用（慢+贵）。
      点击本身只要 100ms，看一张图要几秒到十几秒、还烧 token。

做法：所有判定用代码做（0 token），跑完只返回一行文字。
      只有代码判不出来（真的新界面）才存图给人看。

判定（各 <10ms）
  亮度   全图均值，<52 = 有弹窗/暗化
  红点   橙红+黄圈
  金按钮 金色连通块（"领取/前往/出发/直接升级"）
  差异   两张图变化比例，判断点击是否生效

用法
  python 零看.py 探                 # 只报状态（一行文字）
  python 零看.py 跑 官邸升级         # 跑死套路，一行结果
  python 零看.py 点 201 548          # 单点 + 校验
  python 零看.py 表                 # 列出可用套路
"""
import io
import sys
import time

import numpy as np
from PIL import Image

from 连接 import Game
import 红点 as 红点模块
import 找按钮 as 找按钮模块

弹窗暗度 = 52.0
标准尺寸 = (804, 1464)


def 取图(g, q=45):
    raw = g.截图(fmt="jpeg", quality=q)
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if im.size != 标准尺寸:
        im = im.resize(标准尺寸)
    return np.asarray(im), raw


def 亮度(a):
    return float(a.mean())


def 弹窗度(a):
    """四角均值 / 全图均值。
    实测：弹窗=2.01（中间亮、背景压暗），无弹窗=1.20 → 阈值 1.6 极稳。"""
    g = np.asarray(Image.fromarray(a).convert("L").resize((100, 182)),
                   dtype=np.float32)
    块 = [g[:14, :20], g[:14, -20:], g[-14:, :20], g[-14:, -20:]]
    四 = float(np.mean([b.mean() for b in 块]))
    全 = float(g.mean())
    return 四 / 全 if 全 > 1e-6 else 0.0


def 红点(a):
    try:
        return 红点模块.找(a)
    except Exception:
        return []


def 金按钮(a):
    try:
        h = a.shape[0]
        块 = 找按钮模块.连通块(找按钮模块.金色掩码(a))
        出 = []
        for x0, y0, x1, y1, n in 块:
            bw, bh = x1 - x0, y1 - y0
            if bw < 90 or bh < 34:
                continue
            cy = (y0 + y1) // 2
            if cy < h * 0.4:
                continue
            出.append(((x0 + x1) // 4, cy // 2, n))
        出.sort(key=lambda c: -c[2])
        return 出
    except Exception:
        return []


def 差异(a1, a2):
    d = np.abs(a1.astype(np.int16) - a2.astype(np.int16)).max(axis=2)
    return float((d > 14).mean() * 100)


def 界面(a):
    """用现有灰度指纹库认界面（0 token）"""
    try:
        import 界面库
        r = 界面库.认(Image.fromarray(a))
        名 = r[0]
        分 = r[1]
        if 名:
            return "%s(%.2f)" % (名, 分)
        return "未知(%.2f)" % 分
    except Exception:
        return "?"


def 状态(a):
    """一行文字描述，不存图"""
    亮 = 亮度(a)
    点 = 红点(a)
    金 = 金按钮(a)
    度 = 弹窗度(a)
    段 = [界面(a),
          "亮%.0f" % 亮,
          "弹窗%.2f%s" % (度, "✅" if 度 > 1.6 else ""),
          "红点%d" % len(点)]
    if 点:
        段.append("".join("(%d,%d)" % (d["x"] // 2, d["y"] // 2) for d in 点[:4]))
    段.append("金%d" % len(金))
    if 金:
        段.append("大金(%d,%d)" % (金[0][0], 金[0][1]))
    return " ".join(段)


def 跑(g, 点列, 名="流程"):
    a0, _ = 取图(g)
    t0 = time.time()
    g.连点(点列, hold_ms=26, 间隔_ms=45)
    用时 = time.time() - t0
    a1, raw = 取图(g)
    ch = 差异(a0, a1)
    open("截图/零看_%s.jpg" % 名, "wb").write(raw)
    结论 = "%s %d步 %.2fs 变%.0f%%" % (名, len(点列), 用时, ch)
    if ch < 2:
        结论 += " ⚠无反应"
    结论 += " | " + 状态(a1)
    return 结论


# ============ 死套路（一次跑完，中间不截图） ============
套路表 = {
    # 封地→双击官邸→升级气泡→操作条升级
    "官邸": [(41, 688, 1700), (224, 241, 180), (224, 241, 1300),
           (224, 290, 1200), (138, 336, 1600)],
    # 总览→队列前往→双击铸币厂→升级气泡
    "铸币厂": [(347, 126, 1400), (336, 262, 1700), (221, 375, 180),
             (221, 375, 1200), (221, 424, 1200)],
    # 总览→队列前往→下拖两次→双击农庄→气泡
    "农庄": [(347, 126, 1400), (336, 262, 1700),
           (200, 520, 200), (200, 270, 900), (200, 520, 200), (200, 270, 900),
           (184, 402, 180), (184, 402, 1200), (184, 455, 1200)],
    # 封地→在线好礼礼包→领奖→关
    "在线好礼": [(41, 688, 1600), (200, 345, 1200), (201, 481, 1200),
             (200, 280, 500)],
    # 任务条→第一行领取→关→章节奖励领取→关
    "任务奖励": [(268, 627, 1400), (350, 454, 1100), (200, 280, 500),
             (350, 373, 1100), (200, 280, 500)],
    # 关弹窗（连点空白）
    "关弹窗": [(200, 280, 450), (200, 280, 450), (200, 280, 450)],
    # 底栏六按钮
    "回封地": [(41, 688, 1600)],
    "回英雄": [(123, 688, 1600)],
    "回征战": [(172, 688, 1600)],
    "回国家": [(385, 688, 1600)],
}


if __name__ == "__main__":
    命令 = sys.argv[1] if len(sys.argv) > 1 else "探"
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        if 命令 == "探":
            a, raw = 取图(g)
            print(状态(a))
        elif 命令 == "跑":
            名 = sys.argv[2]
            if 名 in 套路表:
                print(跑(g, 套路表[名], 名=名))
            else:
                print("可用: " + " / ".join(套路表.keys()))
        elif 命令 == "点":
            x, y = int(sys.argv[2]), int(sys.argv[3])
            print(跑(g, [(x, y, 1400)], 名="点%d_%d" % (x, y)))
        elif 命令 == "表":
            for k, v in 套路表.items():
                print("%-8s %d步" % (k, len(v)))
    finally:
        g.close()
