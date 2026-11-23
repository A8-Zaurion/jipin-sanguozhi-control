# -*- coding: utf-8 -*-
"""开局.py —— 从「登录页」进到「世界地图」。

2026-11-12 15:5x 实测记录（重要，别重复踩）：
    登录页上「进入游戏」这颗按钮，**四种点击全部无效**：
      ① 调.鼠标点(319,757)        —— 事件发出，页面无变化
      ② 精准点.点舞台(319,757)     —— 同上（走触摸事件）
      ③ 精准点.长按(319,757,0.8s)  —— 同上
      ④ 引擎派发 onClick / event   —— JS 返回 None，页面无变化
    连续试了 10+ 次、等了 24 秒也没进。
    ⇒ 判断：登录页这一段**大概率只能人做**（在微信里点「进入游戏」），
      和交接文档里那条「不通 → 两件事只能人做」是一回事。
    本脚本仍然先自动试一轮（万一某天能点动就省事），失败就明确报告，
    绝不在这里死循环。

用法：
    python 代码/开局.py
返回：
    成功进到非登录页 → 打印「已进入：XXX」
    失败 → 打印「需要人工点一次进入游戏」
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(HERE)


def 打(*a):
    print(*a, flush=True)


import 通道
if not 通道.服务活着():
    通道.起常驻服务(等就绪=60, 说=lambda s: None)

import 服
import 坐标
import 认屏
import 调
import 稳点
import 看页

g = 服.接()
if not 坐标.就绪():
    坐标.标定(g, 静默=True)


def 字面():
    return list(dict.fromkeys([w.strip() for w in 认屏.字面(g) if w.strip()]))


def 屏内节点(*关键词):
    d = json.loads(g.eval(看页.JS))
    out = []
    for o in d["节点"]:
        if not o["vis"] or o["x"] is None:
            continue
        if not (0 <= o["x"] <= 640 and 0 <= o["y"] <= 1096):
            continue
        t = o["text"] or ""
        if any(k in t for k in 关键词):
            out.append((t, o["x"] + o["w"] // 2, o["y"] + o["h"] // 2, o["w"], o["h"]))
    return sorted(out, key=lambda z: -z[4] * z[3])


def 关公告():
    """公告面板底部那颗「朕已阅」。"""
    for y in (985, 975, 995):
        调.鼠标点(g, 309, y, 后等=1.5)
        time.sleep(0.4)
        if "朕已阅" not in "".join(字面()):
            打("  · 公告已关")
            return True
    return False


def 勾同意():
    """勾选「我已阅读并同意」。复选框在文字左侧约 45px。"""
    for x in (320, 273, 262, 252):
        调.鼠标点(g, x, 843, 后等=1.0)
        time.sleep(0.3)
    return True


def 点进入():
    """四种方式轮一遍。"""
    方式 = []
    方式.append(("鼠标", lambda: 调.鼠标点(g, 319, 757, 后等=2.0)))
    方式.append(("鼠标上移", lambda: 调.鼠标点(g, 319, 740, 后等=2.0)))
    try:
        import 精准点
        方式.append(("触摸", lambda: 精准点.点舞台(g, 319, 757, 后等=2.0)))
        方式.append(("长按", lambda: 精准点.长按(g, 319, 757, 秒=0.8)))
    except Exception:
        pass
    for 名, fn in 方式:
        try:
            fn()
        except Exception:
            continue
        # 给游戏 8 秒加载
        for _ in range(4):
            time.sleep(2)
            c = 认屏.认(g)
            if c != "登录页":
                打("  ✅ 通过「%s」进入：%s" % (名, c))
                return True
        打("  ✗ %s 无效" % 名)
    return False


def 主():
    当前 = 认屏.认(g)
    打("[开局] 当前页面：%s" % 当前)
    if 当前 != "登录页":
        打("  已经在游戏里，无需登录")
        return True

    if "朕已阅" in "".join(字面()):
        关公告()
    勾同意()
    if 点进入():
        打("[图] %s" % (稳点.存图(g, "开局成功"),))
        return True

    打("")
    打("⚠️ 到了必须人工的一步：登录页的「进入游戏」点不动。")
    打("   请在微信小程序里手动点一下「进入游戏」，然后重新跑 主循环.py。")
    打("[图] %s" % (稳点.存图(g, "开局卡住"),))
    return False


if __name__ == "__main__":
    主()
