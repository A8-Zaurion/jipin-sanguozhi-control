# -*- coding: utf-8 -*-
"""
图标.py —— 图标词典：把"看图猜"变成"查表"

左总 22:16 的要求：「不要靠量的累积，要质的飞跃，就像今天挖出 JS 那样」。
今天的两次质变是：截图猜坐标 → 读 UI 树文字 → 读节点 skin。
还剩下的"量的累积"就是：**纯图标每次都要截图让模型看百分比**，看一次 1~3 秒，还会看错。

本模块把它变成查表：
  1. 扫(g)      一次遍历场景，收集所有 skin 及其位置（15ms，0 截图）
  2. 查(g, 语义) 词典里查"返回""确认""资源气泡"… → 直接得到坐标
  3. 学(皮肤, 语义) 遇到新的图标，学一次，写进 记忆/图标词典.json，永久有效

词典存在 记忆/图标词典.json，可人工编辑。key 是 skin 的关键片段（不区分大小写包含匹配）。
"""
import json
import os

词典路径 = os.path.join("记忆", "图标词典.json")

JS = r"""
(function(kw){
  var L = window.frames[1].Laya, P = L.Point;
  var out = [], n = 0;
  function walk(node, d){
    if (!node || d > 40 || n > 20000) return;
    if (node.visible === false || node.alpha === 0) return;
    n++;
    var sk = null;
    try { sk = node.skin; } catch(e){}
    if (typeof sk === "string" && sk){
      try {
        var w = node.width || 0, h = node.height || 0;
        if (w > 6 && h > 6){
          var a = node.localToGlobal(new P(0, 0));
          out.push({sk: sk, cls: ((node.constructor && node.constructor.name) || "?").slice(0,10),
                    x0: a.x, y0: a.y, x1: a.x + w, y1: a.y + h, w: w, h: h});
        }
      } catch(e){}
    }
    var ch = node._childs || node.children;
    if (ch) for (var i = 0; i < ch.length; i++) walk(ch[i], d + 1);
  }
  walk(L.stage, 0);
  return JSON.stringify({n: n, hits: out});
})
"""

# 今天实测学到的语义（第一次铺底）
默认词典 = {
    "btn_back": "返回",
    "btn_ok_s": "确认小按钮",
    "btn_ok": "确认",
    "btn_33": "关闭",
    "btn_30": "顶部标签",
    "icon_paopao01": "资源气泡",
    "icon_paopao02": "资源气泡",
    "icon_paopao03": "资源气泡",
    "icon_paopao48": "自动训练",
    "actpay": "充值广告（禁止点击）",
    "home_": "封地建筑",
    "icon_activity": "活动入口",
}


def 扫(g):
    """当前屏幕所有带 skin 的节点（舞台坐标）"""
    import 连接
    raw = g.eval("(%s)()" % JS.strip())
    if not raw:
        return []
    return json.loads(raw).get("hits", [])


def _读词典():
    if not os.path.exists(词典路径):
        return dict(默认词典)
    try:
        with open(词典路径, encoding="utf-8") as f:
            d = json.load(f)
        m = dict(默认词典)
        m.update(d)
        return m
    except Exception:
        return dict(默认词典)


def _存词典(d):
    os.makedirs("记忆", exist_ok=True)
    with open(词典路径, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


def 学(skin, 语义):
    d = _读词典()
    d[skin] = 语义
    _存词典(d)
    return d


def 查(g, 语义, 全部=False):
    """按语义找图标，返回 [(skin, 点x, 点y)]（CSS 坐标）"""
    import 找字
    d = _读词典()
    命 = [sk for sk, 义 in d.items() if 义 == 语义]
    if not 命:
        return []
    出 = []
    for h in 扫(g):
        for k in 命:
            if k in h["sk"].lower():
                cx, cy = 找字.转((h["x0"] + h["x1"]) / 2, (h["y0"] + h["y1"]) / 2)
                出.append((h["sk"], cx, cy))
                break
    return 出


def 未识别的(g):
    """当前屏幕上词典里没有的 skin —— 这些才需要我看一次图去学"""
    d = _读词典()
    出 = []
    for h in 扫(g):
        sk = h["sk"].lower()
        if not any(k in sk for k in d):
            出.append(h["sk"])
    return sorted(set(出))


def 报表(g):
    import 找字
    线 = []
    for h in 扫(g):
        cx, cy = 找字.转((h["x0"] + h["x1"]) / 2, (h["y0"] + h["y1"]) / 2)
        if 0 < cx < 424 and 0 < cy < 754:
            线.append("  %-38s 点(%4d,%4d) %3dx%-3d" % (h["sk"][-38:], cx, cy, h["w"], h["h"]))
    return "\n".join(线)


if __name__ == "__main__":
    import sys
    import 连接
    import 一键
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        一键.装(g)
        if len(sys.argv) >= 3 and sys.argv[1] == "学":
            学(sys.argv[2], sys.argv[3])
            print("已学：%s = %s" % (sys.argv[2], sys.argv[3]))
        elif len(sys.argv) >= 2 and sys.argv[1] == "查":
            print("查「%s」→" % sys.argv[2], 查(g, sys.argv[2]))
        elif len(sys.argv) >= 2 and sys.argv[1] == "未知":
            for s in 未识别的(g):
                print("  ", s)
        else:
            print("屏幕上的图标：")
            print(报表(g))
            print("\n未识别（需要学一次）：")
            for s in 未识别的(g)[:12]:
                print("  ", s)
    finally:
        g.close()
