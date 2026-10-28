# -*- coding: utf-8 -*-
"""
清理截图.py —— 运行时截图治理（左总 2026-10-27 15:25：不要塞得过满，及时清理）

规则
  1. 白名单样本（离线验证要用）挪进 截图/参考/，永不删
  2. 其余截图只保留最近 N 分钟产生的，更早的直接删（它们只是调试产物，脚本随时能重拍）
  3. 跑完打印释放了多少空间

用法
  python 清理截图.py            # 保留最近 60 分钟
  python 清理截图.py 120        # 保留最近 120 分钟
  python 清理截图.py 0          # 除白名单外全删
"""
import os
import sys
import time

截图目录 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "截图")
参考目录 = os.path.join(截图目录, "参考")

# 离线验证用得到的固定样本（脚本里硬编码引用，删了会跑不了）
白名单 = {
    "民情4.jpg", "民情面板2.jpg", "标记后.jpg", "城条.jpg", "城条2.jpg",
    "民情3.jpg", "出征.jpg", "出兵.jpg", "打完.jpg", "马贼菜单.jpg",
    "战斗15.jpg", "战斗后.jpg", "结果_957.jpg", "现在6.jpg",
    "顶栏_前.jpg", "顶栏_后.jpg", "资源_跑前.jpg", "部队槽.jpg",
    "金按钮.jpg", "调兵列表.jpg",
}


def 大小(path):
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def 主(保留分钟=60):
    os.makedirs(参考目录, exist_ok=True)

    # 1) 白名单归档
    挪 = 0
    for f in list(白名单):
        src = os.path.join(截图目录, f)
        if os.path.exists(src):
            dst = os.path.join(参考目录, f)
            if os.path.exists(dst):
                os.remove(src)
            else:
                os.rename(src, dst)
                挪 += 1

    # 2) 按时间清理
    截止 = time.time() - 保留分钟 * 60
    删 = 0
    释放 = 0
    for f in os.listdir(截图目录):
        p = os.path.join(截图目录, f)
        if not os.path.isfile(p):
            continue
        if 保留分钟 > 0 and os.path.getmtime(p) >= 截止:
            continue
        s = 大小(p)
        try:
            os.remove(p)
            删 += 1
            释放 += s
        except OSError:
            pass

    # 3) 报告
    def 目录大小(d):
        t = 0
        for r, _, fs in os.walk(d):
            for x in fs:
                t += 大小(os.path.join(r, x))
        return t

    总 = 目录大小(截图目录)
    print("白名单归档 %d 个 → 截图/参考/" % 挪)
    print("删除 %d 个，释放 %.1f MB" % (删, 释放 / 1048576.0))
    print("截图目录现在 %.1f MB（参考 %d 个 / 其余 %d 个）"
          % (总 / 1048576.0, len(os.listdir(参考目录)),
             len([x for x in os.listdir(截图目录)
                  if os.path.isfile(os.path.join(截图目录, x))])))
    return 0


if __name__ == "__main__":
    主(int(sys.argv[1]) if len(sys.argv) > 1 else 60)
