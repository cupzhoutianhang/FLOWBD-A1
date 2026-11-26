"""Configure a real COMSOL campaign; --check-config never launches the solver."""
from pathlib import Path
import argparse,json
import numpy as np
import pandas as pd
from flowbd_bo.engine import PoolOptimizer,positive_integer
from flowbd_bo.comsol import validate_configuration,ComsolEvaluator

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidates',type=Path);p.add_argument('config',type=Path);p.add_argument('--check-config',action='store_true')
    p.add_argument('--output',type=Path,default=Path('generated/online'));p.add_argument('--initial',type=int,default=20)
    p.add_argument('--batch',type=int,default=5);p.add_argument('--budget',type=int,default=120);p.add_argument('--seed',type=int,default=0);p.add_argument('--resume',action='store_true')
    a=p.parse_args();table=pd.read_csv(a.candidates);config=json.loads(a.config.read_text(encoding='utf-8'))
    try:config=validate_configuration(table,config,a.config.parent)
    except (ValueError,KeyError,FileNotFoundError) as exc:p.error(str(exc))
    budget=positive_integer(a.budget,'budget');batch=positive_integer(a.batch,'batch')
    if not 2<=a.initial<=min(budget,len(table)):p.error('Require 2 <= initial <= min(budget, candidates)')
    if a.check_config:print('Configuration and candidate scalars are valid; COMSOL was not started.');return
    a.output.mkdir(parents=True,exist_ok=True);state=a.output/'optimizer_state.json'
    if state.exists() and not a.resume:p.error('State already exists; use --resume or a new output directory')
    x=table[['depth_mm','utilization']].to_numpy(float)
    if a.resume:
        opt=PoolOptimizer.load(state);np.testing.assert_array_equal(opt.x_raw,x)
        if opt.seed!=a.seed or opt.method!='GP-EI':p.error('Resume seed and method must match the checkpoint')
    else:opt=PoolOptimizer(x,'GP-EI',seed=a.seed)
    if len(opt.observed)+len(opt.pending)>min(budget,len(x)):p.error('Budget is smaller than completed plus pending evaluations')
    evaluator=ComsolEvaluator(table,config,a.output/'evaluations.jsonl')
    if not opt.observed and not opt.pending:
        ids=np.random.default_rng(a.seed).choice(len(x),a.initial,replace=False).tolist()
        opt.pending.update(ids);opt.save(state)
    while True:
        if opt.pending:
            ids=sorted(opt.pending)
            # Successful rows from a partially completed batch are reused by the evaluator cache.
            values=evaluator(ids,x[ids]);opt.tell(ids,values);opt.save(state)
        if len(opt.observed)>=min(budget,len(x)):break
        opt.ask(min(batch,budget-len(opt.observed)));opt.save(state)
    print(json.dumps({'mode':'online COMSOL','evaluations':len(opt.observed),'best_efficiency_pct':max(opt.observed.values())},indent=2))

if __name__=='__main__':main()
