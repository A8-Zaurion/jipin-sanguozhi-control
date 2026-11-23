# -*- coding: utf-8 -*-
"""工头.py —— 最小闭环小工头（L5 调度器雏形）

左总 2026-11-03 定：**先做最简单最基础的一条，跑稳了再扩大。**
（`每日.py` 是老的整套流程，先不动；这个是新写的、只管建筑这一条链。）

当前只做一件事：
    回封地 → 队列有空位就选一栋能升的 → 升级 → 加速完工 → 循环
    → 结束顺手领「封地建设」奖励 → 打一张结果表

用法：
    python 工头.py            # 跑一轮建筑 + 领奖
    python 工头.py 看          # 只看门牌和可升级清单（只读，一个都不点）

纪律（写在这，忘了就回来看）：
    · 不在封地就先去封地（走 页.到），绝不在别的页面上点建筑
    · 队列满就停，不硬塞（重复排队 = 白烧资源）
    · 每栋都要「升级成功 + 加速成功」两个硬证据，没有就记失败原因
    · 珍宝阁/官邸不进自动队列：珍宝阁升级要元宝（禁词），官邸被爵位上限锁着
"""
import sys
import time

跳过名单 = ("珍宝阁", "官邸")


def _连():
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    return g


def 可升级(g):
    """[{名,级,序号}]，按等级从低到高（先升便宜的）"""
    import 建筑
    d = 建筑.列(g) or {}
    out = []
    for o in (d.get("建筑") or []):
        名 = o.get("名") or ""
        if 名 in 跳过名单 or not o.get("可升级"):
            continue
        try:
            级 = int(str(o.get("级") or "0").replace("级", ""))
        except Exception:
            级 = 0
        out.append({"名": 名, "级": 级, "序号": o.get("i")})
    out.sort(key=lambda x: (x["级"], x["名"]))
    return out


def 建筑一轮(g, 打印=True):
    """把队列尽量填满并加速完工。返回 [{建筑,目标级,ok,说明}]"""
    import 建筑
    import 建设
    import 页

    def 说(t):
        if 打印:
            print("   " + t, flush=True)

    行 = []
    ok, 说明 = 页.到(g, "封地", 打印=打印)
    说("回封地：%s" % 说明)
    if not ok:
        return [{"建筑": "-", "ok": False, "说明": "到不了封地：%s" % 说明}]

    队, 上限, 满 = 建筑.队列(g)
    说("队列 %d/%d：%s" % (len(队), 上限, 队 or "空"))
    已跳过 = set()          # ★ 同一栋只试一次，失败就拉黑（左总：别重复动作）

    for _ in range(6):
        队, 上限, 满 = 建筑.队列(g)
        if 上限 - len(队) <= 0:
            说("队列已满（%s），停" % (队,))
            break
        候 = [o for o in 可升级(g) if o["名"] not in 队 and o["名"] not in 已跳过]
        if not 候:
            说("没有可升级的建筑了")
            break
        选 = 候[0]
        说("选：%s %d级 → %d级" % (选["名"], 选["级"], 选["级"] + 1))
        # ★ 2026-11-04：动任何建筑前，先把盖在最表层的弹窗关掉
        #   （升级成功 / 获得奖励 那些屏，不关会吃掉后面所有点击）
        try:
            import 探 as _探
            _探.关弹层(g)
        except Exception:
            pass
        try:
            # ★★ 2026-11-04 20:2x 二次修正（左总："又开始乱点了"）：
            #   上一版用 需达标=1 按**名字**判达标 —— 但冶炼厂有 17 栋 18 级，
            #   于是"任意一栋≥2级"立刻成立 → 判定成功却什么都没做，连空转 6 轮。
            #   现在改成**按序号锁定这一栋**：升它 → 加速它 → 只认它的等级变化。
            序号 = 选["序号"]
            前级 = 选["级"]
            # ★ 2026-11-04 20:2x：先用「直接升级」一步升完（不排队、不用加速，最快）。
            #   面板里没有「直接升级」时才退回"排队 + 加速"。
            # ★★ 2026-11-04 21:5x 左总定（截图实证）：
            #   升级面板底部两颗——**左=元宝立即完成（绝不点）／右=沙漏+时间（就是"升"）**。
            #   「以后只要有这种就不要退出，直接点右边」。所以：
            #     ① 先试「直接升级」（低等级建筑那颗是免费的，能白拿就白拿）
            #     ② 没有就直接点右边的 时间钮 → 排队（这就是正反馈，不要退出去）
            import 台账 as _台账
            with _台账.计时("建筑.直接升级", "%s%s→%d" % (选["名"], 前级, 选["级"] + 1),
                            页面="封地") as _t1:
                hok, h细 = 建筑.直接升级(g, 序号=序号, 打印=打印)
                _t1.ok = bool(hok)
                _t1.原因 = "" if hok else str(h细)[:50]
            if not hok:
                # ★ 2026-11-07 16:4x（台账抓出来的）：直接升级失败后**面板还开着**，
                #   紧接着调 升级建筑 会报"当前页面不是封地地图"（0.3s 就失败）。
                #   所以先把面板关掉、确认回到封地，再走排队。
                说("没有「直接升级」→ 先关面板回封地，再点右边的 时间钮 排队")
                try:
                    import 探 as _探
                    import 页 as _页
                    _探.关弹层(g, 最多=2)
                    _探.清场(g, 最多=2)
                    _页.到(g, "封地")
                except Exception:
                    pass
                with _台账.计时("建筑.升级建筑", "%s%s→%d" % (选["名"], 前级, 选["级"] + 1),
                                页面="封地") as _t2:
                    qok, q细 = 建筑.升级建筑(g, 序号=序号, 打印=打印)
                    _t2.ok = bool(qok)
                    _t2.原因 = "" if qok else str(q细)[:50]
                hok = bool(qok)
                h细 = q细
            # ★ 2026-11-04 21:5x：**别再用序号读等级**（序号是"当前视野"的编号，镜头一动就漂）。
            #   统一认两种硬信号：
            #     ① 直接升级成功 → 「升级成功」弹窗（建筑.直接升级 内部已判）
            #     ② 排队成功   → 字面出现「正在升级<这栋名字>」
            if hok:
                ok2, 细 = True, str(h细)[:60]
            else:
                try:
                    import 认屏 as _r
                    文 = " ".join(_r.字面(g))
                    ok2 = ("正在升级" + str(选["名"])) in 文
                except Exception:
                    ok2 = False
                细 = "排队：%s" % ("已出现「正在升级%s」" % 选["名"] if ok2 else "没排上")
        except Exception as e:
            ok2, 细 = False, str(e)
        # ★ 左总 2026-11-04：免费加速没了 → 不再排新建筑（否则队列堵几个小时，白占位）
        免费用完 = ("免费" in str(细)) and ("用完" in str(细) or "没了" in str(细))
        跳 = (not ok2) and ("前置" in str(细) or "不可升级" in str(细))
        行.append({"建筑": 选["名"], "目标级": 选["级"] + 1,
                   "ok": bool(ok2), "跳过": 跳,
                   "说明": "" if ok2 else str(细)[:80]})
        # ★★ 2026-11-04 21:4x 左总："有正反馈才持续进行啊"
        #   规矩：**第一栋没成 → 立刻整轮停**，不许换下一栋接着试。
        #   （之前一连试 6 栋，全是"开面板→没有直接升级→关掉"，就是空转。）
        if not ok2:
            说("第一栋就没成（%s），按规矩停手，不再试别的" % str(细)[:60])
            break
        if 免费用完:
            说("免费加速已用完 → 今天不再排新建筑，收工")
            行.append({"建筑": 选["名"], "目标级": 选["级"] + 1, "ok": False,
                       "跳过": True, "说明": "免费加速用完，停止排新"})
            break
        if not ok2:
            try:
                页.到(g, "封地")
            except Exception:
                pass
    return 行


