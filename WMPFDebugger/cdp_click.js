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
    let msg;
    try { msg = JSON.parse(d.toString()); } catch { return; }
    const p = pending.get(msg.id);
    if (p) { pending.delete(msg.id); msg.error ? p.reject(new Error(JSON.stringify(msg.error))) : p.resolve(msg.result); }
});

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

ws.on("open", async () => {
    try {
        // 1) 拿 canvas 在视口中的位置
        const r1 = await call("Runtime.evaluate", {
            expression: `JSON.stringify(document.querySelector('canvas').getBoundingClientRect())`,
            returnByValue: true,
        });
        const rect = JSON.parse(r1.result.value);
        console.log("canvas rect:", rect);

        // 2) 底栏「英雄」在 canvas 内的相对位置（沿用旧图测得比例）
        const relX = 192 / 750;
        const relY = 1228 / 1321;
        const x = rect.left + relX * rect.width;
        const y = rect.top + relY * rect.height;
        console.log(`目标 CSS 坐标: (${x.toFixed(1)}, ${y.toFixed(1)})  ← rel(${relX.toFixed(3)}, ${relY.toFixed(3)})`);

        // 3) 先移动，再按下抬起
        await call("Input.dispatchMouseEvent", { type: "mouseMoved", x, y, button: "none", clickCount: 0 });
        await sleep(80);
        await call("Input.dispatchMouseEvent", { type: "mousePressed", x, y, button: "left", buttons: 1, clickCount: 1 });
        await sleep(70);
        await call("Input.dispatchMouseEvent", { type: "mouseReleased", x, y, button: "left", buttons: 0, clickCount: 1 });
        console.log("点击已派发");
        await sleep(400);

        // 4) 点后再读一次页面状态做对比
        const r2 = await call("Runtime.evaluate", {
            expression: `JSON.stringify({title: document.title, nodes: document.body.children.length})`,
            returnByValue: true,
        });
        console.log("点击后页面:", r2.result.value);
    } catch (e) {
        console.log("ERR:", e.message);
    }
    process.exit(0);
});

ws.on("error", (e) => { console.log("[ws err]", e.message); process.exit(1); });
setTimeout(() => { console.log("总超时"); process.exit(1); }, 20000);
