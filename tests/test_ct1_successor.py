"""Synthetic CPU contract tests. No real images, annotations, model or network."""

from dataclasses import asdict, replace
import copy
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from safeshift.data.saved_reports import json_bytes, sha256
from safeshift.data.schema import SampleRecord
from safeshift.evaluation import ct1_e2 as v1
from safeshift.evaluation import ct1_successor as successor
from safeshift.evaluation import ct1_successor_scoring as scoring
from safeshift.evaluation.ct1_successor_contract import ROOT, checked_contract, SPEC_FILES
from safeshift.evaluation.ct1_successor_preparation import native_entrypoint
from safeshift.fulltrain import ct1_successor_run as journal
from safeshift.fulltrain import ct1_successor_native as native

FIXTURES=json.loads((ROOT/'configs/ct1_e2/successor_rubric_fixtures.v2.json').read_bytes())
CASES={c['id']:c for c in FIXTURES['cases']}
SOURCE='a'*40


def packet(name):return json_bytes(CASES[name]['facts'])


def panel_fixture(name='OIL_ACCUMULATION_positive', n=80):
    contract=checked_contract();run=contract.runtime()
    plan=dict(source_commit=SOURCE,runtime_sha256='b'*64,model_id=run['model_id'],revision=run['revision'],
              series_id='synthetic-successor',generation=run['generation'],
              cases=[dict(case_id=f's{i}',image_sha256=sha256(f'SYNTHETIC-NO-IMAGE-{i}'.encode()),order=['A','D','F']) for i in range(n)])
    raw=json_bytes(plan);slots=successor._plan_slots(plan,sha256(raw),contract) if n==80 else ()
    case=CASES[name];ledger=dict(plan_sha256=sha256(raw),jobs=[dict(attempt_id='synthetic-job',phase='development',wall_ms=10000)],records=[])
    for slot in slots:
        text=packet(name).decode() if slot.arm=='F' else json.dumps({'safety_level':case[slot.arm]})
        ledger['records'].append(dict(identity=asdict(slot),attempt_id='synthetic-job',acquisition='RETURNED',intent=True,consumed=True,
                                     raw_text=text,raw_sha256=sha256(text.encode()),error=None,
                                     cost=dict(text_tokens=32,visual_tokens=12,output_tokens=1,generate_ms=1,eos=True,at_cap=False)))
    return raw,ledger


def replay(plan,ledger,**locks):
    raw=json_bytes(ledger)
    return successor.lock_panel(plan,raw,**dict(dict(plan_sha256=sha256(plan),ledger_sha256=sha256(raw),source_commit=SOURCE),**locks))


def change_text(row,text):
    row.update(raw_text=text,raw_sha256=sha256(text.encode()))


def error_stage(row):
    row.update(acquisition='TECHNICAL_ERROR',raw_text=None,raw_sha256=None,error='SYNTHETIC_FAILURE')


