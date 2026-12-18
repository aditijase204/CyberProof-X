"use strict";
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const e=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt=n=>n==null?"Not set":new Intl.NumberFormat("en-IN",{style:"currency",currency:"INR",maximumFractionDigits:2,minimumFractionDigits:0}).format(n/100);
const titles={devices:"Device intelligence",network:"Network constellation",resilience:"Resilience arena",overview:"Command center",evidence:"Evidence vault",timeline:"Event reconstruction",verify:"Verification lab",assistant:"Case assistant",reports:"Case reports",benchmark:"Model evaluation"};
let token="",cases=[],bench={},ocr=false,state=null,view="overview",motion=!matchMedia("(prefers-reduced-motion: reduce)").matches,chat=[],stress=null,graphRaf=0,modalHandler=null;
const content=$("#content");
async function api(path,body){
 const options=body===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json","X-Case-Token":token},body:JSON.stringify(body)};
 const r=await fetch(path,options);const data=await r.json();if(!r.ok)throw Error(data.error||"Request failed");return data;
}
function notice(msg,error=false){const n=$("#notice");n.textContent=msg;n.className=error?"error":"";}
function setBusy(button,busy,label){if(!button)return;if(busy){button.dataset.old=button.textContent;button.textContent=label||"Working…";button.disabled=true;}else{button.textContent=button.dataset.old||button.textContent;button.disabled=false;}}
function current(){return state?.case;}
function analysis(){return state?.analysis;}
function tag(label,cls=""){return '<span class="tag '+cls+'">'+e(label)+'</span>';}
function button(label,action,cls="subtle",extra=""){return '<button class="button '+cls+'" data-action="'+e(action)+'" '+extra+'>'+e(label)+'</button>';}
function metric(label,value,hint,cls=""){return '<div class="metric '+cls+'"><div class="metric-label">'+e(label)+'</div><strong>'+e(value)+'</strong><p>'+e(hint)+'</p></div>';}
function heading(title,sub,actions=""){return '<div class="page-heading"><div><h1>'+e(title)+'</h1><p>'+e(sub)+'</p></div><div class="actions">'+actions+'</div></div>';}
function panel(title,sub,body,action=""){return '<section class="panel"><div class="panel-header"><div><h2>'+e(title)+'</h2><p class="sub">'+e(sub)+'</p></div>'+action+'</div>'+body+'</section>';}
function empty(s){return '<div class="empty">'+e(s)+'</div>';}
function sources(ids){return ids?.length?'<div class="source">'+ids.map(e).join(" · ")+'</div>':"";}
function findings(list){return list.length?'<div class="findings">'+list.map(i=>'<article class="finding '+e(i.level)+'"><b>'+e(i.title)+'</b><p>'+e(i.detail)+'</p>'+sources(i.sources)+'</article>').join("")+'</div>':empty("No current discrepancies found. Authenticity is still unverified.");}
function eventList(events,limit=1000){return events.length?'<div class="timeline">'+events.slice(0,limit).map(x=>'<article class="event"><time>'+e(x.time)+'</time><p>'+e(x.text)+'</p><div class="source">'+e(x.source)+' · line '+e(x.line)+'</div></article>').join("")+'</div>':empty("No timestamped or amount-bearing evidence yet.");}
function typeOptions(selected="other",includeDevice=true){return ["other","receipt","chat","email","statement","note",...(includeDevice?["device_log"]:[])].map(t=>'<option '+(t===selected?"selected":"")+' value="'+t+'">'+({receipt:"Payment receipt (successful debit)",chat:"Chat transcript",email:"Email",statement:"Bank statement",note:"User note",other:"Other evidence",device_log:"Device / session log (CSV)"}[t])+'</option>').join("");}
function updateDropdown(){const sel=$("#caseSelect");sel.innerHTML=cases.length?cases.map(c=>'<option value="'+e(c.id)+'" '+(c.id===current()?.id?"selected":"")+'>'+e(c.title)+(c.demo?" [DEMO]":"")+'</option>').join(""):'<option>No cases</option>';}
async function refreshInit(){const init=await api("/api/init");token=init.token;cases=init.cases;bench=init.benchmark;ocr=init.ocr;updateDropdown();}
async function openCase(id){state=await api("/api/case?id="+encodeURIComponent(id));chat=[];updateDropdown();render();}
function assign(next){state=next;updateDropdown();render();}
function overview(){
 if(!state)return '<section class="hero"><video muted loop playsinline poster="/static/poster.jpg" src="/static/forensic.mp4" '+(motion?"autoplay":"")+'></video><div class="hero-content"><div class="eyebrow">EVIDENCE INTELLIGENCE</div><h1>Every claim.<br><em>Traceable evidence.</em></h1><p>Start a local investigation or explore a synthetic cyber fraud case.</p><div class="hero-actions">'+button("New investigation","new","primary")+button("Load synthetic demo","demo")+'</div></div></section>';
 const c=current(),a=analysis(),gap=a.claimed==null?null:Math.abs(a.claimed-a.total),ok=a.integrity.filter(x=>x.ok).length;
 const hero='<section class="hero"><video id="heroVideo" muted loop playsinline poster="/static/poster.jpg" src="/static/forensic.mp4" '+(motion?"autoplay":"")+'></video><div class="hero-content"><div class="eyebrow">EVIDENCE INTELLIGENCE</div><h1>Every claim.<br><em>Traceable evidence.</em></h1><p>Reconstruct digital incidents, reconcile inconsistent records and preserve a source-linked case timeline. All processing stays on this device.</p><div class="hero-actions">'+button("＋ Ingest evidence","go-evidence","primary")+button("Explore network","go-network")+button("Device intelligence","go-devices")+'</div></div><span class="hero-foot">LOCAL FORENSIC VISUALIZATION // ORIGINAL MOTION STUDY</span></section>';
 const graph='<div class="graph-wrap"><canvas id="graph" aria-label="Relationship graph of evidence sources and extracted indicators"></canvas><div class="graph-tip" id="graphTip">Select an evidence node or indicator</div></div><div class="legend"><span><i class="l1"></i>Evidence</span><span><i class="l2"></i>Handle / reference</span><span><i class="l3"></i>URL / phone</span></div>';
 return hero+'<div class="case-strip"><div><div class="small">'+e(c.id)+' · '+e(c.demo?"SIMULATED INCIDENT":"LOCAL INCIDENT")+'</div><h2>'+e(c.title)+'</h2></div><div class="actions">'+tag(c.demo?"SYNTHETIC DEMO":"USER CASE",c.demo?"demo":"ok")+button("Edit reported amount","claim")+'</div></div><div class="metrics">'+metric("REPORTED AMOUNT",fmt(a.claimed),"User-supplied claim")+metric("DOCUMENT-SUPPORTED",fmt(a.total),a.accepted.length+" unique successful-payment references","cyan")+metric("UNRECONCILED DIFFERENCE",fmt(gap),gap==null?"No claim set":"Requires review",gap?"red":"green")+metric("ORIGINALS MATCHED",ok+" / "+c.docs.length,"SHA-256 against intake hashes","green")+'</div><div class="panel-grid">'+panel("Evidence relationship graph",a.entity_count+" extracted indicators · relationships are leads",graph,tag("LIVE CASE","ok"))+panel("Verification findings",a.issues.length+" review items",findings(a.issues),button("Inspect","go-verify"))+'</div><div class="panel-grid">'+panel("Reconstructed events","Source-linked; unknown dates remain separate",eventList(a.events,4),button("Full timeline","go-timeline"))+panel("Investigation intelligence","Offline Naive Bayes · synthetic training only",'<div class="model-result"><div><span class="small">Suggested category</span><strong>'+e(a.triage.label)+'</strong><p class="small">Triage suggestion, not a fraud verdict.</p></div><div><span class="small">Model score</span><strong>'+e(a.triage.score)+'%</strong><div class="bar"><i style="width:'+a.triage.score+'%"></i></div><p class="small">Uncalibrated; not probability of guilt.</p></div></div><div style="margin-top:14px">'+button("Explore model evaluation","go-benchmark")+'</div>')+'</div>';
}
function evidence(){
 const c=current(),a=analysis();
 const rows=c.docs.map(d=>{let valid=a.integrity.find(i=>i.id===d.id)?.ok;return '<tr><td><b>'+e(d.name)+'</b><div class="mono">'+e(d.id)+'</div></td><td>'+e(d.kind)+'</td><td>'+e(d.status)+'</td><td>'+tag(valid?"Matched":"Mismatch",valid?"ok":"bad")+'<div class="mono">'+e(d.hash.slice(0,16))+'…</div></td><td>'+button("Review","review","subtle",'data-doc="'+e(d.id)+'"')+'</td></tr>';}).join("");
 return heading("Evidence vault","Original files are retained; extracted text and user transcriptions are separate.",button("Run hash checks","verify")+(c.demo?"":button(c.scope?"Remove from network scope":"Opt in to local network","net-scope")))+'<div class="panel-grid">'+panel("Ingest files",ocr?"Tesseract executable detected; language packs still require setup.":"OCR optional: images can be preserved and manually transcribed.",'<form id="uploadForm"><div class="field"><label for="uploadKind">Evidence type for this batch</label><select id="uploadKind">'+typeOptions()+'</select></div><label class="file-drop" for="files"><b>Choose evidence files</b><br><span class="small">TXT, CSV, JSON, EML, PDF, PNG, JPG, WEBP · 12 MB each · max 8 per batch</span><input id="files" type="file" multiple accept=".txt,.csv,.json,.eml,.log,.md,.pdf,.png,.jpg,.jpeg,.webp" required></label><div class="field" style="margin-top:12px"><label for="transcription">Optional transcription (single file only)</label><textarea id="transcription" placeholder="Enter exact visible text if OCR cannot read it."></textarea></div><button class="button primary" type="submit">Ingest & hash</button></form>')+panel("Add a text source","Paste a transcript or note from authorized evidence.",'<form id="noteForm"><div class="field"><label>Source name</label><input id="noteName" value="case-note" maxlength="100" required></div><div class="field"><label>Type</label><select id="noteKind">'+typeOptions("note",false)+'</select></div><div class="field"><label>Evidence text</label><textarea id="noteText" required placeholder="Paste text with explicit timestamps, transaction references and amounts."></textarea></div><button class="button primary" type="submit">Save as text evidence</button></form>')+'</div>'+panel("Stored sources",c.docs.length+" source files · local vault",c.docs.length?'<div class="rows"><table><thead><tr><th>Source</th><th>Type</th><th>Extraction status</th><th>Integrity</th><th>Action</th></tr></thead><tbody>'+rows+'</tbody></table></div>':empty("Upload your first evidence source."))+'<p class="footer-note" style="margin-top:13px">Only upload authorized material. This research prototype stores originals and extracted text locally with authenticated encryption at rest. Do not use sensitive real victim data.</p>';
}
function timeline(){
 const a=analysis();const dates=a.events.filter(x=>/^\d{4}-/.test(x.time)),partial=a.events.filter(x=>x.time.includes("date unknown")),unknown=a.events.filter(x=>x.time==="Time unknown");
 return heading("Event reconstruction","Chronological ordering uses explicit dates and times; no invented timestamps.",button("Add evidence","go-evidence","primary"))+'<div class="metrics">'+metric("EXTRACTED EVENTS",a.events.length,"Up to 1,000 displayed")+metric("FULL DATE / TIME",dates.length,"Sortable source entries","cyan")+metric("TIME ONLY",partial.length,"Date still unknown")+metric("NO TIME",unknown.length,"Needs manual context","red")+'</div>'+panel("Dated timeline","Sorted by extracted complete date and local time",eventList(dates))+'<div style="height:16px"></div><div class="panel-grid">'+panel("Time-only events","Dates missing; not merged into dated chronology",eventList(partial))+panel("Undated events","Amount-bearing passages with no explicit time",eventList(unknown))+'</div>';
}
function stressPanel(){
 const results=stress?'<div class="rows"><table><thead><tr><th>Challenge</th><th>Expected</th><th>Observed</th><th>Result</th></tr></thead><tbody>'+stress.results.map(x=>'<tr><td><b>'+e(x.name)+'</b><div class="small">'+e(x.description)+'</div></td><td>'+e(x.expected)+'</td><td>'+e(x.observed)+'</td><td>'+tag(x.pass?"PASS":"FAIL",x.pass?"ok":"bad")+'</td></tr>').join("")+'</tbody></table></div>':empty("Run seven isolated synthetic challenges. Your active case will not be modified.");
 return panel("Adversarial evidence simulator",stress?stress.passed+" / "+stress.total+" controlled checks passed":"Challenge the verification rules with synthetic edge cases",results,button("Run challenge suite","stress","primary"));
}
function verify(){
 const a=analysis(),c=current();
 const rows=a.integrity.map(i=>'<tr><td>'+e(i.name)+'<div class="mono">'+e(i.id)+'</div></td><td class="mono">'+e(i.expected)+'</td><td class="mono">'+e(i.observed)+'</td><td>'+tag(i.ok?"Match":"Mismatch",i.ok?"ok":"bad")+'</td></tr>').join("");
 const checks=a.checks.map(x=>'<div class="check"><span class="icon">'+(x.status==="pass"?"✓":"!")+'</span><div><b>'+e(x.title)+'</b><p>'+e(x.result)+'</p></div>'+tag(x.status==="pass"?"PASS":"REVIEW",x.status==="pass"?"ok":"warn")+'</div>').join("");
 const auditRows=c.audit.slice().reverse().map(x=>'<tr><td>'+e(x.at)+'</td><td>'+e(x.action)+'</td><td>'+e(x.detail)+'</td><td class="mono">'+e(x.hash.slice(0,22))+'…</td></tr>').join("");
 return heading("Verification lab","Challenge the reported claim and check stored evidence integrity.",button("Recompute integrity","verify","primary"))+'<div class="metrics">'+metric("REPORTED",fmt(a.claimed),"User claim")+metric("DOCUMENT-SUPPORTED",fmt(a.total),"Deduplicated successful receipts","cyan")+metric("REVIEW ITEMS",a.issues.length,"Not confirmed wrongdoing","red")+metric("AUDIT CHAIN",state.audit_ok?"Consistent":"Mismatch","Local hash-linked log",state.audit_ok?"green":"red")+'</div><div class="panel-grid">'+panel("Claim / evidence reconciliation","Explicit verification rules, not an unrestricted LLM",checks)+panel("Outstanding findings","Incorrect or missing evidence should be reviewed",findings(a.issues))+'</div>'+stressPanel()+'<div style="height:16px"></div>'+panel("Original file integrity","Recompute each hash on demand; a match does not prove authenticity",rows?'<div class="rows"><table><thead><tr><th>Source</th><th>Intake SHA-256</th><th>Current SHA-256</th><th>Status</th></tr></thead><tbody>'+rows+'</tbody></table></div>':empty("No stored evidence."))+'<div style="height:16px"></div>'+panel("Audit chain","Hash-linked change history; not an externally anchored forensic chain of custody",'<div class="rows"><table><thead><tr><th>UTC</th><th>Action</th><th>Change</th><th>Entry hash</th></tr></thead><tbody>'+auditRows+'</tbody></table></div>');
}
function assistant(){
 const bubbles=chat.map(x=>'<div class="bubble '+e(x.role)+'"><b>'+e(x.role==="user"?"You":"CyberProof assistant")+'</b><br>'+e(x.text)+(x.citations||[]).map(c=>'<div class="cite-card"><div class="source">'+e(c.source)+(c.line?" · line "+e(c.line):"")+'</div>'+e(c.text)+'</div>').join("")+'</div>').join("");
 const quick=["What is the document-supported amount?","What evidence is missing or contradictory?","Show the timeline","Find investment or withdrawal references"];
 return heading("Case assistant","Ask questions about the selected case's actual evidence.",tag("RETRIEVAL + RULES","ok"))+'<div class="chat-shell">'+panel("Investigation assistant","No paid API or generative model required",'<div class="chat-log" id="chatLog">'+(bubbles||'<div class="bubble ai"><b>CyberProof assistant</b><br>I can reconcile claims, identify review items, retrieve matching source passages and show extracted events. I will not invent missing facts.</div>')+'</div><form class="chat-input" id="askForm"><textarea id="question" placeholder="Ask about this case…" maxlength="1000" required></textarea><button class="button primary" type="submit">Ask</button></form>')+panel("Suggested questions","Scope: the active case only",'<div class="quick">'+quick.map(q=>button(q,"ask-quick","subtle",'data-q="'+e(q)+'"')).join("")+'</div><p class="footer-note" style="margin-top:16px">Matches are retrieved passages, not verified testimony. Case content is never sent to a third party.</p>')+'</div>';
}
function reports(){
 const c=current(),a=analysis();
 const preview=["CYBERPROOF X — CASE REVIEW",c.id+" | "+(c.demo?"SYNTHETIC DEMO":"LOCAL CASE"),"","REPORTED: "+fmt(a.claimed),"DOCUMENT-SUPPORTED: "+fmt(a.total),"UNIQUE TRANSACTIONS: "+a.accepted.length,"","REVIEW FINDINGS",...a.issues.map(i=>i.title+" — "+i.detail+" ["+i.sources.join(", ")+"]"),"","SOURCE MANIFEST",...c.docs.map(d=>d.id+" | "+d.kind+" | "+d.hash),"","Investigative aid only; not an official complaint or verdict."].join("\n");
 return heading("Case reports","Export a source-linked summary, manifest and verification findings.")+'<div class="panel-grid">'+panel("Export review packet","Raw chat content and filenames omitted from export; case title remains.",'<div class="stack">'+["pdf","html","json"].map(f=>'<a class="button '+(f==="pdf"?"primary":"subtle")+'" href="/api/report?id='+encodeURIComponent(c.id)+'&format='+f+'">Download '+f.toUpperCase()+' report</a>').join("")+'</div><p class="footer-note" style="margin-top:14px">PDF requires optional reportlab; HTML retains Unicode and can be printed to PDF. Reports require human review and are not automatically submitted.</p>')+panel("Reporting and next steps","For genuine incidents, prioritize official reporting.",'<div class="inline-warning">Contact 1930 promptly for actual financial cyber fraud in India. Do not delay to prepare a report. The application does not contact authorities or freeze funds.</div><div class="actions" style="margin-top:13px"><a class="button subtle" href="https://cybercrime.gov.in/" target="_blank" rel="noreferrer">Official cybercrime portal ↗</a></div><p class="footer-note" style="margin-top:15px">Remove a local case only if you no longer need it. This does not securely erase backups or disk remnants.</p>'+button("Delete local case","delete","danger"))+'</div>'+panel("Review preview","Local preview may show case-specific details.",'<div class="report-preview">'+e(preview)+'</div>');
}
function benchmark(){
 const b=bench;if(!b.per_class)return empty("Loading model evaluation…");
 return heading("Model evaluation","Reproducible offline evaluation on independent hand-written synthetic messages.")+'<div class="metrics">'+metric("TRAINING EXAMPLES",b.train,"Hand-written synthetic")+metric("TEST EXAMPLES",b.test,"Separate synthetic set")+metric("TEST ACCURACY",b.accuracy+"%","Not real-world validation","cyan")+metric("MACRO F1",b.macro_f1+"%","Small synthetic benchmark","cyan")+'</div><div class="panel-grid">'+panel("Class-level results","Precision, recall and F1 measured on the included test set",b.per_class.map(x=>'<div style="margin-bottom:15px"><div class="small">'+e(x.label)+' · F1 '+x.f1+'% · P '+x.precision+'% · R '+x.recall+'%</div><div class="bar"><i style="width:'+x.f1+'%"></i></div></div>').join(""))+panel("Scope and limitations","What the evaluation actually establishes",'<div class="inline-warning">This classifier uses a hand-written toy dataset. Scores are uncalibrated and do not demonstrate production fraud-detection accuracy. Kannada/Hindi OCR support is separate from the English triage classifier.</div><p class="footer-note" style="margin-top:12px">Model: Laplace-smoothed multinomial Naive Bayes. Retrieval: TF-IDF cosine similarity. Verification: deterministic receipt and integrity checks.</p>')+'</div>'+panel("Test predictions","All entries are fictional.",'<div class="rows"><table><thead><tr><th>Text</th><th>Expected</th><th>Predicted</th><th>Result</th></tr></thead><tbody>'+b.cases.map(x=>'<tr><td>'+e(x.text)+'</td><td>'+e(x.expected)+'</td><td>'+e(x.predicted)+'</td><td>'+tag(x.expected===x.predicted?"Match":"Mismatch",x.expected===x.predicted?"ok":"bad")+'</td></tr>').join("")+'</tbody></table></div>');
}
function render(){
 cancelAnimationFrame(graphRaf);$("#currentView").textContent=titles[view];$$(".nav").forEach(x=>x.classList.toggle("active",x.dataset.view===view));
 if(!state&&!["benchmark","overview","network","resilience","devices"].includes(view)){content.innerHTML=heading(titles[view],"Select or create a case first.")+empty("No active case.");return;}
 content.innerHTML=({overview,evidence,timeline,verify,assistant,reports,benchmark,network:networkView,resilience:resilienceView,devices:deviceView}[view])();
 if(view==="overview")drawGraph();
 if(view==="network")drawConstellation();
 if(view==="assistant")$("#chatLog")?.scrollTo(0,$("#chatLog").scrollHeight);
}
function go(v){view=v;render();if(v==="network")loadNetwork();if(v==="resilience")loadArena();if(v==="devices")loadDevices();window.scrollTo({top:0,behavior:motion?"smooth":"instant"});}
function drawGraph(){
 const canvas=$("#graph");if(!canvas||!state)return;const ctx=canvas.getContext("2d"),g=analysis().graph;let hit=[],highlight=null;
 const docs=g.nodes.filter(n=>n.kind==="Evidence"),others=g.nodes.filter(n=>n.kind!=="Evidence");
 function frame(t){
  if(!canvas.isConnected)return;const rect=canvas.getBoundingClientRect(),W=rect.width,H=rect.height,scale=devicePixelRatio||1;
  if(canvas.width!==Math.round(W*scale)||canvas.height!==Math.round(H*scale)){canvas.width=W*scale;canvas.height=H*scale;}
  ctx.setTransform(scale,0,0,scale,0,0);ctx.clearRect(0,0,W,H);
  ctx.strokeStyle="#20344755";ctx.lineWidth=1;for(let x=0;x<W;x+=24){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,H);ctx.stroke();}for(let y=0;y<H;y+=24){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(W,y);ctx.stroke();}
  if(!g.nodes.length){ctx.fillStyle="#9bb2c8";ctx.font="13px Segoe UI";ctx.textAlign="center";ctx.fillText("Add evidence to create a relationship graph",W/2,H/2);return;}
  const pos={};const phase=motion?Math.sin(t/1800)*.025:0;
  const ring=(arr,rx,ry,off)=>arr.forEach((n,i)=>{const a=(Math.PI*2*i/Math.max(1,arr.length))+off;pos[n.id]={x:W/2+Math.cos(a+phase)*rx,y:H/2+Math.sin(a+phase)*ry,n};});
  ring(docs,W*.18,H*.25,-Math.PI/2);ring(others,W*.37,H*.38,Math.PI/7);
  for(const ed of g.edges){let a=pos[ed.a],b=pos[ed.b];if(!a||!b)continue;ctx.strokeStyle=highlight&&(highlight!==ed.a&&highlight!==ed.b)?"#283b4c77":"#5299ae90";ctx.lineWidth=1.3;ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.stroke();
   if(motion){let p=(t/2100+ed.a.charCodeAt(4)/50)%1;ctx.fillStyle="#83f5ee";ctx.beginPath();ctx.arc(a.x+(b.x-a.x)*p,a.y+(b.y-a.y)*p,2,0,Math.PI*2);ctx.fill();}}
  hit=[];Object.values(pos).forEach(({x,y,n})=>{let color=n.kind==="Evidence"?"#6ce6e0":n.kind==="URL"||n.kind==="Phone"?"#ffbe74":"#aa91ff",r=n.kind==="Evidence"?12:9;
   ctx.shadowBlur=highlight===n.id?20:10;ctx.shadowColor=color;ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fillStyle="#102634";ctx.fill();ctx.strokeStyle=color;ctx.lineWidth=highlight===n.id?3:1.8;ctx.stroke();ctx.shadowBlur=0;
   ctx.font="10px Segoe UI";ctx.fillStyle="#c4d9e9";ctx.textAlign="center";let label=n.label.length>20?n.label.slice(0,18)+"…":n.label;ctx.fillText(label,Math.max(42,Math.min(W-42,x)),Math.min(H-6,y+r+12));hit.push({x,y,r:r+8,n});});
  if(motion)graphRaf=requestAnimationFrame(frame);
 }
 canvas.onclick=ev=>{let b=canvas.getBoundingClientRect(),p=hit.find(h=>Math.hypot(h.x-(ev.clientX-b.left),h.y-(ev.clientY-b.top))<h.r);highlight=p?.n.id||null;$("#graphTip").textContent=p?p.n.label+" · "+p.n.kind+" · "+p.n.detail:"Select an evidence node or indicator";if(!motion)frame(0);};
 frame(performance.now());
}
function modal(title,body,label,handler){$("#modalBody").innerHTML="<h2>"+e(title)+"</h2>"+body;$("#modalSubmit").textContent=label;modalHandler=handler;$("#modal").showModal();}
$("#closeModal").onclick=()=>$("#modal").close();
$("#modalForm").onsubmit=async ev=>{ev.preventDefault();let btn=$("#modalSubmit");setBusy(btn,true);try{await modalHandler();$("#modal").close();}catch(err){notice(err.message,true);alert(err.message);}finally{setBusy(btn,false);}};
function newModal(){modal("New investigation",'<div class="field"><label>Case title</label><input id="caseTitle" maxlength="100" required placeholder="e.g. Payment dispute"></div><div class="field"><label>Reported amount (INR, optional)</label><input id="caseClaim" type="number" min="0" step=".01" placeholder="50000"></div><p class="footer-note">Use synthetic or authorized evidence only.</p>',"Create case",async()=>{let r=await api("/api/new",{title:$("#caseTitle").value,claimed:$("#caseClaim").value});chat=[];state=r;await refreshInit();go("evidence");notice("New local case created.");});}
async function demoLoad(){let r=await api("/api/demo",{});state=r;chat=[];await refreshInit();go("overview");notice("Synthetic demonstration case opened.");}
async function verifyRun(){assign(await api("/api/verify",{id:current().id}));go("verify");notice("Original hashes recomputed and audit entry recorded.");}
async function ask(q,btn){if(!q.trim())return;const requestCase=current().id;chat.push({role:"user",text:q});render();try{let r=await api("/api/ask",{id:requestCase,question:q});if(current()?.id!==requestCase)return;chat.push({role:"ai",text:r.answer,citations:r.citations});}catch(err){chat.push({role:"ai",text:"Unable to retrieve evidence: "+err.message});}render();}
document.addEventListener("click",async ev=>{
 const nav=ev.target.closest("[data-view]");if(nav){go(nav.dataset.view);return;}
 const btn=ev.target.closest("[data-action]");if(!btn)return;const action=btn.dataset.action;
 if(action.startsWith("go-")){go(action.slice(3));return;}
 try{
  if(action==="new"){newModal();return;}
  if(action==="demo"){setBusy(btn,true);await demoLoad();return;}
  if(!state)return;
  if(action==="verify"){setBusy(btn,true);await verifyRun();}
  else if(action==="stress"){setBusy(btn,true);stress=await api("/api/stress");render();notice(stress.passed+" / "+stress.total+" simulated checks passed. No stored evidence changed.");}
  else if(action==="claim"){modal("Reported amount",'<div class="field"><label>Claim in INR (blank = unknown)</label><input id="amountEdit" type="number" min="0" step=".01" value="'+(current().claimed==null?"":current().claimed/100)+'"></div>',"Update claim",async()=>{assign(await api("/api/claim",{id:current().id,claimed:$("#amountEdit").value}));notice("Claim updated; reconciliation recalculated.");});}
  else if(action==="review"){let d=current().docs.find(x=>x.id===btn.dataset.doc);modal("Review "+d.name,'<p class="mono">'+e(d.hash)+'</p><div class="field"><label>Evidence type</label><select id="reviewKind" '+(d.kind==="device_log"?"disabled":"")+'>'+typeOptions(d.kind,d.kind==="device_log")+'</select></div><div class="field"><label>Extracted text / reviewed transcription</label><textarea id="reviewText" rows="11" '+(d.kind==="device_log"?"readonly":"")+'>'+e(d.text)+'</textarea></div><p class="footer-note">Device logs use original CSV only. For other evidence, editing changes only the separate transcription.</p>',"Save review",async()=>{let body={id:current().id,doc:d.id,kind:$("#reviewKind").value};if($("#reviewText").value!==d.text)body.text=$("#reviewText").value;assign(await api("/api/review",body));notice("Evidence review recorded.");});}
  else if(action==="ask-quick")await ask(btn.dataset.q,btn);
  else if(action==="delete"){let id=current().id;modal("Delete this local case?",'<p class="inline-warning">This removes the case and original files from the application. Type the case ID to confirm.</p><div class="field"><label>'+e(id)+'</label><input id="deleteConfirm" required></div>',"Delete case",async()=>{await api("/api/delete",{id,confirm:$("#deleteConfirm").value});state=null;chat=[];await refreshInit();if(cases.length)await openCase(cases.at(-1).id);go("overview");notice("Case removed.");});}
 }catch(err){notice(err.message,true);}finally{setBusy(btn,false);}
});
function file64(file){return new Promise((resolve,reject)=>{let r=new FileReader();r.onload=()=>resolve(String(r.result).split(",")[1]);r.onerror=reject;r.readAsDataURL(file);});}
document.addEventListener("submit",async ev=>{
 const f=ev.target;if(!["uploadForm","noteForm","askForm"].includes(f.id))return;ev.preventDefault();const b=f.querySelector('button[type="submit"]');setBusy(b,true);
 try{
  if(f.id==="askForm"){await ask($("#question").value,b);return;}
  if(f.id==="noteForm"){assign(await api("/api/note",{id:current().id,name:$("#noteName").value,kind:$("#noteKind").value,text:$("#noteText").value}));notice("Text source stored and hashed.");}
  else {let files=[...$("#files").files],txt=$("#transcription").value; if(!files.length||files.length>8)throw Error("Choose 1–8 files.");if(files.some(f=>f.size>12*1024*1024)||files.reduce((a,f)=>a+f.size,0)>25*1024*1024)throw Error("Maximum 12 MB per file / 25 MB per batch.");if(txt.trim()&&files.length!==1)throw Error("Transcription is permitted for one file at a time.");
   let batch=await Promise.all(files.map(async x=>({name:x.name,kind:$("#uploadKind").value,data:await file64(x),transcription:txt})));let r=await api("/api/upload",{id:current().id,files:batch});assign(r);notice(r.added_count+" file(s) ingested."+ (r.upload_errors.length?" "+r.upload_errors.join(" | "):""),!!r.upload_errors.length);}
 }catch(err){notice(err.message,true);}finally{setBusy(b,false);}
});
$("#caseSelect").onchange=async ev=>{try{await openCase(ev.target.value);notice("Active case changed.");}catch(err){notice(err.message,true);}};
$("#newCase").onclick=newModal;
$("#demoCase").onclick=async()=>{let b=$("#demoCase");setBusy(b,true);try{await demoLoad();}catch(err){notice(err.message,true);}finally{setBusy(b,false);}};
$("#motion").onclick=()=>{motion=!motion;$("#motion").textContent=motion?"Pause background motion":"Resume background motion";render();};
$("#motion").textContent=motion?"Pause background motion":"Resume background motion";
function tick(){$("#clock").textContent=new Date().toLocaleTimeString([], {hour:"2-digit",minute:"2-digit",second:"2-digit"});}tick();setInterval(tick,1000);
(async()=>{try{await refreshInit();if(cases.length)await openCase(cases.at(-1).id);else render();}catch(err){notice("Initialization failed: "+err.message,true);}})();

