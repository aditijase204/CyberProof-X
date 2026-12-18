"""Original evidence-backed, role-aware cross-case association engine.
Uses transparent point-based lead ranking, lexical TF-IDF and multilingual concept
matching. Scores are not probabilities or proof of crime. No external requests.
"""
from collections import Counter,defaultdict
from itertools import combinations
from urllib.parse import urlsplit
from pathlib import Path
import json,math,re,unicodedata
import engine

ROOT=Path(__file__).resolve().parent
FAMILIES={"beneficiary":"Payment destination","domain":"Reported website","contact":"Reported contact"}
WEIGHTS={"beneficiary":4,"domain":3,"contact":3}
PUBLIC_DOMAINS={"google.com","gmail.com","outlook.com","yahoo.com","whatsapp.com","facebook.com","instagram.com","youtube.com","t.me","bit.ly","example.com","example.org","example.net"}
# Only labelled suspect-side/recipient attributes are extracted. Generic mentions,
# public platforms, account-owner identity and IP addresses are not matching keys.
LABELS={
 "beneficiary":re.compile(r"^\s*(?:beneficiary|payment handle|recipient|payee|destination)\s*[:=]\s*(.+)$",re.I),
 "domain":re.compile(r"^\s*(?:suspect website|website|reported url|url|domain)\s*[:=]\s*(.+)$",re.I),
 "contact":re.compile(r"^\s*(?:suspect contact|reported contact|suspect email|suspect phone)\s*[:=]\s*(.+)$",re.I),
}
CONCEPTS={
 "release_fee":("withdrawal fee","release charge","processing fee","unlock funds","release fee","nikasi shulk","निकासी शुल्क","रिलीज शुल्क","ಪ್ರಕ್ರಿಯಾ ಶುಲ್ಕ","ಹಣ ಬಿಡುಗಡೆ"),
 "advance_payment":("advance payment","deposit","upfront","registration fee","ಮುಂಗಡ","ಠೇವಣಿ","अग्रिम","जमा","पंजीकरण शुल्क"),
 "guaranteed_returns":("guaranteed return","fixed profit","double money","guaranteed profit","ಖಚಿತ ಲಾಭ","दोगुना पैसा","गारंटीड रिटर्न"),
 "job_offer":("job offer","recruitment","employment","ಕೆಲಸ","ನೌಕರಿ","नौकरी","भर्ती"),
 "urgency":("immediately","urgent","today only","before midnight","ತಕ್ಷಣ","ಇಂದೇ","तुरंत","आज ही"),
 "impersonation":("claimed to be","pretended","official officer","bank employee","ಅಧಿಕಾರಿ","पुलिस अधिकारी","बैंक कर्मचारी"),
 "verify_credentials":("otp","password","credential","verify account","ಓಟಿಪಿ","ಪಾಸ್‌ವರ್ಡ್","ओटीपी","पासवर्ड"),
}
def normalized_text(s):return unicodedata.normalize("NFKC",s).casefold()
def canonical(family,raw):
    raw=normalized_text(raw.strip()).strip(" ,;.")
    if family=="domain":
        try:
            value=raw.split()[0]
            url=urlsplit(value if "://" in value else "https://"+value)
            host=(url.hostname or "").rstrip(".")
            if host.startswith("www."):host=host[4:]
            host=host.encode("idna").decode("ascii")
            if not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+",host) or any(host==d or host.endswith("."+d) for d in PUBLIC_DOMAINS):return None
            return host
        except (ValueError,UnicodeError,IndexError):return None
    if family in ("beneficiary","contact"):
        m=re.fullmatch(r"[\w.\-+]{2,60}@[\w.\-]{2,60}",raw)
        if m:return raw
        if family=="contact":
            digits=re.sub(r"[ +()\-]","",raw)
            if re.fullmatch(r"91[6-9]\d{9}",digits):digits=digits[2:]
            if re.fullmatch(r"[6-9]\d{9}",digits):return digits
    return None
def mask(family,value):
    if family=="domain":
        # Mask host label in network and downloaded reports.
        parts=value.split(".");return parts[0][:3]+"•••."+parts[-1]
    if "@" in value:return value.split("@")[0][:3]+"•••@"+value.split("@")[1][:30]
    return "••••••"+value[-4:]
def concept_set(s):
    v=normalized_text(s)
    return {name for name,words in CONCEPTS.items() if any(w in v for w in words)}
