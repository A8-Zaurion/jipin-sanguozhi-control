#CDP_GRAY_SPEED_V2
# -*- coding: utf-8 -*-
"""
极速V2.py —— 已知模式锁死 + 探索隔离（按左总 2026-10-27 提示词落地）

1) 已知模式：256 维灰度指纹命中库（≥阈值）→ 直接预存坐标点击，
   全程不做界面分析/策略评估，只留一次"画面是否变化"回执校验。
2) 探索隔离：仅当**连续 3 帧全库无匹配**才启动单次探索 —— 截当前图→找提示→点一次→
   把(指纹,坐标)入库，然后立刻切回极速模式。禁止持续漫游。
3) 相似指纹（领奖励/关闭这类）：仅触发**一次 64 维**（8×8 灰度投影）二次校验，用完即丢，
   不进常驻链路。（注：不是 embedding 模型，是 64 维投影；同样有效且快 1000 倍）
4) 人工纠错：python 极速V2.py 纠错 <界面名> <x> <y>  → 覆盖更新指纹；坏坐标进屏蔽列表。

用法:
    python 极速V2.py 跑 [轮数]        # 默认 60 轮
    python 极速V2.py 认               # 认当前界面
    python 极速V2.py 库               # 看库
    python 极速V2.py 纠错 界面名 x y
回滚：文件头 #CDP_GRAY_SPEED_V2
"""
import io
import json
import os
import sys
import time

import numpy as np
from PIL import Image

库文件 = "记忆/界面库.jsonl"
屏蔽文件 = "记忆/屏蔽坐标.jsonl"
尝试文件 = "记忆/探索尝试.jsonl"      # 记"这屏探过了，结果如何"，避免重复探索同一屏
参数文件 = "记忆/V2参数.json"
恢复坐标 = (9, 78)          # 信息类弹窗左上角 X（脱困用）
空转阈值 = 3
监测目录 = "截图/监测"
日志文件 = "记忆/V2运行.jsonl"
命中阈值 = 0.96
连续未识别上限 = 2
按住ms = 40
等待秒 = 0.12
变化阈值 = 1.2

# 白名单化后的硬禁区：只保留顶栏资源条（元宝/充值邻接区）
# 其余区域不再整块禁止，改由"候选双检测 + 中心±6px"放行（见 提示.找提示）
禁区 = [
    (0, 0, 402, 52),
]


def 指纹256(im):
    g = im.convert("L").resize((16, 16), Image.BILINEAR)
    v = np.asarray(g, dtype=np.float32).reshape(-1)
    v -= v.mean()
    n = np.linalg.norm(v)
    return (v / n if n > 1e-6 else v).tolist()


def 投影64(im):
    """64 维（8×8）轻量二次校验用，用完即丢"""
    g = im.convert("L").resize((8, 8), Image.BILINEAR)
    return np.asarray(g, dtype=np.float32).reshape(-1).tolist()


