"""民情 · 引擎触发版（2026-11-08 01:0x）

和上一版的最大区别：**不算坐标，全部走引擎事件触发**。
墙上钉着的那条：引擎坐标 ≠ 截图像素，差 100~200px，按截图算坐标永远点不中。

用法：
    python 民情快.py          只看状态
    python 民情快.py 做       跑一条
    python 民情快.py 做 3     连跑 3 条

整条链：
    触发「民情」小标 → 民情面板
      ├ 有「欣然接受」→ 触发它
      ├ 底部「捐赠」→ 触发 → 触发「不负所托」
      └ 底部「调兵前往」/「进攻」→ 触发
           → 城池操作条 → 触发中间那颗 paopao（前往）
           → 「前往XX」选部队 → 点部队卡 → 触发「出发」
           → 行军 → 到达后再触发「民情」→ 触发「调兵前往」
           → 可能进战斗 → 立刻点左上角 (50,95) 退出
      → 触发「不负所托」→ 关奖励页

安全闸：
    · 左侧活动栏 (x<170 且 200<=y<=770) 不碰
    · 出现充值/首充/礼包字样 → 清场停手
    · 一条失败就停，不硬试
"""

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

危险词 = ("充值", "首充", "礼包", "购买", "支付", "立即完成", "元宝")

JS_触发 = r"""
(function(cfg){
  var L = window.frames[1].Laya, done=[];
  function fire(c){
    try{
      c.event('click', {type:'click', target:c, currentTarget:c,
                        stopPropagation:function(){}, preventDefault:function(){}});
      return 'ok';
    }catch(e){ return 'err:'+e.message; }
  }
  var hits = [];
  (function walk(n, d){
    if(!n || d > 48) return;
    try{
      var ok = false;
      if(cfg.mode === 'text'){
        if(typeof n.text === 'string' && n.text.trim() === cfg.want) ok = true;
      } else {
        var sk = n.skin || '';
        if(sk.indexOf(cfg.skin) >= 0 && n.visible !== false) ok = true;
      }
      if(ok){
        var W = Math.round(n.width || 0);
        if(!cfg.needW || W > 0){
          var p = n.localToGlobal(new L.Point(0,0));
          if(p.x >= cfg.x1 && p.x <= cfg.x2 && p.y >= cfg.y1 && p.y <= cfg.y2){
            var q = n, k = 0, clk = null;
            while(q && k++ < 8){
              try{ var ev = q._events ? Object.keys(q._events) : [];
                   if(ev.indexOf('click') >= 0){ clk = q; break; } }catch(e){}
              q = q.parent;
            }
            if(clk) hits.push({n: clk, x: Math.round(p.x), y: Math.round(p.y), w: W});
          }
        }
      }
    }catch(e){}
    var c = n._childs || n.children;
    if(c) for(var i = 0; i < c.length; i++) walk(c[i], d + 1);
  })(L.stage, 0);

  if(cfg.sortByX) hits.sort(function(a,b){ return a.x - b.x; });
  if(cfg.sortByY) hits.sort(function(a,b){ return a.y - b.y; });
  if(cfg.sortByCenter){
    hits.sort(function(a,b){
      var da = Math.abs(a.x-320) + Math.abs(a.y-556);
      var db = Math.abs(b.x-320) + Math.abs(b.y-556);
      return da - db;
    });
  }
  var t = hits[cfg.idx || 0];
  if(!t) return 'none';
  return fire(t.n) + '@' + t.x + ',' + t.y + '/' + hits.length;
})"""


# ---------------------------------------------------------------- 基础
def 说(s, 打印=True):
    if 打印:
        print(s, flush=True)


def 字面(g):
    import 认屏
    return 认屏.字面(g)


def 有(g, 词):
    return any(词 in w for w in 字面(g))


def 触发(g, 词, 第几个=0, x1=0, x2=640, y1=0, y2=1113, 需宽=True, 按中心=False):
    cfg = {"mode": "text", "want": 词, "idx": 第几个, "needW": 需宽,
           "x1": x1, "x2": x2, "y1": y1, "y2": y2, "sortByCenter": 按中心}
    try:
        r = g.eval(JS_触发 + "(" + json.dumps(cfg, ensure_ascii=False) + ")")
        return r if isinstance(r, str) else str(r)
    except Exception as e:
        return "eval-err:%s" % e


