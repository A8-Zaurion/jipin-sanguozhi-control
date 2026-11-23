# -*- coding: utf-8 -*-
"""执行器.py —— 把决策器选出的任务 id，翻译成真机动作。

设计原则：
    · 每个执行函数签名统一：f(g) -> (成功: bool, 说明: str)
    · 只做「已验证」的动作；没验证过的返回 (False, '未实现')，绝不现场瞎试
    · 所有验收都看**数值/状态变化**，不看「按钮点了没」

注册表在 表 里。新增玩法 = 世界.json 加一条 + 这里加一个函数。
"""
import os
import time

表 = {}


def 注册(玩法id):
    def deco(fn):
        表[玩法id] = fn
        return fn
    return deco


# ─────────────────────────── 领奖 ───────────────────────────

@注册("领奖_封地气泡")
def _领封地气泡(g):
    """封地建筑上的「可领取」。用 建筑.列() 找，不猜坐标。"""
    import 建筑
    import 页
    import 调

    页.到(g, "封地")
    time.sleep(0.8)
    d = 建筑.列(g)
    if not d.get("ok"):
        return (False, "列建筑失败：%s" % d.get("err"))
    可领 = [b for b in (d.get("建筑") or []) if b.get("可领取")]
    if not 可领:
        return (True, "没有可领取的建筑（跳过）")
    好 = 0
    for b in 可领[:3]:
        try:
            ok, r = 建筑.开(g, 坐标=(b.get("x"), b.get("y")))
            if not ok:
                continue
            # ★ 自检修正：建筑.点() 返回的是 **dict**（点字.JS点 的原样返回），
            #   不是 (bool, str)。原来写 `ok2, r2 = 建筑.点(...)` 会在真机直接抛
            #   ValueError（dict 解包成两个值），必须按 dict 判 ok。
            r2 = 建筑.点(g, "可领取")
            if isinstance(r2, dict) and r2.get("ok"):
                好 += 1
                time.sleep(0.6)
                for _ in range(2):
                    import 认屏
                    if any("任意区域" in w for w in 认屏.字面(g)):
                        调.鼠标点(g, 320, 820, 后等=1.0)
                    else:
                        break
        except Exception:
            continue
    return (好 > 0, "领了 %d 个建筑" % 好)


