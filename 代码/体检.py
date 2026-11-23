# -*- coding: utf-8 -*-
"""体检.py —— 一条命令查清「为什么点不动 / 读数为什么怪」

左总 2026-11-10 22:1x 提「是不是自己的代码有问题或者文件太大了？要不先整理一下」
⇒ 真正的痛点不是代码大，是**出问题时要试一小时才知道卡在哪一层**。
   这个模块把七层挨个测一遍，最后给一句结论 + 该做什么。

七层（顺序就是排查顺序，前一层不过后面不用看）：
  1 注入器 62000 在听吗
  2 常驻服务 62002 活着吗（ping 要回包）
  3 eval 通不通（1+1 必须等于 2）—— 不过就是服务串包了，重启服务
  4 游戏页连上了吗（frames[1].Laya 存在）
  5 页面读得到字吗（字数 > 0）
  6 坐标标定就绪吗
  7 **点击生效吗**（点底栏「封地」，看页面/文字有没有变）—— 这层不过就是
     「能读不能写」：注入器跟小程序的启动顺序反了

用法：
    python run.py 体检        # 只跑 1~6 层，不点任何按钮（安全）
    python run.py 体检 点      # 加上第 7 层：真点一次底栏「封地」（只是导航，零消耗）

返回码：0 全过 / 1 有层没过
"""
import json
import os
import socket
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def 行(t=""):
    print(t, flush=True)


def _问服务(req, 超时=15):
    s = socket.create_connection(("127.0.0.1", 62002), timeout=超时)
    try:
        s.sendall(json.dumps(req, ensure_ascii=False).encode() + b"\n")
        buf = b""
        while b"\n" not in buf:
            d = s.recv(65536)
            if not d:
                break
            buf += d
        return json.loads(buf.split(b"\n", 1)[0].decode("utf-8", "replace"))
    finally:
        try:
            s.close()
        except Exception:
            pass


def 主():
    点测 = any(a in ("点", "点击", "full") for a in sys.argv[1:])
    结果 = []
    建议 = []

    def 记(层, ok, 说, 修=None):
        结果.append((层, ok, 说))
        行("  %s %-16s %s" % ("✓" if ok else "✗", 层, 说))
        if not ok and 修:
            建议.append(修)
        return ok

    行()
    行("  ========== 通道体检 ==========")
    import 通道

    # 1 注入器
    ok1 = 记("1 注入器 62000", 通道.端口在听(通道.端口_CDP),
             "在听" if 通道.端口在听(通道.端口_CDP) else "没在听")
    if not ok1:
        建议.append("双击项目根 启动.bat（那个「三国-服务」窗口别关），再打开小程序")
        结果汇总(结果, 建议)
        return 1
    记("  游戏窗口", 通道.游戏窗口在(), "可见" if 通道.游戏窗口在() else "找不到窗口")

    # 2 常驻服务
    if not 通道.服务活着():
        行("  … 常驻服务没在跑，现在拉起来")
        通道.起常驻服务(等就绪=90, 说=lambda s: 行("    " + s))
    ok2 = 记("2 常驻服务 62002", 通道.服务活着(),
             "ping 有回包" if 通道.服务活着() else "ping 不应答")
    if not ok2:
        建议.append("62002 起不来：看 代码/挂.py 是否在、python run.py serve 能不能单独跑")
        结果汇总(结果, 建议)
        return 1

    # 3 eval 串包检测
    try:
        r = _问服务({"op": "eval", "js": "1+1"})
        v = r.get("ret")
        ok3 = (v == 2)
        记("3 eval 通不通", ok3, "1+1=%r" % (v,))
    except Exception as e:
        ok3 = False
        记("3 eval 通不通", False, "异常 %s" % str(e)[:50])
    if not ok3:
        建议.append("🔴 服务串包了：杀掉 62002 进程再起一次（这是本轮抓到的真坑，"
                    "表现是读数全是怪值、类型对不上、点不动）")
        结果汇总(结果, 建议)
        return 1

    # 4 游戏页
    try:
        r = _问服务({"op": "eval", "js": "typeof (window.frames[1] && window.frames[1].Laya)"})
        ok4 = (r.get("ret") == "object")
        记("4 游戏页 Laya", ok4, "frames[1].Laya 类型=%r" % (r.get("ret"),))
    except Exception as e:
        ok4 = False
        记("4 游戏页 Laya", False, "异常 %s" % str(e)[:50])
    if not ok4:
        建议.append("游戏页没连上：小程序是不是还停在登录页？先 python 代码\\进场.py")

    # 5 页面可读
    import 认屏
    import 页
    g = 服接()
    W = 认屏.字面(g) if g else []
    记("5 页面可读", len(W) > 0, "字面 %d 条｜门牌=%s｜认屏=%s"
       % (len(W), 页.态(g) if g else "?", 认屏.认(g) if g else "?"))
    if len(W) == 0:
        建议.append("读不到字：要么在加载中（等 30~120 秒），要么通道半死（重开小程序）")

    # 6 坐标标定
    import 坐标
    if g and not 坐标.就绪():
        坐标.标定(g, 静默=True)
    快 = 坐标.快照() if g else {}
    记("6 坐标标定", bool(快.get("就绪")),
       "sx=%.4f oy=%.0f 视口=%sx%s 来源=%s"
       % (快.get("sx", 0), 快.get("oy", 0), 快.get("视口W"), 快.get("视口H"),
         快.get("来源")))

    # 7 点击生效（可选）
    if 点测 and g and len(W) > 0:
        前页 = 认屏.认(g)
        前字 = set(w.strip() for w in W)
        import 仓库
        _, d = 仓库.底栏(g, "封地", 打印=False)
        time.sleep(1.8)
        后页 = 认屏.认(g)
        后字 = set(w.strip() for w in 认屏.字面(g))
        # ★ 2026-11-10 22:3x 收紧：只认「认屏真的换了」，不认字面集合抖动
        #   （浮层动画/计时器都会让字面变化，之前一改就误报「可以干活」，
        #    实际底栏被「国战表彰」弹窗盖着，点不动）
        变 = (后页 != 前页)
        记("7 点击生效", 变, "点底栏封地：认屏 %s → %s%s"
           % (前页, 后页, "" if 变 else "（没换页 = 点击被吞：先截图看有没有弹窗）"))
        if not 变:
            建议.append("🔴 能读不能写（注入的点击不被游戏接收）。解法："
                        "关掉小程序 → 双击 启动.bat → **再**打开小程序，顺序不能反")

    结果汇总(结果, 建议)
    return 0 if all(ok for _, ok, _ in 结果) else 1


def 服接():
    try:
        import 服
        return 服.接()
    except Exception as e:
        行("  ✗ 连不上常驻服务：%s" % str(e)[:60])
        return None


def 结果汇总(结果, 建议):
    坏 = [r for r in 结果 if not r[1]]
    行()
    行("  ---------- 结论 ----------")
    if not 坏:
        行("  🟢 七层全过，可以干活")
    else:
        行("  🔴 卡在：%s" % "、".join(r[0] for r in 坏))
        for i, s in enumerate(dict.fromkeys(建议), 1):
            行("  %d. %s" % (i, s))
    行()


if __name__ == "__main__":
    try:
        sys.exit(主())
    except KeyboardInterrupt:
        sys.exit(130)
