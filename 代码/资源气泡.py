# -*- coding: utf-8 -*-
"""资源气泡.py —— 封地地图上的资源产出气泡（左总 2026-11-08 09:56「有这种图标及时领取」）

实测结构（2026-11-08 10:0x，真机）：
    气泡 = ui/icon_paopao03.png (76×98) + later/img_icon_0X_big.png (80×80)
    父容器 name='icon'，它的上一级带 click 事件；旁边挂着数字（91200 / 218880 / 85680）。

★★ 2026-11-10 15:5x 大修（新版游戏 v7.0.2 把老办法全部打废了）★★
    症状：`python run.py res` 报「点了没少（7→7）」、`日常跑` 报「绿环 10 个 → 实收 0」，
          但同一时刻页签切换、领奖按钮全都正常 —— 不是掉线。
    真因（剖节点树拿到硬证据）：
      气泡的 click 其实绑在一个 **0×0 的空节点**上（name='' 76×98 图标的第 3 层祖先，
      @(429,740) 与图标不同位）。老代码把 Laya CLICK 派发到这个 0×0 节点，
      **新版引擎按尺寸做命中测试，0×0 直接不响应**，所以派发永远「ok 但没变化」。
    正解两条（本轮真机验过）：
      ① **真鼠标点气泡中心** = 图标左上角 + 半个宽高（76/2, 98/2）。
         实测点 (399,662) 左上角无效，点 (437,711) 中心 → 气泡 7→5，一次领掉 2 个。
      ② **屏幕外的气泡必须先把地图拖进来**，新版不再支持屏幕外派发
         （与 领取.py 里那句「引擎先做视口裁剪」一致）。
         `调.拖拽()` 对封地地图**有效**（本轮首次验证）：
         手指 (520,700)→(200,400) = 位移 (-320,-300)，地图内容实际位移 (-645,-521)。
    所以本文件的执行顺序改成：屏幕内 → 鼠标点中心；屏幕外 → 拖地图再点；派发只作兜底。

铁律：
    · 只领资源气泡，禁词一个都不点；元宝余额一掉立刻停
    · 硬证据 = 气泡数量减少；没少就停，绝不空转
    · 每次重新扫，不缓存坐标（领掉一个节点树就变了）

用法：
    python 资源气泡.py        只列不点
    python 资源气泡.py 做      领到没有为止
"""
import sys
import time

# 可安全点击的区域（舞台坐标）。避开顶栏资源条（y<110）、底栏五格（y>990）、
# 左侧活动栏（x<130）。气泡中心落在里面才用鼠标点。
安全区 = (150, 130, 620, 985)

# 屏幕外的气泡靠拖地图推进来。一次最多拖 6 下，防死循环。
最多拖 = 6

JS_列 = r"""
(function(){
  var L=window.frames[1].Laya,seen=[],out=[];
  function vis(n){var p=n,k=0;while(p&&k++<60){if(p.visible===false)return false;p=p.parent;}return true;}
  function texts(n,d,acc){
    if(!n||d>6)return acc;
    try{if(typeof n.text==='string'&&n.text.trim())acc.push(n.text.trim());}catch(e){}
    var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)texts(c[i],d+1,acc);
    return acc;
  }
  function walk(n,d){
    if(!n||d>50)return;
    try{
      var sk=String(n.skin||'');
      if(vis(n)&&sk.indexOf('paopao03')>=0&&(n.width||0)>0){
        var q=n,k=0,clk=null;
        while(q&&k++<8){
          try{if(!clk&&q._events&&Object.keys(q._events).indexOf('click')>=0)clk=q;}catch(e){}
          q=q.parent;
        }
        if(clk&&seen.indexOf(clk)<0){
          seen.push(clk);
          var p=n.localToGlobal(new L.Point(0,0));
          var root=n;for(var z=0;z<5;z++){if(root.parent)root=root.parent;}
          var num='';var ts=texts(root,0,[]);
          for(var i=0;i<ts.length;i++){if(/^\d{3,8}$/.test(ts[i])){num=ts[i];break;}}
          out.push({x:Math.round(p.x),y:Math.round(p.y),
                    w:Math.round(n.width||0),h:Math.round(n.height||0),num:num});
        }
      }
    }catch(e){}
    var c=n._childs||n.children;if(c)for(var i=0;i<c.length;i++)walk(c[i],d+1);
  }
  walk(L.stage,0);
  return JSON.stringify(out);
})()"""

