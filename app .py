import os, uuid, sqlite3, secrets, time, json
from contextlib import closing
from datetime import datetime
from flask import Flask, request, jsonify, Response
from werkzeug.security import generate_password_hash, check_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get('DB_PATH', os.path.join(BASE, 'dashboard.db'))
SESSION_SECONDS = 2 * 60 * 60
app = Flask(__name__)

UNITS = ['Hour', 'Day', 'Month', 'Year', 'Lifetime']
DEFAULT_ADMIN_USER = '-@ShadowXcheatZz'
DEFAULT_ADMIN_PASS_HASH = 'scrypt:32768:8:1$ytqB0bcD1xPR0h7B$e3a7b965a93336ad98c1cd807ee87e7d4849b26a3b9ed9c71edabf4c36bd746b820030bed5216cb371ffd6e05ef39d18f105016ccd2f05c8c104683d31b7ac14'

INDEX_HTML = '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<title>ShadowXcheatZz | Reseller Portal</title>\n<style>\n:root{--bg:#0a0614;--panel:#120b22;--line:#2a1c4a;--txt:#ece8ff;--mut:#8f84b4;--acc:#8b5cf6;--acc2:#6d28d9;--red:#ff3b5c;--ok:#22c55e;--ease:cubic-bezier(.2,.8,.2,1)}\n*{box-sizing:border-box}\nhtml,body{margin:0;background:radial-gradient(ellipse at 50% -10%,#24124a 0%,var(--bg) 55%) fixed;color:var(--txt);font-family:Roboto,"Segoe UI",system-ui,-apple-system,sans-serif;font-size:14px;line-height:1.45;min-height:100%}\n.hidden{display:none!important}\nh1{font-size:18px;margin:0;font-weight:700}\nh2{font-size:15px;margin:0 0 12px;font-weight:600}\n.eyebrow{font-size:10px;letter-spacing:2px;color:var(--mut);text-transform:uppercase}\n.muted{color:var(--mut);font-size:12px}\n.mono{font-family:ui-monospace,Consolas,monospace;font-size:13px;word-break:break-all}\n.empty{text-align:center;color:var(--mut);padding:14px}\n\n/* login */\n.login-screen{position:fixed;inset:0;display:grid;place-items:center;padding:18px;z-index:20;transition:opacity .35s var(--ease)}\n.login-screen.leaving{opacity:0;transform:scale(.98)}\n.login-card{width:100%;max-width:340px;background:linear-gradient(180deg,#170e2e,#0e0820);border:1px solid var(--line);border-radius:18px;padding:26px 22px;box-shadow:0 0 40px rgba(139,92,246,.18);animation:cardIn .6s var(--ease)}\n.login-card .field{margin-top:12px}\n.login-hint{text-align:center;margin-top:16px;font-size:12px;color:#fff;font-weight:600}\n@keyframes cardIn{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}\n\n/* app shell */\n.app{min-height:100vh}\n.app.entering{animation:appIn .55s var(--ease)}\n@keyframes appIn{from{opacity:0;transform:translateY(16px) scale(.99)}to{opacity:1;transform:none}}\n.wrap{max-width:1000px;margin:0 auto;padding:12px 14px 40px}\nheader{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;padding:10px 0 14px;border-bottom:1px solid var(--line);margin-bottom:12px}\n.brand{font-size:16px;font-weight:700}\n.brand span{color:var(--acc)}\n.headright{display:flex;align-items:center;gap:8px;flex-wrap:wrap}\n.pill{font-size:12px;border:1px solid var(--line);background:#0c0719;border-radius:999px;padding:6px 12px;color:var(--mut)}\n.pill b{color:var(--txt)}\nfooter{text-align:center;color:#5b5080;font-size:11px;letter-spacing:1.5px;margin-top:24px}\n\n/* nav */\n#nav{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:14px}\n#nav button{font:inherit;font-size:12px;font-weight:600;letter-spacing:.5px;padding:8px 13px;border-radius:10px;border:1px solid var(--line);background:#0c0719;color:var(--mut);cursor:pointer}\n#nav button.active{background:linear-gradient(135deg,var(--acc),var(--acc2));border-color:transparent;color:#fff;box-shadow:0 6px 18px rgba(139,92,246,.35)}\n#nav button:hover:not(.active){color:var(--txt);border-color:#3d2a66}\n\n/* pages + panels */\n.page{display:none}\n.page.active{display:block;animation:pageIn .45s var(--ease)}\n@keyframes pageIn{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}\n.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:12px}\n.panel{background:linear-gradient(180deg,#140c26,#0d0719);border:1px solid var(--line);border-radius:16px;padding:16px;margin-bottom:12px;transition:transform .3s var(--ease),box-shadow .3s var(--ease),border-color .3s}\n.panel:hover{border-color:#3d2a66;box-shadow:0 12px 28px rgba(0,0,0,.4)}\n.grid .panel{margin-bottom:0}\n.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:12px}\n.stat{background:#0d0719;border:1px solid var(--line);border-radius:14px;padding:12px}\n.stat small{display:block;color:var(--mut);font-size:11px;text-transform:uppercase;letter-spacing:1px}\n.stat strong{display:block;font-size:20px;margin-top:4px;color:#fff}\n.notice{background:#0c0719;border:1px dashed #3d2a66;border-radius:12px;padding:10px 12px;font-size:12px;color:var(--mut);margin:10px 0}\n\n/* forms */\n.field{margin-bottom:10px}\n.field label{display:block;font-size:12px;color:var(--mut);margin-bottom:5px}\ninput,select,textarea{width:100%;font:inherit;font-size:14px;color:var(--txt);background:#05030b;border:1px solid var(--line);border-radius:10px;padding:10px 12px;outline:none;transition:border-color .25s,box-shadow .25s}\ninput:focus,select:focus,textarea:focus{border-color:var(--acc);box-shadow:0 0 0 3px rgba(139,92,246,.2)}\ntextarea{min-height:90px;font-family:ui-monospace,Consolas,monospace;font-size:13px}\n\n/* buttons */\n.btn{position:relative;overflow:hidden;font:inherit;font-size:13px;font-weight:600;padding:9px 14px;border-radius:10px;border:1px solid var(--line);background:#0c0719;color:var(--txt);cursor:pointer;transition:transform .18s var(--ease),box-shadow .25s var(--ease),filter .25s}\n.btn:hover{transform:translateY(-1px);filter:brightness(1.1)}\n.btn:active{transform:scale(.97)}\n.btn.primary{background:linear-gradient(135deg,var(--acc),var(--acc2));border-color:transparent;color:#fff;box-shadow:0 8px 20px rgba(139,92,246,.3)}\n.btn.primary:hover{box-shadow:0 10px 26px rgba(139,92,246,.45)}\n.btn.wide{display:block;width:100%;margin-top:8px}\n.btn.danger{border-color:#5a1a2a;color:#ff8ea0;background:#1a0a12}\n.btn.danger:hover{background:var(--red);color:#fff;border-color:transparent}\n.btn.gold{border-color:#4a3a10;color:#fbd46a}\n.ripple{position:absolute;border-radius:50%;background:rgba(255,255,255,.35);transform:scale(0);animation:rip .6s ease-out forwards;pointer-events:none}\n@keyframes rip{to{transform:scale(2.6);opacity:0}}\n\n/* tables */\n.tablewrap{overflow-x:auto}\ntable{width:100%;border-collapse:collapse;font-size:13px}\nth{text-align:left;font-size:11px;font-weight:600;color:var(--mut);text-transform:uppercase;letter-spacing:.8px;padding:8px 6px;border-bottom:1px solid var(--line)}\ntd{padding:9px 6px;border-bottom:1px solid #1d1338;vertical-align:middle;word-break:break-word}\ntbody tr{animation:rowIn .4s var(--ease) both}\n@keyframes rowIn{from{opacity:0;transform:translateX(-6px)}to{opacity:1;transform:none}}\n\n/* my keys dropdown */\n.mykeys-menu{display:none;background:#0c0719;border:1px solid var(--line);border-radius:14px;padding:12px;margin-bottom:12px;box-shadow:0 14px 32px rgba(0,0,0,.4)}\n.mykeys-menu.open{display:block;animation:pageIn .3s var(--ease)}\n.mykeys-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px}\n.mykeys-actions{display:flex;gap:6px;flex-wrap:wrap}\n.mykeys-row{display:flex;justify-content:space-between;gap:10px;align-items:center;padding:9px 0;border-bottom:1px solid #1d1338}\n.mykeys-value{font-family:ui-monospace,Consolas,monospace;font-size:13px;word-break:break-all}\n.mykeys-empty{color:var(--mut);font-size:12px;padding:6px 0}\n\n/* toast */\n.toast{position:fixed;left:50%;bottom:18px;transform:translate(-50%,24px);opacity:0;background:#140c26;border:1px solid var(--acc);color:var(--txt);padding:10px 16px;border-radius:12px;font-size:13px;box-shadow:0 10px 30px rgba(0,0,0,.5);transition:opacity .35s var(--ease),transform .4s var(--ease);pointer-events:none;z-index:50;max-width:90vw}\n.toast.show{opacity:1;transform:translate(-50%,0)}\n@media(max-width:700px){.grid{grid-template-columns:1fr}.stats{grid-template-columns:1fr}}\n@media (prefers-reduced-motion: reduce){*,*::before,*::after{animation:none!important;transition:none!important}}\n.pricebox{display:flex;gap:10px;margin:12px 0}\n.pricebox>div{flex:1;background:#0c0719;border:1px solid var(--line);border-radius:14px;padding:12px}\n.pricebox small{color:var(--mut);font-size:11px;text-transform:uppercase;letter-spacing:1px}\n.pricebox strong{display:block;font-size:22px;margin-top:4px;color:#fff}\n.keyrow{display:flex;justify-content:space-between;align-items:center;gap:10px;background:#0c0719;border:1px solid var(--line);border-radius:12px;padding:10px 12px;margin:8px 0}\n.keyrow .pn{font-size:12px;color:#b79cff;font-weight:600;margin-bottom:3px}\n.keyrow .mono{font-size:14px;color:#fff}\n.link{color:#b79cff;cursor:pointer;text-decoration:underline;text-underline-offset:3px}\n.link:hover{color:#fff}\n.pos{color:#4ade80;font-weight:600}\n.neg{color:#ff8ea0;font-weight:600}\n.genbtn{margin-top:4px}\n#genMsg{margin-top:12px}\n</style></head>\n<body>\n<section class="login-screen" id="loginScreen"><div class="login-card">\n<div class="eyebrow">FREE FIRE • RESELLER PORTAL</div>\n<h1 style="margin:8px 0 16px;font-size:20px;letter-spacing:.5px">RESELLER DASHBOARD LOGIN</h1>\n<form id="loginForm">\n<div class="field"><label>Username</label><input id="loginName" autocomplete="username" required placeholder="Username"></div>\n<div class="field"><label>Password</label><input id="loginPass" type="password" autocomplete="current-password" required placeholder="Password"></div>\n<button class="btn primary wide" type="submit" style="letter-spacing:1px">SIGN IN →</button>\n</form>\n<div class="login-hint">&copy; ShadowXcheatZz</div>\n</div></section>\n\n<div class="app" id="app" style="display:none"><div class="wrap">\n<header>\n<div><div class="eyebrow">Free Fire Portal</div><div class="brand">ShadowXcheatZz <span>Dashboard</span></div></div>\n<div class="headright">\n<div class="pill">Balance <b id="balance">$0.00</b></div>\n<button class="btn" id="myKeysSettingsBtn" onclick="toggleMyKeysMenu()">My Keys</button>\n<button class="btn" onclick="logout()">Logout</button>\n</div>\n</header>\n\n<div class="mykeys-menu" id="myKeysMenu">\n<div class="mykeys-head"><b>My keys</b><div class="mykeys-actions"><button class="btn primary" onclick="copyAllMyKeys()">Copy all</button><button class="btn" onclick="toggleMyKeysMenu(false)">Close</button></div></div>\n<div id="myKeysDropdownList"></div>\n</div>\n\n<nav id="nav">\n<button class="active" data-page="generator">Generate Key</button>\n<button data-page="keys">My Keys</button>\n<button data-page="transactions" class="admin-only">Transactions</button>\n<button data-page="stock" class="admin-only">Stock</button>\n<button data-page="admin" class="admin-only">Admin</button>\n<button data-page="backup" class="admin-only">Backup</button>\n<button data-page="account" class="reseller-only">Account</button>\n</nav>\n\n<section class="page active" id="generator">\n<div class="panel">\n<h2>Generate Key</h2>\n<div class="grid" style="margin:0">\n<div class="field"><label>Product</label><select id="product"></select></div>\n<div class="field"><label>Subscription</label><select id="duration"></select></div>\n</div>\n<div class="field" style="max-width:220px"><label>Quantity</label><input id="quantity" type="number" min="1" max="20" value="1"></div>\n<div class="pricebox">\n<div><small>Price per key</small><strong id="priceBig">$0.00</strong></div>\n<div><small>Total</small><strong id="totalBig">$0.00</strong></div>\n</div>\n<button class="btn primary wide genbtn" id="genBtn" onclick="assignKeys()">Generate Key</button>\n<div class="notice" id="genMsg" style="display:none"></div>\n</div>\n<div class="panel hidden" id="purchasedPanel">\n<div class="mykeys-head"><h2 style="margin:0">Keys from this purchase</h2><div class="mykeys-actions"><button class="btn primary" onclick="copyPurchased()">Copy all</button></div></div>\n<div id="purchasedList"></div>\n</div>\n</section>\n\n<section class="page" id="keys">\n<div class="panel">\n<div class="mykeys-head"><h2 style="margin:0" id="keysTitle">My Keys</h2><div class="mykeys-actions"><button class="btn primary" onclick="copyAllKeysPage()">Copy all</button></div></div>\n<div class="tablewrap"><table><thead><tr><th>Product</th><th>Duration</th><th>Key</th><th>Owner</th><th>Date</th><th></th></tr></thead>\n<tbody id="myKeys"></tbody></table></div>\n</div>\n</section>\n\n<section class="page" id="transactions">\n<div class="panel">\n<div class="mykeys-head">\n<div><h2 style="margin:0" id="txTitle">All transactions</h2><div class="muted" id="txSummary"></div></div>\n<div class="mykeys-actions"><button class="btn" onclick="filterTx(\'\')">Show all</button></div>\n</div>\n<div class="tablewrap"><table><thead><tr><th>Time</th><th>Account</th><th>Type</th><th>Product</th><th>Duration</th><th>Qty</th><th>Amount</th><th>By</th><th>Balance</th></tr></thead>\n<tbody id="txRows"></tbody></table></div>\n</div>\n</section>\n\n<section class="page" id="stock">\n<div class="grid">\n<div class="panel">\n<h2>Add keys to stock</h2>\n<div class="field"><label>Product</label><select id="stockProduct"></select></div>\n<div class="field"><label>Subscription</label><select id="stockDuration"></select></div>\n<div class="field"><label>Keys (one per line)</label><textarea id="stockInput"></textarea></div>\n<button class="btn primary wide" onclick="addStock()">Add to stock</button>\n<div class="stats" style="margin-top:12px">\n<div class="stat"><small>Total</small><strong id="totalStock">0</strong></div>\n<div class="stat"><small>Sold</small><strong id="assignedStock">0</strong></div>\n<div class="stat"><small>Available</small><strong id="availableStock">0</strong></div>\n</div>\n</div>\n<div class="panel"><h2>Stock by product</h2><div class="tablewrap"><table><thead><tr><th>Product</th><th>Duration</th><th>Count</th></tr></thead><tbody id="stockRows"></tbody></table></div></div>\n</div>\n</section>\n\n<section class="page" id="admin">\n<div class="panel"><h2>Products</h2>\n<div class="field"><label>New product name</label><div style="display:flex;gap:8px"><input id="newProdName" style="flex:1" placeholder="Product name"><button class="btn primary" onclick="addProduct()">Add</button></div></div>\n<div class="tablewrap"><table><thead><tr><th>Name (change and press Enter)</th><th></th></tr></thead><tbody id="prodAdminRows"></tbody></table></div>\n</div>\n\n<div class="panel"><h2>Product subscriptions &amp; prices</h2>\n<div class="notice">Every product has its own subscriptions and prices. Pick a product, then add any time (hours, days, months...) with its price. Another product can have different times and different prices.</div>\n<div class="field"><label>Product</label><select id="ppProduct"></select></div>\n<div class="field"><label>Add subscription (time + unit + price $)</label>\n<div style="display:flex;gap:8px;flex-wrap:wrap"><input id="newDurAmt" type="number" min="1" max="9999" value="1" style="flex:1;min-width:70px"><select id="newDurUnit" style="flex:1;min-width:90px"></select><input id="ppPrice" type="number" min="0" step="0.01" placeholder="Price ($)" style="flex:1;min-width:90px"></div></div>\n<button class="btn primary wide" onclick="addProductSub()">Add subscription</button>\n<div class="tablewrap" style="margin-top:12px"><table><thead><tr><th>Subscription</th><th>Price ($) - change and press Enter</th><th></th></tr></thead><tbody id="ppRows"></tbody></table></div>\n</div>\n\n<div class="panel hidden" id="resellerDetail"></div>\n<div class="panel"><h2>Accounts</h2>\n<div class="stats">\n<div class="stat"><small>Logins</small><strong id="resellerCount">0</strong></div>\n<div class="stat"><small>Total balance</small><strong id="resellerCoins">$0.00</strong></div>\n<div class="stat"><small>Stock</small><strong id="adminStockCount">0</strong></div>\n</div>\n<div class="tablewrap"><table><thead><tr><th>Username (click to open details)</th><th>Balance</th><th></th></tr></thead><tbody id="resellerRows"></tbody></table></div>\n</div>\n\n<div class="grid">\n<div class="panel"><h2>Create reseller login</h2>\n<div class="field"><label>Username</label><input id="newResellerName"></div>\n<div class="field"><label>Password</label><input id="newResellerPass" type="password"></div>\n<div class="field"><label>Starting balance ($)</label><input id="newResellerCoins" type="number" min="0" step="0.01" value="0"></div>\n<button class="btn primary wide" onclick="createReseller()">Create login</button>\n</div>\n<div class="panel"><h2>Add / remove balance</h2>\n<div class="field"><label>Account</label><select id="coinReseller"></select></div>\n<div class="field"><label>Amount ($)</label><input id="coinAmount" type="number" min="0.01" step="0.01"></div>\n<div class="field"><label>Note (optional)</label><input id="coinNote" placeholder="e.g. Bank transfer"></div>\n<div style="display:flex;gap:8px"><button class="btn primary" style="flex:1" onclick="changeCoins(\'add\')">Add</button><button class="btn danger" style="flex:1" onclick="changeCoins(\'remove\')">Remove</button></div>\n</div>\n</div>\n\n<div class="grid">\n<div class="panel"><h2>Individual pricing</h2>\n<div class="field"><label>Reseller</label><select id="priceReseller"></select></div>\n<div class="field"><label>Product</label><select id="priceProduct"></select></div>\n<div class="field"><label>Subscription</label><select id="priceDurationAdmin"></select></div>\n<div class="field"><label>Price ($)</label><input id="priceAmount" type="number" min="0" step="0.01"></div>\n<button class="btn primary wide" onclick="saveIndividualPrice()">Save price</button>\n<div class="notice" id="priceList"></div>\n</div>\n<div class="panel"><h2>Admin account</h2>\n<div class="field"><label>Username</label><input id="accName"></div>\n<div class="field"><label>Current password</label><input id="accCur" type="password"></div>\n<div class="field"><label>New password (optional)</label><input id="accNew" type="password"></div>\n<button class="btn primary wide" onclick="saveAccount()">Save account</button>\n<div class="muted" id="accMsg" style="margin-top:8px"></div>\n</div>\n</div>\n</section>\n\n<section class="page" id="backup">\n<div class="panel"><h2>Backup</h2>\n<p class="muted" style="margin:0 0 12px">Download one file with all accounts, passwords, products, prices, stock, keys and transactions.</p>\n<button class="btn primary" onclick="downloadBackup()">Download backup</button>\n</div>\n<div class="panel"><h2>Restore</h2>\n<p class="muted" style="margin:0 0 12px">Choose a backup file. Its accounts, prices, stock and transactions are added back or updated.</p>\n<div class="field"><input type="file" id="restoreFile" accept="application/json,.json"></div>\n<button class="btn primary" onclick="restoreBackup()">Restore backup</button>\n<div class="muted" id="restoreMsg" style="margin-top:10px"></div>\n</div>\n</section>\n\n<section class="page" id="account">\n<div class="panel"><h2>Change my password</h2>\n<div class="field"><label>Current password</label><input id="myCurPass" type="password"></div>\n<div class="field"><label>New password (at least 6 characters)</label><input id="myNewPass" type="password"></div>\n<button class="btn primary wide" onclick="saveMyPassword()">Save password</button>\n<div class="muted" id="myPassMsg" style="margin-top:8px"></div>\n</div>\n</section>\n\n<footer>SHADOWXCHEATZZ • RESELLER DASHBOARD</footer>\n</div></div>\n<div class="toast" id="toast"></div>\n\n<script>\nconst $=id=>document.getElementById(id);\nconst SESSION_KEY=\'ffg_session\';\nlet token=\'\', S=null, current=null, txFilter=\'\', purchased=[], expiryTimer=null;\nconst money=n=>\'$\'+Number(n||0).toFixed(2);\nconst fmtTime=t=>{try{return new Date(t).toLocaleString()}catch(e){return t}};\nconst UNIT_LABELS={Hour:\'Hour(s)\',Day:\'Day(s)\',Month:\'Month(s)\',Year:\'Year(s)\',Lifetime:\'Lifetime\'};\nconst TYPE_LABELS={purchase:\'Key purchase\',topup:\'Balance added\',deduct:\'Balance removed\'};\nfunction safe(s){return String(s??\'\').replace(/[&<>"\']/g,c=>({\'&\':\'&amp;\',\'<\':\'&lt;\',\'>\':\'&gt;\',\'"\':\'&quot;\',"\'":\'&#39;\'}[c]))}\nfunction toast(s){const t=$(\'toast\');t.textContent=s;t.classList.add(\'show\');clearTimeout(t._h);t._h=setTimeout(()=>t.classList.remove(\'show\'),2600)}\nasync function api(path,body,method){\n  const opts={method:method||(body!==undefined?\'POST\':\'GET\'),headers:{\'Content-Type\':\'application/json\',\'X-Token\':token}};\n  if(body!==undefined)opts.body=JSON.stringify(body);\n  let r;try{r=await fetch(path,opts)}catch(e){return {ok:false,status:0,data:{error:\'Network error. Try again.\'}}}\n  let data={};try{data=await r.json()}catch(e){}\n  return {ok:r.ok,status:r.status,data};\n}\nfunction copyTextValue(value){\n  const done=()=>toast(\'Copied to clipboard.\');\n  if(navigator.clipboard&&window.isSecureContext)return navigator.clipboard.writeText(value).then(done).catch(()=>manualCopy(value));\n  manualCopy(value);\n}\nfunction manualCopy(value){\n  try{const a=document.createElement(\'textarea\');a.value=value;a.style.position=\'fixed\';a.style.opacity=\'0\';document.body.appendChild(a);a.select();const ok=document.execCommand(\'copy\');a.remove();toast(ok?\'Copied to clipboard.\':\'Copy unavailable. Select and copy manually.\')}\n  catch(e){toast(\'Copy unavailable. Select and copy manually.\')}\n}\n\n/* session: stays logged in for 2 hours */\nfunction saveSession(t,role,name,seconds){\n  localStorage.setItem(SESSION_KEY,JSON.stringify({token:t,role,name,expires:Date.now()+seconds*1000}));\n}\nfunction loadSession(){\n  try{const s=JSON.parse(localStorage.getItem(SESSION_KEY)||\'null\');if(!s||Date.now()>s.expires){localStorage.removeItem(SESSION_KEY);return null}return s}catch(e){return null}\n}\nfunction clearSession(){localStorage.removeItem(SESSION_KEY);clearTimeout(expiryTimer)}\nfunction armExpiry(expires){\n  clearTimeout(expiryTimer);\n  expiryTimer=setTimeout(()=>{toast(\'Your session ended. Please sign in again.\');logout()},Math.max(0,expires-Date.now()));\n}\nfunction showLogin(){\n  $(\'app\').style.display=\'none\';$(\'app\').classList.remove(\'entering\');\n  const ls=$(\'loginScreen\');ls.classList.remove(\'leaving\');ls.style.display=\'grid\';\n}\nfunction enterApp(animate){\n  const ls=$(\'loginScreen\');\n  const show=()=>{\n    ls.style.display=\'none\';ls.classList.remove(\'leaving\');\n    const app=$(\'app\');app.style.display=\'block\';\n    if(animate){app.classList.add(\'entering\');setTimeout(()=>app.classList.remove(\'entering\'),600)}\n    document.querySelectorAll(\'.admin-only\').forEach(x=>x.style.display=current.role===\'admin\'?\'\':\'none\');\n    $(\'myKeysSettingsBtn\').style.display=\'\';\n    showPage(\'generator\');\n  };\n  if(animate&&ls.style.display!==\'none\'){ls.classList.add(\'leaving\');setTimeout(show,340)}else show();\n}\nasync function logout(){\n  if(token)await api(\'/api/logout\',{});\n  token=\'\';current=null;S=null;purchased=[];txFilter=\'\';\n  clearSession();$(\'myKeysMenu\').classList.remove(\'open\');\n  showLogin();\n}\nfunction showPage(id){\n  document.querySelectorAll(\'#nav button\').forEach(b=>b.classList.toggle(\'active\',b.dataset.page===id));\n  document.querySelectorAll(\'.page\').forEach(p=>p.classList.toggle(\'active\',p.id===id));\n}\ndocument.querySelectorAll(\'#nav button\').forEach(b=>b.addEventListener(\'click\',()=>{showPage(b.dataset.page);if(b.dataset.page===\'transactions\'&&!txFilter)renderTx()}));\n\n$(\'loginForm\').addEventListener(\'submit\',async e=>{\n  e.preventDefault();\n  const r=await api(\'/api/login\',{name:$(\'loginName\').value.trim(),pass:$(\'loginPass\').value});\n  if(!r.ok)return toast(r.data.error||\'Incorrect username or password.\');\n  token=r.data.token;current={role:r.data.role,name:r.data.name};\n  saveSession(token,current.role,current.name,r.data.expiresIn||7200);\n  armExpiry(Date.now()+(r.data.expiresIn||7200)*1000);\n  $(\'loginPass\').value=\'\';\n  try{\n    if(await refresh(false))enterApp(true);\n    else toast(\'Could not open the dashboard. Please try again.\');\n  }catch(err){console.error(err);toast(\'Could not open the dashboard. Please try again.\')}\n});\n$(\'loginPass\').addEventListener(\'keydown\',e=>{});\n\nasync function refresh(silent){\n  const r=await api(\'/api/state\');\n  if(r.status===401){if(!silent)toast(\'Your session ended. Please sign in again.\');if(!silent||!token)return false;clearSession();showLogin();return false}\n  if(!r.ok){if(!silent)toast(r.data.error||\'Could not load data.\');return false}\n  S=r.data;current={role:S.role,name:S.name};\n  try{render()}catch(err){console.error(\'render\',err)}\n  return true;\n}\n\n/* product + price helpers */\nfunction priceFor(prices,product,duration){\n  const v=(prices||{})[product+\'|\'+duration];\n  if(v!==undefined)return Number(v);\n  const p=(S&&S.productPrices||[]).find(x=>x.product===product&&x.duration===duration);\n  return p?Number(p.price):null;\n}\nconst fmtPrice=v=>v===null||v===undefined?\'Not set\':money(v);\nfunction subsFor(product,prices){\n  const set=new Set((S.productSubs||{})[product]||[]);\n  Object.keys(prices||{}).forEach(k=>{if(k.startsWith(product+\'|\'))set.add(k.slice(product.length+1))});\n  return S.durations.filter(d=>set.has(d));\n}\nfunction fillDur(id,labels){\n  const el=$(id),v=el.value;\n  el.innerHTML=labels.length?labels.map(d=>\'<option>\'+safe(d)+\'</option>\').join(\'\'):\'<option value="">No subscription</option>\';\n  if(labels.includes(v))el.value=v;\n}\nfunction refreshDurSelects(){\n  fillDur(\'duration\',subsFor($(\'product\').value,S.prices));\n  fillDur(\'stockDuration\',subsFor($(\'stockProduct\').value,null));\n  fillDur(\'priceDurationAdmin\',subsFor($(\'priceProduct\').value,null));\n}\nfunction fillSelects(){\n  const prodOpts=S.products.map(p=>\'<option>\'+safe(p)+\'</option>\').join(\'\');\n  [\'product\',\'stockProduct\',\'priceProduct\'].forEach(id=>{const el=$(id),v=el.value;el.innerHTML=prodOpts;if(S.products.includes(v))el.value=v});\n  refreshDurSelects();\n  const un=$(\'newDurUnit\'),uv=un.value;\n  un.innerHTML=(S.units||[]).map(u=>\'<option value="\'+u+\'">\'+UNIT_LABELS[u]+\'</option>\').join(\'\');\n  un.value=uv||\'Day\';\n}\nfunction updatePrice(){\n  if(!S)return;\n  const price=priceFor(S.prices,$(\'product\').value,$(\'duration\').value);\n  const qty=Math.max(1,Math.min(20,Number($(\'quantity\').value)||1));\n  const btn=$(\'genBtn\');\n  if(price===null){$(\'priceBig\').textContent=\'Not set\';$(\'totalBig\').textContent=\'—\';btn.disabled=true;return}\n  btn.disabled=false;\n  $(\'priceBig\').textContent=money(price);\n  $(\'totalBig\').textContent=money(price*qty);\n}\n$(\'product\').addEventListener(\'change\',()=>{refreshDurSelects();updatePrice()});\n[\'duration\',\'quantity\'].forEach(id=>$(id).addEventListener(\'change\',updatePrice));\n$(\'stockProduct\').addEventListener(\'change\',refreshDurSelects);\n$(\'priceProduct\').addEventListener(\'change\',refreshDurSelects);\n$(\'quantity\').addEventListener(\'input\',updatePrice);\n\nasync function assignKeys(){\n  const qty=Math.max(1,Math.min(20,Number($(\'quantity\').value)||1));\n  const r=await api(\'/api/assign\',{product:$(\'product\').value,duration:$(\'duration\').value,qty});\n  if(!r.ok)return toast(r.data.error||\'Could not generate keys.\');\n  purchased=r.data.keys;\n  $(\'genMsg\').style.display=\'block\';\n  $(\'genMsg\').textContent=purchased.length+\' key(s) generated. Paid \'+money(r.data.total)+\'. Balance: \'+money(r.data.balance)+\'.\';\n  toast(purchased.length+\' key(s) generated.\');\n  await refresh(false);\n  renderPurchased();\n}\nfunction renderPurchased(){\n  const panel=$(\'purchasedPanel\');\n  if(!purchased.length){panel.classList.add(\'hidden\');return}\n  panel.classList.remove(\'hidden\');\n  const product=$(\'product\').value,duration=$(\'duration\').value;\n  $(\'purchasedList\').innerHTML=purchased.map((k,i)=>\'<div class="keyrow"><div><div class="pn">\'+safe(product)+\' · \'+safe(duration)+\'</div><div class="mono">\'+safe(k)+\'</div></div><button class="btn" data-pcopy="\'+i+\'">Copy</button></div>\').join(\'\');\n}\n$(\'purchasedList\').addEventListener(\'click\',e=>{const i=e.target.dataset.pcopy;if(i!==undefined)copyTextValue(purchased[+i])});\nfunction copyPurchased(){if(!purchased.length)return toast(\'No keys yet.\');copyTextValue(purchased.join(\'\\n\'))}\n\n/* my keys */\nfunction toggleMyKeysMenu(force){\n  const menu=$(\'myKeysMenu\');\n  const open=typeof force===\'boolean\'?force:!menu.classList.contains(\'open\');\n  if(open)renderMyKeysDropdown();\n  menu.classList.toggle(\'open\',open);\n}\nfunction renderMyKeysDropdown(){\n  const list=$(\'myKeysDropdownList\'),keys=(S&&S.myKeys)||[];\n  if(!keys.length){list.innerHTML=\'<div class="mykeys-empty">You have not bought any keys yet.</div>\';return}\n  list.innerHTML=keys.map((x,i)=>\'<div class="keyrow"><div><div class="pn">\'+safe(x.product)+\' · \'+safe(x.duration)+\'</div><div class="mono">\'+safe(x.key)+\'</div></div><button class="btn" data-mcopy="\'+i+\'">Copy</button></div>\').join(\'\');\n}\n$(\'myKeysDropdownList\').addEventListener(\'click\',e=>{const i=e.target.dataset.mcopy;if(i!==undefined)copyTextValue(S.myKeys[+i].key)});\nfunction copyAllMyKeys(){const keys=(S&&S.myKeys)||[];if(!keys.length)return toast(\'No keys yet.\');copyTextValue(keys.map(x=>x.key).join(\'\\n\'))}\n\nfunction renderKeysPage(){\n  const isAdmin=S.role===\'admin\';\n  const rows=isAdmin?S.allKeys:S.myKeys;\n  $(\'keysTitle\').textContent=isAdmin?\'All sold keys\':\'My Keys\';\n  $(\'myKeys\').innerHTML=rows.length\n    ?rows.map((x,i)=>\'<tr><td>\'+safe(x.product)+\'</td><td>\'+safe(x.duration)+\'</td><td class="mono">\'+safe(x.key)+\'</td><td>\'+safe(x.owner||\'-\')+\'</td><td>\'+safe(x.date||\'\')+\'</td><td><button class="btn" data-kcopy="\'+i+\'">Copy</button></td></tr>\').join(\'\')\n    :\'<tr><td colspan="6" class="empty">No keys yet.</td></tr>\';\n  $(\'myKeys\').dataset.src=isAdmin?\'all\':\'mine\';\n}\n$(\'myKeys\').addEventListener(\'click\',e=>{const i=e.target.dataset.kcopy;if(i===undefined)return;const rows=$(\'myKeys\').dataset.src===\'all\'?S.allKeys:S.myKeys;copyTextValue(rows[+i].key)});\nfunction copyAllKeysPage(){const rows=$(\'myKeys\').dataset.src===\'all\'?S.allKeys:S.myKeys;if(!rows.length)return toast(\'No keys yet.\');copyTextValue(rows.map(x=>x.key).join(\'\\n\'))}\n\n/* transactions (admin) */\nfunction filterTx(name){txFilter=name||\'\';renderTx();if(name)showPage(\'transactions\')}\nfunction renderTx(){\n  if(!S||S.role!==\'admin\')return;\n  const all=S.transactions||[];\n  const rows=txFilter?all.filter(t=>t.user===txFilter):all;\n  $(\'txTitle\').textContent=txFilter?\'Transactions of \'+txFilter:\'All transactions\';\n  if(txFilter){\n    const added=rows.filter(t=>t.kind===\'topup\').reduce((a,t)=>a+t.amount,0);\n    const removed=rows.filter(t=>t.kind===\'deduct\').reduce((a,t)=>a-t.amount,0);\n    const spent=rows.filter(t=>t.kind===\'purchase\').reduce((a,t)=>a-t.amount,0);\n    const acc=(S.resellers||[]).find(x=>x.name===txFilter);\n    const bal=acc?acc.balance:(txFilter===S.name?S.balance:0);\n    $(\'txSummary\').textContent=\'Current balance \'+money(bal)+\' · Added \'+money(added)+\' · Removed \'+money(removed)+\' · Spent \'+money(spent);\n  }else $(\'txSummary\').textContent=all.length+\' transaction(s)\';\n  $(\'txRows\').innerHTML=rows.length?rows.map(t=>{\n    const what=t.kind===\'purchase\'?safe(t.product)+(t.qty?\' × \'+t.qty:\'\'):safe(t.note||\'\');\n    const cls=t.amount<0?\'neg\':\'pos\';\n    return \'<tr><td>\'+safe(fmtTime(t.time))+\'</td><td><span class="link" data-txuser="\'+safe(t.user)+\'">\'+safe(t.user)+\'</span></td>\'+\n      \'<td>\'+safe(TYPE_LABELS[t.kind]||t.kind)+\'</td><td>\'+what+\'</td><td>\'+safe(t.duration||\'\')+\'</td><td>\'+(t.qty||\'\')+\'</td>\'+\n      \'<td class="\'+cls+\'">\'+(t.amount<0?\'−\':\'+\')+money(Math.abs(t.amount))+\'</td><td>\'+safe(t.by)+\'</td><td>\'+money(t.balance)+\'</td></tr>\';\n  }).join(\'\'):\'<tr><td colspan="9" class="empty">No transactions.</td></tr>\';\n}\n$(\'txRows\').addEventListener(\'click\',e=>{const u=e.target.dataset.txuser;if(u)filterTx(u)});\nfunction renderMyTx(){}\n\n/* stock (admin) */\nasync function addStock(){\n  const keys=$(\'stockInput\').value.split(/\\r?\\n/).map(x=>x.trim()).filter(Boolean);\n  const r=await api(\'/api/stock\',{product:$(\'stockProduct\').value,duration:$(\'stockDuration\').value,keys});\n  if(!r.ok)return toast(r.data.error||\'Could not add keys.\');\n  $(\'stockInput\').value=\'\';toast(r.data.added+\' key(s) added.\');await refresh(false);\n}\nfunction renderStock(){\n  $(\'totalStock\').textContent=S.inventoryTotal+S.assignedTotal;\n  $(\'assignedStock\').textContent=S.assignedTotal;\n  $(\'availableStock\').textContent=S.inventoryTotal;\n  $(\'stockRows\').innerHTML=S.inventory.length\n    ?S.inventory.map(g=>\'<tr><td>\'+safe(g.product)+\'</td><td>\'+safe(g.duration)+\'</td><td>\'+g.count+\'</td></tr>\').join(\'\')\n    :\'<tr><td colspan="3" class="empty">No stock yet.</td></tr>\';\n}\n\n/* accounts + balances (admin) */\nasync function createReseller(){\n  const name=$(\'newResellerName\').value.trim();\n  const r=await api(\'/api/resellers\',{name,pass:$(\'newResellerPass\').value,coins:$(\'newResellerCoins\').value});\n  if(!r.ok)return toast(r.data.error||\'Could not create login.\');\n  $(\'newResellerName\').value=\'\';$(\'newResellerPass\').value=\'\';$(\'newResellerCoins\').value=\'0\';\n  toast(\'Login created: \'+name);await refresh(false);\n}\nasync function changeCoins(mode){\n  const r=await api(\'/api/coins\',{reseller:$(\'coinReseller\').value,amount:$(\'coinAmount\').value,mode,note:$(\'coinNote\').value});\n  if(!r.ok)return toast(r.data.error||\'Could not update balance.\');\n  $(\'coinAmount\').value=\'\';$(\'coinNote\').value=\'\';toast(\'Balance updated.\');await refresh(false);\n}\nfunction deleteResellerByIndex(i){const x=S.resellers[i];if(x)deleteReseller(x.name)}\nasync function deleteReseller(name){\n  if(!confirm(\'Delete reseller \'+name+\'?\'))return;\n  const r=await api(\'/api/resellers/\'+encodeURIComponent(name),undefined,\'DELETE\');\n  if(!r.ok)return toast(r.data.error||\'Could not delete.\');\n  toast(\'Reseller deleted.\');await refresh(false);\n}\n$(\'resellerRows\').addEventListener(\'click\',e=>{\n  const u=e.target.dataset.rname;if(u)return openReseller(u);\n  const i=e.target.dataset.del;if(i!==undefined)deleteResellerByIndex(+i);\n});\nfunction renderAccounts(){\n  $(\'resellerCount\').textContent=S.resellers.length;\n  $(\'resellerCoins\').textContent=money(S.resellers.reduce((a,x)=>a+(Number(x.balance)||0),0));\n  $(\'adminStockCount\').textContent=S.inventoryTotal;\n  $(\'resellerRows\').innerHTML=S.resellers.length\n    ?S.resellers.map((x,i)=>\'<tr><td><span class="link" data-rname="\'+safe(x.name)+\'">\'+safe(x.name)+\'</span></td><td>\'+money(x.balance)+\'</td><td><button class="btn danger" data-del="\'+i+\'">Delete</button></td></tr>\').join(\'\')\n    :\'<tr><td colspan="3" class="empty">No reseller logins yet.</td></tr>\';\n  const accounts=[S.name].concat(S.resellers.map(x=>x.name));\n  const opts=accounts.map(n=>\'<option value="\'+safe(n)+\'">\'+safe(n)+(n===S.name?\' (admin)\':\'\')+\'</option>\').join(\'\');\n  const old=$(\'coinReseller\').value;$(\'coinReseller\').innerHTML=opts;if(accounts.includes(old))$(\'coinReseller\').value=old;\n  const oldP=$(\'priceReseller\').value;\n  $(\'priceReseller\').innerHTML=S.resellers.map(x=>\'<option value="\'+safe(x.name)+\'">\'+safe(x.name)+\'</option>\').join(\'\');\n  if(S.resellers.some(x=>x.name===oldP))$(\'priceReseller\').value=oldP;\n  renderPriceList();\n  renderResellerDetail();\n}\nlet selectedReseller=\'\';\nfunction openReseller(name){selectedReseller=name;renderResellerDetail();$(\'resellerDetail\').scrollIntoView({behavior:\'smooth\',block:\'start\'})}\nfunction closeReseller(){selectedReseller=\'\';renderResellerDetail()}\nlet detailKeys=[];\nfunction renderResellerDetail(){\n  const box=$(\'resellerDetail\');\n  const r=(S.resellers||[]).find(x=>x.name===selectedReseller);\n  if(!r){box.classList.add(\'hidden\');box.innerHTML=\'\';return}\n  detailKeys=S.allKeys.filter(k=>k.owner===r.name);\n  const txs=S.transactions.filter(t=>t.user===r.name);\n  const custom=Object.keys(r.prices||{});\n  box.classList.remove(\'hidden\');\n  box.innerHTML=\'<div class="mykeys-head"><h2 style="margin:0">Account: \'+safe(r.name)+\'</h2><button class="btn" data-rclose="1">Close</button></div>\'+\n    \'<div class="stats" style="margin-top:12px">\'+\n    \'<div class="stat"><small>Username</small><strong style="font-size:15px">\'+safe(r.name)+\'</strong></div>\'+\n    \'<div class="stat"><small>Password</small><strong class="mono" style="font-size:15px">\'+safe(r.password||\'—\')+\'</strong></div>\'+\n    \'<div class="stat"><small>Wallet</small><strong>\'+money(r.balance)+\'</strong></div>\'+\n    \'<div class="stat"><small>Keys bought</small><strong>\'+detailKeys.length+\'</strong></div></div>\'+\n    \'<h2>Keys bought</h2><div class="tablewrap"><table><thead><tr><th>Product</th><th>Duration</th><th>Key</th><th>Date</th><th></th></tr></thead><tbody>\'+\n    (detailKeys.length?detailKeys.map((k,i)=>\'<tr><td>\'+safe(k.product)+\'</td><td>\'+safe(k.duration)+\'</td><td class="mono">\'+safe(k.key)+\'</td><td>\'+safe(k.date||\'\')+\'</td><td><button class="btn" data-rkey="\'+i+\'">Copy</button></td></tr>\').join(\'\'):\'<tr><td colspan="5" class="empty">No keys bought yet.</td></tr>\')+\n    \'</tbody></table></div>\'+\n    \'<h2 style="margin-top:14px">Transactions</h2><div class="tablewrap"><table><thead><tr><th>Time</th><th>Type</th><th>Product</th><th>Duration</th><th>Qty</th><th>Amount</th><th>By</th><th>Balance</th></tr></thead><tbody>\'+\n    (txs.length?txs.map(t=>\'<tr><td>\'+safe(fmtTime(t.time))+\'</td><td>\'+safe(TYPE_LABELS[t.kind]||t.kind)+\'</td><td>\'+safe(t.product||(t.note||\'\'))+\'</td><td>\'+safe(t.duration||\'\')+\'</td><td>\'+(t.qty||\'\')+\'</td><td class="\'+(t.amount<0?\'neg\':\'pos\')+\'">\'+(t.amount<0?\'−\':\'+\')+money(Math.abs(t.amount))+\'</td><td>\'+safe(t.by)+\'</td><td>\'+money(t.balance)+\'</td></tr>\').join(\'\'):\'<tr><td colspan="8" class="empty">No transactions yet.</td></tr>\')+\n    \'</tbody></table></div>\'+\n    \'<h2 style="margin-top:14px">Custom prices</h2><div class="notice">\'+(custom.length?custom.map(k=>{const [p,d]=k.split(\'|\');return safe(p)+\' · \'+safe(d)+\': \'+money(r.prices[k])}).join(\'<br>\'):\'None. Product prices apply.\')+\'</div>\';\n}\n$(\'resellerDetail\').addEventListener(\'click\',e=>{\n  if(e.target.dataset.rclose){return closeReseller()}\n  const i=e.target.dataset.rkey;if(i!==undefined)copyTextValue(detailKeys[+i].key);\n});\nfunction renderPriceList(){\n  const r=(S.resellers||[]).find(x=>x.name===$(\'priceReseller\').value),el=$(\'priceList\');\n  if(!r){el.textContent=\'Select a reseller to see their prices.\';return}\n  el.innerHTML=\'<b>\'+safe(r.name)+\'</b><br>\'+S.products.map(p=>{\n    const subs=subsFor(p,r.prices);\n    return \'<div style="margin-top:8px"><b>\'+safe(p)+\'</b><br>\'+(subs.length?subs.map(d=>safe(d)+\': \'+fmtPrice(priceFor(r.prices,p,d))+(r.prices[p+\'|\'+d]!==undefined?\' (custom)\':\'\')).join(\' · \'):\'No subscriptions\')+\'</div>\';\n  }).join(\'\');\n}\n$(\'priceReseller\').addEventListener(\'change\',renderPriceList);\nasync function saveIndividualPrice(){\n  const reseller=$(\'priceReseller\').value;\n  const r=await api(\'/api/prices\',{reseller,product:$(\'priceProduct\').value,duration:$(\'priceDurationAdmin\').value,amount:$(\'priceAmount\').value});\n  if(!r.ok)return toast(r.data.error||\'Could not save price.\');\n  toast(\'Price saved for \'+reseller);await refresh(false);\n}\nasync function saveAccount(){\n  const r=await api(\'/api/account\',{currentPass:$(\'accCur\').value,newName:$(\'accName\').value.trim(),newPass:$(\'accNew\').value});\n  if(!r.ok)return $(\'accMsg\').textContent=r.data.error||\'Could not save.\';\n  current.name=r.data.name;$(\'accCur\').value=\'\';$(\'accNew\').value=\'\';\n  $(\'accMsg\').textContent=\'Saved.\';toast(\'Account updated.\');await refresh(false);\n}\n\n/* catalog (admin): products and their own subscriptions + prices */\nfunction renderCatalog(){\n  $(\'prodAdminRows\').innerHTML=S.products.map(p=>\'<tr><td><input value="\'+safe(p)+\'" data-pren="\'+safe(p)+\'"></td><td><button class="btn danger" data-pdel="\'+safe(p)+\'">Delete</button></td></tr>\').join(\'\')||\'<tr><td colspan="2" class="empty">No products yet.</td></tr>\';\n  const el=$(\'ppProduct\'),v=el.value;\n  el.innerHTML=S.products.map(x=>\'<option>\'+safe(x)+\'</option>\').join(\'\');\n  if(S.products.includes(v))el.value=v;\n  renderProductSubs();\n}\nfunction renderProductSubs(){\n  const p=$(\'ppProduct\').value;\n  const rows=(S.productPrices||[]).filter(x=>x.product===p).sort((a,b)=>S.durations.indexOf(a.duration)-S.durations.indexOf(b.duration));\n  $(\'ppRows\').innerHTML=rows.length\n    ?rows.map(x=>\'<tr><td>\'+safe(x.duration)+\'</td><td><input type="number" min="0" step="0.01" value="\'+Number(x.price)+\'" data-ppedit="\'+safe(x.duration)+\'" style="width:110px"></td><td><button class="btn danger" data-ppdel="\'+safe(x.duration)+\'">Delete</button></td></tr>\').join(\'\')\n    :\'<tr><td colspan="3" class="empty">No subscriptions for this product yet. Add one above.</td></tr>\';\n}\n$(\'ppProduct\').addEventListener(\'change\',renderProductSubs);\nasync function addProductSub(){\n  const product=$(\'ppProduct\').value;\n  if(!product)return toast(\'Add a product first.\');\n  const r=await api(\'/api/product-subs\',{product,amount:$(\'newDurAmt\').value,unit:$(\'newDurUnit\').value,price:$(\'ppPrice\').value});\n  if(!r.ok)return toast(r.data.error||\'Could not add subscription.\');\n  $(\'ppPrice\').value=\'\';toast(\'Subscription added to \'+product+\'.\');await refresh(false);\n}\n$(\'ppRows\').addEventListener(\'change\',async e=>{\n  const dur=e.target.dataset.ppedit;if(!dur)return;\n  const r=await api(\'/api/product-prices\',{product:$(\'ppProduct\').value,duration:dur,price:e.target.value});\n  toast(r.ok?\'Price saved.\':(r.data.error||\'Could not save price.\'));await refresh(false);\n});\n$(\'ppRows\').addEventListener(\'click\',async e=>{\n  const dur=e.target.dataset.ppdel;if(!dur)return;\n  if(!confirm(\'Delete "\'+dur+\'" from this product?\'))return;\n  const r=await api(\'/api/product-prices\',{product:$(\'ppProduct\').value,duration:dur},\'DELETE\');\n  toast(r.ok?\'Subscription removed.\':(r.data.error||\'Could not remove.\'));await refresh(false);\n});\nasync function addProduct(){\n  const r=await api(\'/api/products\',{name:$(\'newProdName\').value.trim()});\n  if(!r.ok)return toast(r.data.error||\'Could not add product.\');\n  $(\'newProdName\').value=\'\';toast(\'Product added.\');await refresh(false);\n}\n$(\'prodAdminRows\').addEventListener(\'change\',async e=>{\n  const old=e.target.dataset.pren;if(!old)return;\n  const r=await api(\'/api/products/\'+encodeURIComponent(old),{name:e.target.value.trim()},\'PUT\');\n  if(!r.ok)toast(r.data.error||\'Could not rename.\');else toast(\'Product renamed.\');\n  await refresh(false);\n});\n$(\'prodAdminRows\').addEventListener(\'click\',async e=>{\n  const name=e.target.dataset.pdel;if(!name)return;\n  if(!confirm(\'Delete product "\'+name+\'"? Its keys in stock will be removed.\'))return;\n  const r=await api(\'/api/products/\'+encodeURIComponent(name),undefined,\'DELETE\');\n  if(!r.ok)return toast(r.data.error||\'Could not delete.\');\n  toast(\'Product deleted.\');await refresh(false);\n});\n/* render everything for current data */\nfunction render(){\n  if(!S||!current)return;\n  fillSelects();\n  const isAdmin=S.role===\'admin\';\n  $(\'balance\').textContent=money(S.balance);\n  $(\'myKeysSettingsBtn\').style.display=\'\';\n  document.querySelectorAll(\'.admin-only\').forEach(x=>x.style.display=isAdmin?\'\':\'none\');\n  $(\'priceAmount\').placeholder=\'Price\';\n  renderKeysPage();\n  renderMyKeysDropdown();\n  updatePrice();\n  renderPurchased();\n  if(isAdmin){renderStock();renderAccounts();renderCatalog();renderTx()}\n}\n\n/* page-load: restore a session within the last 2 hours */\n(async function start(){\n  const s=loadSession();\n  if(!s){showLogin();return}\n  token=s.token;current={role:s.role,name:s.name};\n  armExpiry(s.expires);\n  if(await refresh(true)){enterApp(false)}else{clearSession();showLogin()}\n})();\n\n/* reseller account: change own password */\nasync function saveMyPassword(){\n  const r=await api(\'/api/password\',{currentPass:$(\'myCurPass\').value,newPass:$(\'myNewPass\').value});\n  if(!r.ok)return $(\'myPassMsg\').textContent=r.data.error||\'Could not change password.\';\n  $(\'myCurPass\').value=\'\';$(\'myNewPass\').value=\'\';$(\'myPassMsg\').textContent=\'Password changed.\';toast(\'Password changed.\');\n}\n\n/* backup + restore (admin) */\nasync function downloadBackup(){\n  const r=await fetch(\'/api/admin/backup\',{headers:{\'X-Token\':token}});\n  if(!r.ok)return toast(\'Could not create backup.\');\n  const blob=await r.blob();\n  const cd=r.headers.get(\'Content-Disposition\')||\'\';\n  const m=cd.match(/filename="([^"]+)"/);\n  const a=document.createElement(\'a\');a.href=URL.createObjectURL(blob);a.download=m?m[1]:\'ShadowX-backup.json\';\n  document.body.appendChild(a);a.click();a.remove();\n  toast(\'Backup downloaded.\');\n}\nasync function restoreBackup(){\n  const f=$(\'restoreFile\').files[0];\n  if(!f)return $(\'restoreMsg\').textContent=\'Choose a backup file first.\';\n  let data;\n  try{data=JSON.parse(await f.text())}catch(e){return $(\'restoreMsg\').textContent=\'This file is not valid.\'}\n  if(!confirm(\'Restore this backup? Accounts, prices, stock and transactions in the file will be added or updated.\'))return;\n  const r=await api(\'/api/admin/restore\',data);\n  if(!r.ok)return $(\'restoreMsg\').textContent=r.data.error||\'Restore failed.\';\n  const c=r.data.counts||{};\n  $(\'restoreMsg\').textContent=\'Restored: \'+Object.keys(c).map(k=>k+\' \'+c[k]).join(\', \')+\'.\';\n  $(\'restoreFile\').value=\'\';toast(\'Backup restored.\');await refresh(false);\n}\n\n</script>\n</body>\n</html>\n'

