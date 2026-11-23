# -*- coding: utf-8 -*-
"""建设.py —— 「升级 + 加速完工」的固定招式（左总 2026-10-31：加速随便用，不碰元宝就行）

用法：
    python 建设.py 铸币厂 8        # 把最低等级的那栋铸币厂推到 8 级（升级→加速→完工，循环）
    python 建设.py 官邸 9          # 官邸推到 9 级（8→9 前置：任意 2 个铸币厂 ≥8 级）
    python 建设.py 列表            # 只看现在能升什么

为什么单独一个文件：
    加速这条路今天绕了很远，最终实测只有两步是对的，写死在这里，下次直接用：
      1) 建筑居中后，操作条上那颗 66×66 无文字按钮（skin=icon_paopao01.png）
         中心 **(320,620)** —— 建筑**在建造中**时它是「加速」，否则是「升级」。
      2) 加速面板有两种形态，认错就点空：
         形态A 底部一颗绿色「免费加速」(318,721)  —— 一次 −30 分钟，免费
         形态B 底部左「元宝N」(约 140,710，**禁碰**) + 右「使用」(496,746)
               —— 一次 −30 分钟，消耗 1 个白银沙漏（今日实测剩 39 个，够用）
    硬判据：面板里的剩余时间数字（如 19分28秒）明显下降，或队列里不再有它。

纪律：
    · 同一栋连续两次"时间没变"→ 立刻停，不重复点。
    · 绝不点带元宝数字的那颗（八 元宝 立即完成）。
"""
import sys
import time

import 连接
import 探
import 建筑
import 调
import 认屏


def 连():
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    return g


def 列表(g=None):
    """列出可升级建筑（按名字分组，显示等级）"""
    own = g is None
    if own:
        g = 连()
    try:
        探.清场(g)
        if not (建筑.列(g) or {}).get("ok"):
            调.鼠标点(g, 44, 1068, 后等=1.6)
            time.sleep(0.9)
        d = 建筑.列(g) or {}
        按名 = {}
        for o in (d.get("建筑") or []):
            名 = o.get("名") or "?"
            按名.setdefault(名, []).append(o.get("级"))
        out = []
        for 名, 级列 in 按名.items():
            out.append((名, sorted(级列)))
        print("建筑（共 %d 类）：" % len(out))
        for 名, 级列 in sorted(out):
            print("   %-5s %s" % (名, " / ".join(级列)))
        return out
    finally:
        if own:
            g.close()


def 升级一次(g, 名):
    """把「名」里最低等级且可升级的那栋升一级（只排队，不加速）。返回 (ok, 说明)"""
    d = 建筑.列(g) or {}
    候 = [o for o in (d.get("建筑") or []) if o.get("名") == 名 and o.get("可升级")]

    def 级数(o):
        try:
            return int(str(o.get("级") or "0").replace("级", "") or 0)
        except Exception:
            return 0

    候.sort(key=级数)
    if not 候:
        return (False, "没有可升级的「%s」" % 名)
    o = 候[0]
    ok, r = 建筑.升级建筑(g, 序号=o["i"], 打印=False)
    return (ok, "%s %s → %s" % (名, o.get("级"), "已排队" if ok else r))


def 加速一次(g, 名):
    """对正在建造的「名」点一次加速（免费优先，其次沙漏）。返回 (ok, 说明)"""
    探.清场(g)
    d = 建筑.列(g) or {}
    候 = [o for o in (d.get("建筑") or []) if o.get("名") == 名]
    if not 候:
        return (False, "找不到「%s」" % 名)
    for o in 候:
        建筑.开(g, 序号=o["i"])
        time.sleep(1.9)
        调.鼠标点(g, 320, 620, 后等=1.5)
        time.sleep(0.7)
        if not 建筑.加速面板(g):
            探.清场(g)
            continue
        前 = [w for w in dict.fromkeys(认屏.字面(g)) if "分" in w and "秒" in w][:1]
        用, _细 = 建筑.加速一次(g, 打印=False)
        time.sleep(0.9)
        后 = [w for w in dict.fromkeys(认屏.字面(g)) if "分" in w and "秒" in w][:1]
        还在 = 建筑.建筑队列里有(g, 名)
        return (用 is not None, "加速(%s)：%s → %s，队列里还有=%s" % (用, 前, 后, 还在))
    return (False, "「%s」没有可加速的入口（可能没在建造中）" % 名)


