# -*- coding: utf-8 -*-
"""
打民情.py —— 打怪死流程（左总 2026-10-27 14:50：战斗不要点进去看，只把任务做了）

⚠ 2026-10-27 15:xx 改：本脚本不再自己写一套「盲点最大金按钮」的逻辑，
   全部委托给 刷怪.打一场()。原因：原来连着两次「点画面里最大的金按钮」，
   遇到福利兑换/首充这类面板会把「充值」当成「进攻」点下去。
   现在只认两个白名单位置：进攻 CSS(201,553)、出发 CSS(201,616)。

用法
  python 打民情.py 1 16      # 打 1 场，每场 16 波
"""
import sys
import time

from 连接 import Game
import 刷怪


def 主(场数=1, 波数=16):
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    t0 = time.time()
    try:
        for i in range(场数):
            r = 刷怪.打一场(g, 波数)
            print("第%d场：%s" % (i + 1, r), flush=True)
            time.sleep(2)
    finally:
        g.close()
        print("总计 %.1fs，禁点区拦截 %d 次" % (time.time() - t0, g.拦截数))


if __name__ == "__main__":
    场 = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    波 = int(sys.argv[2]) if len(sys.argv) > 2 else 16
    主(场, 波)
