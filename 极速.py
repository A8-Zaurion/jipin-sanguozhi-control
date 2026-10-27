#CDP_SPEED_V1
# -*- coding: utf-8 -*-
"""
极速.py —— 按「极速点击代理模式」四条落地（采纳程度见注释）

1) 双档取图（部分采纳）：低分辨率(scale .25, ~37ms) 只做"有无变化/弹窗在场"判定，
   精确模板匹配仍用原图 —— 实测降分辨率只省 24ms，瓶颈是取帧不是像素。
2) 预存坐标直发（采纳）：命中坐标表就点，不做策略评估、不试探。
3) 校验 1 次 + 补点 1 次（采纳）：一次变化回执检查，未命中补点一次即放弃。
4) 阈值自优化（采纳，带回滚）：每 100 次统计命中率，<95% 自动回滚上一版参数。

回滚：文件头 #CDP_SPEED_V1 标记；有问题 git checkout 上一提交即可。
"""
import io
import json
import os
import time

import numpy as np
from PIL import Image

from 连接 import Game

统计文件 = "记忆/极速统计.jsonl"
参数文件 = "记忆/极速参数.json"
默认参数 = {"变化阈值": 1.2, "低分辨率": 0.25, "按住ms": 40, "等待秒": 0.18}


def 载参数():
    if os.path.exists(参数文件):
        try:
            with open(参数文件, encoding="utf-8") as f:
                p = json.load(f)
            return {**默认参数, **p}
        except Exception:
            pass
    return dict(默认参数)


def 存参数(p):
    os.makedirs("记忆", exist_ok=True)
    with open(参数文件, "w", encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)


def 快图(g, 参数):
    """低分辨率灰度图（约 37ms）"""
    raw = g.截图(fmt="jpeg", quality=35, scale=参数["低分辨率"])
    im = Image.open(io.BytesIO(raw)).convert("L")
    return np.asarray(im, dtype=np.int16), im.size


def 变化率(a, b):
    if a.shape != b.shape:
        return 100.0
    return float((np.abs(a - b) > 12).mean() * 100)


def 点(g, x, y, 标签, 参数):
    """直发点击 + 单次校验 + 未命中补点一次。返回 (命中, 总耗时ms, 变化率%)"""
    t0 = time.time()
    前, _ = 快图(g, 参数)
    g.tap(x, y, hold_ms=参数["按住ms"], 后等=参数["等待秒"])
    后, _ = 快图(g, 参数)
    d = 变化率(前, 后)
    命中 = d >= 参数["变化阈值"]
    if not 命中:
        g.tap(x, y, hold_ms=参数["按住ms"], 后等=参数["等待秒"])
        后2, _ = 快图(g, 参数)
        d = 变化率(前, 后2)
        命中 = d >= 参数["变化阈值"]
    耗时 = (time.time() - t0) * 1000
    os.makedirs("记忆", exist_ok=True)
    with open(统计文件, "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": time.strftime("%H:%M:%S"), "标签": 标签,
                            "命中": 命中, "变化率": round(d, 2),
                            "耗时ms": round(耗时)}, ensure_ascii=False) + "\n")
    return 命中, 耗时, d


def 自优化():
    """每 100 次评估一次命中率；<95% 回滚上一版参数"""
    if not os.path.exists(统计文件):
        return None
    rows = []
    with open(统计文件, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass
    n = len(rows)
    if n < 100:
        return {"样本": n, "状态": "不足100，暂不优化"}
    命中 = sum(1 for r in rows if r.get("命中"))
    率 = 命中 / n * 100
    参数 = 载参数()
    if 率 < 95:
        备份 = 参数文件 + ".prev"
        if os.path.exists(备份):
            with open(备份, encoding="utf-8") as f:
                old = json.load(f)
            存参数(old)
            return {"样本": n, "命中率": round(率, 1), "动作": "回滚参数"}
        存参数(参数)
        return {"样本": n, "命中率": round(率, 1), "动作": "无备份，记录当前为基线"}
    备份 = 参数文件 + ".prev"
    with open(备份, "w", encoding="utf-8") as f:
        json.dump(参数, f, ensure_ascii=False, indent=2)
    return {"样本": n, "命中率": round(率, 1), "动作": "保存为基线"}



# ================= 护栏（盲点安全） =================
# 禁区：这些矩形内一律拒绝点击（活动banner / 充值入口 / 弹窗购买区）
禁区 = [
    (0, 0, 402, 52),        # ★ 顶栏资源条（元宝/银两/粮，点进去可能涉及充值）
    (60, 275, 360, 330),    # 主城"七日嘉年华"横幅一行
    (0, 170, 70, 300),      # 左侧活动图标列（七日活动/福利兑换等）
    (100, 470, 320, 540),   # 弹窗底部按钮区（常为"购买/兑换/确定"）
]

# 需要元宝的敏感区域（顶栏资源条）
资源条 = (0, 0, 402, 45)


def 在禁区(x, y):
    for x0, y0, x1, y1 in 禁区:
        if x0 <= x <= x1 and y0 <= y <= y1:
            return (x0, y0, x1, y1)
    return None


def 安全点(g, x, y, 标签, 参数, 允许禁区=False):
    """带护栏的点击：禁区拦截 → 点击 → 单次校验。返回 (结果, 说明)"""
    区 = 在禁区(x, y)
    if 区 and not 允许禁区:
        return False, "🚫 拒绝：点(%d,%d)落在禁区%s" % (x, y, 区)
    命中, 耗时, d = 点(g, x, y, 标签, 参数)
    # 自动采样入库：把"点击前是什么界面"和"点了哪里"绑定起来（自我优化的数据源）
    try:
        import 界面库
        名, 分, _, _ = 界面库.认()
        if 名 is None:
            名 = "未知_%d" % int(time.time() % 100000)
            界面库.学(名, "%s(%d,%d)" % (标签, x, y))
        # 记录动作样本
        with open("记忆/动作库.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"界面": 名, "相似度": round(分, 4), "动作": 标签,
                                "x": x, "y": y, "命中": 命中,
                                "耗时ms": round(耗时)}, ensure_ascii=False) + "\n")
    except Exception:
        pass
    return 命中, "点(%d,%d) %s 变化%.1f%% 耗时%.0fms" % (
        x, y, "命中" if 命中 else "未命中", d, 耗时)


def 主(轮数=10):
    参数 = 载参数()
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    结果 = []
    t0 = time.time()
    for i in range(轮数):
        # 任务条 → 章节任务面板；再关掉，循环测命中率
        命中, 耗时, d = 点(g, 223, 623, "任务条", 参数)
        结果.append((命中, 耗时, d))
        g.tap(31, 200, hold_ms=参数["按住ms"], 后等=0.12)   # 关面板
    总 = time.time() - t0
    命中数 = sum(1 for r in 结果 if r[0])
    print("轮数 %d  命中 %d  命中率 %.0f%%" % (轮数, 命中数, 命中数 / 轮数 * 100))
    print("单次平均耗时 %.0f ms（含点击+校验）" % (sum(r[1] for r in 结果) / 轮数))
    print("整体 %.2f 秒，每秒 %.2f 次操作" % (总, 轮数 / 总))
    print("自优化:", 自优化())
    g.close()
    return 结果


if __name__ == "__main__":
    import sys
    主(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
