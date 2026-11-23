# -*- coding: utf-8 -*-
"""政务日常.py —— 政务任务一条龙（2026-11-07 21:5x 真机跑通两条后落成代码）

为什么单独一个文件：
    旧的 政务.py 被 探.py / 每日.py 引用着，不动它，避免牵连。
    这里只放"每天必做的政务循环"，跟 封地.py 并列，凑成日常两块。

实测出来的完整链路（八步，少一步都拿不到钱）：
    任务图标(61,921) → 任务面板(政务页)
    → 选卡 → 「接受任务」（扣一次今日次数 5/5 → 4/5）
    → 「前往」→ 回世界地图，目标被紫色菱形框住
    → 点紫框里的目标：**任务名文字中心往正上方 38 像素**
    → 击败类：「调兵前往」立即结算；支援类：目标城池操作条「捐赠」→ 面板「捐赠」
    → 关奖励页 → 「交付任务」→ 「领取奖励」= 货币 +233

三类任务（实测）：
    击败类（稽查私盐 / 追缴军械）→ 能做，收益 233 + 任务奖励
    支援类（支援城池）          → 能做，捐 10500 生铁（相对百万级库存=0.5%），收益 233
    建设类（建设邯郸 / 建设城池）→ 要回封地升建筑，本文件先跳过（留给封地那支）

用法：
    python 政务日常.py          只算不做：看今天还剩几次、有哪些卡
    python 政务日常.py 做       真跑，直到次数用完或只剩建设类

纪律（沿用全局铁律）：
    · 只认窄按钮（60~320 宽）—— "调兵前往"在扫表里会同时出现 640×1113 的全屏遮罩
    · 紫框不是可点节点，点击靠整屏处理器按坐标路由；**镜头每点一次都漂，必须每次重读坐标**
    · 交付页那个「美言几句 50」疑似花元宝 → 永不点
"""
import json
import re
import sys
import time

JS_字位 = r"""
(function(want){
  var L = window.frames[1].Laya, out = [];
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
    var c = n._childs || n.children;
    if(c) for(var i = 0; i < c.length; i++) walk(c[i], d + 1);
  }
  walk(L.stage, 0);
  return JSON.stringify(out);
})
"""

# 任务图标（世界地图左下角）
任务图标 = (91, 951)

# ---------------------------------------------------------------- 安全闸门
# 左总 2026-11-07 21:59：**页面没有向预想的方向走，就赶快停下来交回判断**，
# 不许继续点、不许换目标重试。下面四个闸门就是为这条服务的。
#   ① 区域闸：左侧活动栏（首充特惠/限定礼包/充值）在 x<130，一律不点
#   ② 文案闸：预期页面里出现充值类字样 → 先清场
#   ③ 偏离闸：每点一步都对照"应该在哪个页面"，不对就清场并抛异常停手
#   ④ 次数闸：一轮最多做 1 条、同一条连续失败 2 次就停
禁止区 = 130
危险词 = ("充值", "首充", "礼包", "购买", "支付", "付费", "立即完成")


class 偏离(Exception):
    """页面跑到不该去的地方。抛出来 = 立刻停手，交回给人/AI 判断。"""


def _查偏(g, 允许, 场景=""):
    """每步之后对一下门牌。不在允许集合里 → 清场 + 抛异常。"""
    import 页
    import 探
    当前 = 页.态(g)
    if 当前 in 允许:
        return 当前
    try:
        探.清场(g)
    except Exception:
        pass
    raise 偏离("%s 之后跑到「%s」（允许：%s），已清场停手" % (场景, 当前, "/".join(允许)))


def _查危险词(g, 允许=()):
    """预期页面里冒出充值类字样 → 清场 + 停手。世界地图左侧常驻栏不算（它一直有）。"""
    import 认屏
    import 探
    if 页.态(g) in 允许:
        return
    字 = 认屏.字面(g)
    中 = [w for w in 字 if any(k in w for k in 危险词)]
    # 只在"有覆盖层"时算数：常驻活动栏不会出现「点击任意区域关闭」这类字样
    if 中 and any("点击任意区域关闭" in w for w in 字):
        try:
            探.清场(g)
        except Exception:
            pass
        raise 偏离("屏幕上出现充值类字样 %s，已清场停手" % 中[:3])


