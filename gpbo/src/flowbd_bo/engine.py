"""Gaussian-process Bayesian optimization with a finite-candidate ask/tell API.

Only feature coordinates enter the optimizer constructor. Objective values enter
through tell() after a candidate has been evaluated. This supports both archived
pool replay and a real external simulator implementing the evaluator interface.
"""
from __future__ import annotations
import json, warnings, operator, os, tempfile
from pathlib import Path
import numpy as np
from scipy.stats import norm
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel
from sklearn.exceptions import ConvergenceWarning

METHODS = ('Random','GP-AL','GP-greedy','GP-EI','GP-UCB')

def acquisition(mu, std, best, method, kappa=2.0, xi=0.01):
    """Maximization acquisitions. std is latent posterior uncertainty in y units."""
    if method=='GP-AL': return std.copy()
    if method=='GP-greedy': return mu.copy()
    if method=='GP-UCB': return mu+kappa*std
    if method=='GP-EI':
        improvement=mu-best-xi
        z=np.divide(improvement,std,out=np.zeros_like(mu),where=std>1e-12)
        return np.where(std>1e-12,improvement*norm.cdf(z)+std*norm.pdf(z),np.maximum(improvement,0))
    raise ValueError(method)

def fit_gp(x, y, previous_kernel=None, optimize=True, seed=0):
    y=np.asarray(y,float);center=float(y.mean());scale=max(float(y.std()),1e-8)
    if previous_kernel is None:
        kernel=ConstantKernel(1.,(.01,100.))*Matern(np.full(x.shape[1],.25),(.02,5.),nu=2.5)+WhiteKernel(.02,(1e-5,.5))
    else: kernel=previous_kernel
    model=GaussianProcessRegressor(kernel=kernel,alpha=1e-8,normalize_y=False,
        optimizer='fmin_l_bfgs_b' if optimize else None,n_restarts_optimizer=0,random_state=seed)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',ConvergenceWarning)
        model.fit(x,(y-center)/scale)
    return model,center,scale

def posterior(model,center,scale,x,covariance=False):
    if covariance:
        mu,cov=model.predict(x,return_cov=True)
        cov=np.asarray(cov);cov[np.diag_indices_from(cov)]-=model.kernel_.k2.noise_level
        cov=(cov+cov.T)*.5
        cov[np.diag_indices_from(cov)]=np.maximum(np.diag(cov),0)
        return center+scale*mu,cov*scale**2
    mu,std=model.predict(x,return_std=True)
    latent=np.maximum(std**2-model.kernel_.k2.noise_level,0)
    return center+scale*mu,scale*np.sqrt(latent)

def candidate_ids(values,n):
    result=[]
    for value in values:
        if isinstance(value,(bool,np.bool_)):raise ValueError('Candidate IDs must be integers')
        try:i=operator.index(value)
        except TypeError as exc:raise ValueError('Candidate IDs must be integers') from exc
        if not 0<=i<n:raise IndexError(i)
        result.append(i)
    if len(result)!=len(set(result)):raise ValueError('Duplicate candidate IDs')
    return result

def positive_integer(value,name):
    if isinstance(value,(bool,np.bool_)):raise ValueError(name+' must be a positive integer')
    try:value=operator.index(value)
    except TypeError as exc:raise ValueError(name+' must be a positive integer') from exc
    if value<1:raise ValueError(name+' must be a positive integer')
    return value

