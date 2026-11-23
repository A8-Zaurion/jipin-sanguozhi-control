# -*- coding: utf-8 -*-
"""主循环.py —— AI 自己玩。无人介入，自己决定、自己执行、自己验收。

    python 代码/主循环.py            # 跑到没事可做（最多 30 分钟）
    python 代码/主循环.py 60         # 最多跑 60 分钟
    python 代码/主循环.py 30 政务_支援  # 只用指定任务跑（调试）

循环体：
    感知（认屏） → 决策（决策.挑） → 执行（执行器.执行） → 验收 → 记录 → 下一轮

失败处理（今天血的教训）：
    · 同一任务连续失败 2 次 → 本轮排除，换下一条
    · 连续 3 个任务都失败 → 停手，报告「我卡住了」而不是继续瞎点
    · 认不出页面 → 立刻停，不猜坐标

日志：代码/日志/自主_YYYYMMDD_HHMM.log（逐行追加，便于事后复盘）
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(HERE)

t0 = time.time()
日志目录 = os.path.join(HERE, "日志")
os.makedirs(日志目录, exist_ok=True)
日志路径 = os.path.join(日志目录, "自主_%s.log" % time.strftime("%Y%m%d_%H%M"))

_行 = []


def 记(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    _行.append("[%s] %s" % (time.strftime("%H:%M:%S"), s))
    try:
        with open(日志路径, "a", encoding="utf-8") as f:
            f.write("[%s] %s\n" % (time.strftime("%H:%M:%S"), s))
    except Exception:
        pass


import 通道
import 服
import 认屏
import 坐标
import 决策
import 执行器

上限分钟 = float(sys.argv[1]) if len(sys.argv) > 1 else 30
限定 = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else None

记("=" * 58)
记("AI 自主模式启动 | 上限 %g 分钟" % 上限分钟)
记("=" * 58)

if not 通道.服务活着():
    通道.起常驻服务(等就绪=60, 说=lambda s: None)
g = 服.接()
if not 坐标.就绪():
    坐标.标定(g, 静默=True)

记("连接就绪 %.1fs | 当前 %s" % (time.time() - t0, 认屏.认(g)))

# ── 开局闸：登录页必须先过去，过不去就立刻停（不死循环点） ──
if 认屏.认(g) == "登录页":
    记("检测到登录页，尝试自动进入…")
    try:
        import 开局
        if not 开局.主():
            记("")
            记("⛔ 停在登录页：四种点击方式（鼠标/触摸/长按/引擎派发）都点不动「进入游戏」。")
            记("   这一步只能人工——请在微信小程序里点一下「进入游戏」。")
            记("   点完之后重新跑本脚本即可，后面的活我自己干。")
            sys.exit(2)
        记("已进入：%s" % 认屏.认(g))
    except SystemExit:
        raise
    except Exception as e:
        记("开局异常：%s" % e)
        sys.exit(2)

记("已实现执行器：%s" % "、".join(执行器.已实现()))
记("")

排除 = set()
失败计数 = {}
重复计数 = {}
完成 = []
连续失败 = 0

while True:
    # 时间闸
    if (time.time() - t0) / 60.0 > 上限分钟:
        记("⏰ 到时间上限，收工")
        break

    状态 = 认屏.认(g)
    记("── 当前页面：%s" % 状态)
    if 状态 in ("未知", None, ""):
        记("⛔ 认不出页面，按铁律停手（不猜坐标）")
        break

    任务 = 决策.挑(排除=排除, 只看=限定)
    if not 任务:
        记("✅ 没有可做的任务了（排除 %d 个），收工" % len(排除))
        break

    玩法id = 任务.get("id")
    记("🎯 决策：%s（收益 %s%s / %ss，ROI %.2f）"
       % (玩法id, 任务.get("收益"), 任务.get("收益单位"), 任务.get("耗时秒"), 决策.roi(任务)))

    ok, 说明 = 执行器.执行(g, 玩法id)
    用时 = time.time() - t0

    if ok:
        记("   ✅ %s | 累计 %.0fs" % (说明, 用时))
        # ★★ 2026-11-12 16:09 真机抓到的死循环 bug（4 分钟空转了 80 多次）：
        #   「没有捐献类任务（跳过）」被当成成功 → 不进排除 → 下一轮又选它 → 无限循环。
        #   「跳过/没有/已满」这类其实是「当前不可用」，必须本轮排除掉，否则永远出不来。
        if any(k in 说明 for k in ("跳过", "没有", "已满", "不用做")):
            记("   → 当前不可用，本轮排除（不算完成）")
            排除.add(玩法id)
        else:
            完成.append(玩法id)
        失败计数[玩法id] = 0
        连续失败 = 0
        # ★★ 2026-11-12 16:12 第二个真机 bug：领奖_章节 连跑 26 次。
        #   执行器每次都报「领了 2 处」，但「领取」按钮其实没消失（验收判据写错了），
        #   于是永远选它、永远"成功"。
        #   通用防护：同一任务本轮做够 3 次就排除，不管执行器怎么说 ——
        #   任何玩法一天都不需要连做 3 次以上，超过就是判据出了问题。
        重复计数[玩法id] = 重复计数.get(玩法id, 0) + 1
        if 重复计数[玩法id] >= 3 and 玩法id not in 排除:
            记("   ⚠️ %s 本轮已做 %d 次，疑似验收判据失效 → 排除"
              % (玩法id, 重复计数[玩法id]))
            排除.add(玩法id)
    else:
        记("   ❌ %s" % 说明)
        失败计数[玩法id] = 失败计数.get(玩法id, 0) + 1
        连续失败 += 1
        if 失败计数[玩法id] >= 2:
            记("   → %s 连续失败 2 次，本轮排除" % 玩法id)
            排除.add(玩法id)
        if 连续失败 >= 3:
            记("⛔ 连续 3 个任务失败，停手（继续点只会浪费）")
            break

# ── 收尾报告 ──
记("")
记("=" * 58)
记("自主运行结束 | 总用时 %.0fs" % (time.time() - t0))
记("完成 %d 次：%s" % (len(完成), "、".join(完成) if 完成 else "无"))
if 排除:
    记("排除：%s" % "、".join(sorted(排除)))
try:
    import 稳点
    记("截图：%s" % 稳点.存图(g, "自主收尾"))
except Exception:
    pass
记("日志：%s" % 日志路径)
记("=" * 58)