class Rubric(unittest.TestCase):
    def test_all_packets_and_exact_hit_sets(self):
        reachable=set()
        for case in FIXTURES['cases']:
            with self.subTest(case=case['id']):
                result=successor.evaluate_facts(json_bytes(case['facts']))
                self.assertEqual(result.status,'SUCCESS',result.error)
                self.assertEqual(sorted(result.hits),sorted(case['expected']['eligible_levels']))
                hits={(t.rule_id,t.level) for t in result.trace if t.status=='HIT'}
                reachable|={h[0] for h in hits}
                if 'eligible_hits' in case['expected']:
                    exact={(h['rule_id'],h['level']) for h in case['expected']['eligible_hits']}
                elif not case['expected']['eligible_levels']:exact=set()
                elif case['id']=='CONFLICT_LIQUID_UNIVERSAL_SURVIVES':exact={('OPEN_FLAME','Level01')}
                elif case['id']=='MULTI_HIT_02_AND03':exact={('WATER_POOLING','Level02'),('NO_MASK','Level03')}
                elif case['expected'].get('expected_specific_child'):
                    exact={(case['expected']['expected_specific_child'],case['expected']['eligible_levels'][0])}
                elif case.get('expected_specific_child'):
                    exact={(case['expected_specific_child'],case['expected']['eligible_levels'][0])}
                else:
                    # Fixture ID states the causal rule being exercised; a wrong
                    # same-level rule must fail, even if fusion minimum agrees.
                    levels=list(case['expected']['eligible_levels'])
                    if case['variant']=='compound':levels.remove('Level01')
                    exact={(case['rule_id'],levels[0])}
                    if case['variant']=='compound':exact.add(('OPEN_FLAME','Level01'))
                self.assertEqual(hits,exact)
                for rid in case['expected'].get('excluded_rule_ids',[]):self.assertFalse(any(h[0]==rid for h in hits))
                if 'expected_domain' in case:self.assertEqual(result.domain_status,case['expected_domain'])
        self.assertEqual(len(reachable),19)
        self.assertEqual(reachable,{r['id'] for r in json.loads(checked_contract().registry)['rules'] if r['integrated_status']=='PLANNED_NOT_IMPLEMENTED'})

    def test_all_invalid_packets(self):
        for case in FIXTURES['parse_invalid_cases']:
            if 'facts' in case:raw=json_bytes(case['facts'])
            elif 'raw_utf8' in case:raw=case['raw_utf8'].encode()
            elif 'raw_hex' in case:raw=bytes.fromhex(case['raw_hex'])
            else:raw=(case['raw_recipe']['repeat']*case['raw_recipe']['count']).encode()
            with self.subTest(case=case['id']):self.assertEqual(successor.parse_facts(raw).status,'INVALID')

    def test_domain_bypass_mutants_are_detected(self):
        # Mutation is in the test only; no public domain/policy override exists.
        for resolve,expected in ((lambda d,r:d['selected'],8),(lambda d,r:d['selected'] or d['cues'][0]['domain'],12)):
            detected=0
            for case in FIXTURES['cases']:
                if not case['id'].startswith('DOMAIN_'):continue
                with patch.object(successor,'_accepted_domain',resolve):e=successor.evaluate_facts(json_bytes(case['facts']))
                wrong={(t.rule_id,t.level) for t in e.trace if t.status=='HIT'}
                good={(h['rule_id'],h['level']) for h in case['expected']['eligible_hits']}
                detected+=wrong!=good
            self.assertEqual(detected,expected)

    def test_independent_join_oracle_all_industry_cells(self):
        # Independent finite relational oracle enumerates entity assignments,
        # rather than duplicating the executor's incremental witness join.
        import itertools
        reg=json.loads(checked_contract().registry)
        for rule in reg['rules']:
            if rule['domain_mode']=='universal' or not rule['premises']:continue
            positive=next(c for c in FIXTURES['cases'] if c['id']==rule['id']+'_positive')
            for column in reg['columns'][1:]:
                p=copy.deepcopy(positive['facts']);d=p['domain'];d.update(status='known',selected=column,relevance='Independent industrial layout description')
                d['cues']=[dict(domain=column,entity=1,region='upper_center',visibility='clear',cue='Independent detailed scene equipment description')]
                premises=rule['premises']+rule['column_premises'].get(column,[])
                vars={x['subject_var'] for x in premises}|{x['target_var'] for x in premises if x['target_var']}
                names=sorted(vars);kinds={e['id']:e['kind'] for e in p['entities']};matched=False
                for values in itertools.product(kinds,repeat=len(names)):
                    assign=dict(zip(names,values));candidates=[]
                    for pre in premises:
                        candidates.append([o for o in p['observations'] if o['subject']==assign[pre['subject_var']] and kinds[o['subject']]==pre['kind'] and o['predicate']==pre['predicate'] and o['state']==pre['state'] and o['visibility']=='clear' and o['part'] in pre['parts'] and (not pre['target_var'] or o['target']==assign[pre['target_var']]) and o['relation_detail'] in pre['allowed_relation_details']])
                    if all(candidates) and any(not rule['same_region_required'] or len({o['region'] for o in combo})==1 for combo in itertools.product(*candidates)):
                        matched=True;break
                expected=rule['levels'][reg['columns'].index(column)] if matched else None
                hits={t.level for t in successor.evaluate_facts(json_bytes(p)).trace if t.rule_id==rule['id'] and t.status=='HIT'}
                with self.subTest(rule=rule['id'],column=column):self.assertEqual(hits,{expected} if expected else set())

    def test_policy_override_and_original_byte_protection(self):
        with self.assertRaises(ValueError):successor.evaluate_facts(packet('OPEN_FLAME_positive'),{})
        for p,h in SPEC_FILES.items():self.assertEqual(sha256((ROOT/p).read_bytes()),h)
        freeze=json.loads((ROOT/'configs/ct1_e2/successor_spec_freeze.v2.json').read_bytes())
        for p,h in freeze['unchanged_v1_dependencies'].items():self.assertEqual(sha256((ROOT/p).read_bytes()),h)
        with patch('safeshift.evaluation.ct1_successor_contract.read_regular',return_value=b'tampered'):
            with self.assertRaises(ValueError):checked_contract()