/* CyberProof X — Judge Presentation Mode */

(() => {
    const toolbar = document.querySelector(".top-right");

    if (!toolbar ||
        document.getElementById("cpxPresentationButton")) {
        return;
    }

    const button = document.createElement("button");

    button.id = "cpxPresentationButton";
    button.className = "button subtle";
    button.type = "button";
    button.textContent = "Presentation Mode";
    button.setAttribute("aria-pressed", "false");

    toolbar.prepend(button);

    function updateMode(active) {
        document.body.classList.toggle(
            "cpx-presentation", active
        );

        button.textContent = active
            ? "Exit Presentation"
            : "Presentation Mode";

        button.setAttribute(
            "aria-pressed", String(active)
        );
    }

    button.addEventListener("click", async () => {

        const active = document.body.classList.contains(
            "cpx-presentation"
        );

        if (active) {
            updateMode(false);

            if (document.fullscreenElement) {
                try {
                    await document.exitFullscreen();
                } catch (error) {
                    console.warn(error);
                }
            }

        } else {
            updateMode(true);

            try {
                if (document.documentElement.requestFullscreen) {
                    await document.documentElement.requestFullscreen();
                }
            } catch (error) {
                // Wider presentation layout remains available.
                console.warn("Fullscreen unavailable.", error);
            }
        }
    });

    document.addEventListener("fullscreenchange", () => {
        if (!document.fullscreenElement) {
            updateMode(false);
        }
    });

    document.addEventListener("keydown", event => {
        if (event.key === "Escape") {
            updateMode(false);
        }
    });
})();
