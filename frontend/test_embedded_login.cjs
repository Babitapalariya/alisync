const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(__dirname + '/index.html', 'utf8');
const wrapper = source.slice(source.indexOf('  window.fetch=async'), source.indexOf('  async function tenantJson'));
const tokenFunction = source.slice(source.indexOf('  async function embeddedToken(){'), source.indexOf('  let embeddedConnectionPending'));
const loginFunction = source.slice(source.indexOf('  async function tenantAuthenticate(){'), source.indexOf('  const SIGNUP_COUNTRY_ISOS'));

async function tokenChecks() {
  let timeout, cleared = false;
  const ctx = {window:{shopify:{idToken:()=>new Promise(()=>{})}}, setTimeout:fn=>{timeout=fn;return 1;}, clearTimeout:()=>{cleared=true;}};
  vm.runInNewContext(tokenFunction, ctx);
  const pending = ctx.embeddedToken();
  timeout();
  await assert.rejects(pending, /Shopify session timed out/);
  assert.ok(cleared);
  ctx.window.shopify.idToken = async()=> 'valid-token';
  assert.equal(await ctx.embeddedToken(), 'valid-token');
  ctx.window.shopify = undefined;
  await assert.rejects(ctx.embeddedToken(), /App Bridge could not load/);
}
async function requestChecks() {
  let tokenCalls = 0, sent;
  const ctx = {Headers, window:{}, API:'https://app.test/app', tenantToken:'', activeShopId:'', shopifyEmbedded:true,
    embeddedToken:async()=>{tokenCalls++;throw Error('Bridge unavailable');},
    nativeFetch:async(input,options)=>{sent=options;return new Response(JSON.stringify({detail:'Invalid email or password'}),{status:401});}};
  vm.runInNewContext(source.slice(source.indexOf('  async function shopifySessionFetch('),source.indexOf('  let embeddedConnectionPending'))+wrapper,ctx);
  const response = await ctx.window.fetch(ctx.API+'/auth/login',{method:'POST'});
  assert.equal(response.status,401);
  assert.equal(tokenCalls,0,'Email login must reach the backend without waiting for App Bridge');
  assert.equal(sent.headers.has('X-Shopify-Session-Token'),false);
  await assert.rejects(ctx.window.fetch(ctx.API+'/shops'), /Bridge unavailable/);
  assert.equal(tokenCalls,1,'Protected requests must still require the Shopify token');
}
function loginContext(request) {
  let timeout;
  const elements = {'tenant-login-button':{disabled:false,textContent:'Continue'}, 'tenant-email':{value:'person@example.test'}, 'tenant-password':{value:'test-password'}};
  const messages = [], saved = [];
  const ctx = {AbortController, document:{getElementById:id=>elements[id]},shopifyEmbedded:true,tenantToken:'',
    sessionStorage:{setItem:(...args)=>saved.push(args)},tenantMessage:(id,msg)=>messages.push(msg),
    setTimeout:fn=>{timeout=fn;return 1;},clearTimeout:()=>{},tenantJson:request,
    showVerification:()=>{},loadTenantShops:async()=>{}};
  vm.runInNewContext(loginFunction,ctx);
  return {ctx,elements,messages,saved,timeout:()=>timeout()};
}
async function loginChecks() {
  let resolve, calls=0;
  const t=loginContext(()=>{calls++;return new Promise(r=>{resolve=r;});});
  const running=t.ctx.tenantAuthenticate();
  assert.equal(t.elements['tenant-login-button'].textContent,'Signing in...');
  assert.equal(t.elements['tenant-login-button'].disabled,true);
  await t.ctx.tenantAuthenticate();assert.equal(calls,1,'Ignore duplicate clicks');
  let loaded=false;
  t.ctx.loadTenantShops=async()=>{loaded=true;assert.equal(t.elements['tenant-login-button'].textContent,'Connecting Shopify...');};
  resolve({access_token:'account-token'});await running;
  assert.ok(loaded);assert.equal(t.ctx.tenantToken,'account-token');
  assert.equal(t.elements['tenant-login-button'].textContent,'Continue');assert.equal(t.elements['tenant-login-button'].disabled,false);
  const invalid=loginContext(async()=>({}));await invalid.ctx.tenantAuthenticate();
  assert.match(invalid.messages.at(-1),/invalid response/);assert.equal(invalid.saved.length,0);
  const failed=loginContext(async()=>{throw Error('Invalid email or password');});await failed.ctx.tenantAuthenticate();
  assert.equal(failed.messages.at(-1),'Invalid email or password');assert.equal(failed.elements['tenant-login-button'].disabled,false);
  const stalled=loginContext((route,options)=>new Promise((resolve,reject)=>options.signal.addEventListener('abort',()=>reject(Object.assign(new Error('aborted'),{name:'AbortError'})))));
  const wait=stalled.ctx.tenantAuthenticate();stalled.timeout();await wait;
  assert.match(stalled.messages.at(-1),/Sign-in timed out/);assert.equal(stalled.elements['tenant-login-button'].disabled,false);
}
(async()=>{
  await tokenChecks();await requestChecks();await loginChecks();
  for(const match of source.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/g))new vm.Script(match[1]);
  console.log('Embedded login checks passed: token timeout, public login, protected requests, progress, duplicate clicks, errors and retry.');
})().catch(error=>{console.error(error);process.exitCode=1;});
