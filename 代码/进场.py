# -*- coding: utf-8 -*-
"""进场.py —— 打开小程序后的固定几步：关公告 → 勾协议 → 进游戏 →（必要时）确认服务器。

为什么要单独一个文件（左总方法论推论1）：
    公告页 / 登录页 / 选服页是**固定不变**的页面，写死，既不该问人也不该问 AI。

★ 2026-11-01 左总定规（推翻旧结论）：
    **只有「元让啖睛」是他本人的号，其余服务器都不是他的。**
    · 选服面板尽量不打开；万一点开了，只点「元让啖睛」一次，不扫状态、不猜、不试坐标。
    · 旧 `读服列表` 那套「按底部状态标签就近配对」是**错的**：
      可以进驻/已经进驻/不可进驻 是面板底部的**图例**（三词全在 y≈880 一行），
      不是每个服务器各自的状态。按它匹配会把服名全配成同一个假名（实测配成「建筑建造」），
      然后点到空处把面板关掉 —— 2026-10-31 那个吴国新号就是这么来的。

实测链路（2026-11-01，硬证据齐全）：
    公告页「朕已阅」→ 登录页「进入游戏」→ **选服面板弹出**
    → 点「元让啖睛」（最近登录区，y≈267）→ 面板自动收起，回到登录页
    → 再点「进入游戏」→ 出现「[0%]请稍候...」（加载中）→ 底栏「征战/仓库」出现 = 游戏内
    → 核势力 = 魏 ✅

用法：
    import 进场
    进场.进(g)          # 不管当前在哪，一路推到游戏内；返回 (ok, 说明)
    python 进场.py      # 自己连一局跑完，打印结果
"""
import json
import time

# ★ 左总本人的号，唯一。别改，别加"备选服"。
服务器 = "元让啖睛"
势力 = "魏"


def _扫字(g, 文字):
    """扫节点树里 text 等于该字的节点，返回 [{x,y,w,h}]"""
    js = ("(function(){var L=window.frames[1].Laya,o=[];"
          "(function w(n,d){if(!n||d>90)return;try{"
          "var t=(n.text||'').trim();"
          "if(t===" + json.dumps(文字, ensure_ascii=False) + "){"
          "var p=n.localToGlobal(new L.Point(0,0));"
          "o.push({x:Math.round(p.x),y:Math.round(p.y),"
          "w:Math.round(n.width||0),h:Math.round(n.height||0)});}"
          "}catch(e){}"
          "var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);})"
          "(L.stage,0);return JSON.stringify(o);})()")
    try:
        r = g.eval(js)
        return r if isinstance(r, list) else json.loads(r)
    except Exception:
        return []


def 判(g):
    """当前处于哪个进场阶段。返回 '公告页' / '登录页' / '选服页' / '加载中' / '游戏内' / '未知'

    判据只读节点文字树（不加截图、不问 AI）：
      公告页 = 有「朕已阅」
      选服页 = 有「选择服务器」
      加载中 = 有「请稍候」（进服读条；不认它会被误判成"未知"然后反复点进入游戏）
      登录页 = 有「进入游戏」
      游戏内 = 有「征战」+「仓库」两颗底栏格（且没有前几者）
              ⚠ 底栏首格在封地里写「世界」、在世界地图里写「封地」，不能拿「封地」当判据。
    """
    import 认屏
    ws = set(认屏.字面(g))
    if "朕已阅" in ws:
        return "公告页"
    if "选择服务器" in ws:
        return "选服页"
    if any("请稍候" in w for w in ws):
        return "加载中"
    if "进入游戏" in ws:
        return "登录页"
    if "征战" in ws and "仓库" in ws:
        return "游戏内"
    return "未知"


