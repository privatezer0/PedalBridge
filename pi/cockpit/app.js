'use strict';
const $=id=>document.getElementById(id);
const admin=(action,body)=>{const p=cockpit.spawn(['sudo','-n','/usr/local/sbin/pedalbridge-admin',action],{err:'message'});if(body)p.input(JSON.stringify(body));return p;};
function message(text){$('message').textContent=text;}
async function run(action,body){try{const result=await admin(action,body);message('Done.');return result;}catch(e){message(e.message||'Operation failed.');throw e;}}
$('terminal').onclick=()=>cockpit.jump('/system/terminal');
for(const b of document.querySelectorAll('[data-service]'))b.onclick=()=>run(b.dataset.service).catch(()=>{});
$('show-pairing').onclick=()=>{const showing=$('pairing').type==='password';$('pairing').type=showing?'text':'password';$('show-pairing').textContent=showing?'Hide pairing link':'Show pairing link';};
$('copy-pairing').onclick=async()=>{
 const link=$('pairing').value;
 if(!link){message('Pairing link is not ready yet.');return;}
 try{
  if(!navigator.clipboard?.writeText)throw new Error('Clipboard API unavailable');
  await navigator.clipboard.writeText(link);
 }catch{
  // Safari/embedded consoles can block Clipboard API permission. The legacy
  // path uses a temporary selection without exposing the masked link.
  const field=document.createElement('textarea');field.value=link;field.readOnly=true;
  field.style.cssText='position:fixed;left:0;top:0;opacity:0';
  document.body.append(field);field.focus();field.select();field.setSelectionRange(0,link.length);
  let copied=false;try{copied=document.execCommand('copy');}catch{}finally{field.remove();}
  if(!copied){
   const pairing=$('pairing');pairing.type='text';$('show-pairing').textContent='Hide pairing link';
   pairing.focus();pairing.select();pairing.setSelectionRange(0,link.length);
   message('Clipboard access was blocked. The link is selected—choose Copy, then paste it into StadiumPad.');
   return;
  }
 }
 $('copy-pairing').focus();message('Pairing link copied. Paste it into StadiumPad or QCPad.');
};
$('save').onclick=()=>run('configure',{host:$('host').value.trim(),port:Number($('port').value),route:$('route').value}).catch(()=>{});
$('discover').onclick=async()=>{try{const rows=JSON.parse(await run('discover'));$('found').replaceChildren(...rows.map(r=>new Option(r.name+' · '+r.route,r.host)));$('found').hidden=!rows.length;message(rows.length?'Choose a Stadium, then Save & restart.':'No Stadium found. Check Remote Access and USB/network.');}catch{}};
$('found').onchange=()=>{$('host').value=$('found').value;};$('found').onclick=()=>{$('host').value=$('found').value;};
$('ap').onclick=()=>{message('Enabling hotspot. Reconnect to its Wi-Fi if this page disconnects.');run('hotspot').catch(()=>{});};
$('join').onclick=()=>{if(!confirm('Join this network and replace the portable hotspot? Reconnect your tablet to home Wi-Fi afterward. If joining fails, reconnect to the restored hotspot.'))return;const body={ssid:$('ssid').value,password:$('wifi-password').value};$('wifi-password').value='';run('wifi',body).catch(()=>{});};
$('logs').onclick=async()=>{try{$('log-output').textContent=await run('logs');$('log-output').hidden=false;}catch{}};
async function refresh(){try{const s=JSON.parse(await admin('status'));$('bridge-status').textContent=s.service==='active'?'Running · starts automatically at boot':s.service;$('stadium').textContent=s.bridge?.message||'Waiting for Stadium';$('qc').textContent=s.bridge?.quadCortex?.message||'Waiting for Quad Cortex USB';const link=s.bridge?.pairingLink||'';if($('pairing').value!==link)$('pairing').value=link;$('copy-pairing').disabled=!link;$('ap-name').textContent=s.apName||'PedalBridge';}catch(e){message(e.message);}}
(async()=>{try{const c=JSON.parse(await admin('configuration'));$('host').value=c.host||'';$('route').value=c.route||'automatic';$('port').value=c.port||2001;}catch(e){message(e.message);}refresh();})();setInterval(refresh,3000);