def 推到(g, 名, 目标级, 最多轮=12, 打印=True, 需达标=None):
    """升级 + 加速，循环把某建筑推到目标等级。返回 (ok, 记录)

    ★ 需达标：要求"几栋达到目标级"。官邸 8→9 的条件是「任意 **2 个** 铸币厂达到 8 级」，
      所以不能只看最高那栋（今天先在这里判断松了，误报了一次成功）。
      不传则默认 = 同名建筑总数。
    """
    记 = []

    def 数(x):
        try:
            return int(str(x or "0").replace("级", "") or 0)
        except Exception:
            return 0

    for i in range(最多轮):
        d = 建筑.列(g) or {}
        级列 = [o.get("级") for o in (d.get("建筑") or []) if o.get("名") == 名]
        需 = 需达标 if 需达标 is not None else max(1, len(级列))
        达标 = sum(1 for x in 级列 if 数(x) >= 目标级)
        if 达标 >= 需:
            if 打印:
                print("   ✔ %s 达标 %d/%d：%s" % (名, 达标, 需, 级列))
            return (True, 记)

        # ★ 2026-11-01 修（实测踩过）：排队成功后等级不会立刻变，
        #   老逻辑会以为"没成"再点一次 → 同一栋建筑被排 2~3 条重复队列（书院实测 3 条）。
        #   规矩：队列里已经有它，就不再点升级，只去加速。
        在升 = []
        try:
            在升 = (建筑.队列(g) or [[]])[0]
        except Exception:
            pass
        if 名 in 在升:
            if 打印:
                print("   [跳过] %s 已在建造队列，不再重复排" % 名)
        else:
            ok, 说 = 升级一次(g, 名)
            if 打印:
                print("   [升级] %s（达标 %d/%d）" % (说, 达标, 需))
            if not ok:
                记.append(说)
                break
            time.sleep(0.8)
            # ★ 2026-11-01 实测：刚排完队立刻读队列会读不到它（面板还没刷新），
            #   于是 加速完成 第一句就返回"队列里没有它" → 白等一轮。
            #   硬证据优先：等「正在升级X」真的出现，再去做加速。
            for _ in range(25):          # 最多等 10s，等「正在升级X」真的出现
                try:
                    if 建筑.建筑队列里有(g, 名):
                        break
                except Exception:
                    pass
                time.sleep(0.4)
            else:
                if 打印:
                    print("   [停] 排完队 10s 内队列里没出现「%s」，不做加速（不硬试）" % 名)
                break

        # ★ 2026-11-01 修：老逻辑调的是 加速一次(g, 名)，但 加速一次 只在
        #   "加速面板已经打开"时才有效（它第一步就是读当前面板），所以永远返回"没有可加速的入口"。
        #   正解 = 调 加速完成(g, 名字=名)，它自己会 清场 → 开建筑 → 点加速 → 处理面板。
        加速成功 = False
        try:
            aok, a记 = 建筑.加速完成(g, 名字=名, 最多=6, 打印=打印)
            加速成功 = bool(aok)
            记.append({"加速": aok, "明细": a记})
        except Exception as _e:
            记.append({"加速异常": str(_e)})
        if not 加速成功:
            if 打印:
                print("   [停] 加速没成，本轮结束（不重复排队）")
            break
        time.sleep(0.5)
    # 收尾报告
    d = 建筑.列(g) or {}
    级列 = [o.get("级") for o in (d.get("建筑") or []) if o.get("名") == 名]
    需 = 需达标 if 需达标 is not None else max(1, len(级列))
    达标 = sum(1 for x in 级列 if 数(x) >= 目标级)
    ok = 达标 >= 需
    if 打印:
        print("   → %s 现状：%s（达标 %d/%d，目标 %d 级）" % (名, 级列, 达标, 需, 目标级))
    return (ok, 记)


