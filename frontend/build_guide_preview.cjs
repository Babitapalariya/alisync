// Offline review copy: no app boot scripts, credentials or API calls.
const fs=require('node:fs'),path=require('node:path');
const index=fs.readFileSync(path.join(__dirname,'index.html'),'utf8');
const page=index.match(/<div class="page" id="pg-how-to-use">[\s\S]*?(?=<div class="page" id="pg-orders">)/)[0];
const styles=[...index.matchAll(/<style[^>]*>[\s\S]*?<\/style>/g)].map(x=>x[0]).join('\n');
const behavior=fs.readFileSync(path.join(__dirname,'how-to-use.js'),'utf8');
const folder=path.join(__dirname,'..','docs','review');fs.mkdirSync(folder,{recursive:true});
fs.writeFileSync(path.join(folder,'how-to-use-preview.html'),`<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AliSync How to Use — review preview</title>${styles}<style>body{display:block;overflow:auto;height:auto;padding:20px}#pg-how-to-use{display:block;max-width:1200px;margin:auto}</style></head><body>${page}<script>${behavior}</script></body></html>`);
console.log('Offline review preview: docs/review/how-to-use-preview.html');
