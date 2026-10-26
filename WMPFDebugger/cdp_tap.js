/**
 * CDP 点击工具（CSS 坐标，相对页面视口）
 * 用法: node cdp_tap.js <x> <y> [holdMs]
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
    const hold = Number(process.argv[4] || 70);
    if (!Number.isFinite(x) || !Number.isFinite(y)) {
        console.log("用法: node cdp_tap.js <x> <y> [holdMs]");
        process.exit(1);
    }
    try {
        await call("Input.dispatchMouseEvent", { type: "mouseMoved", x, y, button: "none" });
        await sleep(60);
        await call("Input.dispatchMouseEvent", { type: "mousePressed", x, y, button: "left", buttons: 1, clickCount: 1 });
        await sleep(hold);
        await call("Input.dispatchMouseEvent", { type: "mouseReleased", x, y, button: "left", buttons: 0, clickCount: 1 });
        console.log(`已点击 CSS(${x}, ${y})`);
    } catch (e) {
        console.log("ERR:", e.message);
    }
    process.exit(0);
});

ws.on("error", (e) => { console.log("[ws err]", e.message); process.exit(1); });
setTimeout(() => { console.log("超时"); process.exit(1); }, 12000);
