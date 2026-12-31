const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const source=html.slice(html.indexOf('  async function openAliExpressCredentials(){'),html.indexOf('  function renderShopSelectors(){'));
const fields=new Map();
const element=id=>{if(!fields.has(id))fields.set(id,{textContent:'',disabled:false,classList:{add(){},remove(){}}});return fields.get(id)};
const calls=[];let popup,blocked=false,configured=true,focus;
const context={URL,connectionStatus:null,tenantToken:'fixture',shopifyEmbedded:false,activeShopId:'7',
  document:{getElementById:element},
  window:{open(){if(blocked)return null;popup={close(){this.closed=true}};return popup},addEventListener(name,fn){if(name==='focus')focus=fn}},
  tenantJson:async path=>{calls.push(path);return path==='/connections/status'?{aliexpress:{credentials_configured:configured,account_id:'buyer-1',account_label:'Buyer One'}}:{auth_url:'https://api-sg.aliexpress.com/oauth/authorize?state=test'}},
  refreshConnectionStatus:async()=>calls.push('refresh'),showToast(){}
};
vm.createContext(context);vm.runInContext(source,context);
(async()=>{
  await context.openAliExpressCredentials();
  assert.match(element('ali-current-account').textContent,/Buyer One/);
  assert.equal(element('save-ali-credentials').disabled,false);
  await context.saveAliExpressCredentialsAndLogin();
  assert.equal(new URL(popup.location).hostname,'api-sg.aliexpress.com');
  assert.equal(popup.opener,null);
  assert.deepEqual(calls,['/connections/status','/login']);
  context.shopifyEmbedded=true;
  await context.saveAliExpressCredentialsAndLogin();
  assert.equal(calls.at(-1),'/login?embedded=true&shop_id=7');
  assert.equal(new URL(popup.location).hostname,'api-sg.aliexpress.com');
  focus();assert.equal(calls.at(-1),'refresh');
  blocked=true;await context.saveAliExpressCredentialsAndLogin();
  assert.match(element('ali-credential-error').textContent,/pop-ups/);
  configured=false;await context.openAliExpressCredentials();
  assert.equal(element('save-ali-credentials').disabled,true);
  assert.match(element('ali-credential-error').textContent,/app operator/);
  assert.ok(!html.includes('id="ali-credential-secret"'));
  assert.ok(!html.includes('id="ali-authorization-code"'));
  for(const script of html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/g))if(script[1].trim())new vm.Script(script[1]);
  console.log('AliExpress personal buyer authorization UI checks passed');
})().catch(error=>{console.error(error);process.exitCode=1});
