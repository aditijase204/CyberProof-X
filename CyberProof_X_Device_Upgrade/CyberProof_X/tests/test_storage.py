import sys, tempfile, unittest, os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app
class StorageTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        app.DATA=Path(self.tmp.name);app.FILES=app.DATA/"originals";app.DB=app.DATA/"cases.vault";app.configure_vault("test-only-passphrase")
        self.db={"cases":[]};self.c=app.demo(self.db);app.save(self.db)
    def tearDown(self):self.tmp.cleanup()
    def test_demo(self):
        p=app.payload(self.c);self.assertEqual(p["analysis"]["total"],2500000);self.assertTrue(p["audit_ok"]);self.assertEqual(len(p["analysis"]["integrity"]),4)
    def test_tamper(self):
        d=next(d for d in self.c["docs"] if d["kind"]=="receipt")
        (app.FILES/d["id"]).write_bytes(b"altered")
        p=app.payload(self.c);self.assertEqual(p["analysis"]["total"],0);self.assertFalse(next(i for i in p["analysis"]["integrity"] if i["id"]==d["id"])["ok"])
    def test_audit(self):
        self.c["audit"][0]["detail"]="changed";self.assertFalse(app.audit_ok(self.c))
    def test_persistence(self):
        self.assertEqual(app.load()["cases"][0]["id"],self.c["id"])
    def test_export(self):
        for f in ["html","json"]:
            data,typ,ext=app.report(self.c,f);self.assertIn(b"CyberProof" if f=="html" else b"summary",data);self.assertNotIn(b"demo-invest@sample.invalid",data)
    def test_duplicate(self):
        with self.assertRaises(ValueError):app.add_doc(self.c,"dup.txt","chat",(app.ROOT/"examples/01_chat.txt").read_bytes())
    def test_path(self):
        d=app.add_doc(self.c,"../../test.txt","note",b"sample");self.assertEqual(d["name"],"test.txt")
if __name__=="__main__":unittest.main()