def profile(case):
    refs=defaultdict(list);concepts=defaultdict(list);narrative=[];source_digests=defaultdict(list)
    # Caller filters by integrity, scope and authorization before analyzing.
    for doc in case.get("docs",[])[:80]:
        if doc["kind"]=="device_log":continue
        if doc.get("hash"):source_digests[doc["hash"]].append(doc["id"])
        for line_no,line in enumerate(doc.get("text","").splitlines()[:3000],1):
            if not line.strip():continue
            cite={"case":case["id"],"source":doc["id"],"line":line_no}
            label=False
            for fam,rx in LABELS.items():
                m=rx.match(line)
                if m:
                    label=True;v=canonical(fam,m[1])
                    if v and len(refs[(fam,v)])<6:refs[(fam,v)].append(cite)
            for name in concept_set(line):
                if len(concepts[name])<5:concepts[name].append(cite)
            if not label and doc["kind"] in ("chat","note","email"):
                # Keep text out of graph outputs; remove obvious identifiers before lexical match.
                s=engine.URL.sub(" ",engine.UPI.sub(" ",engine.PHONE.sub(" ",line)))
                s=re.sub(r"\d+"," ",s);s=re.sub(r"\b(?:synthetic|training|example|fictional|demo|complainant|agent)\b"," ",s,flags=re.I)
                narrative.append(s[:500])
    return {"case":case,"refs":refs,"concepts":concepts,"narrative":" ".join(narrative)[:25000],"digests":source_digests}
def word_counts(text):
    return Counter(t for t in engine.tokens(text) if len(t)>2 and t not in {"the","and","for","was","this","that","with","from","are","have","had","you","our","your","but","can","not","has"})
def vectors(profiles):
    counts=[word_counts(p["narrative"]) for p in profiles];df=Counter(t for c in counts for t in c)
    v=[]
    for c in counts:
        w={k:(1+math.log(n))*(1+math.log((1+len(counts))/(1+df[k]))) for k,n in c.items()}
        norm=math.sqrt(sum(x*x for x in w.values()))
        v.append({k:x/norm for k,x in w.items()} if norm else {})
    return v
def cosine(a,b):return sum(v*b.get(k,0) for k,v in a.items())
def network(cases,disabled=(),baseline=False):
    profiles=[profile(c) for c in cases];vs=vectors(profiles)
    pairs=[];edges=[];entity_map={};adj=defaultdict(set)
    case_nodes=[{"id":c["id"],"type":"case","label":c["title"],"demo":c.get("demo",False),"docs":len(c.get("docs",[]))} for c in cases]
    for i,j in combinations(range(len(cases)),2):
        a,b=profiles[i],profiles[j];cid,did=cases[i]["id"],cases[j]["id"]
        duplicate=sorted(a["digests"].keys()&b["digests"].keys())
        dup_a={d for h in duplicate for d in a["digests"][h]}
        dup_b={d for h in duplicate for d in b["digests"][h]}
        def independent(refs,excluded):
            return {k:remaining for k,values in refs.items() if (remaining:=[x for x in values if x["source"] not in excluded])}
        ar,br=independent(a["refs"],dup_a),independent(b["refs"],dup_b)
        ac,bc=independent(a["concepts"],dup_a),independent(b["concepts"],dup_b)
        keys=sorted(k for k in ar.keys()&br.keys() if k[0] not in disabled)
        fs={k[0] for k in keys};common=sorted(ac.keys()&bc.keys())
        if "narrative" in disabled:common=[]
        jac=len(common)/len(ac.keys()|bc.keys()) if common else 0
        sim=cosine(vs[i],vs[j]) if "narrative" not in disabled else 0
        narrative=bool(len(common)>=1 and jac>=.25)
        # Exact families counted once, not once per repetition. Narrative may support
        # a specific beneficiary link, but cannot produce a lead on its own.
        points=sum(WEIGHTS[f] for f in fs)+(2 if narrative else 0)
        candidate=(bool(fs) if baseline else len(fs)>=2 or ("beneficiary" in fs and narrative)) and points>=3
        if not fs and not narrative and not duplicate and sim<.55:continue
        indicators=[]
        for fam,value in keys:
            eid="I-"+engine.sha((fam+"|"+value).encode())[:16]
            entity_map[eid]={"id":eid,"type":fam,"label":mask(fam,value),"detail":FAMILIES[fam]}
            indicators.append({"id":eid,"type":fam,"label":mask(fam,value),"cites":ar[(fam,value)]+br[(fam,value)]})
        narrative_cites=[{"concept":c,"cites":ac[c]+bc[c]} for c in common]
        duplicate_cites=[{"hash":h[:16]+"…","sources_a":a["digests"][h],"sources_b":b["digests"][h]} for h in duplicate]
        row={"a":cid,"b":did,"a_title":cases[i]["title"],"b_title":cases[j]["title"],"score":points,"status":"candidate" if candidate else "review","families":sorted(fs),"indicators":indicators,"concepts":narrative_cites,"lexical_similarity":round(sim,3),"concept_similarity":round(jac,3),"duplicates":duplicate_cites,"reason":"Multiple evidence families or payment destination with narrative support" if candidate and not baseline else ("Exact-match baseline" if candidate else "Insufficient independent evidence for grouping")}
        pairs.append(row)
        if candidate:
            adj[cid].add(did);adj[did].add(cid)
        for k in indicators:
            for caseid in (cid,did):edges.append({"a":caseid,"b":k["id"],"kind":k["type"]})
    # Explicit breadth-first traversal; candidate pair edges define connected components.
    groups=[];seen=set()
    for n in case_nodes:
        cid=n["id"]
        if cid in seen or not adj[cid]:continue
        queue=[cid];seen.add(cid);component=[]
        while queue:
            x=queue.pop(0);component.append(x)
            for y in sorted(adj[x]):
                if y not in seen:seen.add(y);queue.append(y)
        groups.append({"id":"G"+str(len(groups)+1),"cases":sorted(component)})
    groups.sort(key=lambda g:-len(g["cases"]))
    for g in groups:
        for n in case_nodes:
            if n["id"] in g["cases"]:n["group"]=g["id"]
    graph_edges=list({(x["a"],x["b"],x["kind"]):x for x in edges}.values())
    for p in pairs:
        if p["status"]=="candidate":graph_edges.append({"a":p["a"],"b":p["b"],"kind":"candidate","score":p["score"]})
    pairs.sort(key=lambda p:(p["status"]!="candidate",-p["score"],p["a"],p["b"]))
    return {"cases":len(cases),"pairs":pairs,"groups":groups,"graph":{"nodes":case_nodes+list(entity_map.values()),"edges":graph_edges},"candidate_count":sum(p["status"]=="candidate" for p in pairs),"review_count":sum(p["status"]=="review" for p in pairs),"disclaimer":"Candidate associations are not proof of fraud or identity. Scores are heuristic points, not probabilities. Common legitimate resources can generate false leads."}
