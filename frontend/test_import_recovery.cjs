const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const code=html.slice(html.indexOf('  async function checkImportResult(id){'),html.indexOf('  async function importAll(){'));
let requests=[],found=true,changeShop=false;
const c={API:'/app',activeShopId:'1',tenantToken:'one',tenantShops:[],fp:{},TypeError,
  supplierOptionWarning:()=>'',drawCard(){},loadStats(){},updatePendingBadge(){},showToast(){},
  fetch:async(url,options)=>{
    requests.push({url,method:options?.method||'GET'});
    if(url.includes('/import/'))return {status:502,ok:false};
    if(changeShop)c.activeShopId='2';
    return {ok:true,json:async()=>({results:found?[{source:'imported',aliexpress_id:'123',shopify_product_id:'456'}]:[]})};
  }};
vm.createContext(c);vm.runInContext(code,c);
(async()=>{
  c.fp['123']={status:'ready',data:{}};await c.importOne('123');
  assert.equal(c.fp['123'].status,'ok');assert.equal(c.fp['123'].sid,'456');
  assert.deepEqual(requests.map(x=>x.method),['POST','GET']);
  requests=[];found=false;c.fp['123']={status:'ready',data:{}};await c.importOne('123');
  assert.equal(c.fp['123'].status,'uncertain');
  await c.checkImportResult('123');assert.deepEqual(requests.map(x=>x.method),['POST','GET','GET']);
  found=true;changeShop=true;await c.checkImportResult('123');assert.notEqual(c.fp['123'].status,'ok');
  console.log('Import recovery checks passed: gateway failure, saved result, no automatic retry, store isolation');
})().catch(e=>{console.error(e);process.exitCode=1});
