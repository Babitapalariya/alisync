const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const script=html.match(/<script id="ali-code-callback">([\s\S]*?)<\/script>/)[1];
const context={URLSearchParams};vm.createContext(context);
vm.runInContext(script.split('window.aliCodeCallbackPage=')[0],context);
for(const path of ['/callback','/customer-one/return','/','/auth/aliexpress/callback']){
  assert.equal(context.isAliExpressCodePage(path,'?code=test-code&state=test'),true);
}
assert.equal(context.isAliExpressCodePage('/',''),false);
assert.equal(context.isAliExpressCodePage('/callback','?code=test&shop=shop.myshopify.com'),false);
assert.equal(context.isAliExpressCodePage('/auth/google/callback','?code=test'),false);
console.log('Dynamic callback detection tests passed');
