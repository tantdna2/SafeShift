"""Small synthetic metadata/mount tests, never real GT or production outputs."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.prepare_ct1_development80 import select,RULE
from scripts.build_ct1_development_release import render
from safeshift.evaluation.ct1_development_release import unique_marker,native_entrypoint,IMAGE_MARKER,input_preflight

class ReleasePreparation(unittest.TestCase):
    def test_selection_support_remaining_order_and_no_mutation(self):
        rows=[dict(sample_id=f'synthetic-{level}-{i}',level=level) for level in ('Level01','Level02','Level03','Level04') for i in range(30)]
        before=copy.deepcopy(rows);chosen=select(rows)
        self.assertEqual(chosen,select(list(reversed(rows))))
        self.assertEqual(rows,before);self.assertEqual(len(chosen),80)
        for level,n in RULE['minimum'].items():self.assertGreaterEqual(sum(r['level']==level for r in chosen),n)
        from scripts.prepare_ct1_development80 import rank
        ordered=sorted(rows,key=rank)
        for end in range(80,len(ordered)+1):
            prefix=ordered[:end]
            if all(sum(r['level']==level for r in prefix)>=n for level,n in RULE['minimum'].items()):break
        self.assertEqual(select(prefix),select(rows))
        with self.assertRaises(ValueError):select(rows+rows[:1])
        with self.assertRaises(ValueError):select([r for r in rows if r['level']!='Level01'])

    def test_nested_discovery_missing_duplicate_and_alias(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with self.assertRaises(ValueError):unique_marker(root,IMAGE_MARKER)
            target=root/'datasets'/'synthetic-owner'/'input';target.mkdir(parents=True)
            (target/IMAGE_MARKER).write_text('{}')
            self.assertEqual(unique_marker(root,IMAGE_MARKER),target/IMAGE_MARKER)
            (root/IMAGE_MARKER).write_text('{}')
            with self.assertRaises(ValueError):unique_marker(root,IMAGE_MARKER)

    def test_no_native_route_can_use_caller_grant_or_env(self):
        for mode in ('qualification','development','continuation'):
            with self.assertRaisesRegex(PermissionError,'NOT_GRANTED'):
                native_entrypoint(mode,{},approved=True,grant={'approved':True})

    def test_notebooks_compile_empty_outputs_and_share_profile(self):
        profile=dict(schema='ct1-development-release-v1',release='NOT_GRANTED',source_commit='a'*40,
            plan_sha256='b'*64,source_sha256={'safeshift/__init__.py':'c'*64},images=80,slots=240,job_cap=4,job_wall_seconds=5400)
        for mode in ('preflight','qualification','development','continuation'):
            blob=render(profile,mode);self.assertEqual(blob,render(profile,mode))
            for cell in json.loads(blob)['cells']:
                if cell['cell_type']=='code':
                    self.assertEqual(cell['outputs'],[]);self.assertIsNone(cell['execution_count'])
                    compile(''.join(cell['source']),'<synthetic-notebook>','exec')
            self.assertNotIn(b'true_level',blob);self.assertNotIn(b'data/processed',blob)

    def test_input_hash_and_gt_allowlist(self):
        from safeshift.data.saved_reports import json_bytes,sha256
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);plan=json_bytes({'synthetic':True});digest=sha256(plan)
            (root/'plan.json').write_bytes(plan)
            (root/IMAGE_MARKER).write_bytes(json_bytes(dict(schema=IMAGE_MARKER,plan_sha256=digest,images=80)))
            class Slot:
                case_id='p-synthetic';image_sha256=sha256(b'synthetic image bytes')
            (root/'images').mkdir();(root/'images/p-synthetic.png').write_bytes(b'synthetic image bytes')
            profile=dict(plan_sha256=digest,source_commit='a'*40)
            with patch('safeshift.evaluation.ct1_development_release.admit',return_value=[Slot()]*240):
                self.assertEqual(input_preflight(root,profile)['slots'],240)
                (root/'truth.json').write_text('{}')
                with self.assertRaisesRegex(ValueError,'NO_GT'):input_preflight(root,profile)

    def test_synthetic_image_preparation_and_source_sha_failure(self):
        from PIL import Image
        from io import BytesIO
        from safeshift.data.saved_reports import json_bytes,sha256
        from scripts.prepare_ct1_development80 import prepare
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);train=root/'train';pilot=root/'pilot'
            (pilot/'private-scoring').mkdir(parents=True);(pilot/'pilot-input').mkdir()
            (pilot/'private-scoring/custody.json').write_bytes(json_bytes({'samples':[]}))
            (pilot/'pilot-input/plan.json').write_bytes(json_bytes({'cases':[]}))
            excluded=root/'excluded.json';excluded.write_text('[]')
            rows=[]
            for i in range(80):
                image=Image.new('RGB',(2,2),(i,0,0));stream=BytesIO();image.save(stream,'PNG');raw=stream.getvalue()
                loc=f'DATA_PATH/train/Annotations/synthetic-{i}.jpg';path=train/loc;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
                rows.append(dict(sample_id=f'synthetic-{i}',level=('Level01' if i<20 else 'Level02' if i<40 else 'Level04'),
                    image_locator=loc,image_sha256=sha256(raw),image_size_bytes=len(raw)))
            # Metadata source is mocked, images and byte-separation recipe are real CPU operations.
            import scripts.prepare_ct1_development80 as module
            cfg={'history_commit':'a'*40,'historical_files_sha256':{module.MASTER:sha256(b'{}')}}
            with patch.object(module,'git',return_value=b'{}'),patch.object(module,'validate_master',return_value=rows),patch.object(module,'CONFIG',str(root/'config.json')),patch.object(module,'verify_prior',return_value={'synthetic':True}):
                (root/'config.json').write_bytes(json_bytes(cfg))
                out=root/'out';prepare(train,pilot,excluded,out)
                self.assertEqual(len(list((out/'local-input/images').iterdir())),80)
                self.assertEqual(json.loads((out/'selection-result.json').read_bytes())['support']['Level01'],20)
                for image in (out/'local-input/images').iterdir():self.assertTrue(image.name.startswith('p-'))
                with patch.object(module,'git',return_value=('a'*40).encode()):
                    digest=module.bind_plan(out,'a'*40)
                    self.assertEqual(input_preflight(out/'local-input',dict(source_commit='a'*40,plan_sha256=digest))['slots'],240)
                    self.assertTrue((out/'private/plan-binding.json').is_file())
                first=train/rows[0]['image_locator'];first.write_bytes(b'corrupt')
                with self.assertRaises(ValueError):prepare(train,pilot,excluded,root/'bad')

if __name__=='__main__':unittest.main()
