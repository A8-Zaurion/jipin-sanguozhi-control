# -*- coding: utf-8 -*-
"""导图.py —— 把 决策树.md 生成 XMind

一套给左总看的图 + 一套 AI 自查图：
    默认         只导出「## 骨架」这一节 → 决策树.xmind（**左总唯一看的那张，59 节点**）
    加参数 全     导出全部小节 → 临时排查用（含操作细节/判定/坑），**别放根目录**

【2026-11-10 21:4x 左总合并口径】
    原话：「你把这两个决策树合并一下，一个太简单，一个太复杂了，我要的是决策树！
           不是看不懂的东西」
    ⇒ 旧 37 骨架图 + 672 全量图已合并成一张骨架：保留板块全貌，但每条写成
      「条件 → 做什么 → 得到什么 / 什么时候收手」，不写坐标、不写按钮点几次、
      不写报错排查。全量图已删，要排查自己跑 `python 导图.py 全` 临时生成。

【2026-11-09 20:4x 左总新定，覆盖了 11-07 的粒度】
    左总原话："不用做的太细了，不需要每个按键按哪里这么细…这只是一个决策，
              需要的是大概的内容，就是点哪个方向以后呈现什么东西；
              至于怎么点、python 代码怎么操作，这是你自己的事。
              决策树是给我看的…把所有的点击类都全写上去我看不懂、也不知道怎么审查。"
    所以简版图的唯一渲染源改成 md 里的「骨架」一节（只放方向 → 呈现什么）；
    各板块「操作」小节的坐标/按钮/点法仍是 md 里的细节，只给 AI 和代码用，不再进简版图。
    md 仍是唯一源，绝不由 XMind 反向覆盖；左总改图后只合并「方向层」差异进骨架节。

用法：
    python 导图.py               # 骨架图 → ../决策树.xmind
    python 导图.py 全            # 全量 → ../决策树_全量.xmind
    python 导图.py 全 别的.md     # 指定源

markdown 写法（脚本才认得）：
    # 标题            → 中心主题（只认第一个）
    ## ### ####       → 分支层级
    - 列表项          → 节点；每缩进 2 个空格降一级
    > 引用            → 跳过
    ## 标题含「骨架」 → 简版图只渲染这一节，并把它的一级板块挂到中心主题下
    全量模式仍按老规则：标题含「操作」的小节标记进图，其余小节也全保留
"""
import json
import os
import re
import sys
import uuid
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
根目录 = os.path.dirname(HERE)


def 清(t):
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", t)
    t = re.sub(r"`(.+?)`", r"\1", t)
    t = re.sub(r"\[(.+?)\]\(.+?\)", r"\1", t)
    return t.strip()


def 新节点(标题, 进图=False):
    return {"id": uuid.uuid4().hex, "title": 标题,
            "attributedTitle": [{"text": 标题}], "进图": 进图, "kids": []}


def 解析(md路径, 只骨架=False):
    根 = None
    栈 = []
    节内进图 = False        # 当前 ### 小节是否算"操作"
    在骨架 = False          # 当前 ## 大节是不是「骨架」那一节（简版图只认它）
    上一列表 = None         # 最近的列表节点，用来接住缩进续行
    统计 = {"标题": 0, "列表": 0, "跳过": 0, "续行": 0}

    with open(md路径, encoding="utf-8") as f:
        行们 = f.readlines()

    for 原 in 行们:
        去 = 原.rstrip("\n").strip()
        if not 去 or 去.startswith(">") or 去.startswith("```"):
            if 去:
                统计["跳过"] += 1
            continue

        m = re.match(r"^(#{1,6})\s+(.*)$", 去)
        if m:
            层 = len(m.group(1))
            标题 = 清(m.group(2))
            if not 标题:
                continue
            统计["标题"] += 1
            上一列表 = None
            if 根 is None and 层 == 1:
                根 = 新节点(标题, True)
                栈 = [(0, 根)]
                continue
            if 根 is None:
                根 = 新节点("未命名", True)
                栈 = [(0, 根)]
            if 层 == 2:
                在骨架 = ("骨架" in 标题)
            # ## 是板块容器（本身不算内容，靠子节点活着），### 看是不是「操作」
            if 层 <= 2:
                进 = (层 == 1)     # 只有中心主题强制保留
                节内进图 = False
            elif 层 == 3:
                # 含「操作」的小节才进图；标题里写「不进图」的一律排除
                进 = ("操作" in 标题) and ("不进图" not in 标题)
                节内进图 = 进
            else:
                进 = 节内进图
            # 简版图：骨架节以外的一切都不进图（细节仍留在 md 里，给 AI 用）
            if 只骨架 and not 在骨架 and 层 >= 2:
                进 = False
                节内进图 = False
            while 栈 and 栈[-1][0] >= 层:
                栈.pop()
            节 = 新节点(标题, 进)
            栈[-1][1]["kids"].append(节)
            栈.append((层, 节))
            continue

        m = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$", 原.rstrip("\n"))
        if m:
            缩进 = len(m.group(1).replace("\t", "  "))
            层 = 10 + 缩进 // 2
            文 = 清(m.group(3))
            if not 文:
                continue
            统计["列表"] += 1
            if 根 is None:
                根 = 新节点("未命名", True)
                栈 = [(0, 根)]
            while 栈 and 栈[-1][0] >= 层:
                栈.pop()
            节 = 新节点(文, 节内进图 or (只骨架 and 在骨架))
            栈[-1][1]["kids"].append(节)
            栈.append((层, 节))
            上一列表 = 节
            continue

        # 列表项的缩进续行 → 并进上一节点，避免长说明被静默丢掉。
        # 2026-11-09 20:5x 实测：商店/国家写成两行时第二行整段消失，图上只剩半句。
        if (上一列表 is not None and 原[:1] in (" ", "\t")
                and (节内进图 or (只骨架 and 在骨架))):
            文2 = 清(去)
            if 文2:
                上一列表["title"] += 文2
                上一列表["attributedTitle"] = [{"text": 上一列表["title"]}]
                统计["续行"] += 1
                continue

        统计["跳过"] += 1

    return 根, 统计