JS_领一个 = r"""
(function(){
  var L=window.frames[1].Laya,seen=[],first=null,n=0;
  function vis(k){var p=k,j=0;while(p&&j++<60){if(p.visible===false)return false;p=p.parent;}return true;}
  function texts(k,d,acc){
    if(!k||d>6)return acc;
    try{if(typeof k.text==='string'&&k.text.trim())acc.push(k.text.trim());}catch(e){}
    var c=k._childs||k.children;if(c)for(var i=0;i<c.length;i++)texts(c[i],d+1,acc);
    return acc;
  }
  function walk(k,d){
    if(!k||d>50)return;
    try{
      var sk=String(k.skin||'');
      if(vis(k)&&sk.indexOf('paopao03')>=0&&(k.width||0)>0){
        var q=k,j=0,clk=null;
        while(q&&j++<8){
          try{if(!clk&&q._events&&Object.keys(q._events).indexOf('click')>=0)clk=q;}catch(e){}
          q=q.parent;
        }
        if(clk&&seen.indexOf(clk)<0){
          seen.push(clk);n++;
          if(!first){
            var p=k.localToGlobal(new L.Point(0,0));
            var root=k;for(var z=0;z<5;z++){if(root.parent)root=root.parent;}
            var num='';var ts=texts(root,0,[]);
            for(var i=0;i<ts.length;i++){if(/^\d{3,8}$/.test(ts[i])){num=ts[i];break;}}
            first={clk:clk,num:num,x:Math.round(p.x),y:Math.round(p.y)};
          }
        }
      }
    }catch(e){}
    var c=k._childs||k.children;if(c)for(var i=0;i<c.length;i++)walk(c[i],d+1);
  }
  walk(L.stage,0);
  if(!first)return 'none';
  try{
    first.clk.event('click',{type:'click',target:first.clk,currentTarget:first.clk,
                             stopPropagation:function(){},preventDefault:function(){}});
    return 'ok|'+first.num+'|'+first.x+','+first.y+'|'+n;
  }catch(e){return 'err:'+e.message;}
})()"""

# ★ 10:0x 实测纠错：左侧活动栏**常驻**挂着「首充特惠 / 惊喜礼包 / 限时免单」，
#   把这些词放进守卫会一进循环就误停。本模块只做「点资源气泡」，
#   根本碰不到活动栏；所以只盯真正会扣钱的**确认类**弹窗词。
危险词 = ("确认购买", "支付", "元宝不足", "立即完成")


def _连():
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    return g


def 列(g):
    """只读：当前有多少个资源气泡、各挂什么数字、各自多大。"""
    import json
    try:
        r = g.eval(JS_列)
        a = r if isinstance(r, list) else json.loads(r or "[]")
        return a
    except Exception:
        return []


def 元宝(g):
    """顶栏最左边那颗数字（实测 1741）。"""
    import 扫表
    a = []
    for o in 扫表.扫(g):
        if o.get("显") and o["y"] < 110 and o["w"] < 160:
            p = (o.get("文") or "").strip().split()
            if p and p[0].isdigit() and int(p[0]) < 100000:
                a.append((o["x"], int(p[0])))
    a.sort()
    return a[0][1] if a else None


def 有禁词(g):
    import 认屏
    文 = " ".join(认屏.字面(g))
    return [k for k in 危险词 if k in 文]


def 中心(o):
    """气泡的**可点中心**。★ 别用左上角：实测点左上角 (399,662) 三下都没反应，
    点中心 (437,711) 一次就领掉。命中测试是按图标矩形算的。"""
    return (o["x"] + (o.get("w") or 76) / 2.0, o["y"] + (o.get("h") or 98) / 2.0)


def 可点(o):
    cx, cy = 中心(o)
    return 安全区[0] <= cx <= 安全区[2] and 安全区[1] <= cy <= 安全区[3]


def 拖进屏(g, 打印=False):
    """把屏幕外的气泡往屏幕里拖一次。返回 True = 真拖了。

    ★ 2026-11-10 15:5x 首次验通「调.拖拽 对封地地图有效」：
      手指 (520,700)→(200,400) 位移 (-320,-300)，地图内容实际位移 (-645,-521)，
      比例约 1.8~2.0 倍。所以宁可多拖几轮、每轮重扫，也不要按比例一次算准。
    """
    import 调
    a = 列(g)
    外 = [o for o in a if not 可点(o)]
    if not 外:
        return False
    o = 外[0]
    cx, cy = 中心(o)

    sx = ex = 460          # 纯垂直拖时 x 固定在中线，避免落到左侧活动栏
    sy = ey = 650
    if cx > 安全区[2]:
        sx, ex = 520, 200      # 气泡在右边 → 手指往左拖，内容左移
    elif cx < 安全区[0]:
        sx, ex = 200, 520      # 气泡在左边 → 手指往右拖，内容右移
    if cy > 安全区[3]:
        sy, ey = 780, 380      # 气泡在下面 → 手指往上拖，内容上移
    elif cy < 安全区[1]:
        sy, ey = 380, 780      # 气泡在上面 → 手指往下拖，内容下移

    if sx == ex and sy == ey:
        return False
    调.拖拽(g, sx, sy, ex, ey)
    if 打印:
        print("   拖地图 %s→%s（气泡 %s 在 (%d,%d) 屏幕外）"
              % ((sx, sy), (ex, ey), o.get("num"), cx, cy), flush=True)
    return True


