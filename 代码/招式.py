# -*- coding: utf-8 -*-
"""
招式.py —— 把"跑通过一次的流程"存下来，下次照抄（左总 2026-10-28 15:40）

为什么要有它
    AI 一次往返 5~20 秒，Python 跑一步 50 毫秒。
    同一件事想第二遍就是纯浪费 —— 所以：**跑成功一次就入库，下次同页面同目标直接照抄，不问 AI**。
    左总的话："AI 是修路的，不是开车的。" 这个文件就是那条路。

三道铁律（左总定的，**写死，不给开关**）

  1. 拒绝点错
       · 回放只走 点字.点（点前查可见/可点/遮挡/透明度/大框，点后验界面指纹）
       · 招式里每一步都记着「当时在哪一页」。回放到那一步时页面不对 → 当场停，绝不硬点。
         （这一条是新加的：老代码只校验"点在不在"，不校验"该不该在这一页点"）

  2. 拒绝乱点
       · 起点页面不对 → 整条不跑，一步都不发
       · 只有**真正跑成功过的序列**才准入库；失败的不入库
       · 招式里出现"未知"页面的步，不写页面约束（否则永远匹配不上）

  3. 拒绝重复死循环
       · 同一招式 8 秒内只许跑一次（防止外面套一层 while 把它连抽）
       · 一条招式最多 60 步，单次最多 120 秒
       · 连续失败 2 次 → 自动停用，写台账等人看，不自动重试
       · 停用的招只能人工解锁（python 招式.py 解锁 页面 目标）

存放
    代码/招式.jsonl   一行一条，人可读、可手改、可删

用法
    import 招式
    招式.跑(g, "封地主城", "清任务", 兜底=AI给的序列)   # 表里有就照抄，没有就用兜底并学下来
    招式.拿(g, "封地主城", "清任务")                    # 只看表里有没有
    招式.台账()                                        # 打印所有招式

命令行
    python 招式.py                 # 看台账
    python 招式.py 忘 页面 目标     # 删一招
    python 招式.py 解锁 页面 目标   # 恢复被停用的招
"""
import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
表文件 = os.path.join(HERE, "招式.jsonl")

# ---- 铁律参数（不要随手改大，这些是防死循环的保险丝）----
最多步数 = 60
最长时间 = 120.0        # 秒
同招冷却 = 8.0          # 秒，同一招式两次回放的最小间隔
最大连败 = 2            # 连续失败几次就停用

_上次跑 = {}            # (页面, 目标) -> 上次开跑的时间戳（进程内）


# ================= 存取 =================
def _读():
    if not os.path.exists(表文件):
        return []
    out = []
    try:
        with open(表文件, encoding="utf-8") as f:
            for 行 in f:
                行 = 行.strip()
                if not 行:
                    continue
                try:
                    d = json.loads(行)
                except Exception:
                    continue          # 坏行跳过，不因为一行坏了整个库不可用
                if isinstance(d, dict) and d.get("页面") and d.get("目标"):
                    out.append(d)
    except Exception:
        return []
    return out


def _写(列表):
    """原子写：先写 .tmp 再替换。写到一半断电不会把库写坏。"""
    临时 = 表文件 + ".tmp"
    with open(临时, "w", encoding="utf-8") as f:
        for d in 列表:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    os.replace(临时, 表文件)


def _找(列表, 页面, 目标):
    for i, d in enumerate(列表):
        if d.get("页面") == 页面 and d.get("目标") == 目标:
            return i, d
    return -1, None


# ================= 对外 =================
def 拿(页面, 目标):
    """取一条招式（dict）或 None。"""
    _, d = _找(_读(), 页面, 目标)
    return d


