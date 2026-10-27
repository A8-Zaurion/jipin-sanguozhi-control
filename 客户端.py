# -*- coding: utf-8 -*-
"""
CDP 下游客户端（模拟 DevTools 握手，常驻）

目的：验证"小程序连上 9421 后因为下游没有客户端完成握手而被动断开"的假设。
做法：连上 62000 立刻发 Runtime.enable（DevTools 的第一条），常驻不退出，
      周期发送 Runtime.evaluate 探活，收到的每条事件都打印。

用法: python 客户端.py [持续秒数]
"""
import json
import socket
import sys
import time

import ctypes

from ws import WS

PORT = 62000
DURATION = int(sys.argv[1]) if len(sys.argv) > 1 else 600

try:
    ctypes.windll.kernel32.SetConsoleTitleW("三国-客户端")
except Exception:
    pass


def log(*a):
    print("[客户端]", *a, flush=True)


def main():
    deadline = time.time() + DURATION
    w = None
    seq = 0

    def 建连():
        nonlocal w, seq
        w = WS("127.0.0.1", PORT, "/", timeout=5.0)
        seq = 0
        # DevTools 打开时先发的几条
        for m in ("Runtime.enable", "Page.enable", "Log.enable"):
            seq += 1
            w.send_json({"id": seq, "method": m, "params": {}})
        log("已连接并发送 Runtime/Page/Log.enable")

    # 服务可能比本脚本晚就绪（一键启动时两者同时拉起）→ 连不上就等，不退出
    while True:
        try:
            建连()
            break
        except Exception as e:
            if time.time() > deadline:
                log("连接失败且已到时:", e)
                return 1
            log("62000 还没就绪，2 秒后重试（%s）" % str(e)[:60])
            time.sleep(2.0)

    last_probe = 0
    连断次数 = 0
    while time.time() < deadline:
        # 探活
        if time.time() - last_probe > 3:
            last_probe = time.time()
            seq += 1
            try:
                w.send_json({"id": seq,
                             "method": "Runtime.evaluate",
                             "params": {"expression": "1+1", "returnByValue": True}})
            except Exception as e:
                log("发送失败:", e)
                try:
                    w.close()
                except Exception:
                    pass
                连断次数 += 1
                time.sleep(1.0)
                try:
                    建连()
                except Exception as e2:
                    log("重连失败:", e2)
                continue

        try:
            w.sock.settimeout(1.0)
            op, data = w._recv_frame()
            if op == 8:
                raise ConnectionError("服务端关闭")
            if op in (1, 2):
                txt = data.decode("utf-8", "replace")
                try:
                    msg = json.loads(txt)
                except Exception:
                    log("非 JSON 帧:", txt[:120])
                    continue
                mid = msg.get("id")
                if mid is not None:
                    r = msg.get("result")
                    e = msg.get("error")
                    if e:
                        log("响应#%s 错误: %s" % (mid, str(e)[:150]))
                    elif isinstance(r, dict) and r.get("result", {}).get("value") is not None:
                        log("响应#%s = %s" % (mid, r["result"]["value"]))
                    else:
                        log("响应#%s ok" % mid)
                else:
                    log("事件:", msg.get("method"), str(msg.get("params"))[:100])
        except socket.timeout:
            continue
        except Exception as e:
            log("读异常:", e, "→ 重连")
            try:
                w.close()
            except Exception:
                pass
            time.sleep(1.0)
            try:
                建连()
            except Exception as e2:
                log("重连失败:", e2)
                time.sleep(1.0)

    try:
        w.close()
    except Exception:
        pass
    log("到时退出（连断 %d 次）" % 连断次数)
    return 0


if __name__ == "__main__":
    sys.exit(main())
