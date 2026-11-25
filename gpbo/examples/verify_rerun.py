"""Compare fresh runs with frozen results by within-run query order."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]

def main():
    generated=ROOT/'generated';reference=ROOT/'reference/results';results={};total=0
    for protocol in ['main','large_initialization','coordinate_means','without_record_400']:
        fresh=pd.read_csv(generated/protocol/'queries.csv')
        old=pd.read_csv(ROOT/'reference/audit/without_record400_queries.csv' if protocol=='without_record_400' else reference/'all_queries.csv')
        old=old[old.protocol==protocol].copy();keys=['protocol','seed','method']
        for frame in [fresh,old]:frame['query_order']=frame.groupby(keys).cumcount()
        order=keys+['query_order']
        fresh=fresh.sort_values(order).reset_index(drop=True);old=old.sort_values(order).reset_index(drop=True)
        pd.testing.assert_frame_equal(fresh[order+['batch']],old[order+['batch']])
        np.testing.assert_array_equal(fresh.candidate_index,old.candidate_index)
        np.testing.assert_allclose(fresh.revealed_efficiency_pct,old.revealed_efficiency_pct,atol=1e-12,rtol=0)
        new_metrics=pd.read_csv(generated/protocol/'metrics.csv')
        old_metrics=pd.read_csv(ROOT/'reference/audit/without_record400_metrics.csv' if protocol=='without_record_400' else reference/'per_run_metrics.csv')
        old_metrics=old_metrics[old_metrics.protocol==protocol]
        columns=['final_best_pct','final_regret_pp','evaluations_to_005pp','evaluations_to_exact_best','normalized_regret_area_pp']
        aa=new_metrics.sort_values(keys).reset_index(drop=True);bb=old_metrics.sort_values(keys).reset_index(drop=True)
        np.testing.assert_allclose(aa[columns],bb[columns],atol=1e-12,rtol=0,equal_nan=True)
        results[protocol]={'runs':len(aa),'queries':len(fresh),'all_candidate_choices_identical':True,
            'max_response_difference_pp':float(abs(fresh.revealed_efficiency_pct-old.revealed_efficiency_pct).max()),
            'max_regret_difference_pp':float(abs(aa.normalized_regret_area_pp-bb.normalized_regret_area_pp).max())}
        total+=len(fresh)
    aa=pd.read_csv(generated/'validation/grouped_oof_predictions.csv').sort_values(['model','record_id']).reset_index(drop=True)
    bb=pd.read_csv(reference/'grouped_oof_predictions.csv').sort_values(['model','record_id']).reset_index(drop=True)
    pd.testing.assert_frame_equal(aa[['model','record_id','fold']],bb[['model','record_id','fold']])
    np.testing.assert_allclose(aa.predicted_pct,bb.predicted_pct,atol=1e-12,rtol=0)
    shap_new=pd.read_csv(generated/'surrogate/exact_two_feature_shap.csv')
    shap_old=pd.read_csv(reference/'exact_two_feature_shap.csv')
    columns=['gp_prediction_pct','shap_depth_pp','shap_utilization_pp','baseline_pct']
    np.testing.assert_allclose(shap_new[columns],shap_old[columns],atol=1e-12,rtol=0)
    summary={'comparison':'protocol, seed, method and within-run query order; file-level method ordering is irrelevant',
        'protocols':results,'total_reproduced_query_rows':total,'retrained_predictions':len(aa),
        'max_prediction_difference_pp':float(abs(aa.predicted_pct-bb.predicted_pct).max()),
        'recomputed_feature_contributions':800,
        'max_feature_contribution_difference_pp':float(abs(shap_new[['shap_depth_pp','shap_utilization_pp']]-shap_old[['shap_depth_pp','shap_utilization_pp']]).to_numpy().max()),
        'new_COMSOL_solves':0}
    (generated/'rerun_verification.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
