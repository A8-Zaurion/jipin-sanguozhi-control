# -*- coding: utf-8 -*-
"""监督.py —— Python 干活，AI 当老板在旁边盯着

左总 2026-10-28 22:51 原话：
    "你可以在执行 Python 代码的同时，AI 截屏在旁边看，AI 负责在旁边当老板，
     看这个 Python 代码员工有没有做错，很多 Python 代码做的很傻"

问题在哪：
    现在 Python 是"闷头跑完"——跑完只吐一行汇总。中间点了什么、点错了没有、
    点的那一刻屏幕上长什么样，全都没留痕。所以"哪一步傻"只能靠事后猜，或者重跑一遍。

做法（三层，各管一段）：

  ┌ 第一层 · 留痕（给老板看）
  │   每步一行 JSONL + 一张截图（75ms，jpeg 缩一半）：
  │   {"序":3,"时":"22:51:03","名":"点升级图标","页前":"建筑菜单","页后":"建筑升级面板",
  │    "动作":"点(320,600)","判定":"有效","证据":"","秒":1.2,"图":"帧/0003.jpg"}
  │   → 老板（AI）拿着序号就能回看"第 3 步当时到底什么样"，不用重跑。
  │
  ├ 第二层 · 机器红线（不用 AI，毫秒级刹车）
  │   · 同一个动作在同一个页面 20 秒内做第 2 次   → 叫停（重复点）
  │   · 连续 3 步没有正反馈                       → 叫停（乱点）
  │   · 页面 A→B→A→B 来回横跳                    → 叫停（死循环）
  │   · 步数超上限                                → 叫停
  │   · 期望页/期望词没对上                        → 该步判"错页/缺证据"并计数
  │
  └ 第三层 · 老板发话（AI 在跑的过程中随时插手，不用重启）
      写 记忆/监督/老板.json：
          {"停": true, "原因": "别点元宝"}   → 下一步开始前立刻停
          {"禁": ["点元宝加速"]}             → 这些动作名以后直接跳过
      每步开始前读一次，改完立刻生效。

用法（写流程的人只写这三行）：
    import 监督
    监督.开工(g, "每日")
    监督.步(g, "点升级图标", lambda: 建筑.点按钮(g, "升级", 66, 66),
             期望页="建筑升级面板")
    监督.收尾()

命令行（老板/AI 用）：
    python 监督.py 巡            # 一行摘要：跑了几步、几步无效、有没有被叫停
    python 监督.py 看 [N]        # 最近 N 步的表（默认全部）
    python 监督.py 停 "原因"     # 叫停
    python 监督.py 放            # 解除叫停
    python 监督.py 禁 动作名     # 禁掉某个动作（可多个）
    python 监督.py 清禁          # 清空禁列表
"""
import json
import os
import time

本目录 = os.path.dirname(os.path.abspath(__file__))
监督根 = os.path.join(本目录, "记忆", "监督")
老板文件 = os.path.join(监督根, "老板.json")


class 叫停(Exception):
    """机器红线或老板叫停 —— 整条流程立刻停下，不再往下点。"""


_当前 = None


# ───────────────────────── 对外的三行接口 ─────────────────────────

def 开工(g, 标题="会话", 截图=True, 最多步=80):
    """开一次监督会话。返回会话对象（一般不用管）。"""
    global _当前
    _当前 = _会话(g, 标题, 截图, 最多步)
    return _当前


def 步(g, 名, 动作, 期望页=None, 期望含=None, 图=None, 后等=0.5,
      允许重复=False, 必做=False):
    """做一步，并留痕。返回动作原本的返回值。

    名       动作的中文名（重复判定和禁列表都用它，要稳定、别带变量）
    动作     无参函数，返回 (ok, 明细) 或任意值
    期望页   动作结束后页面应该是这个（认屏.认 的返回值）
    期望含   动作结束后屏幕上必须出现的词（list），少一个就判缺证据
    图       True 默认截图；False 不截（纯读状态、不需要看的步）
    后等      动作后等多少秒再取"后"状态
    允许重复  True = 同一个动作 20 秒内可以再做（比如轮询点怪）
    必做      True = 即使老板禁了也照做
    """
    if _当前 is None:
        # 没开工就裸跑：直接执行，不留痕（保证老代码不用改也能用）
        return 动作()
    return _当前.步(名, 动作, 期望页, 期望含, 图, 后等, 允许重复, 必做)


