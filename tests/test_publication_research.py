import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import publication_project as project
import publication_research as research


class ResearchTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/"book"
        project.create(self.root,"Private manuscript")

    def test_note_and_proposal_are_not_approval(self):
        before=project.read(self.root)
        n=research.add_source(self.root,"Source title","doi:example","Unverified notes")
        self.assertFalse(n["humanReviewed"])
        self.assertFalse(n["publicationAuthorized"])
        self.assertEqual(n["status"],"UNVERIFIED_SOURCE_NOTE")
        def transport(model,prompt,context):
            self.assertEqual((model,prompt,context),("local-model","Clarify","selected paragraph"))
            return "Proposed clarification"
        p=research.propose(self.root,"local-model","Clarify","selected paragraph",transport)
        self.assertEqual(p["contextSha256"],hashlib.sha256(b"selected paragraph").hexdigest())
        self.assertEqual(p["status"],"PROPOSED")
        self.assertFalse(p["humanReviewed"])
        self.assertFalse(p["publicationAuthorized"])
        self.assertEqual(project.read(self.root),before)
        records=research.list_records(self.root)
        self.assertEqual(records["sources"],[n])
        self.assertEqual(records["proposals"],[p])

    def test_failed_inference_leaves_no_proposal(self):
        def fail(*args):
            raise ValueError("model unavailable")
        with self.assertRaises(ValueError):
            research.propose(self.root,"model","Prompt","",fail)
        self.assertEqual(research.list_records(self.root)["proposals"],[])
        with self.assertRaises(ValueError):
            research.propose(self.root,"model","Prompt","x"*24001,fail)
        self.assertEqual(research.list_records(self.root)["proposals"],[])

    def test_transport_is_fixed_loopback_without_credentials(self):
        with patch.object(research.http.client,"HTTPConnection") as connection:
            conn=connection.return_value
            response=conn.getresponse.return_value
            response.status=200
            response.read.return_value=json.dumps({"choices":[{"message":{"content":"Proposal"}}]}).encode()
            self.assertEqual(research.local_chat("model","Instruction","Context"),"Proposal")
            connection.assert_called_once_with("127.0.0.1",8080,timeout=60)
            method,path,body,headers=conn.request.call_args.args
            self.assertEqual((method,path),("POST","/v1/chat/completions"))
            self.assertEqual(headers,{"Content-Type":"application/json"})
            self.assertIn("Context",json.loads(body)["messages"][1]["content"])
            conn.close.assert_called_once()

    def test_no_redirect_or_malformed_model_output(self):
        with patch.object(research.http.client,"HTTPConnection") as connection:
            conn=connection.return_value
            response=conn.getresponse.return_value
            for status,payload in ((302,b"redirect"),(200,b'{"choices":[]}'),(200,b"[]")):
                response.status=status
                response.read.return_value=payload
                with self.assertRaises(ValueError):
                    research.local_chat("model","Instruction","Context")
            self.assertEqual(conn.request.call_count,3)
