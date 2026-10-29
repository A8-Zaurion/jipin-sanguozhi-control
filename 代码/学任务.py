# -*- coding: utf-8 -*-
"""学任务：把任务面板 6 个页签的内容全读下来（只读，不点前往/放弃）。

左总 2026-10-28：任务面板本身就是游戏在告诉你"该干什么"，
读它比问人快。这个文件只负责"读"，不做任何动作。

用法：
    python 学任务.py
"""
import json
import time

import 认屏
import 点字
import 服

页签 = ["政务", "日常任务", "英雄培养", "封地建设", "沙场点兵", "加官进爵"]

# 页签下面这些是"我们不想记"的杂项（资源数字、聊天、底栏）
杂项前缀 = ("刷新", "今日剩余", "自动刷新", "2457", "249万", "139万", "113万", "85万",
         "1241", "产业", "魏", "大夫", "系统", "中", "你叫什么名字")


def 取面板文字(g):
    """当前界面上属于任务面板的文字（去掉底栏和资源栏）。"""
    字 = 认屏.字面(g)
    出 = []
    for w in 字:
        w = w.strip()
        if not w or w in 出:
            continue
        if any(p in w for p in 杂项前缀):
            continue
        if w in ("任务", "英雄", "征战", "仓库", "商店", "国家", "世界", "更多", "客服"):
            continue
        出.append(w)
    return 出


def 读(g, 打印=True):
    结果 = {}
    for 名 in 页签:
        ok, d = 点字.点(g, 名, 超时=1.2)
        time.sleep(0.7)
        页 = 认屏.认(g)
        字 = 取面板文字(g)
        结果[名] = {"点成功": ok, "页面": 页, "字": 字}
        if 打印:
            print("\n【%s】点=%s 页面=%s 共%d条" % (名, ok, 页, len(字)))
            for w in 字[:22]:
                print("   " + w[:52])
    return 结果


def 主():
    g = 服.接()
    页 = 认屏.认(g)
    print("起始页面：%s" % 页)
    if 页 != "任务面板":
        ok, d = 点字.点(g, "任务", 超时=1.5)
        time.sleep(0.9)
        print("打开任务面板 ok=%s → %s" % (ok, 认屏.认(g)))
        if 认屏.认(g) != "任务面板":
            print("打不开任务面板，停")
            return 1
    结果 = 读(g)
    # 顺手存一份，方便以后对着看
    try:
        with open("记忆/任务清单.json", "w", encoding="utf-8") as f:
            json.dump(结果, f, ensure_ascii=False, indent=2)
        print("\n已存到 记忆/任务清单.json")
    except Exception as e:
        print("存盘失败：%s" % e)
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
