# -*- coding: utf-8 -*-
"""探针2：找 Laya 全局对象 + 取画布在页面里的精确位置（这一条能根治坐标漂移）"""
import 连接

探针 = [
    ("canvas 位置", 'JSON.stringify(document.getElementById("layaCanvas").getBoundingClientRect())'),
    ("canvas dpr", 'window.devicePixelRatio'),
    ("frames 里的 Laya", 'JSON.stringify([0,1].map(function(i){try{return typeof window.frames[i].Laya}catch(e){return "x"}}))'),
    ("frames 名字", 'JSON.stringify([0,1].map(function(i){try{return window.frames[i].name||"-"}catch(e){return "x"}}))'),
    ("全局含 stage 的键", 'Object.keys(window).filter(function(k){try{return window[k]&&window[k].stage}catch(e){return false}}).join(",")'),
    ("试 window.game", 'typeof window.game'),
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
