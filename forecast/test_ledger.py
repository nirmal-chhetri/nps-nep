"""Deterministic local tests, using only temporary archives and a patched clock."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
import json
import os

if __package__:
    from . import ledger
else:
    import ledger


def fixture(day="2026-11-03", value=0.6):
    tape = {"end": day, "cal": ["2026-10-30", day], "rev": "c"*40,
            "hashes": ["b"*64], "built": day + "T16:00:00+05:45"}
    digest = sha256(json.dumps(tape, separators=(",", ":")).encode()).hexdigest()
    detail = {"input_sha256": digest, "source_revision": tape["rev"],
              "protocol_sha256": "e"*64,
              "latest_fit": {"origin":day, "trained_through":day, "issued":1, "scored":0}}
    test = {"asof":day, "report":detail,
            "experimental":{"2026-10-30":{"OLD":[1,0,0]},day:{"A":[value,0,1-value]}}}
    extra = {"asof":day, "input_sha256":digest,
             "predictions":{"2026-10-30":{"OLD":{"1":[0,-1]}},day:{"A":{"3":[.2,-.02]}}}}
    return tape, test, extra


class TestLedger(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)/"issued"
        self.today = "2026-11-03"
        self.clock = patch.object(ledger, "_now")
        self.mock = self.clock.start()
        self.addCleanup(self.clock.stop)
        self.settime(self.today+"T16:08:00")

    def settime(self, t):
        self.mock.return_value = datetime.fromisoformat(t).replace(tzinfo=ledger.NPT)

    def insert(self, package=None, **kwargs):
        return ledger.issue(*(package or fixture()), directory=self.root, **kwargs)

    def read(self):
        return ledger.records(self.root)

    def test_empty_and_duplicate(self):
        self.assertEqual(ledger.summary(self.root)["origins"],0)
        self.assertFalse(self.root.exists())
        record = self.insert()
        self.assertTrue(record["eligible"])
        self.assertEqual(record["version"], 1)
        self.assertEqual(record["issued_at"],self.today+"T16:08:00+05:45")
        self.assertEqual(record["deadline"],"2026-11-04T10:30:00+05:45")
        self.assertEqual(record["cutoff"],self.today)
        self.assertEqual(record["experimental"], {"A":[.6,0,.4]})
        self.assertEqual(record["series"], {"A":{"3":[.2,-.02]}})
        self.assertNotIn("OLD",json.dumps(record))
        self.settime("2026-11-10T16:00:00")
        self.assertEqual(self.insert(), record)
        self.assertEqual(self.read(), [record])
        if os.name == "posix":
            self.assertEqual(next(self.root.glob("*.json")).stat().st_mode & 0o222,0)

    def test_revision_and_first(self):
        first = self.insert()
        myfile = next(self.root.glob("*.json"))
        initial = myfile.read_bytes()
        second = self.insert(fixture(value=.55))
        self.assertEqual(second["first_sha256"],first["record_sha256"])
        self.assertEqual(second["previous_sha256"],first["record_sha256"])
        self.assertEqual(second["version"],2)
        self.assertEqual(second["status"],"revision")
        self.assertFalse(second["eligible"])
        self.assertEqual(first["model_version"],second["model_version"])
        self.assertEqual(myfile.read_bytes(),initial)
        self.assertEqual(self.insert(),first)
        self.assertEqual(len(self.read()),2)
        self.assertEqual(ledger.summary(self.root)["revisions"],1)

    def test_new_model(self):
        with patch.object(ledger, "_script_sha", side_effect=["a"*64, "b"*64, "a"*64,"c"*64]):
            a = self.insert()
            b = self.insert()
        self.assertEqual(a["train_sha256"],"a"*64)
        self.assertEqual(b["net_sha256"],"c"*64)
        self.assertNotEqual(a["model_version"],b["model_version"])
        self.assertFalse(b["eligible"])
        self.assertEqual(self.read(),[a,b])

    def test_client_cannot_set_clock_or_extend_deadline(self):
        with self.assertRaises(TypeError):
            self.insert(now=self.mock.return_value)
        for stamp in ("2026-11-04T11:00:00+05:45","2026-11-04T10:00:00"):
            with self.assertRaises(ValueError):
                self.insert(deadline=stamp)
        self.assertEqual(self.read(),[])
        self.assertEqual(self.insert(deadline="2026-11-03T10:20:00+00:00")["status"],"late")

    def test_late_or_backfilled(self):
        self.settime("2026-11-04T10:30:00")
        late=self.insert()
        self.assertEqual(late["status"],"late")
        self.assertFalse(late["eligible"])
        self.settime("2026-11-04T16:01:00")
        ok=self.insert(fixture(day="2026-11-04"))
        self.assertEqual(ok["status"],"on_time")
        self.assertIsNone(ok["first_sha256"])
        self.assertEqual(ok["previous_sha256"],late["record_sha256"])
        with self.assertRaisesRegex(ValueError,"backfill"):
            self.insert()
        self.assertEqual(ledger.summary(self.root)["origins"],2)

    def test_deadline_crossed_while_syncing(self):
        def dt(t):
            return datetime.fromisoformat("2026-11-04T"+t+"+05:45")
        self.mock.side_effect=[dt("10:29:59"),dt("10:30:00"),dt("10:30:01")]
        self.assertEqual(self.insert()["status"],"late")
        self.assertEqual(len(list(self.root.iterdir())),1)

    def test_provenance_required(self):
        a,b,c = fixture()
        del b["report"]["protocol_sha256"]
        unverified=self.insert((a,b,c))
        self.assertEqual(unverified["status"],"unverified")
        self.assertFalse(unverified["eligible"])
        self.assertFalse(self.insert()["eligible"])

    def test_reject_bad_inputs(self):
        for key,patch_value in [("input_sha256","x"),("source_revision","different"),
                                ("order",["up","flat","down"])]:
            a,b,c=fixture()
            b["report"][key]=patch_value
            with self.assertRaises(ValueError):
                self.insert((a,b,c))
        for p in ([.5,.2,.2],[.1,.2],[-1,0,2],[True,0,0],[.5,float("nan"),.5]):
            a,b,c=fixture()
            b["experimental"][self.today]["A"]=p
            with self.assertRaises(ValueError):
                self.insert((a,b,c))
        for key, val in [("asof","2026-11-02"),("input_sha256","wrong"),
                         ("predictions",{self.today:{"A":{"4":[float("inf")]}}})]:
            a,b,c=fixture()
            c[key]=val
            with self.assertRaises(ValueError):
                self.insert((a,b,c))
        a,b,c=fixture()
        b["report"]["latest_fit"]["trained_through"]="2026-11-04"
        with self.assertRaises(ValueError):
            self.insert((a,b,c))
        with self.assertRaises(ValueError):
            self.insert(fixture(day="2026-11-05"))
        self.assertFalse(self.root.exists() and list(self.root.iterdir()))

    def test_race_and_no_partial_publication(self):
        package = fixture()
        with patch.object(ledger.os,"link",side_effect=OSError("no link support")):
            with self.assertRaises(OSError):
                self.insert()
        self.assertEqual(list(self.root.iterdir()),[])
        with ThreadPoolExecutor(6) as pool:
            output=list(pool.map(self.insert,[package]*12))
        self.assertEqual(len({r["record_sha256"] for r in output}),1)
        self.assertEqual(len(self.read()),1)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(self.insert,[fixture(value=k/10) for k in (1,2,3,4)]))
        self.assertEqual(len(self.read()),5)
        self.assertEqual(sum(r["eligible"] for r in self.read()),1)

    def test_integrity(self):
        a,b,_=fixture()
        first=self.insert((json.dumps(a,separators=(",",":")).encode(), b))
        self.assertEqual(first["series"],{})
        self.insert(fixture(value=.45))
        fn=sorted(self.root.glob("*.json"))[0]
        fn.chmod(0o600)
        fn.write_bytes(fn.read_bytes().replace(b'"on_time"',b'"notgood"'))
        with self.assertRaisesRegex(ValueError,"checksum"):
            self.read()
        fn.unlink()
        with self.assertRaisesRegex(ValueError,"sequence"):
            self.read()


if __name__ == "__main__":
    main()
