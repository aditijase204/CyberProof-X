"use strict";
let netScope="demo",netData=null,netLoad=0,arena=null,netFilter="all",netQuery="",netSelected="",netZoom=1,netOffset={x:0,y:0};
const familyColors={beneficiary:"#ffbf80",domain:"#63edff",contact:"#fa87df",candidate:"#a88aff"};
const familyNames={beneficiary:"Payment destination",domain:"Reported website",contact:"Reported contact"};
const groupColors=["#b7a0ff","#5ce7dd","#f8a0d9","#ffd18a","#79aafa"];
function networkHero(){
 return '<section class="hero network-hero"><video muted loop playsinline poster="/static/reconstruction.jpg" src="/static/reconstruction.mp4" '+(motion?"autoplay":"")+'></video><div class="hero-content"><div class="eyebrow">CROSS-CASE INTELLIGENCE</div><h1>One incident.<br><em>A larger pattern.</em></h1><p>Connect independently reported payment destinations, domains and contacts. Follow the evidence, not a black-box accusation.</p><div class="hero-actions">'+button("Run resilience test","go-resilience","primary")+button("Refresh intelligence","net-refresh")+button("Device intelligence","go-devices")+'</div></div><span class="hero-foot">SYNTHETIC RECONSTRUCTION • ORIGINAL MOTION STUDY</span></section>';
}
async function loadNetwork(){
 const id=++netLoad;netData=null;if(view==="network")render();
 try{const data=await api("/api/network?scope="+netScope);if(id!==netLoad)return;netData=data;if(view==="network")render();}
 catch(err){if(id===netLoad){netData={error:err.message};if(view==="network")render();notice(err.message,true);}}
}
async function loadArena(){
 try{arena=await api("/api/resilience");if(view==="resilience")render();}catch(err){arena={error:err.message};if(view==="resilience")render();notice(err.message,true);}
}
function netCites(cs){
 return '<div class="cite-chips">'+cs.map(c=>'<button class="cite-chip" data-action="net-source" data-case="'+e(c.case)+'" data-source="'+e(c.source)+'" data-line="'+e(c.line)+'" title="Open source and line">'+e(c.source)+' · L'+e(c.line)+'</button>').join("")+'</div>';
}
function pairCard(p){
 const h=netData.history.filter(x=>x.a===p.a&&x.b===p.b).at(-1);
 const ind=p.indicators.map(i=>'<div class="indicator"><b style="color:'+familyColors[i.type]+'">'+e(familyNames[i.type])+' · '+e(i.label)+'</b>'+netCites(i.cites)+'</div>').join("");
 const con=p.concepts.map(c=>'<div class="indicator"><b>'+e(c.concept.replaceAll("_"," "))+'</b>'+netCites(c.cites)+'</div>').join("");
 return '<article class="pair-card" data-pair="'+e(p.a+"|"+p.b)+'"><div class="pair-top">'+tag(p.status==="candidate"?"Candidate association":"Review only",p.status==="candidate"?"ok":"demo")+'<span class="score">'+p.score+' <small>points</small></span></div><h3>'+e(p.a_title)+' <span>↔</span> '+e(p.b_title)+'</h3><p class="small">'+e(p.reason)+'</p><div class="pair-stats"><span>'+p.families.length+' matching families</span><span>Lexical similarity '+Math.round(p.lexical_similarity*100)+'%</span></div>'+ind+(con?'<details><summary>Shared narrative concepts</summary>'+con+'</details>':'')+(p.duplicates.length?'<p class="inline-warning">Copy warning: '+p.duplicates.length+' byte-identical source(s). These are not independent corroboration.</p>':'')+(h?'<p class="small">Latest analyst decision: '+e(h.decision)+' · '+e(h.reason)+'</p>':'')+'<div class="actions">'+button("Focus in graph","net-focus","subtle",'data-a="'+e(p.a)+'"')+button("Record review","net-review","subtle",'data-a="'+e(p.a)+'" data-b="'+e(p.b)+'"')+'</div></article>';
}
function filteredPairs(){return (netData?.pairs||[]).filter(p=>(netFilter==="all"||p.status===netFilter)&&(!netSelected||p.a===netSelected||p.b===netSelected||p.indicators.some(i=>i.id===netSelected))&&(!netQuery||[p.a_title,p.b_title,...p.indicators.map(i=>i.label)].join(" ").toLowerCase().includes(netQuery.toLowerCase())));}
function renderPairList(){const el=$("#pairList");if(el){const ps=filteredPairs();el.innerHTML=ps.length?ps.map(pairCard).join(""):empty("No matching associations. Clear selection or change filter.");$("#pairCount").textContent=ps.length+" matching pairs";}}
function networkView(){
 const controls='<div class="scope-bar"><label>Evidence scope <select id="netScope"><option value="demo" '+(netScope==="demo"?"selected":"")+'>Synthetic sandbox</option><option value="local" '+(netScope==="local"?"selected":"")+'>Authorized local cases</option></select></label><span>Demo and local evidence never mix. Local cases require explicit opt-in.</span>'+button("Export masked leads","net-export")+'</div>';
 if(!netData||netData.error)return networkHero()+controls+empty(netData?.error||"Computing evidence associations…");
 const n=netData;
 const g='<div class="constellation-frame"><canvas id="constellation" aria-label="Interactive cross-case evidence network"></canvas><div class="constellation-hud"><div class="small">NETWORK VIEW</div><strong>'+n.graph.nodes.length+' nodes / '+n.graph.edges.length+' links</strong><span>Drag nodes or background · scroll to zoom · click to inspect</span></div><div class="graph-tools">'+button("−","net-minus")+button("+","net-plus")+button("Reset","net-reset")+'</div><div id="constellation-tip" class="constellation-tip">Select a node to inspect its supporting associations.</div></div><div class="legend network-legend"><span><i style="background:#b7a0ff"></i>Candidate link</span><span><i style="background:#ffbf80"></i>Destination</span><span><i style="background:#63edff"></i>Website</span><span><i style="background:#fa87df"></i>Contact</span></div>';
 return networkHero()+controls+'<div class="metrics">'+metric("CASES IN SCOPE",n.cases,"Authorized and integrity checked")+metric("CANDIDATE PAIRS",n.candidate_count,"Evidence fusion","cyan")+metric("CONNECTED GROUPS",n.groups.length,"Candidate links only")+metric("REVIEW ONLY",n.review_count,"Not auto-grouped","red")+'</div>'+panel("Network constellation","Clusters and bridges reflect reported indicators. Drag, zoom and inspect exact source lines.",g,tag("SOURCE-LINKED","ok"))+'<div class="net-groups">'+n.groups.map((g,i)=>'<div class="group-card" style="--group:'+groupColors[i%groupColors.length]+'"><b>Group '+e(g.id)+'</b><span>'+g.cases.length+' cases</span><div>'+g.cases.map(id=>button(n.graph.nodes.find(x=>x.id===id).label,"net-focus","subtle",'data-a="'+e(id)+'"')).join("")+'</div></div>').join("")+'</div>'+panel("Association review","Candidate ≠ confirmed fraud. Every link needs human verification.",'<div class="scope-bar filter-bar"><select id="netFilter"><option value="all" '+(netFilter==="all"?"selected":"")+'>All leads</option><option value="candidate" '+(netFilter==="candidate"?"selected":"")+'>Candidate only</option><option value="review" '+(netFilter==="review"?"selected":"")+'>Review only</option></select><input id="netQuery" placeholder="Search case / masked indicator" value="'+e(netQuery)+'">'+button("Clear selection","net-clear")+'<span id="pairCount"></span></div><div class="pair-list" id="pairList"></div>')+panel("Analyst decision ledger","Append-only hash-linked review history in the encrypted vault.",'<p>'+tag(n.audit_ok===false?"Ledger mismatch":"Ledger consistent",n.audit_ok===false?"bad":"ok")+'</p>'+(n.history.length?'<div class="rows"><table><thead><tr><th>UTC</th><th>Pair</th><th>Decision</th><th>Reason</th><th>Snapshot</th></tr></thead><tbody>'+n.history.slice().reverse().map(h=>'<tr><td>'+e(h.at)+'</td><td class="mono">'+e(h.a)+' / '+e(h.b)+'</td><td>'+e(h.decision)+'</td><td>'+e(h.reason)+'</td><td class="mono">'+e(h.evidence_snapshot_hash.slice(0,16))+'…</td></tr>').join("")+'</tbody></table></div>':empty("No analyst decisions recorded.")))+'<p class="footer-note">'+e(n.disclaimer)+'</p>';
}
function drawConstellation(){
 const canvas=$("#constellation");if(!canvas||!netData?.graph)return;const ctx=canvas.getContext("2d"),g=netData.graph;
 const pos=new Map(),caseNodes=g.nodes.filter(n=>n.type==="case"),groups=netData.groups;
 const W=1000,H=530;const ungrouped=caseNodes.filter(n=>!n.group);
 const count=groups.length+(ungrouped.length?1:0);
 const hubs=[];
 const slots=Math.max(count,1),cols=Math.min(3,slots),rows=Math.ceil(slots/cols);
 for(let i=0;i<slots;i++){let cx=(i%cols+.5)*W/cols,cy=(Math.floor(i/cols)+.5)*H/rows;hubs.push({x:cx,y:cy});}
 groups.forEach((grp,i)=>{const hub=hubs[i],n=grp.cases.length;grp.cases.forEach((id,j)=>{let a=-Math.PI/2+j*Math.PI*2/n;pos.set(id,{x:hub.x+Math.cos(a)*Math.min(86,30+n*10),y:hub.y+Math.sin(a)*Math.min(95,35+n*9)});});});
 ungrouped.forEach((node,i)=>{let hub=hubs[groups.length]||{x:500,y:230};let n=ungrouped.length,a=-Math.PI/2+i*Math.PI*2/n;pos.set(node.id,{x:hub.x+Math.cos(a)*105,y:hub.y+Math.sin(a)*120});});
 const entities=g.nodes.filter(n=>n.type!=="case");
 entities.forEach((node,i)=>{let linked=g.edges.filter(x=>x.b===node.id).map(x=>pos.get(x.a)).filter(Boolean);let x=linked.reduce((a,b)=>a+b.x,0)/(linked.length||1),y=linked.reduce((a,b)=>a+b.y,0)/(linked.length||1);let a=i*2.399963;pos.set(node.id,{x:x+Math.cos(a)*(62+i%3*17),y:y+Math.sin(a)*(62+i%3*17)});});
 // Lightweight collision relaxation keeps labels and nodes distinct.
 for(let t=0;t<50;t++){for(let i=0;i<g.nodes.length;i++)for(let j=i+1;j<g.nodes.length;j++){let a=pos.get(g.nodes[i].id),b=pos.get(g.nodes[j].id),dx=b.x-a.x,dy=b.y-a.y,d=Math.hypot(dx,dy)||1;if(d<65){let k=(65-d)*.09; a.x-=dx/d*k;a.y-=dy/d*k;b.x+=dx/d*k;b.y+=dy/d*k;}}for(let p of pos.values()){p.x=Math.max(65,Math.min(W-65,p.x));p.y=Math.max(65,Math.min(H-65,p.y));}}
 let hit=[],drag=null,scale=1,ox=0,oy=0;
 function frame(t=0){
  if(!canvas.isConnected)return;const rect=canvas.getBoundingClientRect(),dpr=Math.min(devicePixelRatio||1,2);if(!rect.width||!rect.height)return;
  if(canvas.width!==Math.round(rect.width*dpr)||canvas.height!==Math.round(rect.height*dpr)){canvas.width=Math.round(rect.width*dpr);canvas.height=Math.round(rect.height*dpr);}
  ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,rect.width,rect.height);
  scale=Math.min(rect.width/W,rect.height/H)*netZoom;ox=(rect.width-W*scale)/2+netOffset.x;oy=(rect.height-H*scale)/2+netOffset.y;ctx.translate(ox,oy);ctx.scale(scale,scale);
  ctx.strokeStyle="#9d83e815";ctx.lineWidth=1;for(let x=-1000;x<2000;x+=32){ctx.beginPath();ctx.moveTo(x,-1000);ctx.lineTo(x,2000);ctx.stroke();}for(let y=-1000;y<2000;y+=32){ctx.beginPath();ctx.moveTo(-1000,y);ctx.lineTo(2000,y);ctx.stroke();}
  groups.forEach((grp,i)=>{const pts=grp.cases.map(id=>pos.get(id));let x=pts.reduce((a,p)=>a+p.x,0)/pts.length,y=pts.reduce((a,p)=>a+p.y,0)/pts.length,r=Math.max(...pts.map(p=>Math.hypot(p.x-x,p.y-y)))+58,c=groupColors[i%groupColors.length];let grad=ctx.createRadialGradient(x,y,0,x,y,r);grad.addColorStop(0,c+"25");grad.addColorStop(1,c+"03");ctx.fillStyle=grad;ctx.strokeStyle=c+"55";ctx.setLineDash([5,9]);ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill();ctx.stroke();ctx.setLineDash([]);ctx.fillStyle=c;ctx.font="bold 11px Segoe UI";ctx.textAlign="center";ctx.fillText("GROUP "+grp.id,x,y-r+18);});
  g.edges.forEach((ed,i)=>{let a=pos.get(ed.a),b=pos.get(ed.b),col=familyColors[ed.kind]||"#b7a0ff";if(!a||!b)return;let focus=!netSelected||ed.a===netSelected||ed.b===netSelected;ctx.globalAlpha=focus?1:.22;ctx.strokeStyle=col+(ed.kind==="candidate"?"a0":"68");ctx.lineWidth=ed.kind==="candidate"?2.8:1.5;ctx.setLineDash(ed.kind==="candidate"?[]:[4,6]);ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.stroke();ctx.setLineDash([]);if(motion&&focus){let ph=(t/1900+i*.137)%1;ctx.fillStyle=col;ctx.shadowColor=col;ctx.shadowBlur=10;ctx.beginPath();ctx.arc(a.x+(b.x-a.x)*ph,a.y+(b.y-a.y)*ph,2.5,0,7);ctx.fill();ctx.shadowBlur=0;}ctx.globalAlpha=1;});
  hit=[];
  g.nodes.forEach((n,i)=>{let p=pos.get(n.id),isCase=n.type==="case",col=isCase?(n.group?groupColors[groups.findIndex(x=>x.id===n.group)%groupColors.length]:"#9294b8"):familyColors[n.type],r=isCase?22:13,selected=netSelected===n.id;
    ctx.save();ctx.translate(p.x,p.y);ctx.shadowColor=col;ctx.shadowBlur=selected?30:13;ctx.fillStyle="#1f1534";ctx.strokeStyle=col;ctx.lineWidth=selected?3:1.7;ctx.beginPath();if(isCase){for(let k=0;k<6;k++){let a=k*Math.PI/3-Math.PI/2;let x=Math.cos(a)*r,y=Math.sin(a)*r;k?ctx.lineTo(x,y):ctx.moveTo(x,y);}}else{ctx.moveTo(0,-r);ctx.lineTo(r,0);ctx.lineTo(0,r);ctx.lineTo(-r,0);}ctx.closePath();ctx.fill();ctx.stroke();ctx.shadowBlur=0;ctx.fillStyle=col;ctx.textAlign="center";ctx.textBaseline="middle";ctx.font="bold 10px Segoe UI";ctx.fillText(isCase?"C"+(caseNodes.indexOf(n)+1):({beneficiary:"₹",contact:"@",domain:"W"}[n.type]),0,0);ctx.font="600 11px Segoe UI";ctx.fillStyle="#eee7ff";ctx.fillText(n.label.length>25?n.label.slice(0,23)+"…":n.label,0,r+14);ctx.restore();hit.push({id:n.id,x:p.x,y:p.y,r:r+8});});
  if(motion)graphRaf=requestAnimationFrame(frame);
 }
 function repaint(){if(!motion)frame();}
 function point(ev){let b=canvas.getBoundingClientRect();return {x:(ev.clientX-b.left-ox)/scale,y:(ev.clientY-b.top-oy)/scale};}
 canvas.onpointerdown=ev=>{const p=point(ev),h=hit.find(h=>Math.hypot(h.x-p.x,h.y-p.y)<h.r);drag={id:h?.id,x:ev.clientX,y:ev.clientY,m:false};canvas.setPointerCapture(ev.pointerId);};
 canvas.onpointermove=ev=>{if(!drag)return;let dx=ev.clientX-drag.x,dy=ev.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>2)drag.m=true;drag.x=ev.clientX;drag.y=ev.clientY;if(drag.id){let p=pos.get(drag.id);p.x+=dx/scale;p.y+=dy/scale;}else{netOffset.x+=dx;netOffset.y+=dy;}repaint();};
 canvas.onpointerup=ev=>{if(drag&&!drag.m){netSelected=drag.id||"";const n=g.nodes.find(x=>x.id===netSelected);$("#constellation-tip").textContent=n?n.label+" · "+(n.type==="case"?n.docs+" verified source(s)":n.detail):"Select a node to inspect its supporting associations.";renderPairList();repaint();}drag=null;};
 canvas.onpointercancel=()=>drag=null;
 canvas.onwheel=ev=>{ev.preventDefault();netZoom=Math.max(.55,Math.min(3,netZoom*(ev.deltaY<0?1.13:.88)));repaint();};
 frame(0);renderPairList();
}
function resilienceView(){
 if(!arena||arena.error)return heading("Resilience arena","Synthetic controlled benchmark.")+empty(arena?.error||"Running labelled fixture…");
 const base=arena.results[0];
 const card=(r)=>'<article class="scenario"><h3>'+e(r.name)+'</h3><p class="small">'+(r.omitted.length?"Omitted: "+e(r.omitted.join(", ")):"Every evidence family available")+'</p>'+["precision","recall","f1"].map(k=>'<div class="benchline"><span>'+e(k==="f1"?"F1":k)+'</span><div class="benchtracks"><div class="benchtrack"><i style="width:'+r.baseline[k]+'%;background:#64748b"></i><b>'+r.baseline[k]+'%</b></div><div class="benchtrack"><i style="width:'+r.fusion[k]+'%;background:linear-gradient(90deg,#8156ee,#dfb3ff)"></i><b>'+r.fusion[k]+'%</b></div></div></div>').join("")+'<div class="small">Fusion: '+r.fusion.tp+' TP · '+r.fusion.fp+' FP · '+r.fusion.fn+' FN · '+r.fusion.tn+' TN</div></article>';
 return heading("Resilience arena","Re-run the same labelled fixture with missing evidence families.",button("Re-run benchmark","net-benchmark","primary"))+'<div class="metrics">'+metric("SYNTHETIC CASES",arena.cases,"Hand-written")+metric("TRUE POSITIVE PAIRS",arena.positive_pairs,"Known fixture labels")+metric("EXACT-MATCH F1",base.baseline.f1+"%","Internal baseline")+metric("FUSION F1",base.fusion.f1+"%","Complete fixture","cyan")+'</div>'+panel("Evidence ablation","Grey: any exact family match. Purple: evidence fusion. Lower recall is possible when signals disappear.",'<div class="scenario-grid">'+arena.results.map(card).join("")+'</div>')+'<p class="inline-warning">'+e(arena.disclaimer)+' No accuracy claims on real fraud data.</p>';
}
document.addEventListener("change",ev=>{if(ev.target.id==="netScope"){netScope=ev.target.value;netSelected="";netFilter="all";netQuery="";loadNetwork();}if(ev.target.id==="netFilter"){netFilter=ev.target.value;renderPairList();}});
document.addEventListener("input",ev=>{if(ev.target.id==="netQuery"){netQuery=ev.target.value;renderPairList();}});
document.addEventListener("click",async ev=>{
 const b=ev.target.closest("[data-action]");if(!b||!b.dataset.action.startsWith("net-"))return;
 const a=b.dataset.action;
 try{
 if(a==="net-refresh")await loadNetwork();
 else if(a==="net-export")location.href="/api/network/export?scope="+netScope;
 else if(a==="net-benchmark"){arena=null;render();await loadArena();}
 else if(a==="net-clear"){netSelected="";render();}
 else if(a==="net-focus"){netSelected=b.dataset.a;render();$("#constellation")?.scrollIntoView({behavior:motion?"smooth":"instant",block:"center"});}
 else if(a==="net-minus"||a==="net-plus"){netZoom=Math.max(.55,Math.min(3,netZoom*(a==="net-plus"?1.2:.83)));render();}
 else if(a==="net-reset"){netSelected="";netZoom=1;netOffset={x:0,y:0};render();}
 else if(a==="net-scope"){await api("/api/scope",{id:current().id,enabled:!current().scope});await openCase(current().id);notice(current().scope?"Local case opted into association analysis.":"Local case removed from association analysis.");}
 else if(a==="net-source"){await openCase(b.dataset.case);go("evidence");const d=current().docs.find(d=>d.id===b.dataset.source);if(!d)throw Error("Source not found.");const line=Number(b.dataset.line);let lines=d.text.split("\n");modal("Source "+d.id+" · line "+line,'<p class="mono">'+e(d.name)+' · '+e(d.hash)+'</p><div class="source-preview">'+lines.slice(Math.max(0,line-4),line+3).map((s,i)=>{let n=Math.max(0,line-4)+i+1;return '<div class="'+(n===line?"active-line":"")+'"><b>'+n+'</b> '+e(s)+'</div>';}).join("")+'</div><p class="footer-note">Extracted or reviewed text; inspect the original before confirming any association.</p>',"Close",async()=>{});}
 else if(a==="net-review"){modal("Record analyst review",'<div class="field"><label>Disposition</label><select id="netDecision"><option value="review">Needs further review</option><option value="dismiss">Dismiss association</option><option value="escalate">Escalate for authorized investigation</option></select></div><div class="field"><label>Reason (no personal identifiers)</label><textarea id="netReason" maxlength="500" required></textarea></div><p>Records decision and evidence snapshot hash; does not declare guilt or change the model score.</p>',"Save decision",async()=>{await api("/api/network/decision",{scope:netScope,a:b.dataset.a,b:b.dataset.b,decision:$("#netDecision").value,reason:$("#netReason").value});await loadNetwork();notice("Analyst review recorded.");});}
 }catch(err){notice(err.message,true);}
});
