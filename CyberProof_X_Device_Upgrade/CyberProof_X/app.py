"""CyberProof X — local-only HTTP application. Run: python app.py"""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from decimal import Decimal, InvalidOperation
from threading import RLock
import base64, binascii, json, mimetypes, os, re, secrets, sys, uuid, webbrowser, io, html, argparse
import engine, network, vault, devices
import getpass

ROOT=Path(__file__).resolve().parent
DATA=Path(os.getenv("CYBERPROOF_DATA",str(ROOT/"case_data_x"))).resolve()
FILES=DATA/"originals"; DB=DATA/"cases.vault"
LOCK=RLock(); TOKEN=secrets.token_urlsafe(32); KEY=None
MAX_FILE=12*1024*1024; MAX_REQUEST=40*1024*1024
ALLOWED={".txt",".csv",".json",".eml",".log",".md",".pdf",".png",".jpg",".jpeg",".webp"}
KINDS={"receipt","chat","email","statement","note","other","device_log"}
def uid(prefix): return prefix+"-"+uuid.uuid4().hex[:12]
def configure_vault(password):
    global KEY
    KEY=vault.open_vault(DATA,password)
def key():
    if KEY is None:raise ValueError("Vault not unlocked.")
    return KEY
def load():
    if DB.exists(): return json.loads(vault.unlock(key(),DB.read_bytes(),"database").decode("utf-8"))
    return {"cases":[],"network_audit":[]}
def save(db):
    DATA.mkdir(parents=True,exist_ok=True); FILES.mkdir(exist_ok=True)
    tmp=DB.with_suffix(".tmp")
    tmp.write_bytes(vault.lock(key(),json.dumps(db,ensure_ascii=False,indent=2).encode("utf-8"),"database"));tmp.replace(DB)
def canonical(obj): return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
def audit(c,action,detail):
    prev=c["audit"][-1]["hash"] if c["audit"] else "GENESIS"
    item={"at":engine.utc(),"action":action,"detail":detail,"previous":prev}; item["hash"]=engine.sha(canonical(item)); c["audit"].append(item)
def audit_ok(c):
    prev="GENESIS"
    for a in c["audit"]:
        item={k:v for k,v in a.items() if k!="hash"}
        if a["previous"]!=prev or a["hash"]!=engine.sha(canonical(item)):return False
        prev=a["hash"]
    return True
def parse_claim(x):
    if x is None or str(x).strip()=="": return None
    try:
        n=Decimal(str(x))
        if not n.is_finite() or n<0 or n>100000000000 or n.as_tuple().exponent<-2:raise ValueError()
        return int(n*100)
    except (InvalidOperation,ValueError):raise ValueError("Enter a nonnegative INR amount with up to two decimals.")
def new_case(db,title,claim=None,demo=False):
    title=str(title).strip()[:100]
    if not title: raise ValueError("Case title is required.")
    if len(db["cases"])>=40:raise ValueError("Local prototype case limit: 40.")
    c={"id":uid("CP"),"title":title,"claimed":parse_claim(claim),"demo":demo,"scope":demo,"created":engine.utc(),"docs":[],"audit":[]}
    db["cases"].append(c); audit(c,"CASE_CREATED","Synthetic demonstration" if demo else "Local user case"); return c
def safe_name(name):
    return re.sub(r"[\x00-\x1f\x7f]","",str(name).replace("\\","/").split("/")[-1])[:180]
def add_doc(c,name,kind,data,manual=None):
    name=safe_name(name)
    if Path(name).suffix.lower() not in ALLOWED:raise ValueError("Unsupported file: "+name)
    if kind not in KINDS: raise ValueError("Choose a supported evidence type.")
    if not data or len(data)>MAX_FILE:raise ValueError("Each file must be between 1 byte and 12 MB.")
    if len(c["docs"])>=80:raise ValueError("Case limit is 80 files.")
    if kind=="device_log":
        if Path(name).suffix.lower()!=".csv" or (manual is not None and str(manual).strip()):raise ValueError("Device logs require original UTF-8 CSV, without manual transcription.")
        devices.parse(data)
    h=engine.sha(data)
    existing=next((d for d in c["docs"] if d["hash"]==h),None)
    if existing: raise ValueError("Duplicate bytes already stored as "+existing["id"]+".")
    FILES.mkdir(parents=True,exist_ok=True); did=uid("EV")
    text,status=engine.extract_bytes(name,data)
    if manual is not None and str(manual).strip():
        text=str(manual)[:engine.MAX_TEXT]; status="User transcription — review against original"
    doc={"id":did,"name":name,"kind":kind,"hash":h,"bytes":len(data),"text":text,"status":status,"added":engine.utc()}
    path=FILES/did
    with path.open("xb") as f:f.write(vault.lock(key(),data,"original:"+did))
    c["docs"].append(doc); audit(c,"EVIDENCE_INGESTED",f"{did} | {kind} | SHA-256 {h}")
    return doc