def 领封地建设(g, 打印=True):
    """任务面板→封地建设，只领真「领取」（没有就一个都不点）"""
    import 调
    import 面板
    import 自动

    面板.强关(g)
    time.sleep(1.0)
    调.点(g, "任务", 后等=2.0)
    time.sleep(1.2)
    调.点字(g, "封地建设", 后等=1.2)
    time.sleep(1.2)
    import 台账 as _台账2
    with _台账2.计时("自动.连领", "封地建设", 页面="任务面板") as _t3:
        n = 自动.连领(g, 打印=打印)
        _t3.ok = True
        _t3.原因 = "领了%d次" % (n or 0)
    面板.强关(g)
    return n


def 主(argv=None):
    a = (argv if argv is not None else sys.argv)[1:]
    import 页
    try:
        g = _连()
    except Exception as e:
        print("通道没通：%s" % e)
        print("→ 双击 启动.bat（它会把注入器拉起来），然后微信里打开「极品三国志」，再跑一次。")
        return 2
    try:
        print("门牌：%s" % 页.态(g), flush=True)
        if a and a[0] in ("看", "ls"):
            页.到(g, "封地", 打印=True)
            for o in 可升级(g):
                print("   可升：%s %d级" % (o["名"], o["级"]))
            return 0

        t0 = time.time()
        # ① 在线好礼（30 分钟一次；冷却中就跳过，不硬点）
        n礼 = 0
        try:
            import 好礼
            import 台账
            with 台账.计时("好礼.领", "在线好礼", 页面="封地") as _t:
                okg, 说g = 好礼.领(g, 打印=True)
                _t.ok = bool(okg)
                _t.原因 = "" if okg else str(说g)[:40]
            n礼 = 1 if okg else 0
        except Exception as e:
            print("   好礼跳过：%s" % e)
        # ② 建筑升级
        行 = 建筑一轮(g, 打印=True)
        n领 = 0
        try:
            n领 = 领封地建设(g, 打印=True)
        except Exception as e:
            print("   领奖跳过：%s" % e)

        print()
        print("  ========== 结果 ==========")
        if not 行:
            print("   （没有排任何建筑）")
        for r in 行:
            标 = "✅" if r["ok"] else ("⏭" if r.get("跳过") else "🔴")
            print("   %-6s → %s级  %s %s" % (r["建筑"], r.get("目标级", "?"),
                                           标, r.get("说明", "")))
        print("   在线好礼：%s" % ("✅ 领到" if n礼 else "冷却中/跳过"))
        print("   封地建设领取：%d 次" % n领)
        print("   耗时：%.0fs" % (time.time() - t0))
        print("  ==========================")
        return 0 if all(r["ok"] for r in 行) else 1
    finally:
        g.close()


if __name__ == "__main__":
    raise SystemExit(主())