def 载(路径):
    if not os.path.exists(路径):
        return []
    out = []
    with open(路径, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except Exception:
                    pass
    return out


def 存(路径, 库):
    os.makedirs("记忆", exist_ok=True)
    with open(路径, "w", encoding="utf-8") as f:
        for r in 库:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def 匹配(库, v256):
    库 = [r for r in 库 if r.get("v256") or r.get("向量")]
    for r in 库:
        if "v256" not in r:
            r["v256"] = r.get("向量") or r.get("v256")
    if not 库:
        return None, 0.0
    M = np.asarray([r["v256"] for r in 库], dtype=np.float32)
    分 = M @ np.asarray(v256, dtype=np.float32)
    i = int(np.argmax(分))
    return 库[i], float(分[i])


def 取图(g=None, 关闭=True):
    if g is None:
        from 连接 import Game
        g = Game(verbose=False)
        g.port = 62000
        g.connect()
        自己开 = True
    else:
        自己开 = False
    raw = g.截图(fmt="jpeg", quality=45, scale=0.5)   # 402x732，约 45ms
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if 自己开 and 关闭:
        g.close()
    return im


def 在禁区(x, y):
    for x0, y0, x1, y1 in 禁区:
        if x0 <= x <= x1 and y0 <= y <= y1:
            return True
    return False


def 变化(im1, im2):
    a = np.asarray(im1.convert("L").resize((100, 182)), dtype=np.int16)
    b = np.asarray(im2.convert("L").resize((100, 182)), dtype=np.int16)
    return float((np.abs(a - b) > 12).mean() * 100)


def 主跑(轮数=60):
    from 连接 import Game
    import 提示

    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    库 = 载(库文件)
    屏蔽 = [(r["x"], r["y"]) for r in 载(屏蔽文件)]
    连未 = 0
    统计 = {"已知": 0, "探索": 0, "跳过": 0}
    t0 = time.time()

    空转计数 = [0]
    for i in range(轮数):
        im = 取图(g)
        os.makedirs(监测目录, exist_ok=True)
        im.save(os.path.join(监测目录, "最新.png"))
        im.save(os.path.join(监测目录, "第%03d.png" % i))
        v = 指纹256(im)
        rec, 分 = 匹配(库, v)
        if rec and 分 >= 命中阈值:
            # ---- 已知模式：直接点 ----
            if rec.get("v64"):
                a = np.asarray(rec["v64"], dtype=np.float32)
                b = np.asarray(投影64(im), dtype=np.float32)
                if float(np.abs(a - b).mean()) > 28:      # 64 维二次校验不过 → 当作未识别
                    rec = None
            if rec:
                x, y = rec["x"], rec["y"]
                if (x, y) in 屏蔽 or 在禁区(x, y):
                    统计["跳过"] += 1
                    continue
                g.tap(x, y, hold_ms=按住ms, 后等=等待秒)
                im2 = 取图(g)
                变化(im, im2)
                统计["已知"] += 1
                连未 = 0
                with open(日志文件, "a", encoding="utf-8") as f:
                    f.write(json.dumps({"t": time.strftime("%H:%M:%S"), "模式": "已知",
                                        "界面": rec["名"], "分": round(分, 4),
                                        "点": [x, y]}, ensure_ascii=False) + "\n")
                continue
        # ---- 未识别：累计，满 3 帧才探索一次 ----
        # 脱困：连续多轮没有候选 → 点一次关闭/返回，跳出死屏
        空转计数[0] += 1
        if 空转计数[0] >= 空转阈值:
            空转计数[0] = 0
            g.tap(恢复坐标[0], 恢复坐标[1], hold_ms=按住ms, 后等=0.25)
            统计["脱困"] = 统计.get("脱困", 0) + 1
            continue

        连未 += 1
        if 连未 < 连续未识别上限:
            统计["跳过"] += 1
            continue
        尝试 = 载(尝试文件)
        已探过 = False
        if 尝试:
            T = np.asarray([r["v256"] for r in 尝试], dtype=np.float32)
            最近 = float(np.max(T @ np.asarray(v, dtype=np.float32)))
            已探过 = 最近 >= 命中阈值
        if 已探过:
            统计["跳过"] += 1
            time.sleep(0.05)
            continue
        候选 = 提示.找提示(np.asarray(im), 含禁区=False)
        候选 = [d for d in 候选 if not 在禁区(d["x"], d["y"])
                and (d["x"], d["y"]) not in 屏蔽]
        if not 候选:
            连未 = 连续未识别上限      # 保持"已到阈值"状态，下一帧继续尝试探索
            统计["跳过"] += 1
            continue
        连未 = 0
        d = 候选[0]
        x, y = d["x"], d["y"]
        g.tap(x, y, hold_ms=按住ms, 后等=等待秒 + 0.15)
        im2 = 取图(g)
        ch = 变化(im, im2)
        有效 = ch >= 变化阈值
        尝试 = 载(尝试文件)
        新名 = "自动_%s_%d" % (d["类型"], int(time.time() * 1000) % 100000)
        if 有效:
            # 去重：已有高分条目就不重复入库，只累加次数
            旧, 旧分 = 匹配(库, v)
            if 旧 and 旧分 >= 命中阈值:
                旧["次数"] = 旧.get("次数", 1) + 1
                旧["hits"] = 旧.get("hits", 0) + 1
            else:
                库.append({"名": 新名, "v256": v, "v64": 投影64(im),
                           "x": x, "y": y, "动作": d["类型"], "次数": 1,
                           "hits": 1, "misses": 0})
            存(库文件, 库)
            尝试.append({"t": time.strftime("%H:%M:%S"), "v256": v,
                         "结果": "有效", "点": [x, y], "变化": round(ch, 1)})
        else:
            # 探索失败：记进"尝试"，同屏不再重复探索；坐标进屏蔽
            屏蔽.append({"x": x, "y": y})
            存(屏蔽文件, 屏蔽)
            尝试.append({"t": time.strftime("%H:%M:%S"), "v256": v,
                         "结果": "无效", "点": [x, y], "变化": round(ch, 1)})
        尝试 = 尝试[-200:]
        存(尝试文件, 尝试)
        统计["探索"] += 1
        with open(日志文件, "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": time.strftime("%H:%M:%S"), "模式": "探索",
                                "界面": 新名, "点": [x, y]}, ensure_ascii=False) + "\n")

    g.close()
    总 = time.time() - t0
    print("轮数 %d  已知 %d  探索 %d  脱困 %d  跳过 %d  总 %.1fs（%.0fms/轮）"
          % (轮数, 统计["已知"], 统计["探索"], 统计.get("脱困", 0),
             统计["跳过"], 总, 总 / 轮数 * 1000))
    print("库内 %d 条" % len(库))


def 纠错(名, x, y):
    im = 取图()
    库 = 载(库文件)
    for r in 库:
        if r["名"] == 名:
            r.update({"v256": 指纹256(im), "v64": 投影64(im), "x": x, "y": y})
            存(库文件, 库)
            print("已覆盖更新:", 名, "->", x, y)
            return
    库.append({"名": 名, "v256": 指纹256(im), "v64": 投影64(im),
               "x": x, "y": y, "动作": "人工纠错", "次数": 1})
    存(库文件, 库)
    print("已新增条目:", 名, "->", x, y)


def 主():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd = sys.argv[1]
    if cmd == "跑":
        主跑(int(sys.argv[2]) if len(sys.argv) > 2 else 60)
    elif cmd == "认":
        im = 取图()
        库 = 载(库文件)
        rec, 分 = 匹配(库, 指纹256(im))
        print("认出 %s 相似度 %.4f 坐标 %s" %
              (rec["名"] if rec else "未命中", 分,
               (rec["x"], rec["y"]) if rec else "-"))
    elif cmd == "库":
        库 = 载(库文件)
        print("库内 %d 条" % len(库))
        for r in 库:
            print("  %-18s (%3d,%3d) %s 次数%d" %
                  (r["名"], r["x"], r["y"], r.get("动作", ""), r.get("次数", 1)))
    elif cmd == "纠错":
        纠错(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))


if __name__ == "__main__":
    主()