def 剪枝(n, 全量):
    """去掉不进图的节点；一个子节点都不剩的分支也去掉。"""
    子 = []
    for c in n.get("kids") or []:
        子.append(剪枝(c, 全量))
    n["kids"] = [c for c in 子 if c is not None]
    if 全量:
        return n
    if n["进图"] or n["kids"]:
        return n
    return None


def 扁(n):
    """「操作」那层壳没必要留着：它只有一个孩子链时，直接把条目提升上来。"""
    for c in n.get("kids") or []:
        扁(c)
    kids = n.get("kids") or []
    if len(kids) == 1 and "操作" in (kids[0].get("title") or ""):
        n["kids"] = kids[0].get("kids") or []
    return n


def 取骨架(n):
    """简版图：只留「骨架」这一支，并把它的一级板块直接挂到中心主题下。"""
    for c in n.get("kids") or []:
        if "骨架" in (c.get("title") or ""):
            n["kids"] = c.get("kids") or []
            return True
    return False


def 收尾(n):
    子 = n.pop("kids", [])
    n.pop("进图", None)
    if 子:
        n["children"] = {"attached": [收尾(c) for c in 子]}
    return n


def 写包(根, 输出路径, 标题):
    sheet = {
        "id": uuid.uuid4().hex,
        "class": "sheet",
        "title": 标题,
        "rootTopic": 收尾(根),
        "topicPositioning": "fixed",
        "theme": {},
    }
    sheet["rootTopic"]["class"] = "topic"
    sheet["rootTopic"]["structureClass"] = "org.xmind.ui.logic.right"

    内容 = json.dumps([sheet], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    元数据 = json.dumps({"dataStructureVersion": "2",
                       "creator": {"name": "导图.py", "version": "2.0"},
                       "layoutEngineVersion": "3"}).encode("utf-8")
    清单 = json.dumps({"file-entries": {"content.json": {}, "metadata.json": {}}},
                    separators=(",", ":")).encode("utf-8")

    # ★ 2026-11-08 23:5x：不再 os.remove 旧文件 —— 那一步在某些环境下会被 safe-delete
    #   拦成 "trash 操作失败"（xmind 正开着/回收站不可用），白白整份图生成不出来。
    #   ZipFile(mode="w") 本来就会截断重建，直接覆盖写就行。
    with zipfile.ZipFile(输出路径, "w", zipfile.ZIP_DEFLATED) as w:
        w.writestr("content.json", 内容)
        w.writestr("metadata.json", 元数据)
        w.writestr("manifest.json", 清单)


def 数(根):
    总 = [0]
    深 = [0]

    def 走(n, d):
        总[0] += 1
        深[0] = max(深[0], d)
        for c in ((n.get("children") or {}).get("attached") or []):
            走(c, d + 1)
    走(根, 1)
    return 总[0], 深[0]


def 主():
    a = sys.argv[1:]
    全量 = bool(a and a[0] in ("全", "all"))
    if 全量:
        a = a[1:]
    源 = a[0] if a else os.path.join(HERE, "决策树.md")
    if not os.path.isabs(源):
        源 = os.path.join(HERE, 源)
    if not os.path.exists(源):
        print("找不到 %s" % 源)
        return 2

    默认出 = os.path.join(根目录, "决策树_全量.xmind" if 全量 else "决策树.xmind")
    出 = a[1] if len(a) > 1 else 默认出

    根, 统计 = 解析(源, 只骨架=not 全量)
    if 根 is None:
        print("这个 markdown 里没有内容")
        return 2

    # 先留一份全量用于统计，再按模式剪枝
    import copy
    全量根 = copy.deepcopy(根)
    剪 = 剪枝(根, 全量)
    if 剪 is None:
        print("剪完什么都不剩：检查 md 里有没有「## 骨架」或「### 操作」小节")
        return 1
    if not 全量:
        剪 = 扁(剪)
        if not 取骨架(剪):
            # 老 md 没有骨架节：退回 11-07 的老口径，别生成一张空图
            print("⚠ 没找到「## 骨架」→ 退回老口径（各板块「操作」小节）")
            老根, _ = 解析(源)
            剪 = 扁(剪枝(老根, False))

    写包(剪, 出, "全量" if 全量 else "决策方向")

    with zipfile.ZipFile(出) as z:
        if z.testzip() is not None:
            print("🔴 zip 写坏了")
            return 1
        d = json.loads(z.read("content.json").decode("utf-8"))
    总, 深 = 数(d[0]["rootTopic"])
    全量数 = 数(收尾(全量根))[0]

    print("源文件：%s（标题 %d、列表 %d、续行 %d、跳过 %d）"
          % (os.path.basename(源), 统计["标题"], 统计["列表"],
             统计["续行"], 统计["跳过"]))
    print("模式：%s" % ("全量（含操作细节/判定/坑/待确认）"
                     if 全量 else "骨架（每个是干啥的）"))
    print("已生成：%s" % 出)
    print("节点 %d 个（全量为 %d 个），最深 %d 层" % (总, 全量数, 深))
    print("一级分支：")
    for c in d[0]["rootTopic"].get("children", {}).get("attached") or []:
        子 = len((c.get("children") or {}).get("attached") or [])
        print("   %-24s %d" % (c["title"], 子))
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
