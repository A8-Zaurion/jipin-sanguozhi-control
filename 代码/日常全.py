# -*- coding: utf-8 -*-
"""日常全.py —— 唯一总入口：一条命令把整天免费日常全跑完。

★ 为什么有这个文件（左总 2026-11-10 16:1x 明确）
    左总原话：「日常.bat（封地五支）和 日常跑.py（领奖六页签）我一直没用过，
    我是打算让 AI 去调用的，我只需要点击启动就行了，所以应该没有留着给我点击的必要」。
    ⇒ 不再留两条分立的、要人去记去点的手动链。
    ⇒ 合成**一条** `python run.py daily`：AI 接手调它、日常.bat 也调它，顺序只此一处。
    ⇒ 日常跑.py 降级成总链第 1 步；各子模块一个都不改。

★ 做法（照「AI 教一遍、Python 抄」）
    subprocess 逐条复用 run.py 现有命令 —— 零侵入、每条各自连接，
    一条卡住不会把脏状态带给下一条。
    每步之前补「清场 + 回封地」：说明.txt 已记「跨板块连跑前不回封地，
    封地命令会读成『未知』」。
    开头 / 结尾各读一次元宝（连读取稳定值，避开重绘瞬间的误读），少了就报警。

用法：
    python run.py daily       真跑全链（快活 7 步 + 慢活 2 步）
    python run.py daily 快    只跑快活 7 步（53 秒）
    python run.py daily 慢    只跑慢活 2 步（战斗结算 + 累计奖励，都不花钱）
    打次数 / 买第 3 次等耗时或花钱的，用 run.py war 分批穿插调，见文件头注释
    python run.py daily 看    只列本轮步骤，不连通道、不点任何按钮
    python 代码/日常全.py      同上（直接跑也行）

★ 回滚：删掉本文件 + 去掉 run.py 里的 daily 分支 + 覆盖回 .bak_20261110b 五份。
"""
import os
import sys
import time
import subprocess

代码 = os.path.dirname(os.path.abspath(__file__))
根 = os.path.dirname(代码)

# (名字, 命令参数, 执行前是否要回封地)
# ★ 顺序 = 2026-11-10 真机一步一步验通的顺序，别随手换。
# ★ 2026-11-10 16:5x 左总「这些日常有些要花时间比较多，所以你可以穿插做」
#   ⇒ 拆成「快活」（7 支，53 秒跑完）和「慢活」（耗时的征战/政务，分批调）。
#   `python run.py daily 快` 只跑快活，`daily 慢` 只跑慢活，默认全跑。
#   ★ 慢活只接**真机验通 + 幂等 + 不花钱**的两支：战斗结算、累计奖励。
#     「打次数 / 买第 3 次 / 沙盘演义 / 群雄逐鹿 / 政务」由 `run.py war` 分成
#     可单独调用的小支，AI 按左总说的「穿插做」分批插着跑 —— 不塞进一键链：
#     ① 一场战斗后台要跑几分钟，塞进一键链会把 53 秒的快链拖成十几分钟；
#     ② 左总说「有些要花时间比较多，可以穿插做」：这一支买完还要打/结算/领奖，
#        要几分钟，由 AI 分批调 `war 第三次`，不塞进 53 秒的一键链。
#     这几支的验通状态与守卫见 征战日常.py 头注释 / 决策树.md。
快活 = [
    # ★ 2026-11-11 09:1x 加第一支：先清运营弹窗（充值页只点 close、表彰页先领再关）。
    #   左总「老是跳一些东西出来」——以前弹窗挡住底栏/卡片就表现成「点不动」。
    ("清浮层",     [os.path.join(根, "run.py"), "clean"],       根, False),
    ("领奖六页签", [os.path.join(代码, "日常跑.py")], 代码, False),
    # ★ 2026-11-11 10:1x 加：章节任务进度条满了要单独领（六页签里没有这一项）
    ("章节领奖",   [os.path.join(根, "run.py"), "章节"],        根, False),
    ("封地一轮",   [os.path.join(根, "run.py"), "day"],        根, True),
    ("绿牌连升",   [os.path.join(根, "run.py"), "build", "做"], 根, True),
    ("资源气泡",   [os.path.join(根, "run.py"), "res"],         根, True),
    ("兵营训练",   [os.path.join(根, "run.py"), "train", "做"],  根, True),
    ("驿馆抽奖",   [os.path.join(根, "run.py"), "lottery"],      根, True),
    ("每日许愿",   [os.path.join(根, "run.py"), "wish", "做"],   根, True),
]
慢活 = [
    # ★ 先结算再领奖：战斗挂着时「获取奖励」点不出来（真机 11-10 17:0x）
    ("过关斩将战斗结算", [os.path.join(根, "run.py"), "war", "结算"], 根, True),
    ("过关斩将累计奖励", [os.path.join(根, "run.py"), "war", "领奖"], 根, True),
]
步骤 = 快活 + 慢活

单步超时 = 300          # 秒；某条卡死别拖住整链