class Replay(unittest.TestCase):
    def test_public_full_80_panel_levels_and_binding(self):
        for name in ('OPEN_FLAME_positive','WATER_POOLING_positive','OIL_ACCUMULATION_positive','NO_HARD_HAT_positive','SMOKING_positive'):
            plan,ledger=panel_fixture(name);panel=replay(plan,ledger)
            self.assertIs(type(panel.projection),v1.LockedPanel)
            self.assertEqual(len(panel.projection.cases),80)
            case=panel.projection.cases[0];self.assertEqual(case.p.level,CASES[name]['expected']['P'])
            self.assertIsNone(case.f.facts);self.assertIsNone(case.q.evaluation)
            if name in ('WATER_POOLING_positive','OIL_ACCUMULATION_positive'):self.assertNotEqual(case.p.level,case.r01.level)
            self.assertEqual(case.p.anchor_raw_sha256,case.a.raw_sha256)
            tampered=replace(panel,evidence=panel.evidence[:-1])
            self.assertNotEqual(panel.seal(),tampered.seal())
            with self.assertRaises(ValueError):scoring.cost_summary(tampered,panel_sha256=panel.seal())

    def test_eight_replay_specifications(self):
        for spec in FIXTURES['replay_specifications']:
            with self.subTest(spec=spec['id']):
                plan,ledger=panel_fixture(spec['facts_case']);rows=ledger['records'];drop=[]
                for row in rows:
                    arm=row['identity']['arm'];status=spec[arm+'_status']
                    if status=='NOT_ATTEMPTED':drop.append(row)
                    elif status=='TECHNICAL_ERROR':error_stage(row)
                    elif status=='INVALID':change_text(row,'{bad')
                ledger['records']=[r for r in rows if r not in drop]
                panel=replay(plan,ledger);c=panel.projection.cases[0];e=spec['expected']
                self.assertEqual((c.p.level,c.r01.level,c.af.level,c.q.status),(e['P'],e['R01'],e['AF'],e['Q']))

    def test_lock_identity_raw_order_cost_tamper(self):
        plan,ledger=panel_fixture()
        mutations=[lambda l:l['records'][0]['identity'].update(source_commit='d'*40),
                   lambda l:l['records'][0]['identity'].update(prompt_sha256='0'*64),
                   lambda l:l['records'][0].update(raw_sha256='0'*64),
                   lambda l:l['records'].append(l['records'][0]),
                   lambda l:l['records'].reverse(),
                   lambda l:l['records'][0]['cost'].update(generate_ms=10001),
                   lambda l:l['jobs'][0].update(wall_ms=0),
                   lambda l:l['jobs'][0].update(wall_ms=5400001),
                   lambda l:l['jobs'].extend(dict(attempt_id=f'extra{i}',phase='retry',wall_ms=1) for i in range(4))]
        for change in mutations:
            altered=copy.deepcopy(ledger);change(altered)
            with self.subTest(mutation=change),self.assertRaises(ValueError):replay(plan,altered)
        with self.assertRaises(ValueError):replay(plan,ledger,source_commit='e'*40)
        with self.assertRaises(TypeError):successor.lock_panel(plan,json_bytes(ledger),plan_sha256=sha256(plan),ledger_sha256=sha256(json_bytes(ledger)))
        short,unused=panel_fixture(n=79)
        with self.assertRaises(ValueError):replay(short,unused)

    def test_q_refuses_before_truth(self):
        class NeverTruth:
            def __iter__(self):raise AssertionError('truth accessed')
        plan,ledger=panel_fixture('OPEN_FLAME_positive');panel=replay(plan,ledger)
        self.assertTrue(all(c.q.status=='HIT' for c in panel.projection.cases))
        with self.assertRaises(ValueError):scoring.score_method('Q',panel,panel_sha256=panel.seal(),samples=NeverTruth())


