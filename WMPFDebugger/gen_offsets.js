// gen_offsets.js —— 给没有偏移缓存的微信版本自动扫描 hook 偏移，生成 addresses.<版本>.json
// 背景：WMPFDebugger 的 injectOne() 只认 frida/config/win32/addresses.<version>.json，
//      CLI 的 --auto-detect 参数并没有接进注入流程（实测是死参数）。
//      所以缺版本缓存时只能自己跑 frida/autodetect/win32.js 生成。
// 用法：node gen_offsets.js 26073
const fs = require("fs");
const path = require("path");
const frida = require("frida");

const version = parseInt(process.argv[2] || "26073", 10);
const root = __dirname;
const outPath = path.join(root, "frida", "config", "win32", `addresses.${version}.json`);

(async () => {
  const dev = await frida.getLocalDevice();
  const all = await dev.enumerateProcesses();
  const cands = all.filter((p) => /WeChatAppEx|Weixin/i.test(p.name || ""));
  console.log("候选进程:", cands.map((p) => `${p.pid}:${p.name}`).join(", ") || "无");
  const detectorSrc = fs.readFileSync(path.join(root, "frida", "autodetect", "win32.js")).toString();

  for (const p of cands) {
    console.log(`\n=== 尝试 pid=${p.pid} ${p.name} ===`);
    let session = null;
    try {
      session = await dev.attach(p.pid);
      const script = await session.createScript(detectorSrc);
      const got = new Promise((resolve) => {
        const timer = setTimeout(() => resolve(null), 75000);
        script.message.connect((m) => {
          const pl = m.payload || {};
          if (pl.type === "wmpf-offsets" && pl.config) {
            clearTimeout(timer);
            resolve(pl.config);
          } else if (m.type === "error") {
            console.log("  脚本错误:", m.description);
            clearTimeout(timer);
            resolve(null);
          } else if (pl.type === "wmpf-offsets-error") {
            console.log("  探测失败:", pl.error);
            clearTimeout(timer);
            resolve(null);
          } else {
            console.log("  消息:", JSON.stringify(pl).slice(0, 160));
          }
        });
      });
      await script.load();
      console.log("  脚本已加载，等待扫描结果（最多 75s）…");
      const cfg = await got;
      try { await script.unload(); } catch (e) {}
      if (cfg) {
        const full = { Version: version, ...cfg };
        fs.mkdirSync(path.dirname(outPath), { recursive: true });
        fs.writeFileSync(outPath, JSON.stringify(full, null, 4), "utf8");
        console.log("✓ 已写入", outPath);
        console.log(JSON.stringify(full, null, 2));
        process.exit(0);
      }
    } catch (e) {
      console.log("  attach/加载失败:", String(e).slice(0, 200));
    } finally {
      if (session) { try { await session.detach(); } catch (e) {} }
    }
  }
  console.log("\n✗ 所有候选进程都没拿到偏移");
  process.exit(1);
})();
