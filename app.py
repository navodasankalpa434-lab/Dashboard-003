import os, uuid, sqlite3, secrets
from contextlib import closing
from datetime import datetime
from flask import Flask, request, jsonify, Response
from werkzeug.security import generate_password_hash, check_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get('DB_PATH', os.path.join(BASE, 'dashboard.db'))
app = Flask(__name__)

SEED_PRODUCTS = ['Free Fire Panel', 'Free Fire Tool', 'Premium Access']
SEED_DURATIONS = [('1 Day', 1, 'Day', 100), ('2 Days', 2, 'Day', 155), ('3 Days', 3, 'Day', 200),
                  ('7 Days', 7, 'Day', 450), ('14 Days', 14, 'Day', 800), ('30 Days', 30, 'Day', 1600),
                  ('Lifetime', 0, 'Lifetime', 4000)]
UNITS = ['Hour', 'Day', 'Month', 'Year', 'Lifetime']

DEFAULT_ADMIN_USER = '-@ShadowXcheatZz'
DEFAULT_ADMIN_PASS_HASH = 'scrypt:32768:8:1$ytqB0bcD1xPR0h7B$e3a7b965a93336ad98c1cd807ee87e7d4849b26a3b9ed9c71edabf4c36bd746b820030bed5216cb371ffd6e05ef39d18f105016ccd2f05c8c104683d31b7ac14'

