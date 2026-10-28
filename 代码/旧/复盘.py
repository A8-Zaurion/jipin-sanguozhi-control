# -*- coding: utf-8 -*-
"""
复盘.py —— 读 记忆/操作日志.jsonl，自动统计并生成复盘报告

用法：
    python 复盘.py            # 生成报告并打印摘要
    python 复盘.py --write    # 同时把报告写进 记忆/复盘.md

统计内容：
  · 每个界面出现次数、平均识别耗时
  · 每种操作平均耗时（找慢步骤）
  · 高频界面序列（重复出现的操作路径 → 可固化成技能）
  · 未知界面（需要人工命名 → 学习新指纹）
"""
import os, sys, json, time
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(ROOT, "记忆", "操作日志.jsonl")
OUT = os.path.join(ROOT, "记忆", "复盘.md")


def load():
    if not os.path.exists(LOG):
        return []
    recs = []
    for line in open(LOG, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            recs.append(json.loads(line))
        except Exception:
            pass
    return recs


def build(recs):
    ui_cnt = Counter()
    ui_ms = defaultdict(list)
    op_ms = defaultdict(list)
    unknown = Counter()
    seqs = Counter()
    for r in recs:
        seq = []
        for s in r.get("steps", []):
            op = s.get("op")
            if "ms" in s:
                op_ms[op].append(s["ms"])
            if "ui" in s:
                ui_cnt[s["ui"]] += 1
                ui_ms[s["ui"]].append(s["ms"])
                seq.append(s["ui"])
                if s["ui"].startswith("未知"):
                    unknown[s["ui"]] += 1
        if len(seq) >= 2:
            seqs[tuple(seq)] += 1
    return ui_cnt, ui_ms, op_ms, unknown, seqs


def report(recs):
    ui_cnt, ui_ms, op_ms, unknown, seqs = build(recs)
    L = []
    L.append("# 自动复盘报告\n")
    L.append("生成时间：%s　会话数：%d\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), len(recs)))
    if not recs:
        L.append("\n还没有操作日志。用 `python 自动.py \"...\"` 跑几次就会自动记录。\n")
        return "\n".join(L)

    tot_steps = sum(len(r.get("steps", [])) for r in recs)
    tot_ms = sum(r.get("total_ms", 0) for r in recs)
    L.append("| 指标 | 值 |\n|---|---|")
    L.append("| 总步骤 | %d |" % tot_steps)
    L.append("| 总耗时 | %.1f 秒 |" % (tot_ms / 1000.0))
    L.append("| 平均每步 | %.0f ms |" % (tot_ms / max(tot_steps, 1)))
    L.append("")

    L.append("## 界面出现频次（高的优先固化坐标与模板）\n")
    L.append("| 界面 | 次数 | 平均识别耗时 |\n|---|---|---|")
    for name, c in ui_cnt.most_common():
        avg = sum(ui_ms[name]) / max(len(ui_ms[name]), 1)
        L.append("| %s | %d | %.0f ms |" % (name, c, avg))
    L.append("")

    L.append("## 各操作平均耗时（找瓶颈）\n")
    L.append("| 操作 | 次数 | 平均 | 最慢 |\n|---|---|---|---|")
    for op, arr in sorted(op_ms.items(), key=lambda kv: -sum(kv[1]) / max(len(kv[1]), 1)):
        L.append("| %s | %d | %.0f ms | %d ms |" % (op, len(arr), sum(arr) / len(arr), max(arr)))
    L.append("")

    if seqs:
        L.append("## 重复的界面路径（可封装成一步动作）\n")
        for seq, c in seqs.most_common(6):
            if c < 2:
                continue
            L.append("- `%s` ×%d" % (" → ".join(seq), c))
        L.append("")

    if unknown:
        L.append("## 未识别界面（需要学指纹）\n")
        for u, c in unknown.most_common():
            L.append("- %s ×%d　截图在 截图/未知_*.png，确认后跑 `python 界面.py learn 界面名`" % (u, c))
        L.append("")
    return "\n".join(L)


def main():
    recs = load()
    txt = report(recs)
    print(txt)
    if "--write" in sys.argv:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        open(OUT, "w", encoding="utf-8").write(txt)
        print("\n已写入", OUT)


if __name__ == "__main__":
    main()
