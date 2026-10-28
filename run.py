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
    if len(sys.argv) > 1 and sys.argv[1] in ("自主", "auto", "自动"):
        sys.argv = [sys.argv[0]] + sys.argv[2:]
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
