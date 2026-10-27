# -*- coding: utf-8 -*-
"""
套路.py —— 指纹绑定的固定流程引擎（左总 2026-10-27 15:30）

思路（左总原话：相似的东西就固定化，快速点击快速跑；256 灰度指纹要用足）
  1. 见过一次、确认能跑通的界面 → 把「一串坐标 + 每步等待」记成固定流程
  2. 流程**绑定那一步的指纹**：跑之前截一张图算指纹，匹配度 ≥0.96 才执行
     → 界面变了/坐标过期时指纹对不上，直接不跑，不会像旧版那样盲点误点
  3. 匹配上就一次性连点到底（中间不截图、不停顿），单步约 100ms
  4. 全程只截 1 张图（开头匹配用），比逐步截图省 10 倍时间

⚠ 旧版里写死的 出兵打城/打民情/领任务奖励/武将喂书/领在线好礼/爵位激活
  坐标全部过期（封地 688→712、民情 548→553、出发 615→616，窗口还变成 838×1484），
  照跑会点到别的东西，已整体删除。要恢复就用本引擎重新录一遍。

数据存在 记忆/界面库.jsonl（与界面识别共用，int8 压缩）
  {"名":..., "q":int8指纹, "步骤":[[x,y,等ms],...], "次数":N}

用法
  python 套路.py 记 <名> --步骤 "223,623:1300 350,454:1000"
  python 套路.py 跑 <名>
  python 套路.py 自动
  python 套路.py 列表
"""
import sys
import time

空白 = (200, 280)          # 通用"点击任意区域关闭"落点（安全区）


def 截图存(g, 名):
    open("截图/%s.jpg" % 名, "wb").write(g.截图(fmt="jpeg", quality=85))
    return "截图/%s.jpg" % 名


def 关弹窗(g, 次数=3, 等=260):
    g.连点([(空白[0], 空白[1], 等)] * 次数, hold_ms=24, 间隔_ms=40)


def _取图(g, q=78):
    import io
    from PIL import Image
    return Image.open(io.BytesIO(g.截图(fmt="jpeg", quality=q))).convert("RGB")


# ============ 记 / 跑 ============

def 记流程(g, 名, 步骤, 覆盖=True):
    """步骤 = [[x, y, 等待ms], ...]；绑定当前画面的指纹"""
    import 界面库
    界面库.学(名, 动作="流程", im=_取图(g), 追加=not 覆盖, 步骤=步骤)
    return "已记流程「%s」%d 步" % (名, len(步骤))


def 跑流程(g, 名=None, 阈值=0.96):
    """截 1 张图 → 认界面 → 命中且有步骤就一次性连点到底。
    返回 (界面名, 相似度, 实际执行步数)；没命中返回 (None, 分数, 0)"""
    import 界面库
    记录, 分, _ = 界面库.认记录(_取图(g))
    if not 记录 or 分 < 阈值:
        return None, 分, 0
    if 名 and 记录.get("名") != 名:
        return None, 分, 0
    步骤 = 记录.get("步骤") or []
    if not 步骤:
        return 记录.get("名"), 分, 0
    g.连点([tuple(s) for s in 步骤], hold_ms=26, 间隔_ms=45)
    return 记录.get("名"), 分, len(步骤)


def 自动(g, 阈值=0.96):
    """当前界面有套路就跑；只报结果，不分析画面内容"""
    t0 = time.time()
    名, 分, 步 = 跑流程(g, None, 阈值)
    if 步:
        return "跑了「%s」%.3f %d步 %.1fs" % (名, 分, 步, time.time() - t0)
    if 名:
        return "认出「%s」%.3f 但没有流程" % (名, 分)
    return "无匹配（最高 %.3f）" % 分


def 连跑(g, 名, 轮=3, 阈值=0.96, 间隔=0.6):
    """同一流程连跑多轮（比如奖励能连领），每轮重新认一次界面"""
    结果 = []
    for i in range(轮):
        名2, 分, 步 = 跑流程(g, 名, 阈值)
        if not 步:
            break
        结果.append("R%d:%d步" % (i + 1, 步))
        time.sleep(间隔)
    return " ".join(结果) if 结果 else "没匹配到「%s」" % 名


# ============ 命令行 ============

def _解析步骤(s):
    """支持 "223,623:1300 350,454:1000" 或 "223 623 1300 350 454 1000" """
    出 = []
    for part in s.split():
        if ":" in part and "," in part:
            xy, 等 = part.split(":")
            x, y = xy.split(",")
            出.append([int(x), int(y), int(等)])
    if 出:
        return 出
    nums = [int(v) for v in s.replace(":", " ").replace(",", " ").split()]
    for i in range(0, len(nums) - 2, 3):
        出.append([nums[i], nums[i + 1], nums[i + 2]])
    return 出


if __name__ == "__main__":
    import 界面库
    if len(sys.argv) < 2 or sys.argv[1] == "列表":
        n = 0
        for r in 界面库.载库():
            if r.get("步骤"):
                n += 1
                print("  %-16s %d步 次数%d" % (r["名"], len(r["步骤"]),
                                              r.get("次数", 0)))
        print("共 %d 条流程" % n)
        sys.exit(0)

    from 连接 import Game
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        cmd = sys.argv[1]
        if cmd == "记" and len(sys.argv) >= 3:
            步 = []
            if "--步骤" in sys.argv:
                步 = _解析步骤(sys.argv[sys.argv.index("--步骤") + 1])
            print(记流程(g, sys.argv[2], 步))
        elif cmd == "跑" and len(sys.argv) >= 3:
            print(跑流程(g, sys.argv[2]))
        elif cmd == "自动":
            print(自动(g))
        else:
            print(__doc__)
    finally:
        g.close()
