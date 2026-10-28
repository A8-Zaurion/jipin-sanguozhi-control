# -*- coding: utf-8 -*-
"""
任务.py —— 任务脚本化：一条命令跑完一整套（左总 2026-10-28 第五优先级）

要解决的浪费：
  以前「点官邸 → 点升级 → 点前往 → 启动升级」是四次命令，每次都要
  认屏 + 找控件 + 校验，外面还要等我一句回报。开销全摊在问答间隔上。

现在的结构（三层，谁也不越级）：
    原子层  点字.点 / 点字.点坐标      —— 一次点击 + 双层校验
    会话层  跑(g)                      —— 认屏、点击、记账，全在内部循环
    任务层  清扫 / 做任务 / 领奖励 / 升级建筑 / 日常

一条命令进来，里面循环几十次，只有结果出来。中途任何一步失败就停，
把「卡在哪、为什么」原样带回来 —— 不硬试、不假装成功。

用法
    python 任务.py 看                     # 只认屏，不点
    python 任务.py 清扫                   # 把当前页能领/能确定的都点掉
    python 任务.py 领奖
    python 任务.py 做任务
    python 任务.py 升级 铸币厂 --干跑      # 只报告"会点哪里"，不真点
    python 任务.py 日常
"""
import json
import sys
import time

# ---------------- 关键词表（改这里就能改行为） ----------------
关弹词 = ("关闭", "取消", "知道了", "再想想", "返回")
收益词 = ("一键领取", "领取奖励", "领取", "收获", "开采")
# 「前往」不放进默认推进词：它只是导航，进去之后要干什么并不知道，
# 点开→发现没事可做→点关闭→再点开，就是左总看到的"乱点"。
# 只有调用方明确 允许跳页=True 时才点它。
跳页词 = ("前往", "继续挑战", "跳过")
推进词 = ("接受任务", "交付任务", "交付", "提交")

# 危险词：任何页面上出现就停止一切点击（充值/支付）
危险词 = ("充值", "微信支付", "立即购买", "确认购买", "元宝不足", "余额不足", "去充值")


class 跑:
    """一次任务会话。认屏、点击、记账全在内部，外面只拿结果。"""

    def __init__(self, g, 打印=True, 上屏=True):
        self.g = g
        self.打印 = 打印
        self.上屏 = 上屏
        self.步数 = 0
        self.点了 = []
        self.失败 = []
        self._字 = None
        self._页 = None

    # ---------- 读 ----------
    def 刷新(self):
        import 认屏
        self._字 = 认屏.字面(self.g)
        self._页 = 认屏.认集(self._字)
        return self._页

    def 页(self):
        if self._页 is None:
            self.刷新()
        return self._页

    def 字(self):
        if self._字 is None:
            self.刷新()
        return set(self._字)

    def 有(self, 词):
        """界面上有没有这个字（且可点）。

        先查本地字集（0 成本），确认出现过才去问游戏拿坐标 ——
        清扫一轮要判十几次，全走 eval 的话每轮白烧 200ms。
        """
        if self.有危险():
            return False
        if not any(词 in x for x in self.字()):
            return False
        import 点字
        return bool(点字.找(self.g, 词).get("ok"))

    def 有危险(self):
        k = self.字()
        if any(w in x for x in k for w in 危险词):
            self.说("⛔ 危险页（充值/支付），停止所有点击")
            return True
        return False

    # ---------- 写 ----------
    def 说(self, 文本):
        if self.打印:
            print("   " + 文本, flush=True)
        if self.上屏:
            try:
                self.g.日志(文本)          # 常驻进程 → 实时进度终端
            except Exception:
                pass

    def 点(self, 词, 必须=True, **kw):
        """点一个字（含双层校验）。返回成功与否，自动记账。"""
        import 点字
        if self.有危险():
            self.失败.append((词, "危险页"))
            return False
        ok, d = 点字.点(self.g, 词, **kw)
        self.步数 += 1
        if ok:
            self.点了.append(词)
            self.说("✓ 点「%s」 %s" % (词, d.get("校验", "")))
            self._页 = None
            self._字 = None
        else:
            因 = d.get("原因") or d.get("err") or "未知"
            self.失败.append((词, 因))
            if 必须:
                self.说("✗ 点「%s」失败：%s" % (词, 因))
        return ok

    def 点坐标(self, x, y, 说明="", **kw):
        import 点字
        ok, d = 点字.点坐标(self.g, x, y, **kw)
        self.步数 += 1
        if ok:
            self.点了.append(说明 or "坐标(%d,%d)" % (x, y))
            self.说("✓ 点 %s %s" % (说明 or "(%.0f,%.0f)" % (x, y), d.get("校验", "")))
            self._页 = None
            self._字 = None
        else:
            self.失败.append((说明 or "坐标", d.get("原因") or d.get("校验")))
            self.说("✗ 点 %s 失败：%s" % (说明 or "(%.0f,%.0f)" % (x, y), d.get("校验")))
        return ok

    def 安全确定(self):
        """点「确定」前先看一眼有没有「元宝」：有就不点，交给人工。"""
        if not self.有("确定"):
            return False
        if any("元宝" in x for x in self.字()):
            self.说("⚠ 界面上有「元宝」，不点确定（防花元宝）")
            return False
        return self.点("确定")

    def 等页(self, 页名, 超时=4.0, 间隔=0.06):
        """等到进入某个页面（认屏轮询，不是固定 sleep）"""
        t0 = time.time()
        while time.time() - t0 < 超时:
            if self.刷新() == 页名:
                return True
            time.sleep(间隔)
        return False

    def 结果(self):
        return {"页面": self._页, "步数": self.步数,
                "已点": self.点了, "失败": self.失败}


