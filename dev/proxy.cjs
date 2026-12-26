const http = require('node:http');

function createProxy(frontendPort = 3002, backendPort = 8002, timeoutMs = 120000) {
  return http.createServer((req, res) => {
    const pathname = new URL(req.url, 'http://localhost').pathname;
    const api = pathname === '/app' || pathname.startsWith('/app/') || pathname === '/api' || pathname.startsWith('/api/');
    const port = api ? backendPort : frontendPort;
    const upstream = http.request({hostname:'127.0.0.1',port,path:req.url,method:req.method,
      headers:{...req.headers,host:'127.0.0.1:'+port}}, reply => {
      res.writeHead(reply.statusCode, reply.headers);
      reply.pipe(res);
    });
    let timedOut = false;
    upstream.setTimeout(timeoutMs, () => {timedOut = true; upstream.destroy();});
    upstream.on('error', () => {
      if(res.headersSent){res.destroy();return;}
      res.writeHead(timedOut ? 504 : 502, {'Content-Type':'application/json','Cache-Control':'no-store'});
      res.end(JSON.stringify({detail:timedOut ? 'Response timed out. The operation may still complete; check its status before retrying.' : api ? 'Local backend unavailable. Start backend/run.cmd on port 8002.' : 'Local frontend unavailable. Start frontend/run.cmd on port 3002.'}));
    });
    req.on('aborted', () => upstream.destroy());
    req.pipe(upstream);
  });
}

if(require.main === module){
  const port = Number(process.env.PORT || process.env.SERVER_PORT || 3003);
  createProxy().listen(port, '127.0.0.1', () => console.log('AliSync development proxy listening on port '+port));
}
module.exports = {createProxy};