def 收尾():
    """收尾：写汇总、打印一张表。"""
    global _当前
    if _当前 is not None:
        _当前.收尾()
        _当前 = None


# ───────────────────────── 会话 ─────────────────────────

class _会话:
    def __init__(self, g, 标题, 截图, 最多步):
        self.g = g
        self.标题 = 标题
        self.截图开关 = bool(截图)
        self.最多步 = int(最多步)
        干净 = "".join(c for c in 标题 if c.isalnum() or c in "-_") or "s"
        self.目录 = os.path.join(监督根, "%s-%s" % (time.strftime("%Y%m%d-%H%M%S"), 干净))
        self.图目录 = os.path.join(self.目录, "帧")
        os.makedirs(self.图目录, exist_ok=True)
        self.jsonl = os.path.join(self.目录, "步.jsonl")
        self.序 = 0
        self.记录 = []
        self.同名时刻 = {}
        self.连续无效 = 0
        self.页序 = []
        self.开始 = time.time()
        self.禁 = set()
        self.叫停原因 = None
        self._追加({"类型": "开工", "时": self._时(), "标题": 标题,
                    "页": self._页(), "最多步": self.最多步})

    # ── 小工具 ──
    @staticmethod
    def _时():
        return time.strftime("%H:%M:%S")

    def _追加(self, d):
        try:
            with open(self.jsonl, "a", encoding="utf-8") as f:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
        except Exception:
            pass

    def _页(self):
        try:
            import 认屏
            return 认屏.认(self.g)
        except Exception:
            return "?"

    def _字面(self):
        try:
            import 认屏
            return 认屏.字面(self.g)
        except Exception:
            return []

    def _截(self, 序):
        if not self.截图开关:
            return None
        try:
            b = self.g.截图(fmt="jpeg", quality=50, scale=0.5)
            if not b:
                return None
            p = os.path.join(self.图目录, "%04d.jpg" % 序)
            with open(p, "wb") as f:
                f.write(b)
            return "帧/%04d.jpg" % 序
        except Exception:
            return None

    # ── 三道检查 ──
    def _查老板(self):
        """读 老板.json —— AI 在跑的过程中随时改，改完立刻生效。"""
        if not os.path.exists(老板文件):
            return
        try:
            with open(老板文件, "r", encoding="utf-8") as f:
                d = json.load(f)
        except Exception:
            return
        self.禁 = set(d.get("禁") or [])
        if d.get("停"):
            self.叫停原因 = "老板叫停：%s" % (d.get("原因") or "")
            raise 叫停(self.叫停原因)

    def _查重复(self, 名, 页, 允许, 序=0):
        if 允许:
            return
        now = time.time()
        键 = (页, 名)
        时刻 = [t for t in self.同名时刻.get(键, []) if now - t < 20]
        时刻.append(now)
        self.同名时刻[键] = 时刻
        if len(时刻) >= 2:
            self.叫停原因 = ("重复动作：20 秒内第 %d 次在「%s」做「%s」—— 点了没反应就别再点，"
                         "换招或者停下来看" % (len(时刻), 页, 名))
            # 把"想重复"这件事也留痕，老板才知道他是想点第 2 次被拦下的
            记 = {"序": 序, "时": self._时(), "名": 名, "页前": 页, "页后": 页,
                  "判定": "重复拦截", "证据": self.叫停原因,
                  "秒": 0, "图": self._截(序) if self.截图开关 else None}
            self._追加(记)
            self.记录.append(记)
            raise 叫停(self.叫停原因)

    def _查横跳(self):
        近 = self.页序[-4:]
        if (len(近) == 4 and 近[0] == 近[2] and 近[1] == 近[3]
                and 近[0] != 近[1]):
            self.叫停原因 = "页面横跳：%s → %s 来回打转" % (近[0], 近[1])
            raise 叫停(self.叫停原因)

    # ── 一步 ──
    def 步(self, 名, 动作, 期望页=None, 期望含=None, 图=None, 后等=0.5,
          允许重复=False, 必做=False):
        self.序 += 1
        序 = self.序
        if 序 > self.最多步:
            self.叫停原因 = "步数超过上限 %d，停下来别乱跑" % self.最多步
            raise 叫停(self.叫停原因)

        self._查老板()                      # 老板随时能喊停

        if not 必做 and 名 in self.禁:
            记 = {"序": 序, "时": self._时(), "名": 名, "页前": self._页(),
                  "页后": self._页(), "判定": "跳过", "证据": "老板禁了这个动作",
                  "秒": 0, "图": None}
            self._追加(记)
            self.记录.append(记)
            return (False, {"跳过": "老板禁了「%s」" % 名})

        页前 = self._页()
        self._查重复(名, 页前, 允许重复, 序)

        t0 = time.time()
        ok, 明细, 错 = True, None, None
        try:
            r = 动作()
            if isinstance(r, tuple) and len(r) >= 2:
                ok, 明细 = bool(r[0]), r[1]
            else:
                明细 = r
        except 叫停:
            raise
        except Exception as e:
            ok, 错 = False, "%s: %s" % (type(e).__name__, e)

        if 后等:
            time.sleep(后等)
        页后 = self._页()

        判, 证据 = ("有效" if ok else "无效"), ""
        if 错:
            判, 证据 = "异常", 错
        elif 期望页 and 页后 != 期望页:
            判, 证据 = "错页", "期望「%s」实际「%s」" % (期望页, 页后)
        elif 期望含:
            字 = self._字面()
            缺 = [w for w in 期望含 if not any(w in x for x in 字)]
            if 缺:
                判, 证据 = "缺证据", "屏幕上没看到 %s" % "、".join(缺)

        if 判 == "有效":
            self.连续无效 = 0
        else:
            self.连续无效 += 1
        self.页序.append(页后)

        图名 = None if 图 is False else self._截(序)
        记 = {"序": 序, "时": self._时(), "名": 名, "页前": 页前, "页后": 页后,
              "动作": (明细 if isinstance(明细, (str, int, float)) else
                     json.dumps(明细, ensure_ascii=False)[:120] if 明细 is not None else ""),
              "判定": 判, "证据": 证据, "秒": round(time.time() - t0, 2), "图": 图名}
        self._追加(记)
        self.记录.append(记)

        if 判 != "有效":
            print("   %s 第%d步 %s → %s %s"
                  % ("⛔" if 判 in ("无效", "异常") else "⚠", 序, 名, 判,
                     ("（%s）" % 证据) if 证据 else ""), flush=True)

        if self.连续无效 >= 3:
            self.叫停原因 = ("连续 %d 步没有正反馈（最近一步：%s）"
                         % (self.连续无效, 名))
            raise 叫停(self.叫停原因)
        self._查横跳()
        return (ok, 明细)

    # ── 收尾 ──
    def 收尾(self):
        总 = len(self.记录)
        有效 = sum(1 for r in self.记录 if r["判定"] == "有效")
        无效 = sum(1 for r in self.记录 if r["判定"] in ("无效", "异常"))
        错页 = sum(1 for r in self.记录 if r["判定"] in ("错页", "缺证据"))
        跳过 = sum(1 for r in self.记录 if r["判定"] == "跳过")
        耗 = time.time() - self.开始
        汇总 = {"类型": "收尾", "时": self._时(), "总步": 总, "有效": 有效,
                "无效": 无效, "错页": 错页, "跳过": 跳过,
                "总秒": round(耗, 1), "叫停": self.叫停原因}
        self._追加(汇总)

        print("\n" + "─" * 46, flush=True)
        print("【监督】%s  共 %d 步 / %.1fs（有效 %d，无效 %d，错页 %d，跳过 %d）"
              % (self.标题, 总, 耗, 有效, 无效, 错页, 跳过), flush=True)
        if self.叫停原因:
            print("  ✋ 被叫停：%s" % self.叫停原因, flush=True)
        # 把有问题的步拎出来，AI/人一眼看到该看哪几张图
        问题 = [r for r in self.记录 if r["判定"] != "有效"]
        if 问题:
            print("  要看这几张图：", flush=True)
            for r in 问题[:8]:
                print("    第%02d步 %-18s %s  %s"
                      % (r["序"], r["名"][:18], r["判定"],
                         os.path.join(self.目录, r["图"]) if r.get("图") else "（无图）"),
                      flush=True)
        print("  留痕目录：%s" % self.目录, flush=True)
        print("─" * 46, flush=True)
        return 汇总