def development():
    plan,ledger=panel_fixture('DOMAIN_unknown_INDUSTRY_ONLY');truth=[]
    for i in range(80):
        gt=('Level01','Level02','Level03','Level04')[i//20];truth.append(SampleRecord(f's{i}',gt))
        a='Level02' if i<2 else gt
        for row in ledger['records'][3*i:3*i+3]:
            if row['identity']['arm']!='F':change_text(row,json.dumps({'safety_level':a}))
            elif i<2:change_text(row,packet('OPEN_FLAME_positive').decode())
    return plan,ledger,truth


def score(plan,ledger,truth,support={'Level01':20,'Level02':20,'Level04':20}):
    panel=replay(plan,ledger)
    return scoring.score_development(panel,panel_sha256=panel.seal(),samples=truth,support_minima=support)


class Guardrails(unittest.TestCase):
    def test_primary_secondary_and_exact_arithmetic(self):
        plan,ledger,truth=development();result=score(plan,ledger,truth)
        self.assertEqual(result['primary']['status'],'PASS')
        self.assertEqual(result['primary']['gates']['recall01_gain']['value'],'1/10')
        self.assertEqual(result['secondary']['status'],'PASS')
        self.assertEqual(result['paired_recall01']['P-A_valid_anchor']['loss'],0)
        self.assertEqual(result['campaign_authorization'],'NOT_GRANTED')
        self.assertEqual(result['legacy_arithmetic_metadata']['scientific_coverage'],'BLOCKED_SCIENTIFIC_COVERAGE')

    def test_hard_fail_undefined_precision_and_missing_support(self):
        plan,ledger,truth=development()
        for i in range(20):
            for row in ledger['records'][3*i:3*i+3]:
                change_text(row,packet('DOMAIN_unknown_INDUSTRY_ONLY').decode() if row['identity']['arm']=='F' else '{"safety_level":"Level02"}')
        result=score(plan,ledger,truth)
        self.assertEqual(result['primary']['status'],'FAIL');self.assertIn('precision01_change',result['primary']['undefined_gates'])
        no_support=score(plan,ledger,truth,None)
        self.assertEqual(no_support['primary']['status'],'INCONCLUSIVE');self.assertIn('recall01_gain',no_support['primary']['failed_gates'])

    def test_af_completeness_guardrail_and_cost(self):
        for mode in ('D_missing','AF_guardrail','cost_unmeasured','qualification_unmeasured'):
            plan,ledger,truth=development()
            if mode=='D_missing':ledger['records']=[r for r in ledger['records'] if r['identity']['ordinal']!=2]
            if mode=='AF_guardrail':
                for r in ledger['records']:
                    if r['identity']['arm']=='D':change_text(r,'{"safety_level":"Level01"}')
            if mode=='cost_unmeasured':ledger['records'][0]['cost']=None
            if mode=='qualification_unmeasured':ledger['jobs'].append(dict(attempt_id='qual',phase='qualification',wall_ms=10,qualification=dict(consumed_calls=1,measured_calls=0,measured_generate_ms=0)))
            result=score(plan,ledger,truth)
            with self.subTest(mode=mode):
                self.assertEqual(result['primary']['status'],'PASS');self.assertEqual(result['secondary']['status'],'INCONCLUSIVE')


def synthetic_call(slot,begin,tokens):
    begin({'synthetic':True,'prompt_tokens':1})
    tokens({'input_ids':[1],'returned_ids':[[1,2]],'seconds':0.001})
    text=packet('OIL_ACCUMULATION_positive').decode() if slot.arm=='F' else '{"safety_level":"Level04"}'
    return dict(raw_text=text,cost=dict(text_tokens=1,visual_tokens=0,output_tokens=1,generate_ms=1,eos=True,at_cap=False))


class Journal(unittest.TestCase):
    def root(self):
        tmp=tempfile.TemporaryDirectory(dir=ROOT/'data/processed');self.addCleanup(tmp.cleanup);return Path(tmp.name)/'journal'

    def setup_journal(self):
        root=self.root();plan,ledger=panel_fixture();journal.initialize(root,plan,plan_sha256=sha256(plan),source_commit=SOURCE)
        return root,plan,ledger['jobs']

    def test_raw_before_parse_and_continuation_archive(self):
        root,plan,jobs=self.setup_journal();observed=[]
        original=journal._replay_slot
        def assert_durable(slot,row,jobmap,contract):
            self.assertTrue((root/f'calls/{slot.ordinal:03}/raw.json').exists());observed.append(slot.ordinal)
            return original(slot,row,jobmap,contract)
        with patch.object(journal,'_replay_slot',assert_durable):
            panel=journal.rehearse(root,synthetic_call,attempt_id='synthetic-job',jobs=jobs,deadline=time.monotonic()+60)
        self.assertEqual(len(panel.projection.cases),80);self.assertTrue(observed)
        with patch.object(journal,'_replay_slot',original):
            again=journal.rehearse(root,lambda *a:(_ for _ in ()).throw(AssertionError('repeated call')),attempt_id='synthetic-job',jobs=jobs,deadline=time.monotonic()+60)
        self.assertEqual(panel.seal(),again.seal())
        archive=root.parent/'synthetic.zip';digest=journal.export(root,archive)
        restored=journal.restore(archive,archive_sha256=digest,destination=root.parent/'restore',plan_sha256=sha256(plan),source_commit=SOURCE)
        self.assertEqual(panel.seal(),restored.seal())
        with self.assertRaises(FileExistsError):journal.restore(archive,archive_sha256=digest,destination=root.parent/'restore',plan_sha256=sha256(plan),source_commit=SOURCE)
        with self.assertRaises(ValueError):journal.restore(archive,archive_sha256='0'*64,destination=root.parent/'bad',plan_sha256=sha256(plan),source_commit=SOURCE)

    def test_crash_tokens_partial_and_no_repeat(self):
        root,plan,jobs=self.setup_journal()
        def crash(slot,begin,tokens):
            begin({'synthetic':True});tokens({'input_ids':[1],'returned_ids':[[1,2]],'seconds':0.001});raise RuntimeError('SYNTHETIC_CRASH')
        with self.assertRaises(RuntimeError):journal.rehearse(root,crash,attempt_id='synthetic-job',jobs=jobs,deadline=time.monotonic()+60)
        partial=journal.reconstruct(root)
        self.assertEqual(partial.projection.cases[0].a.status,'TECHNICAL_ERROR')
        self.assertTrue((root/'calls/001/tokens.json').exists())
        def next_call(slot,*args):
            self.assertNotEqual(slot.ordinal,1);return synthetic_call(slot,*args)
        result=journal.rehearse(root,next_call,attempt_id='synthetic-job',jobs=jobs,deadline=time.monotonic()+60)
        self.assertEqual(result.projection.cases[0].a.status,'TECHNICAL_ERROR')
        self.assertEqual(result.projection.cases[0].p.level,None)

    def test_escape_duplicate_and_uncertain_intent(self):
        root,plan,jobs=self.setup_journal()
        with self.assertRaises(FileExistsError):journal.initialize(root,plan,plan_sha256=sha256(plan),source_commit=SOURCE)
        (root/'calls/001/.intent.json.dead.pending').write_bytes(b'partial')
        with self.assertRaises(ValueError):journal.rehearse(root,synthetic_call,attempt_id='synthetic-job',jobs=jobs,deadline=time.monotonic()+60)
        with self.assertRaises(ValueError):journal.safe(root,'../escape')

    def test_partial_archive_corruption_and_missing_attempt(self):
        # Preserve an interrupted call, then verify archive contents even when
        # the caller supplies the correct hash of a corrupted ZIP container.
        from zipfile import ZipFile
        root,plan,jobs=self.setup_journal()
        def interrupted(slot,begin,tokens):
            begin({'synthetic':True})
            tokens({'input_ids':[1],'returned_ids':[[1,2]],'seconds':0.001})
            raise RuntimeError('SYNTHETIC_INTERRUPTION')
        with self.assertRaises(RuntimeError):
            journal.rehearse(root,interrupted,attempt_id='synthetic-job',jobs=jobs,deadline=time.monotonic()+60)
        archive=root.parent/'partial.zip';journal.export(root,archive)
        corrupted=root.parent/'corrupted.zip'
        with ZipFile(archive) as src,ZipFile(corrupted,'x') as dst:
            for name in src.namelist():
                dst.writestr(name,src.read(name)+(b' ' if name=='plan.json' else b''))
        destination=root.parent/'refused'
        with self.assertRaisesRegex(ValueError,'ARCHIVE_CHECKSUM'):
            journal.restore(corrupted,archive_sha256=sha256(corrupted.read_bytes()),destination=destination,
                            plan_sha256=sha256(plan),source_commit=SOURCE)
        self.assertFalse(destination.exists())
        intent_path=root/'calls/001/intent.json';original=intent_path.read_bytes()
        altered=json.loads(original);altered['attempt_id']='absent-job'
        intent_path.write_bytes(json_bytes(altered))
        with self.assertRaisesRegex(ValueError,'INTENT_IDENTITY'):journal.reconstruct(root)
        intent_path.write_bytes(original)
        token_path=root/'calls/001/tokens.json';tokens=json.loads(token_path.read_bytes())
        tokens['returned_ids']=[[9,2]];token_path.write_bytes(json_bytes(tokens))
        with self.assertRaisesRegex(ValueError,'TOKEN_CUSTODY'):journal.reconstruct(root)

    def test_native_gates_and_instance_only_composition(self):
        for fn in (journal.execute,native_entrypoint,native.stage_checkpoint,native.verified_stage):
            with self.assertRaises(PermissionError):fn(approved=True)
        with self.assertRaises(PermissionError):native.compose_backend('/NONEXISTENT',before_load=lambda:None,verified_load=lambda:None)
        with self.assertRaises(PermissionError):native._probe_adf(*([None]*9))
        from safeshift.fulltrain.ct1_native import Backend
        backend=Backend.__new__(Backend)
        native._compose_instance(backend,checked_contract())
        self.assertEqual(set(backend.prompts),{'A','D','F'})
        self.assertEqual(backend.prompts['A'].encode(),(ROOT/'configs/pilot/classification_c1.txt').read_bytes())


if __name__=='__main__':unittest.main()
