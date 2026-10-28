# -*- coding: utf-8 -*-
"""
学习.py —— 录"人怎么玩"：定时采样，只在界面变化时截图存档。

为什么这样做（左总 2026-10-28 11:26）：
    录屏我看不了（不能解码视频），但**逐帧截图我能看**。
    所以不录像，改成"变化即采样"：
      每 0.4 秒读一次界面文字（2ms），一变化就截一张图存下来。
    这样几十张图就覆盖了他整段操作，而不是几百张无用的静帧。

存下来的东西（学习/ 目录）：
    轨迹.jsonl   每次变化一行：时间、图名、新增文字、消失文字、可点控件
    帧_NNN.jpg   变化那一刻的截图

之后我逐张看图 + 对照文字差，就能反推出：
    "他点了哪个按钮 → 出现了什么面板 → 又点了哪里"

用法
    python 学习.py 90          # 录 90 秒
    python 学习.py 90 0.3      # 录 90 秒，0.3 秒采样一次
"""
import json
import os
import re
import sys
import time

# 纯数字/倒计时（29分33秒 → 29分32秒）不算"界面变化"，否则每秒都记一帧，全是垃圾
_数字 = re.compile(r"^[\d\s:/%.,+\-第章节回层秒分时天万亿级个次点]+$")


def _是数字(s):
    s = s or ""
    return bool(_数字.match(s)) and any(c.isdigit() for c in s)

目录 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "学习")


def 主():
    import 服
    import 认屏
    import 任务

    秒数 = float(sys.argv[1]) if len(sys.argv) > 1 else 60.0
    间隔 = float(sys.argv[2]) if len(sys.argv) > 2 else 0.15

    try:
        g = 服.接()
    except Exception:
        import 连接
        g = 连接.Game(verbose=False)
        g.port = 62000
        g.connect()

    os.makedirs(目录, exist_ok=True)
    轨迹 = os.path.join(目录, "轨迹.jsonl")
    # 每次录都开新档，别和上次混
    旧 = os.path.join(目录, "轨迹.jsonl")
    if os.path.exists(旧):
        os.replace(旧, os.path.join(目录, "轨迹_%s.jsonl" % time.strftime("%H%M%S")))

    print("=" * 52)
    print("  开始记录：%.0f 秒，每 %.2f 秒采样一次（读内存 2ms，只在变化时截图）" % (秒数, 间隔))
    print("  现在去玩，正常操作就行。我这边只读不点。")
    print("=" * 52, flush=True)

    上次字 = None
    上次可点 = None
    帧 = 0
    截止 = time.time() + 秒数
    try:
        while time.time() < 截止:
            字 = 认屏.字面(g)
            可点 = None
            if 上次字 is not None and 字 != 上次字:
                可点 = [(h["名"], h["cx"], h["cy"]) for h in 任务.区域可点(g, (0, 0, 640, 1133))]
                帧 += 1
                前, 后 = set(上次字), set(字)
                增全 = sorted(后 - 前)
                减全 = sorted(前 - 后)
                # 增/减全是数字或倒计时 → 当成没变，跳过（只更新基准）
                if 增全 and 减全 and all(_是数字(x) for x in 增全 + 减全):
                    上次字 = 字
                    time.sleep(间隔)
                    continue
                增, 减 = 增全[:14], 减全[:14]
                图 = "帧_%03d.jpg" % 帧
                try:
                    import 坐标 as _坐标
                    _s = _坐标.快照()
                    _裁 = (_s["ox"], _s["oy"], _s["sx"] * _s["SW"], _s["sy"] * _s["SH"])
                    _数据 = g.截图(fmt="jpeg", quality=78, clip=_裁)
                    if not _数据:
                        raise RuntimeError("截图返回空")
                    with open(os.path.join(目录, 图), "wb") as _f:
                        _f.write(_数据)          # 拿到数据才建文件，避免留 0 字节
                except Exception as _e:
                    图 = ""
                    print("    ⚠ 截图失败：%s" % _e, flush=True)
                with open(轨迹, "a", encoding="utf-8") as f:
                    f.write(json.dumps({
                        "帧": 帧, "时刻": time.strftime("%H:%M:%S"),
                        "图": 图, "页面": 认屏.认集(字),
                        "+": 增, "-": 减,
                        "可点": (可点 or [])[:30],
                    }, ensure_ascii=False) + "\n")
                print("  %s  第%02d帧  %s  +%d/-%d  %s"
                      % (time.strftime("%H:%M:%S"), 帧, 认屏.认集(字),
                         len(增), len(减), ("新增:" + "、".join(增[:4])) if 增 else ""),
                      flush=True)
            上次字 = 字
            time.sleep(间隔)
    except KeyboardInterrupt:
        pass

    print("\n录完：%d 帧，存到 %s" % (帧, 目录), flush=True)
    print("让 AI 读 轨迹.jsonl + 帧图，就能反推整段操作。", flush=True)


if __name__ == "__main__":
    主()
