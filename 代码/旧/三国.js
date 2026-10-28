#!/usr/bin/env node
/**
 * 极品三国志 · 操控 CLI
 * 通道：WMPFDebugger → CDP → Input.dispatchTouchEvent（绕开微信输入过滤）
 *
 * 用法：
 *   node 三国.js status                检查通道是否可用
 *   node 三国.js info                  页面 / canvas 信息
 *   node 三国.js tap <cssX> <cssY>     CSS 坐标点击（页面坐标系）
 *   node 三国.js tapr <px> <py>        物理坐标点击（自动换算成 CSS）
 *   node 三国.js seq "x1,y1;x2,y2;..."  连续点击（每步间隔 0.4 秒）
 *   node 三国.js eval "<js表达式>"      在页面里执行 JS
 *   node 三国.js shot [文件名]          截图（需 python + pillow）
 *
 * 坐标换算（config.json → viewport）：
 *   cssX = (物理x − originX) / dpr
 *   cssY = (物理y − originY) / dpr
 */
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");
const WebSocket = require(path.join(__dirname, "WMPFDebugger", "node_modules", "ws"));

const CFG = JSON.parse(fs.readFileSync(path.join(__dirname, "config.json"), "utf8"));
const CFG_CDP = CFG.cdp || {};
const CDP_URL = CFG_CDP.url || "ws://127.0.0.1:62000";
const VP = CFG_CDP.viewport || { cssW: 389, cssH: 719, dpr: 2, originX: 13, originY: 0 };

// ---------- CDP ----------
let ws, seqId = 0;
const pending = new Map();

function connect() {
    return new Promise((resolve, reject) => {
        ws = new WebSocket(CDP_URL);
        const t = setTimeout(() => reject(new Error(
            "连不上 " + CDP_URL + "\n" +
            "  1) 是否已启动 WMPFDebugger？（双击 启动.bat）\n" +
            "  2) 是否已在小程序里点 ··· → 重新进入小程序？\n" +
            "  3) 重进之后容器进程会重建，需要重启 WMPFDebugger 再重进一次"
        )), 6000);
        ws.on("open", () => { clearTimeout(t); resolve(); });
        ws.on("error", () => { clearTimeout(t); reject(new Error("连不上 " + CDP_URL)); });
        ws.on("message", (d) => {
            let m;
            try { m = JSON.parse(d.toString()); } catch { return; }
            const p = pending.get(m.id);
            if (p) { pending.delete(m.id); m.error ? p.reject(new Error(JSON.stringify(m.error))) : p.resolve(m.result); }
        });
    });
}

function call(method, params) {
    return new Promise((resolve, reject) => {
        const id = ++seqId;
        pending.set(id, { resolve, reject });
        ws.send(JSON.stringify({ id, method, params: params || {} }));
        setTimeout(() => { if (pending.has(id)) { pending.delete(id); reject(new Error("超时: " + method)); } }, 10000);
    });
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function evaluate(expression) {
    const r = await call("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
    if (r && r.exceptionDetails) throw new Error("JS 异常: " + JSON.stringify(r.exceptionDetails));
    return r && r.result ? r.result.value : undefined;
}

// ---------- 触摸点击 ----------
async function tapCss(x, y, holdMs = 80) {
    const pt = { x, y, id: 1, radiusX: 2, radiusY: 2, force: 1 };
    await call("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [pt] });
    await sleep(holdMs);
    await call("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
}

const physToCss = (px, py) => ({
    x: (px - VP.originX) / VP.dpr,
    y: (py - VP.originY) / VP.dpr,
});

// 拖拽（地图移动）：touchStart → 多次 touchMove → touchEnd
async function dragCss(x1, y1, x2, y2, steps = 12, stepMs = 18) {
    const mk = (x, y) => ({ x, y, id: 1, radiusX: 2, radiusY: 2, force: 1 });
    await call("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [mk(x1, y1)] });
    for (let i = 1; i <= steps; i++) {
        const t = i / steps;
        const x = x1 + (x2 - x1) * t;
        const y = y1 + (y2 - y1) * t;
        await call("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [mk(x, y)] });
        await sleep(stepMs);
    }
    await sleep(90);
    await call("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
}

// ---------- 截图 ----------
function shot(name) {
    const grabPy = path.join(__dirname, "抓屏.py");
    if (!fs.existsSync(grabPy)) {
        console.log("缺少 抓屏.py，可用 node 三国.js eval 取状态代替");
        return;
    }
    try {
        execFileSync("python", [grabPy, "shot", name || "ui_当前.png"], { cwd: __dirname, stdio: "inherit" });
    } catch (e) {
        console.log("截图失败:", e.message);
    }
}

// ---------- main ----------
(async () => {
    const cmd = process.argv[2] || "help";
    try {
        if (cmd === "help" || cmd === "-h") {
            console.log(fs.readFileSync(__filename, "utf8").split("*/")[0].replace(/^.*?\/\*\*/s, ""));
            process.exit(0);
        }

        await connect();

        if (cmd === "status") {
            const v = await evaluate("1+1");
            console.log("通道正常，1+1 =", v);
        } else if (cmd === "info") {
            const s = await evaluate(`JSON.stringify({
                iw: window.innerWidth, ih: window.innerHeight,
                dpr: window.devicePixelRatio,
                title: document.title,
                canvas: (function(){var c=document.querySelector('canvas'); if(!c) return null;
                    var r=c.getBoundingClientRect(); return {w:c.width,h:c.height,rx:r.left,ry:r.top,rw:r.width,rh:r.height};})()
            })`);
            console.log(s);
        } else if (cmd === "tap") {
            const x = Number(process.argv[3]), y = Number(process.argv[4]);
            await tapCss(x, y);
            console.log(`已点击 CSS(${x}, ${y})`);
        } else if (cmd === "tapr") {
            const px = Number(process.argv[3]), py = Number(process.argv[4]);
            const c = physToCss(px, py);
            await tapCss(c.x, c.y);
            console.log(`物理(${px}, ${py}) → CSS(${c.x.toFixed(1)}, ${c.y.toFixed(1)}) 已点击`);
        } else if (cmd === "seq") {
            const steps = String(process.argv[3] || "").split(";").filter(Boolean);
            for (const s of steps) {
                const [x, y] = s.split(",").map(Number);
                if (!Number.isFinite(x) || !Number.isFinite(y)) continue;
                await tapCss(x, y);
                console.log(`点击 CSS(${x}, ${y})`);
                await sleep(400);
            }
        } else if (cmd === "drag") {
            const [x1, y1, x2, y2] = process.argv.slice(3, 7).map(Number);
            if ([x1, y1, x2, y2].some((v) => !Number.isFinite(v))) {
                console.log("用法: node 三国.js drag <x1> <y1> <x2> <y2>");
            } else {
                await dragCss(x1, y1, x2, y2);
                console.log(`拖拽 CSS(${x1},${y1}) -> (${x2},${y2})`);
            }
        } else if (cmd === "text") {
            const s = process.argv[3] || "";
            await call("Input.insertText", { text: s });
            console.log("已输入: " + s);
        } else if (cmd === "eval") {
            const v = await evaluate(process.argv[3]);
            console.log(typeof v === "string" ? v : JSON.stringify(v ?? null, null, 2));
        } else if (cmd === "shot") {
            shot(process.argv[3]);
        } else {
            console.log("未知命令: " + cmd + "，用 node 三国.js help 看用法");
        }
    } catch (e) {
        console.log("错误:", e.message);
        process.exitCode = 1;
    }
    process.exit(process.exitCode || 0);
})();
