const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let selected = [];
async function api(path, data) {
  const response = await fetch(path, data ? {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)} : {});
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Request failed');
  return result;
}
function message(s) { $('#message').textContent=s; }
async function load() {
  const data=await api('/api/data');
  const bins=data.bins, routes=data.routes;
  $('#stats').innerHTML = [['Total bins',bins.length],['Needs collection',bins.filter(b=>b.fill>=80).length],['Active routes',routes.filter(r=>r.status==='assigned').length]].map(([k,v])=>`<div class="stat"><span>${k}</span><strong>${v}</strong></div>`).join('');
  $('#bins').innerHTML = bins.length ? bins.map(b=>`<article><div class="row"><label class="select"><input type="checkbox" data-select="${b.id}" ${selected.includes(b.id)?'checked':''}> Select</label><span class="pill ${b.fill>=80?'urgent':''}">${b.fill>=80?'Needs collection':'Normal'}</span></div><h3>${esc(b.name)}</h3><p class="muted">${esc(b.location)}</p><div class="bar"><span style="width:${b.fill}%"></span></div><form class="fillForm" data-id="${b.id}"><label>Fill level <input type="number" name="fill" min="0" max="100" value="${b.fill}" required> %</label><button class="secondary">Update</button></form></article>`).join('') : '<p class="muted">No bins yet. Add your first bin above.</p>';
  $('#routes').innerHTML = routes.length ? routes.map(r=>`<article><div class="row"><h3>Route #${r.id}</h3><span class="pill">${esc(r.status)}</span></div><p>Driver: ${esc(r.driver)}</p><ol>${r.stops.map(s=>`<li>${esc(s.name)} · ${esc(s.location)} ${s.collected?'✓':`<button class="secondary collect" data-route="${r.id}" data-bin="${s.bin_id}">Mark collected</button>`}</li>`).join('')}</ol></article>`).join('') : '<p class="muted">No routes created yet.</p>';
}
async function run(fn) { try { await fn(); message('Saved successfully.'); await load(); } catch(e) { message(e.message); } }
$('#binForm').onsubmit=e=>{e.preventDefault(); const f=new FormData(e.target); run(async()=>{await api('/api/bins',{name:f.get('name'),location:f.get('location'),fill:Number(f.get('fill'))});e.target.reset();});};
$('#routeForm').onsubmit=e=>{e.preventDefault();const f=new FormData(e.target);run(async()=>{await api('/api/routes',{driver:f.get('driver'),bin_ids:selected});selected=[];e.target.reset();});};
$('#bins').onchange=e=>{if(e.target.matches('[data-select]')) { const id=Number(e.target.dataset.select); selected=e.target.checked?[...selected,id]:selected.filter(x=>x!==id); }};
$('#bins').onsubmit=e=>{if(e.target.matches('.fillForm')) {e.preventDefault();run(()=>api('/api/fill',{id:Number(e.target.dataset.id),fill:Number(new FormData(e.target).get('fill'))}));}};
$('#routes').onclick=e=>{if(e.target.matches('.collect')) run(()=>api('/api/collect',{route_id:Number(e.target.dataset.route),bin_id:Number(e.target.dataset.bin)}));};
load().catch(e=>message(e.message));
