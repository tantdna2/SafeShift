"""Small synthetic contract regressions; no model outputs or research claims."""
from copy import deepcopy
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from safeshift.data.saved_reports import json_bytes,sha256,strict_json
from safeshift.evaluation.ct1_successor_contract import ROOT,checked_contract
from safeshift.evaluation.ct1_successor import parse_facts
from safeshift.fulltrain import ct1_qualification_uncapped as q,ct1_development_live as live
from safeshift.fulltrain.ct1_successor_native import _compose_instance
from safeshift.fulltrain.ct1_native import Backend
from safeshift.fulltrain.ct1_successor_run import admit
from tests.test_ct1_qualification_release import synthetic_authority

class FormatRepair(unittest.TestCase):
    def test_new_contract_native_selection_and_old_default_isolation(self):
        old=checked_contract();new=checked_contract(version=2)
        self.assertEqual(old.registry,new.registry);self.assertEqual(old.schema,new.schema)
        self.assertEqual(old.prompts[:2],new.prompts[:2]);self.assertNotEqual(old.prompts[2],new.prompts[2])
        backend=object.__new__(Backend)
        _compose_instance(backend,new,version=2)
        self.assertEqual(backend.prompts['F'],dict(new.prompts)['F'].decode())
        with self.assertRaises(ValueError):_compose_instance(backend,new)
        with self.assertRaises(ValueError):checked_contract(version=True)
        self.assertEqual(checked_contract(),old)
        p,plan,_=synthetic_authority();plan=strict_json(plan);plan.update(successor_contract_version=2,runtime_sha256=sha256(json_bytes(new.runtime())))
        raw=json_bytes(plan);slots=admit(raw,plan_sha256=sha256(raw),source_commit=p['source_commit'])
        self.assertEqual(next(s for s in slots if s.arm=='F').prompt_sha256,sha256(dict(new.prompts)['F']))
        plan['runtime_sha256']='f'*64;bad=json_bytes(plan)
        with self.assertRaisesRegex(ValueError,'FORMAT_RUNTIME_HASH'):admit(bad,plan_sha256=sha256(bad),source_commit=p['source_commit'])

    def test_examples_strict_and_wrong_key_is_invalid_not_unknown(self):
        examples=strict_json((ROOT/'configs/ct1_e2/successor_format_examples.v1.json').read_bytes())
        for example in examples:self.assertEqual(parse_facts(json_bytes(example)).status,'SUCCESS')
        valid=deepcopy(examples[0]);self.assertEqual(valid['domain']['status'],'unknown')
        valid['domain']={'status':'unknown','industry':None,'cues':[]}
        self.assertEqual(parse_facts(json_bytes(valid)).status,'INVALID')
        # The prompt's complete JSON example itself must parse; skeleton is labelled template.
        text=dict(checked_contract(version=2).prompts)['F'].decode()
        self.assertEqual(parse_facts(text.strip().splitlines()[-1].encode()).status,'SUCCESS')
        self.assertIn('NOT a complete response',text)

    def test_actual_raw_verdict_and_failure_after_operational_export(self):
        examples=strict_json((ROOT/'configs/ct1_e2/successor_format_examples.v1.json').read_bytes())
        for invalid in (False,True):
            with tempfile.TemporaryDirectory(dir=ROOT/'data/processed/tmp') as d:
                base=Path(d);p,plan,_=synthetic_authority();plan=strict_json(plan);plan.update(successor_contract_version=2,runtime_sha256=sha256(json_bytes(checked_contract(version=2).runtime())))
                raw=json_bytes(plan);p.update(plan_sha256=sha256(raw),successor_contract_version=2)
                profile=base/'profile.json';profile.write_bytes(json_bytes(p));journal=base/'journal'
                slots=live.initialize(journal,p,raw);attempt='ct1-qualification-010203040506'
                for slot in slots[:3]:
                    sample=journal/'qualification'/attempt/f'{slot.ordinal:03}';sample.mkdir(parents=True)
                    value=deepcopy(examples[1])
                    if invalid:value['domain']={'status':'unknown','industry':None,'cues':[]}
                    text=json.dumps(value) if slot.arm=='F' else '{"safety_level":"Level04"}'
                    (sample/'raw.json').write_bytes(json_bytes({'raw_text':text}))
                op=base/'operations'/attempt;op.mkdir(parents=True)
                (op/'phase-status.json').write_bytes(json_bytes({'failure':None}))
                # Existing parent calls finish after both exports; retain their evidence.
                (base/'journal-export.zip').write_bytes(b'SYNTHETIC_EXPORT')
                (base/'operations-export.zip').write_bytes(b'SYNTHETIC_EXPORT')
                cfg=dict(journal=str(journal),profile=str(profile),attempt_id=attempt)
                jobs=[{'qualification':{'consumed_calls':3,'measured_calls':3}}]
                snapshot={'schema':'ct1-qualification-history-snapshot-v5','records':[]}
                if invalid:
                    with self.assertRaisesRegex(RuntimeError,'REQUIRED_OUTPUT_CONTRACT_INVALID'):q.finish_qualification(cfg,jobs,snapshot,'exported')
                else:self.assertEqual(q.finish_qualification(cfg,jobs,snapshot,'exported'),'exported')
                status=strict_json((base/'qualification-status.json').read_bytes())
                self.assertEqual(status['complete'],not invalid);self.assertTrue(status['transport_complete'])
                self.assertEqual(status['jobs'][0]['qualification']['consumed_calls'],3)
                self.assertEqual(status['output_contract']['F'],'INVALID' if invalid else 'SUCCESS')

    def test_v5_history_full_and_unapproved_template_rejected(self):
        r=q.route(version=5);h=(ROOT/r['snapshot']).read_bytes();value=q.history(h,version=5)
        self.assertEqual([r['version'] for r in value['records']],[2,3,5,6,7,9,11])
        self.assertEqual(value['quick_save_no_run_versions'],[1,4,8,10])
        self.assertEqual(value['records'][-1]['model_calls'],3)
        p={'qualification_release_kind':r['kind'],'qualification_release_sha256':None}
        with self.assertRaisesRegex(PermissionError,'NO_VERIFIED_RELEASE_PIN'):q.authority(p,b'',b'{}',h,b'{}')
        with self.assertRaises(PermissionError):q.route({'qualification_release_kind':'OWNER_UNCAPPED_V9'})
        value['records'].pop()
        with self.assertRaises(PermissionError):q.history(json_bytes(value),version=5)

    def test_v5_writer_cannot_audit_wrong_contract_and_envelope_rejected(self):
        from tests.test_ct1_qualification_uncapped import fixture
        with tempfile.TemporaryDirectory(dir=ROOT/'data/processed/tmp') as d:
            base=Path(d);p,plan,raw,h,a=fixture(base,version=5)
            q.authority(p,plan,raw,h,a,repo=base)
            audit=strict_json(a);audit['auditor_session']=p['qualification_writer_session'];a=json_bytes(audit)
            receipt=strict_json(raw);receipt['audit_sha256']=sha256(a);raw=json_bytes(receipt)
            with self.assertRaisesRegex(PermissionError,'INDEPENDENT_AUDITOR'):q.authority({**p,'qualification_release_sha256':sha256(raw)},plan,raw,h,a,repo=base)
            with self.assertRaisesRegex(PermissionError,'CONTRACT_VERSION'):q.preflight(base,{**p,'successor_contract_version':1},sha256(json_bytes({**p,'successor_contract_version':1})))
            (base/'qualification-envelope.v5.json').write_bytes(b'{}')
            with self.assertRaises(ValueError):q.preflight(base,p,sha256(json_bytes(p)))

    def test_public_parent_valid_and_invalid_returned_three_exported_no_retry(self):
        from tests.test_ct1_qualification_uncapped import fixture
        from safeshift.evaluation.ct1_development_release import IMAGE_MARKER
        from scripts.build_ct1_qualification_uncapped import CHILD
        import subprocess,sys
        for invalid in (False,True):
            with tempfile.TemporaryDirectory(dir=ROOT/'data/processed/tmp') as d:
                base=Path(d);p,plan,release,h,audit=fixture(base,version=5);r=q.route(p)
                for name,raw in [('profile.json',json_bytes(p)),('qualification-plan.json',plan),('plan.json',synthetic_authority()[1]),(r['marker'],release),(r['history'],h),(r['audit'],audit)]:
                    (base/name).write_bytes(raw)
                inventory=tuple(p['source_sha256'])
                # Real isolated source preflight, no native imports/model/input access.
                result=subprocess.run([sys.executable,'-I','-B','-c',CHILD],input=json.dumps([str(base),p,sha256(json_bytes(p)),inventory,[]]),text=True,capture_output=True)
                # CHILD needs complete executable source closure, tested on actual packet separately.
                self.assertNotEqual(result.returncode,0)
                journal=base/'journal';slots=live.initialize(journal,p,plan);attempt=strict_json(release)['attempt_id']
                cfg=dict(journal=str(journal),profile=str(base/'profile.json'),attempt_id=attempt)
                def exported(*args,**kw):
                    op=base/'operations'/attempt;op.mkdir(parents=True)
                    (op/'phase-status.json').write_bytes(json_bytes({'failure':None}))
                    value=strict_json((ROOT/'configs/ct1_e2/successor_format_examples.v1.json').read_bytes())[1]
                    if invalid:value['domain']={'status':'unknown','industry':None,'cues':[]}
                    for slot in slots[:3]:
                        sample=journal/'qualification'/attempt/f'{slot.ordinal:03}';sample.mkdir(parents=True)
                        (sample/'raw.json').write_bytes(json_bytes({'raw_text':json.dumps(value) if slot.arm=='F' else '{"safety_level":"Level04"}'}))
                    (base/'journal-export.zip').write_bytes(b'SYNTHETIC');(base/'operations-export.zip').write_bytes(b'SYNTHETIC')
                    return 'exported'
                with patch('safeshift.evaluation.ct1_development_release.unique_marker',side_effect=lambda root,name:base/('plan.json' if name==IMAGE_MARKER else name)),patch.object(live,'_discover_config',return_value=cfg),patch.object(live,'_supervise',side_effect=exported) as supervise,patch.object(live,'measured_jobs',return_value=[{'qualification':{'consumed_calls':3,'measured_calls':3}}]):
                    args=['--mode','qualification','--profile',str(base/'profile.json'),'--cell-started',str(__import__('time').monotonic())]
                    if invalid:
                        with self.assertRaisesRegex(RuntimeError,'REQUIRED_OUTPUT_CONTRACT_INVALID'):q.main(args)
                    else:self.assertEqual(q.main(args),'exported')
                    supervise.assert_called_once()
                self.assertTrue((base/'operations-export.zip').exists())
                self.assertEqual(strict_json((base/'qualification-status.json').read_bytes())['status'],'FAIL' if invalid else 'PASS')
