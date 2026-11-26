// Browser regression: real clipboard, embedded-browser fallback and manual copy.
// PLAYWRIGHT_MODULE and CHROME_PATH can point to existing local tooling.
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'@playwright/test');
const http=require('node:http'),fs=require('node:fs'),path=require('node:path');
const assert=require('node:assert/strict');
const root=path.resolve(__dirname,'../pi/cockpit');
const link='pedalbridge://pair?host=example.test&port=8765&pin=test&token=synthetic-only';
(async()=>{
 const server=http.createServer((req,res)=>{
  const name=path.basename(req.url.split('?')[0]);
  if(!['index.html','app.js','style.css','logo.svg'].includes(name)){res.writeHead(404);res.end();return;}
  res.setHeader('Content-Type',name.endsWith('.js')?'text/javascript':name.endsWith('.css')?'text/css':name.endsWith('.svg')?'image/svg+xml':'text/html');
  res.end(fs.readFileSync(path.join(root,name)));
 });
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const origin=`http://127.0.0.1:${server.address().port}`;
 const browser=await chromium.launch({headless:true,...(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{})});
 try{
  for(const width of [1366,1024]){
   const context=await browser.newContext({permissions:['clipboard-read','clipboard-write'],viewport:{width,height:800}});
   const page=await context.newPage();
   await page.route('**/base1/cockpit.js',route=>route.fulfill({contentType:'text/javascript',body:`window.testLink=${JSON.stringify(link)};window.cockpit={jump(){},spawn(args){return Promise.resolve(args.at(-1)==='configuration'?'{}':JSON.stringify({service:'active',bridge:{pairingLink:window.testLink}}));}};`}));
   await page.goto(origin+'/index.html');
   const copy=page.locator('#copy-pairing');await copy.waitFor();
   await copy.click();
   assert.equal(await page.evaluate(()=>navigator.clipboard.readText()),link);
   assert.equal(await page.locator('#pairing').getAttribute('type'),'password');
   assert.match(await page.locator('#message').innerText(),/copied/);
   // Force the Clipboard API to reject, as in an embedded console.
   await page.evaluate(()=>navigator.clipboard.writeText('clipboard-before-legacy-test'));
   await page.evaluate(()=>Object.defineProperty(navigator,'clipboard',{value:{writeText:()=>Promise.reject(Error('blocked')),readText:navigator.clipboard.readText.bind(navigator.clipboard)},configurable:true}));
   await copy.click();
   assert.match(await page.locator('#message').innerText(),/copied/);
   assert.equal(await page.evaluate(()=>navigator.clipboard.readText()),link);
   // Both automatic paths blocked: reveal and select for native Copy.
   await page.evaluate(()=>document.execCommand=()=>false);
   await copy.click();assert.match(await page.locator('#message').innerText(),/link is selected/);
   assert.equal(await page.locator('#pairing').getAttribute('type'),'text');
   await page.evaluate(()=>refresh());
   assert.deepEqual(await page.locator('#pairing').evaluate(e=>[e.selectionStart,e.selectionEnd]),[0,link.length]);
   await page.evaluate(()=>{window.testLink='';return refresh();});
   assert.equal(await copy.isDisabled(),true);
   await context.close();
  }
  console.log('Clipboard API, legacy copy, manual selection, refresh preservation and empty-link checks passed at desktop/tablet widths.');
 }finally{await browser.close();await new Promise(r=>server.close(r));}
})().catch(e=>{console.error(e.message);process.exitCode=1;});
