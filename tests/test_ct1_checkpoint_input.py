"""Tiny synthetic snapshots mirror the authenticated remote Input layout; no model data."""
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

from safeshift.data.saved_reports import json_bytes, sha256
from safeshift.fulltrain import ct1_development_live as live, qwen, ct1_direct
from safeshift.evaluation.ct1_successor_contract import ROOT, REVISION
from tests import test_ct1_direct as direct_tests


class CheckpointInput(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'data/processed/tmp')
        self.addCleanup(self.tmp.cleanup);self.base=Path(self.tmp.name)
        self.inputs=self.base/'input';self.inputs.mkdir()
        self.names=[r['path'] for r in qwen.reference(ROOT)['snapshot_files']]

    def snapshot(self,relative='datasets/nguynanhtn/ct1-qwen-checkpoint',revision=REVISION):
        root=self.inputs/relative/revision;root.mkdir(parents=True)
        shards=[n for n in self.names if n.endswith('.safetensors')]
        mapping={f'synthetic_{i}':name for i,name in enumerate(shards)}
        rows=[]
        for name in self.names:
            if name in shards:
                key=next(k for k,v in mapping.items() if v==name)
                raw=direct_tests.encoded({key:dict(dtype='BF16',shape=[2],data_offsets=[0,4])},b'\x00\x00\x80\x3f')
            elif name=='model.safetensors.index.json':raw=json_bytes({'weight_map':mapping})
            else:raw=b'{}'
            (root/name).write_bytes(raw)
            rows.append(dict(path=name,size_bytes=len(raw),hash_algorithm='sha256',expected_hash=sha256(raw)))
        self.pin=dict(model=dict(id='SYNTHETIC_NO_MODEL',revision=REVISION),snapshot_files=rows)
        return root

    def receipt(self,snapshot):
        value=dict(model=self.pin['model'],files={r['path']:r['expected_hash'] for r in self.pin['snapshot_files']},weight_bytes_verified=True,deserialized_weights=False)
        path=snapshot.parent/'checkpoint-receipt.json';path.write_bytes(json_bytes(value));return path,value

    def test_actual_nested_revision_only_without_local_receipt(self):
        root=self.snapshot()
        self.assertEqual(len(list(root.iterdir())),16)
        self.assertFalse((root.parent/'checkpoint-receipt.json').exists())
        with patch.object(qwen,'reference',return_value=self.pin):
            self.assertEqual(live.checkpoint_input(self.inputs,ROOT),root)

    def test_flat_input_hashes_metadata_without_reading_weights(self):
        root=self.snapshot('ct1-qwen-checkpoint');read=[]
        from safeshift.pilot.artifacts import sha
        def metadata_sha(path):
            self.assertFalse(path.name.endswith('.safetensors'));read.append(path.name);return sha(path)
        with patch.object(qwen,'reference',return_value=self.pin),patch.object(qwen,'sha',side_effect=metadata_sha):
            self.assertEqual(live.checkpoint_input(self.inputs,ROOT),root)
        self.assertEqual(set(read),set(self.names)-{n for n in self.names if n.endswith('.safetensors')})

    def test_duplicate_snapshot_is_not_silently_selected(self):
        self.snapshot();self.snapshot('ct1-qwen-checkpoint')
        with patch.object(qwen,'reference',return_value=self.pin),self.assertRaisesRegex(ValueError,'DUPLICATE'):
            live.checkpoint_input(self.inputs,ROOT)

    def test_wrong_revision_missing_metadata_and_bad_hash_are_rejected(self):
        root=self.snapshot();other=root.with_name('b'*40);root.rename(other)
        with patch.object(qwen,'reference',return_value=self.pin):
            with self.assertRaises(ValueError):live.checkpoint_input(self.inputs,ROOT)
            other.rename(root)
            config=root/'config.json';config.unlink()
            with self.assertRaisesRegex(ValueError,'INVENTORY'):live.checkpoint_input(self.inputs,ROOT)
            config.write_bytes(b'[]')
            with self.assertRaisesRegex(ValueError,'SHA256'):live.checkpoint_input(self.inputs,ROOT)

    def test_historical_receipt_is_optional_but_if_present_must_match(self):
        root=self.snapshot();marker,value=self.receipt(root)
        with patch.object(qwen,'reference',return_value=self.pin):
            self.assertEqual(live.checkpoint_input(self.inputs,ROOT),root)
            marker.write_bytes(json_bytes({**value,'weight_bytes_verified':False}))
            with self.assertRaisesRegex(ValueError,'RECEIPT'):live.checkpoint_input(self.inputs,ROOT)
            marker.write_bytes(json_bytes(value))
            (self.inputs/'checkpoint-receipt.json').write_bytes(json_bytes(value))
            with self.assertRaisesRegex(ValueError,'DUPLICATE'):live.checkpoint_input(self.inputs,ROOT)

    def test_hardlinked_metadata_is_rejected(self):
        root=self.snapshot();config=root/'config.json';alias=self.base/'alias.json'
        os.link(config,alias)
        with patch.object(qwen,'reference',return_value=self.pin),self.assertRaises(ValueError):
            live.checkpoint_input(self.inputs,ROOT)

    def test_directory_alias_is_rejected(self):
        root=self.snapshot();alias=self.inputs/'alias'
        try:alias.symlink_to(root.parent,target_is_directory=True)
        except OSError:
            if os.name!='nt':raise
            # Windows junction creation needs no symlink privilege. Both endpoints
            # are test-owned under D; TemporaryDirectory never traverses junctions.
            result=subprocess.run(['cmd','/c','mklink','/J',str(alias),str(root.parent)],capture_output=True)
            self.assertEqual(result.returncode,0)
        with patch.object(qwen,'reference',return_value=self.pin),self.assertRaisesRegex(ValueError,'ALIAS'):
            live.checkpoint_input(self.inputs,ROOT)

    def test_discovery_is_bounded_before_reading_any_snapshot(self):
        for i in range(513):(self.inputs/f'synthetic-{i:03}').mkdir()
        with patch.object(qwen,'reference',return_value={'model':{'revision':REVISION}}),self.assertRaisesRegex(ValueError,'BOUND'):
            live.checkpoint_input(self.inputs,ROOT)

    def test_corrupt_weights_still_fail_at_verified_checkpoint_before_materialization(self):
        root=self.snapshot();shard=next(root.glob('*.safetensors'))
        def preadv(fd,vectors,offset):return direct_tests.DirectCheckpointTests.preadv(None,fd,vectors,offset)
        with patch.object(qwen,'reference',return_value=self.pin),patch.object(os,'O_DIRECT',0,create=True),patch.object(os,'preadv',preadv,create=True):
            self.assertEqual(live.checkpoint_input(self.inputs,ROOT),root)
            with ct1_direct.VerifiedCheckpoint(root,ROOT,deadline=time.monotonic()+30) as verified:
                self.assertTrue(verified.receipt['weight_bytes_verified'])
            raw=shard.read_bytes();shard.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
            # Discovery does not invent weight verification: size-correct corruption
            # is rejected by the unchanged native seam before materialization.
            self.assertEqual(live.checkpoint_input(self.inputs,ROOT),root)
            with self.assertRaisesRegex(ValueError,'SHA256'):
                with ct1_direct.VerifiedCheckpoint(root,ROOT,deadline=time.monotonic()+30):
                    self.fail('admitted corrupt synthetic weights')

    def test_nested_other_input_markers_and_source_config_collision(self):
        from safeshift.evaluation.ct1_development_release import unique_marker,IMAGE_MARKER
        from safeshift import ct1_prebuilt
        prefix=self.inputs/'datasets/nguynanhtn'
        markers={IMAGE_MARKER:'ct1-development80-assets-20261203','fresh_qwen_software.json':'ct1-qwen-software','ct1_cpu_runtime.json':'ct1-qwen-cpu-runtime','ct1-development-source.v1.json':'ct1-qualification-source-20261203'}
        for name,slug in markers.items():
            folder=prefix/slug;folder.mkdir(parents=True,exist_ok=True);(folder/name).write_bytes(b'{}')
        (prefix/'ct1-qwen-cpu-runtime'/ct1_prebuilt.TRANSPORT).write_bytes(b'SYNTHETIC_NOT_A_RUNTIME')
        config=prefix/'ct1-qualification-source-20261203/configs';config.mkdir();(config/'ct1_cpu_runtime.json').write_bytes(b'{}')
        for name,slug in markers.items():
            kw={'sibling':ct1_prebuilt.TRANSPORT} if name=='ct1_cpu_runtime.json' else {}
            self.assertEqual(unique_marker(self.inputs,name,**kw),prefix/slug/name)


if __name__=='__main__':unittest.main()
