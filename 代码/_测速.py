# -*- coding: utf-8 -*-
"""临时测速（只读，不点击）。用完可删。"""
import json
import time
import sys

sys.path.insert(0, r"C:\Users\44924\Desktop\极品三国志-操控\代码")

from ws import WS

PORT = 62000


def 探(超时=1.5):
    try:
        w = WS("127.0.0.1", PORT, "/", timeout=超时)
    except Exception:
        return False
    try:
        w._id += 1
        mid = w._id
        w.send_json({"id": mid, "method": "Runtime.evaluate",
                     "params": {"expression": "1+1", "returnByValue": True}})
        r = w.recv_json(want_id=mid, timeout=超时)
        return r.get("result", {}).get("result", {}).get("value") == 2
    except Exception:
        return False
    finally:
        try:
            w.close()
        except Exception:
            pass


def 等通道(最多=150):
    t0 = time.time()
    while time.time() - t0 < 最多:
        if 探():
            print("通道通了（等了 %.0f 秒）" % (time.time() - t0), flush=True)
            return True
        time.sleep(1.0)
    print("等了 %.0f 秒还是没通" % 最多, flush=True)
    return False


def 主():
    if not 等通道():
        return 3
    import 连接
    import 认屏
    import 找字
    import 点字

    g = 连接.Game(verbose=False)
    g.port = PORT
    g.connect()
    print("页面：%s" % 认屏.认(g), flush=True)

    def 量(名, fn, n=10):
        ts = []
        for _ in range(n):
            t = time.perf_counter()
            try:
                fn()
            except Exception as e:
                print("  %s 出错: %s" % (名, e), flush=True)
                return
            ts.append((time.perf_counter() - t) * 1000)
        ts.sort()
        print("  %-14s 中位 %6.1f ms   最快 %6.1f   最慢 %6.1f" %
              (名, ts[len(ts) // 2], ts[0], ts[-1]), flush=True)

    print("\n=== 只读测速（不点击）===", flush=True)
    量("eval 往返", lambda: g.eval("1+1"))
    量("认屏.字面", lambda: 认屏.字面(g))
    量("找字.指纹", lambda: 找字.指纹(g))
    量("点字.找", lambda: 点字.找(g, "任务"))
    量("认屏.认", lambda: 认屏.认(g), n=8)

    print("\n=== 只读勘察 ===", flush=True)
    勘察 = r"""
    (function(){
      var w = window.frames[1] || window, L = w.Laya;
      var out = {frames: window.frames.length, 有Laya: !!L};
      if (L){ out.Laya版本 = L.version || (L.__version) || "?"; out.舞台 = [L.stage.width, L.stage.height]; }
      // 数节点
      var n = 0;
      function walk(x, d){ if(!x||d>40||n>30000) return; n++; var c=x._childs||x.children; if(c) for(var i=0;i<c.length;i++) walk(c[i],d+1); }
      if (L) walk(L.stage, 0);
      out.节点数 = n;
      // 找可疑全局（网络/模型/单例）
      var hit = [];
      function scan(obj, tag, dep){
        if (!obj || dep > 1) return;
        var ks = [];
        try { ks = Object.keys(obj); } catch(e){ return; }
        for (var i=0;i<ks.length && hit.length<40;i++){
          var k = ks[i];
          if (/^(net|socket|proto|model|proxy|game|app|manager|mgr|data|store|global)/i.test(k))
            hit.push(tag + "." + k + " : " + (typeof obj[k]));
        }
      }
      scan(w, "frames[1]", 0);
      scan(window, "window", 0);
      out.可疑全局 = hit;
      return JSON.stringify(out);
    })()
    """
    try:
        print(json.dumps(json.loads(g.eval(勘察)), ensure_ascii=False, indent=1), flush=True)
    except Exception as e:
        print("勘察失败: %s" % e, flush=True)

    g.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
