# -*- coding: utf-8 -*-
"""
run.py —— 全英文名的入口（专给 .bat 调用）

为什么要有它：
    bat 文件按系统代码页(936/GBK)解析，里面只要出现中文路径（比如「代码\\任务.py」），
    在某些机器上就会变成乱码 → 找不到文件 → 窗口一闪就没。
    这个文件名叫 run.py，bat 里只写 `python run.py 日常`，全是英文字符，
    中文全部留在 Python 源码里（源码是 UTF-8，不受 cmd 编码影响）。

用法（bat 里就这一句）：
    python run.py 日常
    python run.py 清扫
    python run.py 看
    python run.py 升级 铸币厂 --干跑

★ 2026-10-28 新增英文别名（给 启动.py 开窗口用）：
    bat/cmd 里走 `chcp 65001` 之后，命令行里的中文文件名会被当成 UTF-8 解码 →
    乱码 → 报"'l' 不是内部或外部命令"。所以窗口启动一律走这两个纯英文别名：
    python run.py serve     # = 挂.py 常驻服务
    python run.py term      # = 终端.py 实时进度
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
代码目录 = os.path.join(HERE, "代码")


def 主():
    if not os.path.isdir(代码目录):
        print("[run] 找不到 代码 目录：%s" % 代码目录)
        return 4
    # 中文路径在这里是普通字符串，不经过 cmd，不会被转码
    sys.path.insert(0, 代码目录)
    os.chdir(代码目录)
    参 = sys.argv[1:]

    # 一键启动：启动.bat 只写 `python run.py boot`（bat 里一个中文字都不能有）
    if 参 and 参[0] in ("boot", "start", "启动"):
        import 启动
        return 启动.主()

    # 注入器：启动.py 用 `python run.py guard` 开窗口跑 守护.py
    if 参 and 参[0] in ("guard", "inject"):
        import 守护
        sys.argv = [sys.argv[0], "3"]
        守护.main()
        return 0

    # 纯英文别名：给 cmd 开窗口用（中文参数会被 cmd 转码搞坏）
    if 参 and 参[0] in ("serve", "srv"):
        import 挂
        if len(参) > 1 and 参[1] in ("stop", "停"):
            挂.停()
            return 0
        挂.主()
        return 0
    if 参 and 参[0] in ("term", "console"):
        import 终端
        return 终端.主()

    # 老板监督台：python run.py watch 巡 / watch 停 "原因" / watch 看 10
    if 参 and 参[0] in ("watch", "boss"):
        import 监督
        sys.argv = [sys.argv[0]] + 参[1:]
        return 监督.主()

    if 参 and 参[0] in ("自主", "auto", "自动"):
        sys.argv = [sys.argv[0]] + 参[1:]
        import 自主
        return 自主.主()
    import 任务
    return 任务.主()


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