def integrity(c):
    out=[]
    for d in c["docs"]:
        p=FILES/d["id"]
        try: actual=engine.sha(vault.unlock(key(),p.read_bytes(),"original:"+d["id"])) if p.stat().st_size<=MAX_FILE+32 else "size exceeds limit"
        except OSError: actual="missing"
        except ValueError: actual="authenticated decryption failed"
        out.append({"id":d["id"],"name":d["name"],"expected":d["hash"],"observed":actual,"ok":actual==d["hash"]})
    return out
def case_by(db,cid):
    c=next((c for c in db["cases"] if c["id"]==cid),None)
    if not c: raise ValueError("Case not found.")
    return c
def demo(db):
    c=new_case(db,"Investment complaint • Demo","50000",True)
    for filename,kind in [("01_chat.txt","chat"),("02_receipt.txt","receipt"),("03_email.txt","email"),("04_notes.txt","note")]:
        add_doc(c,filename,kind,(ROOT/"examples"/filename).read_bytes())
    return c
def seed_network(db):
    fixture=json.loads((ROOT/"examples"/"network_demo.json").read_text(encoding="utf-8"))
    for item in fixture[1:]:
        c=new_case(db,item["title"],item["claim"],True)
        for source in item["sources"]:add_doc(c,source["name"],source["kind"],source["text"].encode("utf-8"))
    first=demo(db);first["title"]=fixture[0]["title"]
    return first
def network_cases(db,scope):
    selected=[]
    for c in db["cases"]:
        if not c.get("scope") or bool(c["demo"])!=(scope=="demo"):continue
        valid={i["id"] for i in integrity(c) if i["ok"]}
        # Hash-chain mismatches also exclude a case from correlation.
        if not audit_ok(c):continue
        selected.append({**c,"docs":[d for d in c["docs"] if d["id"] in valid]})
    return selected
def device_payload(db,scope):
    if scope not in ("demo","local"):raise ValueError("Unknown scope.")
    selected=[];sources=[];excluded=[]
    for c in db["cases"]:
        if not c.get("scope") or bool(c["demo"])!=(scope=="demo"):continue
        device_docs=[d for d in c["docs"] if d["kind"]=="device_log"]
        if not audit_ok(c):
            excluded.extend({"case":c["id"],"source":d["id"],"reason":"Case audit hash chain mismatch."} for d in device_docs)
            continue
        selected.append(c)
        for d in device_docs:
            try:
                path=FILES/d["id"]
                if path.stat().st_size>devices.MAX_BYTES+32:raise ValueError("Encrypted CSV exceeds device limit.")
                raw=vault.unlock(key(),path.read_bytes(),"original:"+d["id"])
                if engine.sha(raw)!=d["hash"]:raise ValueError("Intake SHA-256 mismatch.")
                sources.append((c["id"],d["id"],raw))
            except (OSError,ValueError):
                excluded.append({"case":c["id"],"source":d["id"],"reason":"Original missing, damaged, or not matching intake integrity."})
    r=devices.investigate(sources,key(),scope)
    r["cases"]=[{"id":c["id"],"title":c["title"]} for c in selected]
    r["source_count"]=len(sources)
    r["excluded"]=excluded
    return r
