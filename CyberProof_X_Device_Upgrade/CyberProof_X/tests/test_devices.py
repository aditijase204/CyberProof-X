import csv, io, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import devices, app

KEY=b"test-key-only"*3
def raw(event="E1",device="D1",account="A1",issuer="P1",role="initiator",outcome="fraud_labeled",ip="192.0.2.1"):
    f=io.StringIO()
    w=csv.writer(f);w.writerow(devices.FIELDS)
    w.writerow([issuer,event,"2026-12-10T10:00:00+05:30",device,account,ip,role,outcome])
    return f.getvalue().encode()
def analyze(*docs,scope="local"):return devices.investigate(docs,KEY,scope)

class DeviceTest(unittest.TestCase):
    def test_demo_fixture(self):
        fixture=[(p.stem,"E-"+p.stem,p.read_bytes()) for p in sorted((app.ROOT/"examples/devices").glob("*.csv"))]
        r=analyze(*fixture)
        self.assertEqual(r["levels"],{"priority":1,"review":1,"context":3})
        d=r["devices"][0]
        self.assertEqual(d["score"],100);self.assertEqual(len(d["flagged_cases"]),3)
        self.assertEqual(d["flagged_accounts"],3)
        self.assertEqual(r["unique_events"],7)
        self.assertEqual(len(r["shared_networks"]),1)
        self.assertEqual(len(r["shared_networks"][0]["devices"]),3)
        self.assertEqual(sum(x["score"] for x in r["devices"] if x["level"]=="context"),0)
    def test_shared_ip_does_not_merge(self):
        r=analyze(("C1","X1",raw()),("C2","X2",raw(event="E2",device="D2",role="victim")))
        self.assertEqual(len(r["devices"]),2);self.assertEqual(len(r["shared_networks"]),1)
        self.assertEqual(r["devices"][1]["score"],0)
    def test_same_raw_token_other_issuer(self):
        r=analyze(("C1","X1",raw()),("C2","X2",raw(issuer="P2")))
        self.assertEqual(len(r["devices"]),2)
        self.assertNotIn("priority",r["levels"])
    def test_duplicate_no_crosscase(self):
        r=analyze(("C1","X1",raw()),("C2","X2",raw()))
        self.assertEqual(r["unique_events"],1);self.assertEqual(r["duplicates"],1)
        self.assertEqual(r["devices"][0]["flagged_cases"],[])
        self.assertEqual(r["devices"][0]["score"],35)
    def test_conflict_excluded(self):
        r=analyze(("C1","X1",raw()),("C2","X2",raw(outcome="legitimate")))
        self.assertEqual(r["unique_events"],0);self.assertEqual(len(r["conflicts"]),1)
    def test_independent_accounts_required_for_priority_threshold(self):
        r=analyze(("C1","X1",raw()),("C2","X2",raw(event="E2")))
        self.assertEqual(r["devices"][0]["score"],60)
        self.assertEqual(r["devices"][0]["level"],"review")
    def test_role_and_unknown_outcome(self):
        for role,outcome in [("victim","fraud_labeled"),("unknown","disputed"),("initiator","unknown"),("initiator","legitimate")]:
            r=analyze(("C1","X1",raw(role=role,outcome=outcome)))
            self.assertEqual(r["devices"][0]["score"],0)
    def test_masking_and_scope(self):
        a=analyze(("C1","X1",raw(device="raw-device-123",account="raw-account-456")),scope="local")
        b=analyze(("C1","X1",raw(device="raw-device-123",account="raw-account-456")),scope="demo")
        self.assertNotEqual(a["devices"][0]["id"],b["devices"][0]["id"])
        self.assertNotIn("raw-device-123",str(a));self.assertNotIn("raw-account-456",str(a));self.assertNotIn("192.0.2.1",str(a))
        self.assertEqual(a["devices"][0]["events"][0]["timestamp"],"2026-12-10T04:30:00+00:00")
    def test_invalid_input(self):
        for bad in [b"x,y\na,b",raw(role="wrong"),raw(ip="invalid"),raw(account=""),raw().replace(b"+05:30",b"")]:
            with self.assertRaises(ValueError):devices.parse(bad)
    def test_bad_csv_excluded(self):
        self.assertEqual(len(analyze(("C1","X1",b"broken"))["invalid"]),1)

class DeviceVaultTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        app.DATA=Path(self.tmp.name);app.FILES=app.DATA/"originals";app.DB=app.DATA/"cases.vault"
        app.configure_vault("test-only-passphrase")
        self.db={"cases":[],"network_audit":[]}
    def tearDown(self):self.tmp.cleanup()
    def test_integrity_scope_and_original(self):
        c=app.new_case(self.db,"Authorized test")
        d=app.add_doc(c,"sessions.csv","device_log",raw())
        self.assertEqual(app.device_payload(self.db,"local")["unique_events"],0)
        c["scope"]=True
        self.assertEqual(app.device_payload(self.db,"local")["unique_events"],1)
        self.assertEqual(app.device_payload(self.db,"demo")["unique_events"],0)
        d["text"]="malicious edited transcription"
        self.assertEqual(app.device_payload(self.db,"local")["unique_events"],1)
        (app.FILES/d["id"]).write_bytes(b"tampered")
        self.assertEqual(app.device_payload(self.db,"local")["unique_events"],0)
    def test_audit_excluded(self):
        c=app.new_case(self.db,"Authorized test");c["scope"]=True
        app.add_doc(c,"sessions.csv","device_log",raw())
        c["audit"][0]["detail"]="modified"
        self.assertEqual(app.device_payload(self.db,"local")["unique_events"],0)
    def test_demo_repeat_does_not_change_existing_network(self):
        app.seed_network(self.db)
        self.assertEqual(app.network_payload(self.db,"demo")["candidate_count"],4)
        self.assertEqual(app.seed_devices(self.db),6)
        self.assertEqual(app.seed_devices(self.db),0)
        self.assertEqual(app.device_payload(self.db,"demo")["levels"]["priority"],1)
        self.assertEqual(app.network_payload(self.db,"demo")["candidate_count"],4)
        self.assertEqual(app.device_payload(self.db,"local")["unique_events"],0)
    def test_disallow_transcription(self):
        c=app.new_case(self.db,"Authorized test")
        with self.assertRaises(ValueError):app.add_doc(c,"sessions.csv","device_log",raw(),"altered")
        with self.assertRaises(ValueError):app.add_doc(c,"sessions.txt","device_log",raw())
if __name__=="__main__":unittest.main()
