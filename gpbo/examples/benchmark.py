"""Reproduce any paired protocol with the same hidden-response trial engine."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import argparse,json
import pandas as pd
from flowbd_bo.data import load_archive,FEATURES
from flowbd_bo.benchmark import trial
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--protocol',choices=['main','large_initialization','coordinate_means','without_record_400'],default='main')
    p.add_argument('--seeds',type=int);p.add_argument('--workers',type=int,default=1);p.add_argument('--output',type=Path)
    a=p.parse_args();pool=load_archive(ROOT/'data/raw/two_variables.csv',shuffle=False)
    n0,batch,budget,repeats=(100,20,300,20) if a.protocol=='large_initialization' else (20,5,120,40 if a.protocol=='main' else 20)
    if a.protocol=='coordinate_means':pool=pool.groupby(FEATURES,as_index=False).efficiency_pct.mean()
    if a.protocol=='without_record_400':pool=pool[pool.record_id!=400]
    pool=pool.sample(frac=1,random_state=20261110).reset_index(drop=True)
    # The original influence diagnostic deletes row 400 after the fixed main shuffle.
    if a.protocol=='without_record_400':pool=load_archive(ROOT/'data/raw/two_variables.csv').query('record_id!=400').reset_index(drop=True)
    repeats=a.seeds if a.seeds is not None else repeats
    if repeats<1 or a.workers<1:p.error('Positive seeds and worker counts required')
    jobs=[(a.protocol,seed,pool[FEATURES].to_numpy(),pool.efficiency_pct.to_numpy(),n0,batch,budget) for seed in range(repeats)]
    if a.workers==1:results=list(map(trial,jobs))
    else:
        with ProcessPoolExecutor(a.workers) as ex:results=list(ex.map(trial,jobs))
    curves=[];queries=[];metrics=[]
    for c,q,s in results:curves+=c;queries+=q;metrics+=s
    out=a.output or ROOT/'generated'/a.protocol;out.mkdir(parents=True,exist_ok=True)
    pool.to_csv(out/'candidate_pool.csv',index=False)
    pd.DataFrame(curves,columns=['protocol','seed','method','evaluations','best_efficiency_pct','simple_regret_pp']).to_csv(out/'trajectories.csv',index=False)
    pd.DataFrame(queries,columns=['protocol','seed','method','batch','candidate_index','revealed_efficiency_pct']).to_csv(out/'queries.csv',index=False)
    df=pd.DataFrame(metrics,columns=['protocol','seed','method','final_best_pct','final_regret_pp','evaluations_to_005pp','evaluations_to_exact_best','normalized_regret_area_pp','runtime_seconds'])
    df.to_csv(out/'metrics.csv',index=False)
    summary=df.groupby('method').agg(runs=('seed','size'),exact_recovery=('evaluations_to_exact_best',lambda x:x.notna().mean()),near_recovery=('evaluations_to_005pp',lambda x:x.notna().mean()),median_regret_area_pp=('normalized_regret_area_pp','median'))
    summary.to_csv(out/'summary.csv');print(summary.to_string())

if __name__=='__main__':main()