def _等气泡减少(g, 前数, 最多秒=1.5, 间隔=0.05):
    """点完盯气泡数量掉下来就走。判据没变：还是「气泡数量减少」才算领到。
    ★ 11-10 从 1.3 秒放宽到 1.5 秒：一次点可能连领 2~3 个，回落要慢半拍。"""
    截止 = time.time() + 最多秒
    while True:
        后数 = len(列(g))
        if 后数 < 前数:
            return 后数
        if time.time() >= 截止:
            return 后数
        time.sleep(间隔)


def 领完(g, 最多=16, 打印=True):
    """领到没有为止。硬证据 = 气泡数量减少；一次没少就停。

    执行顺序（2026-11-10 改）：
        屏幕内有气泡 → 真鼠标点它中心
        屏幕内没有    → 拖地图把屏幕外的推进来（最多 6 次）
        派发兜底      → 只有鼠标点了没少才试一次，仍然不行就停，不空转
    """
    import 调

    def 说(t):
        if 打印:
            print("   " + t, flush=True)

    初元宝 = 元宝(g)
    领了 = []
    拖了 = 0
    for i in range(最多):
        k = 有禁词(g)
        if k:
            说("🔴 禁词 %s → 停" % k)
            break
        今元宝 = 元宝(g)
        if 今元宝 is not None and 初元宝 is not None and 今元宝 < 初元宝:
            说("🔴 元宝 %s→%s → 停" % (初元宝, 今元宝))
            break

        前 = 列(g)
        前数 = len(前)
        if 前数 <= 0:
            说("没有资源气泡了 → 收工")
            break

        内 = [o for o in 前 if 可点(o)]
        if not 内:
            if 拖了 >= 最多拖:
                说("剩 %d 个气泡拖不进屏幕（拖了 %d 次）→ 停" % (前数, 拖了))
                break
            说("轮%d：%d 个气泡全在屏幕外" % (i + 1, 前数))
            拖了 += 1
            if not 拖进屏(g, 打印):
                说("拖不动了 → 停")
                break
            continue

        o = 内[0]
        cx, cy = 中心(o)
        说("轮%d：点 %s 中心(%d,%d)（%d 个）" % (i + 1, o.get("num") or "?", cx, cy, 前数))
        调.鼠标点(g, cx, cy, 后等=0.15)
        后数 = _等气泡减少(g, 前数)
        if 后数 >= 前数:
            # 兜底：鼠标点不动就试一次老的引擎派发（别的版本可能反过来）
            r = g.eval(JS_领一个)
            说("   鼠标没少 → 派发兜底 %s" % (r if isinstance(r, str) else "?"))
            后数 = _等气泡减少(g, 前数)
        if 后数 >= 前数:
            说("点了没少（%d→%d）→ 停，不空转" % (前数, 后数))
            break
        领了.append("%s(%d→%d)" % (o.get("num") or "?", 前数, 后数))
        说("   ✅ 领到 %s（%d→%d）" % (o.get("num") or "?", 前数, 后数))

    return {"领了": 领了, "元宝始": 初元宝, "元宝终": 元宝(g)}


def 主():
    g = _连()
    try:
        import 页
        print("门牌:", 页.态(g))
        a = 列(g)
        print("资源气泡 %d 个:" % len(a))
        for o in a:
            cx, cy = 中心(o)
            print("   %-10s (%4d,%4d)  中心(%4d,%4d)  %s"
                  % (o["num"], o["x"], o["y"], cx, cy, "可点" if 可点(o) else "屏幕外"))
        if not (len(sys.argv) > 1 and sys.argv[1] in ("做", "run", "领")):
            print("（只列不点，加「做」才真领）")
            return 0
        r = 领完(g, 打印=True)
        print("=" * 36)
        print("  领了 %d 批：%s" % (len(r["领了"]), "、".join(r["领了"]) or "无"))
        print("  元宝 %s → %s" % (r["元宝始"], r["元宝终"]))
        return 0
    finally:
        g.close()


if __name__ == "__main__":
    raise SystemExit(主())
