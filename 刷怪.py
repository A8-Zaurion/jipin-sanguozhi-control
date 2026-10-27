# -*- coding: utf-8 -*-
"""
刷怪.py —— 挂机刷民情/野怪（左总 2026-10-27 15:20）

规则（写死）
  ✔ 只打「金色感叹号标记」（民情/野怪），标记在 y 125~575 范围内才算
  ✘ 地图底部那条「国家 xxx：…」聊天滚动条（y≈600~640）**永不点**
  ✘ 战斗界面只点「下一战」(372,673)，绝不碰右下聊天图标
  ✘ 点完盯一眼是否弹出面板，没弹就算空点，跳过，不反复戳

循环：每 4 秒扫一次标记 → 有就打 → 没有等 → 到时间自动收工

用法
  python 刷怪.py 600        # 刷 10 分钟
  python 刷怪.py 600 2      # 每场只打 2 波（试跑）
"""
import io
import sys
import time

import numpy as np
from PIL import Image

from 连接 import Game, 聊天条禁区
import 找标记 as 标记模块
import 找按钮

下一战 = (380, 705)         # 2026-10-27 重标：旧值 (372,673) 会压到「聊天」图标上
加速 = (328, 705)           # x2，与下一战同一行
标记y范围 = (125, 575)      # 聊天条在 645~702 区间浮动，标记区上限 575 远在上方
标准 = (804, 1464)


def 取图(g, q=72):
    """⚠ 不缩放。坐标一律按 物理÷2（dpr=2）换算。
    缩放到固定 804×1464 看着"统一"，实际窗口每次差几像素就会让 y=700 附近偏 ~10 CSS 像素 → 点空。"""
    raw = g.截图(fmt="jpeg", quality=q)
    return np.asarray(Image.open(io.BytesIO(raw)).convert("RGB"))