INDEX_HTML = '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<title>ShadowXcheatZz | Reseller Portal</title>\n<style>\n:root{--bg:#0a0614;--panel:#120b22;--line:#2a1c4a;--txt:#ece8ff;--mut:#8f84b4;--acc:#8b5cf6;--acc2:#6d28d9;--red:#ff3b5c;--ok:#22c55e;--ease:cubic-bezier(.2,.8,.2,1)}\n*{box-sizing:border-box}\nhtml,body{margin:0;background:radial-gradient(ellipse at 50% -10%,#24124a 0%,var(--bg) 55%) fixed;color:var(--txt);font-family:Roboto,"Segoe UI",system-ui,-apple-system,sans-serif;font-size:14px;line-height:1.45;min-height:100%}\n.hidden{display:none!important}\nh1{font-size:18px;margin:0;font-weight:700}\nh2{font-size:15px;margin:0 0 12px;font-weight:600}\n.eyebrow{font-size:10px;letter-spacing:2px;color:var(--mut);text-transform:uppercase}\n.muted{color:var(--mut);font-size:12px}\n.mono{font-family:ui-monospace,Consolas,monospace;font-size:13px;word-break:break-all}\n.empty{text-align:center;color:var(--mut);padding:14px}\n\n/* login */\n.login-screen{position:fixed;inset:0;display:grid;place-items:center;padding:18px;z-index:20;transition:opacity .35s var(--ease)}\n.login-screen.leaving{opacity:0;transform:scale(.98)}\n.login-card{width:100%;max-width:340px;background:linear-gradient(180deg,#170e2e,#0e0820);border:1px solid var(--line);border-radius:18px;padding:26px 22px;box-shadow:0 0 40px rgba(139,92,246,.18);animation:cardIn .6s var(--ease)}\n.login-card .field{margin-top:12px}\n.login-hint{text-align:center;margin-top:16px;font-size:12px;color:#fff;font-weight:600}\n@keyframes cardIn{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}\n\n/* app shell */\n.app{min-height:100vh}\n.app.entering{animation:appIn .55s var(--ease)}\n@keyframes appIn{from{opacity:0;transform:translateY(16px) scale(.99)}to{opacity:1;transform:none}}\n.wrap{max-width:1000px;margin:0 auto;padding:12px 14px 40px}\nheader{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;padding:10px 0 14px;border-bottom:1px solid var(--line);margin-bottom:12px}\n.brand{font-size:16px;font-weight:700}\n.brand span{color:var(--acc)}\n.headright{display:flex;align-items:center;gap:8px;flex-wrap:wrap}\n.pill{font-size:12px;border:1px solid var(--line);background:#0c0719;border-radius:999px;padding:6px 12px;color:var(--mut)}\n.pill b{color:var(--txt)}\nfooter{text-align:center;color:#5b5080;font-size:11px;letter-spacing:1.5px;margin-top:24px}\n\n/* nav */\n#nav{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:14px}\n#nav button{font:inherit;font-size:12px;font-weight:600;letter-spacing:.5px;padding:8px 13px;border-radius:10px;border:1px solid var(--line);background:#0c0719;color:var(--mut);cursor:pointer}\n#nav button.active{background:linear-gradient(135deg,var(--acc),var(--acc2));border-color:transparent;color:#fff;box-shadow:0 6px 18px rgba(139,92,246,.35)}\n#nav button:hover:not(.active){color:var(--txt);border-color:#3d2a66}\n\n/* pages + panels */\n.page{display:none}\n.page.active{display:block;animation:pageIn .45s var(--ease)}\n@keyframes pageIn{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}\n.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:12px}\n.panel{background:linear-gradient(180deg,#140c26,#0d0719);border:1px solid var(--line);border-radius:16px;padding:16px;margin-bottom:12px;transition:transform .3s var(--ease),box-shadow .3s var(--ease),border-color .3s}\n.panel:hover{border-color:#3d2a66;box-shadow:0 12px 28px rgba(0,0,0,.4)}\n.grid .panel{margin-bottom:0}\n.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:12px}\n.stat{background:#0d0719;border:1px solid var(--line);border-radius:14px;padding:12px}\n.stat small{display:block;color:var(--mut);font-size:11px;text-transform:uppercase;letter-spacing:1px}\n.stat strong{display:block;font-size:20px;margin-top:4px;color:#fff}\n.notice{background:#0c0719;border:1px dashed #3d2a66;border-radius:12px;padding:10px 12px;font-size:12px;color:var(--mut);margin:10px 0}\n\n/* forms */\n.field{margin-bottom:10px}\n.field label{display:block;font-size:12px;color:var(--mut);margin-bottom:5px}\ninput,select,textarea{width:100%;font:inherit;font-size:14px;color:var(--txt);background:#05030b;border:1px solid var(--line);border-radius:10px;padding:10px 12px;outline:none;transition:border-color .25s,box-shadow .25s}\ninput:focus,select:focus,textarea:focus{border-color:var(--acc);box-shadow:0 0 0 3px rgba(139,92,246,.2)}\ntextarea{min-height:90px;font-family:ui-monospace,Consolas,monospace;font-size:13px}\n\n/* buttons */\n.btn{position:relative;overflow:hidden;font:inherit;font-size:13px;font-weight:600;padding:9px 14px;border-radius:10px;border:1px solid var(--line);background:#0c0719;color:var(--txt);cursor:pointer;transition:transform .18s var(--ease),box-shadow .25s var(--ease),filter .25s}\n.btn:hover{transform:translateY(-1px);filter:brightness(1.1)}\n.btn:active{transform:scale(.97)}\n.btn.primary{background:linear-gradient(135deg,var(--acc),var(--acc2));border-color:transparent;color:#fff;box-shadow:0 8px 20px rgba(139,92,246,.3)}\n.btn.primary:hover{box-shadow:0 10px 26px rgba(139,92,246,.45)}\n.btn.wide{display:block;width:100%;margin-top:8px}\n.btn.danger{border-color:#5a1a2a;color:#ff8ea0;background:#1a0a12}\n.btn.danger:hover{background:var(--red);color:#fff;border-color:transparent}\n.btn.gold{border-color:#4a3a10;color:#fbd46a}\n.ripple{position:absolute;border-radius:50%;background:rgba(255,255,255,.35);transform:scale(0);animation:rip .6s ease-out forwards;pointer-events:none}\n@keyframes rip{to{transform:scale(2.6);opacity:0}}\n\n/* tables */\n.tablewrap{overflow-x:auto}\ntable{width:100%;border-collapse:collapse;font-size:13px}\nth{text-align:left;font-size:11px;font-weight:600;color:var(--mut);text-transform:uppercase;letter-spacing:.8px;padding:8px 6px;border-bottom:1px solid var(--line)}\ntd{padding:9px 6px;border-bottom:1px solid #1d1338;vertical-align:middle;word-break:break-word}\ntbody tr{animation:rowIn .4s var(--ease) both}\n@keyframes rowIn{from{opacity:0;transform:translateX(-6px)}to{opacity:1;transform:none}}\n\n/* my keys dropdown */\n.mykeys-menu{display:none;background:#0c0719;border:1px solid var(--line);border-radius:14px;padding:12px;margin-bottom:12px;box-shadow:0 14px 32px rgba(0,0,0,.4)}\n.mykeys-menu.open{display:block;animation:pageIn .3s var(--ease)}\n.mykeys-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px}\n.mykeys-actions{display:flex;gap:6px;flex-wrap:wrap}\n.mykeys-row{display:flex;justify-content:space-between;gap:10px;align-items:center;padding:9px 0;border-bottom:1px solid #1d1338}\n.mykeys-value{font-family:ui-monospace,Consolas,monospace;font-size:13px;word-break:break-all}\n.mykeys-empty{color:var(--mut);font-size:12px;padding:6px 0}\n\n/* toast */\n.toast{position:fixed;left:50%;bottom:18px;transform:translate(-50%,24px);opacity:0;background:#140c26;border:1px solid var(--acc);color:var(--txt);padding:10px 16px;border-radius:12px;font-size:13px;box-shadow:0 10px 30px rgba(0,0,0,.5);transition:opacity .35s var(--ease),transform .4s var(--ease);pointer-events:none;z-index:50;max-width:90vw}\n.toast.show{opacity:1;transform:translate(-50%,0)}\n@media(max-width:700px){.grid{grid-template-columns:1fr}.stats{grid-template-columns:1fr}}\n@media (prefers-reduced-motion: reduce){*,*::before,*::after{animation:none!important;transition:none!important}}\n</style></head>\n<body>\n<section class="login-screen" id="loginScreen"><div class="login-card"><div class="eyebrow">FREE FIRE • RESELLER PORTAL</div><h1>RESELLER DASHBOARD <span>LOGIN</span></h1><form id="loginForm"><div class="field"><label>Username</label><input id="loginName" autocomplete="username" required placeholder="Username"></div><div class="field"><label>Password</label><input id="loginPass" type="password" autocomplete="current-password" required placeholder="Password"></div><button class="btn primary wide" type="submit">SIGN IN →</button></form><div class="login-hint" style="color:#ffffff;font-weight:600;margin-top:18px">&copy; ShadowXcheatZz</div></div></section>\n<div class="app" id="app"><div class="wrap"><header><div><div class="eyebrow">FREE FIRE • RESELLER PORTAL</div><div class="brand">ShadowXcheatZz <span>Dashboard</span></div></div><div class="headright"><div class="pill" id="balancePill">Balance: <b id="balance">0</b> coins</div><div class="pill">Signed in: <b id="signedUser"></b></div><button class="btn" id="myKeysSettingsBtn" type="button" onclick="toggleMyKeysMenu()">⚙ My Keys</button><button class="btn" onclick="logout()">Logout</button></div></header>\n<div class="mykeys-menu" id="myKeysMenu">\n <div class="mykeys-head"><b>My keys</b><div class="mykeys-actions"><button class="btn primary" type="button" onclick="copyAllMyKeys()">Copy all</button><button class="btn" type="button" onclick="toggleMyKeysMenu(false)">✕</button></div></div>\n <div id="myKeysDropdownList"></div>\n</div>\n<nav id="nav"><button class="active" data-page="generator">KEY GENERATOR</button><button data-page="keys">LICENSE KEYS</button><button data-page="stock" class="admin-only">MY INVENTORY</button><button data-page="admin" class="admin-only">ADMIN PANEL</button></nav>\n<section class="page active" id="generator"><div class="grid"><div class="panel"><h2>Key Generator</h2><div class="field"><label>Product</label><select id="product"><option>Free Fire Panel</option><option>Free Fire Tool</option><option>Premium Access</option></select></div><div class="field"><label>Subscription type</label><select id="duration"><option>1 Day</option><option>2 Days</option><option>3 Days</option><option>7 Days</option><option>14 Days</option><option>30 Days</option><option>Lifetime</option></select></div><div class="field"><label>Quantity</label><input id="quantity" type="number" min="1" max="20" value="1"></div><div class="notice" id="priceNotice">Price: —</div><button class="btn primary wide" onclick="assignKeys()">Assign Available Keys</button><div class="notice">Keys are assigned from inventory uploaded by the administrator. Coins are deducted using your individual price.</div><div id="assignResult" class="notice" style="display:none"></div></div><div class="panel"><h2>Account Information</h2><div class="stats" style="grid-template-columns:1fr"><div class="stat"><small>Your coin balance</small><strong id="resellerBalance">0</strong></div><div class="stat"><small>Your assigned keys</small><strong id="myKeyCount">0</strong></div></div><p class="muted">If you need more coins or keys, contact your administrator.</p></div></div></section>\n<section class="page" id="keys"><div class="panel"><h2>My License Keys</h2><div class="tablewrap"><table><thead><tr><th>Product</th><th>Duration</th><th>License key</th><th>Assigned</th><th>Copy</th></tr></thead><tbody id="myKeys"></tbody></table></div></div></section>\n<section class="page" id="stock"><div class="stats"><div class="stat"><small>Total stock</small><strong id="totalStock">0</strong></div><div class="stat"><small>Assigned keys</small><strong id="assignedStock">0</strong></div><div class="stat"><small>Available keys</small><strong id="availableStock">0</strong></div></div><div class="grid"><div class="panel"><h2>Manual Inventory Entry</h2><div class="field"><label>Product</label><select id="stockProduct"><option>Free Fire Panel</option><option>Free Fire Tool</option><option>Premium Access</option></select></div><div class="field"><label>Subscription</label><select id="stockDuration"><option>1 Day</option><option>2 Days</option><option>3 Days</option><option>7 Days</option><option>14 Days</option><option>30 Days</option><option>Lifetime</option></select></div><div class="field"><label>Paste existing keys (one per line)</label><textarea id="stockInput" placeholder="Paste keys here, one per line"></textarea></div><button class="btn gold wide" onclick="addStock()">＋ Add Keys to Inventory</button></div><div class="panel"><h2>Inventory Overview</h2><div class="tablewrap"><table><thead><tr><th>Product</th><th>Duration</th><th>Available</th></tr></thead><tbody id="stockRows"></tbody></table></div></div></div></section>\n<section class="page" id="admin">\n<div class="panel" style="margin-bottom:12px"><h2>Admin account</h2>\n<div class="grid" style="margin:0">\n<div class="field"><label>Username</label><input id="accName" placeholder="Admin username"></div>\n<div class="field"><label>Current password (required)</label><input id="accCur" type="password" placeholder="Current password"></div>\n<div class="field"><label>New password (leave empty to keep)</label><input id="accNew" type="password" placeholder="New password"></div>\n</div>\n<button class="btn primary" onclick="saveAccount()">Save account</button>\n<div class="muted" id="accMsg" style="margin-top:8px"></div></div>\n<div class="grid"><div class="panel"><h2>Products</h2>\n<div class="field"><label>New product name</label><input id="newProdName" placeholder="e.g. Free Fire Pro"></div>\n<button class="btn primary wide" onclick="addProduct()">Add Product</button>\n<div class="tablewrap" style="margin-top:14px"><table><thead><tr><th>Product name (change and press Enter to rename)</th><th></th></tr></thead><tbody id="prodAdminRows"></tbody></table></div>\n</div>\n<div class="panel"><h2>Durations</h2>\n<div class="field"><label>Time length</label><div style="display:flex;gap:8px"><input id="newDurAmt" type="number" min="1" max="9999" value="1" style="flex:1"><select id="newDurUnit" style="flex:1"><option value="Hour">Hour(s)</option><option value="Day" selected>Day(s)</option><option value="Month">Month(s)</option><option value="Year">Year(s)</option><option value="Lifetime">Lifetime</option></select></div></div>\n<div class="field"><label>Price (coins)</label><input id="newDurPrice" type="number" min="0" value="0"></div>\n<button class="btn primary wide" onclick="addDuration()">Add Duration</button>\n<div class="tablewrap" style="margin-top:14px"><table><thead><tr><th>Amount</th><th>Unit</th><th>Price</th><th></th></tr></thead><tbody id="durAdminRows"></tbody></table></div>\n</div></div><div class="stats"><div class="stat"><small>Reseller accounts</small><strong id="resellerCount">0</strong></div><div class="stat"><small>Total reseller coins</small><strong id="resellerCoins">0</strong></div><div class="stat"><small>Available key stock</small><strong id="adminStockCount">0</strong></div></div><div class="grid"><div class="panel"><h2>＋ Create Reseller Login</h2><div class="field"><label>Reseller username</label><input id="newResellerName" placeholder="Enter username"></div><div class="field"><label>Temporary password</label><input id="newResellerPass" type="text" placeholder="Create password"></div><div class="field"><label>Starting coin balance</label><input id="newResellerCoins" type="number" min="0" value="0"></div><button class="btn primary wide" onclick="createReseller()">Create Reseller Login</button><div class="notice">The reseller can sign in using the username and password you create here.</div></div><div class="panel"><h2>Individual Reseller Pricing</h2><div class="field"><label>Select reseller</label><select id="priceReseller"><option value="">Select reseller</option></select></div><div class="field"><label>Product</label><select id="priceProduct"><option>Free Fire Panel</option><option>Free Fire Tool</option><option>Premium Access</option></select></div><div class="field"><label>Subscription</label><select id="priceDurationAdmin"><option>1 Day</option><option>2 Days</option><option>3 Days</option><option>7 Days</option><option>14 Days</option><option>30 Days</option><option>Lifetime</option></select></div><div class="field"><label>Price (coins)</label><input id="priceAmount" type="number" min="0" placeholder="Enter individual price"></div><button class="btn gold wide" onclick="saveIndividualPrice()">Save Reseller Price</button><div class="notice" id="priceList">Select a reseller to view their prices.</div></div><div class="panel"><h2>Manage Reseller Accounts</h2><div class="tablewrap"><table><thead><tr><th>Username</th><th>Coins</th><th>Action</th></tr></thead><tbody id="resellerRows"></tbody></table></div></div><div class="panel"><h2>Add / Remove Reseller Coins</h2><div class="field"><label>Select reseller</label><select id="coinReseller"><option value="">Select reseller</option></select></div><div class="field"><label>Coin amount</label><input id="coinAmount" type="number" min="1" placeholder="Amount"></div><div class="headright"><button class="btn primary" onclick="changeCoins(\'add\')">＋ Add Coins</button><button class="btn danger" onclick="changeCoins(\'remove\')">－ Remove Coins</button></div></div></div></section>\n<footer>SHADOWXCHEATZZ • RESELLER DASHBOARD</footer></div></div><div class="toast" id="toast"></div>\n<script>\nconst $=id=>document.getElementById(id);\nlet token=\'\', S=null, current=null;\nfunction safe(s){return String(s).replace(/[&<>"\']/g,c=>({\'&\':\'&amp;\',\'<\':\'&lt;\',\'>\':\'&gt;\',\'"\':\'&quot;\',"\'":\'&#39;\'}[c]))}\nfunction toast(s){const t=$(\'toast\');t.textContent=s;t.classList.add(\'show\');setTimeout(()=>t.classList.remove(\'show\'),2600)}\nasync function api(path,body,method){\n  const opts={method:method||(body!==undefined?\'POST\':\'GET\'),headers:{\'Content-Type\':\'application/json\',\'X-Token\':token}};\n  if(body!==undefined)opts.body=JSON.stringify(body);\n  let r;\n  try{r=await fetch(path,opts)}catch(e){return {ok:false,status:0,data:{error:\'Network error. Try again.\'}}}\n  let data={}; try{data=await r.json()}catch(e){}\n  return {ok:r.ok,status:r.status,data};\n}\nfunction showPage(id){\n  document.querySelectorAll(\'#nav button\').forEach(b=>b.classList.toggle(\'active\',b.dataset.page===id));\n  document.querySelectorAll(\'.page\').forEach(p=>p.classList.toggle(\'active\',p.id===id));\n}\ndocument.querySelectorAll(\'#nav button\').forEach(b=>b.addEventListener(\'click\',()=>showPage(b.dataset.page)));\n\n$(\'loginForm\').addEventListener(\'submit\',async e=>{\n  e.preventDefault();\n  const r=await api(\'/api/login\',{name:$(\'loginName\').value.trim(),pass:$(\'loginPass\').value});\n  if(!r.ok)return toast(r.data.error||\'Incorrect username or password.\');\n  token=r.data.token;current={role:r.data.role,name:r.data.name};\n  $(\'loginPass\').value=\'\';\n  const ls=$(\'loginScreen\');ls.classList.add(\'leaving\');\n  setTimeout(()=>{ls.style.display=\'none\';ls.classList.remove(\'leaving\');const app=$(\'app\');app.style.display=\'block\';app.classList.add(\'entering\');setTimeout(()=>app.classList.remove(\'entering\'),600)},340);\n  $(\'signedUser\').textContent=current.name;\n  $(\'myKeysSettingsBtn\').style.display=current.role===\'reseller\'?\'\':\'none\';\n  $(\'myKeysMenu\').classList.remove(\'open\');\n  document.querySelectorAll(\'.admin-only\').forEach(x=>x.style.display=current.role===\'admin\'?\'\':\'none\');\n  $(\'balancePill\').style.display=current.role===\'admin\'?\'none\':\'block\';\n  showPage(\'generator\');\n  await refresh();\n});\nasync function logout(){\n  await api(\'/api/logout\',{});\n  token=\'\';current=null;S=null;\n  $(\'myKeysMenu\').classList.remove(\'open\');\n  $(\'app\').style.display=\'none\';$(\'loginScreen\').style.display=\'grid\';$(\'loginPass\').value=\'\';\n}\nasync function refresh(){\n  const r=await api(\'/api/state\');\n  if(r.status===401){toast(\'Session ended. Please sign in again.\');return logout()}\n  if(!r.ok)return toast(r.data.error||\'Could not load data.\');\n  S=r.data;render();\n  if($(\'myKeysMenu\').classList.contains(\'open\'))renderMyKeysDropdown();\n}\n\nfunction priceFor(prices,product,duration){\n  const v=(prices||{})[product+\'|\'+duration];\n  return Number(v!==undefined?v:(S.defaults[duration]??0));\n}\nfunction updatePriceNotice(){\n  if(!S||!current)return;\n  const product=$(\'product\').value,duration=$(\'duration\').value;\n  $(\'priceNotice\').textContent=current.role===\'admin\'?\'Admin account — key assignment is disabled.\':\'Price per key: \'+priceFor(S.prices,product,duration)+\' coins\';\n}\n$(\'product\').addEventListener(\'change\',updatePriceNotice);\n$(\'duration\').addEventListener(\'change\',updatePriceNotice);\n\nasync function addStock(){\n  const keys=$(\'stockInput\').value.split(/\\r?\\n/).map(x=>x.trim()).filter(Boolean);\n  const r=await api(\'/api/stock\',{product:$(\'stockProduct\').value,duration:$(\'stockDuration\').value,keys});\n  if(!r.ok)return toast(r.data.error||\'Could not add keys.\');\n  $(\'stockInput\').value=\'\';toast(r.data.added+\' key(s) added.\');await refresh();\n}\nasync function assignKeys(){\n  if(current?.role!==\'reseller\')return toast(\'Only reseller accounts can assign keys.\');\n  const qty=Math.max(1,Math.min(20,Number($(\'quantity\').value)||1));\n  const r=await api(\'/api/assign\',{product:$(\'product\').value,duration:$(\'duration\').value,qty});\n  if(!r.ok)return toast(r.data.error||\'Could not assign keys.\');\n  const out=$(\'assignResult\');out.style.display=\'block\';\n  out.innerHTML=\'<b>Assigned keys</b><br>\'+r.data.keys.map(k=>\'<div style="padding:8px 0;overflow-wrap:anywhere">\'+safe(k)+\'</div>\').join(\'\')+\'<b>Coins deducted: \'+r.data.total+\'</b>\';\n  toast(r.data.keys.length+\' key(s) assigned.\');await refresh();\n}\n\nfunction toggleMyKeysMenu(force){\n  const menu=$(\'myKeysMenu\');\n  const open=typeof force===\'boolean\'?force:!menu.classList.contains(\'open\');\n  if(open)renderMyKeysDropdown();\n  menu.classList.toggle(\'open\',open);\n}\nfunction renderMyKeysDropdown(){\n  const list=$(\'myKeysDropdownList\'),keys=(S&&S.myKeys)||[];\n  if(!keys.length){list.innerHTML=\'<div class="mykeys-empty">No keys have been assigned to this login yet.</div>\';return}\n  list.innerHTML=keys.map((x,i)=>\'<div class="mykeys-row"><div><div class="mykeys-value">\'+safe(x.key)+\'</div><small class="muted">\'+safe(x.product)+\' · \'+safe(x.duration)+\'</small></div><div class="mykeys-actions"><button class="btn" type="button" onclick="copyOneMyKey(\'+i+\')">Copy</button></div></div>\').join(\'\');\n}\nasync function copyTextValue(value){\n  try{\n    if(navigator.clipboard&&window.isSecureContext){await navigator.clipboard.writeText(value);toast(\'Copied to clipboard.\')}\n    else{const a=document.createElement(\'textarea\');a.value=value;a.style.position=\'fixed\';a.style.opacity=\'0\';document.body.appendChild(a);a.select();const ok=document.execCommand(\'copy\');a.remove();toast(ok?\'Copied to clipboard.\':\'Copy unavailable — copy manually.\')}\n  }catch(e){toast(\'Copy unavailable — please copy manually.\')}\n}\nfunction copyOneMyKey(i){const x=((S&&S.myKeys)||[])[i];if(x)copyTextValue(x.key)}\nfunction copyAllMyKeys(){const keys=(S&&S.myKeys)||[];if(!keys.length)return toast(\'You have no assigned keys yet.\');copyTextValue(keys.map(x=>x.key).join(\'\\n\'))}\n$(\'myKeys\').addEventListener(\'click\',e=>{const b=e.target.closest(\'[data-copy]\');if(b&&S)copyTextValue(S.myKeys[+b.dataset.copy].key)});\n\nasync function createReseller(){\n  const name=$(\'newResellerName\').value.trim();\n  const r=await api(\'/api/resellers\',{name,pass:$(\'newResellerPass\').value,coins:$(\'newResellerCoins\').value});\n  if(!r.ok)return toast(r.data.error||\'Could not create reseller.\');\n  $(\'newResellerName\').value=\'\';$(\'newResellerPass\').value=\'\';$(\'newResellerCoins\').value=\'0\';\n  toast(\'Reseller login created: \'+name);await refresh();\n}\nasync function saveIndividualPrice(){\n  const reseller=$(\'priceReseller\').value;\n  const r=await api(\'/api/prices\',{reseller,product:$(\'priceProduct\').value,duration:$(\'priceDurationAdmin\').value,amount:$(\'priceAmount\').value});\n  if(!r.ok)return toast(r.data.error||\'Could not save price.\');\n  toast(\'Individual price saved for \'+reseller);await refresh();\n}\nfunction renderPriceList(){\n  if(!S||S.role!==\'admin\')return;\n  const r=(S.resellers||[]).find(x=>x.name===$(\'priceReseller\').value),el=$(\'priceList\');\n  if(!r){el.textContent=\'Select a reseller to view their prices.\';return}\n  el.innerHTML=\'<b>\'+safe(r.name)+\' — individual prices</b><br>\'+S.products.map(p=>\'<div style="margin-top:9px"><b>\'+safe(p)+\'</b><br>\'+S.durations.map(d=>safe(d)+\': \'+priceFor(r.prices,p,d)+\' coins\'+(r.prices[p+\'|\'+d]!==undefined?\' (custom)\':\' (default)\')).join(\' · \')+\'</div>\').join(\'\');\n}\n$(\'priceReseller\').addEventListener(\'change\',renderPriceList);\n\nasync function changeCoins(mode){\n  const reseller=$(\'coinReseller\').value,amount=$(\'coinAmount\').value;\n  const r=await api(\'/api/coins\',{reseller,amount,mode});\n  if(!r.ok)return toast(r.data.error||\'Could not update balance.\');\n  $(\'coinAmount\').value=\'\';toast(\'Reseller balance updated.\');await refresh();\n}\nfunction deleteResellerByIndex(i){const x=S.resellers[i];if(x)deleteReseller(x.name)}\nasync function deleteReseller(name){\n  if(!confirm(\'Delete reseller \'+name+\'?\'))return;\n  const r=await api(\'/api/resellers/\'+encodeURIComponent(name),undefined,\'DELETE\');\n  if(!r.ok)return toast(r.data.error||\'Could not delete.\');\n  toast(\'Reseller deleted.\');await refresh();\n}\n\nfunction fillSelects(){\n  const prodOpts=S.products.map(p=>\'<option>\'+safe(p)+\'</option>\').join(\'\');\n  const durOpts=S.durations.map(d=>\'<option>\'+safe(d)+\'</option>\').join(\'\');\n  [\'product\',\'stockProduct\',\'priceProduct\'].forEach(id=>{const el=$(id),v=el.value;el.innerHTML=prodOpts;if(S.products.includes(v))el.value=v});\n  [\'duration\',\'stockDuration\',\'priceDurationAdmin\'].forEach(id=>{const el=$(id),v=el.value;el.innerHTML=durOpts;if(S.durations.includes(v))el.value=v});\n}\nconst UNIT_LABELS={Hour:\'Hour(s)\',Day:\'Day(s)\',Month:\'Month(s)\',Year:\'Year(s)\',Lifetime:\'Lifetime\'};\nfunction unitOptions(sel){return (S.units||[]).map(u=>\'<option value="\'+u+\'"\'+(u===sel?\' selected\':\'\')+\'>\'+UNIT_LABELS[u]+\'</option>\').join(\'\')}\nfunction renderCatalog(){\n  if(!S||S.role!==\'admin\')return;\n  $(\'prodAdminRows\').innerHTML=S.products.map(p=>\'<tr><td><input value="\'+safe(p)+\'" data-pren="\'+safe(p)+\'"></td><td><button class="btn danger" data-pdel="\'+safe(p)+\'">Delete</button></td></tr>\').join(\'\')\n    ||\'<tr><td colspan="2" class="empty">No products yet.</td></tr>\';\n  $(\'durAdminRows\').innerHTML=S.durationDetails.map(d=>\'<tr>\'+\n    \'<td><input type="number" min="1" value="\'+(d.unit===\'Lifetime\'?1:d.amount)+\'" data-df="amount" style="width:80px"\'+(d.unit===\'Lifetime\'?\' disabled\':\'\')+\'></td>\'+\n    \'<td><select data-df="unit">\'+unitOptions(d.unit)+\'</select></td>\'+\n    \'<td><input type="number" min="0" value="\'+d.price+\'" data-df="price" style="width:110px"></td>\'+\n    \'<td><button class="btn" data-dsave="\'+safe(d.label)+\'">Save</button> <button class="btn danger" data-ddel="\'+safe(d.label)+\'">Delete</button></td></tr>\').join(\'\')\n    ||\'<tr><td colspan="4" class="empty">No durations yet.</td></tr>\';\n}\nasync function addProduct(){\n  const r=await api(\'/api/products\',{name:$(\'newProdName\').value.trim()});\n  if(!r.ok)return toast(r.data.error||\'Could not add product.\');\n  $(\'newProdName\').value=\'\';toast(\'Product added.\');await refresh();\n}\nasync function addDuration(){\n  const r=await api(\'/api/durations\',{amount:$(\'newDurAmt\').value,unit:$(\'newDurUnit\').value,price:$(\'newDurPrice\').value});\n  if(!r.ok)return toast(r.data.error||\'Could not add duration.\');\n  toast(\'Duration added.\');await refresh();\n}\n$(\'prodAdminRows\').addEventListener(\'change\',async e=>{\n  const old=e.target.dataset.pren;if(!old)return;\n  const name=e.target.value.trim();\n  const r=await api(\'/api/products/\'+encodeURIComponent(old),{name},\'PUT\');\n  if(!r.ok){toast(r.data.error||\'Could not rename.\');return refresh()}\n  toast(\'Product renamed.\');await refresh();\n});\n$(\'prodAdminRows\').addEventListener(\'click\',async e=>{\n  const name=e.target.dataset.pdel;if(!name)return;\n  if(!confirm(\'Delete product "\'+name+\'"? Its keys in stock will be removed. Past sales are kept.\'))return;\n  const r=await api(\'/api/products/\'+encodeURIComponent(name),undefined,\'DELETE\');\n  if(!r.ok)return toast(r.data.error||\'Could not delete.\');\n  toast(\'Product deleted.\');await refresh();\n});\n$(\'durAdminRows\').addEventListener(\'click\',async e=>{\n  const save=e.target.dataset.dsave,del=e.target.dataset.ddel;\n  if(save){\n    const row=e.target.closest(\'tr\');\n    const body={amount:row.querySelector(\'[data-df="amount"]\').value,unit:row.querySelector(\'[data-df="unit"]\').value,price:row.querySelector(\'[data-df="price"]\').value};\n    const r=await api(\'/api/durations/\'+encodeURIComponent(save),body,\'PUT\');\n    if(!r.ok)return toast(r.data.error||\'Could not save.\');\n    toast(\'Duration saved.\');return refresh();\n  }\n  if(del){\n    if(!confirm(\'Delete duration "\'+del+\'"?\'))return;\n    const r=await api(\'/api/durations/\'+encodeURIComponent(del),undefined,\'DELETE\');\n    if(!r.ok)return toast(r.data.error||\'Could not delete.\');\n    toast(\'Duration deleted.\');return refresh();\n  }\n});\n\nfunction render(){\n  if(!S||!current)return;\n  fillSelects();\n  const isAdmin=S.role===\'admin\';\n  $(\'balance\').textContent=isAdmin?0:S.coins;\n  $(\'resellerBalance\').textContent=isAdmin?\'—\':S.coins;\n  $(\'myKeyCount\').textContent=isAdmin?0:S.myKeys.length;\n  $(\'myKeys\').innerHTML=S.myKeys.length\n    ?S.myKeys.map((x,i)=>\'<tr><td>\'+safe(x.product)+\'</td><td>\'+safe(x.duration)+\'</td><td class="mono">\'+safe(x.key)+\'</td><td>\'+safe(x.owner||\'—\')+\'</td><td><button class="btn" type="button" data-copy="\'+i+\'">Copy</button></td></tr>\').join(\'\')\n    :\'<tr><td colspan="5" class="empty">No keys assigned yet.</td></tr>\';\n  if(isAdmin){\n    $(\'totalStock\').textContent=S.inventoryTotal+S.assignedTotal;\n    $(\'assignedStock\').textContent=S.assignedTotal;\n    $(\'availableStock\').textContent=S.inventoryTotal;\n    $(\'stockRows\').innerHTML=S.inventory.length\n      ?S.inventory.map(g=>\'<tr><td>\'+safe(g.product)+\'</td><td>\'+safe(g.duration)+\'</td><td>\'+g.count+\'</td></tr>\').join(\'\')\n      :\'<tr><td colspan="3" class="empty">No inventory added.</td></tr>\';\n    $(\'resellerCount\').textContent=S.resellers.length;\n    $(\'resellerCoins\').textContent=S.resellers.reduce((a,x)=>a+(Number(x.coins)||0),0);\n    $(\'adminStockCount\').textContent=S.inventoryTotal;\n    const opts=\'<option value="">Select reseller</option>\'+S.resellers.map(x=>\'<option value="\'+safe(x.name)+\'">\'+safe(x.name)+\'</option>\').join(\'\');\n    $(\'coinReseller\').innerHTML=opts;\n    const old=$(\'priceReseller\').value;\n    $(\'priceReseller\').innerHTML=opts;$(\'priceReseller\').value=old;\n    $(\'resellerRows\').innerHTML=S.resellers.length\n      ?S.resellers.map((x,i)=>\'<tr><td>\'+safe(x.name)+\'</td><td>\'+x.coins+\'</td><td><button class="btn danger" onclick="deleteResellerByIndex(\'+i+\')">Delete</button></td></tr>\').join(\'\')\n      :\'<tr><td colspan="3" class="empty">No reseller accounts created.</td></tr>\';\n  }\n  renderCatalog();\n  updatePriceNotice();renderPriceList();\n}\n\nroute_initial();\nfunction route_initial(){$(\'loginScreen\').style.display=\'grid\';$(\'app\').style.display=\'none\'}\n\ndocument.addEventListener(\'click\',e=>{\n  const b=e.target.closest(\'button,.btn\');if(!b||b.disabled)return;\n  const r=b.getBoundingClientRect(),d=Math.max(r.width,r.height);\n  const s=document.createElement(\'span\');s.className=\'ripple\';\n  s.style.width=s.style.height=d+\'px\';\n  s.style.left=(e.clientX-r.left-d/2)+\'px\';s.style.top=(e.clientY-r.top-d/2)+\'px\';\n  b.appendChild(s);setTimeout(()=>s.remove(),650);\n});\nasync function saveAccount(){\n  const r=await api(\'/api/account\',{currentPass:$(\'accCur\').value,newName:$(\'accName\').value.trim(),newPass:$(\'accNew\').value});\n  if(!r.ok)return $(\'accMsg\').textContent=r.data.error||\'Could not save.\';\n  current.name=r.data.name;$(\'signedUser\').textContent=r.data.name;\n  $(\'accCur\').value=\'\';$(\'accNew\').value=\'\';$(\'accMsg\').textContent=\'Saved.\';\n  toast(\'Account updated.\');\n}\n\n</script></body></html>\n'

