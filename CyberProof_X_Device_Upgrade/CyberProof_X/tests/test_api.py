import unittest, urllib.request, urllib.error, tempfile, threading, sys, base64, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app
from http.server import ThreadingHTTPServer
class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        app.DATA=Path(cls.tmp.name);app.FILES=app.DATA/"originals";app.DB=app.DATA/"cases.vault";app.configure_vault("test-only-passphrase")
        app.initialize()
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),app.Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        cls.base="http://127.0.0.1:"+str(cls.server.server_port)
        cls.init=cls.get("/api/init");cls.token=cls.init["token"]
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join();cls.tmp.cleanup()
    @classmethod
    def get(cls,path,raw=False):
        with urllib.request.urlopen(cls.base+path,timeout=5) as r:
            data=r.read();return data if raw else json.loads(data)
    @classmethod
    def post(cls,path,body,token=None):
        req=urllib.request.Request(cls.base+path,data=json.dumps(body).encode(),headers={"Content-Type":"application/json","X-Case-Token":cls.token if token is None else token})
        with urllib.request.urlopen(req,timeout=70) as r:return json.load(r)
    def test_static_assets(self):
        self.assertIn(b"CYBER",self.get("/",True));self.assertGreater(len(self.get("/static/forensic.mp4",True)),10000);self.assertIn(b"drawGraph",self.get("/static/app.js",True))
    def test_case_workflow(self):
        r=self.post("/api/new",{"title":"API test","claimed":"25000"});cid=r["case"]["id"]
        raw=(app.ROOT/"examples/02_receipt.txt").read_bytes()
        r=self.post("/api/upload",{"id":cid,"files":[{"name":"receipt.txt","kind":"receipt","data":base64.b64encode(raw).decode()}]})
        self.assertEqual(r["analysis"]["total"],2500000);self.assertEqual(r["added_count"],1)
        r=self.post("/api/ask",{"id":cid,"question":"What is the amount?"});self.assertIn("25,000",r["answer"]);self.assertEqual(len(r["citations"]),1)
        r=self.post("/api/verify",{"id":cid});self.assertTrue(r["analysis"]["integrity"][0]["ok"])
        report=self.get("/api/report?id="+cid+"&format=json");self.assertIn("25,000",report["summary"]["Document-supported payments"])
        self.assertTrue(self.post("/api/delete",{"id":cid,"confirm":cid})["ok"])
    def test_network_workflow(self):
        r=self.get("/api/network?scope=demo");self.assertEqual(r["candidate_count"],4)
        p=r["pairs"][0]
        self.post("/api/network/decision",{"scope":"demo","a":p["a"],"b":p["b"],"decision":"review","reason":"Fixture only"})
        r=self.get("/api/network?scope=demo");self.assertEqual(len(r["history"]),1);self.assertTrue(r["audit_ok"])
        export=self.get("/api/network/export?scope=demo")
        self.assertNotIn("a_title",export["pairs"][0]);self.assertNotIn("reason",export["history"][0])
        self.assertEqual(self.get("/api/resilience")["positive_pairs"],4)
        local=self.post("/api/new",{"title":"Scope test"});cid=local["case"]["id"]
        self.assertEqual(self.get("/api/network?scope=local")["cases"],0)
        self.post("/api/scope",{"id":cid,"enabled":True})
        self.assertEqual(self.get("/api/network?scope=local")["cases"],1)
        self.post("/api/scope",{"id":cid,"enabled":False})
        self.assertEqual(self.get("/api/network?scope=local")["cases"],0)
        self.assertGreater(len(self.get("/static/reconstruction.mp4",True)),10000)
        self.assertIn(b"drawConstellation",self.get("/static/network-ui.js",True))
    def test_device_workflow(self):
        self.assertIn(b"Device intelligence",self.get("/",True))
        self.assertIn(b"deviceView",self.get("/static/device-ui.js",True))
        self.assertEqual(self.post("/api/devices/demo",{})["added"],6)
        self.assertEqual(self.post("/api/devices/demo",{})["added"],0)
        r=self.get("/api/devices?scope=demo")
        self.assertEqual(r["levels"]["priority"],1)
        self.assertEqual(r["unique_events"],7)
        self.assertIn(b"issuer,event_id,timestamp",self.get("/api/devices/template",True))
        exported=self.get("/api/devices/export?scope=demo")
        self.assertNotIn("title",exported["cases"][0])
        self.assertNotIn("token-alpha",str(exported));self.assertNotIn("192.0.2.10",str(exported))
        c=self.post("/api/new",{"title":"Device API test"})["case"];cid=c["id"]
        raw=(app.ROOT/"examples/devices/orchid.csv").read_bytes()
        r=self.post("/api/upload",{"id":cid,"files":[{"name":"logs.csv","kind":"device_log","data":base64.b64encode(raw).decode()}]})
        self.assertEqual(r["added_count"],1)
        self.assertEqual(self.get("/api/devices?scope=local")["unique_events"],0)
        self.post("/api/scope",{"id":cid,"enabled":True})
        self.assertEqual(self.get("/api/devices?scope=local")["unique_events"],2)
        with self.assertRaises(urllib.error.HTTPError):
            self.post("/api/review",{"id":cid,"doc":r["case"]["docs"][0]["id"],"text":"changed"})
        self.post("/api/delete",{"id":cid,"confirm":cid})
    def test_invalid_token(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:self.post("/api/new",{"title":"blocked"},"bad")
        self.assertEqual(cm.exception.code,403)
    def test_stress(self):
        r=self.get("/api/stress");self.assertEqual(r["passed"],r["total"])
    def test_pdf_optional(self):
        try:import pypdf, reportlab
        except ImportError:self.skipTest("optional PDF dependencies not installed")
        cid=self.init["cases"][0]["id"]; data=self.get("/api/report?id="+cid+"&format=pdf",True);self.assertTrue(data.startswith(b"%PDF"))
        r=self.post("/api/new",{"title":"PDF test","claimed":"25000"});cid=r["case"]["id"]
        raw=(app.ROOT/"examples/05_extra_receipt.pdf").read_bytes()
        r=self.post("/api/upload",{"id":cid,"files":[{"name":"receipt.pdf","kind":"receipt","data":base64.b64encode(raw).decode()}]})
        self.assertEqual(r["analysis"]["total"],2500000)
    def test_image_ocr_optional(self):
        import shutil
        if not shutil.which("tesseract"):self.skipTest("Tesseract not installed")
        try:import PIL
        except ImportError:self.skipTest("Pillow not installed")
        r=self.post("/api/new",{"title":"OCR test","claimed":"25000"});cid=r["case"]["id"]
        raw=(app.ROOT/"examples/06_extra_receipt.png").read_bytes()
        r=self.post("/api/upload",{"id":cid,"files":[{"name":"receipt.png","kind":"receipt","data":base64.b64encode(raw).decode()}]})
        self.assertEqual(r["analysis"]["total"],2500000)
if __name__=="__main__":unittest.main()
