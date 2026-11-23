# -*- coding: utf-8 -*-
"""
政务.py —— 一条命令做完一条政务任务（2026-10-30 左总当面教的流程）

左总的原话：
    「直接点击前往呀，这就是政务」
    「前往以后就要派兵点这个」（地图上那个弧线箭头，文字也叫「前往」）
    「点击部队可以前往，可以选一个或者多个」
    「可以捐赠」「交付任务」

完整链路（今天全部实测走通，每一步按真实位置点，不写死坐标）：
    1. 任务面板 →「政务」页签
    2. 选中任务 → 点底部「前往」   → 跳到世界地图，视野落在任务城池
    3. 点地图上的「前往」图标       → 弹出「前往<城池>」派兵面板
    4. 点部队卡片（可多选）         →「已选择部队0」变 1
    5. 点「出发」                  → 面板关闭，部队行军过去
    6. 点功能条上的「捐赠」         → 弹「上缴资源」（默认就是最小值）
    7. 点面板底部「捐赠」           →「捐献成功」，木材 -9000
    8. 回面板点「交付任务」         → 弹「政务评定」
    9. 点「领取奖励」               → 飘 +266 / +2000，任务消失

今天实测账（支援濮阳）：
    木材 110万 → 109万；任务 0/9000 → 18000/9000（会超额累计，不停在 9000）
    交付后评定「马马虎虎」，奖励 +266 功勋、+2000 铜钱

用法：
    import 政务
    政务.做(g)           # 做第一条并交付
    政务.做(g, 序号=1)   # 第二条
    政务.交付(g)         # 任务已完成时，只做交付 + 领奖
"""
import time


def _说(打印, s):
    if 打印:
        print("   " + s)


