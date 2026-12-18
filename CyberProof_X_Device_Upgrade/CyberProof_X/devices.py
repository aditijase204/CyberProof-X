"""Device-linked fraud lead triage from authorized, provider-issued session logs.
No client fingerprinting, network scanning, geolocation, or identity attribution.
"""
import csv, io, re, ipaddress, hashlib, hmac, json
from datetime import datetime, timezone
from collections import defaultdict, Counter

FIELDS = ("issuer", "event_id", "timestamp", "device_id", "account_id", "ip_address", "role", "outcome")
ROLES = {"initiator", "victim", "unknown"}
OUTCOMES = {"fraud_labeled", "disputed", "legitimate", "unknown"}
MAX_BYTES = 120_000
MAX_ROWS = 500
MAX_EVENTS = 5000
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:@-]{0,119}\Z")

def parse(raw):
    """Strict, one-record-per-line UTF-8 CSV; line numbers refer to original bytes."""
    if len(raw)>MAX_BYTES: raise ValueError("Device CSV exceeds 120 KB.")
    try: text=raw.decode("utf-8-sig")
    except UnicodeDecodeError: raise ValueError("Device CSV must be UTF-8.") from None
    reader=csv.reader(io.StringIO(text,newline=""),strict=True)
    try:
        if tuple(next(reader,()))!=FIELDS:
            raise ValueError("Device CSV header must be: "+",".join(FIELDS))
        if reader.line_num!=1: raise ValueError("Header must occupy one line.")
        out=[]
        while True:
            line=reader.line_num+1
            row=next(reader,None)
            if row is None:break
            if not row:continue
            if reader.line_num!=line or len(row)!=len(FIELDS):raise ValueError(f"CSV line {line}: expected eight fields on one line.")
            if len(out)>=MAX_ROWS:raise ValueError("Device CSV limit: 500 records.")
            r=dict(zip(FIELDS,(v.strip() for v in row)))
            for k in ("issuer","event_id","device_id","account_id"):
                if not TOKEN.fullmatch(r[k]):raise ValueError(f"CSV line {line}: {k} must be a nonempty provider-issued token (max 120 characters).")
            if r["role"] not in ROLES or r["outcome"] not in OUTCOMES:raise ValueError(f"CSV line {line}: invalid role or outcome.")
            try:
                if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:\d\d)",r["timestamp"]):raise ValueError()
                ts=datetime.fromisoformat(r["timestamp"].replace("Z","+00:00"))
                r["timestamp"]=ts.astimezone(timezone.utc).isoformat()
                if r["ip_address"]:r["ip_address"]=str(ipaddress.ip_address(r["ip_address"]))
            except (ValueError, OverflowError):raise ValueError(f"CSV line {line}: invalid timestamp (ISO 8601 with timezone) or IP.") from None
            r["line"]=line;out.append(r)
        if not out:raise ValueError("Device CSV has no records.")
        return out
    except csv.Error:raise ValueError(f"Malformed CSV near line {reader.line_num}.") from None

def pseudonym(key,scope,kind,*parts):
    data=json.dumps([scope,kind,*parts],ensure_ascii=False,separators=(",",":")).encode()
    return kind+"-"+hmac.new(key,b"device-intel-v1\0"+data,hashlib.sha256).hexdigest()[:24].upper()

def investigate(sources, key, scope):
    """sources: iterable of (case id, doc id, validated-original CSV bytes).
    Unique (issuer,event_id) records count once; conflicting copies are quarantined.
    A copied event cannot corroborate a cross-case link.
    """
    records=defaultdict(list); bad=[]; total=0
    for cid,did,raw in sources:
        try: rows=parse(raw)
        except ValueError as ex:
            bad.append({"case":cid,"source":did,"reason":str(ex)});continue
        total+=len(rows)
        if total>MAX_EVENTS:raise ValueError("Device intelligence supports up to 5,000 imported records per scope. Narrow the authorized case scope.")
        for r in rows:records[(r["issuer"],r["event_id"])].append((r,{"case":cid,"source":did,"line":r["line"]}))
    groups=defaultdict(list); ips=defaultdict(set); conflicts=[]; duplicates=0
    for (issuer,event), copies in records.items():
        eid=pseudonym(key,scope,"EVT",issuer,event)
        signatures={tuple(r[k] for k in FIELDS) for r,c in copies}
        if len(signatures)>1:
            conflicts.append({"event":eid,"cites":[c for r,c in copies],"reason":"Same issuer/event ID has conflicting data; all copies excluded."});continue
        duplicates+=len(copies)-1
        r=copies[0][0]
        did=pseudonym(key,scope,"DEV",issuer,r["device_id"])
        acct=pseudonym(key,scope,"ACC",issuer,r["account_id"])
        ip=pseudonym(key,scope,"NET",r["ip_address"]) if r["ip_address"] else None
        if ip:ips[ip].add(did)
        cites=[c for _,c in copies]
        groups[did].append({"event":eid,"timestamp":r["timestamp"],"account":acct,"ip":ip,"role":r["role"],"outcome":r["outcome"],"cites":cites})
    devices=[]
    for did,events in groups.items():
        flagged=[r for r in events if r["role"]=="initiator" and r["outcome"] in {"fraud_labeled","disputed"}]
        independent={next(iter(ids)) for r in flagged if len(ids:={c["case"] for c in r["cites"]})==1}
        accounts={r["account"] for r in flagged}
        allcases={c["case"] for r in events for c in r["cites"]}
        reasons=[]
        if any(r["outcome"]=="fraud_labeled" for r in flagged):reasons.append({"points":35,"label":"Provider fraud-labelled initiating event"})
        if any(r["outcome"]=="disputed" for r in flagged):reasons.append({"points":20,"label":"Disputed initiating event"})
        if len(independent)>=2:reasons.append({"points":25,"label":"Distinct flagged events in two or more cases"})
        if len(accounts)>=2:reasons.append({"points":20,"label":"Flagged initiating activity across multiple account tokens"})
        score=sum(r["points"] for r in reasons)
        level="priority" if score>=75 and len(independent)>=2 and any(r["outcome"]=="fraud_labeled" for r in flagged) else "review" if flagged else "context"
        devices.append({"id":did,"score":score,"level":level,"reasons":reasons,"cases":sorted(allcases),"flagged_cases":sorted(independent),"flagged_accounts":len(accounts),"flagged_events":len(flagged),"events":sorted(events,key=lambda r:(r["timestamp"],r["event"]))})
    devices.sort(key=lambda d:(d["level"]!="priority",d["level"]=="context",-d["score"],d["id"]))
    return {"scope":scope,"devices":devices,"records":total,"unique_events":sum(len(d["events"]) for d in devices),"duplicates":duplicates,"conflicts":conflicts,"invalid":bad,
            "shared_networks":[{"id":ip,"devices":sorted(ds)} for ip,ds in sorted(ips.items()) if len(ds)>1],
            "levels":dict(Counter(d["level"] for d in devices)),
            "disclaimer":"Evidence-based lead ranking, not a fraud probability or proof of device ownership. Provider-issued identifiers and labels may be incorrect, reset, spoofed, or shared. IP overlap and victim/unknown roles contribute zero risk. No automatic blocking or physical tracking."}