# ---------------- 区域定位（给纯绘图的按钮用） ----------------
JS_区域可点 = r"""
(function(x0, y0, x1, y1){
  var L = window.frames[1].Laya, P = L.Point, out = [], n = 0;
  function 有事件(x){ try { return !!((x._events && Object.keys(x._events).length) || x.clickHandler); } catch(e){ return false; } }
  function walk(nd, d){
    if (!nd || d > 40 || n > 20000) return;
    if (nd.visible === false || nd.alpha === 0) return;
    n++;
    var w = nd.width || 0, h = nd.height || 0;
    // 只要"会吃点击、尺寸像控件"的：跳过全屏底板和 0 尺寸的抽象节点
    if (nd.mouseEnabled !== false && 有事件(nd) && w > 8 && h > 8 && w < 430 && h < 280){
      try {
        var a = nd.localToGlobal(new P(0,0)), b = nd.localToGlobal(new P(w,h));
        var ax = Math.min(a.x,b.x), ay = Math.min(a.y,b.y);
        var bx = Math.max(a.x,b.x), by = Math.max(a.y,b.y);
        if (bx >= x0 && ax <= x1 && by >= y0 && ay <= y1){
          out.push({t: (typeof nd.text === "string" ? nd.text.slice(0,16) : ""),
                    lb: (typeof nd.label === "string" ? nd.label.slice(0,16) : ""),
                    sk: (function(){try{return (nd.skin||"").slice(-20);}catch(e){return "";}})(),
                    cls: ((nd.constructor && nd.constructor.name) || "?").slice(0,10),
                    x0: Math.round(ax), y0: Math.round(ay),
                    x1: Math.round(bx), y1: Math.round(by),
                    w: Math.round(w), h: Math.round(h), d: d});
        }
      } catch(e){}
    }
    var ch = nd._childs || nd.children;
    if (ch) for (var i = 0; i < ch.length; i++) walk(ch[i], d + 1);
  }
  walk(L.stage, 0);
  return JSON.stringify({扫过: n, hits: out});
})()
"""


def 区域可点(g, 框):
    """在舞台矩形里找所有"有事件的控件"，去重后按 x 再按 y 排序。

    去重规则：中心相距 8px 以内视为同一个，留尺寸最小的那个（最贴近实际按钮）。
    """
    x0, y0, x1, y1 = [int(v) for v in 框]
    raw = g.eval("(%s)(%d,%d,%d,%d)" % (JS_区域可点.strip(), x0, y0, x1, y1))
    if not raw:
        return []
    try:
        hits = json.loads(raw).get("hits", [])
    except Exception:
        return []
    出 = []
    for h in sorted(hits, key=lambda a: a["w"] * a["h"]):
        cx, cy = (h["x0"] + h["x1"]) / 2.0, (h["y0"] + h["y1"]) / 2.0
        if any(abs(cx - o["cx"]) < 8 and abs(cy - o["cy"]) < 8 for o in 出):
            continue
        h["cx"], h["cy"] = round(cx, 1), round(cy, 1)
        h["名"] = h["t"] or h["lb"] or h["sk"] or "-"
        出.append(h)
    出.sort(key=lambda a: (a["cx"], a["cy"]))
    return 出


