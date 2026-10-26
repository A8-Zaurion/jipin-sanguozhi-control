const WebSocket = require("ws");
const ws = new WebSocket("ws://127.0.0.1:62000");
let id = 0;
const pending = new Map();

const call = (method, params) =>
    new Promise((resolve, reject) => {
        const myId = ++id;
        pending.set(myId, { resolve, reject });
        ws.send(JSON.stringify({ id: myId, method, params: params || {} }));
        setTimeout(() => { if (pending.has(myId)) { pending.delete(myId); reject(new Error("timeout")); } }, 8000);
    });

ws.on("message", (d) => {
    let msg;
    try { msg = JSON.parse(d.toString()); } catch { return; }
    const p = pending.get(msg.id);
    if (p) { pending.delete(msg.id); msg.error ? p.reject(new Error(JSON.stringify(msg.error))) : p.resolve(msg.result); }
});

ws.on("open", async () => {
    try {
        const r = await call("Runtime.evaluate", {
            expression: `JSON.stringify({
                iw: window.innerWidth, ih: window.innerHeight,
                dpr: window.devicePixelRatio,
                docW: document.documentElement.clientWidth,
                docH: document.documentElement.clientHeight,
                title: document.title,
                canvases: Array.from(document.querySelectorAll('canvas')).map(c => ({w:c.width,h:c.height,sw:c.style.width,sh:c.style.height,id:c.id,cls:c.className})),
                bodyChildren: document.body ? document.body.children.length : -1
            })`,
            returnByValue: true,
        });
        console.log("页面信息:\n", r.result && r.result.value);
    } catch (e) {
        console.log("ERR:", e.message);
    }
    process.exit(0);
});

ws.on("error", (e) => { console.log("[ws err]", e.message); process.exit(1); });
setTimeout(() => { console.log("超时"); process.exit(1); }, 15000);