def 学(页面, 目标, 序列, 用时=0.0, 页迹=None):
    """把一条跑成功的序列入库。已存在则 成功+1、刷新序列。

    页迹：每步执行时所在的页面（执行器.跑(记页=True) 给），
          会写进每一步的 "页面" 字段 —— 这是"拒绝点错"的根据。
    返回入库后的那条记录。
    """
    if not 序列:
        raise ValueError("空序列不入库")
    if len(序列) > 最多步数:
        raise ValueError("序列 %d 步，超过上限 %d，不入库" % (len(序列), 最多步数))

    # 给每一步补上"当时在哪一页"（未知页不写，否则永远匹配不上）
    固化 = []
    for i, 步 in enumerate(序列):
        新 = dict(步)
        页 = (页迹[i] if 页迹 and i < len(页迹) else None)
        if 页 and 页 != "未知" and "页面" not in 新:
            新["页面"] = 页
        固化.append(新)

    列表 = _读()
    i, 旧 = _找(列表, 页面, 目标)
    现在 = time.strftime("%Y-%m-%d %H:%M")
    if 旧:
        旧["序列"] = 固化
        旧["步数"] = len(固化)
        旧["成功"] = int(旧.get("成功", 0)) + 1
        旧["失败"] = 0                 # 成功一次就把连败清零
        旧["停用"] = False
        旧["最近"] = 现在
        if 用时:
            旧["用时"] = round(float(用时), 2)
        记录 = 旧
    else:
        记录 = {"页面": 页面, "目标": 目标, "序列": 固化, "步数": len(固化),
                "成功": 1, "失败": 0, "停用": False,
                "学于": 现在, "最近": 现在, "用时": round(float(用时), 2)}
        列表.append(记录)
    _写(列表)
    return 记录


def 记败(页面, 目标, 原因=""):
    """回放失败：失败+1；连续失败到上限 → 停用。返回 (是否已停用, 记录)。"""
    列表 = _读()
    i, d = _找(列表, 页面, 目标)
    if i < 0:
        return (False, None)
    d["失败"] = int(d.get("失败", 0)) + 1
    d["最近"] = time.strftime("%Y-%m-%d %H:%M")
    d["上次失败"] = (原因 or "")[:120]
    if d["失败"] >= 最大连败:
        d["停用"] = True
        d["停用原因"] = "连续失败 %d 次（%s）" % (d["失败"], d.get("上次失败", ""))
    _写(列表)
    return (bool(d.get("停用")), d)


def 解锁(页面, 目标):
    """人工解锁被停用的招式（失败计数清零）。"""
    列表 = _读()
    i, d = _找(列表, 页面, 目标)
    if i < 0:
        return False
    d["停用"] = False
    d["失败"] = 0
    d.pop("停用原因", None)
    _写(列表)
    return True


def 忘(页面=None, 目标=None):
    """删招式。两个都不给 = 全清（有确认）。"""
    列表 = _读()
    if 页面 is None and 目标 is None:
        _写([])
        return len(列表)
    剩下 = [d for d in 列表 if not (d.get("页面") == 页面 and
                                    (目标 is None or d.get("目标") == 目标))]
    _写(剩下)
    return len(列表) - len(剩下)


def 台账():
    """返回可打印的台账文本。"""
    列表 = _读()
    if not 列表:
        return "（招式库是空的：还没有任何流程被存下来）"
    行 = ["%-10s %-10s %-4s %-5s %-5s %-7s %s" %
          ("页面", "目标", "步数", "成功", "失败", "用时", "状态")]
    for d in 列表:
        状态 = "停用" if d.get("停用") else "可用"
        行.append("%-10s %-10s %-4d %-5d %-5d %-7s %s" % (
            d.get("页面", "")[:10], d.get("目标", "")[:10],
            int(d.get("步数", 0)), int(d.get("成功", 0)), int(d.get("失败", 0)),
            ("%.2fs" % d["用时"]) if d.get("用时") else "-", 状态))
    return "\n".join(行)