def 读服列表(g):
    """读选服面板里**看得到的服名**。返回 [{服, x, y, w, h}]（一次 eval，快）

    ★ 2026-11-02 12:4x：选服面板大约 **20 秒自动超时关闭**。
      以前这里是「5 个服名 × 每个一次 eval」= 4~5 秒，扫完再点，面板已经自己关了，
      表现成"点服没反应 / 被退回登录页 / 再点进入游戏又弹面板"的死循环。
      现在合并成一次 eval，扫完立刻点。
    """
    import json
    js = r"""(function(){
      var L=window.frames[1].Laya,o=[];
      (function w(n,d){ if(!n||d>90)return;
        try{ var t=(n.text||'').trim();
          if(t && t.length>=2 && t.length<=8){
            var p=n.localToGlobal(new L.Point(0,0));
            o.push({t:t,x:Math.round(p.x),y:Math.round(p.y),w:Math.round(n.width||0),h:Math.round(n.height||0)});
          }
        }catch(e){}
        var c=n._childs||n.children; if(c)for(var i=0;i<c.length;i++)w(c[i],d+1);
      })(L.stage,0); return JSON.stringify(o);})()"""
    try:
        r = g.eval(js)
        项 = r if isinstance(r, list) else json.loads(r)
    except Exception:
        return []
    名表 = ("元让啖睛", "剑门天险", "审配死城", "令君留香", "葭萌古关")
    out = []
    for o in 项:
        if o["t"] in 名表 and o["w"] >= 150 and o["y"] > 150:
            if not any(o["x"] == q["x"] and o["y"] == q["y"] for q in out):
                out.append({"服": o["t"], "x": o["x"], "y": o["y"],
                            "w": o["w"], "h": o["h"]})
    out.sort(key=lambda q: q["y"])
    return out


