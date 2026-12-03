"""Bounded engineering forecast, never a scientific fit claim or run grant."""
import math
from safeshift.data.saved_reports import json_bytes,sha256


def assess(jobs, measured_ms, assumptions, *, collection_sha256, profile_sha256, remaining_slots=None):
    remaining_slots={'A':80,'D':80,'F':80} if remaining_slots is None else remaining_slots
    base=dict(schema='ct1-development-budget-v1',collection_sha256=collection_sha256,
              profile_sha256=profile_sha256,assumptions=assumptions,
              measurement='ONE_IMAGE_ADF_NOT_REPRESENTATIVE',resource_admission='NOT_GRANTED',remaining_slots=remaining_slots)
    fields={'generation_factor','setup_seconds','probe_seconds','load_seconds','export_seconds','tail_reserve_seconds'}
    valid=(type(assumptions) is dict and set(assumptions)==fields
           and all(type(v) in (int,float) and math.isfinite(v) for v in assumptions.values())
           and assumptions['generation_factor']>=1
           and all(assumptions[k]>=v for k,v in dict(setup_seconds=600,probe_seconds=240,
               load_seconds=900,export_seconds=125,tail_reserve_seconds=600).items())
           and type(measured_ms) is dict and set(measured_ms)=={'A','D','F'}
           and all(type(v) is int and v>0 for v in measured_ms.values())
           and type(jobs) is list and 0<len(jobs)<4
           and jobs[0].get('phase')=='qualification'
           and jobs[0].get('qualification',{}).get('measured_calls')==3
           and jobs[0]['qualification'].get('measured_generate_ms')==sum(measured_ms.values()))
    valid=valid and type(remaining_slots) is dict and set(remaining_slots)=={'A','D','F'} and all(type(n) is int and 0<=n<=80 for n in remaining_slots.values())
    if not valid:return {**base,'status':'UNVERIFIED','reason':'MISSING_OR_INCONSISTENT_MEASUREMENTS_ASSUMPTIONS'}
    remaining=4-len(jobs)
    generation=sum(measured_ms[a]*remaining_slots[a] for a in measured_ms)/1000*assumptions['generation_factor']
    overhead=remaining*sum(assumptions[k] for k in fields-{'generation_factor'})
    available=remaining*5400
    return {**base,'status':'INSUFFICIENT' if generation+overhead>available else 'PROVISIONAL_FORECAST_WITHIN_CAP',
            'remaining_jobs':remaining,'remaining_wall_seconds':available,
            'measured_ms':measured_ms,'forecast_generation_seconds':generation,
            'forecast_overhead_seconds':overhead,'forecast_total_seconds':generation+overhead,
            'uncertainty':'D/F_ONE_OBSERVATION_EACH_NO_UPPER_CONFIDENCE_BOUND_NO_FIT_GUARANTEE'}


def require_resource_admission(assessment_sha256,collection_sha256):
    """No future Owner/Operator authority contract has been issued for this source."""
    raise PermissionError('DEVELOPMENT_RESOURCE_ADMISSION_NOT_GRANTED')


def admit_budget(packet,jobs,measured_ms,*,collection_sha256,profile_sha256,remaining_slots=None):
    if type(packet) is not dict or set(packet)!={'assumptions','assessment'}:
        raise ValueError('DEVELOPMENT_BUDGET_PACKET')
    actual=assess(jobs,measured_ms,packet['assumptions'],collection_sha256=collection_sha256,profile_sha256=profile_sha256,remaining_slots=remaining_slots)
    if packet['assessment']!=actual:raise ValueError('DEVELOPMENT_BUDGET_BINDING')
    if actual['status']!='PROVISIONAL_FORECAST_WITHIN_CAP':raise ValueError('DEVELOPMENT_BUDGET_'+actual['status'])
    # A forecast, even when within cap, cannot act as a caller-made run grant.
    require_resource_admission(sha256(json_bytes(actual)),collection_sha256)