def tx():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return closing(c)

def init_db():
    with tx() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY, pass TEXT, role TEXT, coins INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS prices(reseller TEXT, product TEXT, duration TEXT, amount INTEGER,
            PRIMARY KEY(reseller, product, duration));
        CREATE TABLE IF NOT EXISTS inventory(id TEXT PRIMARY KEY, product TEXT, duration TEXT, key TEXT);
        CREATE TABLE IF NOT EXISTS assigned(id TEXT PRIMARY KEY, product TEXT, duration TEXT, key TEXT,
            owner TEXT, date TEXT);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, name TEXT);
        CREATE TABLE IF NOT EXISTS products(name TEXT PRIMARY KEY, pos INTEGER);
        CREATE TABLE IF NOT EXISTS durations(label TEXT PRIMARY KEY, amount INTEGER, unit TEXT,
            price INTEGER, pos INTEGER);
        """)
        if not c.execute('SELECT 1 FROM products').fetchone():
            for i, p in enumerate(SEED_PRODUCTS):
                c.execute('INSERT INTO products VALUES(?,?)', (p, i))
        if not c.execute('SELECT 1 FROM durations').fetchone():
            for i, (label, amt, unit, price) in enumerate(SEED_DURATIONS):
                c.execute('INSERT INTO durations VALUES(?,?,?,?,?)', (label, amt, unit, price, i))
        if not c.execute("SELECT 1 FROM users WHERE role = 'admin'").fetchone():
            admin_user = os.environ.get('ADMIN_USER', '').strip() or DEFAULT_ADMIN_USER
            env_pass = os.environ.get('ADMIN_PASS', '')
            admin_hash = generate_password_hash(env_pass) if env_pass else DEFAULT_ADMIN_PASS_HASH
            c.execute('INSERT INTO users VALUES(?,?,?,?)', (admin_user, admin_hash, 'admin', 0))
        c.commit()

init_db()

def body():
    return request.get_json(silent=True) or {}

def current_user():
    t = request.headers.get('X-Token', '')
    if not t:
        return None
    with tx() as c:
        return c.execute('SELECT u.name, u.role FROM sessions s JOIN users u ON u.name = s.name '
                         'WHERE s.token = ?', (t,)).fetchone()

def need(role=None):
    u = current_user()
    if not u:
        return None, (jsonify({'error': 'Please sign in again.'}), 401)
    if role and u['role'] != role:
        return None, (jsonify({'error': 'Not allowed.'}), 403)
    return u, None

def price_for(c, reseller, product, duration):
    r = c.execute('SELECT amount FROM prices WHERE reseller=? AND product=? AND duration=?',
                  (reseller, product, duration)).fetchone()
    if r:
        return r['amount']
    d = c.execute('SELECT price FROM durations WHERE label = ?', (duration,)).fetchone()
    return d['price'] if d else 0

def catalog(c):
    products = [r['name'] for r in c.execute('SELECT name FROM products ORDER BY pos, name')]
    details = [dict(r) for r in c.execute('SELECT label, amount, unit, price FROM durations ORDER BY pos, rowid')]
    return products, details

def valid_pair(c, product, duration):
    return (c.execute('SELECT 1 FROM products WHERE name = ?', (product,)).fetchone() is not None
            and c.execute('SELECT 1 FROM durations WHERE label = ?', (duration,)).fetchone() is not None)

def build_label(amount, unit):
    if unit not in UNITS:
        raise ValueError('bad unit')
    if unit == 'Lifetime':
        return 'Lifetime', 0
    n = int(amount)
    if n < 1 or n > 9999:
        raise ValueError('bad amount')
    return f"{n} {unit}" + ('' if n == 1 else 's'), n


def price_map(c, reseller):
    return {f"{p['product']}|{p['duration']}": p['amount'] for p in
            c.execute('SELECT product, duration, amount FROM prices WHERE reseller=?', (reseller,))}

@app.route('/')
def index():
    html = INDEX_HTML
    if html is None:
        with open(os.path.join(BASE, 'index.html'), encoding='utf-8') as f:
            html = f.read()
    return Response(html, mimetype='text/html')

@app.route('/api/login', methods=['POST'])
def login():
    d = body()
    name = (d.get('name') or '').strip()
    pw = d.get('pass') or ''
    with tx() as c:
        u = c.execute('SELECT * FROM users WHERE lower(name) = lower(?)', (name,)).fetchone()
        if not u or not check_password_hash(u['pass'], pw):
            return jsonify({'error': 'Incorrect username or password.'}), 401
        token = secrets.token_urlsafe(24)
        c.execute('INSERT INTO sessions VALUES(?,?)', (token, u['name']))
        c.commit()
    return jsonify({'token': token, 'name': u['name'], 'role': u['role']})

@app.route('/api/logout', methods=['POST'])
def logout():
    with tx() as c:
        c.execute('DELETE FROM sessions WHERE token = ?', (request.headers.get('X-Token', ''),))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/state')
def state():
    u, err = need()
    if err:
        return err
    with tx() as c:
        me = c.execute('SELECT * FROM users WHERE name = ?', (u['name'],)).fetchone()
        products, details = catalog(c)
        out = {'name': me['name'], 'role': me['role'], 'coins': me['coins'],
               'defaults': {d['label']: d['price'] for d in details}, 'products': products,
               'durations': [d['label'] for d in details], 'durationDetails': details, 'units': UNITS}
        if me['role'] == 'reseller':
            out['prices'] = price_map(c, me['name'])
            out['myKeys'] = [dict(r) for r in c.execute(
                'SELECT product, duration, key, owner, date FROM assigned WHERE owner = ? ORDER BY rowid DESC',
                (me['name'],))]
        else:
            out['myKeys'] = [dict(r) for r in c.execute(
                'SELECT product, duration, key, owner, date FROM assigned ORDER BY rowid DESC')]
            out['inventory'] = [dict(r) for r in c.execute(
                'SELECT product, duration, COUNT(*) AS count FROM inventory GROUP BY product, duration')]
            out['inventoryTotal'] = c.execute('SELECT COUNT(*) n FROM inventory').fetchone()['n']
            out['assignedTotal'] = c.execute('SELECT COUNT(*) n FROM assigned').fetchone()['n']
            out['resellers'] = [{'name': r['name'], 'coins': r['coins'], 'prices': price_map(c, r['name'])}
                                for r in c.execute("SELECT name, coins FROM users WHERE role='reseller' ORDER BY rowid")]
    return jsonify(out)

@app.route('/api/stock', methods=['POST'])
def add_stock():
    u, err = need('admin')
    if err:
        return err
    d = body()
    with tx() as c:
        if not valid_pair(c, d.get('product'), d.get('duration')):
            return jsonify({'error': 'Choose a valid product and duration.'}), 400
    lines = [k.strip() for k in (d.get('keys') or []) if k and str(k).strip()]
    if not lines:
        return jsonify({'error': 'Paste at least one existing key.'}), 400
    added = 0
    with tx() as c:
        seen = {r['key'].lower() for r in c.execute('SELECT key FROM inventory')}
        seen |= {r['key'].lower() for r in c.execute('SELECT key FROM assigned')}
        for key in lines:
            if key.lower() in seen:
                continue
            seen.add(key.lower())
            c.execute('INSERT INTO inventory VALUES(?,?,?,?)',
                      (uuid.uuid4().hex, d['product'], d['duration'], key))
            added += 1
        c.commit()
    return jsonify({'added': added})

@app.route('/api/assign', methods=['POST'])
def assign():
    u, err = need('reseller')
    if err:
        return err
    d = body()
    product, duration = d.get('product'), d.get('duration')
    try:
        qty = max(1, min(20, int(d.get('qty') or 1)))
    except (TypeError, ValueError):
        qty = 1
    with tx() as c:
        if not valid_pair(c, product, duration):
            return jsonify({'error': 'Choose a valid product and duration.'}), 400
        me = c.execute('SELECT * FROM users WHERE name = ?', (u['name'],)).fetchone()
        price = price_for(c, me['name'], product, duration)
        avail = c.execute('SELECT * FROM inventory WHERE product=? AND duration=? ORDER BY rowid',
                          (product, duration)).fetchall()
        if len(avail) < qty:
            return jsonify({'error': f'Not enough matching keys in stock. Available: {len(avail)}'}), 400
        total = price * qty
        if me['coins'] < total:
            return jsonify({'error': f'Insufficient coins. Required: {total}'}), 400
        now = datetime.now().strftime('%Y-%m-%d %H:%M')
        out = []
        for row in avail[:qty]:
            c.execute('INSERT INTO assigned VALUES(?,?,?,?,?,?)',
                      (uuid.uuid4().hex, row['product'], row['duration'], row['key'], me['name'], now))
            c.execute('DELETE FROM inventory WHERE id = ?', (row['id'],))
            out.append(row['key'])
        c.execute('UPDATE users SET coins = coins - ? WHERE name = ?', (total, me['name']))
        c.commit()
    return jsonify({'keys': out, 'total': total})

@app.route('/api/resellers', methods=['POST'])
def create_reseller():
    u, err = need('admin')
    if err:
        return err
    d = body()
    name = (d.get('name') or '').strip()
    pw = d.get('pass') or ''
    try:
        coins = max(0, int(float(d.get('coins') or 0)))
    except (TypeError, ValueError):
        coins = 0
    if not name or not pw:
        return jsonify({'error': 'Enter username and password.'}), 400
    with tx() as c:
        if c.execute('SELECT 1 FROM users WHERE lower(name) = lower(?)', (name,)).fetchone():
            return jsonify({'error': 'Username already exists.'}), 400
        c.execute('INSERT INTO users VALUES(?,?,?,?)', (name, generate_password_hash(pw), 'reseller', coins))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/resellers/<path:name>', methods=['DELETE'])
def delete_reseller(name):
    u, err = need('admin')
    if err:
        return err
    with tx() as c:
        if not c.execute("SELECT 1 FROM users WHERE name = ? AND role = 'reseller'", (name,)).fetchone():
            return jsonify({'error': 'Reseller not found.'}), 404
        c.execute('DELETE FROM users WHERE name = ?', (name,))
        c.execute('DELETE FROM prices WHERE reseller = ?', (name,))
        c.execute('DELETE FROM assigned WHERE owner = ?', (name,))
        c.execute('DELETE FROM sessions WHERE name = ?', (name,))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/prices', methods=['POST'])
def set_price():
    u, err = need('admin')
    if err:
        return err
    d = body()
    try:
        amount = int(float(d.get('amount')))
    except (TypeError, ValueError):
        return jsonify({'error': 'Enter a valid price.'}), 400
    if amount < 0:
        return jsonify({'error': 'Enter a valid price.'}), 400
    with tx() as c:
        if not valid_pair(c, d.get('product'), d.get('duration')):
            return jsonify({'error': 'Choose a valid product and duration.'}), 400
        if not c.execute("SELECT 1 FROM users WHERE name = ? AND role = 'reseller'", (d.get('reseller'),)).fetchone():
            return jsonify({'error': 'Select a reseller.'}), 400
        c.execute('INSERT OR REPLACE INTO prices VALUES(?,?,?,?)',
                  (d['reseller'], d['product'], d['duration'], amount))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/coins', methods=['POST'])
def change_coins():
    u, err = need('admin')
    if err:
        return err
    d = body()
    try:
        amount = int(float(d.get('amount')))
    except (TypeError, ValueError):
        amount = 0
    if amount <= 0:
        return jsonify({'error': 'Select a reseller and enter a valid amount.'}), 400
    mode = d.get('mode')
    with tx() as c:
        r = c.execute("SELECT * FROM users WHERE name = ? AND role = 'reseller'", (d.get('reseller'),)).fetchone()
        if not r:
            return jsonify({'error': 'Select a reseller and enter a valid amount.'}), 400
        if mode == 'remove' and r['coins'] < amount:
            return jsonify({'error': 'Insufficient reseller balance.'}), 400
        delta = amount if mode == 'add' else -amount
        c.execute('UPDATE users SET coins = coins + ? WHERE name = ?', (delta, r['name']))
        c.commit()
    return jsonify({'ok': True})


@app.route('/api/products', methods=['POST'])
def add_product():
    u, err = need('admin')
    if err:
        return err
    name = (body().get('name') or '').strip()[:60]
    if not name:
        return jsonify({'error': 'Type a product name.'}), 400
    with tx() as c:
        if c.execute('SELECT 1 FROM products WHERE lower(name) = lower(?)', (name,)).fetchone():
            return jsonify({'error': 'This product already exists.'}), 400
        pos = c.execute('SELECT COALESCE(MAX(pos), -1) + 1 AS p FROM products').fetchone()['p']
        c.execute('INSERT INTO products VALUES(?,?)', (name, pos))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/products/<path:old>', methods=['PUT', 'DELETE'])
def product_one(old):
    u, err = need('admin')
    if err:
        return err
    with tx() as c:
        if not c.execute('SELECT 1 FROM products WHERE name = ?', (old,)).fetchone():
            return jsonify({'error': 'Product not found.'}), 404
        if request.method == 'DELETE':
            c.execute('DELETE FROM inventory WHERE product = ?', (old,))
            c.execute('DELETE FROM prices WHERE product = ?', (old,))
            c.execute('DELETE FROM products WHERE name = ?', (old,))
        else:
            new = (body().get('name') or '').strip()[:60]
            if not new:
                return jsonify({'error': 'Type a product name.'}), 400
            if new != old and c.execute('SELECT 1 FROM products WHERE lower(name) = lower(?)', (new,)).fetchone():
                return jsonify({'error': 'This product already exists.'}), 400
            c.execute('UPDATE products SET name = ? WHERE name = ?', (new, old))
            c.execute('UPDATE inventory SET product = ? WHERE product = ?', (new, old))
            c.execute('UPDATE assigned SET product = ? WHERE product = ?', (new, old))
            c.execute('UPDATE prices SET product = ? WHERE product = ?', (new, old))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/durations', methods=['POST'])
def add_duration():
    u, err = need('admin')
    if err:
        return err
    d = body()
    try:
        label, amt = build_label(d.get('amount') or 1, d.get('unit'))
        price = max(0, int(float(d.get('price') or 0)))
    except (TypeError, ValueError):
        return jsonify({'error': 'Enter a valid time and price.'}), 400
    with tx() as c:
        if c.execute('SELECT 1 FROM durations WHERE label = ?', (label,)).fetchone():
            return jsonify({'error': 'This duration already exists.'}), 400
        pos = c.execute('SELECT COALESCE(MAX(pos), -1) + 1 AS p FROM durations').fetchone()['p']
        c.execute('INSERT INTO durations VALUES(?,?,?,?,?)', (label, amt, d['unit'], price, pos))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/durations/<path:old>', methods=['PUT', 'DELETE'])
def duration_one(old):
    u, err = need('admin')
    if err:
        return err
    with tx() as c:
        if not c.execute('SELECT 1 FROM durations WHERE label = ?', (old,)).fetchone():
            return jsonify({'error': 'Duration not found.'}), 404
        if request.method == 'DELETE':
            if c.execute('SELECT 1 FROM inventory WHERE duration = ?', (old,)).fetchone():
                return jsonify({'error': 'Remove this duration\'s keys from stock first.'}), 400
            c.execute('DELETE FROM prices WHERE duration = ?', (old,))
            c.execute('DELETE FROM durations WHERE label = ?', (old,))
        else:
            d = body()
            try:
                label, amt = build_label(d.get('amount') or 1, d.get('unit'))
                price = max(0, int(float(d.get('price') or 0)))
            except (TypeError, ValueError):
                return jsonify({'error': 'Enter a valid time and price.'}), 400
            if label != old and c.execute('SELECT 1 FROM durations WHERE label = ?', (label,)).fetchone():
                return jsonify({'error': 'This duration already exists.'}), 400
            c.execute('UPDATE durations SET label=?, amount=?, unit=?, price=? WHERE label = ?',
                      (label, amt, d['unit'], price, old))
            if label != old:
                c.execute('UPDATE inventory SET duration = ? WHERE duration = ?', (label, old))
                c.execute('UPDATE assigned SET duration = ? WHERE duration = ?', (label, old))
                c.execute('UPDATE prices SET duration = ? WHERE duration = ?', (label, old))
        c.commit()
    return jsonify({'ok': True})


@app.route('/api/account', methods=['POST'])
def change_account():
    u, err = need('admin')
    if err:
        return err
    d = body()
    with tx() as c:
        me = c.execute('SELECT * FROM users WHERE name = ?', (u['name'],)).fetchone()
        if not check_password_hash(me['pass'], d.get('currentPass') or ''):
            return jsonify({'error': 'Current password is wrong.'}), 400
        new_name = (d.get('newName') or '').strip() or me['name']
        if len(new_name) > 60:
            return jsonify({'error': 'Username is too long.'}), 400
        if new_name.lower() != me['name'].lower() and \
                c.execute('SELECT 1 FROM users WHERE lower(name) = lower(?)', (new_name,)).fetchone():
            return jsonify({'error': 'That username is taken.'}), 400
        new_pass = d.get('newPass') or ''
        if new_pass and len(new_pass) < 6:
            return jsonify({'error': 'New password must be at least 6 characters.'}), 400
        pw_hash = generate_password_hash(new_pass) if new_pass else me['pass']
        c.execute('UPDATE users SET name = ?, pass = ? WHERE name = ?', (new_name, pw_hash, me['name']))
        c.execute('UPDATE sessions SET name = ? WHERE name = ?', (new_name, me['name']))
        c.commit()
    return jsonify({'ok': True, 'name': new_name})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
