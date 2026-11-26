import copy,json,tempfile,unittest
from pathlib import Path
import numpy as np
import pandas as pd
from flowbd_bo.comsol import ComsolEvaluator,validate_configuration,pump_inclusive_efficiency

class Model:
    def __init__(self):self.calls=[];self.bad=None;self.solves=0
    def parameter(self,*a):self.calls.append(('parameter',*a))
    def build(self):self.calls.append(('build',))
    def mesh(self):self.calls.append(('mesh',))
    def solve(self,study):self.solves+=1
    def evaluate(self,expression,**kwargs):
        self.calls.append(('evaluate',expression,kwargs))
        if self.bad is not None:return self.bad
        return {'dis':1.,'charge':1.2,'current':10.,'pump':.2}[expression]
class Client:
    def __init__(self,model):self.model=model
    def load(self,path):return self.model

class ComsolInterfaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        (self.root/'test.mph').write_bytes(b'mock fixture only; not a physical COMSOL model')
        self.table=pd.DataFrame({'depth_mm':[1.,2.],'utilization':[.6,.7],'width_mm':[1.,2.],'spacing_mm':[2.,3.]})
        self.config={'model_path':'test.mph','parameters':{k:{'name':k,'unit':'mm'} for k in ['depth_mm','width_mm','spacing_mm']},'expressions':{k:{'expression':e,'unit':u} for k,e,u in [('discharge_v','dis','V'),('charge_v','charge','V'),('current_a','current','A'),('pumping_w','pump','W')]}}
    def tearDown(self):self.tmp.cleanup()
    def evaluator(self,model,table=None,config=None):return ComsolEvaluator(self.table if table is None else table,self.config if config is None else config,self.root/'log.jsonl',base_dir=self.root,client=Client(model))
    def test_explicit_units_geometry_and_cache(self):
        model=Model();ev=self.evaluator(model);x=self.table[['depth_mm','utilization']].to_numpy()
        val=ev([0],x[[0]])[0];self.assertAlmostEqual(val,100*9.8/12.2)
        self.assertEqual([a[2]['unit'] for a in model.calls if a[0]=='evaluate'],['V','V','A','W'])
        model2=Model();ev2=self.evaluator(model2);self.assertEqual(ev2([0],x[[0]])[0],val);self.assertEqual(model2.solves,0)
    def test_placeholder_rejected_before_solver_start(self):
        c=copy.deepcopy(self.config);c['model_path']='REPLACE_WITH_MODEL.mph'
        with self.assertRaises(ValueError):validate_configuration(self.table,c,self.root)
    def test_unmapped_depth_is_rejected(self):
        c=copy.deepcopy(self.config);del c['parameters']['depth_mm']
        with self.assertRaises(ValueError):validate_configuration(self.table,c,self.root)
    def test_wrong_unit_rejected(self):
        c=copy.deepcopy(self.config);c['expressions']['current_a']['unit']='A/m^2'
        with self.assertRaises(ValueError):validate_configuration(self.table,c,self.root)
    def test_millimetre_geometry_cannot_be_sent_as_metres(self):
        c=copy.deepcopy(self.config);c['parameters']['depth_mm']['unit']='m'
        with self.assertRaises(ValueError):validate_configuration(self.table,c,self.root)
    def test_nonscalar_or_nonfinite_is_logged_not_averaged(self):
        for bad in [np.array([1.,2.]),np.array([np.nan])]:
            model=Model();model.bad=bad;ev=self.evaluator(model)
            with self.assertRaises(ValueError):ev([0],self.table[['depth_mm','utilization']].to_numpy()[[0]])
            self.assertEqual(json.loads((self.root/'log.jsonl').read_text(encoding='utf-8').splitlines()[-1])['status'],'error')
            self.assertFalse(ev.cache)
    def test_cached_geometry_change_is_rejected(self):
        ev=self.evaluator(Model());x=self.table[['depth_mm','utilization']].to_numpy();ev([0],x[[0]])
        changed=self.table.copy();changed.loc[0,'width_mm']=9
        ev2=self.evaluator(Model(),changed)
        with self.assertRaises(ValueError):ev2([0],x[[0]])
    def test_model_change_is_rejected_on_resume(self):
        ev=self.evaluator(Model());ev([0],self.table[['depth_mm','utilization']].to_numpy()[[0]])
        (self.root/'test.mph').write_bytes(b'changed mock fixture')
        with self.assertRaises(ValueError):self.evaluator(Model())
    def test_resume_reads_non_ascii_solver_errors(self):
        class Failing(Model):
            def solve(self,study):raise RuntimeError('网格€')
        with self.assertRaises(RuntimeError):self.evaluator(Failing())([0],self.table[['depth_mm','utilization']].to_numpy()[[0]])
        ev=self.evaluator(Model())
        self.assertFalse(ev.cache)

if __name__=='__main__':unittest.main()