def 交付(g, 打印=True):
    """任务已完成时：点「交付任务」→「领取奖励」。返回 (成功, 明细)"""
    import 调
    import 验
    t0 = time.time()
    记 = {}
    # 交付任务按钮在底部（同名可能有多颗），取最靠下那个点（2026-10-30 实测最稳）
    o = _字位含(g, "交付任务", -1)
    if o:
        调.鼠标点(g, o["x"] + o["w"] // 2, o["y"] + o["h"] // 2, 后等=0.9)
    else:
        ok, d = 调.点字(g, "交付任务", 后等=0.8)
        if not ok:
            return (False, {"原因": "找不到「交付任务」按钮（任务可能还没完成）",
                            "总ms": round((time.time() - t0) * 1000)})
    _说(打印, "已点交付任务")
    # 结算弹窗（标题「政务完成」）会**盖住整个任务面板**，不领掉后面所有点击都打在弹窗上，
    # 表现就是"点了没反应"（2026-10-30 08:22 踩过：连点三次接受任务全无效）。
    有弹窗, _ = 验.等(g, "政务完成", 3.0)
    if not 有弹窗:
        有弹窗, _ = 验.等(g, "领取奖励", 1.0)
    if 有弹窗:
        记["评定"] = next((w for w in ("完美", "极好", "很好", "不错", "可圈可点", "马马虎虎")
                          if 验.有(g, w)), "?")
        # ★ 等弹窗标题稳定 + 停 0.4s 让按钮就位，再点「领取奖励」。
        #   太早点会撞上未渲染的残留节点 → 点到错节点 → 弹窗关不掉（2026-10-30 13:xx 多次踩过）。
        #   多颗同名节点取最靠下那颗（真弹窗按钮 y~841），点完验证，没关就重试一次。
        time.sleep(0.4)
        for _ in range(2):
            ro = _字位含(g, "领取奖励", -1)
            if not ro:
                break
            调.鼠标点(g, ro["x"] + ro["w"] // 2, ro["y"] + ro["h"] // 2, 后等=0.9)
            time.sleep(0.5)
            if not 验.有(g, "政务完成") and not 验.有(g, "领取奖励"):
                break
        if 验.有(g, "政务完成"):
            记["警告"] = "政务完成弹窗没关掉（奖励可能没领）"
    # 成功判据：交付任务按钮消失（任务已交、列表已刷新）。
    ok, ms = 验.等消失(g, "交付任务", 2.5)
    记["总ms"] = round((time.time() - t0) * 1000)
    记["ok"] = bool(ok)
    if not ok:
        记["原因"] = "交付后「交付任务」按钮还在"
    return (ok, 记)


def 做(g, 序号=0, 打印=True):
    """做一条政务任务：前往 → 派兵 → 捐赠 → 交付 → 领奖。返回 (成功, 明细)"""
    import 调
    import 验

    t0 = time.time()
    记 = {"序号": 序号}

    # 1. 打开任务面板
    if not 验.有(g, "加官进爵"):
        调.点(g, "任务")
        ok, ms = 验.等(g, "加官进爵", 2.5)
        if not ok:
            return (False, {"原因": "任务面板没打开", "总ms": round((time.time() - t0) * 1000)})
    调.点字(g, "政务", 后等=0.2)
    ok, ms = 验.等选中(g, "政务", 1.0)
    if not ok:
        return (False, {"原因": "没切到政务页签", "总ms": round((time.time() - t0) * 1000)})
    _说(打印, "政务页签已选中（%dms）" % ms)

    # 2. 选中第 N 条
    条目 = _列任务条目(g)
    记["任务"] = [o["文"][:24] for o in 条目]
    if not 条目:
        return (False, {"原因": "政务页没读到任务条目", "总ms": round((time.time() - t0) * 1000)})
    目标 = 条目[min(序号, len(条目) - 1)]
    _说(打印, "选中：%s" % 目标["文"][:24])
    调.鼠标点(g, 目标["x"] + 40, 目标["y"] + 40, 后等=0.3)

    # 2.5 底部按钮是个状态机：没接 →「接受任务」；接了就变「前往」；做完了变「交付任务」。
    #     不先接受直接点「前往」是点不到的（2026-10-30 实测）。
    if 验.有(g, "接受任务"):
        # ⚠ 面板上「接受任务」有两个同名节点，必须点**最靠下**那个底部按钮
        #   （2026-10-30 08:20 实测：用调.点字取第一个，点完底部不变「前往」）
        o = _字位含(g, "接受任务", -1)
        if o:
            调.鼠标点(g, o["x"] + o["w"] // 2, o["y"] + o["h"] // 2, 后等=0.6)
        ok接, _ = 验.等(g, "前往", 2.0)
        _说(打印, "已接受任务")
        if not ok接:
            return (False, {"原因": "点了「接受任务」但底部没变成「前往」",
                            "总ms": round((time.time() - t0) * 1000)})

    # 3. 前往 → 跳地图（点一次可能被面板刷新吞掉，最多试 3 次）
    跳了 = False
    for 次 in range(3):
        ok, d = 调.点字(g, "前往", 后等=0.6)
        if not ok:
            return (False, {"原因": "找不到底部「前往」：%s" % d,
                            "总ms": round((time.time() - t0) * 1000)})
        跳了, ms = 验.等(g, "马贼", 4.0)
        if 跳了:
            break
        _说(打印, "第%d次点「前往」没跳地图，重试" % (次 + 1))
    if not 跳了:
        return (False, {"原因": "点「前往」3 次都没跳到世界地图",
                        "总ms": round((time.time() - t0) * 1000)})
    _说(打印, "已到世界地图（%dms）" % ms)

    # 3.5 按任务类型分流（2026-10-30 实测：两类任务走的路完全不同）
    #     建设类（文案含"建设度"）：功能条「建设」→ 总览「建设」→ 选档位 → 排队，**不用派兵**
    #     捐赠类（文案含"捐赠"）  ：地图「前往」图标 → 派兵 → 出发 → 捐赠
    if "建设度" in 目标["文"]:
        记["类型"] = "建设"
        ok建, 建记 = 建设(g, 打印=打印)
        记["建设"] = 建记
        if not ok建:
            记["原因"] = "建设失败：%s" % 建记.get("原因")
            记["总ms"] = round((time.time() - t0) * 1000)
            return (False, 记)
        # 建设完直接去交付（跳过派兵/捐赠）
        return _收尾交付(g, 目标, 记, t0, 打印)

    记["类型"] = "捐赠"
    # 4. 地图上的「前往」图标 → 派兵面板
    ok, d = 调.点字(g, "前往", 后等=0.6)
    ok2, ms2 = 验.等(g, "出发", 2.0)
    if not ok2:
        return (False, {"原因": "点地图「前往」图标后没出现派兵面板",
                        "总ms": round((time.time() - t0) * 1000)})
    _说(打印, "派兵面板已开（%dms）" % ms2)
    for w in 验.字(g):
        if w.startswith("前往") and len(w) > 2:
            记["目标城池"] = w[2:]
            break

    # 5. 选部队
    已选 = _选部队(g)
    if 已选 <= 0:
        return (False, {"原因": "点部队卡片后「已选择部队」还是 0（三支可能都在外面）",
                        "已派兵": False, "总ms": round((time.time() - t0) * 1000)})
    _说(打印, "已选择部队%d" % 已选)

    # 6. 出发
    ok, d = 调.点字(g, "出发", 后等=0.6)
    if not ok:
        return (False, {"原因": "点不到「出发」：%s" % d,
                        "总ms": round((time.time() - t0) * 1000)})
    验.等消失(g, "出发", 2.0)
    _说(打印, "部队已出发")
    记["已派兵"] = True

    # 7. 捐赠（面板默认最小值，不额外加）
    ok, d = 调.点字(g, "捐赠", 后等=0.8)
    if not ok:
        return (False, {"原因": "找不到「捐赠」按钮：%s" % d, "已派兵": True,
                        "总ms": round((time.time() - t0) * 1000)})
    有面板, _ = 验.等(g, "上缴资源", 2.0)
    if not 有面板:
        return (False, {"原因": "点「捐赠」后没弹「上缴资源」面板", "已派兵": True,
                        "总ms": round((time.time() - t0) * 1000)})
    _说(打印, "上缴资源面板已开")

    ok, d = _点提交捐赠(g)
    if not ok:
        return (False, {"原因": "点提交捐赠失败：%s" % d,
                        "总ms": round((time.time() - t0) * 1000)})
    ok, ms = 验.等(g, "捐献成功", 2.0)
    if not ok:
        return (False, {"原因": "没出现「捐献成功」",
                        "总ms": round((time.time() - t0) * 1000)})
    _说(打印, "捐献成功（%dms）" % ms)
    记["已捐献"] = True

    # 8. 回面板交付
    return _收尾交付(g, 目标, 记, t0, 打印)


def _收尾交付(g, 目标, 记, t0, 打印):
    """回任务面板选中该条 → 交付 → 领奖。两条路（建设/捐赠）共用"""
    import 调
    import 验
    time.sleep(0.6)
    if not 验.有(g, "加官进爵"):
        调.点(g, "任务")
        验.等(g, "加官进爵", 2.5)
    调.点字(g, "政务", 后等=0.2)
    验.等选中(g, "政务", 1.0)
    # ★ 回面板后任务列表位置可能变了，必须按任务名重新定位卡片，不能沿用前往前的旧坐标
    #   （2026-10-30 13:xx 踩过：用旧 y 点空 → 任务没选中 → 交付打不开政务完成弹窗）
    要名 = (目标.get("文") or "")[:5]
    条目 = _列任务条目(g)
    选 = next((o for o in 条目 if 要名 and 要名 in (o.get("文") or "")), None)
    if 选 is None and 条目:
        选 = 条目[0]
    if 选:
        调.鼠标点(g, 选["x"] + 40, 选["y"] + 40, 后等=0.4)

    ok2, 交记 = 交付(g, 打印=打印)
    记["交付"] = 交记
    记["总ms"] = round((time.time() - t0) * 1000)
    记["ok"] = bool(ok2)
    if not ok2:
        记["原因"] = 交记.get("原因", "交付失败")
    return (ok2, 记)


def 建设(g, 打印=True):
    """建设类政务：「前往」→ 功能条「建设」→ 总览底部「建设」→ 选最低档 → 点排队按钮。

    今天实测（建设邯郸）：
        功能条「建设」    (356,588) 66x66
        总览底部「建设」  = 同名节点里最靠下那个
        档位「略尽绵力」  100%消耗（还有偷工减料/兢兢业业/全力以赴/大兴土木）
        排队按钮文字是「8分20秒 建设」——**随倒计时变化，不能用等号匹配**，
                        要按"含建设 且 y>800 且长度>2"找。
        ⚠ 左边那个「9 立即完成」要花元宝，永不点。
    结果：建设度 +64（任务只要 20），资源 80万 → 79万，任务立刻变可交付。
    """
    import 调
    import 验
    t0 = time.time()
    记 = {}

    # 1. 地图功能条上的「建设」（面板底部那个才是入口，这里取最靠上的功能条按钮）
    if not 验.有(g, "城池建筑总览"):
        # 用 调.点字（会往上找 3 层拿真正的可点祖先），别用 _字位含 取第一个 ——
        # 实测取第一个会点到地图上别处的同名文字，总览压根不弹（08:25 踩过）
        ok1, d1 = 调.点字(g, "建设", 后等=0.8)
        if not ok1:
            return (False, {"原因": "地图上点不到「建设」：%s" % d1,
                            "总ms": round((time.time() - t0) * 1000)})
        ok, ms = 验.等(g, "城池建筑总览", 2.5)
        if not ok:
            return (False, {"原因": "点「建设」后没弹城池建筑总览", "总ms": round((time.time() - t0) * 1000)})
        _说(打印, "城池建筑总览已开（%dms）" % ms)

    # 2. 总览底部的「建设」是**位图文字**：调.字位/按文字找都扫不到（扫到的那个
    #    text="建设" 是地图功能条按钮，重复开总览=没反应）。只能按舞台固定坐标点。
    #    ★ 关键前提（2026-10-30 13:xx 实测）：按钮是否可点取决于当前页签有没有"可建建筑"！
    #      「1级建筑」页签常全满级 → 建设按钮灰、点了纹丝不动；
    #      「2级建筑」页签建筑 4~6 级可建 → 建设按钮亮、一点就开筑城。
    #    所以在点之前先切到 2 级建筑页签；两页签都试一次（有些城可建的在 1 级）。
    #    建设按钮固定在舞台 (323,882) —— 面板居中，这个坐标与窗口大小无关，稳定。
    time.sleep(0.6)
    建设点 = (323, 882)

    def _点建设():
        调.鼠标点(g, 建设点[0], 建设点[1], 后等=0.8)
        return 验.等(g, "筑城", 3.0)

    已切二级 = False
    if 验.有(g, "2级建筑"):
        调.点字(g, "2级建筑", 后等=0.7)
        已切二级 = True
        time.sleep(0.4)
    ok, ms = _点建设()
    if not ok and 已切二级:
        # 二级不可建就切回一级再点一次
        调.点字(g, "1级建筑", 后等=0.6)
        time.sleep(0.4)
        ok, ms = _点建设()
    记["切二级"] = 已切二级
    if not ok:
        return (False, {"原因": "点总览底部「建设」后没进筑城面板（两个建筑页签都无可建项/本城施工中）",
                        "总ms": round((time.time() - t0) * 1000)})
    _说(打印, "筑城面板已开（%dms）" % ms)

    # 3. 选最低档（最省钱），不选立即完成
    调.点字(g, "略尽绵力", 后等=0.3)
    _说(打印, "已选「略尽绵力」（100%消耗）")

    # 4. 排队按钮 = 含「建设」且 y>800 且长度>2（文字形如「8分20秒 建设」，会随倒计时变）
    o = _字位含(g, "建设", -1, 只长文=True)
    if not o:
        return (False, {"原因": "找不到排队建设按钮", "总ms": round((time.time() - t0) * 1000)})
    _说(打印, "点排队建设（%s）" % o.get("文", ""))
    调.鼠标点(g, o["x"] + o["w"] // 2, o["y"] + o["h"] // 2, 后等=1.0)

    ok, ms = 验.等消失(g, "筑城", 2.5)
    记["总ms"] = round((time.time() - t0) * 1000)
    记["ok"] = bool(ok)
    if not ok:
        记["原因"] = "筑城面板没关（建设没提交上）"
    return (ok, 记)


def _底部可用(g, 文字):
    """读同名节点里**最靠下**那个按钮的可用状态：ok / disabled / nobtn / none

    为什么不能直接用 调.可用：它读的是第一个同名节点（地图功能条上的「建设」），
    不是总览底部那个 —— 施工期间这两个状态不一样，用错了就会误判成"可以点"。
    """
    JS = r"""(function(want){
      var L = window.frames[1].Laya, 最下 = null, 最下y = -1;
      (function w(n,d,vis){
        if(!n||d>45)return; if(!vis||n.visible===false)return;
        try{ if(n.text===want){ var pt=n.localToGlobal(new L.Point(0,0));
          if(pt.y>最下y){ 最下y=pt.y; 最下=n; } } }catch(e){}
        var c=n._childs||n.children; if(c)for(var i=0;i<c.length;i++)w(c[i],d+1,true);
      })(L.stage,0,true);
      if(!最下) return "none";
      var p=最下, 灰=false, 禁=false, 有钮=false;
      for(var k=0;k<4&&p;k++){
        try{ if((p.width>40&&p.height>20)&&("gray" in p||"disabled" in p)){
          有钮=true; if(p.gray===true)灰=true; if(p.disabled===true)禁=true; } }catch(e){}
        p=p.parent;
      }
      if(!有钮) return "nobtn";
      if(灰||禁) return "disabled";
      return "ok";
    })()"""
    try:
        r = g.eval(JS)
    except Exception:
        return "none"
    return r if isinstance(r, str) else "none"


def _字位精确(g, 词, 取=0):
    """找 text 精确等于 词 的节点（返回 {x,y,w,h}）。取=0 第一个，取=-1 最靠下那个。

    和 _字位含 的区别：精确匹配，不会被「8分20秒 建设」这种倒计时按钮劫持。
    城池建筑总览底部的「建设」入口是精确=‘建设’ 的按钮，必须用这个。
    """
    import json
    JS = r'''(function(want){var L=window.frames[1].Laya,out=[];
      (function w(n,d,vis){if(!n||d>45)return;if(!vis||n.visible===false)return;
        try{var t=(typeof n.text==="string")?n.text:"";
          if(t===want){
            var pt=n.localToGlobal(new L.Point(0,0));
            out.push({x:Math.round(pt.x),y:Math.round(pt.y),
                      w:Math.round(n.width||0),h:Math.round(n.height||0)});}}catch(e){}
        var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1,true);})(L.stage,0,true);
      return JSON.stringify(out);})'''
    try:
        a = json.loads(g.eval(JS + "(%s)" % json.dumps(词, ensure_ascii=False)))
    except Exception:
        return None
    if not a:
        return None
    选 = a[0] if 取 == 0 else max(a, key=lambda t: t["y"])
    return dict(选)


def _字位含(g, 词, 取=0, 只长文=False):
    """找文字包含某个词的节点（返回 {x,y,w,h,文}）。取=0 第一个，取=-1 最靠下那个。

    为什么要"包含"而不是等号：排队按钮的文字是「8分20秒 建设」，倒计时一直在变。
    """
    import json
    JS = r'''(function(want,长文){var L=window.frames[1].Laya,out=[];
      (function w(n,d,vis){if(!n||d>45)return;if(!vis||n.visible===false)return;
        try{var t=(typeof n.text==="string")?n.text:"";
          if(t&&t.indexOf(want)>=0&&(!长文||t.length>2)){
            var pt=n.localToGlobal(new L.Point(0,0));
            out.push({t:t,x:Math.round(pt.x),y:Math.round(pt.y),
                      w:Math.round(n.width||0),h:Math.round(n.height||0)});}}catch(e){}
        var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1,true);})(L.stage,0,true);
      return JSON.stringify(out);})'''
    try:
        a = json.loads(g.eval(JS + "(%s,%s)" % (json.dumps(词, ensure_ascii=False),
                                                "true" if 只长文 else "false")))
    except Exception:
        return None
    if not a:
        return None
    选 = a[0] if 取 == 0 else max(a, key=lambda t: t["y"])
    o = dict(选)
    o["文"] = o.pop("t")
    return o


def _列任务条目(g):
    """政务页的任务条目（整块可点、宽、有描述文字），按 y 排序去重"""
    import 验
    出 = []
    for o in 验.扫稳(g):
        if not o["显"] or not o["文"]:
            continue
        if o["w"] >= 400 and 50 <= o["h"] <= 130 and len(o["文"]) > 6:
            出.append(o)
    结果 = []
    for o in sorted(出, key=lambda x: x["y"]):
        if 结果 and abs(o["y"] - 结果[-1]["y"]) < 20:
            continue
        结果.append(o)
    return 结果


def _选部队(g):
    """点第一张部队卡片，返回「已选择部队N」的 N"""
    import re
    import 调
    import 验
    for 名 in ("赵云", "马超", "许褚", "张飞", "黄忠", "貂蝉", "甄姬", "张辽"):
        o = 调.字位(g, 名)
        if o:
            调.鼠标点(g, 320, o["y"] + 10, 后等=0.35)
            break
    for w in 验.字(g):
        m = re.search(r"已选择部队\s*(\d+)", w)
        if m:
            return int(m.group(1))
    return 0


def _点提交捐赠(g):
    """提交按钮 = 同名「捐赠」节点里最靠下的那个（面板里还有标题等同名文字）"""
    import json
    import 调
    JS = r'''(function(want){var L=window.frames[1].Laya,out=[];
      (function w(n,d,vis){if(!n||d>45)return;if(!vis||n.visible===false)return;
        try{if(n.text===want){var pt=n.localToGlobal(new L.Point(0,0));
          out.push({x:Math.round(pt.x),y:Math.round(pt.y),w:Math.round(n.width||0),h:Math.round(n.height||0)});}}catch(e){}
        var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1,true);})(L.stage,0,true);
      return JSON.stringify(out);})(%s)'''
    try:
        a = json.loads(g.eval(JS % json.dumps("捐赠", ensure_ascii=False)))
    except Exception as e:
        return (False, "读节点失败：%s" % str(e)[:50])
    if not a:
        return (False, "找不到「捐赠」节点")
    o = max(a, key=lambda t: t["y"])
    return 调.鼠标点(g, o["x"] + o["w"] // 2, o["y"] + o["h"] // 2, 后等=0.8)


def 主():
    import sys
    import 连接
    序 = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        print("[政务] 做第 %d 条任务" % (序 + 1))
        ok, d = 做(g, 序号=序)
        print()
        print("[政务] %s  %sms" % ("✓ 成功" if ok else "✗ 失败", d.get("总ms", "?")))
        for k, v in d.items():
            if k not in ("ok", "总ms"):
                print("   %s: %s" % (k, v))
    finally:
        try:
            g.close()
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