# ---------------- 任务层 ----------------
def 清扫(s, 最多=30, 每词上限=3, 允许跳页=False):
    """把当前页能点的「领取/确定/接受任务/前往」全部点掉。

    顺序有讲究：先关弹窗（否则挡住下面），再收收益，最后才做会跳页的推进项。
    同一个词在同一屏点超过 每词上限 次就跳过 —— 防死循环（点了不动的情况）。
    """
    计 = {"领取": 0, "推进": 0, "关弹": 0}
    次 = {}
    for i in range(最多):
        if s.有危险():
            break
        页 = s.页()
        动过 = False
        # 1) 关弹窗（只关不确认，避免误触消耗）
        for 词 in ("关闭", "取消", "知道了", "再想想"):
            if s.有(词):
                if s.点(词):
                    计["关弹"] += 1
                    动过 = True
                    break
        if 动过:
            continue
        # 2) 收益
        for 词 in 收益词:
            if s.有(词):
                键 = (页, 词)
                if 次.get(键, 0) >= 每词上限:
                    continue
                次[键] = 次.get(键, 0) + 1
                if s.点(词, 验证=True):
                    计["领取"] += 1
                    动过 = True
                    break
        if 动过:
            continue
        # 3) 安全确定（有元宝就不点）
        if s.安全确定():
            计["确定"] = 计.get("确定", 0) + 1
            continue
        # 4) 推进（不跳页的真收益动作：接受/交付）
        for 词 in 推进词:
            if s.有(词):
                键 = (页, 词)
                if 次.get(键, 0) >= 每词上限:
                    continue
                次[键] = 次.get(键, 0) + 1
                if s.点(词, 验证=True):
                    计["推进"] += 1
                    动过 = True
                    break
        if 动过:
            continue
        # 5) 跳页类（默认不做）
        if 允许跳页:
            for 词 in 跳页词:
                if s.有(词):
                    键 = (页, 词)
                    if 次.get(键, 0) >= 每词上限:
                        continue
                    次[键] = 次.get(键, 0) + 1
                    if s.点(词, 验证=True):
                        计["推进"] = 计.get("推进", 0) + 1
                        动过 = True
                        break
        if not 动过:
            break
    s.说("清扫结束：领 %d / 推进 %d / 关窗 %d / 确定 %d，共 %d 步"
         % (计["领取"], 计["推进"], 计["关弹"], 计.get("确定", 0), s.步数))
    return 计


def 回任务面板(s, 最多=4):
    """回到章节任务面板。找不到路就如实说，不瞎点。"""
    for _ in range(最多):
        if s.页() in ("章节任务面板", "任务面板"):
            return True
        if s.有("返回"):
            s.点("返回")
            time.sleep(0.25)
            continue
        try:
            import 图标
            hit = 图标.查(s.g, "返回")
            if hit:
                sk, x, y = hit[0]
                s.点坐标(x, y, "返回(图标)")
                time.sleep(0.25)
                continue
        except Exception:
            pass
        if s.有("任务"):
            s.点("任务")
            time.sleep(0.3)
            continue
        break
    return s.页() in ("章节任务面板", "任务面板")