def 主():
    a = sys.argv[1:]
    g = 连()
    try:
        if not a or a[0] in ("列表", "ls"):
            列表(g)
            return 0
        名 = a[0]
        目标 = int(a[1]) if len(a) > 1 else 7
        探.清场(g)
        if not (建筑.列(g) or {}).get("ok"):
            调.鼠标点(g, 44, 1068, 后等=1.6)
            time.sleep(0.9)
        print("队列前：%s" % (建筑.队列(g),))
        ok, 记 = 推到(g, 名, 目标, 打印=True)
        print("结果：%s，队列后：%s" % ("成功" if ok else "未达成", 建筑.队列(g)))
        return 0 if ok else 1
    finally:
        g.close()


if __name__ == "__main__":
    raise SystemExit(主())


def 连推(g, 清单, 打印=True, 领奖=True):
    """一条龙：按清单连续推多栋建筑（每栋 升级→加速→完工），完事顺手领封地建设奖励。

    左总 2026-11-02 13:1x：「这里点击挺连续的，效果也挺高，可以把相关代码连在一起，做得更丝滑」。
    → 一次连接里连跑，不要每栋都回聊天、不要中间重新扫页面。
    清单 = [("驿馆", 4), ("弓兵营", 7), ...]；队列满了会自动停（不硬塞）。

    返回 (成功数, 明细)
    """
    import time
    记 = []
    成 = 0
    for 项 in 清单 or []:
        名, 级 = 项[0], int(项[1])
        if 打印:
            print("== %s → %d 级 ==" % (名, 级))
        try:
            队, 上限, 满 = 建筑.队列(g)
        except Exception:
            队, 上限, 满 = ([], 2, False)
        if 满 and 名 not in 队:
            if 打印:
                print("   队列已满（%s），跳过" % (队,))
            记.append({"建筑": 名, "跳过": "队列满"})
            continue
        # ★ 2026-11-02 13:2x：连推中途会掉出封地（开建筑/关面板把地图顶掉了），
        #   下一栋就直接报"当前页面不是封地地图"。每栋开工前先回封地，只花 0.3s。
        try:
            import 探 as _探
            _探.回封地(g)
        except Exception:
            pass
        # 先确认这栋到底能不能升，不能就记原因跳过（资源/前置/满级）
        try:
            可升 = None
            for o in ((建筑.列(g) or {}).get("建筑") or []):
                if o.get("名") == 名:
                    可升 = o.get("可升级")
                    if 可升:
                        break
            if 可升 is False:
                if 打印:
                    print("   %s 当前不可升级（资源不足/前置未满足/已满级），跳过" % 名)
                记.append({"建筑": 名, "跳过": "不可升级"})
                continue
        except Exception:
            pass
        try:
            ok, 细 = 推到(g, 名, 级, 最多轮=6, 打印=打印)
        except Exception as e:
            ok, 细 = False, str(e)
        记.append({"建筑": 名, "目标": 级, "ok": ok})
        if ok:
            成 += 1
        else:
            if 打印:
                print("   %s 未达成，继续下一栋" % 名)

    if 领奖:
        # 封地建设页的奖励，趁着还在封地一次领掉（固定槽位，不扫表）
        try:
            import 调
            import 面板
            面板.强关(g)
            time.sleep(1.0)
            调.点(g, "任务", 后等=2.0)
            time.sleep(1.2)
            调.点字(g, "封地建设", 后等=1.2)
            time.sleep(1.0)
            import 自动
            自动.连领(g, 次=4, 打印=打印)
            面板.强关(g)
        except Exception as e:
            if 打印:
                print("   领奖跳过：%s" % e)
    if 打印:
        print("== 连推完成：%d/%d ==" % (成, len(清单 or [])))
    return (成, 记)