def seed_devices(db):
    # Explicit demo action only; never mixes with user cases or overwrites evidence.
    filenames=sorted((ROOT/"examples/devices").glob("*.csv"))
    fixture=json.loads((ROOT/"examples/network_demo.json").read_text(encoding="utf-8"))
    added=0
    for f in filenames:
        item=next(x for x in fixture if x["title"].split(" • ")[0].lower()==f.stem)
        c=next((x for x in db["cases"] if x["demo"] and x["title"]==item["title"]),None)
        if c is None:
            c=new_case(db,item["title"],item["claim"],True)
            for source in item["sources"]:add_doc(c,source["name"],source["kind"],source["text"].encode("utf-8"))
        raw=f.read_bytes()
        existing=next((d for d in c["docs"] if d["hash"]==engine.sha(raw)),None)
        if not existing:
            add_doc(c,"synthetic-device-"+f.name,"device_log",raw);added+=1
        elif existing["kind"]!="device_log":
            raise ValueError("Demo CSV already exists with a different evidence type; remove the duplicate from the demo case.")
    return added
def network_audit_ok(db):
    prev="GENESIS"
    for record in db.get("network_audit",[]):
        if record.get("previous")!=prev or record.get("hash")!=engine.sha(canonical({k:v for k,v in record.items() if k!="hash"})):return False
        prev=record["hash"]
    return True
def network_payload(db,scope):
    if scope not in ("demo","local"):raise ValueError("Unknown scope.")
    r=network.network(network_cases(db,scope))
    r["scope"]=scope; r["audit_ok"]=network_audit_ok(db)
    allowed={n["id"] for n in r["graph"]["nodes"] if n["type"]=="case"}
    r["history"]=[x for x in db.get("network_audit",[]) if x["scope"]==scope and x["a"] in allowed and x["b"] in allowed]
    return r
def network_record(db,req):
    scope=req.get("scope","demo");r=network_payload(db,scope)
    if not r["audit_ok"]:raise ValueError("Review ledger integrity mismatch.")
    a,b=req.get("a"),req.get("b")
    pair=next((p for p in r["pairs"] if {p["a"],p["b"]}=={a,b}),None)
    if not pair:raise ValueError("Pair is unavailable in the selected authorized scope.")
    decision=req.get("decision");reason=str(req.get("reason","")).strip()[:500]
    if decision not in ("review","dismiss","escalate") or not reason:raise ValueError("Select a review decision and enter a reason.")
    history=db.setdefault("network_audit",[])
    item={"scope":scope,"a":pair["a"],"b":pair["b"],"decision":decision,"reason":reason,"at":engine.utc(),"score":pair["score"],"evidence_snapshot_hash":engine.sha(canonical(pair)),"previous":history[-1]["hash"] if history else "GENESIS"}
    item["hash"]=engine.sha(canonical(item));history.append(item);return item
def payload(c):
    integ=integrity(c); res=engine.analyze(c,c["docs"],integ)
    # Integrity-flagged originals must not substantiate payment totals. Re-run excluding them.
    if any(not i["ok"] for i in integ):
        res=engine.analyze(c,[d for d in c["docs"] if next(i for i in integ if i["id"]==d["id"])["ok"]],integ)
    return {"case":c,"analysis":res,"audit_ok":audit_ok(c)}
