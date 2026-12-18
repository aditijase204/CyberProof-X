import sys, unittest, tempfile, os, json, subprocess, urllib.request, base64
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import engine
def doc(i,kind,text):
    return {"id":i,"name":i+".txt","kind":kind,"text":text}
def receipt(ref="REF-000001",amt="25,000",status="successful"):
    return f"Date: 2026-12-10 10:25\nTransaction ID: {ref}\nAmount: INR {amt}.00\nStatus: {status}"
class EngineTest(unittest.TestCase):
    def test_amount_reconciliation(self):
        a=engine.analyze({"claimed":5000000},[doc("E1","receipt",receipt()),doc("E2","chat","Requested INR 25000")])
        self.assertEqual(a["total"],2500000);self.assertTrue(any(x["title"]=="Claim / receipt discrepancy" for x in a["issues"]))
    def test_duplicate(self):
        a=engine.analyze({},[doc("E1","receipt",receipt()),doc("E2","receipt",receipt())])
        self.assertEqual(a["total"],2500000);self.assertEqual(len(a["accepted"]),1)
    def test_conflict(self):
        a=engine.analyze({},[doc("E1","receipt",receipt()),doc("E2","receipt",receipt(amt="50,000"))])
        self.assertEqual(a["total"],0);self.assertTrue(any(x["title"]=="Conflicting receipt amounts" for x in a["issues"]))
    def test_pending_and_nonreceipt(self):
        a=engine.analyze({},[doc("E1","receipt",receipt(status="pending")),doc("E2","chat",receipt())])
        self.assertEqual(a["total"],0)
    def test_timeline(self):
        a=engine.analyze({},[doc("E1","chat","2026-12-10 11:00 request\n2026-12-10 10:00 message\n12:00 undated")])
        self.assertTrue(a["events"][0]["time"].startswith("2026-12-10T10:00"))
        self.assertIn("date unknown",a["events"][-1]["time"])
    def test_source_retrieval(self):
        docs=[doc("E1","chat","investment withdrawal fee"),doc("E2","note","family lunch")]
        a=engine.assistant("withdrawal references",{},docs,engine.analyze({},docs))
        self.assertEqual(a["citations"][0]["source"],"E1")
    def test_graph(self):
        a=engine.analyze({},[doc("E1","chat","demo-user@sample.invalid"),doc("E2","receipt",receipt()+"\ndemo-user@sample.invalid")])
        n=[n for n in a["graph"]["nodes"] if n["kind"]=="Handle / email"]
        self.assertEqual(len(n),1);self.assertEqual(sum(ed["b"]==n[0]["id"] for ed in a["graph"]["edges"]),2)
    def test_benchmark(self):
        b=engine.benchmark();self.assertEqual(b["test"],len(engine.TEST));self.assertTrue(0<=b["accuracy"]<=100)
if __name__=="__main__": unittest.main()
