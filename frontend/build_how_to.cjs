// Author the guide in how-to-use.html; bundle assets for single-file deployments.
const fs = require('node:fs');
const path = require('node:path');
const root = __dirname;
let html = fs.readFileSync(path.join(root, 'how-to-use.html'), 'utf8').trim();
if (!html.includes('<div class="page" id="pg-how-to-use">')) throw Error('Guide page anchor missing from how-to-use.html');
html = html.replace(/src="(guide-images\/[^"]+)"/g, (_, source) => {
  const filename = path.resolve(root, source);
  const allowed = path.resolve(root, 'guide-images') + path.sep;
  if (!filename.startsWith(allowed)) throw Error('Screenshot must be inside frontend/guide-images');
  const mime = {'.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp'}[path.extname(filename).toLowerCase()];
  if (!mime) throw Error('Use PNG, JPEG or WebP screenshots');
  return `src="data:${mime};base64,${fs.readFileSync(filename).toString('base64')}"`;
});
// The authoring comment belongs in the source file, outside the bundled page.
html = html.slice(html.indexOf('<div class="page" id="pg-how-to-use">'));
const indexPath = path.join(root, 'index.html');
let index = fs.readFileSync(indexPath, 'utf8');
const pagePattern = /<div class="page" id="pg-how-to-use">[\s\S]*?(?=<div class="page" id="pg-orders">)/;
if (!pagePattern.test(index)) throw Error('Guide page anchor missing from index.html');
index = index.replace(pagePattern, () => html + '\n      ');
function embed(kind, content, before) {
  const start = `<!-- BEGIN GENERATED HOW TO USE ${kind} -->`, end = `<!-- END GENERATED HOW TO USE ${kind} -->`;
  const block = `${start}\n${content}\n${end}\n`;
  const pattern = new RegExp(`${start}[\\s\\S]*?${end}\\s*`);
  index = pattern.test(index) ? index.replace(pattern, () => block) : index.replace(before, () => block + before);
}
embed('CSS', `<style>\n${fs.readFileSync(path.join(root,'how-to-use.css'),'utf8')}\n</style>`, '</head>');
embed('JS', `<script>\n${fs.readFileSync(path.join(root,'how-to-use.js'),'utf8')}\n</script>`, '</body>');
fs.writeFileSync(indexPath, index);
console.log('Built guide from how-to-use.html with embedded CSS, JavaScript and screenshots.');