@注册("领奖_章节")
def _领章节(g):
    """领章节任务的「领取」奖励。

    ★ 2026-11-12 16:12 真机 bug：原来只要「点了几次」就报成功，
      结果它连跑 26 次、每次都报「领了 2 处」——那 2 个「领取」根本不是任务奖励
      （或是点不动的残留），按钮一直没消失。
      ⇒ 现在改成**前后对比数量**：点完后「领取」数量必须减少，否则算失败。
    """
    import json
    import time

    import 调
    import 认屏
    import 看页

    def 领取数():
        d = json.loads(g.eval(看页.JS))
        return [o for o in d["节点"]
                if o["vis"] and o["x"] is not None
                and 0 <= o["x"] <= 640 and 0 <= o["y"] <= 1096
                and (o["text"] or "").strip() == "领取"]

    调.鼠标点(g, 307, 935, 后等=2.0)
    time.sleep(0.6)
    前 = 领取数()
    if not 前:
        return (True, "章节没有可领的（跳过）")
    已点 = 0
    for o in 前[:5]:
        调.鼠标点(g, o["x"] + o["w"] // 2, o["y"] + o["h"] // 2, 后等=1.6)
        已点 += 1
        time.sleep(0.5)
        for _ in range(2):
            if any("任意区域" in w for w in 认屏.字面(g)):
                调.鼠标点(g, 320, 820, 后等=1.0)
            else:
                break
    后 = 领取数()
    if len(后) < len(前):
        return (True, "领到 %d 处（剩 %d）" % (len(前) - len(后), len(后)))
    # 数量没变 = 这些「领取」点不动，不是真奖励
    return (False, "点了 %d 个「领取」但一个都没消失（剩 %d），判据失效" % (已点, len(后)))


# ─────────────────────────── 封地 ───────────────────────────

@注册("封地_升级")
def _封地升级(g):
    """升一级 + 加速完工。注意：加速用 建设.加速一次()，不是 建筑.确认升级()。"""
    import 建筑
    import 建设
    import 页

    页.到(g, "封地")
    time.sleep(0.8)
    q = 建筑.队列(g)
    if q[0] and len(q[0]) >= q[1]:
        # 队列满，先加速清位
        for 名 in list(q[0])[:2]:
            建设.加速一次(g, 名)
        q = 建筑.队列(g)
        if q[0] and len(q[0]) >= q[1]:
            return (False, "队列满且加速没清掉：%s" % (q,))
    r = 建筑.升级全部(g, 最多=1, 连败上限=1)
    if not r[0]:
        return (False, "没有可升级建筑")
    名 = r[1][0]
    # 加速到完工
    for _ in range(10):
        q = 建筑.队列(g)
        if not any(名.split()[0] in (x or "") for x in (q[0] or [])):
            break
        建设.加速一次(g, 名.split()[0])
        time.sleep(0.3)
    return (True, "升级 %s" % 名)


# ─────────────────────────── 政务 ───────────────────────────

@注册("政务_支援")
def _政务支援(g):
    """零战斗政务：接受 → 前往 → 捐赠 → 交付。全流程已在 16:4x 验证。

    ★ 用子进程调 政务流水线.py，而不是 import —— 那个脚本是「脚本」不是「模块」，
      import 会把它的模块级初始化（起服务、标定坐标）全部再跑一遍，既慢又容易打架。
    """
    import subprocess
    import sys

    脚本 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "政务流水线.py")
    try:
        p = subprocess.run([sys.executable, "-u", 脚本, "1"],
                           capture_output=True, text=True, timeout=240,
                           encoding="utf-8", errors="replace")
        输出 = (p.stdout or "") + (p.stderr or "")
        if "✅ 交付完成" in 输出:
            return (True, "政务支援完成")
        if "没有捐献类任务" in 输出:
            return (True, "没有捐献类任务（跳过）")
        return (False, "政务流水线失败：%s" % 输出.strip().splitlines()[-1:])
    except Exception as e:
        return (False, "政务流水线异常：%s" % e)


# ─────────────────────────── 异族 ───────────────────────────

