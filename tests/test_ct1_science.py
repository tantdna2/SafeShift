"""Synthetic numeric/paired/AI-agreement contracts; no private image or GT I/O."""
from copy import deepcopy
import json
import unittest
from safeshift.data.saved_reports import json_bytes,sha256
from safeshift.evaluation.ct1_contract import ARMS,prompt_hashes
from safeshift.evaluation.ct1_pilot import MODEL_ID,REVISION,replay,blind_packet
from safeshift.evaluation.ct1_science import evaluate,cost_summary,review_agreement


def fixture():
    ids=[f'p-{i:012x}' for i in range(4)]
    plan={'kind':'SYNTHETIC','arms':list(ARMS),'cases':[{'case_id':i,'image_sha256':sha256(i.encode())} for i in ids]}
    seal=sha256(json_bytes(plan))
    truth={'plan_sha256':seal,'cases':[{'case_id':i,'true_level':t} for i,t in zip(ids,['Level01','Level01','Level02','Level04'])]}
    preds={'A':['Level01','Level02','Level01','Level04'],
           'E':['Level01',None,'Level02','Level01'],
           'S':['Level01','Level01','Level02','Level04']}
    runs={'plan_sha256':seal,'model_id':MODEL_ID,'revision':REVISION,'runtime_sha256':'f'*64,
          'prompt_sha256':prompt_hashes(ARMS),'records':[]}
    for arm in ARMS:
        for case,pred in zip(ids,preds[arm]):
            value={'safety_level':pred}
            if arm!='A':value.update(evidence_status='INSUFFICIENT',evidence=[])
            runs['records'].append({'case_id':case,'arm':arm,'attempt_status':'RETURNED',
                                   'raw_text':'bad' if pred is None else json.dumps(value)})
    return plan,truth,replay(plan,runs,seal),seal,runs


