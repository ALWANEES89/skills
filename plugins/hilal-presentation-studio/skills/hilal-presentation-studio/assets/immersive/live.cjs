const http=require('http'),fs=require('fs'),os=require('os'),qr=require('qrcode'),crypto=require('crypto'),{execFile}=require('child_process')
const ip=Object.values(os.networkInterfaces()).flat().filter(x=>x.family==='IPv4'&&!x.internal&&/^(192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\.)/.test(x.address)).sort((a,b)=>Number(b.address.startsWith('192.168'))-Number(a.address.startsWith('192.168'))).map(x=>x.address)
let id=()=>crypto.randomBytes(12).toString('hex'),key=id(),room=id(),votes=new Map(),open=true,port=47861
const phone='<!doctype html><html dir=rtl lang=ar><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><style>body{background:#05282c;color:#ffe3ac;font:23px system-ui;margin:12vw 7vw}button{display:block;width:100%;margin:18px 0;border:1px solid #dfbb80;border-radius:18px;background:#123e43;color:white;font:inherit;padding:19px}</style>عُمان · الذكاء الاصطناعي<h2>من أين نبدأ؟</h2>'+require('./choices.json').map(n=>'<button>'+n.replaceAll('&','&amp;').replaceAll('<','&lt;')+'</button>').join('')+'<p></p><script>document.querySelectorAll("button").forEach((b,i)=>b.onclick=async()=>{try{let r=await fetch(location.pathname+"/"+i,{method:"POST"});document.querySelector("p").textContent=r.ok?"تم تسجيل اختيارك · "+b.textContent:"أُغلق التصويت"}catch{document.querySelector("p").textContent="تحقق من الشبكة"}})</script>'
http.createServer(async(req,res)=>{
const url=new URL(req.url,'http://localhost'),local=['127.0.0.1','::1','::ffff:127.0.0.1'].includes(req.socket.remoteAddress),end=(x,t='text/plain',s=200)=>{res.writeHead(s,{'Content-Type':t+'; charset=utf-8','Cache-Control':'no-store','X-Frame-Options':'DENY'});res.end(x)}
if(local&&url.pathname==='/')return end(fs.readFileSync(__dirname+'/show.html'),'text/html')
if(local&&req.headers['x-host']===key){
if(url.pathname==='/close')open=false
if(url.pathname==='/reset'){votes.clear();open=true}
let links=ip.map(a=>'http://'+a+':'+port+'/'+room)
let data={open,counts:require('./choices.json').map((_,i)=>i).map(i=>[...votes.values()].filter(x=>x===i).length)}
if(url.pathname==='/join')data.links=await Promise.all(links.map(async u=>[u,await qr.toDataURL(u,{margin:2,width:400})]))
return end(JSON.stringify(data),'application/json')}
if(url.pathname==='/'+room){if(!/voter=[a-f0-9]{24}/.test(req.headers.cookie||''))res.setHeader('Set-Cookie','voter='+id()+'; HttpOnly; SameSite=Strict; Path=/');return end(phone,'text/html')}
let voter=req.headers.cookie?.match(/voter=([a-f0-9]{24})/)?.[1]
if(open&&voter&&req.method==='POST'&&require('./choices.json').map((_,i)=>i).some(i=>url.pathname==='/'+room+'/'+i)){votes.set(voter,Number(url.pathname.at(-1)));return end('ok')}
end('closed','text/plain',403)
}).listen(port,'0.0.0.0',()=>{let u='http://127.0.0.1:'+port+'/#'+key;console.log(u);if(process.platform==='win32')execFile('explorer.exe',[u])})