def _稳定元宝(g, 最多=6, 间隔=0.35):
    """读元宝稳定值。

    🔴 2026-11-10 17:0x 修假阳性：旧版「连续两次相同就返回」会在重绘期间
       连续两次读到同一个错值（实测 [10,10,926,926]，旧版返回 10）。
       现在先等重绘、采满次数、取最后两次相同的值；不同则取末值。
    """
    time.sleep(0.5)
    值 = []
    for _ in range(最多):
        try:
            v = __import__("技能升级").元宝(g)
        except Exception:
            v = None
        if v is not None:
            值.append(v)
        time.sleep(间隔)
    if not 值:
        return None
    if len(值) >= 2 and 值[-1] == 值[-2]:
        return 值[-1]
    return 值[-1]


def _取连接():
    import 连接
    g = 连接.Game(verbose=False)
    g.connect()
    return g


def _回封地():
    """清残留操作条 + 切回封地。每步前做一次，避免上一支把页面带去别处。"""
    try:
        import 探, 页
        g = _取连接()
    except Exception as e:
        return (False, "连不上通道：%s" % e)
    try:
        try:
            探.清场(g)
        except Exception:
            pass
        ok = 页.到(g, "封地")
        return (bool(ok), "回封地 %s" % ("✓" if ok else "✗"))
    finally:
        try:
            g.close()
        except Exception:
            pass


def 主():
    参 = sys.argv[1:]
    只看 = any(x in ("看", "dry", "list") for x in 参)
    模式 = "慢" if "慢" in 参 else ("快" if "快" in 参 else "全")
    本轮 = 慢活 if 模式 == "慢" else (快活 if 模式 == "快" else 步骤)

    print("[日常全] 唯一总链 · python run.py daily%s" % (" " + 模式 if 模式 != "全" else ""))
    print("  本轮 %d 步（%s）：%s" % (len(本轮), 模式, " → ".join(s[0] for s in 本轮)))
    if 只看:
        for i, (名, 命, _, 回) in enumerate(本轮, 1):
            print("    %d. %-8s %s%s" % (i, 名, " ".join(os.path.basename(x) for x in 命),
                                        "   [先回封地]" if 回 else ""))
        print("  （只看模式，没连通道、没点任何按钮）")
        return 0

    import 通道
    if not 通道.端口在听(62000):
        print("  ✗ 62000 调试通道没在听 → 先开 启动.bat 并进游戏，本链一步没跑")
        return 2

    元0 = None
    try:
        g = _取连接()
        try:
            元0 = _稳定元宝(g)
        finally:
            g.close()
    except Exception as e:
        print("  ⚠ 开场元宝读不到（%s），继续跑，结尾仍会复核" % e)
    print("  开场元宝：%s" % ("读不到" if 元0 is None else 元0))
    print()

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"

    结果 = []
    t总 = time.time()
    for i, (名, 命, 工作目录, 回) in enumerate(本轮, 1):
        print("[%d/%d] %s" % (i, len(本轮), 名), flush=True)
        if 回:
            ok, 说 = _回封地()
            print("    预处理：%s" % 说, flush=True)
            if not ok:
                print("    ✗ 回不了封地 → 停手，后面 %d 步不跑" % (len(本轮) - i), flush=True)
                结果.append((名, "跳过", "回封地失败", 0))
                break
        t0 = time.time()
        try:
            r = subprocess.run([sys.executable] + 命, cwd=工作目录, env=env,
                               timeout=单步超时)
            rc = r.returncode
            说 = "完成" if rc == 0 else "返回码 %d" % rc
        except subprocess.TimeoutExpired:
            rc, 说 = -1, "超时 %ds" % 单步超时
        except Exception as e:
            rc, 说 = -1, "起不来：%s" % e
        耗时 = round(time.time() - t0)
        结果.append((名, "✓" if rc == 0 else "✗", 说, 耗时))
        print("    %s %s %ds" % ("✓" if rc == 0 else "✗", 说, 耗时), flush=True)
        if rc != 0:
            print("    ✗ 这步没成 → 按保险「一个动作没成功立刻停手」，后面不跑", flush=True)
            break
        print(flush=True)

    print("=" * 46)
    print("[日常全] 汇总｜总耗时 %ds" % round(time.time() - t总))
    for 名, 标, 说, 秒 in 结果:
        print("    %s %-8s %-10s %ds" % (标, 名, 说, 秒))

    try:
        g = _取连接()
        try:
            元1 = _稳定元宝(g)
        finally:
            g.close()
        if 元0 is None or 元1 is None:
            print("    元宝复核：读不到（%s → %s），以台账为准" % (元0, 元1))
        elif 元1 < 元0:
            print("    ⚠⚠ 元宝 %s → %s 少了 %s，立刻查台账 / 监工！" % (元0, 元1, 元0 - 元1))
        else:
            print("    元宝 %s → %s ✅ 没少" % (元0, 元1))
    except Exception as e:
        print("    元宝复核读不到（%s），以台账为准" % e)
    print("    台账：python run.py log")
    return 0 if all(x[1] == "✓" for x in 结果) else 1


if __name__ == "__main__":
    raise SystemExit(主())