class PoolOptimizer:
    def __init__(self,features,method='GP-UCB',seed=0,kappa=2.,xi=.01):
        x=np.asarray(features,float)
        if x.ndim!=2 or x.shape[0]<2 or x.shape[1]<1 or not np.isfinite(x).all():raise ValueError('At least two finite candidate rows required')
        if not np.isfinite([kappa,xi]).all() or kappa<0 or xi<0:raise ValueError('Nonnegative finite kappa and xi required')
        if method not in METHODS:raise ValueError(method)
        self.x_raw=x.copy();self.low=x.min(0);self.span=np.maximum(np.ptp(x,axis=0),1e-12)
        self.x=(x-self.low)/self.span
        self.method=method;self.seed=int(seed);self.rng=np.random.default_rng(seed)
        self.kappa=kappa;self.xi=xi;self.observed={};self.pending=set();self.iteration=0
        self.model=None;self.center=None;self.scale=None;self.kernel=None

    def tell(self,ids,values):
        ids=candidate_ids(ids,len(self.x));values=list(map(float,values))
        if not ids:raise ValueError('At least one observation required')
        if len(ids)!=len(values):raise ValueError('Mismatched lengths')
        if len(set(ids))!=len(ids):raise ValueError('Duplicate observations in a batch')
        if self.pending and not set(ids).issubset(self.pending):
            raise ValueError('Responses must belong to the pending batch')
        for idx,y in zip(ids,values):
            if not 0<=idx<len(self.x):raise IndexError(idx)
            if idx in self.observed:raise ValueError('Candidate already evaluated')
            if not np.isfinite(y):raise ValueError('Nonfinite observation')
        for idx,y in zip(ids,values):self.observed[idx]=y;self.pending.discard(idx)
        self.model=None

    def fit(self):
        ids=np.array(list(self.observed),int);y=np.array(list(self.observed.values()))
        if len(ids)<2:raise ValueError('At least two observations required')
        self.model,self.center,self.scale=fit_gp(self.x[ids],y,self.kernel,
            optimize=self.kernel is None or self.iteration%4==0,seed=self.seed)
        self.kernel=self.model.kernel_

    def ask(self,batch_size=1):
        batch_size=positive_integer(batch_size,'batch_size')
        if self.pending:raise RuntimeError('Resolve the pending batch before asking again')
        candidates=np.array([i for i in range(len(self.x)) if i not in self.observed],int)
        if not len(candidates):return []
        size=min(batch_size,len(candidates))
        if self.method=='Random':
            chosen=self.rng.choice(candidates,size,replace=False).tolist()
        else:
            self.fit()
            mu,cov=posterior(self.model,self.center,self.scale,self.x[candidates],True)
            # Sequential mean-fantasy conditioning: no hidden outcomes enter
            # batch construction. This is a greedy batch approximation, not qEI.
            available=np.ones(len(candidates),bool);chosen=[]
            obsnoise=float(self.kernel.k2.noise_level*self.scale**2+1e-10)
            for _ in range(size):
                sd=np.sqrt(np.maximum(np.diag(cov),0))
                score=acquisition(mu,sd,max(self.observed.values()),self.method,self.kappa,self.xi)
                score[~available]=-np.inf
                hi=np.max(score);ties=np.flatnonzero(available & np.isclose(score,hi,rtol=1e-12,atol=1e-12))
                j=int(self.rng.choice(ties));chosen.append(int(candidates[j]));available[j]=False
                column=cov[:,j].copy();denom=max(float(cov[j,j]+obsnoise),1e-12)
                cov-=np.outer(column,column)/denom
        self.pending.update(chosen);self.iteration+=1
        return chosen

    def predict(self,features):
        if self.model is None:self.fit()
        x=(np.asarray(features,float)-self.low)/self.span
        return posterior(self.model,self.center,self.scale,x)

    def save(self,path):
        data={'features':self.x_raw.tolist(),'method':self.method,'seed':self.seed,
              'kappa':self.kappa,'xi':self.xi,'observed':self.observed,
              'pending':sorted(self.pending),'iteration':self.iteration,
              'kernel_theta':None if self.kernel is None else self.kernel.theta.tolist(),
              'rng_state':self.rng.bit_generator.state}
        target=Path(path);target.parent.mkdir(parents=True,exist_ok=True)
        temporary=None
        try:
            with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=target.parent,
                    prefix='.'+target.name+'.',suffix='.tmp',delete=False) as stream:
                temporary=Path(stream.name)
                json.dump(data,stream,allow_nan=False)
                stream.flush();os.fsync(stream.fileno())
            os.replace(temporary,target)
        finally:
            if temporary is not None:temporary.unlink(missing_ok=True)

    @classmethod
    def load(cls,path):
        data=json.loads(Path(path).read_text(encoding='utf-8'));o=cls(data['features'],data['method'],data['seed'],data['kappa'],data['xi'])
        o.observed={int(k):v for k,v in data['observed'].items()};o.pending=set(data['pending'])
        o.iteration=data['iteration'];o.rng.bit_generator.state=data['rng_state']
        if data.get('kernel_theta') is not None:
            k=ConstantKernel(1.,(.01,100.))*Matern(np.full(o.x.shape[1],.25),(.02,5.),nu=2.5)+WhiteKernel(.02,(1e-5,.5))
            o.kernel=k.clone_with_theta(np.array(data['kernel_theta']))
        return o

def run_closed_loop(features,initial_ids,evaluator,*,method='GP-UCB',budget=120,batch_size=5,seed=0):
    """evaluator(ids, feature_rows) returns one finite scalar per proposed ID."""
    opt=PoolOptimizer(features,method,seed)
    ids=candidate_ids(initial_ids,len(opt.x))
    budget=positive_integer(budget,'budget');batch_size=positive_integer(batch_size,'batch_size')
    if len(ids)<2 or budget<len(ids):raise ValueError('Budget must cover at least two distinct initial observations')
    opt.tell(ids,evaluator(ids,np.asarray(features)[ids]))
    history=[{'evaluation':len(ids),'best':max(opt.observed.values()),'ids':ids}]
    while len(opt.observed)<min(budget,len(features)):
        ids=opt.ask(min(batch_size,budget-len(opt.observed)))
        vals=evaluator(ids,np.asarray(features)[ids]);opt.tell(ids,vals)
        history.append({'evaluation':len(opt.observed),'best':max(opt.observed.values()),'ids':ids})
    return opt,history
