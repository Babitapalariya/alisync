"""Capture the actual UI renderers with fictional data, without contacting APIs.

These are labelled instructional examples, never evidence of live API success.
Run before build_how_to.cjs. Requires Chrome; no account or credentials needed.
"""
import json
import os
import re
import subprocess
import tempfile
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
source = (root / 'index.html').read_text(encoding='utf-8')
styles = '\n'.join(re.findall(r'<style[^>]*>[\s\S]*?</style>', source))
orders = (root / 'orders.js').read_text(encoding='utf-8')
chrome = Path(os.environ.get('PROGRAMFILES', r'C:\Program Files')) / 'Google/Chrome/Application/chrome.exe'
output = root / 'guide-images' / 'current'
output.mkdir(parents=True, exist_ok=True)
temporary = Path(tempfile.mkdtemp(prefix='alisync-guide-capture-'))

def element(name):
    match = re.search(r'<div\b[^>]*\bid="'+re.escape(name)+r'"[^>]*>', source)
    if not match:
        raise ValueError('Missing element: '+name)
    start = match.start()
    depth = 0
    for tag in re.finditer(r'<div\b[^>]*>|</div\s*>', source[start:]):
        depth += -1 if tag.group().startswith('</') else 1
        if depth == 0:
            return source[start:start+tag.end()]
    raise ValueError('Unclosed page: '+name)

def page(name):
    return element('pg-'+name)

def functions(start, end):
    return source[source.index(start):source.index(end, source.index(start))]

base_js = '''
const activeShopId=1;
const escapeHtml=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function showToast(){};
// Deliberately no fetch, session tokens, OAuth or API response mocks.
'''

def capture(name, markup, js, highlights=(), height=1000):
    if len(sys.argv)>1 and name not in sys.argv[1:]:
        return
    selectors = json.dumps(list(highlights))
    fixture = temporary / (name + '.html')
    fixture.write_text('''<!doctype html><html lang="en"><head><meta charset="utf-8">'''+styles+'''
<style>body{display:block;overflow:auto;height:auto;padding:24px;background:#f7f8fc}
.page{display:block!important;animation:none!important;padding:0!important}
.capture-brand{font:bold 24px Arial;color:#312b86;margin:0 0 10px}.capture-note{font:14px Arial;color:#53526a;margin-bottom:24px}
.capture-highlight{outline:3px solid #6758ed!important;outline-offset:4px}
.overlay.open{position:static;display:flex;background:transparent;padding:20px}.modal{max-height:none}
button,input,select{pointer-events:none} .capture-frame{max-width:1120px;margin:auto}
</style></head><body><div class="capture-frame"><div class="capture-brand">AliSync · How to Use</div>
<div class="capture-note">EXAMPLE — current app interface with fictional data; no live purchase or API result.</div>
'''+markup+'<pre id="capture-error" hidden></pre></div><script>'+base_js+orders+'\ntry{'+js+'''
for(const selector of '''+selectors+'''){document.querySelectorAll(selector).forEach(el=>el.classList.add('capture-highlight'));}
}catch(e){document.getElementById('capture-error').textContent=e.stack;}</script></body></html>''', encoding='utf-8')
    result = subprocess.run([str(chrome), '--headless', '--disable-gpu', '--no-first-run',
        f'--user-data-dir={temporary / (name + "-profile")}', '--force-device-scale-factor=1',
        '--hide-scrollbars', f'--window-size=1200,{height}', '--dump-dom',
        f'--screenshot={output / (name + ".png")}', fixture.as_uri()], capture_output=True,
        text=True, encoding='utf-8', timeout=45)
    error = re.search(r'<pre id="capture-error" hidden="">(.*?)</pre>', result.stdout, re.S)
    if result.returncode or not error or error.group(1):
        raise RuntimeError(error.group(1) if error else result.stderr[-1000:])
    if not (output / (name + '.png')).exists():
        raise RuntimeError('No screenshot produced')
    print('Captured', name)

line = dict(id=1, title='Example travel pouch', variant='Blue / Medium / United States', quantity=1,
    revenue='24.00', status='ready_to_buy', product_id='EXAMPLE-PRODUCT', sku_id='EXAMPLE-SKU-BLUE-M-US',
    supplier_product_url=None, supplier_order_id=None, quote_token='example-not-valid',
    tracking=[], fulfillment_state=None, quote=dict(title='Example travel pouch',
    variant='Blue / Medium / United States', sku_attr='Example SKU attributes', stock=12,
    unit_price='8.00', quantity=1, currency='USD', cost='11.00', profit='13.00', margin='54.17',
    ship_from='US', shipping=dict(code='EXAMPLE-SERVICE',cost='3.00',delivery='Example estimate'),
    methods=[dict(code='EXAMPLE-SERVICE',cost='3.00',delivery='Example estimate')]))
order = dict(id=1,name='#DEMO-1001',customer='Alex Example',placed_at='2026-12-31T10:00:00Z',
    currency='USD',total='24.00',payment='paid',fulfillment='unfulfilled',cancelled=False,
    address=dict(name='Alex Example',address1='123 Example Street',city='Example City',province='CA',
                 zip='00000',country='US',phone_country='+1',phone='2025550100'),
    lines=[line],history=[dict(message='Example Shopify test order',at='2026-12-31T10:00:00Z')])
