# -*- coding: utf-8 -*-
"""
轻量界面识别器 —— 用少量锚点区域的特征做指纹，替代全图分析。

用法：
    python 界面.py id                # 识别当前界面（抓图+匹配，约 60ms）
    python 界面.py id 截图/x.png     # 识别指定图片
    python 界面.py learn 界面名      # 学一个新界面（抓当前画面存指纹）
    python 界面.py list              # 列出已知界面

原理：
    每个界面取 3 个固定比例区域（标题带/中部/底栏），各自缩到 24x12 灰度，
    拼成一维向量作为签名。识别时只算这 3 个小块的欧氏距离，
    不需要读全图、不需要人看图。
"""
import sys, os, json, time, subprocess
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
FP_FILE = os.path.join(ROOT, "记忆", "界面指纹.json")

# 三个锚点区域（按图片宽高的比例），覆盖不同层级的信息
REGIONS = [
    ("title", (0.00, 0.085, 1.00, 0.195)),   # 标题条：每个界面标题不同
    ("mid",   (0.08, 0.300, 0.95, 0.560)),   # 中部主内容
    ("btm",   (0.00, 0.870, 1.00, 1.000)),   # 底栏/底部按钮
]
GRID = (24, 12)   # 每块缩到 24x12
UNKNOWN_DIST = 4.5   # 超过则记一笔"未见过的界面"（仍返回最近名字，不中断流程）
# 实测：同界面不同武将立绘最大 4.30；不同界面通常 > 5
# 区域权重：标题/底栏决定"这是什么界面"，中部（立绘、地图）同类界面差异大，降权
WEIGHTS = {"title": 1.0, "mid": 0.35, "btm": 1.0}


def signature(img):
    """把图片压成固定长度向量，O(ms) 级。title/btm 权重高，mid（立绘/地图）降权"""
    g = img.convert("L")
    W, H = g.size
    vec = []
    for name, (x0, y0, x1, y1) in REGIONS:
        box = (int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H))
        patch = g.crop(box).resize(GRID, Image.BILINEAR)
        vec.append(np.asarray(patch, dtype=np.float32).ravel() / 255.0 * WEIGHTS[name])
    return np.concatenate(vec)


def grab(path=None):
    """抓当前游戏窗口（复用 抓屏.py，保证与点击坐标同源）"""
    if path and os.path.exists(path):
        return Image.open(path).convert("RGB")
    out = os.path.join(ROOT, "截图", "_界面.png")
    t0 = time.time()
    subprocess.run([sys.executable, os.path.join(ROOT, "抓屏.py"), "shot", "_界面.png"], capture_output=True)
    dt = time.time() - t0
    return Image.open(out).convert("RGB"), dt


def load_fp():
    if os.path.exists(FP_FILE):
        return json.load(open(FP_FILE, encoding="utf-8"))
    return {}


def save_fp(fp):
    os.makedirs(os.path.dirname(FP_FILE), exist_ok=True)
    json.dump(fp, open(FP_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def cmd_learn(name):
    img = grab()
    if isinstance(img, tuple):
        img = img[0]
    fp = load_fp()
    sig = signature(img)
    fp.setdefault(name, [])
    # 每个界面最多存 4 个样本（覆盖不同状态，如不同城池名）
    fp[name].append([round(float(v), 4) for v in sig])
    fp[name] = fp[name][-4:]
    save_fp(fp)
    print("已学习界面: %s（现有样本 %d 个）" % (name, len(fp[name])))


def cmd_list():
    fp = load_fp()
    print("已知界面 %d 个：" % len(fp))
    for k, v in sorted(fp.items()):
        print("  %-16s %d 个样本" % (k, len(v)))


def cmd_id(path=None, verbose=True):
    t0 = time.time()
    img = grab(path)
    grab_ms = 0
    if isinstance(img, tuple):
        img, grab_ms = img
    sig = signature(img)
    fp = load_fp()
    if not fp:
        print("还没有任何指纹，先用 python 界面.py learn 界面名 学几个")
        return None
    best, best_d = None, 1e9
    scores = []
    for name, samples in fp.items():
        d = min(float(np.linalg.norm(sig - np.array(s, dtype=np.float32))) for s in samples)
        scores.append((d, name))
        if d < best_d:
            best_d, best = d, name
    scores.sort()
    total_ms = (time.time() - t0) * 1000
    if verbose:
        print("识别: %s   距离=%.2f   抓图%.0fms 匹配%.0fms 合计%.0fms" %
              (best, best_d, grab_ms * 1000, total_ms - grab_ms * 1000, total_ms))
        if len(scores) > 1:
            print("  次优: %s (%.2f)  差距 %.2f" % (scores[1][1], scores[1][0], scores[1][0] - best_d))
    return best, best_d, total_ms


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "id"
    if cmd == "learn":
        cmd_learn(sys.argv[2])
    elif cmd == "list":
        cmd_list()
    elif cmd == "id":
        cmd_id(sys.argv[2] if len(sys.argv) > 2 else None)
    else:
        print(__doc__)