# ---------------------------------------------------------------- 小工具
def _扫(g):
    import 扫表
    return [o for o in 扫表.扫(g) if o.get("显")]


def _窄钮(g, 词, 最宽=320):
    """只认窄的按钮。全屏遮罩(640x1113)那种会把点击吞掉，必须排掉。"""
    def 命中(t):
        t = (t or "").strip()
        return t.startswith(词) and len(t) <= len(词) * 2 + 2   # 扫表有时把文字重复两遍
    return [x for x in _扫(g)
            if 命中(x.get("文"))
            and 60 <= (x.get("w") or 0) <= 最宽
            and (x.get("h") or 0) <= 120]


def _点(g, o, 后等=2.2):
    import 精准点
    x = o.get("x") or 0
    if x < 禁止区:
        # 左侧活动栏（首充特惠/限定礼包/充值）就在这一条，宁可不点
        raise 偏离("目标落在左侧活动栏区 (x=%d)，拒绝点击" % x)
    精准点.点舞台(g, o["x"] + o["w"] // 2, o["y"] + o["h"] // 2, 后等=后等)
    time.sleep(0.9)


def _字位(g, 词):
    """读文字节点的真实屏幕坐标（扫表只读 3 层子文字，这些够不到）"""
    try:
        r = g.eval(JS_字位 + "(" + json.dumps([词], ensure_ascii=False) + ")")
        arr = r if isinstance(r, list) else json.loads(r or "[]")
        return arr[0] if arr else None
    except Exception:
        return None


def _字位列表(g, 词):
    try:
        r = g.eval(JS_字位 + "(" + json.dumps([词], ensure_ascii=False) + ")")
        return r if isinstance(r, list) else json.loads(r or "[]")
    except Exception:
        return []


def _关奖励(g):
    import 认屏
    import 精准点
    if any("点击任意区域关闭" in w for w in 认屏.字面(g)):
        精准点.点舞台(g, 320, 620, 后等=1.4)
        time.sleep(0.8)
        return True
    return False


# ---------------------------------------------------------------- 面板
def 进面板(g):
    import 页
    import 精准点
    if 页.态(g) == "任务面板":
        return True
    for _ in range(4):
        精准点.点舞台(g, 任务图标[0], 任务图标[1], 后等=2.4)
        time.sleep(0.9)
        if 页.态(g) == "任务面板":
            return True
    return False


def 卡片(g):
    """任务卡：578×110，y 在 540~960"""
    return [o for o in _扫(g)
            if (o.get("w") or 0) >= 500 and 100 <= (o.get("h") or 0) <= 130
            and 540 <= (o.get("y") or 0) <= 960]


def 任务名(卡):
    文 = (卡.get("文") or "").strip()
    return 文.split(" ")[0] if 文 else ""


def 读次数(g):
    import 认屏
    for w in 认屏.字面(g):
        m = re.fullmatch(r"\s*(\d+)\s*/\s*(\d+)\s*", w)
        if m:
            return int(m.group(1)), int(m.group(2))
    return None, None


# ---------------------------------------------------------------- 单条执行
def _找操作条(g, 词, 最多=3.0):
    """点目标上方 38px，轮询等操作条上的按钮出现（镜头会漂，每次重读坐标）"""
    import 精准点
    截止 = time.time() + 最多
    o = _字位(g, 词)
    while o and time.time() < 截止:
        精准点.点舞台(g, o["x"] + o["w"] // 2, o["y"] - 38, 后等=1.8)
        time.sleep(0.7)
        钮 = [x for x in _扫(g) if (x.get("文") or "").strip() == 词 and False]
        # 通用：操作条上那排 66×66 有没有出来
        条 = [x for x in _扫(g) if 55 <= (x.get("w") or 0) <= 90
              and 55 <= (x.get("h") or 0) <= 90]
        if 条:
            return True
        o = _字位(g, 词)
    return False


def _执行击败(g, 名, 打印=True):
    """击败类：前往 → 点紫框里的敌人 → 调兵前往（立即结算）"""
    b = _窄钮(g, "前往")
    if not b:
        return (False, "没有前往按钮")
    _点(g, b[0], 后等=2.5)
    _查偏(g, ("世界地图",), "点前往")

    import 精准点
    import 认屏
    # 点「前往」后地图要重新定位，标记不是立刻就在屏幕上 —— 轮询等它出现
    o = None
    for _ in range(8):
        o = _字位(g, 名)
        if o:
            break
        time.sleep(0.6)
    if not o:
        return (False, "地图上没有「%s」目标" % 名)

    for 试 in range(3):
        精准点.点舞台(g, o["x"] + o["w"] // 2, o["y"] - 38, 后等=2.2)
        time.sleep(1.0)
        if any("调兵前往" in w for w in 认屏.字面(g)):
            break
        o = _字位(g, 名) or o
    if not any("调兵前往" in w for w in 认屏.字面(g)):
        return (False, "没弹征讨面板")
    b = _窄钮(g, "调兵前往")
    if not b:
        return (False, "找不到调兵前往")
    _点(g, b[0], 后等=2.8)
    time.sleep(1.4)
    _关奖励(g)
    return (True, "已调兵前往")


def _执行支援(g, 名, 描述, 打印=True):
    """支援类：前往 → 点目标城池 → 操作条「捐赠」→ 面板「捐赠」"""
    # 描述形如「支援城池 支援城池 支援濮阳，捐赠至少10500生铁」
    # 必须取「支援X，」带逗号的那个，不然会被任务名「支援城池」骗到
    城 = ""
    for m in re.finditer(r"支援([\u4e00-\u9fa5]{2,4})", 描述):
        候 = m.group(1)
        尾 = 描述[m.end():m.end() + 1]
        if 尾 in ("，", ",") and 候 != "城池":
            城 = 候
            break
    if not 城:
        return (False, "读不出要支援哪座城")

    b = _窄钮(g, "前往")
    if not b:
        return (False, "没有前往按钮")
    _点(g, b[0], 后等=2.5)
    _查偏(g, ("世界地图",), "点前往")

    import 精准点
    捐 = []
    for 试 in range(3):
        o = _字位(g, 城)
        if not o:
            return (False, "地图上找不到「%s」" % 城)
        精准点.点舞台(g, o["x"] + o["w"] // 2, o["y"] - 38, 后等=2.2)
        time.sleep(1.0)
        捐 = [x for x in _字位列表(g, "捐赠") if x.get("点y") and x["点y"] < 900]
        if 捐:
            break
    if not 捐:
        return (False, "城池操作条上没有「捐赠」")
    time.sleep(1.6)      # 等操作条动画落定，点早了会点空
    精准点.点舞台(g, 捐[0]["点x"], 捐[0]["点y"], 后等=2.8)
    time.sleep(1.2)

    # 面板里那颗是 220×60；操作条那颗是 66×66 —— 必须按宽度分开，否则点空
    b = []
    for _ in range(4):
        b = [x for x in _扫(g) if (x.get("文") or "").strip().startswith("捐赠")
             and 150 <= (x.get("w") or 0) <= 340]
        if b:
            break
        time.sleep(0.7)
    if not b:
        return (False, "没弹上缴资源面板")
    _点(g, b[0], 后等=2.6)
    time.sleep(1.2)
    _关奖励(g)
    return (True, "已捐赠 %s" % 城)


def _收尾(g):
    """关奖励页 → 交付任务 → 领取奖励（三步缺一不可）"""
    _关奖励(g)
    for 步 in ("交付任务", "领取奖励"):
        b = _窄钮(g, 步)
        if b:
            _点(g, b[0], 后等=2.2)
            time.sleep(1.0)
            _关奖励(g)
            return True
    return False


def 做一条(g, 类, 名, 卡, 打印=True):
    def 说(t):
        if 打印:
            print("   " + t, flush=True)

    说("选中「%s」（%s类）" % (名, 类))
    _查危险词(g, 允许=("任务面板",))
    _点(g, 卡, 后等=2.0)
    _查偏(g, ("任务面板",), "点任务卡")

    b = _窄钮(g, "接受任务")
    if b:
        _点(g, b[0], 后等=2.2)
        说("已接受任务")
        _查偏(g, ("任务面板",), "接受任务")
    else:
        说("任务已接受过，直接前往")

    描述 = (卡.get("文") or "")
    if 类 == "击败":
        ok, 说2 = _执行击败(g, 名, 打印)
    else:
        ok, 说2 = _执行支援(g, 名, 描述, 打印)
    说(说2)
    if not ok:
        return (False, 说2)

    if not 进面板(g):
        return (False, "回不到任务面板")
    if not _收尾(g):
        return (False, "交付/领取没成")
    return (True, "完成")


# ---------------------------------------------------------------- 主循环
def 跑(g, 最多=1, 打印=True):
    """默认一轮只做 1 条。左总 2026-11-07 21:59：不自动连做，做完就停。"""
    import 台账

    做成 = 0
    连败 = 0
    try:
        for 轮 in range(1, 最多 + 1):
            if not 进面板(g):
                print("🔴 进不去任务面板")
                break
            次, 总 = 读次数(g)
            if 打印:
                print("\n=== 第 %d 轮  今日次数 %s/%s ===" % (轮, 次, 总))
            if 次 is not None and 次 <= 0:
                print("   次数用完了，收工")
                break

            卡们 = 卡片(g)
            if not 卡们:
                print("   没有任务卡")
                break

            选中 = None
            for c in 卡们:
                文 = (c.get("文") or "")
                能 = "击败" in 文
                if 打印:
                    print("   卡：%-8s 能做=%s" % (任务名(c), 能))
                if 能 and 选中 is None:
                    选中 = ("击败", c)
            if 选中 is None:
                for c in 卡们:
                    文 = (c.get("文") or "")
                    if "支援" in 文 and "捐赠" in 文:
                        选中 = ("支援", c)
                        break
            if 选中 is None:
                print("   只剩建设类（要回封地升建筑），本文件先跳过，收工")
                break

            类, c = 选中
            名 = 任务名(c)
            with 台账.计时("政务." + 类, 名, 页面="任务面板") as t:
                ok, 说 = 做一条(g, 类, 名, c, 打印)
                t.ok = bool(ok)
                t.原因 = "" if ok else str(说)[:50]
            if not ok:
                连败 += 1
                print("   🔴 %s 没成：%s" % (名, 说))
                if 连败 >= 2:
                    print("   ⛔ 连续 2 次没正反馈，停手交回判断")
                break
            做成 += 1
            print("   ✅ 完成，累计 %d 条" % 做成)
    except 偏离 as e:
        print("\n⛔ 页面偏离预期，已停手：%s" % e)
        print("   → 需要人/AI 看一眼现在停在哪个界面，再决定下一步。")
    return 做成

    if 打印:
        print("\n本轮做成 %d 条" % 做成)
    return 做成


def 看(g):
    进面板(g)
    次, 总 = 读次数(g)
    print("今日次数：%s/%s" % (次, 总))
    for c in 卡片(g):
        文 = (c.get("文") or "")
        能做 = "击败" in 文 or ("支援" in 文 and "捐赠" in 文)
        print("  %-8s %s | %s" % (任务名(c), "✅能做" if 能做 else "⏭ 先跳过", 文[:52]))


def 主():
    import 连接

    a = sys.argv[1:]
    g = 连接.Game(verbose=False)
    g.port = 62000
    try:
        g.connect()
    except Exception as e:
        print("通道没通：%s" % e)
        return 2
    try:
        if a and a[0] in ("做", "run"):
            跑(g)
        else:
            看(g)
            print("\n（只算不做。要真执行：python 政务日常.py 做）")
    finally:
        g.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
