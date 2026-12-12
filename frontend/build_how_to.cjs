// Content is authored in how-to-use.json. Embed assets for single-file deployments.
const fs = require('node:fs');
const path = require('node:path');
const root = __dirname;
const data = JSON.parse(fs.readFileSync(path.join(root, 'how-to-use.json'), 'utf8'));
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
// Link explicit website URLs while keeping all authored text HTML-escaped.
function linkedText(value) {
  return String(value ?? '').split(/(https:\/\/[^\s<>"']+)/g).map(part => {
    if (!part.startsWith('https://')) return esc(part);
    const url = part.replace(/[.,;:!?)}\]]+$/, '');
    return `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(url)}</a>${esc(part.slice(url.length))}`;
  }).join('');
}
const ids = new Set();
function identifier(id) { if (!/^[a-z0-9-]+$/.test(id) || ids.has(id)) throw Error(`Invalid/duplicate ID: ${id}`); ids.add(id); return id; }
for (const url of Object.values(data.links)) if (!url.startsWith('https://')) throw Error('Official links must use HTTPS');
const copy = value => `<button type="button" class="btn btn-sm" data-copy="${esc(value)}" onclick="copyGuideValue(this)">Copy</button>`;
const link = key => { if (!data.links[key]) throw Error(`Unknown source ${key}`); return `<a href="${esc(data.links[key])}" target="_blank" rel="noopener noreferrer">Official page ↗</a> ${copy(data.links[key])}`; };
function screenshot(step) {
  if (step.additionalScreenshots?.length) return [step.screenshot, ...step.additionalScreenshots].map(shot => screenshot({...step, screenshot:shot, additionalScreenshots:[]})).join('');
  if (step.preparation) return '<div class="guide-preparation"><h5>Before you start</h5><ul>' + step.preparation.map(item => '<li>' + esc(item) + '</li>').join('') + '</ul></div>';
  const shot = step.screenshot;
  if (!shot?.src) return '';
  let image = '';
  if (shot.src) {
    const filename = path.resolve(root, shot.src);
    const allowed = path.resolve(root, 'guide-images') + path.sep;
    if (!filename.startsWith(allowed)) throw Error('Screenshot must be inside frontend/guide-images');
    const mime = {'.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp'}[path.extname(filename).toLowerCase()];
    if (!mime) throw Error('Use PNG, JPEG or WebP screenshots');
    image = `<button type="button" onclick="enlargeGuideImage(this)" aria-label="Enlarge screenshot: ${esc(step.title)}"><img loading="lazy" src="data:${mime};base64,${fs.readFileSync(filename).toString('base64')}" alt="${esc(shot.alt)}"></button>`;
  }
  return `<figure class="guide-shot">${image}<figcaption>${esc(shot.caption)}</figcaption></figure>`;
}
function stepHTML(step, index) {
  identifier(step.id);
  if (step.panels) return `<article class="guide-step" id="guide-step-${step.id}"><h4>${index + 1}. ${esc(step.title)}</h4>${step.panels.map(panel=>`<div class="guide-step-split"><div class="guide-step-copy"><h5>${esc(panel.title)}</h5><p>${linkedText(panel.text)}</p>${panel.permissions ? `<div class="guide-permissions"><h5>Permissions to enable</h5><ul>${panel.permissions.map(([names,purpose])=>`<li><code>${esc(names)}</code><br>${esc(purpose)}</li>`).join('')}</ul></div>` : ''}${panel.tip ? `<p class="guide-note">${linkedText(panel.tip)}</p>` : ''}</div><div>${screenshot({title:panel.title,screenshot:panel.screenshot})}</div></div>`).join('')}</article>`;
  if (step.checklistOnly) return `<article class="guide-step" id="guide-step-${step.id}">${screenshot(step)}</article>`;
  if (step.compact || step.visual) {
    const media = screenshot(step);
    return `<article class="guide-step${media ? ' guide-step-split' : ''}" id="guide-step-${step.id}"><div class="guide-step-copy"><h4>${step.visual ? `${index + 1}. ` : ''}${esc(step.title)}</h4>${step.instructions ? `<ol>${step.instructions.map(item=>`<li>${linkedText(item)}</li>`).join('')}</ol>` : `<p>${linkedText(step.action)}</p>`}${step.permissions ? `<div class="guide-permissions"><h5>Permissions to enable</h5><ul>${step.permissions.map(([names, purpose])=>`<li><code>${esc(names)}</code><br>${esc(purpose)}</li>`).join('')}</ul></div>` : ''}${step.tip ? `<p class="guide-note">${linkedText(step.tip)}</p>` : ''}${step.next ? `<p>${linkedText(step.next)}</p>` : ''}</div>${media ? `<div>${media}</div>` : ''}</article>`;
  }
  return `<article class="guide-step" id="guide-step-${step.id}"><h4>${index + 1}. ${esc(step.title)} <span class="guide-tag">${step.optional ? 'Optional' : 'Required for this flow'}</span></h4><dl><dt>Where</dt><dd>${linkedText(step.page)} ${step.source ? link(step.source) : ''}</dd><dt>What to do</dt><dd>${linkedText(step.action)}</dd><dt>Enter / copy</dt><dd>${linkedText(step.fields)}</dd><dt>Success looks like</dt><dd>${linkedText(step.result)}</dd><dt>Next</dt><dd>${linkedText(step.next)}</dd></dl>${step.note ? `<p class="guide-note">${linkedText(step.note)}</p>` : ''}${screenshot(step)}</article>`;
}
const card = (id, title, body, open = false) => `<details class="tutorial-card guide-searchable" id="tutorial-${id}"${open ? ' open' : ''}><summary>${esc(title)}</summary><div class="tutorial-body">${body}</div></details>`;
const table = (heads, rows) => `<div class="guide-table-wrap"><table><thead><tr>${heads.map(h => `<th scope="col">${esc(h)}</th>`).join('')}</tr></thead><tbody>${rows.map(row => `<tr>${row.map(c => `<td>${esc(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
const sections = data.sections.map((section, i) => { identifier(section.id); return card(section.id, `${String(i + 1).padStart(2,'0')}. ${section.title}`, `<p>${esc(section.intro)}</p>${section.steps.map(stepHTML).join('')}`, i === 0); }).join('\n');
const extras = [
 ['checklist','Setup checklist',`<p>Tick these as you complete setup. Progress lasts while this page is open.</p><div class="guide-checklist">${data.checklist.map(item => `<label><input type="checkbox" onchange="updateGuideChecklist()"><span>${esc(item)}</span></label>`).join('')}</div><p id="guide-progress" role="status">0 of ${data.checklist.length} complete. This is your manual checklist, not a connection test.</p>`],
 ['glossary','Credential glossary',table(['Term','Meaning','Where to use it','Security / expiry'],data.glossary)],
 ['scopes','Shopify permissions',`<p>Use permissions required by the enabled features. Write permissions include their corresponding read permissions. Protected customer data approval is a separate requirement.</p>${table(['Scope','Why it is used'],data.scopes)}${link('shopify_scopes')} ${link('shopify_data')}`],
 ['faq','Troubleshooting & FAQ',data.faq.map(([q,a]) => `<details><summary>${esc(q)}</summary><p>${esc(a)}</p></details>`).join('')],
 ['reference','Examples & official links',`<p>Examples contain no real credentials. Never paste secrets into screenshots or support messages.</p>${Object.entries(data.examples).map(([k,v]) => `<div class="guide-copy-row"><div><strong>${esc(k)}</strong><br><code>${esc(v)}</code></div>${copy(v)}</div>`).join('')}<h4>Official references</h4>${Object.entries(data.links).map(([k,v]) => `<div class="guide-copy-row"><a href="${esc(v)}" target="_blank" rel="noopener noreferrer">${esc(v)}</a>${copy(v)}</div>`).join('')}`]
];
const nav = [...data.sections.map(s => [s.id,s.title]), ...extras.map(s => [s[0],s[1]])].map(([id,title]) => `<a href="#tutorial-${id}" onclick="jumpToTutorial('${id}');return false">${esc(title)}</a>`).join('');
const demoUrl = new URL(data.demoVideo.url);
if (demoUrl.protocol !== 'https:' || demoUrl.hostname !== 'www.youtube.com' || demoUrl.pathname !== '/watch') throw Error('Invalid demo video URL');
const html = `<div class="page" id="pg-how-to-use">
<div class="pg-header"><div><h2>How to Use</h2><p>Setup, everyday tasks and answers in one place.</p></div><button type="button" class="btn btn-sm" id="tutorial-return-setup" hidden onclick="this.hidden=true;enterAdminWithoutConnections()">Back to account setup</button></div>
<div class="guide-banner">${data.banner ? screenshot({title:'What AliSync does',screenshot:data.banner}) : ''}</div>
<div class="guide-hero"><h3>Connect. Import. Manage.</h3><p>Connect your accounts, import AliExpress products and manage Shopify prices and inventory. Start below.</p><button class="btn" type="button" onclick="jumpToTutorial('start')">Start setup</button></div>
<section class="guide-video" aria-labelledby="guide-video-title"><div><h3 id="guide-video-title">${esc(data.demoVideo.title)}</h3><p>${esc(data.demoVideo.description)}</p></div><a class="btn btn-primary" href="${esc(data.demoVideo.url)}" target="_blank" rel="noopener noreferrer">Watch on YouTube ?</a></section>
<div class="guide-layout"><nav class="guide-nav" aria-label="Guide sections">${nav}</nav><div class="guide-main"><div class="guide-toolbar"><input type="search" id="guide-search" aria-label="Search the guide" placeholder="Search setup, pricing, orders or an error…" oninput="filterHowTo(this.value)"><button type="button" class="btn btn-sm" onclick="toggleHowTo(true)">Expand all</button><button type="button" class="btn btn-sm" onclick="toggleHowTo(false)">Collapse all</button></div><p id="guide-results" role="status">Browse the guide or search for a feature or error.</p><p id="guide-copy-status" role="status"></p>${sections}${extras.map(s => card(...s)).join('')}</div></div>
<dialog id="guide-image-dialog" aria-label="Guide screenshot"><button type="button" class="btn" onclick="this.closest('dialog').close()">Close screenshot</button><img alt=""></dialog></div>`;
const indexPath = path.join(root, 'index.html');
let index = fs.readFileSync(indexPath, 'utf8');
const pagePattern = /<div class="page" id="pg-how-to-use">[\s\S]*?(?=<div class="page" id="pg-orders">)/;
if (!pagePattern.test(index)) throw Error('Guide page anchor missing');
index = index.replace(pagePattern, () => html + '\n      ');
function embed(kind, content, before) {
 const start = `<!-- BEGIN GENERATED HOW TO USE ${kind} -->`, end = `<!-- END GENERATED HOW TO USE ${kind} -->`;
 const block = `${start}\n${content}\n${end}\n`;
 const pattern = new RegExp(`${start}[\\s\\S]*?${end}\\s*`);
 index = pattern.test(index) ? index.replace(pattern, () => block) : index.replace(before, () => block + before);
}
embed('CSS', `<style>\n${fs.readFileSync(path.join(root,'how-to-use.css'),'utf8')}\n</style>`, '</head>');
embed('JS', `<script>\n${fs.readFileSync(path.join(root,'how-to-use.js'),'utf8')}\n</script>`, '</body>');
index = index.replace(/function jumpToTutorial\(id\)\{\r?\n/, "function jumpToTutorial(id){\n    if(typeof filterHowTo==='function') filterHowTo('');\n");
// Keep repeated builds idempotent.
index = index.replace(/(    if\(typeof filterHowTo==='function'\) filterHowTo\(''\);\n){2,}/g, "    if(typeof filterHowTo==='function') filterHowTo('');\n");
fs.writeFileSync(indexPath,index);
const docs = path.resolve(root,'../docs'); fs.mkdirSync(docs,{recursive:true});
fs.writeFileSync(path.join(docs,'HOW_TO_USE_EDITING.md'), `# How to Use content and screenshot inventory\n\nEdit frontend/how-to-use.json for all text, official URLs and screenshot metadata. Styles: frontend/how-to-use.css. Behavior: frontend/how-to-use.js. Run node frontend/build_how_to.cjs after changes. Deploy the generated frontend/index.html through the existing deployment process; no new runtime API or static route is required.\n\n## Screenshots\n\nScreenshot slots without a source are omitted from the public guide; the step instructions remain visible. Supplied screenshots are embedded as-is; no screenshots are fabricated. Put sanitized PNG/JPEG/WebP files in frontend/guide-images, then set the specified step's screenshot.src to guide-images/filename.png. Edit screenshot.alt and screenshot.caption. The build embeds images into index.html; click an image to enlarge it. Keep files small. Never include secrets, access tokens or customer information.\n\n| Section | Step / page anchor | JSON location | Screenshot |\n|---|---|---|---|\n${data.sections.flatMap((s,si) => s.steps.flatMap((t,ti) => t.screenshot ? [`| ${s.title} | guide-step-${t.id} | sections[${si}].steps[${ti}].screenshot.src | ${t.title} |`] : [])).join('\n')}\n\n## Structure\n\n${data.sections.map(s => `- ${s.title} (${s.steps.length} steps)`).join('\n')}\n- Setup checklist\n- Credential glossary\n- Shopify permissions\n- Troubleshooting & FAQ\n- Examples & official links\n\n## Official URLs\n\n${Object.entries(data.links).map(([k,v]) => `- ${k}: ${v}`).join('\n')}\n\n## Verification limits\n\nReviewed ${data.reviewed} against the current frontend/backend and official Shopify documentation. AliExpress developer portal account-specific menus, app categories, approval forms and API-package availability must be verified in the operator's approved account. The guide marks these explicitly instead of inventing labels. The deployed callback URL must be confirmed against the operator's proxy and registered application; localhost and live callbacks differ. No live credentials, app installation, token issuance, purchase or payment was performed for this documentation change.\n\nShopify manual Client ID/Secret setup is for an app and store in the same organization; other merchants use the installed-app authorization flow. Protected customer data and older-order access require applicable approvals. AliExpress web offers are not guaranteed through the API; current Orders instructions use the product link and separate address copying.\n`);
fs.appendFileSync(path.join(docs,'HOW_TO_USE_EDITING.md'), '\n## Sequential screenshot panels\n\n' + data.sections.flatMap((s,si)=>s.steps.flatMap((t,ti)=>(t.panels||[]).map((panel,i)=>'- '+panel.title+': sections['+si+'].steps['+ti+'].panels['+i+'].screenshot.src — '+panel.screenshot.src))).join('\n')+'\n');
console.log(`Built guide: ${data.sections.length} sections`);

fs.appendFileSync(path.join(docs,'HOW_TO_USE_EDITING.md'), '\n## Additional screenshots\n\n' + data.sections.flatMap((s,si)=>s.steps.flatMap((t,ti)=>(t.additionalScreenshots||[]).map((shot,i)=>'- guide-step-'+t.id+': sections['+si+'].steps['+ti+'].additionalScreenshots['+i+'].src ? '+shot.src))).join('\n')+'\n');

fs.appendFileSync(path.join(docs,'HOW_TO_USE_EDITING.md'), '\n## Optional screenshots not yet supplied\n\nThese are optional: empty screenshot boxes are hidden in the public guide.\n\n| Section | Step | Where to capture |\n|---|---|---|\n' + data.sections.flatMap(s=>s.steps.filter(t=>t.screenshot && !t.screenshot.src).map(t=>'| '+s.title+' | '+t.title+' | '+t.page+' |')).join('\n')+'\n');
