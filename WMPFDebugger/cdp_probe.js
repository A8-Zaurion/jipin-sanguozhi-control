const WebSocket = require("ws");
const ws = new WebSocket("ws://127.0.0.1:62000");
let id = 0, got = 0;
const t0 = Date.now();

const send = (method, params) =>
    ws.send(JSON.stringify({ id: ++id, method, params: params || {} }));

ws.on("open", () => {
    console.log("[open] 探针已就绪，高频探测开始");
    send("Runtime.enable");
    let n = 0;
    const timer = setInterval(() => {
        n++;
        send("Runtime.evaluate", { expression: `1+1`, returnByValue: true });
        if (n >= 600) clearInterval(timer);
    }, 150);
});

ws.on("message", (d) => {
    got++;
    const s = d.toString();
    console.log(`[msg#${got}] +${Date.now() - t0}ms ${s.length > 600 ? s.slice(0, 600) + "..." : s}`);
});

ws.on("error", (e) => console.log("[err]", e.message));

setTimeout(() => {
    console.log(got ? `[结束] 收到 ${got} 条响应` : "[结束] 90 秒内零响应");
    try { ws.close(); } catch {}
    process.exit(0);
}, 90000);
