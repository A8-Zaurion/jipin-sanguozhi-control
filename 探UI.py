# -*- coding: utf-8 -*-
"""探针：能不能直接读到游戏（Laya）的 UI 树 —— 能读就不用再猜坐标了。"""
import 连接

探针 = [
    ("iframe 数", 'document.querySelectorAll("iframe").length'),
    ("canvas 数", 'document.querySelectorAll("canvas").length'),
    ("window 键", 'Object.keys(window).slice(0,20).join(",")'),
    ("frames[0].Laya", 'typeof (window.frames[0] && window.frames[0].Laya)'),
    ("顶层 document 标题", 'document.title'),
    ("gamecanvas id", 'Array.from(document.querySelectorAll("canvas")).map(function(c){return c.id+":"+c.width+"x"+c.height}).join(",")'),
]

g = 连接.Game(verbose=False)
g.port = 62000
g.connect()
try:
    for 名, expr in 探针:
        try:
            print("%-16s → %s" % (名, g.eval(expr)))
        except Exception as e:
            print("%-16s → 失败 %s" % (名, str(e)[:60]))
finally:
    g.close()
