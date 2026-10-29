# -*- coding: utf-8 -*-
"""
认屏.py —— 页面识别的唯一实现（左总 2026-10-28 第五优先级的前置）

为什么要单独抽出来：
  以前 挂.py 里有一份 _认页面，任务脚本里又要一份，两份规则迟早打架 ——
  出现"挂说是政务页、脚本按主界面处理"这种事，排查起来极难。
  现在规则只有这一份，谁要用谁来调。

原理：游戏每个页面的**文字集合**就是唯一指纹（5~20ms 读完，零截图）。
      按钮文字可能挂在 text，也可能挂在 label（Laya 的 Button），两个都要看。
"""
import json

JS_字面 = r"""
(function(){
  var L = window.frames[1].Laya;
  if (!L) return JSON.stringify({err: "no Laya"});
  var out = [], n = 0;
  function walk(nd, d){
    if (!nd || d > 40 || n > 20000) return;
    if (nd.visible === false || nd.alpha === 0) return;
    n++;
    var t = (typeof nd.text === "string") ? nd.text : "";
    var lb = (typeof nd.label === "string") ? nd.label : "";
    if (t) out.push(t.slice(0, 24));
    else if (lb) out.push(lb.slice(0, 24));
    var ch = nd._childs || nd.children;
    if (ch) for (var i = 0; i < ch.length; i++) walk(ch[i], d + 1);
  }
  walk(L.stage, 0);
  return JSON.stringify(out);
})
"""


def 字面(g):
    """当前可见的文字/按钮标签列表（可能重复，判断页面够用）"""
    raw = g.eval(JS_字面.strip() + "()")
    if not raw:
        return []
    try:
        d = json.loads(raw)
    except Exception:
        return []
    if isinstance(d, dict):
        return []
    return d


# 规则表：(页面名, 判定函数)  —— **顺序即优先级，先具体后笼统**
# 加新页面就往这里加一行，别在别处另写一套。
def _规则():
    def 有(k, *ws):
        return any(w in x for x in k for w in ws)

    def 含(k, *ws):
        return all(w in k for w in ws)

    return [
        ("登录页",       lambda k: 有(k, "进入游戏")),
        # 仓库 / 商店 / 英雄列表：都是纯列表 UI，靠文字就能认（2026-10-28 21:40 补）
        ("仓库",         lambda k: 有(k, "英雄技锦囊", "初级经验书", "白银沙漏", "黄金科研令")),
        ("商店",         lambda k: 有(k, "竞技商店", "比武商店", "每日5:00刷新", "名士拜访")),
        # 欢迎公告/维护公告：固定的一句话 + 一个「朕已阅」。左总 2026-10-28 16:12：
        # 这种一成不变的页面不该问人、也不该问 AI，认出来直接点了就走。
        ("公告页",       lambda k: 有(k, "朕已阅", "欢迎公告", "兑奖码")),
        # 每日任务面板（主城点「任务」打开）：一整列任务 + 底部「今日已完成 x/y」+「一键领取」。
        # ★ 2026-10-28 17:00 修：这个面板顶部有 6 个页签
        #   政务 / 日常任务 / 英雄培养 / 封地建设 / 沙场点兵 / 加官进爵。
        #   以前当独立页面处理，结果「日常任务」页签下因为顶部也有"自动刷新"字样，
        #   被认成「政务页」—— 页面名一错，动作表/招式/返回全跟着错。
        #   现在统一认成一个「任务面板」（页签不改变页面名），退出方式只有一种：#返回。
        ("任务面板", lambda k: 有(k, "加官进爵", "沙场点兵", "封地建设", "英雄培养", "日常任务")),
        # 建筑升级面板：靠"有空闲的建筑队列 / 立刻升级 / 升级<建筑名>"识别。
        # ⚠ 不能用"正在升级"：建筑开始升级后，地图上的建筑标签本身就会写
        #   "正在升级武馆 30分58秒"，那是地图文字，不是面板 —— 会一直误判成面板开着。
        # 判据只用"这个面板关掉就不可能出现"的字。
        # ❌ 不能写"含'升级'"：底栏常驻按钮就叫「升级」，一写永远成立（20:58 踩过）。
        # ❌ 不能写"有空闲的建筑队列"：面板关掉后这行字会残留在树里且 visible 还是 true，
        #    导致在主城也被认成"面板开着"（21:00 踩过）。用按钮字更可靠。
        ("建筑升级面板", lambda k: 有(k, "立刻升级", "列队空闲中", "直接升级")),
        ("官邸升级面板", lambda k: 有(k, "任意铸币厂", "任意农庄")),
        ("政务可交付",   lambda k: 有(k, "交付任务")),
        ("政务任务详情", lambda k: 有(k, "接受任务")),
        ("政务页",       lambda k: 有(k, "政务奖励", "今日剩余次数", "自动刷新")),
        ("章节任务面板", lambda k: 有(k, "章节奖励", "章节任务")),
        ("战斗结算",     lambda k: 有(k, "战斗胜利", "战斗失败", "战利品")),
        ("战斗",         lambda k: 有(k, "下一战", "撤退")),
        ("群雄列表",     lambda k: 有(k, "剩余挑战次数", "刷新对手")),
        ("征战页",       lambda k: 含(k, "演武场") and 含(k, "探险")),
        ("招募结果",     lambda k: 有(k, "获得武将", "招募成功")),
        ("英雄列表",     lambda k: 有(k, "已招募", "未招募")),
        ("武将详情",     lambda k: 含(k, "武力") and 含(k, "智力") and 含(k, "魅力") and 含(k, "统御")),
        ("爵位页",       lambda k: 有(k, "爵位条件", "官邸等级上限")),
        ("建筑操作条",   lambda k: 含(k, "爵位") and 含(k, "幕府") and 含(k, "史册")),
        # 注意顺序：带建筑名的"封地主城"必须排在"主界面"前面。
        # 主城底部导航也有 世界/英雄/征战/仓库，先判"主界面"会让主城被误认成主界面（实测踩过）。
        ("封地主城",     lambda k: 有(k, "官邸", "农庄", "铸币厂", "锯木厂", "步兵营", "骑兵营", "方士营")),
        ("世界地图",     lambda k: 有(k, "马贼", "匈奴斥候", "官渡", "邺城", "邯郸", "村落", "山贼")),
        ("主界面",       lambda k: 含(k, "世界") and 含(k, "英雄") and 含(k, "征战") and 含(k, "仓库")),
        ("商店",         lambda k: 有(k, "每日5:00刷新", "名士拜访", "书商来访")),
    ]


def 认集(字集):
    """给一组文字，返回页面名。纯字符串匹配，几乎零成本。"""
    k = set(字集)
    if not k:
        return "未知"
    for 名, 判 in _规则():
        try:
            if 判(k):
                return 名
        except Exception:
            continue
    return "未知"


def 认(g):
    """当前在哪一屏"""
    return 认集(字面(g))


if __name__ == "__main__":
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        字 = 字面(g)
        print("页面：%s（%d 条文字）" % (认集(字), len(字)))
        print(" | ".join(list(dict.fromkeys(字))[:30]))
    finally:
        g.close()