def 做任务(s, 最多=10):
    """任务面板驱动：有「领取」先领，有「前往」就去，跳过去顺手清扫，再回来。

    ⚠ 2026-10-28 11:00：这一套**没在真机上跑通过完整闭环**。
    左总实测看到的是"打开一个页面又关掉"——因为我不知道每个任务进去之后
    到底要做什么（打仗？捐赠？建设？），所以进去只能再退出来。
    在把「一个任务怎么真正完成」搞清楚之前，不要用这个函数。
    """
    领 = 去 = 0
    if not 回任务面板(s):
        s.说("⚠ 现在不在任务面板，也不知道怎么过去（页面：%s），停在这里" % s.页())
        return {"领取": 0, "推进": 0, "原因": "回不到任务面板"}
    空转 = 0
    上面 = None
    for _ in range(最多):
        if s.有危险():
            break
        现在 = frozenset(s.字())
        if 上面 is not None and 现在 == 上面:
            空转 += 1
            if 空转 >= 2:
                s.说("⚠ 任务面板连着两轮没变化，剩下的任务推不动了，停")
                break
        else:
            空转 = 0
        上面 = 现在
        if s.有("领取"):
            if s.点("领取"):
                领 += 1
                continue
        if s.有("一键领取"):
            if s.点("一键领取"):
                领 += 1
                continue
        if s.有("前往"):
            页前 = s.页()
            if s.点("前往"):
                去 += 1
                # 到了新页面，先把那一页能领/能确认的点掉，再回任务面板
                清扫(s, 最多=8)
                if not 回任务面板(s):
                    s.说("⚠ 做完一个任务但回不到任务面板，停止")
                    break
                continue
        break
    s.说("做任务结束：领 %d 次 / 前往 %d 次" % (领, 去))
    return {"领取": 领, "推进": 去}


def 领奖励(s, 最多=12):
    """当前页（以及点完弹窗后的页）把所有「领取」点光。"""
    n = 0
    for _ in range(最多):
        if s.有危险():
            break
        动 = False
        for 词 in ("一键领取", "领取奖励", "领取"):
            if s.有(词):
                if s.点(词):
                    n += 1
                    动 = True
                    break
        # 领完常弹「确定/点击继续」—— 确定走 安全确定（有元宝就不点）
        if not 动:
            if s.安全确定():
                n += 1
                动 = True
            else:
                for 词 in ("知道了", "关闭"):
                    if s.有(词):
                        if s.点(词):
                            n += 1
                            动 = True
                            break
        if not 动:
            break
    s.说("领奖励结束：%d 次" % n)
    return {"领取": n}


def 升级建筑(s, 名="铸币厂", 干跑=False, 升级序=0):
    """封地主城里的建筑升级：点建筑 → 操作条 → 升级 → 面板时间按钮。

    操作条是纯 graphics 画的（没 text、没 skin），所以不用"找字"，而是
    **在建筑下方那块区域里按几何找会吃点击的控件**，按 x 排序。
    默认最左那个是「升级」（实测顺序：升级 / 爵位 / 幕府 / 史册），
    万一某次不是，用 升级序 指定。

    干跑=True 时只报告位置，不点 —— 新环境先干跑一次确认，别一头撞进去。
    """
    import 点字
    d = 点字.找(s.g, 名)
    if not d.get("ok"):
        s.说("✗ 找不到建筑「%s」（%s）" % (名, d.get("err")))
        return {"成功": False, "原因": "找不到建筑"}
    框 = d["框"]
    cx, cy = (框[0] + 框[2]) / 2.0, (框[1] + 框[3]) / 2.0
    if not s.点坐标(cx, cy, "建筑「%s」" % 名):
        return {"成功": False, "原因": "点建筑没反应"}
    time.sleep(0.25)

    # 操作条在建筑下方一块横条里
    区 = (框[0] - 70, 框[3] - 20, 框[2] + 70, 框[3] + 220)
    候 = 区域可点(s.g, 区)
    import 坐标
    SW, SH = 坐标.舞台()
    if len(候) < 2:
        区 = (0, 框[3], SW, min(SH, 框[3] + 420))        # 兜底：整条横带
        候 = 区域可点(s.g, 区)
    if not 候:
        s.说("✗ 建筑「%s」周围没找到可点控件（操作条没出来？）" % 名)
        return {"成功": False, "原因": "操作条没出现"}
    s.说("操作条候选 %d 个：%s" % (len(候), " | ".join(
        "%s@(%d,%d)" % (h["名"], h["cx"], h["cy"]) for h in 候[:6])))
    if len(候) <= 升级序:
        return {"成功": False, "原因": "候选不够", "候选": 候}
    升 = 候[升级序]
    if 干跑:
        s.说("干跑：会点「%s」@(%.0f,%.0f)，尺寸 %dx%d"
             % (升["名"], 升["cx"], 升["cy"], 升["w"], 升["h"]))
        return {"成功": False, "干跑": True, "候选": 候}

    if not s.点坐标(升["cx"], 升["cy"], "升级按钮"):
        return {"成功": False, "原因": "点升级没反应"}
    if not s.等页("建筑升级面板", 超时=3.0) and not s.有("升级"):
        s.说("⚠ 点了升级但没看到升级面板（页面：%s）" % s.页())
        return {"成功": False, "原因": "升级面板没出现"}

    # 面板底部：选"耗时/升级"那一档，**绝不点元宝加速**
    底 = (0, SH * 0.62, SW, SH)
    候2 = [h for h in 区域可点(s.g, 底)
           if not any(w in (h["名"] or "") for w in ("元宝", "立即", "加速", "取消", "关闭"))]
    if not 候2:
        s.说("⚠ 升级面板底部没找到安全的时间按钮，停（不点元宝）")
        return {"成功": False, "原因": "没找到时间按钮"}
    时 = 候2[-1]
    if not s.点坐标(时["cx"], 时["cy"], "升级时间按钮「%s」" % 时["名"]):
        return {"成功": False, "原因": "点时间按钮没反应"}
    s.说("✓ 「%s」升级已提交" % 名)
    return {"成功": True, "按钮": 时["名"]}


