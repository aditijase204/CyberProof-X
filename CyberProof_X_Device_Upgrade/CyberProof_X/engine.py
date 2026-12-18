"""Offline evidence extraction, evidence graph, verification and retrieval."""
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from datetime import datetime, timezone
import csv, io, hashlib, json, math, re, shutil, subprocess, tempfile, os, unicodedata

MAX_TEXT = 120_000
AMOUNT = re.compile(r"(?:₹|\bINR\s*|\bRs\.?\s*)\s*([\d,]+(?:\.\d{1,2})?)", re.I)
REF = re.compile(r"\b(?:UTR|transaction\s*(?:id|ref(?:erence)?)|reference\s*(?:id|no)?)\s*[:#=-]?\s*([A-Za-z0-9][A-Za-z0-9-]{5,35})\b", re.I)
DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}(?::\d{2})?)\b")
TIME = re.compile(r"\b(\d{1,2}:\d{2})\s*(AM|PM)?\b", re.I)
UPI = re.compile(r"\b[\w.\-]+@[\w.\-]+\b")
URL = re.compile(r"https?://[^\s<>\]\)]+", re.I)
PHONE = re.compile(r"(?<!\w)(?:\+91[ -]?)?[6-9]\d{9}(?!\w)")
WORDS = re.compile(r"[^\W_]+", re.UNICODE)

def sha(b): return hashlib.sha256(b).hexdigest()
def utc(): return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
def normalize(s): return unicodedata.normalize("NFKC", s)
def tokens(s): return WORDS.findall(normalize(s).lower())
def amounts(s):
    vals=[]
    for x in AMOUNT.findall(normalize(s)):
        try:
            n=Decimal(x.replace(",",""))
            if 0 < n <= Decimal("100000000000"): vals.append(int(n*100))
        except (InvalidOperation, ValueError): pass
    return vals

def money(p):
    return "₹{:,.2f}".format(p/100)

