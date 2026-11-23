"""仓库 / 底栏导航 招式表（2026-10-30 23:2x 实测跑通）

一句话：`仓库.一键使用(g)` = 确保在世界地图 → 点底栏「仓库」→ 点「一键使用」→ 读数量验证。

实测硬证据：
  点前 宝物宝箱 6 / 锦囊 10  →  点后 宝物宝箱 1 / 锦囊 16（开出的新锦囊进仓库）
坐标（现扫为准，以下为回落值）：
  底栏6格（世界地图）：封地(10,1012)100x100 / 英雄(139,1041)69x70 / 征战(243,1041)
                       仓库(347,1041) / 商店(451,1041) / 国家(555,1041)，每格 +104
  「一键使用」按钮：(453,1036) 180x60，中心 (543,1066)   ← 不是 (585,951)，那是物品格
"""
import time
import json

# 按文字找「有 click 且尺寸够大」的祖先，返回真实矩形（现扫，不写死）
JS_钮 = r'''(function(want){
  var L=window.frames[1].Laya,o=[];
  (function w(n,d){
    if(!n||d>45)return;
    try{
      var t=(typeof n.text==="string")?n.text:"";
      var lb=(typeof n.label==="string")?n.label:"";
      if((t||lb)===want){
        var p=n.localToGlobal(new L.Point(0,0));
        var q=n,anc=null,灰=false;
        for(var k=0;k<6&&q;k++){
          try{if(q.gray===true||q.disabled===true)灰=true;}catch(e){}
          var ev=q._events?Object.keys(q._events):[];
          if(anc===null&&ev.indexOf('click')>=0&&q.width>=40){anc=q;}
          q=q.parent;
        }
        var ap=null,aw=0,ah=0;
        if(anc){var a=anc.localToGlobal(new L.Point(0,0));ap={x:Math.round(a.x),y:Math.round(a.y)};
                aw=Math.round(anc.width);ah=Math.round(anc.height);}
        o.push({tx:Math.round(p.x),ty:Math.round(p.y),w:Math.round(n.width||0),h:Math.round(n.height||0),
                灰:灰,anc:!!anc,ax:ap?ap.x:null,ay:ap?ap.y:null,aw:aw,ah:ah});
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) w(c[i],d+1);
  })(L.stage,0);
  return JSON.stringify(o);
})'''


def 扫(g, 文字):
    """扫某个文字节点的全部实例（含可点祖先信息）"""
    r = g.eval(JS_钮 + "(" + json.dumps(文字, ensure_ascii=False) + ")")
    return r if isinstance(r, list) else (json.loads(r) if r else [])


def 点钮(g, 文字, 只要不灰=True, 取最下=True, 后等=1.6, 打印=False):
    """扫真实位置并点击。返回 (ok, 说明)"""
    import 调
    a = 扫(g, 文字)
    好 = [o for o in a if o["anc"] and (not 只要不灰 or not o["灰"])]
    if not 好:
        if 打印:
            print("   [钮]「%s」没扫到可点祖先（原始 %d 个）" % (文字, len(a)))
        return (False, {"err": "没扫到", "原始": a[:4]})
    o = max(好, key=lambda t: t["ay"]) if 取最下 else 好[0]
    cx, cy = o["ax"] + o["aw"] // 2, o["ay"] + o["ah"] // 2
    if 打印:
        print("   [钮]「%s」→ (%d,%d) %dx%d" % (文字, o["ax"], o["ay"], o["aw"], o["ah"]))
    调.鼠标点(g, cx, cy, 后等=后等)
    time.sleep(0.9)
    return (True, {"点": (cx, cy), "钮": o})


# ── 底栏导航 ─────────────────────────────────────────────
底栏回落 = {"封地": (44, 1068), "英雄": (173, 1076), "征战": (277, 1076),
            "仓库": (381, 1076), "商店": (485, 1076), "国家": (589, 1076)}

# 首格（封地/世界 共用一格）必须点**图标**，不能点容器中心 —— 实测容器中心 (60,1032) 零反应
首格 = ("封地", "世界")


def 底栏(g, 名, 打印=False, 先清场=True):
    """点底栏某一格。现扫真实位置；扫不到才用回落值。返回 (ok, 说明)

    ★ 2026-11-01 修（实测）：不先清场，底栏必点不动。
      政务页 / 国家公告这类整屏浮层会盖住底栏，点击全被它吃掉，
      表现为「返回 ok 但页面没换」（实测 3 次都卡在政务页，还以为是坐标错了）。
    """
    import time as _t
    import 调
    if 先清场:
        import 探
        try:
            探.清场(g, 最多=3)
            _t.sleep(0.15)
        except Exception:
            pass
    a = 扫(g, 名)
    好 = [o for o in a if o["anc"] and o["ay"] and o["ay"] > 900]
    if 名 in 首格:
        # 首格点**图标**，不是容器中心（实测中心零反应）。
        # ★ 2026-11-02 13:0x：原来写死 (44,1068)，窗口尺寸一变（底栏从 y≈1046 移到 y≈1088）就点空。
        #   改成按扫到的格子矩形算：图标在格子内的偏移恒为 (+34, +56)，
        #   代入旧矩形 (10,1012,100,100) 正好等于验证过的 (44,1068)。
        if 好:
            o0 = max(好, key=lambda t: t["ay"])
            cx, cy = o0["ax"] + 34, o0["ay"] + 56
            源 = "首格图标(现扫)"
        else:
            cx, cy = 底栏回落[名]
            源 = "首格图标(回落)"
    elif 好:
        o = max(好, key=lambda t: t["ay"])
        cx, cy = o["ax"] + o["aw"] // 2, o["ay"] + o["ah"] // 2
        源 = "现扫"
    else:
        cx, cy = 底栏回落[名]
        源 = "回落"
    if 打印:
        print("   [底栏]「%s」(%d,%d) %s" % (名, cx, cy, 源))
    # 2026-11-09 快版：原来 后等=1.6 + sleep(1.0) = 2.6s 死等。
    # 改成点完轮询「界面文字稳定」，动画走完就走；上限 1.6s，最坏仍比原来快。
    # 调用方（页.到 / 英雄.进英雄页）本来就有自己的门牌判据，不会因提前返回而读空。
    调.鼠标点(g, cx, cy, 后等=0.2)
    try:
        import 等
        等.稳定(g, 次数=3, 最多=1.4)
    except Exception:
        time.sleep(0.4)
    return (True, {"点": (cx, cy), "源": 源})


