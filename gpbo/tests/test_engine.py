import unittest,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from unittest.mock import patch
from flowbd_bo.engine import PoolOptimizer,acquisition,run_closed_loop
from flowbd_bo.comsol import pump_inclusive_efficiency

class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.x=np.column_stack([np.linspace(0,1,30),np.sin(np.linspace(0,2,30))])
        self.y=np.cos(self.x[:,0]*4)
    def test_unobserved_values_cannot_affect_ask(self):
        a=PoolOptimizer(self.x,seed=4);b=PoolOptimizer(self.x,seed=4)
        initial=[0,10,20];altered=self.y.copy();altered[1:10]=10000
        a.tell(initial,self.y[initial]);b.tell(initial,altered[initial])
        self.assertEqual(a.ask(4),b.ask(4))
    def test_invalid_tell_is_atomic_and_pending_is_enforced(self):
        a=PoolOptimizer(self.x,seed=3);a.tell([0,10,20],self.y[[0,10,20]])
        ids=a.ask(2)
        with self.assertRaises(RuntimeError):a.ask(1)
        with self.assertRaises(ValueError):a.tell(ids,[1,np.nan])
        self.assertEqual(len(a.observed),3)
        a.tell(ids,self.y[ids]);self.assertFalse(a.pending)
    def test_no_repeated_evaluations_and_exact_budget(self):
        calls=[]
        def evaluator(ids,x):calls.extend(ids);return self.y[ids]
        a,h=run_closed_loop(self.x,[0,10,20],evaluator,budget=14,batch_size=4,seed=2)
        self.assertEqual(len(calls),14);self.assertEqual(len(set(calls)),14);self.assertEqual(h[-1]['evaluation'],14)
    def test_resume_reproduces_next_batch(self):
        a=PoolOptimizer(self.x,seed=9);a.tell([0,10,20],self.y[[0,10,20]])
        ids=a.ask(2);a.tell(ids,self.y[ids])
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'state.json';a.save(path);b=PoolOptimizer.load(path)
            self.assertEqual(a.ask(3),b.ask(3))
    def test_unrequested_response_cannot_bypass_pending_batch(self):
        a=PoolOptimizer(self.x,seed=3);a.tell([0,10,20],self.y[[0,10,20]])
        pending=a.ask(2)
        other=next(i for i in range(len(self.x)) if i not in set(pending)|set(a.observed))
        before=dict(a.observed)
        with self.assertRaises(ValueError):a.tell([other],[self.y[other]])
        self.assertEqual(a.observed,before);self.assertEqual(a.pending,set(pending))
        a.tell(pending[:1],self.y[pending[:1]])
        self.assertEqual(a.pending,set(pending[1:]))
    def test_failed_checkpoint_replace_preserves_previous_state(self):
        a=PoolOptimizer(self.x,seed=9);a.tell([0,10,20],self.y[[0,10,20]])
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'state.json';a.save(path);previous=path.read_bytes()
            a.ask(2)
            with patch('flowbd_bo.engine.os.replace',side_effect=OSError('interrupted replacement')):
                with self.assertRaises(OSError):a.save(path)
            self.assertEqual(path.read_bytes(),previous)
            self.assertEqual(list(Path(directory).glob('*.tmp')),[])
            recovered=PoolOptimizer.load(path)
            self.assertEqual(len(recovered.observed),3);self.assertFalse(recovered.pending)
    def test_acquisition_and_power_units(self):
        score=acquisition(np.array([2.,0.]),np.zeros(2),1.,'GP-EI',xi=0)
        np.testing.assert_allclose(score,[1,0])
        self.assertAlmostEqual(pump_inclusive_efficiency(1,1.2,10,.2),100*9.8/12.2)
        with self.assertRaises(ValueError):pump_inclusive_efficiency(1,1.2,-1,.2)

class PreflightTests(unittest.TestCase):
    def test_invalid_initial_ids_never_call_evaluator(self):
        calls=[]
        def evaluator(ids,x):calls.append(ids);return [1.]*len(ids)
        for ids in [[0,0],[0,1.5],[0,99],[0]]:
            with self.assertRaises((ValueError,IndexError)):
                run_closed_loop(np.array([[1.,.5],[2.,.6],[3.,.7]]),ids,evaluator,budget=3)
        self.assertFalse(calls)
    def test_invalid_batch_and_empty_pool_are_rejected(self):
        with self.assertRaises(ValueError):PoolOptimizer(np.empty((0,2)))
        a=PoolOptimizer(np.array([[1.,.5],[2.,.6],[3.,.7]]));a.tell([0,1],[1.,2.])
        with self.assertRaises(ValueError):a.ask(1.5)
        with self.assertRaises(ValueError):a.tell([2.5],[3.])

if __name__=='__main__':unittest.main()

