# -*- coding: utf-8 -*-
"""
验.py —— 只认硬证据的验证器（左总 2026-10-29 22:50 血的教训）

为什么必须单独有这个东西：
    今天所有误判都出在"验证"上，不在"操作"上。
    最典型的一次：点「40分」提交升级，第一次就成功了，但我拿 认屏.认() 判页面名，
    面板开/关都返回「封地主城」—— 于是连续三次把成功报成"点了但页面没变"。

    认屏 是"按文字规则猜页面"，它的用途是导航路由，**不是验证**。
    验证只认这三种证据：
        1. 具体文字出现 / 消失（「正在升级方士营」这种，不会模棱两可）
        2. 模型属性变化（canReward true→false、rewardIndex 0→1）
        3. 快照字段变化（升级中列表、建筑等级）

用法：
    import 验
    验.有(g, "正在升级方士营")                     # 现在有没有
    验.等(g, "正在升级方士营", 超时=2)              # 等到出现
    验.等消失(g, "升级方士营", 超时=2)              # 等到消失
    验.做(g, "点40分", lambda: 调.点坐标(g,490,800),
          验有="正在升级", 验无="有空闲的建筑队列")   # 执行 + 硬验证，返回 (成功, 明细)
"""
import time


def 字(g):
    """当前所有可见文字（原样，含重复）"""
    import 认屏
    return 认屏.字面(g)


def 有(g, 词):
    """某段文字现在在不在（子串匹配）"""
    try:
        return any(词 in w for w in 字(g))
    except Exception:
        return False


def 数(g, 词):
    """某段文字出现几次（判断"面板标题"和"队列条目"这种同名不同处很有用）"""
    try:
        return sum(1 for w in 字(g) if 词 in w)
    except Exception:
        return 0


def 等(g, 词, 超时=2.0, 间隔=0.05):
    """等到文字出现。返回 (成功, 耗时ms)"""
    t0 = time.time()
    while time.time() - t0 < 超时:
        if 有(g, 词):
            return (True, round((time.time() - t0) * 1000))
        time.sleep(间隔)
    return (False, round((time.time() - t0) * 1000))


def 等消失(g, 词, 超时=2.0, 间隔=0.05):
    """等到文字消失。返回 (成功, 耗时ms)"""
    t0 = time.time()
    while time.time() - t0 < 超时:
        if not 有(g, 词):
            return (True, round((time.time() - t0) * 1000))
        time.sleep(间隔)
    return (False, round((time.time() - t0) * 1000))


def 扫稳(g, 最少=30, 超时=1.2):
    """拿到"已经画完"的可点元素表。

    两个条件缺一不可：
      ① 连续两次扫出来条数一致（树不再重建）
      ② 条数达到 最少（只在 ① 上判会踩坑 —— 切页刚开始时是"稳定的空壳"，
         两次都是 0 也会被当成稳，于是"有没有可领奖励"就随机翻车）

    2026-10-29 23:20 实测：同一页签一会儿 9~10 个「领取」、一会儿 0 个，就是这个原因。
    """
    import 扫表
    t0 = time.time()
    e = []
    while time.time() - t0 < 超时:
        e = 扫表.扫(g, 等稳=True)
        if len(e) >= 最少:
            return e
        time.sleep(0.03)
    return e


# ---------------- 页签选中态（切页是否完成的确定判据） ----------------
# 2026-10-29 22:45 实测：页签文字节点的**上一层**带 selected 属性
# （政务 selected=True，其余 False），而且那层就是带 mousedown 的可点节点。
# 有了它就不用再猜"切页要等多久"—— 猜时长的结果就是一会儿 10 个领取、一会儿 0 个。
JS_选中 = r"""
(function(names){
  var L = window.frames[1].Laya, cur = null;
  (function walk(n,d){
    if(!n||d>45||cur) return;
    try{
      var t = (typeof n.text==="string") ? n.text : "";
      if(names.indexOf(t) >= 0){
        var p = n.parent;
        if(p && p.selected === true){ cur = t; return; }
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  })(L.stage,0);
  return JSON.stringify({选中: cur});
})
"""

默认页签 = ["政务", "日常任务", "英雄培养", "封地建设", "沙场点兵", "加官进爵"]


def 选中页签(g, 名单=None):
    """当前高亮的是哪个页签。返回页签名，读不到返回 None"""
    import json
    名单 = 名单 or 默认页签
    try:
        raw = g.eval(JS_选中.strip() + "(" + json.dumps(名单, ensure_ascii=False) + ")")
        d = raw if isinstance(raw, dict) else json.loads(raw)
        return d.get("选中")
    except Exception:
        return None


def 等选中(g, 名, 超时=1.5, 间隔=0.04):
    """等到指定页签变成选中态。返回 (成功, 耗时ms)"""
    t0 = time.time()
    while time.time() - t0 < 超时:
        if 选中页签(g, [名]) == 名 or 名 in (选中页签(g) or ""):
            return (True, round((time.time() - t0) * 1000))
        time.sleep(间隔)
    return (False, round((time.time() - t0) * 1000))


def 模型有(g, 气泡文字, 属性, 期望=None):
    """读模型属性；给了期望就比对。返回 (符合?, 实际值)"""
    import 模型
    d = 模型.读(g, 气泡文字, 属性)
    v = d.get("v")
    if 期望 is None:
        return (bool(d.get("ok")), v)
    return (v == 期望, v)


def 做(g, 名, 动作, 验有=None, 验无=None, 超时=2.0, 动作结果=None):
    """执行一个动作，并用硬证据判断成败。

    验有 / 验无：文字（可以给一个，也可以给列表）
    动作：无参函数，返回值不重要（真正的判据是验有/验无）
    返回 (成功, 明细dict)
    """
    要 = [验有] if isinstance(验有, str) else list(验有 or [])
    不要 = [验无] if isinstance(验无, str) else list(验无 or [])

    t0 = time.time()
    异常 = None
    try:
        动作结果 = 动作()
    except Exception as e:
        异常 = str(e)[:120]

    证据 = {"动作": 名, "验有": {}, "验无": {}}
    ok = 异常 is None

    for 词 in 要:
        r, ms = 等(g, 词, 超时=超时)
        证据["验有"][词] = {"成立": r, "等ms": ms}
        if not r:
            ok = False

    for 词 in 不要:
        r, ms = 等消失(g, 词, 超时=超时)
        证据["验无"][词] = {"成立": r, "等ms": ms}
        if not r:
            ok = False

    if 异常:
        证据["异常"] = 异常
    证据["总ms"] = round((time.time() - t0) * 1000)
    证据["ok"] = ok
    return (ok, 证据)


def 差(前, 后):
    """两份快照的差异（只列变了的字段）"""
    出 = {}
    for k in set(list(前.keys()) + list(后.keys())):
        a, b = 前.get(k), 后.get(k)
        if a != b:
            出[k] = {"前": a, "后": b}
    return 出


def 主():
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        import 认屏
        print("当前页面（仅供导航参考，不作验证用）：%s" % 认屏.认(g))
        字表 = 字(g)
        print("可见文字 %d 条，前 12 条：" % len(字表))
        for w in list(dict.fromkeys(字表))[:12]:
            print("   %s" % w[:40])
        for 词 in ("正在升级", "升级方士营", "有空闲的建筑队列", "可领取"):
            print("  「%s」现在有吗：%s（%d 处）" % (词, 有(g, 词), 数(g, 词)))
    finally:
        try:
            g.close()
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
