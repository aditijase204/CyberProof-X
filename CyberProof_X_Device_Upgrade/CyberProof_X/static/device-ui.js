"use strict";
let deviceScope="demo",deviceData=null,deviceLoad=0,deviceSelected="",deviceFilter="all";
const deviceLabels={priority:"Priority lead",review:"Needs review",context:"Context only"};
const deviceColors={priority:"#ff8ba6",review:"#ffc785",context:"#74e8cd"};
const compactDevice=id=>id.slice(0,12)+"…"+id.slice(-4);
function deviceHero(){
 return '<section class="hero network-hero"><video muted loop playsinline poster="/static/reconstruction.jpg" src="/static/reconstruction.mp4" '+(motion?'autoplay':'')+'></video><div class="hero-content"><h1>Device intelligence.<br><em>Trace recurring sessions.</em></h1><p>Connect authorized session records to complaint evidence and prioritize recurring device tokens without treating shared networks as identity.</p><div class="hero-actions">'+button("Load synthetic device demo","device-demo","primary")+button("Refresh analysis","device-refresh")+'</div></div></section>';
}
async function loadDevices(){
 const seq=++deviceLoad;deviceData=null;if(view==="devices")render();
 try{
   const data=await api("/api/devices?scope="+deviceScope);
   if(seq!==deviceLoad)return;deviceData=data;
   if(!data.devices.some(d=>d.id===deviceSelected))deviceSelected=data.devices[0]?.id||"";
   if(view==="devices")render();
 }catch(err){if(seq===deviceLoad){deviceData={error:err.message};if(view==="devices")render();notice(err.message,true);}}
}
function deviceCase(id){return deviceData?.cases.find(c=>c.id===id)?.title||id;}
function deviceTag(d){return tag(deviceLabels[d.level],d.level==="priority"?"bad":d.level==="review"?"warn":"ok");}
function deviceList(d){
 return '<button class="device-card '+(deviceSelected===d.id?'selected':'')+'" data-action="device-select" data-id="'+e(d.id)+'" style="--risk:'+deviceColors[d.level]+'"><span class="device-card-top">'+deviceTag(d)+'<b>'+d.score+'<small> / 100 pts</small></b></span><strong class="mono">'+e(compactDevice(d.id))+'</strong><span class="device-card-bar"><i style="width:'+d.score+'%"></i></span><span class="small">'+d.events.length+' unique events · '+d.cases.length+' cases · '+d.flagged_accounts+' flagged account tokens</span></button>';
}
function deviceRadar(d){
 const title=d.cases.length===1?"Linked case":"Linked cases";
 return '<div class="device-radar" style="--risk:'+deviceColors[d.level]+';--score:'+d.score+'%"><div class="radar-orbit '+(!motion?'paused':'')+'"><i></i><i></i><i></i></div><div class="device-dial"><span class="device-symbol" aria-hidden="true">▦</span><b>'+d.score+'<small>/100</small></b><span>LEAD POINTS</span></div><div class="device-radar-info">'+deviceTag(d)+'<strong>'+e(compactDevice(d.id))+'</strong><span class="mono">'+e(d.id)+'</span></div></div><div class="device-stat-row"><div><b>'+d.flagged_cases.length+'</b><span>Independent flagged cases</span></div><div><b>'+d.flagged_accounts+'</b><span>Flagged account tokens</span></div><div><b>'+d.flagged_events+'</b><span>Flagged initiating events</span></div></div><div class="device-reasons"><h3>Why this device was ranked</h3>'+(d.reasons.length?d.reasons.map(r=>'<div class="reason"><span>'+e(r.label)+'</span><b>+'+r.points+'</b></div>').join(''):'<p class="small">No fraud-labelled or disputed initiating event. Shared IP, victim activity and normal sessions add zero points.</p>')+'</div><div class="device-links"><h3>'+title+'</h3>'+d.cases.map(id=>'<button class="button subtle" data-action="device-case" data-case="'+e(id)+'"><span>'+e(deviceCase(id))+'</span>'+tag(d.flagged_cases.includes(id)?"FLAGGED EVENT":"CONTEXT",d.flagged_cases.includes(id)?"warn":"")+'</button>').join('')+'</div>';
}
function deviceEvents(d){
 return '<div class="device-event-list">'+d.events.map(x=>'<article class="device-event"><div class="device-event-top"><time>'+e(x.timestamp.replace("T"," ").replace("+00:00"," UTC"))+'</time>'+tag(x.role==="initiator"&&["fraud_labeled","disputed"].includes(x.outcome)?x.outcome.replaceAll("_"," "):x.role+" / "+x.outcome,x.role==="initiator"&&x.outcome==="fraud_labeled"?"bad":x.role==="initiator"&&x.outcome==="disputed"?"warn":"")+'</div><div class="small">Role: '+e(x.role)+' · Outcome: '+e(x.outcome.replaceAll("_"," "))+'</div><div class="mono" title="'+e(x.account)+'">'+e(compactDevice(x.event))+' · '+e(compactDevice(x.account))+(x.ip?' · '+e(compactDevice(x.ip)):'')+'</div>'+netCites(x.cites)+'</article>').join('')+'</div>';
}
function deviceView(){
 const controls='<div class="scope-bar"><label>Evidence scope <select id="deviceScope"><option value="demo" '+(deviceScope==="demo"?"selected":"")+'>Synthetic sandbox</option><option value="local" '+(deviceScope==="local"?"selected":"")+'>Authorized local cases</option></select></label><span>Local cases require Evidence vault opt-in; device tokens are masked per scope.</span><a class="button subtle" href="/api/devices/template">CSV template</a><a class="button subtle" href="/api/devices/export?scope='+e(deviceScope)+'">Export masked leads</a></div>';
 if(!deviceData||deviceData.error)return deviceHero()+controls+empty(deviceData?.error||"Analyzing verified device session records…");
 const n=deviceData,d=n.devices.find(x=>x.id===deviceSelected);
 const imports=panel("Import device logs","Select a local investigation, then upload provider-authorized CSV records using the schema.",'<p class="small">Provider-issued device token + issuer define the comparison key. CSV columns: issuer, event_id, timestamp, device_id, account_id, ip_address, role, outcome.</p><p class="small">Roles: initiator / victim / unknown. Outcomes: fraud_labeled / disputed / legitimate / unknown. ISO 8601 timestamp with timezone. IP may be blank.</p><div class="actions device-import"><button class="button primary" data-action="go-evidence">Open Evidence vault</button><a class="button subtle" href="/api/devices/template">Download template</a></div><p class="footer-note">In Evidence vault, choose “Device / session log (CSV)”, ingest and hash, then opt into local network. Do not upload passwords, raw hardware IDs or real victim details in the demo.</p>');
 let list=n.devices.filter(x=>deviceFilter==="all"||x.level===deviceFilter);
 let board=d?'<div class="device-layout">'+panel("Device leads",n.devices.length+' distinct issuer-scoped device tokens','<div class="field"><select id="deviceFilter"><option value="all" '+(deviceFilter==="all"?"selected":"")+'>All devices</option><option value="priority" '+(deviceFilter==="priority"?"selected":"")+'>Priority leads</option><option value="review" '+(deviceFilter==="review"?"selected":"")+'>Review only</option><option value="context" '+(deviceFilter==="context"?"selected":"")+'>Context only</option></select></div><div class="device-card-list">'+(list.length?list.map(deviceList).join(""):empty("No devices match this filter."))+'</div>')+panel("Device lead profile","Pseudonymous session identifier · deterministic, explainable ranking",deviceRadar(d))+'</div>'+panel("Session reconstruction","Unique provider event IDs, in UTC. Select an evidence reference to inspect the original CSV line.",deviceEvents(d)):empty("No verified device logs in this scope. Load the synthetic device demo or import your own authorized CSV.");
 const networks=n.shared_networks.length?n.shared_networks.map(x=>'<div class="device-network"><div><b class="mono">'+e(compactDevice(x.id))+'</b><span class="small">'+x.devices.length+' distinct device tokens</span></div><div class="cite-chips">'+x.devices.map(id=>button(compactDevice(id),"device-select","subtle",'data-id="'+e(id)+'"')).join("")+'</div><p class="small">No risk points assigned for network overlap.</p></div>').join(""):empty("No shared IP references across distinct device tokens.");
 const integrityDetails=[...n.conflicts.map(x=>'<div class="finding danger"><b>'+e(compactDevice(x.event))+'</b><p>'+e(x.reason)+'</p>'+netCites(x.cites)+'</div>'),...[...n.invalid,...n.excluded].map(x=>'<div class="finding"><b>'+e(x.source)+'</b><p>'+e(x.reason)+'</p></div>')].join("");
 return deviceHero()+controls+'<div class="metrics">'+metric("DEVICE TOKENS",n.devices.length,n.source_count+" hash-verified CSV sources","cyan")+metric("PRIORITY LEADS",n.levels.priority||0,"Analyst review required","red")+metric("UNIQUE SESSIONS",n.unique_events,n.duplicates+" repeated records ignored")+metric("SHARED NETWORKS",n.shared_networks.length,"Context only; never scored","green")+'</div>'+board+'<div class="device-bottom">'+panel("Shared network safeguard","An IP can be shared; it is not a unique device identifier.",networks)+panel("Event quality checks",n.records+" imported rows · "+n.conflicts.length+" conflicting event IDs · "+n.excluded.length+" integrity exclusions",integrityDetails||empty("No conflicting event records or invalid CSV sources."))+'</div>'+imports+'<p class="footer-note device-disclaimer">'+e(n.disclaimer)+'</p>';
}
document.addEventListener("change",ev=>{
 if(ev.target.id==="deviceScope"){deviceScope=ev.target.value;deviceSelected="";deviceFilter="all";loadDevices();}
 if(ev.target.id==="deviceFilter"){deviceFilter=ev.target.value;const selected=deviceData.devices.find(d=>d.id===deviceSelected);if(deviceFilter!=="all"&&selected?.level!==deviceFilter)deviceSelected=deviceData.devices.find(d=>d.level===deviceFilter)?.id||deviceSelected;render();}
});
document.addEventListener("click",async ev=>{
 const b=ev.target.closest("[data-action]");if(!b||!b.dataset.action.startsWith("device-"))return;
 try{
  if(b.dataset.action==="device-demo"){setBusy(b,true);const r=await api("/api/devices/demo",{});deviceScope="demo";deviceFilter="all";deviceSelected="";await refreshInit();if(current()||cases.length){state=await api("/api/case?id="+encodeURIComponent(current()?.id||cases[0].id));updateDropdown();}await loadDevices();notice(r.added?r.added+" synthetic logs added and hashed. Cases are fictional.":"Synthetic logs already present.");}
  if(b.dataset.action==="device-refresh")await loadDevices();
  if(b.dataset.action==="device-select"){deviceSelected=b.dataset.id;const row=deviceData.devices.find(d=>d.id===deviceSelected);if(deviceFilter!=="all"&&row?.level!==deviceFilter)deviceFilter="all";render();$("#content .device-layout")?.scrollIntoView({behavior:motion?"smooth":"instant",block:"start"});}
  if(b.dataset.action==="device-case"){await openCase(b.dataset.case);go("overview");notice("Opened linked case. Device lead is not proof of identity.");}
 }catch(err){notice(err.message,true);}finally{setBusy(b,false);}
});
