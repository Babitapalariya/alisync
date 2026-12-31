// Exercise the real read-only frontend handler on an ephemeral local port.
const fs=require('node:fs'),assert=require('node:assert/strict'),{spawn}=require('node:child_process');
let server=fs.readFileSync(__dirname+'/server.js','utf8').replace('const port = 3002;','const port = 0;');
server=server.replace(/\.listen\(port,[\s\S]*$/,`.listen(port,function(){console.log('GUIDE_TEST_PORT='+this.address().port)});`);
const child=spawn(process.execPath,['-e',server],{cwd:__dirname,stdio:['ignore','pipe','pipe']});
let logs='';child.stderr.on('data',data=>logs+=data);
const timeout=setTimeout(()=>{child.kill();console.error('Guide server test timed out');process.exitCode=1},20000);
(async()=>{
 const port=await new Promise((resolve,reject)=>{
  child.stdout.on('data',data=>{const m=String(data).match(/GUIDE_TEST_PORT=(\d+)/);if(m)resolve(m[1])});
  child.on('error',reject);child.on('exit',code=>reject(Error('Server exited: '+code+' '+logs)));
 });
 for(const route of ['/','/how-to-use','/how-to-use.html']){
  const response=await fetch(`http://127.0.0.1:${port}${route}`);assert.equal(response.status,200);
  const html=await response.text();assert.equal((html.match(/class="tutorial-card guide-searchable"/g)||[]).length,21);
  assert.ok(html.includes('tutorial-reviewer'));assert.ok(html.includes('href="https://www.youtube.com/watch?v=zpEC0U9D6g0" target="_blank" rel="noopener noreferrer"'));
 }
 const guide=fs.readFileSync(__dirname+'/how-to-use.html','utf8');
 const images=[...new Set([...guide.matchAll(/src="(guide-images\/[^"]+)"/g)].map(match=>match[1]))];
 for(const image of images){
  const response=await fetch(`http://127.0.0.1:${port}/${image}`);
  assert.equal(response.status,200);assert.equal(response.headers.get('content-type'),'image/png');
 }
 console.log(`Standalone/app guide routes and all ${images.length} referenced image assets passed`);
})().catch(error=>{console.error(error);process.exitCode=1}).finally(()=>{clearTimeout(timeout);child.kill()});