def tx():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return closing(c)

def money(x):
    return round(float(x or 0), 2)

def init_db():
    with tx() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY, pass TEXT, role TEXT, coins REAL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS prices(reseller TEXT, product TEXT, duration TEXT, amount REAL,
            PRIMARY KEY(reseller, product, duration));
        CREATE TABLE IF NOT EXISTS inventory(id TEXT PRIMARY KEY, product TEXT, duration TEXT, key TEXT);
        CREATE TABLE IF NOT EXISTS assigned(id TEXT PRIMARY KEY, product TEXT, duration TEXT, key TEXT,
            owner TEXT, date TEXT);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, name TEXT, created INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS products(name TEXT PRIMARY KEY, pos INTEGER);
        CREATE TABLE IF NOT EXISTS durations(label TEXT PRIMARY KEY, amount INTEGER, unit TEXT,
            price REAL, pos INTEGER);
        CREATE TABLE IF NOT EXISTS product_prices(product TEXT, duration TEXT, price REAL,
            PRIMARY KEY(product, duration));
        CREATE TABLE IF NOT EXISTS transactions(id TEXT PRIMARY KEY, time TEXT, user TEXT, kind TEXT,
            amount REAL, product TEXT, duration TEXT, qty INTEGER, by TEXT, keys TEXT, balance REAL, note TEXT);
        """)
        try:
            c.execute('ALTER TABLE sessions ADD COLUMN created INTEGER DEFAULT 0')
        except sqlite3.OperationalError:
            pass
        try:
            c.execute('ALTER TABLE users ADD COLUMN plain TEXT DEFAULT ""')
        except sqlite3.OperationalError:
            pass
        if not c.execute("SELECT 1 FROM users WHERE role = 'admin'").fetchone():
            admin_user = os.environ.get('ADMIN_USER', '').strip() or DEFAULT_ADMIN_USER
            env_pass = os.environ.get('ADMIN_PASS', '')
            admin_hash = generate_password_hash(env_pass) if env_pass else DEFAULT_ADMIN_PASS_HASH
            c.execute('INSERT INTO users(name, pass, role, coins) VALUES(?,?,?,?)', (admin_user, admin_hash, 'admin', 0))
        c.commit()

init_db()

def body():
    return request.get_json(silent=True) or {}

def current_user():
    t = request.headers.get('X-Token', '')
    if not t:
        return None
    with tx() as c:
        r = c.execute('SELECT s.token, s.created, u.name, u.role FROM sessions s '
                      'JOIN users u ON u.name = s.name WHERE s.token = ?', (t,)).fetchone()
        if not r:
            return None
        if int(time.time()) - int(r['created'] or 0) > SESSION_SECONDS:
            c.execute('DELETE FROM sessions WHERE token = ?', (t,))
            c.commit()
            return None
        return r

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
        return money(r['amount'])
    p = c.execute('SELECT price FROM product_prices WHERE product=? AND duration=?',
                  (product, duration)).fetchone()
    return money(p['price']) if p else None

def price_map(c, reseller):
    return {f"{p['product']}|{p['duration']}": money(p['amount']) for p in
            c.execute('SELECT product, duration, amount FROM prices WHERE reseller=?', (reseller,))}

def catalog(c):
    products = [r['name'] for r in c.execute('SELECT name FROM products ORDER BY pos, name')]
    details = [dict(r) for r in c.execute('SELECT label, amount, unit, price FROM durations ORDER BY pos, rowid')]
    details.sort(key=lambda d: (UNITS.index(d['unit']) if d['unit'] in UNITS else 99, d['amount'] or 0))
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

def record_tx(c, user, kind, amount, by, product='', duration='', qty=0, keys='', note=''):
    bal = c.execute('SELECT coins FROM users WHERE name = ?', (user,)).fetchone()['coins']
    c.execute('INSERT INTO transactions VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
              (uuid.uuid4().hex, datetime.now().strftime('%Y-%m-%d %H:%M'), user, kind, money(amount),
               product, duration, qty, by, keys, money(bal), note))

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
        c.execute('INSERT INTO sessions VALUES(?,?,?)', (token, u['name'], int(time.time())))
        c.commit()
    return jsonify({'token': token, 'name': u['name'], 'role': u['role'], 'expiresIn': SESSION_SECONDS})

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
        out = {'name': me['name'], 'role': me['role'], 'balance': money(me['coins']),
               'productPrices': [dict(r) for r in c.execute('SELECT product, duration, price FROM product_prices')],
               'products': products,
               'durations': [d['label'] for d in details], 'durationDetails': details, 'units': UNITS,
               'prices': price_map(c, me['name']),
               'myKeys': [dict(r) for r in c.execute(
                   'SELECT product, duration, key, owner, date FROM assigned WHERE owner = ? ORDER BY rowid DESC',
                   (me['name'],))],
               'myTransactions': [dict(r) for r in c.execute(
                   'SELECT * FROM transactions WHERE user = ? ORDER BY rowid DESC LIMIT 200', (me['name'],))]}
        subs = {}
        for r in c.execute('SELECT product, duration FROM product_prices'):
            subs.setdefault(r['product'], []).append(r['duration'])
        out['productSubs'] = subs
        if me['role'] == 'admin':
            out['allKeys'] = [dict(r) for r in c.execute(
                'SELECT product, duration, key, owner, date FROM assigned ORDER BY rowid DESC')]
            out['transactions'] = [dict(r) for r in c.execute(
                'SELECT * FROM transactions ORDER BY rowid DESC LIMIT 1000')]
            out['inventory'] = [dict(r) for r in c.execute(
                'SELECT product, duration, COUNT(*) AS count FROM inventory GROUP BY product, duration')]
            out['inventoryTotal'] = c.execute('SELECT COUNT(*) n FROM inventory').fetchone()['n']
            out['assignedTotal'] = c.execute('SELECT COUNT(*) n FROM assigned').fetchone()['n']
            out['resellers'] = [{'name': r['name'], 'balance': money(r['coins']), 'password': r['plain'] or '',
                                 'prices': price_map(c, r['name'])}
                                for r in c.execute("SELECT name, coins, plain FROM users WHERE role='reseller' ORDER BY rowid")]
    return jsonify(out)

@app.route('/api/stock', methods=['POST'])
def add_stock():
    u, err = need('admin')
    if err:
        return err
    d = body()
    lines = [k.strip() for k in (d.get('keys') or []) if k and str(k).strip()]
    if not lines:
        return jsonify({'error': 'Paste at least one existing key.'}), 400
    added = 0
    with tx() as c:
        if not valid_pair(c, d.get('product'), d.get('duration')):
            return jsonify({'error': 'Choose a valid product and duration.'}), 400
        seen = {r['key'].lower() for r in c.execute('SELECT key FROM inventory')}
        seen |= {r['key'].lower() for r in c.execute('SELECT key FROM assigned')}
        for key in lines:
            if key.lower() in seen:
                continue
            seen.add(key.lower())
            c.execute('INSERT INTO inventory VALUES(?,?,?,?)', (uuid.uuid4().hex, d['product'], d['duration'], key))
            added += 1
        c.commit()
    return jsonify({'added': added})

@app.route('/api/assign', methods=['POST'])
def assign():
    u, err = need()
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
        if price is None:
            return jsonify({'error': 'No price is set for this product and subscription yet.'}), 400
        avail = c.execute('SELECT * FROM inventory WHERE product=? AND duration=? ORDER BY rowid',
                          (product, duration)).fetchall()
        if len(avail) < qty:
            return jsonify({'error': f'Not enough keys in stock. Available: {len(avail)}'}), 400
        total = money(price * qty)
        if money(me['coins']) < total:
            return jsonify({'error': f'Insufficient balance. Required: ${total:.2f}'}), 400
        now = datetime.now().strftime('%Y-%m-%d %H:%M')
        out = []
        for row in avail[:qty]:
            c.execute('INSERT INTO assigned VALUES(?,?,?,?,?,?)',
                      (uuid.uuid4().hex, row['product'], row['duration'], row['key'], me['name'], now))
            c.execute('DELETE FROM inventory WHERE id = ?', (row['id'],))
            out.append(row['key'])
        c.execute('UPDATE users SET coins = coins - ? WHERE name = ?', (total, me['name']))
        record_tx(c, me['name'], 'purchase', -total, me['name'], product, duration, qty, '\n'.join(out))
        c.commit()
        bal = money(c.execute('SELECT coins FROM users WHERE name = ?', (me['name'],)).fetchone()['coins'])
    return jsonify({'keys': out, 'total': total, 'balance': bal, 'price': price})

@app.route('/api/resellers', methods=['POST'])
def create_reseller():
    u, err = need('admin')
    if err:
        return err
    d = body()
    name = (d.get('name') or '').strip()
    pw = d.get('pass') or ''
    coins = max(0.0, money(d.get('coins') or 0))
    if not name or not pw:
        return jsonify({'error': 'Enter username and password.'}), 400
    with tx() as c:
        if c.execute('SELECT 1 FROM users WHERE lower(name) = lower(?)', (name,)).fetchone():
            return jsonify({'error': 'Username already exists.'}), 400
        c.execute('INSERT INTO users(name, pass, role, coins, plain) VALUES(?,?,?,?,?)',
                  (name, generate_password_hash(pw), 'reseller', coins, pw))
        if coins > 0:
            record_tx(c, name, 'topup', coins, u['name'], note='Starting balance')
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
        amount = money(d.get('amount'))
    except (TypeError, ValueError):
        return jsonify({'error': 'Enter a valid price.'}), 400
    if amount < 0:
        return jsonify({'error': 'Enter a valid price.'}), 400
    with tx() as c:
        if not valid_pair(c, d.get('product'), d.get('duration')):
            return jsonify({'error': 'Choose a valid product and duration.'}), 400
        if not c.execute("SELECT 1 FROM users WHERE name = ? AND role = 'reseller'", (d.get('reseller'),)).fetchone():
            return jsonify({'error': 'Select a reseller.'}), 400
        c.execute('INSERT OR REPLACE INTO prices VALUES(?,?,?,?)', (d['reseller'], d['product'], d['duration'], amount))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/coins', methods=['POST'])
def change_coins():
    u, err = need('admin')
    if err:
        return err
    d = body()
    try:
        amount = money(d.get('amount'))
    except (TypeError, ValueError):
        amount = 0.0
    if amount <= 0:
        return jsonify({'error': 'Select an account and enter a valid amount.'}), 400
    mode = d.get('mode')
    note = (d.get('note') or '').strip()[:120]
    with tx() as c:
        r = c.execute('SELECT * FROM users WHERE name = ?', (d.get('reseller'),)).fetchone()
        if not r:
            return jsonify({'error': 'Select an account and enter a valid amount.'}), 400
        if mode == 'remove' and money(r['coins']) < amount:
            return jsonify({'error': 'Insufficient balance.'}), 400
        delta = amount if mode == 'add' else -amount
        c.execute('UPDATE users SET coins = coins + ? WHERE name = ?', (delta, r['name']))
        record_tx(c, r['name'], 'topup' if mode == 'add' else 'deduct', delta, u['name'], note=note)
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
            c.execute('DELETE FROM product_prices WHERE product = ?', (old,))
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
            c.execute('UPDATE product_prices SET product = ? WHERE product = ?', (new, old))
            c.execute('UPDATE transactions SET product = ? WHERE product = ?', (new, old))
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
        price = max(0.0, money(d.get('price') or 0))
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
                return jsonify({'error': "Remove this duration's keys from stock first."}), 400
            c.execute('DELETE FROM prices WHERE duration = ?', (old,))
            c.execute('DELETE FROM product_prices WHERE duration = ?', (old,))
            c.execute('DELETE FROM durations WHERE label = ?', (old,))
        else:
            d = body()
            try:
                label, amt = build_label(d.get('amount') or 1, d.get('unit'))
                price = max(0.0, money(d.get('price') or 0))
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
                c.execute('UPDATE product_prices SET duration = ? WHERE duration = ?', (label, old))
                c.execute('UPDATE transactions SET duration = ? WHERE duration = ?', (label, old))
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


@app.route('/api/product-subs', methods=['POST'])
def product_sub_add():
    u, err = need('admin')
    if err:
        return err
    d = body()
    if d.get('price') in (None, ''):
        return jsonify({'error': 'Enter a price.'}), 400
    try:
        label, amt = build_label(d.get('amount') or 1, d.get('unit'))
        price = money(d.get('price'))
    except (TypeError, ValueError):
        return jsonify({'error': 'Enter a valid time and price.'}), 400
    if price < 0:
        return jsonify({'error': 'Enter a valid price.'}), 400
    with tx() as c:
        if not c.execute('SELECT 1 FROM products WHERE name = ?', (d.get('product'),)).fetchone():
            return jsonify({'error': 'Choose a product first.'}), 400
        if not c.execute('SELECT 1 FROM durations WHERE label = ?', (label,)).fetchone():
            pos = c.execute('SELECT COALESCE(MAX(pos), -1) + 1 AS p FROM durations').fetchone()['p']
            c.execute('INSERT INTO durations VALUES(?,?,?,?,?)', (label, amt, d['unit'], 0, pos))
        c.execute('INSERT OR REPLACE INTO product_prices VALUES(?,?,?)', (d['product'], label, price))
        c.commit()
    return jsonify({'ok': True, 'label': label})

@app.route('/api/product-prices', methods=['POST', 'DELETE'])
def product_price():
    u, err = need('admin')
    if err:
        return err
    d = body()
    with tx() as c:
        if not valid_pair(c, d.get('product'), d.get('duration')):
            return jsonify({'error': 'Choose a valid product and subscription.'}), 400
        if request.method == 'DELETE':
            if c.execute('SELECT 1 FROM inventory WHERE product=? AND duration=?', (d['product'], d['duration'])).fetchone():
                return jsonify({'error': "Remove this subscription's keys from stock first."}), 400
            c.execute('DELETE FROM product_prices WHERE product=? AND duration=?', (d['product'], d['duration']))
            c.execute('DELETE FROM prices WHERE product=? AND duration=?', (d['product'], d['duration']))
            if not c.execute('SELECT 1 FROM product_prices WHERE duration=?', (d['duration'],)).fetchone() and \
               not c.execute('SELECT 1 FROM inventory WHERE duration=?', (d['duration'],)).fetchone():
                c.execute('DELETE FROM durations WHERE label=?', (d['duration'],))
        else:
            try:
                price = money(d.get('price'))
            except (TypeError, ValueError):
                return jsonify({'error': 'Enter a valid price.'}), 400
            if price < 0 or d.get('price') in (None, ''):
                return jsonify({'error': 'Enter a valid price.'}), 400
            c.execute('INSERT OR REPLACE INTO product_prices VALUES(?,?,?)', (d['product'], d['duration'], price))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/password', methods=['POST'])
def change_password():
    u, err = need()
    if err:
        return err
    d = body()
    new_pass = d.get('newPass') or ''
    if len(new_pass) < 6:
        return jsonify({'error': 'New password must be at least 6 characters.'}), 400
    with tx() as c:
        me = c.execute('SELECT * FROM users WHERE name = ?', (u['name'],)).fetchone()
        if not check_password_hash(me['pass'], d.get('currentPass') or ''):
            return jsonify({'error': 'Current password is wrong.'}), 400
        c.execute('UPDATE users SET pass = ?, plain = ? WHERE name = ?',
                  (generate_password_hash(new_pass), new_pass, me['name']))
        c.commit()
    return jsonify({'ok': True})

BACKUP_TABLES = ['users', 'products', 'durations', 'product_prices', 'prices', 'inventory', 'assigned', 'transactions']

@app.route('/api/admin/backup')
def make_backup():
    u, err = need('admin')
    if err:
        return err
    data = {'app': 'ShadowXcheatZz dashboard', 'version': 2, 'created': datetime.now().isoformat(timespec='seconds')}
    with tx() as c:
        for t in BACKUP_TABLES:
            data[t] = [dict(r) for r in c.execute(f'SELECT * FROM {t}')]
    fname = 'ShadowX-backup-' + datetime.now().strftime('%Y%m%d-%H%M') + '.json'
    return Response(json.dumps(data, indent=1), mimetype='application/json',
                    headers={'Content-Disposition': f'attachment; filename="{fname}"'})

@app.route('/api/admin/restore', methods=['POST'])
def restore_backup():
    u, err = need('admin')
    if err:
        return err
    data = body()
    if data.get('app') != 'ShadowXcheatZz dashboard':
        return jsonify({'error': 'This file is not a dashboard backup.'}), 400
    counts = {}
    with tx() as c:
        n = 0
        for r in data.get('users', []):
            if r.get('role') != 'reseller':
                continue
            c.execute('INSERT OR REPLACE INTO users(name, pass, role, coins, plain) VALUES(?,?,?,?,?)',
                      (r['name'], r['pass'], 'reseller', money(r.get('coins')), r.get('plain') or ''))
            n += 1
        counts['accounts'] = n
        for t, cols, key in [('products', 2, 'name'), ('durations', 5, 'label'),
                             ('product_prices', 3, None), ('prices', 4, None)]:
            rows = data.get(t, [])
            for r in rows:
                vals = tuple(r.get(k) for k in r.keys())
                c.execute(f"INSERT OR REPLACE INTO {t}({', '.join(r.keys())}) VALUES({', '.join('?' * len(r))})", vals)
            counts[t] = len(rows)
        for t in ['inventory', 'assigned', 'transactions']:
            rows = data.get(t, [])
            for r in rows:
                c.execute(f"INSERT OR IGNORE INTO {t}({', '.join(r.keys())}) VALUES({', '.join('?' * len(r))})",
                          tuple(r.values()))
            counts[t] = len(rows)
        c.commit()
    return jsonify({'ok': True, 'counts': counts})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