def demo_fixture():
    data=json.loads((ROOT/"examples"/"network_demo.json").read_text(encoding="utf-8"))
    cases=[];truth={}
    for k,item in enumerate(data,1):
        cid="SYN-"+str(k).zfill(2)
        truth[cid]=item["group"];docs=[]
        for j,entry in enumerate(item["sources"],1):
            txt=entry["text"];docs.append({"id":cid+"-D"+str(j),"name":entry["name"],"kind":entry["kind"],"text":txt,"hash":engine.sha(txt.encode())})
        cases.append({"id":cid,"title":item["title"],"docs":docs,"demo":True,"scope":True})
    return cases,truth
def evaluate(cases,truth,disabled=(),baseline=False):
    result=network(cases,disabled,baseline)
    actual={tuple(sorted((a,b))) for a,b in combinations(truth,2) if truth[a] and truth[a]==truth[b]}
    pred={tuple(sorted((p["a"],p["b"]))) for p in result["pairs"] if p["status"]=="candidate"}
    tp=len(actual&pred);fp=len(pred-actual);fn=len(actual-pred);tn=len(list(combinations(truth,2)))-tp-fp-fn
    p=tp/(tp+fp) if tp+fp else 0;r=tp/(tp+fn) if tp+fn else 0
    return {"tp":tp,"fp":fp,"fn":fn,"tn":tn,"precision":round(p*100,1),"recall":round(r*100,1),"f1":round(200*p*r/(p+r),1) if p+r else 0,"pairs":len(pred),"groups":len(result["groups"])}
def resilience():
    cases,truth=demo_fixture()
    scenarios=[("Complete synthetic fixture",()),("Website evidence unavailable",("domain",)),("Recipient evidence unavailable",("beneficiary",)),("Narrative unavailable",("narrative",)),("One evidence family only",("domain","contact","narrative"))]
    return {"cases":len(cases),"positive_pairs":sum(1 for a,b in combinations(truth,2) if truth[a] and truth[a]==truth[b]),"results":[{"name":name,"omitted":list(disabled),"baseline":evaluate(cases,truth,disabled,True),"fusion":evaluate(cases,truth,disabled,False)} for name,disabled in scenarios],"disclaimer":"Labelled hand-written synthetic fixture; labels used only to evaluate. This is an internal exact-match comparison, not an executed NEXUS benchmark."}
