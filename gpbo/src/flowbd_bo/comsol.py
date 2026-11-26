"""Configured MPh evaluator. No simulator-generated result is bundled or claimed."""
from pathlib import Path
import json,hashlib,time
import numpy as np
from .engine import candidate_ids,positive_integer

OUTPUT_UNITS={'discharge_v':'V','charge_v':'V','current_a':'A','pumping_w':'W'}

def pump_inclusive_efficiency(discharge_v,charge_v,current_a,pumping_w):
    a=np.asarray([discharge_v,charge_v,current_a,pumping_w],float)
    if not np.isfinite(a).all() or current_a<=0 or pumping_w<0:raise ValueError('Finite scalars, positive current and nonnegative pumping power required')
    denominator=charge_v*current_a+pumping_w
    if denominator<=0:raise ValueError('Nonpositive charging input power')
    return float(100*(discharge_v*current_a-pumping_w)/denominator)

def validate_configuration(table,config,base_dir='.'):
    """Validate before importing MPh or starting a licensed solver."""
    config=json.loads(json.dumps(config))
    text=json.dumps(config)
    if 'REPLACE_' in text:raise ValueError('Replace all project-specific configuration placeholders first')
    model=Path(config['model_path']).expanduser()
    if not model.is_absolute():model=Path(base_dir)/model
    if not model.is_file():raise FileNotFoundError(model)
    config['model_path']=str(model.resolve())
    config['cores']=positive_integer(config.get('cores',1),'cores')
    if len(table)<2 or table.columns.duplicated().any():raise ValueError('At least two candidates with unique column names required')
    params=config.get('parameters',{})
    if 'depth_mm' not in params:raise ValueError('Map the changing depth_mm descriptor to its actual model parameter')
    required=['depth_mm','utilization',*params]
    missing=set(required)-set(table.columns)
    if missing:raise ValueError('Missing geometry or feature columns: '+', '.join(sorted(missing)))
    if not np.isfinite(table[sorted(set(required))].to_numpy(float)).all():raise ValueError('Nonfinite geometry or feature values')
    names=[]
    for column,spec in params.items():
        if not spec.get('name') or not spec.get('unit'):raise ValueError('Each parameter needs its COMSOL name and unit')
        if column.endswith('_mm') and spec['unit']!='mm':
            raise ValueError(column+' contains millimetres and requires parameter unit mm')
        names.append(spec['name'])
        if column in ['depth_mm','width_mm','spacing_mm'] and (table[column]<=0).any():raise ValueError(column+' must be positive')
    if len(set(names))!=len(names):raise ValueError('COMSOL parameter names must be distinct')
    if set(config.get('expressions',{}))!=set(OUTPUT_UNITS):raise ValueError('Exactly four objective outputs must be configured')
    for key,unit in OUTPUT_UNITS.items():
        spec=config['expressions'][key]
        if not isinstance(spec,dict) or not spec.get('expression') or spec.get('unit')!=unit:
            raise ValueError(f'{key} needs an expression and explicit output unit {unit}')
    return config

class ComsolEvaluator:
    """Cache successful scalar evaluations by candidate and configuration fingerprint.

    Mocks may be injected for interface tests. Those tests do not validate COMSOL
    physics, convergence or a real .mph model.
    """
    def __init__(self,candidates,config,log_path,*,base_dir='.',client=None):
        self.table=candidates.reset_index(drop=True).copy()
        self.config=validate_configuration(self.table,config,base_dir)
        self.log=Path(log_path);self.log.parent.mkdir(parents=True,exist_ok=True)
        model_hash=hashlib.sha256(Path(self.config['model_path']).read_bytes()).hexdigest()
        self.fingerprint=hashlib.sha256((model_hash+json.dumps(self.config,sort_keys=True)).encode()).hexdigest()
        self.cache={}
        if self.log.exists():
            for line in self.log.read_text(encoding='utf-8').splitlines():
                r=json.loads(line)
                if r['fingerprint']!=self.fingerprint:raise ValueError('Existing log belongs to another model/configuration')
                if r['status']=='ok':self.cache[int(r['candidate_index'])]=r
        if client is None:
            import mph
            client=mph.start(cores=self.config['cores'])
        self.client=client;self.model=client.load(self.config['model_path'])

    def _append(self,row):
        with self.log.open('a',encoding='utf-8') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush()

    def __call__(self,ids,features):
        ids=candidate_ids(ids,len(self.table))
        np.testing.assert_allclose(features,self.table.iloc[ids][['depth_mm','utilization']],atol=0,rtol=0)
        values=[]
        for i in ids:
            row=self.table.iloc[i];parameters={key:float(row[key]) for key in self.config['parameters']}
            if i in self.cache:
                saved=self.cache[i]
                if saved['parameters']!=parameters:raise ValueError('Candidate geometry differs from the cached evaluation')
                values.append(saved['efficiency_pct']);continue
            start=time.perf_counter()
            record={'candidate_index':i,'parameters':parameters,'fingerprint':self.fingerprint}
            try:
                for column,spec in self.config['parameters'].items():
                    self.model.parameter(spec['name'],f'{parameters[column]:.14g}[{spec["unit"]}]')
                self.model.build();self.model.mesh();self.model.solve(self.config.get('study'))
                outputs={}
                for key,spec in self.config['expressions'].items():
                    kwargs={'unit':spec['unit']}
                    for opt in ['dataset','inner','outer']:
                        if spec.get(opt) is not None:kwargs[opt]=spec[opt]
                    arr=np.asarray(self.model.evaluate(spec['expression'],**kwargs),float).reshape(-1)
                    if arr.size!=1 or not np.isfinite(arr).all():raise ValueError(key+': expected one finite operating-point scalar')
                    outputs[key]=float(arr[0])
                value=pump_inclusive_efficiency(**outputs)
                record.update(status='ok',outputs=outputs,efficiency_pct=value,elapsed_seconds=time.perf_counter()-start)
                self._append(record);self.cache[i]=record;values.append(value)
            except Exception as exc:
                record.update(status='error',error_type=type(exc).__name__,error=str(exc),elapsed_seconds=time.perf_counter()-start)
                self._append(record)
                raise
        return values
