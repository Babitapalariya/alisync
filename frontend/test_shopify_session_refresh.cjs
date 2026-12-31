const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/index.html','utf8');
const helpers=source.slice(source.indexOf('  async function embeddedToken(){'),source.indexOf('  let embeddedConnectionPending'));
const wrapper=source.slice(source.indexOf('  window.fetch=async'),source.indexOf('  async function tenantJson'));
const reply=(status,detail)=>new Response(JSON.stringify({detail}),{status});
const jwt=exp=>'header.'+Buffer.from(JSON.stringify({exp})).toString('base64url')+'.signature';
function fixture(){
 let now=1000000,issued=0,calls=[];
 const ctx={Headers,Request,ReadableStream,atob,setTimeout,clearTimeout,Date:{now:()=>now},
  API:'https://app.test/app',shopifyEmbedded:true,tenantToken:'account',activeShopId:'7',
  window:{shopify:{idToken:async()=>{issued++;return jwt(now/1000+60);}}},
  nativeFetch:async(input,options)=>{calls.push({input,headers:new Headers(options.headers),body:options.body});return reply(200,'ok');}};
 vm.createContext(ctx);vm.runInContext(helpers+wrapper,ctx);
 return {ctx,calls,advance:ms=>{now+=ms;},issued:()=>issued};
}
(async()=>{
 const f=fixture();
 await f.ctx.window.fetch(f.ctx.API+'/products/import',{method:'POST',body:'{"id":"example"}'});
 f.advance(61000);
 await f.ctx.window.fetch(f.ctx.API+'/connections/status');
 assert.equal(f.issued(),2,'Import and next-minute polling each fetch their own ID token');
 assert.notEqual(f.calls[0].headers.get('X-Shopify-Session-Token'),f.calls[1].headers.get('X-Shopify-Session-Token'));
 assert.equal(f.calls[1].headers.get('Authorization'),'Bearer account');
 assert.equal(f.calls[1].headers.get('X-Shop-ID'),'7');

 const near=fixture();let issued=0;
 near.ctx.window.shopify.idToken=async()=>++issued===1?jwt(1002):jwt(1060);
 near.ctx.setTimeout=(fn,ms)=>ms===250?setTimeout(()=>{near.advance(ms);fn();},0):setTimeout(fn,ms);
 await near.ctx.window.fetch(near.ctx.API+'/connections/status');
 assert.equal(issued,2,'Ask App Bridge again when its token is close to expiry');
 assert.equal(near.calls.length,1,'Do not send the near-expiry token to the API');
 assert.equal(near.calls[0].headers.get('X-Shopify-Session-Token'),jwt(1060));

 const stale=fixture();
 stale.ctx.window.shopify.idToken=async()=>jwt(999);
 stale.ctx.setTimeout=(fn,ms)=>ms===250?setTimeout(()=>{stale.advance(ms);fn();},0):setTimeout(fn,ms);
 await assert.rejects(stale.ctx.window.fetch(stale.ctx.API+'/connections/status'),/could not refresh/);
 assert.equal(stale.calls.length,0,'Persistently expired tokens fail within a bounded wait without sending data');

 const concurrent=fixture();
 await Promise.all([concurrent.ctx.window.fetch(concurrent.ctx.API+'/connections/status'),concurrent.ctx.window.fetch(concurrent.ctx.API+'/products')]);
 assert.equal(concurrent.issued(),2,'Concurrent requests obtain tokens independently');

 for(const header of ['X-Shopify-Session-Token','Authorization']){
  const f=fixture();let attempts=0;const bodies=[],tokens=[];
  f.ctx.nativeFetch=async(input,options)=>{
   bodies.push(await input.text());tokens.push(options.headers.get(header));f.advance(61000);
   return ++attempts===1?reply(401,'Invalid or expired Shopify session'):reply(200,'ok');
  };
  const request=new Request(f.ctx.API+'/auth/shopify-connect',{method:'POST',body:'same payload'});
  const response=await f.ctx.shopifySessionFetch(request,{},header);
  assert.equal(response.status,200);assert.equal(f.issued(),2);assert.equal(attempts,2);
  assert.deepEqual(bodies,['same payload','same payload']);assert.notEqual(tokens[0],tokens[1]);
  if(header==='Authorization')assert.ok(tokens.every(token=>token.startsWith('Bearer ')));
 }
 for(const [status,detail,expected] of [[401,'Invalid or expired Shopify session',2],[401,'Invalid or expired AliSync session',1],[403,'Forbidden',1],[502,'Supplier error',1]]){
  const f=fixture();let attempts=0;
  f.ctx.nativeFetch=async()=>{attempts++;return reply(status,detail);};
  assert.equal((await f.ctx.shopifySessionFetch(f.ctx.API+'/products/import',{method:'POST',body:'{}'})).status,status);
  assert.equal(attempts,expected,'Retry only a pre-endpoint Shopify session rejection, once');
 }
 const failed=fixture();let attempts=0;
 failed.ctx.nativeFetch=async()=>{attempts++;throw Error('network failed');};
 await assert.rejects(failed.ctx.shopifySessionFetch(failed.ctx.API+'/orders/buy',{method:'POST'}),/network failed/);
 assert.equal(attempts,1,'Never replay an uncertain purchase after network failure');
 const standalone=fixture();standalone.ctx.shopifyEmbedded=false;
 await standalone.ctx.window.fetch(standalone.ctx.API+'/connections/status');
 assert.equal(standalone.issued(),0);
 assert.equal(standalone.calls[0].headers.has('X-Shopify-Session-Token'),false);
 console.log('Shopify token freshness, next-minute polling, near-expiry renewal, bootstrap headers, replay safety and standalone checks passed');
})().catch(error=>{console.error(error);process.exitCode=1;});