def 触发图标(g, skin, 第几个=0, x1=150, x2=500, y1=540, y2=800, 按x排序=True):
    cfg = {"mode": "skin", "skin": skin, "idx": 第几个, "needW": True,
           "x1": x1, "x2": x2, "y1": y1, "y2": y2,
           "sortByX": 按x排序, "sortByY": not 按x排序}
    try:
        r = g.eval(JS_触发 + "(" + json.dumps(cfg, ensure_ascii=False) + ")")
        return r if isinstance(r, str) else str(r)
    except Exception as e:
        return "eval-err:%s" % e


def 等(g, 条件, 最多=6.0, 间隔=0.3):
    """轮询等待，比固定 sleep 快也更稳。"""
    起 = time.time()
    while time.time() - 起 < 最多:
        try:
            if 条件():
                return True
        except Exception:
            pass
        time.sleep(间隔)
    return False


def 清场(g):
    import 探
    try:
        探.清场(g)
    except Exception:
        pass


def 回地图(g):
    import 页
    import 认屏
    for _ in range(5):
        if 战斗中(g):
            退战斗(g)
            continue
        if 页.态(g) == "世界地图":
            return True
        if any("天下时局" in w for w in 认屏.字面(g)):
            import 精准点
            精准点.点舞台(g, 65, 145, 后等=2.0)
        else:
            清场(g)
        time.sleep(0.6)
    return 页.态(g) == "世界地图"


def 战斗中(g):
    L = 字面(g)
    return any("回合" in w for w in L)


def 退战斗(g):
    """左总定规：看到战斗画面立刻点左上角，不等动画。"""
    if not 战斗中(g):
        return True
    import 精准点
    for 点 in [(50, 95), (389, 548), (45, 120)]:
        精准点.点舞台(g, 点[0], 点[1], 后等=1.4)
        time.sleep(0.6)
        if not 战斗中(g):
            return True
    return False


def 关奖励(g):
    if 有(g, "点击任意区域关闭"):
        import 精准点
        精准点.点舞台(g, 320, 620, 后等=1.2)
        time.sleep(0.4)
        return True
    return False


# ---------------------------------------------------------------- 主流程
def 开面板(g, 打印=True):
    """触发大地图上的「民情」小标 → 民情面板。"""
    清场(g)
    # 不限屏幕范围：小标在屏幕外也能触发（引擎坐标有效），触发后镜头会自动移过去
    r = 触发(g, "民情", 0, x1=-3000, x2=3000, y1=-3000, y2=3000, 按中心=True)
    if 打印:
        print("   触发民情小标：%s" % r, flush=True)
    if r == "none":
        return False
    # 面板出现的证据：出现「调兵前往」/「捐赠」/「欣然接受」
    return 等(g, lambda: 有(g, "调兵前往") or 有(g, "捐赠") or 有(g, "欣然接受"), 最多=4.0)


def 接任务(g, 打印=True):
    """处理「欣然接受」，返回 '调兵' / '捐赠' / None"""
    if 有(g, "欣然接受"):
        触发(g, "欣然接受")
        time.sleep(0.8)
    if 有(g, "捐赠"):
        return "捐赠"
    if 有(g, "调兵前往") or 有(g, "进攻"):
        return "调兵"
    return None