def 关奖励弹窗(g, 最多=4, 打印=False):
    """关掉「获得奖励 / 点击任意区域关闭」模态弹窗。

    ★ 这是继「自绘浮层残留」之后第二个隐形拦路虎（2026-10-30 23:2x 血泪）：
      它盖住整个屏幕，任何点击都被它吃掉，表现就是"页签点不动""按钮没反应"。
      实测：日常任务页签点 4 次才切过去，前 3 次全被这个弹窗挡了。
    判据只用「点击任意区域关闭」，它是最可靠的标志。
    """
    import time as _t
    import 调
    import 认屏
    for i in range(最多):
        if not any("点击任意区域关闭" in w for w in 认屏.字面(g)):
            if 打印 and i:
                print("   [弹窗] 关了 %d 次" % i)
            return True
        调.鼠标点(g, 320, 540, 后等=0.8)
        _t.sleep(0.6)
    剩 = any("点击任意区域关闭" in w for w in 认屏.字面(g))
    if 打印:
        print("   [弹窗] %s" % ("还有残留" if 剩 else "已关"))
    return not 剩


def 在世界地图(g):
    """判据：读不到封地建筑、也不在任何已知浮层/面板里，且底栏能扫到「仓库」

    ★ 别只看"读不到建筑"——仓库页、任务页都读不到建筑，会被误判成世界地图
      （2026-10-30 23:2x 踩过：在仓库里判成世界地图，后面全错）。
    """
    import 建筑
    import 认屏
    L = 认屏.字面(g)
    if (建筑.列(g) or {}).get("ok"):
        return False
    for 标志 in ("一键使用", "加官进爵", "今日已完成", "章节任务", "爵位", "小酌"):
        if any(标志 in w for w in L):
            return False
    return bool([o for o in 扫(g, "仓库") if o["anc"]])


def 退到地图(g, 试=4, 打印=False):
    """把任何页面退回世界地图：强关 → 返回键 → 再强关。

    返回 (ok, 说明)。判据只用 在世界地图()，不看页面名。
    """
    import time as _t
    import 调
    import 面板
    import 探
    for i in range(试):
        if 在世界地图(g):
            return (True, "已在世界地图")
        面板.强关(g)
        _t.sleep(0.5)
        if 在世界地图(g):
            return (True, "强关后到世界地图")
        调.鼠标点(g, 38, 128, 后等=1.2)      # 全屏面板通用返回
        _t.sleep(0.7)
        if 在世界地图(g):
            return (True, "返回键后到世界地图")
        探.清场(g, 最多=2)
        _t.sleep(0.5)
        if 打印:
            print("   [退到地图] 第%d次未成" % (i + 1))
    return (在世界地图(g), "试了 %d 次仍不在世界地图" % 试)


def 有物品量(g):
    """读仓库里「宝箱 / 锦囊」类物品名集合（数量变化即硬证据）"""
    import 认屏
    return sorted({w for w in 认屏.字面(g) if ("宝箱" in w or "锦囊" in w)})


def 进仓库(g, 打印=False):
    """确保进到仓库页。判据 = 读得到「一键使用」"""
    import 认屏
    def 在():
        return any("一键使用" in w for w in 认屏.字面(g))
    if 在():
        return (True, "已在仓库")
    for i in range(3):
        if not 在世界地图(g):
            # ★ 2026-10-31 修：以前这里调 探.回封地 —— 那是往**封地**走，越走越远，
            #   结果永远到不了世界地图、底栏也扫不到（"进不去仓库，当前页：封地主城"）。
            #   正确做法：在封地里点底栏第一格 (44,1068) 切到世界地图；
            #   不在封地就先强关/返回，回到能看见底栏的地方。
            import 调
            import 面板
            import 建筑
            if (建筑.列(g) or {}).get("ok"):
                调.鼠标点(g, 44, 1068, 后等=1.6)
                time.sleep(0.8)
            else:
                面板.强关(g)
                time.sleep(0.5)
                调.鼠标点(g, 38, 128, 后等=1.2)
                time.sleep(0.6)
        if 在世界地图(g):
            底栏(g, "仓库", 打印=打印)
            time.sleep(0.9)
        if 在():
            return (True, "进仓库成功（第%d次）" % (i + 1))
    return (False, "进不去仓库，当前页：%s" % 认屏.认(g))


def 一键使用(g, 打印=False):
    """仓库 → 一键使用（开宝箱/用锦囊）。硬证据 = 物品数量变化"""
    import 认屏
    ok, 说 = 进仓库(g, 打印=打印)
    if not ok:
        return (False, {"err": 说})
    前 = 有物品量(g)
    ok2, 说2 = 点钮(g, "一键使用", 后等=2.2, 打印=打印)
    if not ok2:
        return (False, {"err": "没找到一键使用按钮", "细节": 说2})
    time.sleep(1.2)
    后 = 有物品量(g)
    return (True, {"前": 前, "后": 后, "钮": 说2.get("钮"), "页": 认屏.认(g)})
