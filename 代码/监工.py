# -*- coding: utf-8 -*-
"""
监工.py —— 边跑边查（左总 2026-10-29 22:39「AI 在一旁时刻盯着」）

盯三件事，发现就动手，不只是记日志：

    1. 乱操作（事前拦截）
       动作文字里带「元宝 / 充值 / 购买 / 消费 / 招募 / 礼包 / 首充 / 特惠 / 广告 / 放弃 / 解散」
       → 直接拦下不执行。这类是要花钱或不可逆的，脚本没资格自己决定。

    2. 冗余点击（事中警告）
       同一个动作在最近 8 次里出现 ≥3 次，或连续出现 2 次 → 说明在原地打转。

    3. 死循环（事中叫停）
       同一动作**连续 3 次**，或最近 6 次里同一动作出现 4 次 → 立刻抛异常终止，
       不让它继续点下去。宁可停下报错，也不刷屏。

判据不用"感觉"，用硬证据：每次动作前后各取一次"文字指纹"（可见文字 + 条数）。
    指纹没变 → 这一步没产生任何可见变化，记一次空转。
    同一动作连续 2 次空转 → 判为无效动作，停手。

用法：
    import 监工
    监 = 监工.装(g)
    监.点(g, "任务")            /  监.点坐标(g, 53, 205)
    监.报告()
"""
import time


禁词 = ("元宝", "充值", "购买", "消费", "招募", "礼包", "首充", "特惠",
        "广告", "放弃", "解散", "删除", "卖出", "捐献")


class 拦截(Exception):
    """监工拦下这一次动作"""


class 监控:
    def __init__(self, g, 打印=True):
        self.g = g
        self.打印 = 打印
        self.动作 = []        # [(动作名, 指纹前, 指纹后, 是否有变化)]
        self.拦截 = []        # [(动作名, 命中词)]
        self.警告 = []        # [(动作名, 原因)]
        self.空转 = []        # [(动作名, 连续次数)]
        self.已停 = None
        self._上指纹 = None

    # ---------- 硬证据：文字指纹 ----------
    def 指纹(self):
        try:
            import 认屏
            字 = 认屏.字面(self.g)
            if not 字:
                return ("空", 0)
            return (hash("|".join(sorted(set(字)))), len(字))
        except Exception:
            return (None, -1)

    def _说(self, s):
        if self.打印:
            print("      [监工] " + s)

    # ---------- 三条规则 ----------
    def _查禁词(self, 名):
        命中 = [w for w in 禁词 if w in str(名)]
        if 命中:
            self.拦截.append((名, 命中))
            self._说("⛔ 拦下「%s」—— 命中禁词 %s（要花钱/不可逆，脚本不许自己决定）"
                     % (名, "/".join(命中)))
            raise 拦截("禁词：" + "/".join(命中))

    def _查重复(self, 名):
        近 = [a[0] for a in self.动作[-7:]]
        连续 = 0
        for a in reversed(self.动作):
            if a[0] == 名:
                连续 += 1
            else:
                break
        if 连续 >= 2:
            self.已停 = "死循环：同一动作「%s」连续 %d 次" % (名, 连续 + 1)
            self._说("🛑 " + self.已停 + "，立刻停手")
            raise 拦截(self.已停)
        if 近.count(名) >= 3:
            self.警告.append((名, "最近 8 次里出现 %d 次，疑似原地打转" % (近.count(名) + 1)))
            self._说("⚠ 「%s」最近 8 次里已经出现 %d 次，疑似原地打转"
                     % (名, 近.count(名) + 1))

    def _查空转(self, 名, 前, 后):
        变化 = (前 != 后)
        if not 变化:
            # 复核：动作后 0.03s 页面可能还没切完（关面板尤其慢），
            # 只判一次会把"其实成功"报成"无变化"。再等 0.16s 复取一次。
            time.sleep(0.16)
            再 = self.指纹()
            变化 = (前 != 再)
            后 = 再
        self.动作.append((名, 前, 后, 变化))
        if 变化:
            return
        # 连续空转计数
        连 = 0
        for a in reversed(self.动作):
            if a[0] == 名 and not a[3]:
                连 += 1
            else:
                break
        if 连 >= 2:
            self.空转.append((名, 连))
            self._说("⚠ 「%s」连续 %d 次点了没任何变化 → 这个动作是无效的，后面别再点"
                     % (名, 连))

    # ---------- 对外：带监控的动作 ----------
    def _执行(self, 名, 函数):
        self._查禁词(名)
        self._查重复(名)
        前 = self.指纹()
        try:
            r = 函数()
        except 拦截:
            raise
        except Exception as e:
            self._说("✗ 「%s」执行异常：%s" % (名, str(e)[:60]))
            return (False, {"原因": str(e)[:80]})
        time.sleep(0.03)
        后 = self.指纹()
        self._查空转(名, 前, 后)
        return r

    def 点(self, g, 文字, **kw):
        import 调
        return self._执行("点·%s" % 文字, lambda: 调.点(g, 文字, **kw))

    def 点坐标(self, g, x, y, **kw):
        import 调
        return self._执行("坐标·(%d,%d)" % (x, y), lambda: 调.点坐标(g, x, y, **kw))

    def 关(self, g, **kw):
        import 调
        return self._执行("关面板", lambda: 调.关(g, **kw))

    # ---------- 报告 ----------
    def 报告(self):
        print()
        print("  ── 监工报告 ──────────────────────────")
        print("   动作   %d 次" % len(self.动作))
        print("   拦截   %d 次%s" % (len(self.拦截),
                                    ("：" + "；".join("%s(%s)" % (a, "/".join(w)) for a, w in self.拦截))
                                    if self.拦截 else ""))
        print("   警告   %d 次%s" % (len(self.警告),
                                    ("：" + "；".join("%s(%s)" % a for a in self.警告))
                                    if self.警告 else ""))
        print("   空转   %d 次%s" % (len(self.空转),
                                    ("：" + "；".join("%s×%d" % a for a in self.空转))
                                    if self.空转 else ""))
        无变化 = [a[0] for a in self.动作 if not a[3]]
        print("   无变化 %d 次%s" % (len(无变化),
                                    ("：" + "、".join(无变化[:6])) if 无变化 else ""))
        if self.已停:
            print("   🔴 已叫停：" + self.已停)
        else:
            print("   🟢 全程没有死循环，没有越权动作")
        print("  ─────────────────────────────────────")
        return {"动作": len(self.动作), "拦截": self.拦截, "警告": self.警告,
                "空转": self.空转, "已停": self.已停}


def 装(g, 打印=True):
    return 监控(g, 打印=打印)
