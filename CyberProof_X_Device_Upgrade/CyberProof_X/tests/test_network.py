import tempfile,unittest,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app,network,engine,vault
class CorrelationTest(unittest.TestCase):
    def test_complete_fixture(self):
        cases,truth=network.demo_fixture();r=network.network(cases)
        self.assertEqual(r["candidate_count"],4);self.assertEqual(len(r["groups"]),2)
        self.assertEqual(network.evaluate(cases,truth)["fp"],0)
        self.assertEqual(network.evaluate(cases,truth,baseline=True)["fp"],3)
        for p in r["pairs"]:
            for i in p["indicators"]:
                self.assertTrue(all(c["line"]>0 for c in i["cites"]))
                self.assertEqual({c["case"] for c in i["cites"]},{p["a"],p["b"]})
    def test_missing_signals(self):
        r=network.resilience()["results"]
        self.assertEqual(r[-1]["fusion"]["recall"],0)
        self.assertEqual(r[2]["fusion"]["recall"],50)
    def test_public_platform(self):
        self.assertIsNone(network.canonical("domain","https://google.com/foo"))
        self.assertIsNone(network.canonical("domain","https://mail.google.com/foo"))
    def test_duplicate_bytes_not_corroboration(self):
        txt="Beneficiary: example@fake.invalid\nWebsite: https://example.pay.invalid\nWithdrawal fee"
        def c(id):
            return {"id":id,"title":id,"docs":[{"id":id+"-1","kind":"chat","text":txt,"hash":engine.sha(txt.encode())}]}
        r=network.network([c("a"),c("b")])
        self.assertEqual(r["candidate_count"],0);self.assertTrue(r["pairs"][0]["duplicates"])
        self.assertEqual(r["pairs"][0]["families"],[])
    def test_narrative_only(self):
        def c(id):
            txt="Withdrawal fee must be paid today only "+id
            return {"id":id,"title":id,"docs":[{"id":id+"-1","kind":"chat","text":txt,"hash":engine.sha(txt.encode())}]}
        r=network.network([c("a"),c("b")]);self.assertEqual(r["candidate_count"],0)
class VaultNetworkTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();app.DATA=Path(self.tmp.name);app.FILES=app.DATA/"originals";app.DB=app.DATA/"cases.vault";app.configure_vault("test-passphrase-only");app.initialize();self.db=app.load()
    def tearDown(self):self.tmp.cleanup()
    def test_encrypted_at_rest(self):
        self.assertNotIn(b"Orchid",app.DB.read_bytes())
        d=self.db["cases"][0]["docs"][0]
        self.assertEqual((app.FILES/d["id"]).read_bytes()[:4],b"CPX1")
        with self.assertRaises(ValueError):vault.open_vault(app.DATA,"incorrect-passphrase")
    def test_demo_live_matches_fixture(self):
        r=app.network_payload(self.db,"demo");self.assertEqual(r["cases"],8);self.assertEqual(r["candidate_count"],4);self.assertEqual(len(r["groups"]),2)
    def test_local_scope(self):
        a=app.new_case(self.db,"Private case");self.assertEqual(app.network_payload(self.db,"local")["cases"],0)
        a["scope"]=True
        self.assertEqual(app.network_payload(self.db,"local")["cases"],1)
        self.assertEqual(app.network_payload(self.db,"demo")["cases"],8)
    def test_invalid_source_excluded(self):
        c=self.db["cases"][0];d=c["docs"][0];(app.FILES/d["id"]).write_bytes(b"corrupted")
        result=app.network_payload(self.db,"demo")
        self.assertFalse(any(cite["source"]==d["id"] for p in result["pairs"] for i in p["indicators"] for cite in i["cites"]))
    def test_review_ledger(self):
        r=app.network_payload(self.db,"demo");p=r["pairs"][0]
        app.network_record(self.db,{"scope":"demo","a":p["a"],"b":p["b"],"decision":"review","reason":"Synthetic review"})
        self.assertTrue(app.network_audit_ok(self.db));app.save(self.db)
        db=app.load();self.assertEqual(len(db["network_audit"]),1)
        db["network_audit"][0]["reason"]="changed";self.assertFalse(app.network_audit_ok(db))
if __name__=="__main__":unittest.main()
