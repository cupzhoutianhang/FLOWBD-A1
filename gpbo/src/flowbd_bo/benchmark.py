from pathlib import Path
import time
import numpy as np
from threadpoolctl import threadpool_limits
from .engine import METHODS,PoolOptimizer
class ArchivedOracle:
    def __init__(self,y):self.__y=np.array(y,copy=True);self.calls=[]
    def __call__(self,ids,features):
        self.calls.extend(map(int,ids))
        return self.__y[np.asarray(ids,int)].copy()

def trial(job):
    protocol,seed,features,outcomes,n0,batch,budget=job
    with threadpool_limits(limits=1):
        rng=np.random.default_rng(30000+seed)
        initial=rng.choice(len(features),n0,replace=False)
        curves=[];queries=[];summaries=[]
        fullbest=float(np.max(outcomes)) # scoring only; never passed to optimizer
        for method in METHODS:
            start=time.perf_counter();oracle=ArchivedOracle(outcomes)
            opt=PoolOptimizer(features,method,seed=seed)
            opt.tell(initial,oracle(initial,np.asarray(features)[initial]))
            history=[(n0,max(opt.observed.values()))]
            for pos,i in enumerate(initial):
                queries.append((protocol,seed,method,0,int(i),float(outcomes[i])))
            for step in range((budget-n0+batch-1)//batch):
                ids=opt.ask(min(batch,budget-len(opt.observed)))
                if not ids:break
                observed=oracle(ids,np.asarray(features)[ids]);opt.tell(ids,observed)
                for i,y in zip(ids,observed):queries.append((protocol,seed,method,step+1,i,float(y)))
                history.append((len(opt.observed),max(opt.observed.values())))
            assert len(oracle.calls)==len(set(oracle.calls))==budget
            for n,best in history:curves.append((protocol,seed,method,n,best,fullbest-best))
            reached=[n for n,best in history if fullbest-best<=.05+1e-12]
            exact=[n for n,best in history if fullbest-best<=1e-10]
            summaries.append((protocol,seed,method,history[-1][1],fullbest-history[-1][1],
                reached[0] if reached else np.nan,exact[0] if exact else np.nan,
                float(np.sum(np.diff([n for n,b in history])*np.array([fullbest-b for n,b in history[:-1]]))/(budget-n0)),
                time.perf_counter()-start))
    return curves,queries,summaries