# ================= 核心：带三道守卫的回放 =================
def 跑(g, 页面, 目标, 兜底=None, 打印=True):
    """在「页面」上完成「目标」。表里有招式就照抄，没有就用兜底并学下来。

    返回 {"ok", "来源": "表"/"兜底", "步", "失败", "页面", "耗时", "守卫"}
    """
    import 认屏
    import 执行器

    def 说(t):
        if 打印:
            print("   " + t, flush=True)

    # ---------- 守卫一：起点页面不对，一步都不发（拒绝乱点） ----------
    现在 = 认屏.认(g)
    if 现在 != 页面:
        return {"ok": False, "来源": "守卫", "守卫": "起点页面不对",
                "失败": "现在在「%s」，不是「%s」，不跑" % (现在, 页面),
                "步": [], "页面": 现在}

    m = 拿(页面, 目标)

    # ---------- 守卫二：停用的招不跑（拒绝死循环） ----------
    if m and m.get("停用"):
        return {"ok": False, "来源": "守卫", "守卫": "招式已停用",
                "失败": "这招连续失败 %d 次已停用（%s），要人工解锁"
                        % (int(m.get("失败", 0)), m.get("停用原因", "")),
                "步": [], "页面": 现在}

    # ---------- 守卫三：同一招式冷却中（拒绝死循环） ----------
    键 = (页面, 目标)
    上次 = _上次跑.get(键, 0.0)
    if time.time() - 上次 < 同招冷却:
        return {"ok": False, "来源": "守卫", "守卫": "冷却中",
                "失败": "这招 %.1f 秒前刚跑过（冷却 %.0f 秒），不重复跑"
                        % (time.time() - 上次, 同招冷却),
                "步": [], "页面": 现在}

    if m:
        序列 = m.get("序列") or []
        来源 = "表"
    elif 兜底:
        序列 = 兜底
        来源 = "兜底"
    else:
        return {"ok": False, "来源": "无", "守卫": "没有招式",
                "失败": "表里没有「%s / %s」，也没给兜底序列" % (页面, 目标),
                "步": [], "页面": 现在}

    # ---------- 守卫四：步数上限（拒绝死循环） ----------
    if len(序列) > 最多步数:
        return {"ok": False, "来源": "守卫", "守卫": "步数超限",
                "失败": "序列 %d 步 > 上限 %d" % (len(序列), 最多步数),
                "步": [], "页面": 现在}

    _上次跑[键] = time.time()
    说("[%s] 招式「%s / %s」：%d 步（来源：%s）"
       % (time.strftime("%H:%M:%S"), 页面, 目标, len(序列), 来源))

    r = 执行器.跑(g, 序列, 打印=打印, 记页=True, 最长时间=最长时间)
    r["来源"] = 来源
    r["守卫"] = ""
    r["目标"] = 目标

    if r.get("ok"):
        try:
            if 来源 == "兜底":
                学(页面, 目标, 序列, 用时=r.get("耗时", 0), 页迹=r.get("页迹"))
                说("✓ 学会了：「%s / %s」已入库，下次不问 AI" % (页面, 目标))
            else:
                学(页面, 目标, 序列, 用时=r.get("耗时", 0), 页迹=r.get("页迹"))
        except Exception as e:
            r["入库失败"] = str(e)
    else:
        if 来源 == "表":
            停, d = 记败(页面, 目标, r.get("失败", ""))
            if 停:
                r["失败"] += "｜这招连续失败 %d 次，已自动停用" % 最大连败
    return r


# ================= 命令行 =================
def 主():
    import sys
    a = sys.argv[1:]
    if not a:
        print(台账())
        return 0
    if a[0] == "试":
        # 真机上跑一次（表里有就走表，没有就用给的序列并学下来）
        if len(a) < 4:
            print('用法：python 招式.py 试 "封地主城" "清任务" '
                  '\'[{"点":"任务"},{"点":"领取"}]\'')
            return 1
        try:
            序列 = json.loads(a[3])
        except Exception as e:
            print("序列不是合法 JSON：%s" % e)
            return 1
        try:
            import 服
            g = 服.接()
        except Exception:
            import 连接
            g = 连接.Game(verbose=False)
            g.port = 62000
            g.connect()
        try:
            r = 跑(g, a[1], a[2], 兜底=序列)
        finally:
            try:
                g.close()
            except Exception:
                pass
        print("\n结果：" + ("成功" if r.get("ok") else "失败"))
        if not r.get("ok"):
            print("原因：" + str(r.get("失败")))
        print("来源：%s ｜ 停在「%s」｜ 用时 %ss"
              % (r.get("来源"), r.get("页面"), r.get("耗时")))
        return 0 if r.get("ok") else 2
    if a[0] == "忘":
        if len(a) < 2:
            print("用法：python 招式.py 忘 页面 [目标]")
            return 1
        n = 忘(a[1], a[2] if len(a) > 2 else None)
        print("删了 %d 条" % n)
        return 0
    if a[0] == "解锁":
        if len(a) < 3:
            print("用法：python 招式.py 解锁 页面 目标")
            return 1
        print("已解锁" if 解锁(a[1], a[2]) else "没找到这条招式")
        return 0
    print(台账())
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