def extract_bytes(name, data):
    ext=Path(name).suffix.lower()
    if ext in (".txt",".csv",".json",".eml",".log",".md"):
        return data.decode("utf-8-sig",errors="replace")[:MAX_TEXT],"Text decoded"
    if ext==".pdf":
        try:
            from pypdf import PdfReader
            reader=PdfReader(io.BytesIO(data))
            if reader.is_encrypted: return "", "Encrypted PDF — use a readable copy or manual transcription"
            out="\n".join(p.extract_text() or "" for p in reader.pages[:30])[:MAX_TEXT]
            return out, "PDF text (first 30 pages)" if out.strip() else "Scanned PDF — supply page images or manual transcription"
        except Exception as e: return "", "PDF extraction unavailable or unreadable: "+type(e).__name__
    if ext in (".png",".jpg",".jpeg",".webp"):
        exe=os.getenv("TESSERACT_CMD") or shutil.which("tesseract")
        if not exe:
            for candidate in (r"C:\Program Files\Tesseract-OCR\tesseract.exe",r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"):
                if Path(candidate).is_file(): exe=candidate; break
        if not exe: return "", "OCR optional — install Tesseract or enter a manual transcription"
        try:
            from PIL import Image
            Image.MAX_IMAGE_PIXELS=25_000_000
            with Image.open(io.BytesIO(data)) as im:
                if im.width*im.height>25_000_000: return "", "Image too large for OCR"
                with tempfile.TemporaryDirectory() as tmp:
                    p=Path(tmp)/"image.png"; im.convert("RGB").save(p)
                    lang=os.getenv("CYBERPROOF_OCR_LANG","eng")
                    r=subprocess.run([exe,str(p),"stdout","-l",lang],capture_output=True,timeout=45,check=True)
                    out=r.stdout.decode("utf-8",errors="replace")[:MAX_TEXT]
                    return out, "OCR ("+lang+") — review transcription" if out.strip() else "OCR found no readable text"
        except Exception as e: return "", "OCR unavailable: "+type(e).__name__
    return "", "Unsupported file type"

TRAIN=[
("phishing","verify account urgently login credentials suspicious link account suspended"),
("phishing","bank blocked verify otp password message click link"),
("phishing","security alert reset your banking password update KYC account verification"),
("phishing","email asks to sign in through unfamiliar website credentials"),
("impersonation","person claimed to be police officer manager official demanded money"),
("impersonation","pretended to be bank employee asked me to transfer emergency money"),
("impersonation","fake relative called claiming emergency and requested assistance"),
("impersonation","impersonated government authority threat arrest payment demanded"),
("investment","investment trading platform promised guaranteed profit withdrawal fee"),
("investment","crypto investment returns fake dashboard deposit funds"),
("investment","scheme promised double money profits commission trading app"),
("investment","investment agent requested deposit before releasing earnings"),
("payment","UPI payment transfer receipt amount transaction successful debit"),
("payment","bank statement credited debited payment transaction reference"),
("payment","money sent transaction id beneficiary payment confirmation"),
("payment","receipt amount status paid transfer bank account"),
("other","class timetable meeting project discussion normal message"),
("other","delivery update order shipped appointment confirmation"),
("other","hello good morning lunch with family tomorrow"),
("other","general notes and document unrelated to payment"),
]
TEST=[
("phishing","account verification password reset via a link"),
("impersonation","fake officer threatened arrest and demanded payment"),
("investment","trading investment deposit and promised profit"),
("payment","transaction successful UPI receipt amount debited"),
("other","meeting tomorrow class timetable"),
("phishing","banking credentials requested by email"),
("impersonation","claimed to be my relative and requested emergency money"),
("investment","guaranteed returns and withdrawal fee for investment"),
("payment","bank receipt transfer transaction id"),
("other","family lunch appointment"),
("phishing","a message says confirm your profile using a new portal"),
("impersonation","someone claimed to be from the tax department and requested a transfer"),
("investment","broker promised fixed gains and asked for a release charge"),
("payment","receipt showing successful investment transfer reference"),
("other","bank branch appointment to verify updated address"),
("other","discussion about investment risk in tomorrow's class"),
("impersonation","someone used our company director's identity to request an urgent transfer"),
("phishing","the sender wants my secret security code entered in a website"),
("investment","the trading service will not let me withdraw unless I pay more"),
("payment","transfer completed and the sender shared a receipt"),
]
def classify(s):
    labs=sorted(set(x for x,_ in TRAIN)); counts={k:Counter() for k in labs}
    vocab=set()
    for lab,t in TRAIN:
        ts=tokens(t); counts[lab].update(ts); vocab.update(ts)
    ts=[t for t in tokens(s) if t in vocab]
    if not ts:return {"label":"unclassified","score":0,"matched":0}
    scores={lab:sum(math.log((counts[lab][t]+1)/(sum(counts[lab].values())+len(vocab))) for t in ts) for lab in labs}
    top=max(scores,key=scores.get)
    ex={k:math.exp(v-max(scores.values())) for k,v in scores.items()}
    return {"label":top,"score":round(ex[top]/sum(ex.values())*100,1),"matched":len(ts)}

def benchmark():
    labs=sorted({x for x,_ in TEST})
    preds=[(a,classify(b)["label"]) for a,b in TEST]
    details=[]
    for lab in labs:
        tp=sum(a==lab==p for a,p in preds); fp=sum(a!=lab and p==lab for a,p in preds); fn=sum(a==lab and p!=lab for a,p in preds)
        precision=tp/(tp+fp) if tp+fp else 0; recall=tp/(tp+fn) if tp+fn else 0
        details.append({"label":lab,"precision":round(precision*100,1),"recall":round(recall*100,1),"f1":round(200*precision*recall/(precision+recall),1) if precision+recall else 0})
    return {"train":len(TRAIN),"test":len(TEST),"accuracy":round(100*sum(a==p for a,p in preds)/len(preds),1),"macro_f1":round(sum(d["f1"] for d in details)/len(details),1),"per_class":details,"cases":[{"expected":a,"predicted":p,"text":t} for (a,t),(_,p) in zip(TEST,preds)]}

def extract(doc):
    text=normalize(doc.get("text","")); events=[]; entities=[]; receipts=[]
    # Line level event extraction: never invent date/time or infer an unknown chronology.
    for i,line in enumerate(text.splitlines()[:3000],1):
        if not line.strip(): continue
        v=amounts(line); d=DATE.search(line); tm=TIME.search(line); stamp=""
        if d:
            try: stamp=datetime.fromisoformat(d[1]+"T"+d[2]).isoformat()
            except ValueError: pass
        elif tm:
            try:
                pattern="%I:%M %p" if tm[2] else "%H:%M"
                stamp=datetime.strptime(tm[1]+(" "+tm[2].upper() if tm[2] else ""),pattern).strftime("%H:%M")+" (date unknown)"
            except ValueError: pass
        if stamp or v:
            events.append({"time":stamp or "Time unknown","source":doc["id"],"line":i,"text":line[:350],"amounts":v})
        for kind,rx in [("Reference",REF),("Handle / email",UPI),("URL",URL),("Phone",PHONE)]:
            for m in rx.finditer(line):
                val=(m[1] if kind=="Reference" else m[0]).rstrip(".,;:").lower()
                entities.append({"kind":kind,"value":val,"source":doc["id"],"line":i})
    # A receipt must be explicitly tagged by the user. A single reference and an
    # explicit amount field and successful debit status are required for aggregation.
    if doc["kind"]=="receipt":
        refs=set(x.lower() for x in REF.findall(text))
        amt_lines=[]
        for i,line in enumerate(text.splitlines(),1):
            if re.search(r"\b(?:amount|total(?: paid)?|debited)\b",line,re.I):
                amt_lines.extend((n,i) for n in amounts(line))
        vals=set(n for n,_ in amt_lines)
        success=bool(re.search(r"\b(?:status\s*[:=]\s*(?:success(?:ful)?|paid|completed)|payment successful|transaction successful)\b",text,re.I))
        bad=bool(re.search(r"\b(?:failed|reversed|refund(?:ed)?|pending|cancelled|credit(?:ed)?)\b",text,re.I))
        if len(refs)==1 and len(vals)==1 and success and not bad:
            receipts.append({"ref":next(iter(refs)),"amount":next(iter(vals)),"source":doc["id"],"line":amt_lines[0][1]})
    return events,entities,receipts

def masked(kind,value):
    if kind=="URL": return value.split("/")[2][:40] if "://" in value else "[URL]"
    if kind=="Phone": return "••••••"+value[-4:]
    if kind=="Reference": return "REF…"+value[-4:]
    if kind=="Handle / email": return value[:2]+"•••@"+value.split("@")[-1][:30]
    return "[redacted]"

def analyze(case, docs, integrity=None):
    events=[]; entities=[]; recs=[]; issues=[]; checks=[]
    for doc in docs:
        if doc["kind"]=="device_log":continue
        e,n,r=extract(doc); events+=e; entities+=n; recs+=r
        if not doc["text"].strip(): issues.append({"level":"warning","title":"Unreadable evidence","detail":"No extractable text in "+doc["name"]+". Review OCR or add a transcription.","sources":[doc["id"]]})
        if doc["kind"]=="receipt" and not r: issues.append({"level":"warning","title":"Receipt requires review","detail":"A unique reference, explicit amount and successful payment status could not be established.","sources":[doc["id"]]})
    groups=defaultdict(list)
    for r in recs: groups[r["ref"]].append(r)
    accepted=[]; total=0
    for ref,rows in groups.items():
        vals={r["amount"] for r in rows}; ids=sorted({r["source"] for r in rows})
        if len(vals)>1:
            issues.append({"level":"danger","title":"Conflicting receipt amounts","detail":"Same reference has different amounts; omitted from total.","sources":ids})
        else:
            total+=rows[0]["amount"]; accepted.append({"ref":ref,"amount":rows[0]["amount"],"sources":ids})
            if len(rows)>1: issues.append({"level":"info","title":"Duplicate transaction","detail":"Matched reference counted only once.","sources":ids})
    claimed=case.get("claimed")
    if claimed is not None and claimed!=total:
        issues.append({"level":"danger","title":"Claim / receipt discrepancy","detail":"Reported "+money(claimed)+"; document-supported successful payments "+money(total)+". Difference "+money(abs(claimed-total))+". Review additional evidence or correct the claim.","sources":sorted({s for a in accepted for s in a["sources"]})})
    if not docs: issues.append({"level":"info","title":"No evidence yet","detail":"Add documents to build an evidence-backed case.","sources":[]})
    if not accepted and docs: issues.append({"level":"warning","title":"No aggregatable payment receipt","detail":"Payment requests and narrative claims are not counted as successful transfers.","sources":[]})
    if integrity:
        for item in integrity:
            if not item["ok"]: issues.append({"level":"danger","title":"Integrity mismatch","detail":"Stored original differs from its intake hash or is missing.","sources":[item["id"]]})
    checks=[{"title":"Receipt aggregation","result":f"{len(accepted)} unique document-supported payments","status":"review" if any(i["title"]=="Conflicting receipt amounts" for i in issues) else "pass"},{"title":"Claim reconciliation","result":"No claim supplied" if claimed is None else ("Matches document total" if claimed==total else "Difference requires review"),"status":"pass" if claimed is not None and claimed==total else "review"},{"title":"Evidence provenance","result":"Extracted events carry source ID and line number","status":"pass" if events else "review"},{"title":"Authenticity","result":"Not established — original sources and bank confirmation needed","status":"review"}]
    # Chronology separates complete datetime from time-only and undated readings.
    events.sort(key=lambda e:(0 if re.match(r"\d{4}-",e["time"]) else 1 if "date unknown" in e["time"] else 2,e["time"],e["source"],e["line"]))
    node_map={}; edges=set()
    for doc in docs: node_map[doc["id"]]={"id":doc["id"],"label":doc["name"],"kind":"Evidence","detail":doc["kind"]}
    for x in entities:
        key="N-"+sha((x["kind"]+"|"+x["value"]).encode())[:12]
        node_map[key]={"id":key,"label":masked(x["kind"],x["value"]),"kind":x["kind"],"detail":"Extracted indicator; not proof of ownership"}
        edges.add((x["source"],key))
    # cap graph for readability, preserve full event/provenance list elsewhere
    graph_nodes=list(node_map.values())[:100]; ids={x["id"] for x in graph_nodes}
    graph={"nodes":graph_nodes,"edges":[{"a":a,"b":b} for a,b in sorted(edges) if a in ids and b in ids]}
    return {"claimed":claimed,"total":total,"accepted":accepted,"events":events[:1000],"entity_count":len(node_map)-len(docs),"graph":graph,"issues":issues,"checks":checks,"triage":classify(" ".join(d["text"] for d in docs if d["kind"]!="device_log")),"integrity":integrity or []}

def retrieve(question,docs):
    # TF-IDF/cosine across individual nonempty source lines.
    chunks=[(d["id"],i,line[:750]) for d in docs for i,line in enumerate(d["text"].splitlines()[:3000],1) if line.strip()]
    q=Counter(tokens(question))
    if not q or not chunks:return []
    dc=[Counter(tokens(t)) for _,_,t in chunks]; df=Counter()
    for c in dc:df.update(c.keys())
    def vec(c):return {k:(1+math.log(v))*(1+math.log((1+len(dc))/(1+df[k]))) for k,v in c.items()}
    qv=vec(q); qn=math.sqrt(sum(v*v for v in qv.values()))
    scored=[]
    for (src,line,t),c in zip(chunks,dc):
        v=vec(c); norm=math.sqrt(sum(x*x for x in v.values()))
        score=sum(x*v.get(k,0) for k,x in qv.items())/(qn*norm) if qn and norm else 0
        if score>0.05:scored.append({"source":src,"line":line,"text":t,"similarity":round(score,3)})
    return sorted(scored,key=lambda x:-x["similarity"])[:5]

def assistant(question,case,docs,result):
    q=question.lower(); hits=retrieve(question,docs); cites=[]
    if re.search(r"\b(total|amount|loss|transferred|payment|paid|money)\b",q):
        answer="The document-supported successful payment total is "+money(result["total"])+". "
        answer+=("The user-reported claim is "+money(result["claimed"])+". " if result["claimed"] is not None else "No user-reported claim has been entered. ")
        answer+="This is not bank-verified loss. References are deduplicated; conflicting receipts are excluded."
        cites=[{"source":s,"line":None,"text":"Receipt used in total"} for a in result["accepted"] for s in a["sources"]]
    elif re.search(r"\b(contradiction|missing|gap|inconsisten\w*|verify|review)\b",q):
        answer="Review findings:\n"+"\n".join(i["title"]+": "+i["detail"] for i in result["issues"]) if result["issues"] else "No current rule-based discrepancies were found. This does not establish authenticity."
        cites=[{"source":s,"line":None,"text":i["title"]} for i in result["issues"] for s in i["sources"]]
    elif re.search(r"\b(timeline|when|chronolog\w*)\b",q):
        answer="The extracted timeline has "+str(len(result["events"]))+" events. Full dates are sorted chronologically; time-only or unknown dates require review."
        cites=[{"source":e["source"],"line":e["line"],"text":e["time"]+" — "+e["text"]} for e in result["events"][:8]]
    elif hits:
        answer="I found the following matching passages in this case. These are retrieved excerpts, not independently verified facts."
        cites=hits
    else: answer="I could not find supporting evidence for this question in the case. Add or review relevant evidence rather than relying on an inference."
    return {"answer":answer,"citations":cites[:12],"mode":"Local retrieval + deterministic verification"}

def stress_tests():
    """Execute isolated synthetic perturbations; never change stored evidence."""
    def d(i, kind, text): return {"id": i, "name": i+".txt", "kind":kind, "text":text}
    def r(i="DEMO-100001",a="25000",status="successful"):
        return f"Transaction ID: {i}\nAmount: INR {a}\nStatus: {status}"
    base=d("TEST-A","receipt",r())
    scenarios=[
      ("Duplicate transaction", "Two copies of the same receipt must not double-count.", [base,d("TEST-B","receipt",r())],2500000,"Duplicate transaction"),
      ("Conflicting amounts", "Different amounts with the same reference must be excluded.", [base,d("TEST-B","receipt",r(a="50000"))],0,"Conflicting receipt amounts"),
      ("Pending transfer", "Pending payments must not substantiate a loss.", [d("TEST-A","receipt",r(status="pending"))],0,"Receipt requires review"),
      ("Payment request only", "A payment request must not be treated as a successful transfer.", [d("TEST-A","chat","Please transfer INR 25000")],0,"No aggregatable payment receipt"),
      ("Unsupported claim", "The reported amount may exceed the document-supported total.", [base],2500000,"Claim / receipt discrepancy"),
    ]
    out=[]
    for name,desc,ds,expected,issue in scenarios:
        a=analyze({"claimed":5000000},ds)
        ok=a["total"]==expected and any(x["title"]==issue for x in a["issues"])
        out.append({"name":name,"description":desc,"expected":money(expected),"observed":money(a["total"]),"pass":ok,"finding":issue})
    a=assistant("unrelated meteorology",{},[base],analyze({},[base]))
    out.append({"name":"Unsupported assistant query","description":"An unrelated question must not invent evidence.","expected":"No supporting evidence","observed":a["answer"],"pass":not a["citations"] and "could not find" in a["answer"],"finding":"No citations"})
    changed=sha(b"changed bytes")!=sha(b"original bytes")
    out.append({"name":"Hash modification","description":"Simulated modification in memory must produce a different SHA-256 hash.","expected":"Mismatch","observed":"Mismatch" if changed else "Match","pass":changed,"finding":"In-memory only"})
    return {"results":out,"passed":sum(x["pass"] for x in out),"total":len(out)}
