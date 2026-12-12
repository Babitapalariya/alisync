const http = require("http");
const fs = require("fs");
const path = require("path");

const port = 3002;
const read = file => fs.readFileSync(path.join(__dirname, file), "utf8");
const guidePattern = /<div class="page" id="pg-how-to-use">[\s\S]*?(?=<div class="page" id="pg-orders">)/;

function renderPage(guideOnly) {
  const index = read("index.html");
  const guide = read("how-to-use.html");
  if (!guideOnly) {
    if (!guidePattern.test(index)) throw Error("Guide page anchor missing");
    return index.replace(guidePattern, () => guide + "\n");
  }
  // Reuse the app's styles and guide controls for the standalone guide.
  const head = index.match(/<head>([\s\S]*?)<\/head>/)[1]
    .replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, "");
  const jump = index.match(/function jumpToTutorial\(id\)\{[\s\S]*?\n  \}/)[0];
  return `<!doctype html><html lang="en"><head><base href="/">${head}
<style>body{display:block;overflow:auto;height:auto;padding:24px}#pg-how-to-use{display:block;max-width:1400px;margin:auto}</style>
</head><body>${guide}<script>${read("how-to-use.js")}\n${jump}</script></body></html>`;
}

http.createServer((req, res) => {
  try {
    const pathname = decodeURIComponent(new URL(req.url, "http://localhost").pathname);
    const policyPaths = ["/privacy-policy", "/privacy-policy/", "/privacy-policy.html"];
    const guidePaths = ["/how-to-use", "/how-to-use/", "/how-to-use.html"];
    const assets = {
      "/orders.css": ["orders.css", "text/css; charset=utf-8"],
      "/orders.js": ["orders.js", "application/javascript; charset=utf-8"],
      "/how-to-use.css": ["how-to-use.css", "text/css; charset=utf-8"],
      "/how-to-use.js": ["how-to-use.js", "application/javascript; charset=utf-8"],
    };
    let asset = Object.prototype.hasOwnProperty.call(assets, pathname) ? assets[pathname] : null;
    if (pathname.startsWith("/guide-images/")) {
      const file = path.resolve(__dirname, "." + pathname);
      const allowed = path.resolve(__dirname, "guide-images") + path.sep;
      const mime = {".png":"image/png", ".jpg":"image/jpeg", ".jpeg":"image/jpeg", ".webp":"image/webp"}[path.extname(file).toLowerCase()];
      if (!file.startsWith(allowed) || !mime || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
        res.writeHead(404); res.end("Image not found"); return;
      }
      asset = [path.relative(__dirname, file), mime];
    }
    const body = asset ? fs.readFileSync(path.join(__dirname, asset[0]))
      : policyPaths.includes(pathname) ? read("privacy-policy.html")
      : renderPage(guidePaths.includes(pathname));
    res.writeHead(200, {"Content-Type": asset ? asset[1] : "text/html; charset=utf-8", "Cache-Control": "no-store"});
    res.end(body);
  } catch (error) {
    console.error(error.message);
    res.writeHead(500); res.end("AliSync frontend could not be loaded");
  }
}).listen(port, () => console.log(`AliSync frontend: http://localhost:${port}\nHow to Use: http://localhost:${port}/how-to-use.html`));