def 选服(g, 打印=False):
    """在选服面板上确认「元让啖睛」。返回 (ok, 说明)

    纪律（左总 2026-11-01）：
        · 只点「元让啖睛」，绝不点别的服（点「可以进驻」= 当场建新角色）
        · 面板上没有它 → 立刻停手报错，不猜、不点第一个
        · 点一下就完事（= 确认选择，面板自动收起），不重复点、不试别的坐标
    """
    import 调

    def 说(t):
        if 打印:
            print("   " + t)

    表 = 读服列表(g)
    if 打印:
        for o in 表:
            说("[服] %-6s @(%d,%d)" % (o["服"], o["x"], o["y"]))
    候选 = [o for o in 表 if o["服"] == 服务器]
    if not 候选:
        return (False, "选服面板上没有「%s」，停手（读到 %d 个服名）" % (服务器, len(表)))
    候选.sort(key=lambda o: o["y"])
    目标 = 候选[0]
    说("确认服务器：%s @(%d,%d)" % (目标["服"], 目标["x"], 目标["y"]))
    调.鼠标点(g, 目标["x"] + 目标["w"] // 2, 目标["y"] + 目标["h"] // 2, 后等=1.5)
    time.sleep(0.8)
    还在 = 判(g) == "选服页"
    return (not 还在, "点完面板%s" % ("仍在" if 还在 else "已收起"))


def 核国家(g, 期望=势力):
    """进游戏后核对势力。返回 (是否符合, 读到的势力名)

    ★ 防止再进错号：读到「吴」「蜀」立刻停下，不许再做任何操作。
    """
    import 认屏
    ws = set(认屏.字面(g))
    见 = [x for x in ("魏", "蜀", "吴") if x in ws]
    if not 见:
        return (None, "读不到势力")
    return (期望 in 见, 见[0])


def 关公告(g):
    """点「朕已阅」。返回 bool（公告是否已消失）"""
    import 调
    import 认屏
    if "朕已阅" not in set(认屏.字面(g)):
        return True
    o = 调.字位(g, "朕已阅")
    x, y = (o["x"] + o["w"] // 2, o["y"] + o["h"] // 2) if o else (320, 1046)
    调.鼠标点(g, x, y, 后等=1.2)
    time.sleep(0.6)
    return "朕已阅" not in set(认屏.字面(g))


def 勾协议(g):
    """协议框没勾就点一下。返回 '已勾' / '刚勾上' / '找不到' / '没有协议框'

    ★ 2026-11-02 12:3x 修（登录页死循环的根因）：
      页面上有**两颗** check 图标 ——
        协议框 = `ui/btn_checkok.png`（已勾）/ `ui/btn_checkno.png`（未勾）
        另一颗 = `comp/btn_check01.png`，是别处的开关，跟协议无关
      老代码盲取 钮[0]，恰好取到 comp/btn_check01，于是每轮都在 (140,693) 乱点，
      协议永远读成"刚勾上" → 点进入游戏被打回 → 选服 ⇄ 登录页 空转 150 秒。
      现在只认 skin 里带 `btn_check` 的那颗。
    """
    import 图标
    import 调
    try:
        钮 = [i for i in 图标.扫(g) if "check" in (i.get("sk") or "")]
    except Exception:
        return "找不到"
    协议钮 = [i for i in 钮 if (i.get("sk") or "").startswith("ui/btn_check")]
    if not 协议钮:
        return "没有协议框"          # 不在登录页，或协议框没渲染 —— 不猜、不乱点
    o = 协议钮[0]
    if "ok" in o["sk"]:
        return "已勾"
    调.鼠标点(g, int((o["x0"] + o["x1"]) / 2), int((o["y0"] + o["y1"]) / 2), 后等=0.8)
    time.sleep(0.4)
    return "刚勾上"


def 读协议(g):
    """只读判断协议框：'已勾' / '未勾' / '没有协议框'（绝不点击）"""
    import 图标
    try:
        # ⚠ 必须带 ui/ 前缀：comp/btn_check01.png 也含 "btn_check"，那是无关开关
        钮 = [i for i in 图标.扫(g) if (i.get("sk") or "").startswith("ui/btn_check")]
    except Exception:
        return "没有协议框"
    if not 钮:
        return "没有协议框"
    return "已勾" if "ok" in 钮[0]["sk"] else "未勾"


def 点进入游戏(g):
    import 调
    o = 调.字位(g, "进入游戏")
    x, y = (o["x"] + o["w"] // 2, o["y"] + o["h"] // 2) if o else (320, 776)
    调.鼠标点(g, x, y, 后等=2.2)


def 进(g, 打印=False, 超时=150):
    """一路推进到游戏内。返回 (ok, 说明)

    幂等：已经在游戏里就什么都不做，直接返回 True。
    2026-11-01 修：
      · 新增「加载中」阶段（[0%]请稍候...），不再把读条误判成"未知"反复点
      · 选服只认「元让啖睛」，一次点完
      · 选服确认后会回到登录页，需要**再点一次「进入游戏」**才真正进服
    """
    def 说(t):
        if 打印:
            print("   " + t)

    t0 = time.time()
    上次阶 = None
    同阶次数 = 0
    while time.time() - t0 < 超时:
        阶 = 判(g)
        # ★ 2026-11-02 12:3x 血的教训：登录页 ⇄ 选服页 会无限来回（进入游戏→选服→点服→回登录页
        #   →再点进入游戏→又弹选服），150 秒里全在空转，还把客户端点成黑屏。
        #   规矩：同一个阶段连续出现 3 次 → 立刻停手报错，绝不继续点。
        if 阶 == 上次阶:
            同阶次数 += 1
            if 同阶次数 >= 3:
                return (False, "🔴 卡在「%s」原地打转（连续 %d 次），已停手，不再点击"
                        % (阶, 同阶次数 + 1))
        else:
            同阶次数 = 0
            上次阶 = 阶

        if 阶 == "游戏内":
            ok, 势 = 核国家(g)
            说("已在游戏内，势力=%s" % 势)
            if ok is False:
                return (False, "🔴 进错服！势力是「%s」，不是%s —— 已停手，没做任何操作" % (势, 势力))
            return (True, "已在游戏内（势力%s）" % 势)

        if 阶 == "公告页":
            ok = 关公告(g)
            说("关公告 → %s" % ok)
            continue

        if 阶 == "登录页":
            # ★ 2026-11-02 12:4x 修：以前"勾 → 再勾一次复核"，第二次点击把勾**点掉了**
            #   （复选框是 toggle），于是永远读成"刚勾上"，原地打转。
            #   现在的规矩：先只读；确实未勾才点**一次**；点完只读复核，绝不再点。
            态 = 读协议(g)
            说("协议：%s" % 态)
            if 态 == "未勾":
                勾协议(g)
                time.sleep(0.8)
                态 = 读协议(g)
                说("协议复核：%s" % 态)
            if 态 == "未勾":
                return (False, "协议点不上（读过还是未勾），停手")
            点进入游戏(g)
            time.sleep(1.0)
            说("→ %s" % 判(g))
            continue

        if 阶 == "选服页":
            说("出现选服面板（本该不出现）")
            ok, 说明 = 选服(g, 打印=打印)
            说("选服 → %s（%s）" % (ok, 说明))
            if not ok:
                return (False, "选服失败：%s" % 说明)
            continue

        if 阶 == "加载中":
            说("进服读条中 …")
            time.sleep(3.0)
            continue

        # 未知：可能是维护公告/其他弹窗，点一次通用关闭键再判
        import 探
        探.清场(g, 最多=2)
        time.sleep(0.4)

    return (False, "超时 %ds，阶段=%s" % (超时, 判(g)))


def 主():
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        print(进(g, 打印=True))
    finally:
        g.close()


if __name__ == "__main__":
    主()