def report(c,format):
    p=payload(c); a=p["analysis"]
    # Explicit report design: no raw message excerpts, phone numbers, emails or URLs.
    rows=[("Case",c["title"]),("Case ID",c["id"]),("Synthetic demo","Yes" if c["demo"] else "No"),("Generated UTC",engine.utc()),("Reported amount","Not supplied" if a["claimed"] is None else engine.money(a["claimed"])),("Document-supported payments",engine.money(a["total"])),("Unique references counted",str(len(a["accepted"]))),("Integrity chain","Consistent" if p["audit_ok"] else "Mismatch")]
    disclaimer="Investigative aid only. Not an official complaint, proof of fraud, bank confirmation or legal certification. Source authenticity and ownership remain unverified. Contact 1930 promptly for financial cyber fraud in India."
    if format=="json":
        obj={"summary":dict(rows),"checks":a["checks"],"issues":a["issues"],"evidence_manifest":[{k:d[k] for k in ("id","kind","hash","bytes","status","added")} for d in c["docs"]],"integrity":[{k:i[k] for k in ("id","expected","observed","ok")} for i in a["integrity"]],"audit":[{"at":x["at"],"action":x["action"],"hash":x["hash"],"previous":x["previous"]} for x in c["audit"]],"timeline":[{k:e[k] for k in ("time","source","line","amounts")} for e in a["events"]],"disclaimer":disclaimer}
        # Issue detail may include user-provided file names; remove from redacted report.
        for i in obj["issues"]:
            if i["title"]=="Unreadable evidence":i["detail"]="No extractable text; review original or transcription."
        return json.dumps(obj,ensure_ascii=False,indent=2).encode(),"application/json","json"
    lines=[("CyberProof X | Case Review","title")]+[(k+": "+v,"normal") for k,v in rows]+[("Review findings","title")]
    for i in a["issues"]:
        detail="No extractable text; review original or transcription." if i["title"]=="Unreadable evidence" else i["detail"]
        lines.append((i["title"]+" — "+detail+" ["+", ".join(i["sources"])+"]","normal"))
    lines += [("Evidence manifest","title")]
    for d in c["docs"]:lines.append((d["id"]+" | "+d["kind"]+" | "+d["hash"],"normal"))
    lines += [("Timeline (source references; raw content omitted)","title")]
    for e in a["events"][:100]:lines.append((e["time"]+" | "+e["source"]+" line "+str(e["line"])+" | "+", ".join(engine.money(n) for n in e["amounts"]),"normal"))
    lines.append((disclaimer,"normal"))
    if format=="pdf":
        try:
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            buf=io.BytesIO(); st=getSampleStyleSheet(); st["Heading2"].textColor=colors.HexColor("#126b75"); flow=[]
            for s,kind in lines:
                s=s.replace("₹","INR ").encode("latin-1",errors="replace").decode("latin-1")
                flow.append(Paragraph(html.escape(s),st["Heading2" if kind=="title" else "BodyText"]));flow.append(Spacer(1,7))
            SimpleDocTemplate(buf,pagesize=A4,title="CyberProof case review").build(flow)
            return buf.getvalue(),"application/pdf","pdf"
        except ImportError: raise ValueError("PDF export needs reportlab. HTML and JSON are available without it.")
    body="".join(("<h2>" if k=="title" else "<p>")+html.escape(s)+("</h2>" if k=="title" else "</p>") for s,k in lines)
    return ("<!doctype html><meta charset='utf-8'><title>CyberProof case review</title><style>body{font:16px system-ui;max-width:850px;margin:40px auto;padding:20px;color:#172d39}h2{color:#0f6975}p{overflow-wrap:anywhere;line-height:1.55}</style>"+body).encode(),"text/html; charset=utf-8","html"

