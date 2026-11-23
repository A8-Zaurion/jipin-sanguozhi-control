# -*- coding: utf-8 -*-
"""run.py —— 全英文命令入口（专给 .bat 调用，bat 里一个中文字都不能有）

★ 唯一总链（左总 2026-11-10 16:1x 定，17:1x 扩成 9 步）：
    `python run.py daily` = 快活 7 支（领奖六页签 + 封地五支 + 每日许愿）
    + 慢活 2 支（过关斩将战斗结算 + 累计奖励），**AI 接手只调这一条**，
    日常.bat 也只调这一条。左总只点一下启动，从不逐条跑，所以不再留两条分立手动链。
    `daily 快 / 慢` 可分组跑；耗时或花钱的征战小支走 `war ...` 分批穿插，不进一键链。
    下面 day / build / res / train / lottery / wish / 日常跑.py 全是 daily 的**内部步骤**，
    只在排错时单独用，不用左总记、不用左总点。实现见 代码/日常全.py（不改任何子模块）。

★ 板块边界（左总 2026-11-08 10:53 强调）：
    day / build / res / train / lottery 这五条**全部属于「封地」板块内的子流程**，
    不是跨板块调度器。boot / guard 只是环境通道，不算板块动作。
    ★ 2026-11-08 11:2x 新增 hero：这是**世界地图底栏第二格的「英雄」板块**，
      与封地并列、互不隶属。它**不进 daily**（daily 只跑已验通的免费日常）。
    ★ 2026-11-10 17:1x：征战板块的**两支幂等慢活**（战斗结算 / 累计奖励）
      已进 daily；打次数、买第 3 次、沙盘/群雄/政务仍未验通，走 `war ...` 分批调。
      民情 / 政务 还没接进来，别拿这些入口冒充跨板块总调度。

为什么还要它：
    bat 按系统代码页解析，里面出现中文参数/路径会乱码 → 窗口一闪就没。
    所以 bat 里只写英文（python run.py day），中文全部留在 Python 源码里。

★ 2026-11-07 17:5x 重写：旧版有 4 条命令指向已经删掉的模块（挂/终端/自主/任务），
  导致 `python run.py 日常` 直接崩。现在只保留**当前真实存在**的命令：

    python run.py daily     ★ 唯一总链：快活 7 步 + 慢活 2 步（AI 只调这条）
    python run.py daily 看  只列本轮步骤，不连通道、不点按钮
    python run.py daily 快  只跑快活 7 步；daily 慢 只跑慢活 2 步
    ---- 征战慢活小支（耗时/花钱的，AI 穿插分批调，不进一键链）----
    python run.py war 看            只读：演武场/武馆次数 + 元宝
    python run.py war 领奖          领过关斩将累计奖励（幂等）
    python run.py war 结算状态      只读：上一场战斗结没结算
    python run.py war 结算          结算挂着的战斗（中央图标 / 撤退兜底）
    python run.py war 打 1          打 1 次过关斩将（一次一打，别连打）
    python run.py war 买第三次       ★ 按左总授权花 200 买 1 次（三重守卫，不可逆）
    python run.py war 买第三次 看    只读报价格与守卫，不花元宝
    python run.py war 第三次         ★ 买 → 打 → 结算 → 领奖，输出元宝净变化
    python run.py 章节       ★ 章节任务领奖（世界地图顶部进度条满了就领）
    python run.py sand [看|做|到底] ★ 沙盘演义：据点→挑战→战斗→**开打即退**
    python run.py clean     ★ 清掉运营弹窗（充值页只点关闭、领奖页先领再关）
    python run.py 看页 [词]  ★ 一次导出整页结构（层级/坐标/尺寸/可点/文字），新页面先跑它
    python run.py 体检       ★ 七层通道体检（不点按钮）；加「点」再真点一次底栏
    python run.py boot      启动注入器 + 拉游戏（启动.bat 用这个）
    python run.py guard     只跑注入守护（长驻，别手动关）
    ---- 下面是 daily 的内部步骤，排错时才单独用 ----
    python run.py day       封地一轮 = 封地.py 做（礼盒 → 队列图标升级 → 加速 → 领奖）
    python run.py lottery   驿馆抽奖：箪食抽满 + 茶会抽到变元宝价才停（日常必做）
    python run.py wish 做    每日许愿：领奖 → 许愿 → 选明日奖励（精彩活动页，免费）
    python run.py res       资源气泡：屏幕外的也能领，领到没有为止（日常必做）
    python run.py train 做  兵营训练 + 训练加速（有募令就用到时间降不动）
    python run.py build 做  点绿色牌匾建新建筑 + 连续升级到没按钮
    python run.py fd        同 day：只跑封地板块（python run.py fd 看 只算不做）
    python run.py hero      【英雄板块·不进日常.bat】只读：已招募/未招募/灰卡/元宝
    python run.py hero 做   【英雄板块】招募所有灰色英雄卡（元宝一变立刻停）
    python run.py hero 品质 传奇   【英雄板块】切到某个品质页签
    python run.py skillup 做  【英雄板块】技能页只点红点升级，点到没有能升的
    python run.py heroexp 做  【英雄板块】属性页吃经验书，升到上限或书用光
    python run.py heroup 做   【英雄板块】逐个英雄过：经验书 → 技能红点 → 宿命激活
    python run.py soldier 做  【英雄板块】兵种升阶（属性页「1000」，吃万能碎片）
    python run.py break 做    【英雄板块】英雄突破（碎片够 = 只花碎片+铜钱，不碰元宝）
    python run.py tree      只算不做：打印决策树今天准备干什么
    python run.py log [3]   台账报表（默认最近 3 天）
    python run.py watch ... 监督台（巡 / 停 "原因" / 看 10）
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
代码目录 = os.path.join(HERE, "代码")


def 主():
    if not os.path.isdir(代码目录):
        print("[run] 找不到 代码 目录：%s" % 代码目录)
        return 4
    sys.path.insert(0, 代码目录)
    os.chdir(代码目录)
    参 = sys.argv[1:]

    # ---- 启动/注入（bat 用）----
    if 参 and 参[0] in ("boot", "start", "启动"):
        import 启动
        return 启动.主()

    # ---- 通道体检（2026-11-10 22:1x 新增，左总「要不先整理一下」）----
    # 七层挨个测：注入器 / 服务 / eval 串包 / 游戏页 / 页面可读 / 坐标 / 点击生效。
    # 出问题先跑它，别一上来改业务代码。
    # ---- 页面结构导出（2026-11-11 08:5x 新增）----
    # 左总批评「太慢 / 遇到新情况不会处理」⇒ 新页面先 dump 全树，离线读完再动手，
    # 不许再一个坐标一个坐标地试。
    # ---- 清运营弹窗（2026-11-11 09:1x 新增）----
    # 左总「老是跳一些东西出来」⇒ 游戏每天自己弹充值/活动/表彰，以前只能人工关，
    # 关不掉就表现成「点不动 / 走错页」。clean = 付费页只点 close，领奖页先领再关。
    # ---- 沙盘演义（2026-11-11 09:5x 真机验通：点橙色据点→挑战→战斗→等奖励→关闭）----
    # 沙盘首通**不扣次数**、给星和物品，所以「打到底」= 把地图上橙色据点逐个打穿。
    # ---- 章节任务领奖（左总 2026-11-11 09:59 发图指出：进度满了要及时领）----
    if 参 and 参[0] in ("章节", "chapter"):
        sys.path.insert(0, 代码目录)
        import 通道
        if not 通道.端口在听(通道.端口_CDP):
            print("  62000 没在听，章节领奖跳过")
            return 0
        if not 通道.服务活着():
            通道.起常驻服务(等就绪=60, 说=lambda x: print("  " + x))
        import 章节
        import 服
        g = 服.接()
        n, 说 = 章节.领(g)
        print("[章节] %s" % 说)
        return 0

    if 参 and 参[0] in ("sand", "沙盘"):
        sys.path.insert(0, 代码目录)
        import 通道
        if not 通道.端口在听(通道.端口_CDP):
            print("  62000 没在听，沙盘跳过")
            return 2
        if not 通道.服务活着():
            通道.起常驻服务(等就绪=60, 说=lambda x: print("  " + x))
        import 沙盘
        import 服
        g = 服.接()
        余 = 参[1:]
        if 余 and 余[0] in ("看",):
            print('  引擎找据点：')
            沙盘.找帐篷(g)
            print('  取色找橙色（备用）：')
            沙盘.找橙(g)
            return 0
        if 余 and 余[0] in ("做", "打"):
            ok, 说 = 沙盘.打一个(g)
            print("[沙盘] %s / %s" % (ok, 说))
            return 0 if ok else 1
        n, 说 = 沙盘.到底(g)
        print("[沙盘] 打了 %d 场 / %s" % (n, 说))
        return 0

    if 参 and 参[0] in ("clean", "清弹窗", "弹窗"):
        sys.path.insert(0, 代码目录)
        import 通道
        if not 通道.端口在听(通道.端口_CDP):
            print("  62000 没在听，跳过清弹窗")
            return 0
        import 弹窗
        import 服
        g = 服.接()
        n, 说 = 弹窗.领并关(g)
        print("[清弹窗] 关掉 %d 层：%s" % (n, 说))
        return 0

    if 参 and 参[0] in ("看页", "dump", "page"):
        sys.argv = [sys.argv[0]] + 参[1:]
        import 看页
        return 看页.主()

    if 参 and 参[0] in ("体检", "check", "doctor"):
        sys.argv = [sys.argv[0]] + 参[1:]
        import 体检
        return 体检.主()

    if 参 and 参[0] in ("guard", "inject"):
        import 守护
        sys.argv = [sys.argv[0], "3"]
        守护.main()
        return 0

    # ---- 常驻服务端（127.0.0.1:62002）----
    # 🔴 2026-11-10 21:2x 补：`通道.起常驻服务()` 一直调的是 `python run.py serve`，
    #   但本文件从来没有 serve 分支（重构 run.py 时漏掉），而服务端实现 `代码/挂.py`
    #   被误删 ⇒ 常驻服务一旦停掉就再也起不来（早上那个进程是残留，退出即断）。
    #   已从 git 恢复 挂.py，并在这里补回入口。别再删这两样。
    if 参 and 参[0] in ("serve", "挂", "常驻"):
        import 挂
        挂.主()
        return 0

    # ---- ★ 唯一总链（左总 2026-11-10 16:1x 定）----
    # 左总：日常.bat / 日常跑.py 本来就是给 AI 调的，他只点一下启动，
    # 不该留两条要人记、要人点的分立链。⇒ AI 接手只调 daily，日常.bat 也只调 daily。
    if 参 and 参[0] in ("daily", "all", "日常", "一键"):
        sys.argv = [sys.argv[0]] + 参[1:]
        import 日常全
        return 日常全.主()

    # ---- 征战慢活（左总 2026-11-10 16:4x 补的三块日常；可分批穿插调用）----
    # ★ 小支：看 / 领奖 / 结算状态 / 结算 / 打 1 / 买第三次 / 第三次。
    #   沙盘演义扫荡、群雄逐鹿、政务 都还没验通，不自动执行，状态记在
    #   征战日常.py 头注释与决策树.md。买第 3 次左总已明确授权 ⇒ 默认就执行，
    #   三重守卫（0/2 / 弹窗含 200 与「今天还可购买1次」/ 元宝 ≥ 200）防重复花；
    #   `war 第三次` 跑完输出元宝净变化，用真数据回答值不值。
    if 参 and 参[0] in ("war", "征战"):
        sys.argv = [sys.argv[0]] + 参[1:]
        import 征战日常
        return 征战日常.主()

    # ---- 日常执行（封地板块）----
    # ★ 2026-11-07 17:3x：封地板块已经有独立的完整算法（封地.py），day 直接走它。
    #   决策树.py 保留给"跨板块调度"用（民情/征战接进来以后再让它总分发）。
    if 参 and 参[0] in ("day", "run", "fd", "封地"):
        余 = 参[1:]
        # 日常.bat 只写 `python run.py day`（不带参数）→ 默认真跑；
        # 想只算不做就明确写 `python run.py fd 看`。
        if not 余 and 参[0] in ("day", "run"):
            余 = ["做"]
        sys.argv = [sys.argv[0]] + 余
        import 封地
        return 封地.主()

    # ---- 绿色牌匾新建 + 连续升级（左总 10:22 当场纠正，10:4x 实测打通）----
    if 参 and 参[0] in ("build", "新建", "连升"):
        if len(参) > 1 and 参[1] == "做":
            sys.argv = [sys.argv[0], "做"]
        else:
            sys.argv = [sys.argv[0]]
        import 新建连升
        return 新建连升.主()

    # ---- 兵营训练 + 训练加速（左总 09:56，10:4x 实测打通）----
    if 参 and 参[0] in ("train", "训练"):
        if len(参) > 1 and 参[1] == "做":
            sys.argv = [sys.argv[0], "做"]
        else:
            sys.argv = [sys.argv[0]]
        import 训练
        return 训练.主()

    # ---- 资源气泡（左总 09:56「有这种图标及时领取」，10:0x 实测打通）----
    if 参 and 参[0] in ("res", "资源", "气泡"):
        sys.argv = [sys.argv[0], "做"]
        import 资源气泡
        return 资源气泡.主()

    # ---- 驿馆抽奖（2026-11-08 左总定为日常必做：抽到满、变元宝价才停）----
    if 参 and 参[0] in ("lottery", "驿馆", "抽奖"):
        sys.argv = [sys.argv[0]]
        import 驿馆
        return 驿馆.主()

    # ---- 每日许愿（精彩活动页；2026-11-10 16:0x 全链路打通，免费白拿）----
    # ★ 左总 2026-11-09 22:17「还要点击许愿」——昨天只领奖没许愿，欠的账在本轮补完。
    if 参 and 参[0] in ("wish", "许愿"):
        if len(参) > 1 and 参[1] == "做":
            sys.argv = [sys.argv[0], "做"]
        else:
            sys.argv = [sys.argv[0]]
        import 许愿
        return 许愿.主()

    # ---- 英雄板块（世界地图底栏第二格；不属于封地，不进 日常.bat）----
    if 参 and 参[0] in ("hero", "英雄"):
        sys.argv = [sys.argv[0]] + 参[1:]
        import 英雄
        return 英雄.主()

    # ---- 英雄技能升级（左总 15:42「只点红色点的，不需要分析」）----
    if 参 and 参[0] in ("skillup", "技能升级", "升技能"):
        if len(参) > 1 and 参[1] == "做":
            sys.argv = [sys.argv[0], "做"]
        else:
            sys.argv = [sys.argv[0]]
        import 技能升级
        return 技能升级.主()

    # ---- 英雄经验书升级（左总 16:55「经验书只要有就用」）----
    if 参 and 参[0] in ("heroexp", "经验书"):
        if len(参) > 1 and 参[1] == "做":
            sys.argv = [sys.argv[0], "做"]
        else:
            sys.argv = [sys.argv[0]]
        import 英雄升级
        return 英雄升级.主()

    # ---- 英雄逐个体检：属性(经验书) → 技能(红点) → 宿命(激活) ----
    # ★ 左总 16:55「先找红点，然后点击以后再用一些东西去升级，还有很多英雄可以升级」
    if 参 and 参[0] in ("heroup", "英雄全升"):
        if len(参) > 1 and 参[1] == "做":
            sys.argv = [sys.argv[0], "做"] + 参[2:]
        else:
            sys.argv = [sys.argv[0]]
        import 英雄全升
        return 英雄全升.主()

    # ---- 兵种升阶：属性页底部「1000」，吃万能碎片（左总 17:36 授权使用）----
    if 参 and 参[0] in ("soldier", "兵种"):
        if len(参) > 1 and 参[1] == "做":
            sys.argv = [sys.argv[0], "做"]
        else:
            sys.argv = [sys.argv[0]]
        import 兵种
        return 兵种.主()

    # ---- 英雄突破：碎片够 = 只花碎片+铜钱（2026-11-08 20:1x 实测，不碰元宝）----
    if 参 and 参[0] in ("break", "突破"):
        if len(参) > 1 and 参[1] == "做":
            sys.argv = [sys.argv[0], "做"]
        else:
            sys.argv = [sys.argv[0]]
        import 突破
        return 突破.主()

    if 参 and 参[0] in ("tree", "plan", "看"):
        sys.argv = [sys.argv[0]]
        import 决策树
        return 决策树.主()

    # ---- 台账报表 ----
    if 参 and 参[0] in ("log", "台账"):
        sys.argv = [sys.argv[0]] + 参[1:]
        import 台账
        return 台账.主()

    # ---- 监督台 ----
    if 参 and 参[0] in ("watch", "boss"):
        sys.argv = [sys.argv[0]] + 参[1:]
        import 监督
        return 监督.主()

    print(__doc__)
    return 2


if __name__ == "__main__":
    try:
        rc = 主()
    except KeyboardInterrupt:
        print("\n[run] 手动中断")
        rc = 130
    except Exception:
        import traceback
        traceback.print_exc()
        rc = 1
    sys.exit(rc)
