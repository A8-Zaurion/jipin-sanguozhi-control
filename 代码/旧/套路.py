# -*- coding: utf-8 -*-
"""
套路.py —— 固定流程（2026-10-27 19:00 重写：灰度指纹已删除，改用 Laya UI 树文字定位）

以前靠"截图算灰度指纹"认界面，慢且要维护 416KB 的库。
现在游戏 UI 文字可直接读（找字，5ms），所以流程 = 「一串文字点击」：
    步骤 = [("征战", "点"), ("武馆", "点"), ("群雄逐鹿", "点")]
每步都用"文字集合变化"确认生效，认不出就停，不盲点。

用法
  python 套路.py 列表
  python 套路.py 跑 名
"""
import sys
import time

# 已实测的套路（坐标不用写，全部按文字找）
流程 = {
    "进群雄列表": ["征战", "武馆", "群雄逐鹿"],
    "战后回列表": ["返回"],
}


def 跑(g, 名, 等秒=1.0):
    import 找字
    步 = 流程.get(名)
    if not 步:
        return "没有套路「%s」" % 名
    录 = []
    for kw in 步:
        旧 = 找字.文本快照(g)
        r = 找字.点(g, kw, 确认=False)
        if not r:
            return "卡在「%s」：找不到这个字" % kw
        time.sleep(等秒)
        录.append("%s→%s" % (kw, "变" if 找字.文本快照(g) != 旧 else "未变"))
    return " | ".join(录)


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] == "列表":
        for k, v in 流程.items():
            print("  %-10s %d 步：%s" % (k, len(v), " → ".join(v)))
        sys.exit(0)
    import 连接
    import 找字
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        找字.自标定(g)
        print(跑(g, sys.argv[2] if len(sys.argv) > 2 else "进群雄列表"))
    finally:
        g.close()
