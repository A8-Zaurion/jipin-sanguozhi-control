const WebSocket = require("ws");

const url = "ws://127.0.0.1:62000";
const ws = new WebSocket(url);
let got = 0;

ws.on("open", () => {
    console.log("[open] connected to", url);
    ws.send(JSON.stringify({ id: 1, method: "Runtime.evaluate", params: { expression: "1+1", returnByValue: true } }));
});

ws.on("message", (d) => {
    const s = d.toString();
    got++;
    console.log(`[msg#${got}]`, s.length > 900 ? s.slice(0, 900) + "..." : s);
});

ws.on("error", (e) => console.log("[err]", e.message));
ws.on("close", () => console.log("[close]"));

setTimeout(() => {
    console.log(got === 0 ? "[结果] 6 秒内没有任何响应" : `[结果] 收到 ${got} 条响应`);
    try { ws.close(); } catch {}
    process.exit(0);
}, 6000);
