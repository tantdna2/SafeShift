"""R3 CPU-only token/byte custody counterexamples; no model or image inputs."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZIP_DEFLATED

from safeshift.data.saved_reports import json_bytes, sha256
from safeshift.evaluation.ct1_successor_preparation import source_path
from safeshift.fulltrain import ct1_successor_run as run
from scripts import build_ct1_successor_notebook as builder
from tests.test_ct1_successor import ROOT, SOURCE, packet, panel_fixture


class TokenBoundary(unittest.TestCase):
    def journal(self):
        temp=tempfile.TemporaryDirectory(dir=ROOT/'data/processed');self.addCleanup(temp.cleanup)
        root=Path(temp.name)/'journal';plan,ledger=panel_fixture()
        run.initialize(root,plan,plan_sha256=sha256(plan),source_commit=SOURCE)
        return root,plan,ledger['jobs']

    def callback(self,length,generated,padded=False):
        def call(slot,begin,tokens):
            begin({'synthetic':'six-digit token boundary'})
            tokens(dict(input_ids=[151655]*length,returned_ids=[[151655]*(length+generated)],seconds=0.001))
            text=packet('OIL_ACCUMULATION_positive').decode() if slot.arm=='F' else '{"safety_level":"Level04"}'
            if padded:text=' '*5000+text
            return dict(raw_text=text,cost=dict(text_tokens=None,visual_tokens=None,output_tokens=generated,
                generate_ms=1,eos=generated<768,at_cap=generated==768))
        return call

    def roundtrip(self,root,plan):
        self.assertEqual(run.producer_stability(root)['status'],'SYNCHRONOUS_CALLBACKS_CLOSED')
        self.assertTrue(list(root.glob('producers/*/end.json')))
        before=run.reconstruct(root)
        files={p.relative_to(root).as_posix():sha256(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
        archive=root.parent/'evidence.zip';digest=run.export(root,archive)
        with ZipFile(archive) as z:expanded=sum(i.file_size for i in z.infolist())
        dest=root.parent/'restored'
        after=run.restore(archive,archive_sha256=digest,destination=dest,plan_sha256=sha256(plan),source_commit=SOURCE)
        self.assertEqual(before.seal(),after.seal())
        for name,h in files.items():self.assertEqual(sha256((dest/name).read_bytes()),h,name)
        run.producer_stability(dest)
        return dest,before,expanded

    def test_max_tokens_full_240_panel_expanded_above_32mib_roundtrip(self):
        root,plan,jobs=self.journal()
        panel=run.rehearse(root,self.callback(4800,768,padded=True),attempt_id=jobs[0]['attempt_id'],
            jobs=jobs,deadline=time.monotonic()+900)
        tokens=json.loads((root/'calls/001/tokens.json').read_bytes())
        self.assertEqual(len(tokens['input_ids']),4800);self.assertEqual(len(tokens['returned_ids'][0]),5568)
        self.assertGreater((root/'calls/001/tokens.json').stat().st_size,65536)
        dest,restored,expanded=self.roundtrip(root,plan)
        self.assertEqual(panel.seal(),restored.seal());self.assertGreater(expanded,32*2**20)
        self.assertLess(expanded,run.EXPANDED_ARCHIVE_BYTES)
        self.assertTrue(all(getattr(c,a).status=='SUCCESS' for c in panel.projection.cases for a in ('a','d','f')))
        print(json.dumps(dict(synthetic=True,slots=240,input_tokens=4800,output_tokens=768,
            tokens_bytes=(dest/'calls/001/tokens.json').stat().st_size,expanded_bytes=expanded,panel_sha256=panel.seal())))

    def test_former_2464_boundary_and_large_pending_records(self):
        root,plan,jobs=self.journal()
        def stop(sample):raise RuntimeError('SYNTHETIC_STOP_AFTER_VALID_SLOT')
        with self.assertRaisesRegex(RuntimeError,'SYNTHETIC_STOP'):
            run._drive(root,self.callback(2464,100),attempt_id=jobs[0]['attempt_id'],jobs=jobs,
                deadline=time.monotonic()+60,after_slot=stop)
        # seconds=0.001 adds two bytes versus the auditor's seconds=1.0 probe.
        raw=(root/'calls/001/tokens.json').read_bytes();self.assertEqual(len(raw),65544)
        # Unknown pending bytes retain custody, not a synthesized token/result.
        for kind in ('tokens','raw'):
            name=f'.{kind}.json.'+'a'*32+'.pending'
            (root/'calls/002'/name).write_bytes(raw)
            self.assertEqual(run.read_slot_record(root/'calls/002',name),raw)
        # Include the newly observed forensic prefix in a new synchronous run.
        run.rehearse(root,self.callback(1,1),attempt_id=jobs[0]['attempt_id'],jobs=jobs,deadline=time.monotonic()-1)
        dest,panel,_=self.roundtrip(root,plan)
        self.assertEqual(panel.projection.cases[0].d.status,'TECHNICAL_ERROR')
        self.assertEqual((dest/'calls/002'/('.tokens.json.'+'a'*32+'.pending')).read_bytes(),raw)

    def test_record_bounds_singlelink_and_junction_guards(self):
        root,_,_=self.journal();sample=root/'calls/001'
        for name in ('tokens.json','raw.json','.tokens.json.'+'a'*32+'.pending','.raw.json.'+'a'*32+'.pending'):
            path=sample/name;path.write_bytes(b'x'*(run.SLOT_DATA_RECORD_BYTES+1))
            with self.subTest(name=name),self.assertRaises(ValueError):run.read_slot_record(sample,name)
            path.unlink()
        for name in ('intent.json','result.json','memory.json','failure.json','.intent.json.'+'a'*32+'.pending'):
            path=sample/name;path.write_bytes(b'x'*65537)
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,'CONTROLLER_RECORD_TYPE_OR_SIZE'):
                run.read_slot_record(sample,name)
            path.unlink()
        regular=sample/'tokens.json';regular.write_bytes(b'synthetic')
        linked=sample/'raw.json';os.link(regular,linked)
        with self.assertRaises(ValueError):run.read_slot_record(sample,'tokens.json')
        linked.unlink()
        if os.name=='nt':
            junction=root.parent/'alias'
            result=subprocess.run(['cmd','/c','mklink','/J',str(junction),str(sample)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            try:
                with self.assertRaises(ValueError):run.read_slot_record(junction,'tokens.json')
            finally:os.rmdir(junction)

    def test_archive_bounds_precede_verifier_and_leave_zero_destination(self):
        root,plan,_=self.journal();archive=root.parent/'bomb.zip'
        with ZipFile(archive,'x',compression=ZIP_DEFLATED) as z:
            with z.open('oversize','w') as stream:
                for _ in range(run.EXPANDED_ARCHIVE_BYTES//2**20):stream.write(b'0'*2**20)
                stream.write(b'0')
        with patch.object(run,'verify_archive',side_effect=AssertionError('verifier must not run')):
            with self.assertRaisesRegex(ValueError,'SUCCESSOR_ARCHIVE_BOUND'):
                run.restore(archive,archive_sha256=sha256(archive.read_bytes()),destination=root.parent/'dest',
                    plan_sha256=sha256(plan),source_commit=SOURCE)
        self.assertFalse((root.parent/'dest').exists())
        archive=root.parent/'compressed-too-large.zip'
        with archive.open('wb') as stream:stream.truncate(run.COMPRESSED_ARCHIVE_BYTES+1)
        with patch.object(run,'verify_archive',side_effect=AssertionError('verifier must not run')):
            with self.assertRaises(ValueError):run.restore(archive,archive_sha256='0'*64,destination=root.parent/'dest',
                plan_sha256=sha256(plan),source_commit=SOURCE)
        self.assertEqual(run.COMPRESSED_ARCHIVE_BYTES,32*2**20);self.assertFalse((root.parent/'dest').exists())

    def test_snapshot_supervised_repo_and_relative_import_defensive_boundaries(self):
        root,_,jobs=self.journal()
        run.rehearse(root,self.callback(1,1),attempt_id=jobs[0]['attempt_id'],jobs=jobs,deadline=time.monotonic()-1)
        end=next(root.glob('producers/*/end.json'));record=json.loads(end.read_bytes())
        for key in ('snapshot/../begin.json','snapshot/a.json','../begin.json','begin.json'):
            record['snapshot_chunks']={key:'a'*64};end.write_bytes(json_bytes(record))
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'SNAPSHOT_CHUNK_PATH'):run.producer_stability(root)
        with self.assertRaisesRegex(ValueError,'IDENTITY_BOUND'):
            run.supervised_stability(root,lambda _:b' '*65537)
        with self.assertRaisesRegex(ValueError,'PREPARATION_PATH'):
            source_path(ROOT/'..'/ROOT.name,'configs/fulltrain/qwen3.json')
        original=builder.git
        def fake_git(repo,*args):
            if args[0]=='show' and args[1].endswith(':safeshift/__init__.py'):return b'from .. import outside\n'
            return original(repo,*args)
        head=original(ROOT,'rev-parse','HEAD').decode().strip()
        with patch.object(builder,'git',side_effect=fake_git):
            with self.assertRaisesRegex(ValueError,'RELATIVE_IMPORT_ABOVE_PACKAGE'):builder.source_files(ROOT,head)


if __name__=='__main__':unittest.main()
