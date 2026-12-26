const assert=require('node:assert/strict');
const http=require('node:http');
const {createProxy}=require('./proxy.cjs');
const listen=server=>new Promise(resolve=>server.listen(0,'127.0.0.1',()=>resolve(server.address().port)));
(async()=>{
  const upstream=label=>http.createServer((req,res)=>{let body='';req.on('data',chunk=>body+=chunk);req.on('end',()=>{res.writeHead(label==='backend'?401:200,{'Content-Type':'application/json'});res.end(JSON.stringify({label,path:req.url,body,authorization:req.headers.authorization,shopify:req.headers['x-shopify-session-token']}));});});
  const frontend=upstream('frontend'), backend=upstream('backend');
  const proxy=createProxy(await listen(frontend),await listen(backend));
  try{
    const base='http://127.0.0.1:'+await listen(proxy);
    for(const path of ['/?embedded=1','/privacy-policy','/app-icon.png'])assert.equal((await (await fetch(base+path)).json()).label,'frontend');
    for(const path of ['/app/auth/shopify-connect?force=true','/api/webhooks/shopify/privacy']){
      const response=await fetch(base+path,{method:'POST',headers:{Authorization:'Bearer fixture','X-Shopify-Session-Token':'fixture'},body:'raw-test-payload'});
      assert.equal(response.status,401);
      const data=await response.json();assert.equal(data.label,'backend');assert.equal(data.path,path);assert.equal(data.body,'raw-test-payload');assert.equal(data.authorization,'Bearer fixture');assert.equal(data.shopify,'fixture');
    }
    await new Promise(resolve=>backend.close(resolve));
    assert.equal((await fetch(base+'/app/auth/shopify-session')).status,502);
    const slow=http.createServer((req,res)=>setTimeout(()=>res.end('done'),120));
    const delayed=createProxy(0,await listen(slow),40);
    try{
      const response=await fetch('http://127.0.0.1:'+await listen(delayed)+'/app/import/123');
      assert.equal(response.status,504);
      assert.match((await response.json()).detail,/may still complete/);
    }finally{delayed.closeAllConnections();slow.closeAllConnections();delayed.close();slow.close();}
    console.log('Development proxy checks passed: routing, raw payload, auth headers, statuses and unavailable backend');
  }finally{proxy.closeAllConnections();frontend.closeAllConnections();backend.closeAllConnections();proxy.close();frontend.close();backend.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