def 日常(g, 打印=True):
    """日常（收窄版）：只做**确定有收益、且不改变页面结构**的事。

    2026-10-28 11:00 改：以前它还会去点「前往」，结果就是"打开一个页面又关掉"。
    现在只做三件事：领奖、关弹窗、接受/交付（都不跳页）。
    跳页类动作要等我把"一个任务怎么真正做完"逐条摸清、写成独立函数之后再做。
    """
    s = 跑(g, 打印=打印)
    s.刷新()
    s.说("开局页面：%s" % s.页())
    记 = {"开局": s.页()}
    记["清扫"] = 清扫(s, 最多=10, 允许跳页=False)
    记["领奖励"] = 领奖励(s, 最多=8)
    if s.页() != 记["开局"]:
        s.说("⚠ 页面变了（%s → %s），日常本不该跳页，回头查" % (记["开局"], s.页()))
    记.update(s.结果())
    return 记


# ---------------- 命令行 ----------------
def 主():
    import 连接
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    命令 = sys.argv[1]
    干跑 = "--干跑" in sys.argv
    g = None
    try:
        import 服
        g = 服.接()
        print("[任务] 走常驻服务（面板状态保留）")
    except Exception:
        try:
            g = 连接.Game(verbose=False)
            g.port = 62000
            g.connect()
            print("[任务] 直连 62000（没有常驻服务）")
        except Exception as e:
            print("[任务] 连不上游戏：%s" % e)
            print("       先双击第一层的 启动.bat，等游戏画面出来再跑。")
            return 3
    try:
        import 找字
        找字.自标定(g)
        s = 跑(g, 打印=True, 上屏=False)
        s.刷新()
        print("[任务] 当前页面：%s" % s.页())
        if 命令 == "看":
            字 = sorted(s.字())
            print("文字 %d 条：%s" % (len(字), " | ".join(字[:40])))
            返回 = {"页面": s.页(), "字数": len(字)}
        elif 命令 == "清扫":
            返回 = 清扫(s)
        elif 命令 == "领奖":
            返回 = 领奖励(s)
        elif 命令 == "做任务":
            返回 = 做任务(s)
        elif 命令 == "升级":
            名 = sys.argv[2] if len(sys.argv) > 2 else "铸币厂"
            返回 = 升级建筑(s, 名, 干跑=干跑)
        elif 命令 == "日常":
            返回 = 日常(g)
        else:
            print(__doc__)
            return 1
        print("\n[任务] 结果：%s" % json.dumps(返回, ensure_ascii=False, default=str))
        失败 = 返回.get("失败") or s.失败 or []
        if 失败:
            print("[任务] 有 %d 处没做成（都已如实记录，没有硬试）" % len(失败))
        return 0 if not 失败 else 2
    finally:
        try:
            g.close()
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(主())
