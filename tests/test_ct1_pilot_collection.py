"""Offline synthetic provider fixtures; never call Kaggle or read credentials."""
from contextlib import nullcontext
from importlib.util import find_spec
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from safeshift import ct1_pilot as pilot
from safeshift.pilot.artifacts import export, write
from scripts import collect_ct1_pilot as collector


@unittest.skipUnless(find_spec("kagglesdk"), "Pinned Kaggle SDK request types, offline fixtures")
class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.attempt = "ct1-pilot48-aabbccddeeff"
        self.job = "nguynanhtn/" + self.attempt
        self.doc = {"cells": [{"id": "owner-settings", "cell_type": "code", "source": ["OWNER=" + repr({
            "route": pilot.ROUTE, "execution_actor": "OWNER_UI_ONLY", "attempt_id": self.attempt}) + "\n"]}]}
        self.raw = pilot.encode(self.doc)
        self.notebook = self.root / "notebook.ipynb"
        self.notebook.write_bytes(self.raw)
        evidence = self.root / "evidence"
        write(evidence / "identity.json", {"route": pilot.ROUTE, "SYNTHETIC_ONLY": True})
        self.zip = self.root / (self.attempt + ".zip")
        export(evidence, self.zip)
        self.payload = {"archive": self.zip.read_bytes(), "seal": Path(str(self.zip) + ".sha256.json").read_bytes()}
        self.meta = SimpleNamespace(ref=self.job, current_version_number=1, is_private=True, enable_gpu=True,
            enable_tpu=False, enable_internet=False, machine_shape="NvidiaTeslaT4")
        self.status_calls = []
        self.files = [SimpleNamespace(file_name=self.zip.name, url="https://storage.googleapis.com/archive"),
                      SimpleNamespace(file_name=self.zip.name + ".sha256.json", url="https://storage.googleapis.com/seal")]
        k = SimpleNamespace(metadata=self.meta, blob=SimpleNamespace(source=self.raw.decode()))
        remote = SimpleNamespace(kernels=SimpleNamespace(kernels_api_client=SimpleNamespace(
            get_kernel=lambda _: k, list_kernel_session_output=lambda _: SimpleNamespace(files=self.files, log="synthetic", next_page_token=None))))
        def status(*args): self.status_calls.append(args);return SimpleNamespace(status="COMPLETE")
        self.client = SimpleNamespace(CONFIG_NAME_USER="username", get_config_value=lambda _: "nguynanhtn",
            kernels_status=status, build_kaggle_client=lambda: nullcontext(remote), _set_paging=lambda *a: None)

    def run_collection(self, output, *, verify_only=False):
        import requests
        owner = self
        class Response:
            status_code = 200
            def __init__(self, raw): self.raw = raw
            def __enter__(self): return self
            def __exit__(self, *args): return None
            def iter_content(self, *_): yield self.raw
        def send(session, request, **kw):
            self.assertEqual(request.method,"GET")
            self.assertNotIn("Authorization",request.headers);self.assertNotIn("Cookie",request.headers)
            self.assertFalse(kw['allow_redirects'])
            return Response(owner.payload[request.url.rsplit('/',1)[-1]])
        with patch('safeshift.internvl3763_operator.api', return_value=self.client),patch.object(requests.Session,'send',send):
            return collector.collect(self.job,1,self.notebook,output,verify_only=verify_only)

    def test_saved_source_verification_never_starts_or_collects_a_session(self):
        result=self.run_collection(self.root/'verified',verify_only=True)
        self.assertEqual(result['status'],'SAVED_CODE_AND_SETTINGS_MATCH_ONLY')
        self.assertFalse(self.status_calls);self.assertEqual(result['provider_mutations'],0)
        self.assertEqual(result['execution_authority'],'NOT_GRANTED_BY_VERIFIER')

    def test_terminal_archive_custody_is_not_scientific_pass(self):
        result=self.run_collection(self.root/'collected')
        self.assertTrue(result['reconciled']);self.assertEqual(result['status'],'COMPLETE')
        self.assertEqual(len(result['archives']),1);self.assertFalse(result['scientific_success'])
        self.assertEqual(result['archives'][0]['sha256'],pilot.digest(self.payload['archive']))

    def test_public_online_or_wrong_accelerator_block_before_collection(self):
        for field,value in [('is_private',False),('enable_internet',True),('enable_gpu',False),('machine_shape','A100')]:
            old=getattr(self.meta,field);setattr(self.meta,field,value)
            try:
                with self.assertRaisesRegex(ValueError,'PROVIDER_SETTINGS'):self.run_collection(self.root/field)
                self.assertFalse((self.root/field).exists())
            finally:setattr(self.meta,field,old)

    def test_newer_version_or_code_drift_blocks(self):
        self.meta.current_version_number=2
        with self.assertRaisesRegex(ValueError,'NEWER_VERSION'):self.run_collection(self.root/'version')
        self.meta.current_version_number=1
        self.notebook.write_bytes(pilot.encode({'cells':[{'id':'owner-settings','cell_type':'code','source':[self.doc['cells'][0]['source'][0]+'extra=1\n']}]}))
        with self.assertRaisesRegex(ValueError,'PROVIDER_CODE'):self.run_collection(self.root/'drift')

    def test_running_has_no_collected_receipt(self):
        self.client.kernels_status=lambda _:SimpleNamespace(status='RUNNING')
        with self.assertRaisesRegex(ValueError,'NOT_TERMINAL'):self.run_collection(self.root/'running')
        self.assertFalse((self.root/'running').exists())

    def test_missing_zip_retains_inventory_without_faking_resumability(self):
        self.files.clear()
        result=self.run_collection(self.root/'loose')
        self.assertEqual(result['archives'],[])
        self.assertFalse(result['scientific_success'])
        self.assertTrue((self.root/'loose/output-inventory.json').is_file())


if __name__ == '__main__':
    unittest.main()
