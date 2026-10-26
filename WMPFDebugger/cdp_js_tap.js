/**
 * 直接用 JS 派发合成触摸事件（绕过 CDP Input 过滤）
 * 用法: node cdp_js_tap.js <x> <y>
 *       node cdp_js_tap.js diag   ← 只做事件到达诊断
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
const ev = async (expr) => {
    const r = await call("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
    return r && r.result ? r.result.value : r;
};

const TAP_FN = `
window.__tap = function(cssX, cssY){
  var c = document.querySelector('canvas') || document.body;
  var mk = function(type, withTouch){
    var t = new Touch({identifier: 1, target: c, clientX: cssX, clientY: cssY, pageX: cssX, pageY: cssY, screenX: cssX, screenY: cssY, radiusX: 2, radiusY: 2, force: 1});
    var touches = withTouch ? [t] : [];
    return new TouchEvent(type, {touches: touches, targetTouches: touches, changedTouches: [t], bubbles: true, cancelable: true, view: window});
  };
  var steps = [
    mk('touchstart', true),
    mk('touchend', false)
  ];
  c.dispatchEvent(steps[0]);
  setTimeout(function(){ c.dispatchEvent(steps[1]); }, 70);
  // 同时补一套 mouse 事件，双保险
  var mopt = {clientX: cssX, clientY: cssY, bubbles: true, cancelable: true, view: window, button: 0};
  c.dispatchEvent(new MouseEvent('mousemove', mopt));
  c.dispatchEvent(new MouseEvent('mousedown', mopt));
  setTimeout(function(){ c.dispatchEvent(new MouseEvent('mouseup', mopt)); c.dispatchEvent(new MouseEvent('click', mopt)); }, 70);
  return 'tapped ' + cssX + ',' + cssY;
};
window.__cx = function(){ return document.querySelector('canvas').getBoundingClientRect(); };
'ok';
`;

ws.on("open", async () => {
    try {
        const mode = process.argv[2];
        if (mode === "diag") {
            // 注册监听器，统计各类事件
            await ev(`
              window.__cnt = {touch:0, mouse:0, pointer:0};
              ['touchstart','touchend'].forEach(function(t){ document.addEventListener(t, function(){window.__cnt.touch++}, true); });
              ['mousedown','mouseup','click'].forEach(function(t){ document.addEventListener(t, function(){window.__cnt.mouse++}, true); });
              document.addEventListener('pointerdown', function(){window.__cnt.pointer++}, true);
              'listeners ready';
            `);
            console.log("监听器已注册");

            // CDP 层面发一次触摸（测试 CDP Input 是否被过滤）
            await call("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x: 194, y: 637, id: 1, radiusX: 2, radiusY: 2, force: 1 }] }).catch(e => console.log("CDP touchStart 失败:", e.message));
            await sleep(100);
            await call("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] }).catch(e => console.log("CDP touchEnd 失败:", e.message));
            await sleep(300);
            console.log("CDP touch 后计数:", await ev("JSON.stringify(window.__cnt)"));

            // JS 合成事件
            await ev(TAP_FN);
            await ev("window.__tap(194, 637)");
            await sleep(400);
            console.log("JS 合成事件后计数:", await ev("JSON.stringify(window.__cnt)"));
        } else {
            const x = Number(mode), y = Number(process.argv[3]);
            await ev(TAP_FN);
            console.log(await ev(`window.__tap(${x}, ${y})`));
        }
    } catch (e) {
        console.log("ERR:", e.message);
    }
    process.exit(0);
});

ws.on("error", (e) => { console.log("[ws err]", e.message); process.exit(1); });
setTimeout(() => { console.log("超时"); process.exit(1); }, 25000);