class Handler(BaseHTTPRequestHandler):
    server_version="CyberProofX/2.0"
    def log_message(self,fmt,*args): pass
    def send_data(self,b,typ="application/json",code=200,download=None):
        self.send_response(code); self.send_header("Content-Type",typ); self.send_header("Content-Length",str(len(b)))
        self.send_header("Cache-Control","no-store" if typ.startswith("application/json") or download else "no-cache")
        self.send_header("X-Content-Type-Options","nosniff"); self.send_header("Referrer-Policy","no-referrer")
        self.send_header("X-Frame-Options","DENY");self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; media-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        if download:self.send_header("Content-Disposition",f'attachment; filename="{download}"')
        self.end_headers()
        try:self.wfile.write(b)
        except (BrokenPipeError,ConnectionResetError):pass
    def js(self,obj,code=200):self.send_data(json.dumps(obj,ensure_ascii=False).encode(),"application/json; charset=utf-8",code)
    def valid_host(self):
        return self.headers.get("Host") in (f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}")
    def do_GET(self):
        if not self.valid_host():return self.js({"error":"Local host only"},403)
        u=urlsplit(self.path); q=parse_qs(u.query); path=u.path
        try:
            if path=="/": return self.send_data((ROOT/"static/index.html").read_bytes(),"text/html; charset=utf-8")
            if path.startswith("/static/"):
                name=path.split("/")[-1]
                if name not in {"app.css","app.js","network-ui.js","device-ui.js","forensic.mp4","poster.jpg","favicon.png","reconstruction.mp4","reconstruction.jpg"}:return self.js({"error":"Not found"},404)
                f=ROOT/"static"/name
                types={"app.js":"application/javascript; charset=utf-8","app.css":"text/css; charset=utf-8","forensic.mp4":"video/mp4","poster.jpg":"image/jpeg","favicon.png":"image/png","network-ui.js":"application/javascript; charset=utf-8","device-ui.js":"application/javascript; charset=utf-8","reconstruction.mp4":"video/mp4","reconstruction.jpg":"image/jpeg"}
                return self.send_data(f.read_bytes(),types[name])
            with LOCK:
                db=load()
                if path=="/api/init":
                    return self.js({"token":TOKEN,"cases":[{k:c[k] for k in ("id","title","demo","created","scope")} for c in db["cases"]],"benchmark":engine.benchmark(),"ocr":bool(os.getenv("TESSERACT_CMD") or __import__("shutil").which("tesseract") or Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe").exists())})
                if path=="/api/stress":return self.js(engine.stress_tests())
                if path=="/api/network":
                    return self.js(network_payload(db,q.get("scope",["demo"])[0]))
                if path=="/api/devices":
                    return self.js(device_payload(db,q.get("scope",["demo"])[0]))
                if path=="/api/devices/template":
                    sample=",".join(devices.FIELDS)+"\n"
                    return self.send_data(sample.encode(),"text/csv; charset=utf-8",download="device-log-template.csv")
                if path=="/api/devices/export":
                    result=device_payload(db,q.get("scope",["demo"])[0])
                    for c in result["cases"]:c.pop("title",None)
                    return self.send_data(json.dumps(result,ensure_ascii=False,indent=2).encode(),"application/json",download="CyberProof-X-device-leads.json")
                if path=="/api/resilience":return self.js(network.resilience())
                if path=="/api/network/export":
                    result=network_payload(db,q.get("scope",["demo"])[0])
                    # Mask identifiers, omit analyst notes and user case titles.
                    for n in result["graph"]["nodes"]:
                        if n["type"]=="case":n["label"]=n["id"]
                    for pair in result["pairs"]:pair.pop("a_title",None);pair.pop("b_title",None)
                    for item in result["history"]:item.pop("reason",None)
                    return self.send_data(json.dumps(result,ensure_ascii=False,indent=2).encode(),"application/json",200,"CyberProof-X-network.json")
                if path=="/api/case":return self.js(payload(case_by(db,q.get("id",[""])[0])))
                if path=="/api/report":
                    c=case_by(db,q.get("id",[""])[0]); f=q.get("format",["html"])[0]
                    if f not in ("pdf","json","html"):raise ValueError("Unknown report format.")
                    b,typ,ext=report(c,f);return self.send_data(b,typ,download=f"CyberProof-{c['id']}.{ext}")
            return self.js({"error":"Not found"},404)
        except ValueError as e:return self.js({"error":str(e)},400)
        except Exception as e:return self.js({"error":"Operation failed: "+type(e).__name__},500)
    def do_POST(self):
        origin=self.headers.get("Origin")
        permitted={f"http://localhost:{self.server.server_port}",f"http://127.0.0.1:{self.server.server_port}"}
        if not self.valid_host() or (origin and origin not in permitted) or not secrets.compare_digest(self.headers.get("X-Case-Token",""),TOKEN):return self.js({"error":"Local session token required"},403)
        try:
            length=int(self.headers.get("Content-Length","0"))
            if not 0<length<=MAX_REQUEST:return self.js({"error":"Invalid request size"},413)
            req=json.loads(self.rfile.read(length)); path=urlsplit(self.path).path
            with LOCK:
                db=load()
                if path=="/api/demo":
                    c=next((i for i in db["cases"] if i["demo"] and i["title"].startswith("Orchid")),None)
                    if c is None:
                        if not any(i["demo"] for i in db["cases"]):c=seed_network(db)
                        else:c=demo(db)
                        save(db)
                    return self.js(payload(c))
                if path=="/api/devices/demo":
                    count=seed_devices(db);save(db);return self.js({"added":count})
                if path=="/api/network/decision":
                    item=network_record(db,req);save(db);return self.js(item)
                if path=="/api/new":c=new_case(db,req.get("title",""),req.get("claimed"));save(db);return self.js(payload(c))
                c=case_by(db,req.get("id"))
                if path=="/api/scope":
                    if c["demo"]:raise ValueError("Synthetic demo scope is fixed.")
                    if not isinstance(req.get("enabled"),bool):raise ValueError("Explicit authorization choice required.")
                    c["scope"]=bool(req["enabled"]);audit(c,"CORRELATION_SCOPE","Included by local analyst" if c["scope"] else "Excluded by local analyst");save(db);return self.js(payload(c))
                if path=="/api/upload":
                    files=req.get("files",[])
                    if not isinstance(files,list) or not 1<=len(files)<=8:raise ValueError("Upload 1–8 files at a time.")
                    errors=[];added=[]
                    for f in files:
                        try:added.append(add_doc(c,f["name"],f.get("kind","other"),base64.b64decode(f["data"],validate=True),f.get("transcription")))
                        except (ValueError,KeyError,binascii.Error) as e:errors.append(str(e))
                    save(db); r=payload(c);r["upload_errors"]=errors;r["added_count"]=len(added);return self.js(r)
                if path=="/api/note":
                    text=str(req.get("text","")).strip()
                    if not text:raise ValueError("Enter text first.")
                    add_doc(c,str(req.get("name","note"))+".txt",req.get("kind","note"),text.encode());save(db);return self.js(payload(c))
                if path=="/api/review":
                    d=next((d for d in c["docs"] if d["id"]==req.get("doc")),None)
                    if not d:raise ValueError("Evidence not found.")
                    kind=req.get("kind",d["kind"])
                    if kind not in KINDS:raise ValueError("Invalid evidence type.")
                    if (kind=="device_log")!=(d["kind"]=="device_log"):raise ValueError("Device log type is fixed at ingestion. Upload original CSV as device evidence.")
                    if d["kind"]=="device_log" and "text" in req:raise ValueError("Device log analysis uses immutable original CSV; transcription is not supported.")
                    d["kind"]=kind
                    if "text" in req:
                        d["text"]=str(req["text"])[:engine.MAX_TEXT];d["status"]="User transcription — review against original"
                    audit(c,"EVIDENCE_REVIEWED",d["id"]+" | "+kind+" | transcription SHA-256 "+engine.sha(d["text"].encode()));save(db);return self.js(payload(c))
                if path=="/api/claim":
                    c["claimed"]=parse_claim(req.get("claimed"));audit(c,"CLAIM_UPDATED","Claim updated to "+str(c["claimed"])+" paise");save(db);return self.js(payload(c))
                if path=="/api/verify":
                    result=integrity(c);audit(c,"INTEGRITY_CHECK",f"{sum(i['ok'] for i in result)}/{len(result)} originals matched");save(db);return self.js(payload(c))
                if path=="/api/ask":
                    question=str(req.get("question","")).strip()[:1000]
                    if not question:raise ValueError("Enter a question.")
                    r=payload(c); good={i["id"] for i in r["analysis"]["integrity"] if i["ok"]}
                    return self.js(engine.assistant(question,c,[d for d in c["docs"] if d["id"] in good and d["kind"]!="device_log"],r["analysis"]))
                if path=="/api/delete":
                    if req.get("confirm")!=c["id"]:raise ValueError("Confirmation required.")
                    db["cases"].remove(c);save(db)
                    for d in c["docs"]:
                        try:(FILES/d["id"]).unlink(missing_ok=True)
                        except OSError:pass
                    return self.js({"ok":True})
            return self.js({"error":"Not found"},404)
        except (ValueError,KeyError,TypeError) as e:return self.js({"error":str(e)},400)
        except Exception as e:return self.js({"error":"Operation failed: "+type(e).__name__},500)
def initialize():
    with LOCK:
        db=load()
        if not DB.exists():seed_network(db);save(db)
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--port",type=int,default=8768);parser.add_argument("--no-browser",action="store_true");args=parser.parse_args()
    print("CyberProof X | encrypted local investigation vault")
    try:
        if not (DATA/"vault.check").exists():
            print("First launch: create a vault passphrase (minimum 10 characters). Remember it; no recovery key is stored.")
            password=getpass.getpass("New vault passphrase: ")
            if password!=getpass.getpass("Confirm passphrase: "):raise ValueError("Passphrases do not match.")
        else:password=getpass.getpass("Unlock vault passphrase: ")
        configure_vault(password);del password;initialize()
    except (ValueError,EOFError,KeyboardInterrupt) as exc:
        print("Vault could not be unlocked:",exc);return
    srv=ThreadingHTTPServer(("127.0.0.1",args.port),Handler)
    url=f"http://127.0.0.1:{args.port}"
    print("CyberProof X running at "+url+"\nPress Ctrl+C to stop. Local-only; evidence is stored in encrypted case_data_x.",flush=True)
    if not args.no_browser:webbrowser.open(url)
    try:srv.serve_forever()
    except KeyboardInterrupt:pass
    finally:srv.server_close()
if __name__=="__main__":main()