@注册("异族_简单")
def _异族(g):
    """讨伐异族据点（11~12 波那种）。全流程 2026-11-11 真机验证过。

    ★ 三条今天用血换来的判据，别改：
      ① 找「入侵」图标：**不能按宽度过滤**（文字节点只有 30×16，imgPanel 才是 76×106）；
         也不能只看屏内 —— 标签经常在屏幕边缘外，要按它的 y 反推拖图距离。
      ② 「进攻」按钮有多颗，必须按 y 取**最下面**那颗（面板里那颗）。
      ③ 战斗**自动打**，不需要点「下一战」；一波打完会浮出「离开」按钮 **(299,545)**，
         点它 = 结束整场。判断进度只看「累计击败 x/y」，不要用时间判断。
    """
    import json
    import 认屏
    import 调
    import 看页
    import 地图
    import time as _t

    def 扫(k, 宽=70, 屏内=True):
        d = json.loads(g.eval(看页.JS))
        out = []
        for n in d["节点"]:
            if n["x"] is None or k not in (n["text"] or "") or (n["w"] or 0) < 宽:
                continue
            if 屏内 and not (n["vis"] and 0 <= n["x"] <= 640 and 0 <= n["y"] <= 1096):
                continue
            out.append(n)
        return out

    def 字():
        return {w.strip() for w in 认屏.字面(g) if w.strip()}

    # 1) 找入侵图标（屏外就朝它拖）
    图标 = None
    for i in range(4):
        all_ = 扫("入侵", 屏内=False)
        屏内 = [n for n in all_ if n["vis"] and 0 <= n["x"] <= 640 and 0 <= n["y"] <= 1096]
        if 屏内:
            图标 = sorted(屏内, key=lambda n: n["y"])[0]
            break
        if not all_:
            break
        n = all_[0]
        dy = max(-400, min(400, 400 - n["y"]))
        地图.拖(g, 0, dy)
        _t.sleep(0.8)
    if not 图标:
        return (False, "视野内外都没有入侵据点")

    调.鼠标点(g, 图标["x"] + 8, 图标["y"] + 8, 后等=2.0)
    _t.sleep(0.5)
    if "异族入侵" not in "".join(字()):
        return (False, "没弹出异族入侵面板")

    # 2) 进攻（取 y 最大的那颗）
    q = sorted([n for n in 扫("进攻", 20) if n["vis"]],
               key=lambda n: -n["y"])
    if not q:
        return (False, "面板里没有进攻按钮")
    调.鼠标点(g, q[0]["x"] + q[0]["w"] // 2, q[0]["y"] + q[0]["h"] // 2, 后等=2.6)
    _t.sleep(1.0)

    # 3) 部队在不在本城
    W = 字()
    if any("本城没有部队" in w for w in W):
        return (False, "本城没有部队，需要先调兵（3~13 分钟），本次跳过")
    if "出发" not in W:
        return (False, "没到部队面板")

    b = sorted([n for n in 扫("出发", 0) if n["vis"]], key=lambda n: -n["y"])
    if not b:
        return (False, "没有出发按钮")
    调.鼠标点(g, b[0]["x"] + b[0]["w"] // 2, b[0]["y"] + b[0]["h"] // 2, 后等=2.0)
    _t.sleep(1.0)
    if 认屏.认(g) not in ("武将详情",):
        return (False, "出发后没进战斗（%s）" % 认屏.认(g))

    # 4) 等战斗：只看「累计击败 x/y」，满则结束
    最后 = ""
    停滞 = 0
    截止 = _t.time() + 300          # 最多 5 分钟（16 波约 4 分钟）
    满 = False
    while _t.time() < 截止:
        W = 字()
        p = [w for w in W if w.startswith("累计击败")]
        现 = p[0] if p else ""
        if 现 and 现 != 最后:
            最后 = 现
            停滞 = 0
        else:
            停滞 += 3
        if 现 and "/" in 现:
            a, bb = 现.split("：")[-1].split("/")
            if a.strip() == bb.strip():
                满 = True
                _t.sleep(2.5)
                break
        if 停滞 >= 60:
            break
        _t.sleep(3)

    # 5) 战斗结束的「离开」在正中 (299,545)，是图片不是文字
    if 认屏.认(g) == "武将详情":
        调.鼠标点(g, 299, 545, 后等=2.6)
        _t.sleep(1.2)

    # 6) 领奖
    if "可领取" in 字():
        y = [n for n in 扫("可领取", 0) if n["vis"]]
        if y:
            调.鼠标点(g, y[0]["x"] + y[0]["w"] // 2, y[0]["y"] + y[0]["h"] // 2, 后等=2.2)
            _t.sleep(0.8)
            for _ in range(3):
                if any("任意区域" in w for w in 字()):
                    调.鼠标点(g, 320, 820, 后等=1.1)
                else:
                    break
        return (True, "讨伐完成并领奖（%s）" % 最后)
    return (满, "讨伐结束（%s）但没看到可领取" % 最后)


# ─────────────────────────── 未实现 ───────────────────────────

def 执行(g, 玩法id):
    fn = 表.get(玩法id)
    if not fn:
        return (False, "未实现：%s（世界模型里有，执行器还没接）" % 玩法id)
    try:
        return fn(g)
    except Exception as e:
        return (False, "异常：%s" % e)


def 已实现():
    return sorted(表.keys())


if __name__ == "__main__":
    print("已实现的执行器：")
    for k in 已实现():
        print("  ·", k)
