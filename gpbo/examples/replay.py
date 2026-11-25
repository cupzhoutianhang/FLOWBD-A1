"""Run the actual 400-record example; no COMSOL installation is required."""
from pathlib import Path
import argparse,json
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from flowbd_bo.engine import METHODS,run_closed_loop
from flowbd_bo.data import FEATURES,load_archive,ArchivedEvaluator

ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--method',choices=METHODS,default='GP-EI');p.add_argument('--seed',type=int,default=0)
    p.add_argument('--initial',type=int,default=20);p.add_argument('--batch',type=int,default=5);p.add_argument('--budget',type=int,default=120)
    p.add_argument('--output',type=Path,default=ROOT/'generated/demo');p.add_argument('--plot',action='store_true')
    a=p.parse_args();pool=load_archive(ROOT/'data/raw/two_variables.csv')
    if not 2<=a.initial<=min(a.budget,len(pool)):p.error('Require 2 <= initial <= min(budget, pool size)')
    initial=np.random.default_rng(30000+a.seed).choice(len(pool),a.initial,replace=False)
    oracle=ArchivedEvaluator(pool)
    with threadpool_limits(limits=1):opt,history=run_closed_loop(pool[FEATURES].to_numpy(),initial,oracle,method=a.method,budget=a.budget,batch_size=a.batch,seed=a.seed)
    a.output.mkdir(parents=True,exist_ok=True)
    pd.DataFrame(oracle.queries).to_csv(a.output/'queries.csv',index=False)
    curve=pd.DataFrame(history);curve.to_json(a.output/'history.json',orient='records',indent=2)
    opt.save(a.output/'optimizer_state.json')
    # Pool maximum is accessed after selection for scoring, never supplied to ask().
    best=max(opt.observed.values());target=float(pool.efficiency_pct.max())
    summary={'mode':'unchanged archived-response replay','method':a.method,'seed':a.seed,'evaluations':len(opt.observed),
      'best_efficiency_pct':best,'pool_best_for_scoring_pct':target,'simple_regret_pp':target-best,'new_COMSOL_solves':0}
    (a.output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if a.plot:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig,ax=plt.subplots(figsize=(5,3));ax.step(curve.evaluation,curve.best,where='post',color='#4477AA')
        ax.set(xlabel='Revealed archive evaluations',ylabel='Best archived efficiency (%)');ax.spines[['top','right']].set_visible(False)
        fig.tight_layout();fig.savefig(a.output/'progress.pdf');fig.savefig(a.output/'progress.png',dpi=300);plt.close(fig)
    print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
