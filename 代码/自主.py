# -*- coding: utf-8 -*-
"""
自主.py —— 独立循环运行，不依赖对话

为什么必须有它（左总 2026-10-28 12:32 问出来的）：
    在此之前，所有点击都是"我在对话里调一次工具跑一小段"。
    对话一停，常驻服务被回收，一切归零 —— 那不叫自动化，那叫"我手动点"。

它做的事（一个死循环）：
    认屏 → 查页面表 → 执行该页面的动作 → 记录 → 再来
    只在"遇到表里没写过的页面"或"危险页"时停下，写日志等人看。

页面表在 代码/页面表.json，可以随时加，加完不用改代码：
    {
      "页面名": {
        "做": ["领取", "一键领取"],      # 在这页优先点这些（按顺序试）
        "去": ["任务", "前往"],          # "做"全失败时，用这些换页
        "禁": ["放弃", "卖"]             # 这页绝对不能点的字
      }
    }

安全：
    · 每一击都走 点字.点（自带危险页/白底支付层/大框 三道护栏）
    · 页面表里没登记的页面 → 立刻停，不乱点
    · 连续 N 轮没有任何有效动作 → 停
    · 危险等级"强" → 立即停

用法
    python 自主.py 300        # 跑 300 秒（不写就默认 600 秒）
    双击 自主.bat 也可以（窗口留着看日志）
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
表文件 = os.path.join(HERE, "页面表.json")


# 遇到表里没有的页面（各种奖励/提示弹窗），先尝试用这些词退出去。
# 以前是一遇到未知页就停死 —— 表现就是"点开一个东西就不动了"。
通用退出 = ("确定", "关闭", "返回", "知道了", "朕已阅", "臣遵旨", "取消", "领取")


def 读表():
    if not os.path.exists(表文件):
        return {}
    try:
        with open(表文件, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def 主():
    import 服
    import 认屏
    import 点字

    秒数 = float(sys.argv[1]) if len(sys.argv) > 1 else 600.0
    try:
        g = 服.接()
    except Exception:
        print("[自主] 常驻服务没在跑，自动拉起（约 20 秒）...", flush=True)
        import socket
        import subprocess

        def 端口通(p):
            s2 = socket.socket()
            s2.settimeout(0.4)
            try:
                s2.connect(("127.0.0.1", p))
                return True
            except Exception:
                return False
            finally:
                s2.close()

        if not 端口通(62000):
            print("[自主] 调试通道也没起 —— 请先双击 启动.bat（要注入微信）")
            return 3
        subprocess.Popen(["cmd", "/c", "python", "挂.py"], cwd=HERE,
                         creationflags=0x00000010)
        for _ in range(20):
            time.sleep(1.2)
            try:
                g = 服.接()
                break
            except Exception:
                g = None
        if g is None:
            print("[自主] 常驻服务起不来，先双击 启动.bat 看报错")
            return 3

    表 = 读表()
    print("=" * 54)
    print("  自主运行：%.0f 秒 ｜ 页面表 %d 条" % (秒数, len(表)))
    for k, v in 表.items():
        print("    %-8s 做=%s 去=%s" % (k, v.get("做", []), v.get("去", [])))
    print("=" * 54, flush=True)

    截止 = time.time() + 秒数
    有效 = 0
    空转 = 0
    连点 = {}          # (页面, 字) → 连续成功次数，防"点了 4 次任务"这种冗余
    无进展 = 0         # 连续做了动作但页面没变
    上页 = None
    轨迹 = []          # 页面跳转序列（只在页面变化时记一笔），用来抓"横跳"
    while time.time() < 截止:
        页 = 认屏.认(g)

        # ---- 环检测（拒绝乱点，左总 2026-10-28 16:28）----
        # 实测的病：政务页「去=前往」→ 世界地图「去=任务」→ 政务页 ……
        # 每步都"成功"，但人一直在两页之间来回，什么都没干成。
        # 这跟死循环不同：指纹每次都变、页面每次都"有进展"，老代码拦不住。
        # 所以直接看跳转序列里有没有 A→B→A→B 这种回头路。
        if not 轨迹 or 轨迹[-1] != 页:
            轨迹.append(页)
            if len(轨迹) >= 4:
                a, b, c, d = 轨迹[-4:]
                if a == c and b == d and a != b:
                    print("[停] 在「%s」和「%s」之间来回横跳（A→B→A→B），不再走了"
                          % (a, b), flush=True)
                    break

        等级, 命中 = 点字.危险等级(g)
        if 等级 == "强":
            print("[停] 危险页（%s），立即停止" % "、".join(命中[:3]), flush=True)
            break

        条目 = 表.get(页)
        if not 条目:
            # 铁律：不在登记过的页面上，一个动作都不发。
            # 以前这里会"尝试点确定/领取退出"，那正好是"不在指定页面乱点"——
            # 今天把游戏点进支付页就是这么来的。现在直接停。
            print("[停] 页面「%s」没有登记，不点任何东西" % 页, flush=True)
            break

        做了 = False
        for 字 in 条目.get("做", []):
            if 字 in 条目.get("禁", []):
                continue
            键 = (页, 字)
            if 连点.get(键, 0) >= 2:      # 这一页这个字刚点过两次都"成功"了，别再点
                continue
            ok, d = 点字.点(g, 字, 超时=1.2, 页面=页)
            if ok:
                print("  %s [%s] ✓ %s  %s" % (time.strftime("%H:%M:%S"), 页, 字,
                                               d.get("校验", "")), flush=True)
                连点[键] = 连点.get(键, 0) + 1
                做了 = True
                有效 += 1
                time.sleep(0.45)       # 等页面稳定再认屏，否则会看到旧页面又点一次
                break

        if not 做了:
            for 字 in 条目.get("去", []):
                if 字 in 条目.get("禁", []):
                    continue
                # 「#返回」= 退出键是左上角那个图形箭头（没有文字），
                # 交给 面板.关 用 JS 现场找，别硬编码坐标。左总 2026-10-28 17:00 教的。
                if 字 == "#返回":
                    try:
                        import 面板
                        okr, 说 = 面板.关(g, 打印=False)
                    except Exception as e:
                        okr, 说 = False, str(e)
                    if okr:
                        print("  %s [%s] ← 返回（%s）"
                              % (time.strftime("%H:%M:%S"), 页, 说), flush=True)
                        做了 = True
                        有效 += 1
                        time.sleep(0.5)
                        break
                    continue
                键2 = (页, "去", 字)
                if 连点.get(键2, 0) >= 1:      # 换页动作同页只许走一次（以前是 2，实测会绕圈）
                    continue
                ok, d = 点字.点(g, 字, 超时=1.5, 页面=页)
                if ok:
                    print("  %s [%s] → %s" % (time.strftime("%H:%M:%S"), 页, 字), flush=True)
                    连点[键2] = 连点.get(键2, 0) + 1
                    做了 = True
                    time.sleep(0.6)
                    break

        if not 做了:
            空转 += 1
            print("  %s [%s] 没什么可做的（第%d次空转）" % (time.strftime("%H:%M:%S"), 页, 空转),
                  flush=True)
            if 空转 >= 3:
                print("[停] 连续 3 轮没有有效动作", flush=True)
                break
            time.sleep(2.0)
        else:
            空转 = 0
            今页 = 认屏.认(g)
            if 今页 == 上页:
                无进展 += 1
                if 无进展 >= 3:
                    print("[停] 连做了 3 次动作页面都没变化（卡在「%s」），停手" % 今页, flush=True)
                    break
            else:
                无进展 = 0
            上页 = 今页

    print("\n[完] 跑了 %.0f 秒，有效动作 %d 次" % (秒数, 有效), flush=True)
    return 0


if __name__ == "__main__":
    主()
