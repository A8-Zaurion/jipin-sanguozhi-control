# -*- coding: utf-8 -*-
"""台账.py —— 招式级流水账（左总 2026-11-07 定的 A 方案：**每次动作一行**）

为什么要有它：
    之前每次跑完只知道"成/败"，没有成功率、没有耗时、没有失败原因分布，
    所以同一个坑会反复踩（面板 5 秒、按钮文字重复、视野外空点……都是靠我当场看日志才发现）。
    有了台账，就能像看 Q 表一样看每个招式：
        成功率 < 50% 且失败原因单一  →  该叶子要加前置判断 / 拆成两条 / 直接禁用

对应关系（这就是"表格型策略"的 reward 落库）：
    state → 页面列    action → 招式列    reward → 结果列 + 原因列

用法：
    import 台账
    台账.记("建筑.直接升级", "冶炼厂1→2", True, 8.3, "", "封地")
    with 台账.计时("建筑.升级建筑", "步兵营8→9") as t:
        ...
        t.ok = False; t.原因 = "面板没打开"
    python 台账.py            # 打最近 3 天的报表
    python 台账.py 7          # 最近 7 天
    python 台账.py 清          # 归档旧台账（改名，不删）
"""
import csv
import os
import sys
import time
from datetime import datetime, timedelta

目录 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runtime")
路径 = os.path.join(目录, "台账.csv")
字段 = ["时间", "页面", "招式", "目标", "结果", "耗时", "原因"]


def _确保():
    if not os.path.isdir(目录):
        os.makedirs(目录, exist_ok=True)
    if not os.path.exists(路径):
        with open(路径, "w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerow(字段)


def 记(招式, 目标="", 结果=True, 耗时=0.0, 原因="", 页面=""):
    """写一行。结果 True=成 / False=败。这是唯一写入口。"""
    _确保()
    try:
        with open(路径, "a", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerow([
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                页面, 招式, str(目标)[:40],
                "成" if 结果 else "败",
                "%.1f" % float(耗时 or 0),
                str(原因)[:80],
            ])
    except Exception:
        pass          # 台账绝不能影响主流程


class 计时:
    """with 台账.计时("招式","目标") as t: ...  → 自动记一行

    用法：
        with 计时("建筑.直接升级", "冶炼厂1→2") as t:
            ...
            t.ok = False
            t.原因 = "面板无直接升级"
    """

    def __init__(self, 招式, 目标="", 页面=""):
        self.招式, self.目标, self.页面 = 招式, 目标, 页面
        self.ok = False
        self.原因 = ""

    def __enter__(self):
        self.t0 = time.time()
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is not None:
            self.ok = False
            self.原因 = "%s: %s" % (exc_type.__name__, str(exc)[:60])
        记(self.招式, self.目标, self.ok, time.time() - self.t0, self.原因, self.页面)
        return False          # 异常继续往上抛，不吞


def _读(天数=3):
    上限 = datetime.now() - timedelta(days=天数)
    rows = []
    if not os.path.exists(路径):
        return rows
    with open(路径, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            try:
                t = datetime.strptime(r["时间"], "%Y-%m-%d %H:%M:%S")
            except Exception:
                continue
            if t >= 上限:
                rows.append(r)
    return rows


def 统计(天数=3):
    """{招式: {次数, 成, 败, 成功率, 均耗时, 原因top3}}"""
    import collections
    out = {}
    for r in _读(天数):
        d = out.setdefault(r["招式"], {"次数": 0, "成": 0, "败": 0, "耗时": [],
                                        "原因": collections.Counter()})
        d["次数"] += 1
        if r["结果"] == "成":
            d["成"] += 1
        else:
            d["败"] += 1
            if r["原因"]:
                d["原因"][r["原因"][:40]] += 1
        try:
            d["耗时"].append(float(r["耗时"]))
        except Exception:
            pass
    for d in out.values():
        d["成功率"] = (d["成"] / d["次数"] * 100) if d["次数"] else 0
        d["均耗时"] = (sum(d["耗时"]) / len(d["耗时"])) if d["耗时"] else 0
        d["耗时"] = None
    return out


def 报表(天数=3):
    st = 统计(天数)
    if not st:
        print("台账还是空的（%s）" % 路径)
        return
    print("  %-22s %4s %4s %4s %7s %7s  %s" % ("招式", "次数", "成", "败", "成功率", "均耗时", "主要失败原因"))
    print("  " + "-" * 88)
    for 招, d in sorted(st.items(), key=lambda kv: (kv[1]["成功率"], -kv[1]["次数"])):
        因 = "、".join("%s×%d" % (k, v) for k, v in d["原因"].most_common(3))
        旗 = "🔴" if d["成功率"] < 50 else ("🟡" if d["成功率"] < 90 else "🟢")
        print("  %-22s %4d %4d %4d %6.0f%% %6.1fs  %s %s"
              % (招, d["次数"], d["成"], d["败"], d["成功率"], d["均耗时"], 旗, 因[:40]))


def 归档():
    if not os.path.exists(路径):
        print("没有台账")
        return
    t = datetime.now().strftime("%m%d_%H%M")
    新 = os.path.join(目录, "台账_%s.csv" % t)
    os.rename(路径, 新)
    print("已归档 →", 新)


def 主():
    a = sys.argv[1:]
    if a and a[0] == "清":
        归档()
        return 0
    天 = int(a[0]) if a and a[0].isdigit() else 3
    报表(天)
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
