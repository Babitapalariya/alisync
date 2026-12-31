"""Render the embedded guide in Chrome without invoking account APIs."""
import json, os, re, subprocess, tempfile
from pathlib import Path
root = Path(__file__).resolve().parent
chrome = Path(os.environ.get('PROGRAMFILES', r'C:\Program Files')) / 'Google/Chrome/Application/chrome.exe'
source = (root / 'index.html').read_text(encoding='utf-8')
page = re.search(r'<div class="page" id="pg-how-to-use">[\s\S]*?(?=<div class="page" id="pg-orders">)', source).group()
styles = '\n'.join(re.findall(r'<style[^>]*>[\s\S]*?</style>', source))
behavior = (root / 'how-to-use.js').read_text(encoding='utf-8')
template = (root / 'how-to-use.html').read_text(encoding='utf-8')
assert len(re.findall(r'class="guide-step(?: |")', page)) == len(re.findall(r'class="guide-step(?: |")', template))
assert re.findall(r'id="([^"]+)"', page) == re.findall(r'id="([^"]+)"', template)
assert len(re.findall(r'id="([^"]+)"', page)) == len(set(re.findall(r'id="([^"]+)"', page)))
assert len(re.findall(r'class="tutorial-card guide-searchable"', page)) == 21
for target in re.findall(r'href="#([^"]+)"', page):
    assert f'id="{target}"' in page, target
assert 'href="https://www.youtube.com/watch?v=zpEC0U9D6g0" target="_blank" rel="noopener noreferrer"' in page
for asset in re.findall(r'src="(guide-images/[^"]+)"', template):
    assert (root / asset).is_file(), asset
test = '''
const checks=[];
function check(name,ok){checks.push({name,ok});}
filterHowTo('IllegalAccessToken');
check('search finds FAQ',!document.getElementById('tutorial-faq').hidden);
check('search hides unrelated sections',document.getElementById('tutorial-start').hidden);
jumpToTutorial('shopify');
check('navigation clears search',document.getElementById('tutorial-shopify').open && !document.getElementById('tutorial-shopify').hidden && document.getElementById('guide-search').value==='');
toggleHowTo(true);
check('expand all',[...document.querySelectorAll('.guide-searchable')].every(x=>x.open));
check('no horizontal overflow',document.getElementById('pg-how-to-use').scrollWidth<=document.getElementById('pg-how-to-use').clientWidth);
document.querySelector('.guide-checklist input').checked=true;updateGuideChecklist();
check('checklist',document.getElementById('guide-progress').textContent.startsWith('1 of'));
toggleHowTo(false);
check('collapse all',[...document.querySelectorAll('.guide-searchable')].every(x=>!x.open));
filterHowTo('no-such-feature-xyz');
check('no results feedback',document.getElementById('guide-results').textContent.includes('No matching'));
for(const link of document.querySelectorAll('.guide-nav a')){
 const id=link.getAttribute('href').replace('#tutorial-','');jumpToTutorial(id);
 check('navigation '+id,document.getElementById('tutorial-'+id).open&&link.getAttribute('aria-current')==='location');
}
toggleHowTo(false);
for(const selector of ['.guide-step-split .guide-shot button']){
 const button=document.querySelector(selector);enlargeGuideImage(button);
 const dialog=document.getElementById('guide-image-dialog');
 check('image only popup '+selector,dialog.open && dialog.querySelector('img').src===button.querySelector('img').src && !dialog.querySelector('p,.guide-expanded-copy,.guide-step-copy') && !dialog.classList.contains('guide-full-step'));
 dialog.close();
}
document.getElementById('tutorial-start').open=true;
window.scrollTo(0,0);
document.getElementById('test-results').textContent=JSON.stringify(checks);
if(window.parent!==window)window.parent.document.getElementById('test-results').textContent=JSON.stringify(checks);
'''
out=Path(tempfile.mkdtemp(prefix='alisync-guide-'))
fixture=out/'guide.html'
fixture.write_text(f'''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{styles}<style>body{{display:block;overflow:auto;height:auto;padding:20px}}#pg-how-to-use{{display:block;max-width:1200px;margin:auto}}#test-results{{display:none}}</style></head><body>{page}<pre id="test-results"></pre><script>{behavior}\n{test}</script></body></html>''',encoding='utf-8')
for width,height in [(1440,1000),(1024,900),(390,844)]:
    content=fixture.read_text(encoding='utf-8')
    content=re.sub(r'<style id="test-width">.*?</style>', '', content)
    content=content.replace('</head>',f'<style id="test-width">body{{width:{width}px;box-sizing:border-box}}.page{{animation:none!important}}</style></head>')
    fixture.write_text(content,encoding='utf-8')
    embedded=out/'embedded.html'
    embedded.write_text('<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><style>body{margin:0}iframe{border:0;width:100%;height:100vh}#test-results{display:none}</style></head><body><pre id="test-results"></pre><iframe title="Local embedded guide layout test" src="guide.html"></iframe></body></html>',encoding='utf-8')
    for mode,target in [('standalone',fixture),('embedded',embedded)]:
        result=subprocess.run([str(chrome),'--headless','--disable-gpu','--no-first-run','--allow-file-access-from-files','--virtual-time-budget=2000',f'--user-data-dir={out / (str(width)+mode)}',f'--window-size={width},{height}','--force-device-scale-factor=1','--hide-scrollbars','--dump-dom',f'--screenshot={out / (str(width)+mode+".png")}',target.as_uri()],capture_output=True,text=True,encoding='utf-8',timeout=45)
        match=re.search(r'<pre id="test-results">(.*?)</pre>',result.stdout)
        if not match: raise AssertionError(result.stderr[-2000:])
        checks=json.loads(match.group(1))
        assert all(x['ok'] for x in checks),checks
        print(f'{mode} {width}x{height}: {len(checks)} browser checks passed')
print(f'Screenshots: {out}')