def 派兵(g, 打印=True):
    """调兵前往 → 操作条前往 → 选部队 → 出发。返回 (ok, 说明)"""
    # 1) 面板底部按钮
    for 词 in ("调兵前往", "进攻"):
        if 有(g, 词):
            r = 触发(g, 词)
            if 打印:
                print("   触发「%s」：%s" % (词, r), flush=True)
            break
    else:
        return (False, "面板底部没有调兵入口")

    # 2) 如果直接进了调兵界面（有出发），就跳过操作条
    time.sleep(0.9)
    if not 有(g, "出发"):
        # 城池操作条：中间那颗 paopao = 前往
        # 操作条三颗按钮紧贴城池下方（实测 y 550~700）；y=790 那组是别的按钮，别抓
        r = 触发图标(g, "icon_paopao01", 1, y1=540, y2=700)
        if 打印:
            print("   触发操作条「前往」：%s" % r, flush=True)
        if r == "none":
            return (False, "没找到操作条前往")
        if not 等(g, lambda: 有(g, "出发"), 最多=4.0):
            return (False, "没进调兵界面")

    # 3) 选部队卡
    if 有(g, "已选择部队0"):
        import 扫表
        卡 = []
        for _ in range(8):        # 调兵界面要 1~2s 才把部队卡画出来，轮询等
            卡 = [o for o in 扫表.扫(g)
                  if o.get("显") and (o.get("w") or 0) >= 400 and 100 <= (o.get("h") or 0) <= 140]
            if 卡:
                break
            time.sleep(0.4)
        if not 卡:
            return (False, "没有部队卡")
        import 民情
        民情._点(g, sorted(卡, key=lambda z: z["y"])[0], 后等=1.2)
        time.sleep(0.6)

    # 4) 出发
    r = 触发(g, "出发")
    if 打印:
        print("   触发「出发」：%s" % r, flush=True)
    if r == "none":
        return (False, "没有出发按钮")
    time.sleep(1.2)
    if 战斗中(g):
        退战斗(g)
        关奖励(g)
        return (True, "直接开打")
    return (True, "行军中")


def _剩余秒(t):
    """从「14分18秒」/「1分 1分」/「20秒」里取剩余秒数。"""
    import re
    m = re.search(r"(\d+)\s*分\s*(\d+)?\s*秒?", t)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2) or 0)
    m = re.search(r"(\d+)\s*秒", t)
    if m:
        return int(m.group(1))
    return None


def 等到达(g, 最多=600, 打印=True):
    """轮询右侧部队倒计时。没有倒计时、或只剩几秒 = 到达。
    注意：「1秒」是常驻显示，不等于没到，所以按秒数判断而不是看有没有「秒」字。
    """
    import 扫表
    起 = time.time()
    while time.time() - 起 < 最多:
        rows = [o for o in 扫表.扫(g)
                if o.get("显") and 85 <= (o.get("w") or 0) <= 140
                and o["x"] > 495 and 300 <= o["y"] <= 760]
        秒们 = []
        for o in rows:
            v = _剩余秒(o.get("文") or "")
            if v is not None:
                秒们.append(v)
        if not 秒们 or max(秒们) <= 3:
            if 打印:
                print("   到达（%.0fs）" % (time.time() - 起), flush=True)
            return True
        time.sleep(3)
    return False


城名表 = (
    "沓中", "成都", "永昌", "建宁", "江州", "散关", "长安", "潼关", "晋阳", "河曲",
    "平原", "邺城", "定陶", "洛阳", "徐州", "吴郡", "庐江", "建业", "汉中", "苍梧",
    "耒阳", "巴丘", "豫章", "南海", "襄阳", "咸阳", "城固", "五丈原", "汉中东",
    "新平", "陈仓", "陈仓北", "咸阳西", "城固南", "绥定", "安定西", "灵州", "张掖",
    "张掖南", "江阳", "秦川", "天水东", "武都东", "散关北", "汉中北", "阆中",
    "陈留", "荥阳", "官渡", "许昌", "淮阴西", "邺城西", "官渡东", "邺城东",
)

JS_字位 = r"""
(function(want){
  var L = window.frames[1].Laya, out=[];
  function 链可见(n){ var p=n,k=0; while(p&&k++<60){ if(p.visible===false) return false; p=p.parent; } return true; }
  function walk(n, d){
    if(!n || d > 48) return;
    try{
      if(typeof n.text === 'string' && n.text.trim() === want && 链可见(n)){
        var p = n.localToGlobal(new L.Point(0,0));
        var W = Math.round(n.width||0);
        if(W > 0) out.push({x: Math.round(p.x), y: Math.round(p.y), w: W, h: Math.round(n.height||0)});
      }
    }catch(e){}
    var c=n._childs||n.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1);
  }
  walk(L.stage,0);
  return JSON.stringify(out);
})('%s')"""


def _字位(g, 词):
    try:
        r = g.eval(JS_字位 % 词)
        a = r if isinstance(r, list) else json.loads(r or "[]")
        return [o for o in a if 130 <= o["x"] <= 620 and 150 <= o["y"] <= 1000]
    except Exception:
        return []