class ScienceTest(unittest.TestCase):
    def test_planned_denominators_primary_and_unavailable_bounds(self):
        plan,truth,decoded,seal,_=fixture();r=evaluate(plan,decoded,truth,seal)
        e=r['arms']['E']['labels'];self.assertEqual(e['accuracy'],{'numerator':2,'denominator':4,'value':.5})
        self.assertEqual(e['invalid_n'],1)
        self.assertEqual(e['per_class']['Level01']['recall']['value'],.5)
        self.assertEqual(e['macro_classes'],['Level01','Level02','Level04'])
        self.assertIsNone(e['per_class']['Level03']['recall']['value'])
        self.assertAlmostEqual(e['balanced_accuracy'],(.5+1+0)/3)
        self.assertAlmostEqual(e['macro_f1'],(.5+1+0)/3)
        ep=r['endpoint_values']['E']
        self.assertEqual(ep['hazard_FNR_explicit_Normal']['value'],0)
        self.assertEqual(ep['hazard_FNR_upper_if_unavailable_missed']['value'],1/3)
        self.assertEqual(ep['hazard_FPR_explicit_Hazard']['value'],1)
        self.assertEqual(ep['overseverity_GT_Level02_04']['value'],.5)

    def test_all_paired_contrasts_count_invalid_as_wrong_and_keep_same_ids(self):
        plan,truth,decoded,seal,_=fixture();r=evaluate(plan,decoded,truth,seal)
        self.assertEqual(set(r['paired_full_planned']),{'E-A','E-S','S-A'})
        ea=r['paired_full_planned']['E-A'];self.assertEqual((ea['improved_n'],ea['degraded_n'],ea['both_correct_n'],ea['both_wrong_n']),(1,1,1,1))
        self.assertEqual(ea['delta_correct_fraction']['value'],0)
        sa=r['paired_full_planned']['S-A'];self.assertEqual((sa['improved_n'],sa['degraded_n']),(2,0))
        self.assertEqual(sa['endpoint_differences']['accuracy']['delta_percentage_points'],50)
        self.assertEqual(sa['Level01_improved_n'],1)
        self.assertEqual(sa['endpoint_differences']['recall_Level01']['delta_percentage_points'],50)
        es=r['paired_full_planned']['E-S'];self.assertEqual((es['improved_n'],es['degraded_n']),(0,2))
        del decoded[next(iter(decoded))]
        with self.assertRaisesRegex(ValueError,'exact planned'):evaluate(plan,decoded,truth,seal)

    def test_empty_endpoint_support_is_null_not_success(self):
        plan,truth,decoded,seal,_=fixture()
        for row in truth['cases']:row['true_level']='Level04'
        r=evaluate(plan,decoded,truth,seal)
        self.assertIsNone(r['endpoint_values']['E']['recall_Level01']['value'])
        self.assertIsNone(r['paired_full_planned']['E-A']['endpoint_differences']['recall_Level01']['delta'])
        self.assertIsNone(r['endpoint_values']['A']['hazard_FNR_explicit_Normal']['value'])
        self.assertEqual(r['arms']['A']['labels']['macro_classes'],['Level04'])

    def test_evidence_review_never_changes_label_metrics(self):
        plan,truth,decoded,seal,runs=fixture()
        packet,tokens=blind_packet(decoded,b'x'*32,seal,sha256(json_bytes(runs)))
        reviews={'packet_sha256':sha256(json_bytes(packet)),'cases':[
            {'review_id':x['review_id'],'basis':'CONTRADICTED','visual_level':None,'evidence':[]} for x in packet['cases']]}
        plain=evaluate(plan,decoded,truth,seal)
        reviewed=evaluate(plan,decoded,truth,seal,reviews=reviews,packet=packet,token_to_case=tokens)
        for arm in ARMS:self.assertEqual(plain['arms'][arm]['labels'],reviewed['arms'][arm]['labels'])
        self.assertEqual(reviewed['arms']['E']['evidence']['case_basis']['CONTRADICTED'],3)

    def test_cost_exact_join_and_differences_no_billing_claim(self):
        plan,_,_,_,_=fixture();rows=[]
        for case in plan['cases']:
            for n,arm in enumerate(ARMS):rows.append({'case_id':case['case_id'],'arm':arm,'input_tokens':10+n,
                'output_tokens':2+n,'generate_seconds':2.0+n,'prepare_seconds':.2,'transfer_seconds':.01})
        r=cost_summary(plan,list(reversed(rows)))
        self.assertEqual(r['by_arm']['A']['generate_seconds']['sum'],8)
        self.assertEqual(r['paired_differences']['E-A']['output_tokens']['mean'],1)
        self.assertEqual(r['paired_differences']['E-S']['generate_seconds']['mean'],-1)
        for bad in [rows[:-1],rows+[rows[0]]]:
            with self.assertRaises(ValueError):cost_summary(plan,bad)
        for field,value in [('output_tokens',True),('output_tokens',769),('generate_seconds',float('nan')),('transfer_seconds',-1)]:
            bad=deepcopy(rows);bad[0][field]=value
            with self.assertRaises(ValueError):cost_summary(plan,bad)

    def test_ai_review_agreement_keeps_unverifiable_and_missing_separate(self):
        packet={'cases':[{'review_id':'x','evidence':[{}]},{'review_id':'y','evidence':[]}]}
        a={'cases':[{'review_id':'x','basis':'SUPPORTED','visual_level':'Level01','evidence':[
            {'cue':'SUPPORTED','condition':'UNVERIFIABLE','rule':'SUPPORTED'}]},
            {'review_id':'y','basis':'UNVERIFIABLE','visual_level':None,'evidence':[]}]}
        b=deepcopy(a);b['cases'][0]['basis']='CONTRADICTED';b['cases'][0]['evidence'][0]['rule']='UNVERIFIABLE'
        r=review_agreement(a,b,packet)
        self.assertEqual(r['agreement']['basis']['value'],.5)
        self.assertEqual(r['agreement']['cue']['value'],1)
        self.assertEqual(r['agreement']['rule']['value'],0)
        self.assertEqual(r['visual_level_counts'],{'SAME':1,'BOTH_NULL':1})
        self.assertEqual(r['disputed_review_ids'],['x'])
        b['cases'].pop()
        with self.assertRaisesRegex(ValueError,'full prespecified'):review_agreement(a,b,packet)


if __name__=='__main__':unittest.main()