order_shell = '<div id="orders-list-view"></div><div id="orders-detail-view"></div><dialog class="order-dialog" id="order-action-dialog"></dialog>'
render_order = 'openedOrder='+json.dumps(order)+'; ordersResult={purchase_enabled:false};renderOrder();'
capture('order-review', order_shell, render_order, ['[data-order-action="quote-1"]','[id="order-origin-1"]','[aria-label="Shipping method"]','[aria-label="Copy Recipient name"]'], 1260)
capture('order-link', order_shell, render_order+'attachOrderPurchase(1);', ['#order-attach-id','#order-attach-confirm','[onclick="submitOrderAttach(1,this)"]'], 1000)
line['status']='shipped';line['supplier_order_id']='90000000000001';line['payment_confirmed']=True
line['tracking']=[dict(carrier='Example carrier',number='EXAMPLE-TRACKING')]
capture('order-tracking', order_shell, 'openedOrder='+json.dumps(order)+';renderOrder();', ['[onclick="reviewOrderFulfillment(1)"]','[data-order-action="refresh"]'], 1340)

inventory_js = functions('  function renderAliInventory(', '  async function refreshProductDetails(')
inventory = dict(total_stock=12,stock_available=True,sku_inventory=[
    dict(sku_id='EXAMPLE-SKU-BLUE-M-US',label='Blue / Medium / United States',stock=12),
    dict(sku_id='EXAMPLE-SKU-BLUE-L-US',label='Blue / Large / United States',stock=0),
    dict(sku_id='EXAMPLE-SKU-RED-M-CN',label='Red / Medium / China',stock=None)])
capture('inventory', '<div class="orders-panel"><div class="order-panel-body"><h2>AliExpress inventory</h2><div id="inventory-demo"></div></div></div>',
    "function formatAliSalePrice(){return 'Example price'};"+inventory_js+
    'document.getElementById("inventory-demo").innerHTML=renderAliInventory('+json.dumps(inventory)+');', ['#inventory-demo'], 700)

# Capture real static Orders list controls; no synthetic network traffic.
orders_markup = page('orders')
capture('orders-list', orders_markup, "document.getElementById('orders-detail-view').hidden=true;document.querySelectorAll('.orders-stat strong').forEach(el=>el.textContent='0');", ['[data-order-action="sync"]','[onclick="downloadOrderReport()"]','#orders-q'], 760)

import_js = functions('  function skelCard(', '  async function checkImportResult(')
capture('import', page('import'), import_js+'''
const tenantShops=[{id:1,shop_domain:'example-store.myshopify.com'}];
const fp={'3256812451757991':{id:'3256812451757991',status:'ready',data:{title:'Example travel pouch (fictional preview)',currency:'USD',sale_price:'8.00',sku_count:3,skus:[]}}};
document.getElementById('ids-input').value='3256812451757991';
document.getElementById('btn-fetch').disabled=false;
document.getElementById('fetch-section').style.display='';
document.getElementById('fetch-count-lbl').textContent='1 Product';
document.getElementById('fetch-status-lbl').textContent='Example preview';
document.getElementById('pcard-grid').innerHTML=skelCard('3256812451757991');drawCard('3256812451757991');
''', ['#btn-fetch','[onclick="importOne(\'3256812451757991\')"]'], 1000)

# Additional current controls, rendered locally without executing app startup/auth.
capture('shopify-connect', element('shopify-credentials-modal'), '''
document.getElementById('shopify-credentials-modal').classList.add('open');
document.getElementById('shopify-credential-domain').value='example-store.myshopify.com';
''', ['#shopify-credential-domain','#save-shopify-credentials'], 650)
capture('aliexpress-connect', element('aliexpress-credentials-modal'), '''
document.getElementById('aliexpress-credentials-modal').classList.add('open');
document.getElementById('ali-current-account').textContent='Saved buyer: Example buyer. Reconnect using this same account.';
document.getElementById('renew-ali-connection').hidden=false;
document.getElementById('ali-renewal-help').hidden=false;
''', ['#renew-ali-connection','#save-ali-credentials'], 850)
capture('quick-start', '<div class="auth-card" style="max-width:520px;margin:auto">'+element('login-view')+'</div>', '', ['#tenant-login-button','[onclick="showAuthView(\'signup\')"]'], 700)
capture('store-manager', element('shop-panel'), '''
document.getElementById('shop-panel').style.cssText='display:block;max-width:660px;margin:auto;position:relative';
document.getElementById('tenant-shop-select').innerHTML='<option>example-store-a.myshopify.com</option><option>example-store-b.myshopify.com</option>';
''', ['#tenant-shop-select','[onclick="useSelectedShop()"]','[onclick="addTenantShop()"]'], 650)
capture('pending-stock', page('pending'), '''
document.querySelectorAll('.scard-val').forEach(el=>el.textContent='0');
document.getElementById('pending-sub').textContent='Example queue — no live stock queried';
document.querySelector('tbody').innerHTML='<tr><td colspan="7">No example items loaded. Use the filters to inspect your real queue.</td></tr>';
''', ['#pf-pending','#pf-partial','[onclick="processPendingImports()"]'], 700)
capture('old-products', page('mappings'), '''
document.getElementById('map-title').value='Example product';
document.getElementById('mappings-tbody').innerHTML='<tr><td colspan="7">Example view — no store mappings loaded.</td></tr>';
''', ['#map-aliexpress','#map-shopify','[onclick="addMapping()"]'], 800)
capture('notifications', page('notifications'), '''
document.getElementById('notification-list').innerHTML='<tr><td colspan="7">Example view — no account notifications loaded.</td></tr>';
''', ['.notification-filters','[onclick="openNotificationSettings()"]','[onclick="markAllNotificationsRead()"]'], 550)
capture('notification-preferences', element('notification-settings-modal'), '''
document.getElementById('notification-settings-modal').classList.add('open');
''', ['#np-auto-restore','#np-pause-price','[onclick="saveNotificationSettings()"]'], 850)

manifest = dict(captured='2026-12-31', provenance='Local Chrome captures of current app markup and orders.js / inventory renderer with fictional data. No live authorization, API verification, order creation or payment.',
    files=[p.name for p in sorted(output.glob('*.png'))])
(output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
