"""Reproduce the descriptive GP, exact two-feature attribution and Figure 1 selections."""
from pathlib import Path
import json
import numpy as np
from threadpoolctl import threadpool_limits
from unittest.mock import patch
from flowbd_bo import engine
from flowbd_bo.data import FEATURES,load_archive

ROOT=Path(__file__).resolve().parents[1]

def main():
    out=ROOT/'generated/surrogate';out.mkdir(parents=True,exist_ok=True)
    raw=load_archive(ROOT/'data/raw/two_variables.csv',shuffle=False)
    x=raw[FEATURES].to_numpy();y=raw.efficiency_pct.to_numpy()
    with threadpool_limits(limits=1):
        model=engine.PoolOptimizer(x,seed=20261110)
        model.tell(range(len(x)),y);model.fit()
        background=x[np.random.default_rng(20261110).choice(len(x),100,replace=False)]
        baseline=float(model.predict(background)[0].mean());full=model.predict(x)[0]
        vd=[];vu=[]
        for point in x:
            depth=background.copy();depth[:,0]=point[0]
            utilization=background.copy();utilization[:,1]=point[1]
            vd.append(model.predict(depth)[0].mean())
            vu.append(model.predict(utilization)[0].mean())
        vd=np.asarray(vd);vu=np.asarray(vu)
        phi_depth=.5*(vd-baseline+full-vu)
        phi_utilization=.5*(vu-baseline+full-vd)
        result=raw.copy();result['gp_prediction_pct']=full
        result['shap_depth_pp']=phi_depth;result['shap_utilization_pp']=phi_utilization
        result['baseline_pct']=baseline
        result.to_csv(out/'exact_two_feature_shap.csv',index=False)
        np.save(out/'shap_background.npy',background)
        pool=load_archive(ROOT/'data/raw/two_variables.csv')
        xx=pool[FEATURES].to_numpy();yy=pool.efficiency_pct.to_numpy()
        initial=np.random.default_rng(30000).choice(len(pool),20,replace=False)
        choices={}
        for method in ['GP-EI','GP-AL']:
            optimizer=engine.PoolOptimizer(xx,method,seed=0)
            optimizer.tell(initial,yy[initial]);index=optimizer.ask(1)[0]
            choices[method]=int(pool.record_id.iloc[index])
        events=[];optimizer=engine.PoolOptimizer(xx,'GP-EI',seed=0)
        optimizer.tell(initial,yy[initial]);original_fit=engine.fit_gp
        def record_fit(*args,**kwargs):
            events.append({'adaptive_batch':len(events)+1,
                'observations_before_ask':len(optimizer.observed),
                'kernel_optimized':bool(kwargs['optimize'])})
            return original_fit(*args,**kwargs)
        with patch.object(engine,'fit_gp',side_effect=record_fit):
            while len(optimizer.observed)<120:
                ids=optimizer.ask(5);optimizer.tell(ids,yy[ids])
        assert [r['adaptive_batch'] for r in events if r['kernel_optimized']]==[1,5,9,13,17]
    error=float(np.max(np.abs(baseline+phi_depth+phi_utilization-full)))
    assert error<1e-10
    summary={'purpose':'descriptive full-data model, separate from optimization',
        'full_data_kernel':str(model.kernel),
        'mean_absolute_depth_contribution_pp':float(np.mean(abs(phi_depth))),
        'mean_absolute_utilization_contribution_pp':float(np.mean(abs(phi_utilization))),
        'max_additivity_error_pp':error,'first_single_candidate_record_ids':choices,
        'kernel_optimization_schedule':events,'new_COMSOL_solves':0}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