# ───────────────────────── 命令行（老板用） ─────────────────────────

def _最新会话():
    if not os.path.isdir(监督根):
        return None
    候选 = [os.path.join(监督根, d) for d in os.listdir(监督根)
            if os.path.isdir(os.path.join(监督根, d))]
    if not 候选:
        return None
    return max(候选, key=os.path.getmtime)


def _读步(目录):
    行 = []
    p = os.path.join(目录, "步.jsonl")
    try:
        with open(p, "r", encoding="utf-8") as f:
            for s in f:
                s = s.strip()
                if s:
                    try:
                        行.append(json.loads(s))
                    except Exception:
                        pass
    except Exception:
        pass
    return 行


def _读老板():
    try:
        with open(老板文件, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _写老板(d):
    os.makedirs(监督根, exist_ok=True)
    with open(老板文件, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


def 主():
    import sys
    argv = sys.argv[1:]
    命令 = argv[0] if argv else "巡"

    if 命令 == "停":
        原因 = argv[1] if len(argv) > 1 else "老板看不下去了"
        d = _读老板()
        d["停"] = True
        d["原因"] = 原因
        _写老板(d)
        print("已叫停：%s（下一步开始前生效）" % 原因)
        return 0

    if 命令 == "放":
        d = _读老板()
        d["停"] = False
        d["原因"] = ""
        _写老板(d)
        print("已解除叫停")
        return 0

    if 命令 == "禁":
        d = _读老板()
        禁 = list(d.get("禁") or [])
        for w in argv[1:]:
            if w not in 禁:
                禁.append(w)
        d["禁"] = 禁
        _写老板(d)
        print("已禁 %d 个动作：%s" % (len(禁), 禁))
        return 0

    if 命令 == "清禁":
        d = _读老板()
        d["禁"] = []
        _写老板(d)
        print("禁列表已清空")
        return 0

    目录 = _最新会话()
    if not 目录:
        print("还没有监督记录（先跑一次带 监督 的流程）")
        return 0
    行 = _读步(目录)
    步们 = [r for r in 行 if r.get("类型") is None]

    if 命令 == "巡":
        汇总 = next((r for r in reversed(行) if r.get("类型") == "收尾"), None)
        问题 = [r for r in 步们 if r.get("判定") != "有效"]
        最后 = 步们[-1] if 步们 else None
        print("会话：%s" % os.path.basename(目录))
        if 最后:
            尾 = "，最近一步：第%d步 %s → %s" % (
                最后["序"], 最后.get("名"), 最后.get("页后"))
        else:
            尾 = ""
        print("步数 %d，问题 %d 步%s" % (len(步们), len(问题), 尾))
        for r in 问题[-5:]:
            print("  ⛔ 第%-3d %-16s %s %s"
                  % (r["序"], (r.get("名") or "")[:16], r.get("判定"),
                     (r.get("证据") or "")[:40]))
        if 汇总:
            print("收尾：有效 %s / 无效 %s / 错页 %s%s"
                  % (汇总.get("有效"), 汇总.get("无效"), 汇总.get("错页"),
                     ("，叫停：" + 汇总["叫停"]) if 汇总.get("叫停") else ""))
        else:
            print("（还没收尾 —— 可能仍在跑，或被强杀）")
        return 0

    if 命令 == "看":
        n = int(argv[1]) if len(argv) > 1 else len(步们)
        print("会话：%s" % os.path.basename(目录))
        for r in 步们[-n:]:
            print("  第%-3d %-6s %-18s %-10s→%-12s %-5s %4.1fs  %s"
                  % (r["序"], r.get("时", ""), (r.get("名") or "")[:18],
                     (r.get("页前") or "")[:10], (r.get("页后") or "")[:12],
                     r.get("判定"), r.get("秒") or 0, r.get("图") or ""))
            if r.get("证据"):
                print("        证据：%s" % r["证据"])
        return 0

    print("不认识的命令：%s（可用：巡 / 看 / 停 / 放 / 禁 / 清禁）" % 命令)
    return 1


if __name__ == "__main__":
    raise SystemExit(主())
