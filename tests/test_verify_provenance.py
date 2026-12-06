import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from subprocess import CompletedProcess
from tools import verify_provenance as provenance

COMMIT="a"*40
VERSION="1.0.0rc14"

class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)/"delivery"
        self.root.mkdir()
        self.archive="obelisco-analysis-"+VERSION+"-windows-amd64.zip"
        for name in (self.archive,*provenance.METADATA):
            (self.root/name).write_bytes(b"inert")
        manifest={"archive":self.archive,"sha256":self.hash(self.archive)}
        (self.root/"native-manifest.json").write_text(json.dumps(manifest),encoding="utf-8")
        self.sha=self.hash("native-manifest.json")
        self.local=patch.object(provenance,"verify",return_value={"integrity_verified":True}).start()
        self.addCleanup(patch.stopall)
        patch.object(provenance.shutil,"which",return_value=str(self.root.parent/"trusted-gh")).start()
        self.runner=patch.object(provenance.subprocess,"run",side_effect=self.verified).start()

    def hash(self,name):
        return hashlib.sha256((self.root/name).read_bytes()).hexdigest()

    def verified(self,args,**kwargs):
        name=Path(args[3]).name
        statement={"predicateType":provenance.PREDICATE,
                   "subject":[{"digest":{"sha256":self.hash(name)}}]}
        return CompletedProcess(args,0,json.dumps([{"verificationResult":{"statement":statement}}]).encode())

    def run_check(self):
        return provenance.verify_delivery(self.root,VERSION,COMMIT,self.sha)

    def test_all_five_and_exact_policy(self):
        result=self.run_check()
        self.assertEqual(len(result["verified_files"]),5)
        self.assertTrue(result["repository_workflow_provenance_verified"])
        self.assertFalse(result["operational_authorization"])
        self.assertFalse(result["native_code_signature_verified"])
        self.assertEqual(self.runner.call_count,5)
        for call in self.runner.call_args_list:
            args=call.args[0]
            self.assertIn(COMMIT,args)
            self.assertIn("refs/heads/main",args)
            self.assertIn(provenance.WORKFLOW,args)
            self.assertIn("--deny-self-hosted-runners",args)

    def test_local_failure_prevents_network(self):
        self.local.side_effect=ValueError("bad integrity")
        with self.assertRaises(ValueError):
            self.run_check()
        self.runner.assert_not_called()

    def test_missing_attestation(self):
        self.runner.side_effect=None
        self.runner.return_value=CompletedProcess([],1,b"")
        with self.assertRaises(ValueError):
            self.run_check()

    def test_wrong_subject(self):
        self.runner.side_effect=None
        self.runner.return_value=CompletedProcess([],0,b"[]")
        with self.assertRaises(ValueError):
            self.run_check()

    def test_change_during_verification(self):
        def changed(args,**kwargs):
            output=self.verified(args,**kwargs)
            if Path(args[3]).name==provenance.METADATA[-1]:
                (self.root/self.archive).write_bytes(b"changed")
            return output
        self.runner.side_effect=changed
        with self.assertRaises(ValueError):
            self.run_check()

    def test_cli_inside_delivery_refused(self):
        with patch.object(provenance.shutil,"which",return_value=str(self.root/"gh")):
            with self.assertRaises(ValueError):
                self.run_check()
        self.runner.assert_not_called()

    def test_bad_commit_rejected_before_cli(self):
        with self.assertRaises(ValueError):
            provenance.verify_delivery(self.root,VERSION,"main",self.sha)
        self.runner.assert_not_called()


    def test_wrong_predicate_and_digest_rejected(self):
        for predicate,digest in (("https://example.invalid/predicate","a"*64),
                                 (provenance.PREDICATE,"b"*64)):
            result=[{"verificationResult":{"statement":{"predicateType":predicate,
                "subject":[{"digest":{"sha256":digest}}]}}}]
            with self.assertRaises(ValueError):
                provenance.matched_subject(json.dumps(result).encode(),"a"*64)
