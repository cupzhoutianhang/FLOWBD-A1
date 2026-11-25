import numpy as np
import pandas as pd
from scipy.stats import norm
from sklearn.model_selection import GroupKFold
from sklearn.metrics import mean_squared_error,r2_score,mean_absolute_error
from sklearn.ensemble import GradientBoostingRegressor,RandomForestRegressor,AdaBoostRegressor
from sklearn.tree import DecisionTreeRegressor
from sklearn.neighbors import KNeighborsRegressor
from sklearn.linear_model import Ridge,Lasso,ElasticNet
from sklearn.svm import SVR
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from pathlib import Path
from .engine import fit_gp,posterior
from .data import load_archive,FEATURES

def validate_models(source,output):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    raw=load_archive(source,shuffle=False);x=raw[FEATURES].to_numpy();y=raw.efficiency_pct.to_numpy()
    _,groups=np.unique(x,axis=0,return_inverse=True)
    splitter=GroupKFold(n_splits=5,shuffle=True,random_state=20261110)
    estimators={
        'GB':lambda:GradientBoostingRegressor(n_estimators=200,learning_rate=.05,max_depth=2,random_state=0),
        'RF':lambda:RandomForestRegressor(n_estimators=200,min_samples_leaf=2,random_state=0,n_jobs=1),
        'AdaBoost':lambda:AdaBoostRegressor(n_estimators=150,learning_rate=.05,random_state=0),
        'DT':lambda:DecisionTreeRegressor(max_depth=8,min_samples_leaf=3,random_state=0),
        'SVR':lambda:make_pipeline(StandardScaler(),SVR(C=10,gamma='scale',epsilon=.1)),
        'kNN':lambda:make_pipeline(StandardScaler(),KNeighborsRegressor(5)),
        'Ridge':lambda:make_pipeline(StandardScaler(),Ridge(alpha=1.)),
        'Elastic net':lambda:make_pipeline(StandardScaler(),ElasticNet(alpha=.01,l1_ratio=.5,max_iter=10000)),
        'Lasso':lambda:make_pipeline(StandardScaler(),Lasso(alpha=.01,max_iter=10000)),
    }
    records=[];foldmetrics=[]
    with threadpool_limits(limits=1):
        for fold,(train,test) in enumerate(splitter.split(x,y,groups)):
            assert not set(groups[train]) & set(groups[test])
            lo=x[train].min(0);span=np.maximum(np.ptp(x[train],axis=0),1e-12)
            model,center,scale=fit_gp((x[train]-lo)/span,y[train],optimize=True,seed=fold)
            mu,std=posterior(model,center,scale,(x[test]-lo)/span)
            totalstd=np.sqrt(std**2+model.kernel_.k2.noise_level*scale**2)
            preds={'GP':mu}
            for name,builder in estimators.items():
                est=builder();est.fit(x[train],y[train]);preds[name]=est.predict(x[test])
            for name,pred in preds.items():
                foldmetrics.append({'fold':fold,'model':name,'rmse_pp':np.sqrt(mean_squared_error(y[test],pred)),
                                    'r2':r2_score(y[test],pred),'mae_pp':mean_absolute_error(y[test],pred)})
                for k,idx in enumerate(test):records.append({'record_id':int(raw.record_id.iloc[idx]),'fold':fold,'model':name,
                     'observed_pct':y[idx],'predicted_pct':pred[k],
                     'predictive_std_pp':totalstd[k] if name=='GP' else np.nan})
            print('Completed grouped validation fold',fold+1,flush=True)
    p=pd.DataFrame(records);p.to_csv(output/'grouped_oof_predictions.csv',index=False)
    pd.DataFrame(foldmetrics).to_csv(output/'validation_by_fold.csv',index=False)
    met=[]
    for name,g in p.groupby('model'):
        met.append({'model':name,'oof_rmse_pp':np.sqrt(mean_squared_error(g.observed_pct,g.predicted_pct)),
                    'oof_r2':r2_score(g.observed_pct,g.predicted_pct),'oof_mae_pp':mean_absolute_error(g.observed_pct,g.predicted_pct)})
    pd.DataFrame(met).to_csv(output/'validation_summary.csv',index=False)
    g=p[p.model=='GP'];cal=[]
    for nominal in [.5,.68,.8,.9,.95]:
        z=norm.ppf((1+nominal)/2)
        cal.append({'nominal_coverage':nominal,'empirical_coverage':float((abs(g.observed_pct-g.predicted_pct)<=z*g.predictive_std_pp).mean())})
    pd.DataFrame(cal).to_csv(output/'gp_interval_calibration.csv',index=False)
