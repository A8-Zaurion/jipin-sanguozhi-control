/**
 * CDP 触摸工具（CSS 坐标）—— 小程序是移动端环境，游戏引擎监听 touch 而非 mouse
 * 用法: node cdp_touch.js <x> <y> [holdMs]
 */
const WebSocket = require("ws");
const ws = new WebSocket("ws://127.0.0.1:62000");
let id = 0;
const pending = new Map();

const call = (method, params) =>
    new Promise((resolve, reject) => {
        const myId = ++id;
        pending.set(myId, { resolve, reject });
        ws.send(JSON.stringify({ id: myId, method, params: params || {} }));
        setTimeout(() => { if (pending.has(myId)) { pending.delete(myId); reject(new Error("timeout " + method)); } }, 8000);
    });

ws.on("message", (d) => {
    let m;
    try { m = JSON.parse(d.toString()); } catch { return; }
    const p = pending.get(m.id);
    if (p) { pending.delete(m.id); m.error ? p.reject(new Error(JSON.stringify(m.error))) : p.resolve(m.result); }
});

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

ws.on("open", async () => {
    const x = Number(process.argv[2]);
    const y = Number(process.argv[3]);
    const hold = Number(process.argv[4] || 80);
    if (!Number.isFinite(x) || !Number.isFinite(y)) { console.log("用法: node cdp_touch.js <x> <y> [holdMs]"); process.exit(1); }
    const pt = { x, y, id: 1, radiusX: 2, radiusY: 2, force: 1 };
    try {
        await call("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [pt] });
        await sleep(hold);
        await call("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
        console.log(`已触摸 CSS(${x}, ${y})`);
    } catch (e) {
        console.log("ERR:", e.message);
    }
    process.exit(0);
});

ws.on("error", (e) => { console.log("[ws err]", e.message); process.exit(1); });
setTimeout(() => { console.log("超时"); process.exit(1); }, 12000);