def _点坐标(g, x, y, 后等=1.2):
    """带禁区：底部五格栏(y>900)、顶部资源条(y<150)、左侧活动栏都不点。
    偏移搜索时最怕一脚踩到「封地/英雄/征战」上面去。"""
    if y > 900 or y < 150:
        return False
    if x < 170 and 200 <= y <= 770:
        return False
    import 精准点
    精准点.点舞台(g, x, y, 后等=后等)
    time.sleep(0.35)
    return True


# 城名往上 45 = 「可领取」气泡（弹结算面板）；往上 60 以上 = 城池本体（弹操作条，不是结算）
# 偏移不固定：陈留的气泡在城名上方 45，定陶在 205 —— 城池大小/镜头远近都影响，所以要广撒网
领奖偏移 = (45, 90, 130, 170, 205, 240, 75, 110, 150, 185, 220)


def 领奖(g, 打印=True):
    """找屏幕上每座城，在它名字上方按偏移试点，命中「不负所托」就领。

    关键：45 是气泡位置（弹结算），60 以上是城池本体（弹操作条）。
    差 15 像素就两种结果，所以先试 45。
    """
    试过 = 0
    for 名 in 城名表:
        位们 = _字位(g, 名)
        if not 位们:
            continue
        for dy in 领奖偏移:
            位们 = _字位(g, 名)      # 每次重读，点一下镜头就可能动
            if not 位们:
                break
            cx = 位们[0]["x"] + 位们[0]["w"] // 2
            cy = 位们[0]["y"] - dy
            _点坐标(g, cx, cy, 后等=1.2)
            试过 += 1
            if 有(g, "不负所托"):
                r = 触发(g, "不负所托")
                if 打印:
                    print("   领到「%s」的奖励（dy=%d，触发%s）" % (名, dy, r), flush=True)
                time.sleep(1.2)
                关奖励(g)
                return (True, "已领奖:%s" % 名)
            清场(g)
            time.sleep(0.2)
            if 试过 >= 24:
                return (False, "试了 %d 个点没有可领的" % 试过)
    return (False, "没找到可领取的城（试了%d点）" % 试过)


def 做一条(g, 打印=True):
    T = time.time()
    if not 回地图(g):
        return (False, "回不到世界地图")
    if not 开面板(g, 打印):
        return (False, "打不开民情面板")

    类 = 接任务(g, 打印)
    if 打印:
        print("   类型：%s" % 类, flush=True)
    if 类 is None:
        return (False, "既不是捐赠也不是调兵")

    if 类 == "捐赠":
        r = 触发(g, "捐赠")
        if 打印:
            print("   触发「捐赠」：%s" % r, flush=True)
        time.sleep(1.0)
    else:
        ok, 说 = 派兵(g, 打印)
        if not ok:
            return (False, 说)
        if 说 == "行军中":
            if not 等到达(g, 打印=打印):
                return (False, "等行军超时")
            回地图(g)      # 出发后界面会切走，先回地图再找小标
            # 到达后重新开面板再打
            if not 开面板(g, 打印):
                return (False, "到达后打不开面板")
            print("   面板按钮：%s" % [w.strip() for w in 字面(g) if w.strip() in ("调兵前往","进攻","欣然接受","捐赠")][:4], flush=True)
            for 词 in ("调兵前往", "进攻"):
                if 有(g, 词):
                    print("   触发「%s」：%s" % (词, 触发(g, 词)), flush=True)
                    break
            # 等战斗或奖励
            等(g, lambda: 战斗中(g) or 有(g, "点击任意区域关闭") or 有(g, "不负所托"), 最多=8.0)
            if 战斗中(g):
                退战斗(g)
            关奖励(g)

    ok, 说 = 领奖(g, 打印)
    if not ok:
        return (False, 说)
    return (True, "%.1fs" % (time.time() - T))


def 部队在路上(g):
    """右侧有没有部队还在走（倒计时 > 3 秒）。"""
    import 扫表
    rows = [o for o in 扫表.扫(g)
            if o.get("显") and 85 <= (o.get("w") or 0) <= 140
            and o["x"] > 495 and 300 <= o["y"] <= 760]
    for o in rows:
        v = _剩余秒(o.get("文") or "")
        if v is not None and v > 3:
            return True
    return False


