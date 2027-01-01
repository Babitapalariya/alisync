const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const source=html.slice(html.indexOf('  async function openAliExpressCredentials(){'),html.indexOf('  function renderShopSelectors(){'));
const fields=new Map();
const element=id=>{if(!fields.has(id))fields.set(id,{textContent:'',disabled:false,classList:{add(){},remove(){}}});return fields.get(id)};
const calls=[];let popup,blocked=false,configured=true,focus,refreshFailure=false,popupCalls=0;
const context={URL,AbortSignal,connectionStatus:null,tenantToken:'fixture',shopifyEmbedded:false,activeShopId:'7',
  document:{getElementById:element},
  window:{open(){popupCalls++;if(blocked)return null;popup={close(){this.closed=true}};return popup},addEventListener(name,fn){if(name==='focus')focus=fn}},
  tenantJson:async path=>{calls.push(path);if(path==='/refresh-token?force=true'&&refreshFailure)throw Error('Refresh authorization expired');return path==='/connections/status'?{aliexpress:{connected:true,identity_verified:true,automatic_refresh:{refresh_token_saved:true},credentials_configured:configured,account_id:'buyer-1',account_label:'Buyer One'}}:{auth_url:'https://api-sg.aliexpress.com/oauth/authorize?state=test'}},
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
  const windowsBefore=popupCalls;
  await context.renewSavedAliExpressConnection();
  assert.ok(calls.includes('/refresh-token?force=true'));
  assert.match(element('ali-renewal-status').textContent,/connection renewed/);
  assert.equal(popupCalls,windowsBefore,'Saved renewal must not open external authorization');
  refreshFailure=true;
  await context.renewSavedAliExpressConnection();
  assert.match(element('ali-credential-error').textContent,/Refresh authorization expired/);
  assert.equal(element('ali-renewal-status').textContent,'');
  assert.equal(popupCalls,windowsBefore,'Failed renewal must not force a reviewer into external login');
  blocked=true;await context.saveAliExpressCredentialsAndLogin();
  assert.match(element('ali-credential-error').textContent,/pop-ups/);
  configured=false;await context.openAliExpressCredentials();
  assert.equal(element('save-ali-credentials').disabled,true);
  assert.equal(element('renew-ali-connection').hidden,true);
  assert.match(element('ali-credential-error').textContent,/app operator/);
  assert.ok(!html.includes('id="ali-credential-secret"'));
  assert.ok(!html.includes('id="ali-authorization-code"'));
  for(const script of html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/g))if(script[1].trim())new vm.Script(script[1]);
  console.log('AliExpress personal buyer authorization UI checks passed');
})().catch(error=>{console.error(error);process.exitCode=1});
