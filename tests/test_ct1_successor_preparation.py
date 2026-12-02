"""Isolated stdlib pre-import and notebook checks; no native/model operations."""

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from safeshift.data.saved_reports import json_bytes,sha256
from safeshift.evaluation.ct1_successor_contract import ROOT,IMPLEMENTATION_SHA
from safeshift.evaluation.ct1_successor_preparation import PROFILE,STATUS
from scripts.build_ct1_successor_notebook import PREFLIGHT_CHILD,SUCCESSOR_CPU_IMPORT_FILES,render,source_files


def working_profile():
    # Test-only current source inventory; release builder instead binds a commit.
    files=set(SUCCESSOR_CPU_IMPORT_FILES)
    files.update(p.relative_to(ROOT).as_posix() for p in (ROOT/'configs/ct1_e2').iterdir() if p.suffix in ('.json','.txt'))
    files.update(('configs/pilot/classification_c1.txt','docs/research/THESIS_CT1_E2_SUCCESSOR_SPEC.v2.md'))
    profile=dict(schema=PROFILE,status=STATUS,release='NOT_GRANTED',source_commit='a'*40,arms=['A','D','F'],planned_images=80,planned_slots=240,
                 implementation_sha256=IMPLEMENTATION_SHA,source_sha256={p:sha256((ROOT/p).read_bytes()) for p in sorted(files)})
    return profile,sha256(json_bytes(profile)),tuple(sorted(files))


def child(profile,seal,inventory,executable=SUCCESSOR_CPU_IMPORT_FILES):
    return subprocess.run([sys.executable,'-I','-B','-c',PREFLIGHT_CHILD],input=json.dumps([str(ROOT),profile,seal,inventory,executable]),
                          text=True,capture_output=True,env=os.environ.copy(),timeout=60)


class Preparation(unittest.TestCase):
    def test_fresh_child_preflight_no_model_operations(self):
        profile,seal,inventory=working_profile();result=child(profile,seal,inventory)
        self.assertEqual(result.returncode,0,result.stderr)
        receipt=json.loads(result.stdout)
        self.assertEqual(receipt['status'],'PREPARED_NOT_RUN');self.assertEqual(receipt['release'],'NOT_GRANTED')
        self.assertEqual(receipt['model_calls'],0);self.assertFalse(receipt['weights_loaded'])

    def test_preimport_tamper_and_missing_closure(self):
        profile,seal,inventory=working_profile()
        altered=copy.deepcopy(profile);altered['source_sha256']['safeshift/evaluation/ct1_successor_preparation.py']='0'*64
        result=child(altered,sha256(json_bytes(altered)),inventory)
        self.assertNotEqual(result.returncode,0);self.assertIn('source mismatch',result.stderr)
        executable=tuple(p for p in SUCCESSOR_CPU_IMPORT_FILES if p!='safeshift/evaluation/ct1_successor_contract.py')
        result=child(profile,seal,inventory,executable)
        self.assertNotEqual(result.returncode,0);self.assertIn('unsealed project import',result.stderr)
        result=child(profile,'0'*64,inventory)
        self.assertNotEqual(result.returncode,0);self.assertIn('profile hash mismatch',result.stderr)

    def test_notebook_deterministic_empty_outputs_and_closed_source(self):
        profile,seal,inventory=working_profile();blob=render(profile,seal,inventory)
        self.assertEqual(blob,render(profile,seal,inventory))
        nb=json.loads(blob)
        for c in nb['cells']:
            if c['cell_type']=='code':
                self.assertEqual(c['outputs'],[]);self.assertIsNone(c['execution_count']);compile(''.join(c['source']),'<notebook>','exec')
        self.assertNotIn(b'data/processed/',blob)
        with self.assertRaises(ValueError):source_files(ROOT,'479f891fe5a5b844fe9cc5246e322523ee98370f')


if __name__=='__main__':unittest.main()
