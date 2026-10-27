# -*- coding: utf-8 -*-
"""
守候器：常驻挂住 62000 下游 CDP，反复探测 target。
用途：验证"小程序连上 9421 后因没有下游客户端而超时被杀"的假设。

用法: python 守候.py [持续秒数]
"""
import sys
import time
import traceback

from ws import WS

PORT = 62000
DURATION = int(sys.argv[1]) if len(sys.argv) > 1 else 180


def probe_loop(deadline):
    try:
        w = WS("127.0.0.1", PORT, "/", timeout=5.0)
    except Exception as e:
        print("[守候] 连 62000 失败: %s" % e, flush=True)
        return False
    print("[守候] 已挂上 62000，开始探测...", flush=True)
    seq = 0
    try:
        while time.time() < deadline:
            seq += 1
            try:
                w._id += 1
                mid = w._id
                w.send_json({"id": mid, "method": "Target.getTargets", "params": {}})
                r = w.recv_json(want_id=mid, timeout=2.5)
                infos = r.get("result", {}).get("targetInfos")
                if infos is not None:
                    print("[守候] 探测#%d 拿到 %d 个 target" % (seq, len(infos)),
                          flush=True)
                    for t in infos:
                        print("   [%s] %s | %s" % (t.get("type"),
                                                   (t.get("title") or "")[:28],
                                                   (t.get("url") or "")[:70]),
                              flush=True)
                    return True
                print("[守候] 探测#%d 无 result: %s" % (seq, str(r)[:120]), flush=True)
            except Exception as e:
                print("[守候] 探测#%d 超时/异常: %s" % (seq, e), flush=True)
            time.sleep(2.0)
    except Exception:
        traceback.print_exc()
    finally:
        try:
            w.close()
        except Exception:
            pass
    return False


def main():
    deadline = time.time() + DURATION
    while time.time() < deadline:
        if probe_loop(deadline):
            print("[守候] ✅ 通了，target 已拿到", flush=True)
            return 0
        # 连接断了就重连，继续守到截止
        time.sleep(1.0)
    print("[守候] ❌ 到时仍未拿到 target", flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())