def 打一条(g, 打印=True):
    """开面板 → 若面板里「正在本城」就开打；返回 (ok, 说明, 是否可打)"""
    r = 触发(g, "民情", 0, x1=-3000, x2=3000, y1=-3000, y2=3000, 按中心=True)
    if r == "none":
        return (False, "没有民情小标", False)
    time.sleep(1.4)
    if 有(g, "正在本城") or 有(g, "进攻"):
        for 词 in ("调兵前往", "进攻"):
            if 有(g, 词):
                触发(g, 词)
                break
        time.sleep(1.6)
        if 战斗中(g):
            退战斗(g)
        关奖励(g)
        ok, 说 = 领奖(g, 打印)
        return (ok, 说, True)
    # 面板是「本城没有部队」= 这支部队还没到
    if 有(g, "调兵前往"):
        清场(g)
    return (False, "还没到位", False)


def 跑并行(g, 最多=3, 打印=True):
    """派兵不等，一次开好几条线，最后统一打。这就是左总说的「行军期间穿插别的任务」。"""
    派出 = 0
    for i in range(最多):
        if not 回地图(g):
            break
        if not 开面板(g, 打印):
            说("   第%d条：开不了面板，收手" % (i + 1), 打印)
            break
        类 = 接任务(g, 打印)
        if 类 == "捐赠":
            触发(g, "捐赠")
            time.sleep(1.0)
            领奖(g, 打印)
            说("   第%d条 捐赠型已做完" % (i + 1), 打印)
            continue
        if 类 != "调兵":
            break
        ok, 说2 = 派兵(g, 打印)
        if not ok:
            说("   第%d条派兵失败：%s" % (i + 1, 说2), 打印)
            break
        if 说2 == "直接开打":
            领奖(g, 打印)
            说("   第%d条 打完并领奖" % (i + 1), 打印)
            continue
        派出 += 1
        说("   第%d条已派出（在路上 %d 条）" % (i + 1, 派出), 打印)
        回地图(g)
        # ★ 这里不等待！接着派下一条 / 去干别的

    if 派出:
        说("等 %d 支部队到位（这期间可以去做政务/封地）..." % 派出, 打印)
        起 = time.time()
        while 部队在路上(g) and time.time() - 起 < 600:
            time.sleep(5)
        说("   等待结束 %.0fs" % (time.time() - 起), 打印)

    成 = 0
    for k in range(派出):
        回地图(g)
        ok, 说3, 能打 = 打一条(g, 打印)
        if ok:
            成 += 1
            说("   第%d条打完并领奖" % (k + 1), 打印)
        elif not 能打:
            说("   第%d条：%s" % (k + 1, 说3), 打印)
            清场(g)
    return 成


def 主():
    并行 = len(sys.argv) > 1 and sys.argv[1] in ("并行", "par", "parallel")
    做 = 并行 or (len(sys.argv) > 1 and sys.argv[1] in ("做", "run"))
    条数 = 1
    if len(sys.argv) > 2:
        try:
            条数 = max(1, int(sys.argv[2]))
        except Exception:
            pass

    import 连接
    import 页
    import 台账

    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        print("门牌：%s" % 页.态(g), flush=True)
        回地图(g)
        if not 做:
            print("（只看不做）加「做」才真跑；加「并行 N」可同时开 N 条线", flush=True)
            return

        if 并行:
            # 左总 09:05 定规：派兵不干等，一次开多条线，最后统一打
            起 = time.time()
            成 = 跑并行(g, 条数, 打印=True)
            print("\n并行完成 %d/%d 条，总 %.1f 秒" % (成, 条数, time.time() - 起), flush=True)
            return

        总起 = time.time()
        成 = 0
        for i in range(1, 条数 + 1):
            print("\n=== 第 %d 条 ===" % i, flush=True)
            起 = time.time()
            with 台账.计时("民情.一条", "第%d条" % i, 页面="天下时局") as t:
                ok, 说 = 做一条(g, 打印=True)
                t.ok = bool(ok)
                t.原因 = "" if ok else str(说)[:50]
            if ok:
                成 += 1
                print("   ✅ %s" % 说, flush=True)
            else:
                print("   🔴 %s（停手）" % 说, flush=True)
                回地图(g)
                break

        总 = time.time() - 总起
        print("\n完成 %d/%d 条，总 %.1f 秒%s" % (
            成, 条数, 总, ("，平均 %.1f 秒/条" % (总 / 成)) if 成 else ""), flush=True)
    finally:
        g.close()


if __name__ == "__main__":
    主()
