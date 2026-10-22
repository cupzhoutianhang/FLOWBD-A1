"""Descriptive metrics from source CSVs; no simulated values are generated."""
import csv
import hashlib
import json
import math
import statistics as st
from pathlib import Path

def read_csv(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def finite(value):
    result=float(value)
    if not math.isfinite(result):
        raise ValueError('Non-finite numeric input')
    return result

def verify_manifest(root):
    root=Path(root)
    manifest=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    for entry in manifest['files']:
        path=(root/entry['path']).resolve()
        if not path.is_relative_to(root.resolve()):
            raise ValueError('Manifest path outside package')
        if hashlib.sha256(path.read_bytes()).hexdigest()!=entry['sha256']:
            raise ValueError(f'Hash mismatch: {entry["path"]}')

def paired_metrics(rows, field):
    differences=[]
    for row in rows:
        ref=finite(row['reference_'+field]);value=finite(row['agent_'+field])
        if ref==0:
            raise ValueError('Relative difference has a zero reference')
        differences.append(100*(value-ref)/ref)
    if len(differences)<2:
        raise ValueError('At least two pairs are required for sample standard deviation')
    mean=st.mean(differences);sd=st.stdev(differences)
    lo,hi=mean-1.96*sd,mean+1.96*sd
    return {'n':len(differences),'mean_absolute_relative_difference_pct':st.mean(abs(e) for e in differences),
            'median_absolute_relative_difference_pct':st.median(abs(e) for e in differences),
            'maximum_absolute_relative_difference_pct':max(abs(e) for e in differences),
            'signed_mean_pct':mean,'descriptive_95pct_limits':[lo,hi],
            'outside_limits':sum(e<lo or e>hi for e in differences)}

def validate_data(task, paired, batch, response):
    seen=set()
    for r in task:
        key=tuple(r[c] for c in ['method','task_type','round','task'])
        if key in seen or r['valid'] not in ['0','1']:
            raise ValueError('Duplicate task record or invalid status')
        seen.add(key)
    ids=[r['case_id'] for r in paired]
    if len(ids)!=len(set(ids)):
        raise ValueError('Duplicate paired-output case_id')
    seen=set()
    for r in response:
        key=(finite(r['depth_mm']),finite(r['flow_mL_min']))
        if key in seen:
            raise ValueError('Duplicate depth/flow operating point')
        seen.add(key)
        q=key[1];p=finite(r['pressure_kPa']);v=finite(r['voltage_V'])
        power=finite(r['single_loop_hydraulic_W'])
        if q<=0 or p<0 or key[0]<=0:
            raise ValueError('Invalid flow, pressure or depth')
        if not math.isclose(power,q*p/60000,rel_tol=1e-9,abs_tol=1e-12):
            raise ValueError('Hydraulic power differs from Q*delta_p in SI units')
        score=(v-.98)/.08-.22*math.log1p(p)
        if not math.isclose(finite(r['illustrative_score']),score,rel_tol=1e-9,abs_tol=1e-12):
            raise ValueError('Illustrative score differs from the stated definition')
    if not seen or len(seen)!=len({q[0] for q in seen})*len({q[1] for q in seen}):
        raise ValueError('Response grid is incomplete')
    seen=set()
    for r in batch:
        key=(r['submitted'],r['round'])
        stages=[int(r[k]) for k in ['submitted','generated','configured','solved','valid']]
        if key in seen or any(v<0 for v in stages) or stages!=sorted(stages,reverse=True):
            raise ValueError('Duplicate batch or inconsistent stage counts')
        seen.add(key)

def compute_metrics(data_dir):
    d=Path(data_dir)
    task=read_csv(d/'task_outcomes_v4.csv');paired=read_csv(d/'paired_outputs_v4.csv')
    batch=read_csv(d/'batch_rounds_v4.csv');response=read_csv(d/'battery_response_v4.csv')
    time=read_csv(d/'time_assumptions_v4.csv');errors=read_csv(d/'failure_categories.csv')
    validate_data(task,paired,batch,response)
    methods={}
    for name in sorted({r['method'] for r in task}):
        rows=[r for r in task if r['method']==name]
        methods[name]={'n':len(rows),'valid':sum(int(r['valid']) for r in rows),'final_valid_pct':100*st.mean(int(r['valid']) for r in rows)}
    batch_summary={}
    for n in sorted({int(r['submitted']) for r in batch}):
        rates=[100*int(r['valid'])/n for r in batch if int(r['submitted'])==n]
        batch_summary[str(n)]={'rounds':len(rates),'mean_valid_pct':st.mean(rates),'between_round_sd_pct':st.stdev(rates)}
    costs={r['method']:finite(r['preparation_min'])+96*(finite(r['active_min_per_case'])+finite(r['review_min_per_case'])) for r in time}
    t={r['method']:r for r in time}
    gui=t['GUI'];agent=t['Agent']
    intersection=(finite(agent['preparation_min'])-finite(gui['preparation_min']))/(finite(gui['active_min_per_case'])+finite(gui['review_min_per_case'])-finite(agent['active_min_per_case'])-finite(agent['review_min_per_case']))
    return {'scope':'descriptive final-state statistics; internal paired outputs; assumed human-time costs; CSV postprocessing',
            'completion':methods,'paired_voltage':paired_metrics(paired,'voltage_V'),'paired_pressure':paired_metrics(paired,'pressure_kPa'),
            'batch':batch_summary,'batch_submitted':sum(int(r['submitted']) for r in batch),
            'batch_final_invalid':sum(int(r['submitted'])-int(r['valid']) for r in batch),
            'separate_error_count':sum(int(r['count']) for r in errors),
            'human_time_at_96_tasks_min':costs,'gui_agent_break_even_tasks':intersection,
            'response':{'n':len(response),'depths':len({r['depth_mm'] for r in response}),'flows':len({r['flow_mL_min'] for r in response}),
            'voltage_range_V':[min(finite(r['voltage_V']) for r in response),max(finite(r['voltage_V']) for r in response)],
            'pressure_range_kPa':[min(finite(r['pressure_kPa']) for r in response),max(finite(r['pressure_kPa']) for r in response)]}}
