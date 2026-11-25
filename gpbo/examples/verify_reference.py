"""Independently recompute published statistics and every stored query response."""
from pathlib import Path
import argparse,json,hashlib
import numpy as np
import pandas as pd
from flowbd_bo.data import load_archive,FEATURES
ROOT=Path(__file__).resolve().parents[1]

def verify():
    r=ROOT/'reference/results';a=ROOT/'reference/audit';raw=load_archive(ROOT/'data/raw/two_variables.csv',shuffle=False)
    pool=pd.read_csv(r/'candidate_pool_400.csv');grouped=pd.read_csv(r/'grouped_coordinates_329.csv')
    pd.testing.assert_frame_equal(pool.sort_values('record_id').reset_index(drop=True),raw)
    predictions=pd.read_csv(r/'grouped_oof_predictions.csv');summary=pd.read_csv(r/'validation_summary.csv').set_index('model')
    for model,g in predictions.groupby('model'):
        assert len(g)==400 and g.record_id.nunique()==400
        joined=g.merge(raw,on='record_id');np.testing.assert_allclose(joined.observed_pct,joined.efficiency_pct,atol=1e-12,rtol=0)
        err=g.observed_pct-g.predicted_pct
        rmse=np.sqrt(np.mean(err**2));r2=1-np.sum(err**2)/np.sum((g.observed_pct-g.observed_pct.mean())**2)
        np.testing.assert_allclose([rmse,r2,abs(err).mean()],summary.loc[model,['oof_rmse_pp','oof_r2','oof_mae_pp']].to_numpy(float),atol=1e-12,rtol=0)
        folds=joined.groupby(FEATURES).fold.nunique();assert folds.max()==1
    queries=pd.read_csv(r/'all_queries.csv');curves=pd.read_csv(r/'optimization_trajectories.csv');metrics=pd.read_csv(r/'per_run_metrics.csv')
    def check_queries(q,t,m,pools):
        n=0
        for key,z in q.groupby(['protocol','seed','method']):
            source=pools[key[0]];ids=z.candidate_index.to_numpy(int)
            assert len(ids)==len(set(ids));np.testing.assert_allclose(z.revealed_efficiency_pct,source.efficiency_pct.iloc[ids],atol=1e-12,rtol=0)
            b=z.groupby('batch');sizes=b.size().cumsum().to_numpy();best=b.revealed_efficiency_pct.max().cummax().to_numpy()
            trace=t[(t.protocol==key[0])&(t.seed==key[1])&(t.method==key[2])].sort_values('evaluations')
            np.testing.assert_array_equal(sizes,trace.evaluations);np.testing.assert_allclose(best,trace.best_efficiency_pct,atol=1e-12,rtol=0)
            area=np.sum((source.efficiency_pct.max()-best[:-1])*np.diff(sizes))/(sizes[-1]-sizes[0])
            observed=m[(m.protocol==key[0])&(m.seed==key[1])&(m.method==key[2])].iloc[0]
            np.testing.assert_allclose(area,observed.normalized_regret_area_pp,atol=1e-12,rtol=0)
            hit=[count for count,value in zip(sizes,best) if source.efficiency_pct.max()-value<=1e-10]
            assert (not hit and pd.isna(observed.evaluations_to_exact_best)) or (hit and hit[0]==observed.evaluations_to_exact_best)
            n+=1
        return n
    runs=check_queries(queries,curves,metrics,{'main':pool,'large_initialization':pool,'coordinate_means':grouped})
    extra_q=pd.read_csv(a/'without_record400_queries.csv');extra_t=pd.read_csv(a/'without_record400_trajectories.csv');extra_m=pd.read_csv(a/'without_record400_metrics.csv')
    runs+=check_queries(extra_q,extra_t,extra_m,{'without_record_400':pd.read_csv(a/'sensitivity_pool_without_record_400.csv')})
    # Recompute all summary rows and paired-seed bootstrap intervals, not plotting constants.
    agg=pd.read_csv(r/'optimization_summary.csv').set_index(['protocol','method'])
    for key,z in metrics.groupby(['protocol','method']):
        saved=agg.loc[key]
        np.testing.assert_allclose([z.normalized_regret_area_pp.median(),z.evaluations_to_exact_best.notna().mean(),z.evaluations_to_005pp.notna().mean()],
          [saved.median_regret_area_pp,saved.success_exact_best,saved.success_within_005pp],atol=1e-12,rtol=0)
    paired=pd.read_csv(r/'paired_effects.csv').set_index(['protocol','method']);rng=np.random.default_rng(20261110)
    for protocol,z in metrics.groupby('protocol'):
        pivot=z.pivot(index='seed',columns='method',values='normalized_regret_area_pp')
        for method in ['GP-AL','GP-greedy','GP-EI','GP-UCB']:
            diff=(pivot['Random']-pivot[method]).to_numpy()
            draws=np.median(rng.choice(diff,size=(10000,len(diff)),replace=True),axis=1)
            expected=paired.loc[(protocol,method)]
            np.testing.assert_allclose([np.median(diff),np.quantile(draws,.025),np.quantile(draws,.975)],
              [expected.median_paired_random_minus_method_auc_pp,expected.bootstrap_95_low,expected.bootstrap_95_high],atol=1e-12,rtol=0)
    from scipy.stats import norm
    gp=predictions[predictions.model=='GP']
    for z in pd.read_csv(r/'gp_interval_calibration.csv').itertuples():
        coverage=np.mean(abs(gp.observed_pct-gp.predicted_pct)<=norm.ppf((1+z.nominal_coverage)/2)*gp.predictive_std_pp)
        np.testing.assert_allclose(coverage,z.empirical_coverage,atol=1e-12,rtol=0)
    cumulative=pd.read_csv(ROOT/'data/raw/cumulative_efficiencies.tsv',sep='\t',encoding='gbk')
    last=cumulative[cumulative.iloc[:,0]==cumulative.iloc[:,0].max()].iloc[:,1]
    np.testing.assert_allclose(np.sort(last),np.sort(raw.efficiency_pct),atol=1e-12,rtol=0)
    shap=pd.read_csv(r/'exact_two_feature_shap.csv');add=abs(shap.baseline_pct+shap.shap_depth_pp+shap.shap_utilization_pp-shap.gp_prediction_pct).max();assert add<1e-10
    sizes=raw.groupby(FEATURES).size()
    result={'records':len(raw),'exact_descriptor_pairs':len(sizes),'duplicated_pairs':int((sizes>1).sum()),'records_at_duplicated_pairs':int(sizes[sizes>1].sum()),
      'model_scores_recomputed':len(summary),'held_out_predictions_checked':len(predictions),'optimizer_runs_checked':runs,'query_responses_checked':len(queries)+len(extra_q),'paired_bootstrap_intervals_checked':len(paired),'optimization_summary_rows_checked':len(agg),'SHAP_max_additivity_error_pp':float(add),
      'source_sha256':hashlib.sha256((ROOT/'data/raw/two_variables.csv').read_bytes()).hexdigest(),'verification_scope':'stored numerical consistency; not independent validation of source COMSOL physics','new_COMSOL_solves':0}
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=ROOT/'generated/reference_verification.json');args=p.parse_args()
    result=verify();args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
