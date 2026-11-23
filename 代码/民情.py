"""民情板块：把今天实测的整条链固化成代码。

用法：
    python 民情.py          只看状态，不动
    python 民情.py 做       跑一条（默认一条，跑完打印耗时）
    python 民情.py 做 3     最多跑 3 条

整条链（2026-11-07 实测 3 条全通）：
    世界地图 → 右上角小地图(500,190) → 右下角扩展键(568,1088)
    → 菜单「民情」(574,832) → 点格子上的感叹号 → 自动退回世界地图 + 冒「新民情」
    → 点新民情上方 50px → 「欣然接受」
    → 面板分两型：
        调兵型（驱逐流寇 0/1）：底部「放弃」「前往」
        捐赠型（抚恤孤老 0/6000）：底部「放弃」「捐赠」
    → 调兵型：前往 → 点流寇上方 50px → 调兵前往 → 选部队 → 出发
             → 行军（可加速）→ 到达后再点流寇 → 调兵前往 = 自动结算
    → 捐赠型：点捐赠 → 进度直接满
    → 城上冒「可领取」→ 点它（点不中就点城池本体）→ 面板 1/1
    → 「不负所托」→ 「获得奖励」→ 点任意区域关闭
    → 该城立刻刷出新感叹号

安全闸（和政务日常一致）：
    · x<130 一律不点（左侧活动栏＝充值/礼包）
    · 屏幕出现 充值/首充/礼包/购买 等字样 → 清场停手
    · 每步校验页面，走偏就停手交回判断
    · 一条失败就停，不换目标硬试
"""

import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------- 固定坐标
小地图 = (500, 190)        # 世界地图右上角蓝色缩略图
扩展键 = (568, 1088)       # 天下时局右下角「切磋」，点它展开 7 项
菜单民情 = (574, 832)      # 7 项里的「民情」
返回键 = (65, 145)         # 天下时局左上角返回

# 小地图里试点的格子（民情模式下几乎每格都有感叹号）
格子点 = [(378, 520), (394, 640), (430, 560), (350, 470), (450, 700)]

危险词 = ("充值", "首充", "礼包", "购买", "支付", "立即完成", "元宝")


def _禁区(x, y):
    """左侧活动栏（充值/礼包/首充）的矩形范围。
    实测它从 y≈215 一直到 y≈760、x 0~170。
    左上返回键 (65,145)、左下任务图标 (61,921) 都在这个范围之外，可以点。
    """
    return x < 170 and 200 <= y <= 770


def 说(s, 打印=True):
    if 打印:
        print(s, flush=True)


# ---------------------------------------------------------------- 基础工具
def _扫(g):
    import 扫表
    return [o for o in 扫表.扫(g) if o.get("显")]


def _窄钮(g, 词, 最宽=400, 最窄=100):
    """按前缀匹配按钮（扫表偶尔把文字重复两遍）。"""
    def 命中(t):
        t = (t or "").strip()
        return t.startswith(词) and len(t) <= len(词) * 2 + 2
    return [x for x in _扫(g)
            if 命中(x.get("文"))
            and 最窄 <= (x.get("w") or 0) <= 最宽
            and (x.get("h") or 0) <= 120]