def 找标记(a):
    标, _ = 标记模块.find_gold_badges(Image.fromarray(a))
    出 = []
    for d in 标:
        cy = d["py"] // 2
        if not (标记y范围[0] <= cy <= 标记y范围[1]):
            continue
        出.append((d["px"] // 2, cy, d["n"]))
    出.sort(key=lambda c: -c[2])
    return 出


def 回世界(g, 最多次=8):
    """退回到世界地图。判据：底部「国家 …」聊天条出现。
    循环试四种"退出"手段（实测这四种覆盖了目前见过的所有界面）：
      (31,131) 左上返回 / (24,170) 弹窗关闭X / (41,703) 底栏第一个（切回世界）/ (200,280) 点空白关框
    """
    动作 = [(31, 131), (24, 170), (41, 703), (200, 280)]
    for i in range(最多次):
        if 找聊天条(取图(g)):
            return True
        x, y = 动作[i % len(动作)]
        g.tap(x, y, hold_ms=100, 后等=1.3)
    return bool(找聊天条(取图(g)))


def 找民情(a):
    """定位地图上的「民情」标记，返回 [(点击x, 点击y, 标签像素数), ...]

    锚点用**红色「民情」标签**（最稳），不用金环：
      标签实测 物理 52×32（长宽比 1.6 —— 早期按 1.8 过滤，所以一个都找不到）
      金环在标签正上方，点击点 = 标签中心 y - 30 CSS
    左总 15:48 明确：**民情标记要拖一下地图才会刷出来**，不拖常常是 0 个。
    """
    R = a[:, :, 0].astype(np.int16)
    G = a[:, :, 1].astype(np.int16)
    B = a[:, :, 2].astype(np.int16)
    红 = (R > 120) & (G < 110) & (B < 110) & ((R - G) > 45)
    出 = []
    for x0, y0, x1, y1, n in 找按钮.连通块(红, 最小点=30):
        bw, bh = x1 - x0, y1 - y0
        if not (40 <= bw <= 140 and 20 <= bh <= 60):
            continue
        if not (1.2 <= bw / float(bh) <= 4.5):
            continue
        块 = a[y0:y1, x0:x1]
        白 = int(((块[:, :, 0] > 185) & (块[:, :, 1] > 185) & (块[:, :, 2] > 175)).sum())
        if 白 < 12:                       # 「民情」两个字是白的
            continue
        cx, cy = (x0 + x1) // 4, (y0 + y1) // 4
        cy点 = cy - 30                    # 金环在标签上方
        if not (标记y范围[0] <= cy点 <= 标记y范围[1]):
            continue
        出.append((cx, cy点, int(n)))
    出.sort(key=lambda c: c[2], reverse=True)
    return 出


def 找聊天条(a):
    """运行时定位底部聊天条，返回 CSS (y0, y1)；找不到返回 None。

    为什么不用固定 y：实测同一账号两种界面下聊天条位置差 35 个 CSS 像素
    （旧图 645~665，今天 687~695），底部是否显示「任务/更多」那行会让整块上移。
    依据：聊天条左侧那块红色「国家」标签，颜色饱和度高、位置跟着条走。
    """
    R = a[:, :, 0].astype(np.int16)
    G = a[:, :, 1].astype(np.int16)
    B = a[:, :, 2].astype(np.int16)
    h, w = R.shape
    y_起 = int(h * 0.70)
    红 = (R > 110) & ((R - G) > 55) & ((R - B) > 35)
    段 = 红[y_起:, int(w * 0.25):int(w * 0.38)]      # 标签大致在这一列区间
    行 = np.where(段.sum(axis=1) > 8)[0]
    if len(行) == 0:
        return None
    y0 = y_起 + int(行.min())
    y1 = y_起 + int(行.max())
    if (y1 - y0) < 8 or (y1 - y0) > 80:              # 太窄=噪点，太宽=认错东西
        return None
    return (int((y0 - 12) // 2), int((y1 + 12) // 2))   # 上下各放宽 6 CSS 像素


def 找金宽条(a, y范围, x范围=(60, 330), 最小宽=180, 最大宽=300,
             最小高=55, 最大高=110):
    """在给定 y 带里找「出征类金色宽条」，返回 CSS 中心或 None。

    白名单的依据（2026-10-27 六张实测图，别凭感觉改区间）：
      民情入口「进攻」 CSS(201,553) 228×76   ← 允许
      出征确认「出发」 CSS(201,616) 228×80   ← 允许
      福利兑换「充值」 CSS(206,577) 240×76   ← **必须挡掉**，y=577 落在两条带之间
      民情3 两个 176×76（宽<180）、马贼 204×48（高<55）、出兵 804×796 ← 几何上已排除
    """
    块 = 找按钮.连通块(找按钮.金色掩码(a))
    候选 = []
    for x0, y0, x1, y1, n in 块:
        bw, bh = x1 - x0, y1 - y0
        if not (最小宽 <= bw <= 最大宽 and 最小高 <= bh <= 最大高):
            continue
        cx, cy = (x0 + x1) // 4, (y0 + y1) // 4
        if not (x范围[0] <= cx <= x范围[1]):
            continue
        if not (y范围[0] <= cy <= y范围[1]):
            continue
        候选.append((cx, cy, n))
    if not 候选:
        return None
    候选.sort(key=lambda c: -c[2])
    return 候选[0][0], 候选[0][1]


def 找进攻按钮(a):
    """民情/野怪入口面板的「进攻」，实测 CSS(201,553)。577 的「充值」不在带内。"""
    return 找金宽条(a, (535, 572))


def 找出发按钮(a):
    """出征确认面板的「出发」，实测 CSS(201,616)。认不到就 None，绝不盲点。"""
    return 找金宽条(a, (585, 650))


def 认界面(im):
    """用界面库指纹认当前画面，返回 (名字, 相似度)"""
    try:
        import 界面库
        r, 分, _ = 界面库.认记录(im)
        return ((r or {}).get("名"), 分)
    except Exception:
        return (None, 0.0)


def 打一场(g, 波数=16):
    a = 取图(g)
    标 = 找标记(a)
    if not 标:
        return "无标记"
    # 扫图阶段才开禁点区：聊天条按运行时检测的位置封，检测不到才用兜底常量
    带 = 找聊天条(a) or 聊天条禁区[0]
    g.禁点区 = [带]
    试过 = []
    try:
        for x, y, _ in 标[:3]:
            g.连点([(x, y, 1700)], hold_ms=26, 间隔_ms=45)
            a2 = 取图(g)
            if 亮度差(a, a2) < 8:
                试过.append("(%d,%d)点了没反应" % (x, y))
                continue
            # 指纹核验：认出民情才继续，认不出就退回，绝不硬点金按钮
            名, 分 = 认界面(Image.fromarray(a2))
            攻 = 找进攻按钮(a2)
            if not ((名 and "民情" in 名 and 分 >= 0.90) or 攻):
                试过.append("(%d,%d)是「%s」%.2f 不是民情" % (x, y, 名 or "未知", 分))
                g.tap(31, 131, hold_ms=45, 后等=0.9)      # 退回去，试下一个
                continue
            if not 攻:
                return "认出民情但没找到「进攻」(名=%s %.2f)" % (名, 分)
            g.连点([(攻[0], 攻[1], 2200)], hold_ms=26, 间隔_ms=45)
            # 出征确认面板 → 找「出发」
            a3 = 取图(g)
            出发 = 找出发按钮(a3)
            if not 出发:
                return "没找到「出发」按钮（不盲点）"
            if g.连点([(出发[0], 出发[1], 2600)], hold_ms=26, 间隔_ms=45) == 0:
                return "「出发」(y=%d) 落在禁点区，已否决" % 出发[1]
            g.连点([(加速[0], 加速[1], 550)], hold_ms=26, 间隔_ms=45)
            for _ in range(波数):
                g.连点([(下一战[0], 下一战[1], 4500)], hold_ms=26, 间隔_ms=45)
            break
        else:
            return "候选都不是民情：" + "；".join(试过)
    finally:
        g.禁点区 = []
    # 关结算弹窗
    for _ in range(3):
        a4 = 取图(g)
        if 弹窗度(a4) < 1.6:
            break
        g.连点([(200, 300, 900)], hold_ms=26, 间隔_ms=45)
    return "打完（标记 %d,%d → 进攻 %d,%d → 出发 %d,%d）" % (
        x, y, 攻[0], 攻[1], 出发[0], 出发[1])


def 亮度差(a, b):
    return abs(float(a.mean()) - float(b.mean()))


def 弹窗度(a):
    g = np.asarray(Image.fromarray(a).convert("L").resize((100, 182)),
                   dtype=np.float32)
    块 = [g[:14, :20], g[:14, -20:], g[-14:, :20], g[-14:, -20:]]
    四 = float(np.mean([b.mean() for b in 块]))
    全 = float(g.mean())
    return 四 / 全 if 全 > 1e-6 else 0.0


def 主(时长=600, 波数=16):
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    t0 = time.time()
    场 = 0
    try:
        while time.time() - t0 < 时长:
            r = 打一场(g, 波数)
            if r.startswith("打完"):
                场 += 1
                print("[%s] 第%d场 %s" % (time.strftime("%H:%M:%S"), 场, r), flush=True)
            elif r == "无标记":
                time.sleep(4)
            else:
                print("[%s] %s" % (time.strftime("%H:%M:%S"), r), flush=True)
                time.sleep(3)
    finally:
        g.close()
        print("刷怪结束：%d 场，%.1f 分钟，禁点区拦截 %d 次"
              % (场, (time.time() - t0) / 60, g.拦截数))


if __name__ == "__main__":
    主(int(sys.argv[1]) if len(sys.argv) > 1 else 600,
       int(sys.argv[2]) if len(sys.argv) > 2 else 16)
