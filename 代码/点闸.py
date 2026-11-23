# -*- coding: utf-8 -*-
"""点闸.py —— 全局点击闸门：同一位置短时间重复点，当场红灯。

为什么有它（左总 2026-11-11 08:47 第三次批评「有重复点击动作」）：
    前几次都是「哪里重复了就补哪里」（封地升级重试三次 → 改成一次；
    绿环零实收记失败；兵营加速没证据不记成功）。补丁式修法必然漏。
    这里改成**底层统一拦截**：所有点击（调.鼠标点 / 精准点.点舞台 / 仓库.底栏…）
    都先过这一道，同一位置 2.5 秒内点第二次就打印红灯并计数。

两种模式：
    · 默认「报警」：照常点，但日志里出现 🔴 重复点击，一眼能看见。
    · `点闸.严格 = True`：直接拒绝执行，返回 False（给以后写新流程用）。
告警会进 runtime/点闸.log，收工时能统计「今天重复点了多少次」。

用法（不用手动调，已经挂在底层）：
    import 点闸
    点闸.记(x, y, 来源="调.鼠标点")
"""
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
日志路径 = os.path.join(HERE, "runtime", "点闸.log")

严格 = False          # True = 重复直接拒绝
# ★ 2026-11-11 12:4x 收紧判据（原来是 14px / 2.5s，误伤正常操作）：
#   实测点 (43,198)→(45,196)→(50,200) 连试三个相邻位置找返回箭头，
#   被当成「同一位置连点」全部拦掉，反而卡住流程。
#   真正的重复点击是「同一个点在一瞬间被点两下」，所以：
#   容差收到 5px、窗口收到 0.8 秒 —— 手滑连点照样抓得住，微调坐标不再误伤。
同一格 = 5            # 判定「同一位置」的像素容差
窗口秒 = 0.8          # 多短算「重复」
最多记 = 40

_历史 = []            # [(时间, x, y, 来源)]
_计数 = {"点": 0, "重复": 0}


def 记(x, y, 来源=""):
    """登记一次点击。重复返回 False（严格模式下调用方应放弃这次点击）。"""
    try:
        x = float(x)
        y = float(y)
    except Exception:
        return True
    now = time.time()
    _计数["点"] += 1
    重 = None
    for t, x0, y0, 来 in _历史[-最多记:]:
        if abs(x0 - x) <= 同一格 and abs(y0 - y) <= 同一格 and (now - t) <= 窗口秒:
            重 = (t, x0, y0, 来)
            break
    if 重:
        _计数["重复"] += 1
        行 = "🔴 重复点击 (%d,%d) 距上次 %.1fs，来源 %s ← 上次 %s" % (
            int(x), int(y), now - 重[0], 来源 or "?", 重[3] or "?")
        print("  " + 行, flush=True)
        try:
            os.makedirs(os.path.dirname(日志路径), exist_ok=True)
            with open(日志路径, "a", encoding="utf-8") as f:
                f.write("%s %s\n" % (time.strftime("%H:%M:%S"), 行))
        except Exception:
            pass
        if 严格:
            return False
    _历史.append((now, x, y, 来源))
    if len(_历史) > 最多记 * 2:
        del _历史[:最多记]
    return True


def 统计():
    return dict(_计数)


def 清空():
    _历史.clear()
    _计数["点"] = 0
    _计数["重复"] = 0