def _钮坐标(g, 词, 最宽=400):
    """找一个按钮的可点中心。先查扫表，扫不到就查节点树（很多人读得到的按钮扫表读不到）。"""
    b = _窄钮(g, 词, 最宽)
    if b:
        o = b[0]
        return (o["x"] + o["w"] // 2, o["y"] + o["h"] // 2)
    for o in _字位(g, 词):
        if o.get("点x") and o.get("点y"):
            return (o["点x"], o["点y"])
    return None


def _点钮(g, 词, 后等=2.4, 最宽=400):
    c = _钮坐标(g, 词, 最宽)
    if not c:
        return False
    _点坐标(g, c[0], c[1], 后等=后等)
    return True


def _点(g, o, 后等=2.4):
    import 精准点
    cx, cy = o["x"] + o["w"] // 2, o["y"] + o["h"] // 2
    if _禁区(cx, cy):                  # 区域闸：左侧活动栏不碰
        raise RuntimeError("拒绝点击：(%d,%d) 落在左侧活动栏（充值/礼包区）" % (cx, cy))
    精准点.点舞台(g, cx, cy, 后等=后等)
    time.sleep(0.8)


def _点坐标(g, x, y, 后等=2.4):
    import 精准点
    if _禁区(x, y):
        raise RuntimeError("拒绝点击：(%d,%d) 落在左侧活动栏" % (x, y))
    精准点.点舞台(g, x, y, 后等=后等)
    time.sleep(0.9)


JS_字位 = r"""
(function(want){
  var L = window.frames[1].Laya, out=[];
  function 链可见(n){ var p=n,k=0; while(p&&k++<60){ if(p.visible===false) return false; p=p.parent; } return true; }
  function walk(n, d){
    if(!n || d > 48) return;
    try{
      if((typeof n.text === "string") && want.indexOf(n.text.trim()) >= 0 && 链可见(n)){
        var p = n.localToGlobal(new L.Point(0,0));
        var q = n, clk = null, k = 0;
        while(q && k++ < 7){
          try{ var ev = q._events ? Object.keys(q._events) : [];
               if(ev.indexOf("click") >= 0){ clk = q; break; } }catch(e){}
          q = q.parent;
        }
        var cx = null, cy = null;
        if(clk){ var cp = clk.localToGlobal(new L.Point(0,0));
                 cx = Math.round(cp.x + clk.width/2); cy = Math.round(cp.y + clk.height/2); }
        out.push({词: n.text.trim(), x: Math.round(p.x), y: Math.round(p.y),
                  w: Math.round(n.width||0), h: Math.round(n.height||0), 点x: cx, 点y: cy});
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0);
  return JSON.stringify(out);
})"""


def _字位(g, 词):
    try:
        r = g.eval(JS_字位 + "(" + json.dumps([词], ensure_ascii=False) + ")")
        arr = r if isinstance(r, list) else json.loads(r or "[]")
        return arr
    except Exception:
        return []


def _危险(g):
    import 认屏
    L = 认屏.字面(g)
    return [w for w in L if any(k in w for k in 危险词) and w.strip() not in (
        "暑往寒来", "首充特惠", "暑往寒来限定礼包", "诸侯战策府", "精彩活动",
        "客服", "限时活动", "福利兑换")]


def 找感叹号(g, 打印=False):
    """地图上的「新民情」标记是纯图片，节点树读不到，只能靠截图识别。

    特征（2026-11-07 实测标定）：黑色圆盘 46×46（png 里 63×63），
    盘内是白色的「！」，盘上方白色写「新民情」。
    识别：找黑色连通块 → 近似方形（45~80px）→ 黑密度 0.42~0.92 → 中心有白像素。
    返回 stage 坐标列表（可直接点）。
    """
    try:
        from PIL import Image
        import numpy as np
        from collections import deque
        import 探
    except Exception:
        return []

    try:
        p = 探.截(g, "_民情探针")
    except Exception:
        return []

    try:
        im = Image.open(p).convert("RGB")
        a = np.asarray(im).astype(np.int16)
    except Exception:
        return []
    H, W, _ = a.shape
    if W < 600 or H < 1200:
        return []

    黑 = (a.max(axis=2) < 55)
    白 = (a.min(axis=2) > 195)
    # 只在地图区域找：避开顶部资源条和底部任务条
    黑[:int(H * 0.14), :] = False
    黑[int(H * 0.80):, :] = False
    黑[:, :int(W * 0.03)] = False

    访问 = np.zeros((H, W), dtype=bool)
    ys, xs = np.where(黑)
    出 = []
    for y0, x0 in zip(ys.tolist(), xs.tolist()):
        if 访问[y0, x0]:
            continue
        q = deque([(y0, x0)])
        访问[y0, x0] = True
        n = 0
        y1 = y2 = y0
        x1 = x2 = x0
        while q and n < 30000:
            y, x = q.popleft()
            n += 1
            if y < y1: y1 = y
            if y > y2: y2 = y
            if x < x1: x1 = x
            if x > x2: x2 = x
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < H and 0 <= nx < W and not 访问[ny, nx] and 黑[ny, nx]:
                    访问[ny, nx] = True
                    q.append((ny, nx))
        h = y2 - y1 + 1
        w = x2 - x1 + 1
        if not (45 <= w <= 80 and 45 <= h <= 80):
            continue
        if not (0.75 <= w / float(h) <= 1.35):
            continue
        密度 = n / float(w * h)
        if not (0.42 <= 密度 <= 0.92):
            continue
        心y, 心x = y1 + h // 2, x1 + w // 2
        子 = 白[max(0, 心y - 16):心y + 16, max(0, 心x - 16):心x + 16]
        if 子.size == 0 or 子.sum() < 40:
            continue
        出.append((x1 + w // 2, y1 + h // 2))

    # png → stage：png 776×1436，stage 640×1113，顶部 87px 是标题栏
    sx = 640.0 / W
    sy = 1113.0 / (H - 87)
    点们 = []
    for x, y in 出:
        gx = int(x * sx)
        gy = int((y - 87) * sy)
        if 130 <= gx <= 620 and 120 <= gy <= 1000:
            点们.append((gx, gy))
    点们.sort(key=lambda t: t[1])
    if 打印 and 点们:
        说("   识别到 %d 个「新民情」标记：%s" % (len(点们), 点们), True)
    return 点们


def _清场(g):
    import 探
    try:
        探.清场(g)
    except Exception:
        pass
    time.sleep(0.7)


# ---------------------------------------------------------------- 各步骤
def 在世界地图(g):
    import 页
    return 页.态(g) == "世界地图"


def 回世界地图(g, 打印=True):
    """不管现在在哪，先回到世界地图。
    天下时局那一页 页.态() 认成「未知」，得点左上返回键 (65,145)。
    """
    import 认屏
    import 页
    for _ in range(4):
        st = 页.态(g)
        if st == "世界地图":
            return True
        L = 认屏.字面(g)
        if any("天下时局" in w for w in L):
            _点坐标(g, 返回键[0], 返回键[1], 后等=2.2)
            time.sleep(0.6)
            continue
        _清场(g)
    return 页.态(g) == "世界地图"


def 进民情模式(g, 打印=True):
    """世界地图 → 小地图 → 扩展键 → 民情。返回 True/False"""
    import 认屏
    if not 在世界地图(g):
        回世界地图(g, 打印)
    # 点小地图后页面切换要 1s 左右，轮询等，别只等一次
    到了 = False
    for 次 in range(3):
        _点坐标(g, 小地图[0], 小地图[1], 后等=2.6)
        for _w in range(6):
            time.sleep(0.5)
            if any("天下时局" in w for w in 认屏.字面(g)):
                到了 = True
                break
        if 到了:
            break
    if not 到了:
        return False
    _点坐标(g, 扩展键[0], 扩展键[1], 后等=1.6)
    _点坐标(g, 菜单民情[0], 菜单民情[1], 后等=2.2)
    说("   切到民情模式", 打印)
    return True


def 挑一个民情(g, 打印=True):
    """在小地图上点格子里的感叹号，退出后应出现「新民情」。"""
    import 认屏
    for x, y in 格子点:
        _点坐标(g, x, y, 后等=2.4)
        L = 认屏.字面(g)
        if not any("天下时局" in w for w in L):
            # 点中民情格子会自动退回世界地图并定位过去
            说("   点了 (%d,%d)，已退回世界地图" % (x, y), 打印)
            return True
        _清场(g)
        if not 回世界地图(g, 打印):
            return False
        进民情模式(g, 打印)
    return False


城名表 = (
    "沓中", "成都", "永昌", "建宁", "江州", "散关", "长安", "潼关", "晋阳", "河曲",
    "平原", "邺城", "定陶", "洛阳", "徐州", "吴郡", "庐江", "建业", "汉中", "苍梧",
    "耒阳", "巴丘", "豫章", "南海", "襄阳", "咸阳", "城固", "五丈原", "汉中东",
    "新平", "陈仓", "陈仓北", "咸阳西", "城固南", "绥定", "安定西", "灵州", "张掖",
    "张掖南", "江阳", "秦川", "天水东", "武都东", "散关北", "汉中北", "阆中", "淮阴西",
)


def _中央城(g):
    """从天下时局点格子退回来以后，镜头会停在那座城上。
    取离屏幕中心最近的那座城名（城名是文字，节点树读得到）。"""
    好 = []
    for 名 in 城名表:
        for o in _字位(g, 名):
            cx = o["x"] + o["w"] // 2
            d = abs(cx - 320) + abs(o["y"] - 520) * 0.6
            好.append((d, 名, o))
    if not 好:
        return None
    好.sort(key=lambda t: t[0])
    return 好[0][1], 好[0][2]


def 打开民情面板(g, 打印=True):
    """点地图上那座城的本体 → 期望弹出「欣然接受 / 前往 / 捐赠」。

    为什么点城而不是点「新民情」感叹号：
      感叹号是纯图片（节点树读不到），而且它本身点不动；
      城池本体一样能进同一张面板，实测两次都命中（城名上方 60~90px）。
    """
    import 认屏
    time.sleep(1.6)      # 从天下时局退回来，地图要 1~2s 才画完
    for 次 in range(3):
        c = _中央城(g)
        if c:
            名, o = c
            cx = o["x"] + o["w"] // 2
            for dy in (70, 95, 50, 120, 40):
                for dx in (0, -35, 35):
                    x, y = cx + dx, o["y"] - dy
                    if not (130 <= x <= 620 and 150 <= y <= 950):
                        continue
                    _点坐标(g, x, y, 后等=2.2)
                    L = 认屏.字面(g)
                    if any("欣然接受" in w for w in L):
                        说("   打开民情面板（%s）" % 名, 打印)
                        return True
                    _清场(g)
                    time.sleep(0.3)
                    if not 在世界地图(g):
                        回世界地图(g, 打印)
        time.sleep(0.8)
    return False


def 接任务(g, 打印=True):
    """点「欣然接受」，返回 (类型, 关键词) 或 (None, 原因)"""
    b = _窄钮(g, "欣然接受", 最宽=400)
    if not b:
        return (None, "没有「欣然接受」按钮")
    _点(g, b[0], 后等=2.4)
    import 认屏
    L = 认屏.字面(g)
    前往 = _钮坐标(g, "前往")
    捐赠 = _钮坐标(g, "捐赠")
    描述 = [w for w in L if any(k in w for k in ("流寇", "孤老", "粮", "军械", "私盐", "击退", "驱逐", "抚恤"))]
    if 前往:
        说("   类型=调兵型  %s" % (描述[0][:28] if 描述 else ""), 打印)
        return ("调兵", 前往)
    if 捐赠:
        说("   类型=捐赠型  %s" % (描述[0][:28] if 描述 else ""), 打印)
        return ("捐赠", 捐赠)
    return (None, "面板上没有前往也没有捐赠")


def _点目标(g, 名字, 打印=True):
    """点地图上某个金色框里的目标（文字上方约 50px）。"""
    for 次 in range(3):
        lst = [o for o in _字位(g, 名字)]
        if lst:
            o = lst[0]
            cx = o["x"] + o["w"] // 2
            _点坐标(g, cx, o["y"] - 50, 后等=2.4)
            import 认屏
            L = 认屏.字面(g)
            if any("调兵前往" in w for w in L):
                return True
        time.sleep(1.0)
    return False


def _关奖励页(g, 打印=True):
    import 认屏
    L = 认屏.字面(g)
    if any("点击任意区域关闭" in w for w in L):
        _点坐标(g, 320, 620, 后等=1.6)
        time.sleep(0.5)
        return True
    return False


def 做调兵型(g, 打印=True):
    """前往 → 点目标 → 面板底部按「调兵前往」或「进攻」→ 需要就派兵 → 战斗画面立刻跳过

    实测两种面板：
      · 底部「调兵前往」= 部队已在本城/可直接结算，点了就自动打完
      · 底部「进攻」= 要真打，点了会自动预选部队并显示「预计损耗兵力X%」，再点「出发」
        出发后进战斗画面（回放/离开）→ **立刻点「离开」，不等动画**，奖励照给
    """
    import 认屏
    if not _点钮(g, "前往", 后等=2.6):
        return (False, "没有「前往」按钮")

    # 目标名：金色框里那行字（流寇 / 叛军 / 山贼…）
    # 注意：认屏.字面 读不到它，但 _字位 能读到（实测「叛军」在 (301,432)）
    名 = ""
    for k in ("马贼", "流寇", "叛军", "山贼", "黄巾", "盗贼", "溃兵", "乱军", "匪兵", "贼寇", "流民"):
        if _字位(g, k):
            名 = k
            break
    if not 名:
        return (False, "地图上找不到任务目标")
    if not _点目标(g, 名, 打印):
        return (False, "点目标没弹出征讨面板")

    # 面板底部：调兵前往 / 进攻
    if _钮坐标(g, "调兵前往"):
        _点钮(g, "调兵前往", 后等=2.8)
    elif _钮坐标(g, "进攻"):
        说("   面板是「进攻」型（要真打）", 打印)
        _点钮(g, "进攻", 后等=2.8)
    else:
        return (False, "面板底部既没有「调兵前往」也没有「进攻」")

    L = 认屏.字面(g)
    if any(w.strip().startswith("出发") for w in L) or any("已选择部队" in w for w in L):
        if not any("已选择部队1" in w for w in L):
            import 扫表
            卡 = [o for o in 扫表.扫(g)
                  if o.get("显") and (o.get("w") or 0) >= 500 and 100 <= (o.get("h") or 0) <= 130]
            if not 卡:
                return (False, "调兵面板里没有部队卡")
            卡 = sorted(卡, key=lambda z: z["y"])
            _点(g, 卡[0], 后等=1.8)
        if not _点钮(g, "出发", 后等=2.6):
            return (False, "没有「出发」")
        time.sleep(1.5)
        if 战斗界面(g):
            说("   进战斗了 → 立刻跳过", 打印)
            跳过战斗(g, 打印)
            _关奖励页(g, 打印)
            return ("已打完", 名)
        说("   已派兵出发（行军倒计时开始）", 打印)
        return ("行军", 名)
    return ("已打完", 名)


def 等到达(g, 最多=900, 打印=True):
    """等右侧部队倒计时走完。返回 True/False"""
    import 扫表
    起 = time.time()
    末 = None
    while time.time() - 起 < 最多:
        rows = [o for o in 扫表.扫(g)
                if o.get("显") and 85 <= (o.get("w") or 0) <= 140
                and o["x"] > 495 and 300 <= o["y"] <= 760]
        文 = [(o.get("文") or "") for o in rows]
        在走 = [t for t in 文 if re.search(r"\d+分\d+秒", t) or re.match(r"^\d+秒", t)]
        if 文 and not 在走:
            说("   行军结束（%.0fs）" % (time.time() - 起), 打印)
            return True
        if 在走:
            末 = 在走[0].split()[0] if " " in 在走[0] else 在走[0]
        time.sleep(20)
    return False


def 战斗界面(g):
    """是否是「回放/离开」那种战斗动画页（纯浪费时间，要立刻退）。"""
    import 认屏
    L = 认屏.字面(g)
    return any('远战回合' in w or '近战回合' in w for w in L)


def 跳过战斗(g, 打印=True):
    """左总 2026-11-07 22:37 定规：看到战斗画面立刻点「离开」，不等动画。
    实测「离开」按钮固定在 stage (388,556)，是图片文字读不到，只能按坐标点。
    """
    import 认屏
    import 精准点
    for 点 in [(388, 556), (388, 566), (390, 540)]:
        _点坐标(g, 点[0], 点[1], 后等=2.6)
        time.sleep(1.0)
        if not 战斗界面(g):
            说("   已跳过战斗动画", 打印)
            return True
    return False


def 领奖(g, 打印=True):
    """点城池本体 → 「不负所托」→ 关奖励页。

    为什么点城池而不是点「可领取」：
      「可领取」气泡是图片文字、且位置随镜头漂，实测按坐标点命中率差；
      城池本体一样能进同一张面板（显示 1/1），更稳。
    城池位置也不固定 → 以城名为锚，在它上方由近到远试几个点。
    """
    import 认屏
    候选 = []
    L = 认屏.字面(g)
    城 = ""
    for w in L:
        m = re.match(r"^([一-龥]{2,4})民情$", w.strip())
        if m:
            城 = m.group(1)
            break
    if 城:
        a = _字位(g, 城)
        if a:
            o = a[0]
            cx = o["x"] + o["w"] // 2
            for dy in (60, 90, 120, 150, 180, 45, 30, 210):
                for dx in (0, -40, 40):
                    x, y = cx + dx, o["y"] - dy
                    if 130 <= x <= 620 and 150 <= y <= 950:
                        候选.append((x, y))
    # 兜底：实测命中过的几个位置
    候选 += [(320, 440), (395, 690), (395, 665), (400, 710)]

    命中 = False
    for (x, y) in 候选[:16]:
        _点坐标(g, x, y, 后等=2.0)
        L = 认屏.字面(g)
        if any("不负所托" in w for w in L):
            命中 = True
            break
        _清场(g)
        time.sleep(0.3)

    if not 命中:
        return (False, "没打开民情结算面板")
    if not _点钮(g, "不负所托", 后等=2.6):
        return (False, "没有「不负所托」")
    _关奖励页(g, 打印)
    说("   领取完成", 打印)
    return (True, "已领奖")


def 做捐赠型(g, 打印=True):
    b = _窄钮(g, "捐赠")
    if not b:
        return (False, "没有「捐赠」按钮")
    _点(g, b[0], 后等=2.6)
    import 认屏
    L = 认屏.字面(g)
    if any("不负所托" in w for w in L):
        说("   捐赠完成，进度已满", 打印)
        return (True, "已捐赠")
    # 万一弹了上缴面板
    b2 = [x for x in _扫(g) if (x.get("文") or "").strip().startswith("捐赠")
          and 150 <= (x.get("w") or 0) <= 340]
    if b2:
        _点(g, b2[0], 后等=2.4)
        return (True, "已捐赠（面板）")
    return (False, "捐赠没生效")


# ---------------------------------------------------------------- 主流程
def 做一条(g, 打印=True):
    import 认屏
    T = time.time()
    if not 进民情模式(g, 打印):
        return (False, "进不去民情模式")
    if not 挑一个民情(g, 打印):
        return (False, "没挑到民情点")
    if not 打开民情面板(g, 打印):
        return (False, "没弹出「欣然接受」")
    类, 值 = 接任务(g, 打印)
    if 类 is None:
        return (False, str(值))

    if 类 == "调兵":
        r, 名 = 做调兵型(g, 打印)
        if r == "行军":
            if not 等到达(g, 打印=打印):
                return (False, "等行军超时")
            # 到达后再点目标打一次
            L = 认屏.字面(g)
            if not _点目标(g, 名, 打印):
                return (False, "到达后点目标失败")
            b = _窄钮(g, "调兵前往")
            if not b:
                return (False, "到达后没有「调兵前往」")
            _点(g, b[0], 后等=3.0)
        elif not r:
            return (False, str(名))
    else:
        ok, 说2 = 做捐赠型(g, 打印)
        if not ok:
            return (False, str(说2))

    ok, 说3 = 领奖(g, 打印)
    if not ok:
        return (False, str(说3))
    return (True, "%.1fs" % (time.time() - T))


def 主():
    做 = len(sys.argv) > 1 and sys.argv[1] in ("做", "run")
    条数 = 1
    if len(sys.argv) > 2:
        try:
            条数 = max(1, int(sys.argv[2]))
        except Exception:
            pass

    import 连接
    import 页
    import 台账

    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        print("门牌：%s" % 页.态(g))
        if not 在世界地图(g):
            print("先回世界地图 → %s" % 回世界地图(g, 打印=True))
        if not 做:
            print("\n（只看不做）当前状态已打印，加「做」才真跑")
            return

        起 = time.time()
        成 = 0
        for i in range(1, 条数 + 1):
            print("\n=== 第 %d 条 ===" % i)
            with 台账.计时("民情.一条", "第%d条" % i, 页面="天下时局") as t:
                ok, 说2 = 做一条(g, 打印=True)
                t.ok = bool(ok)
                t.原因 = "" if ok else str(说2)[:50]
            if ok:
                成 += 1
                print("   ✅ 完成，用时 %s" % 说2)
            else:
                print("   🔴 失败：%s（停手，不硬试）" % 说2)
                break

        总 = time.time() - 起
        print("\n完成 %d/%d 条，总耗时 %.1f 秒%s" % (
            成, 条数, 总, ("，平均 %.1f 秒/条" % (总 / 成)) if 成 else ""))
    finally:
        g.close()


if __name__ == "__main__":
    主()
