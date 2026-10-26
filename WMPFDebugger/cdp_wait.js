const WebSocket = require("ws");
const ws = new WebSocket("ws://127.0.0.1:62000");
let id = 0, got = 0;

const send = (method, params) =>
    ws.send(JSON.stringify({ id: ++id, method, params: params || {} }));

ws.on("open", () => {
    console.log("[open] 已连上 62000，等待小程序连接…");
    send("Runtime.enable");
    send("Page.enable");
    let n = 0;
    const t = setInterval(() => {
        n++;
        send("Runtime.evaluate", { expression: `"probe_" + ${n}`, returnByValue: true });
        if (n >= 55) clearInterval(t);
    }, 1000);
});

ws.on("message", (d) => {
    got++;
    const s = d.toString();
    console.log(`[msg#${got}] ${new Date().toLocaleTimeString()} ${s.length > 700 ? s.slice(0, 700) + "..." : s}`);
});

ws.on("error", (e) => console.log("[err]", e.message));

setTimeout(() => {
    console.log(got ? `[结束] 共收到 ${got} 条响应` : "[结束] 60 秒内零响应");
    try { ws.close(); } catch {}
    process.exit(0);
}, 60000);
