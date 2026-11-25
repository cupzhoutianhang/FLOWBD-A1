"""Archive loading with explicit column mapping; identifiers never become features."""
from pathlib import Path
import numpy as np
import pandas as pd

FEATURES=['depth_mm','utilization']
SOURCE_COLUMNS=['channel_depth','Carbon cloth utilization rate','pump_base_voltage_efficiency']

def load_archive(path,shuffle=True):
    frame=pd.read_csv(Path(path),encoding='utf-8-sig')
    if frame.columns.tolist()!=SOURCE_COLUMNS:raise ValueError('Unexpected archive columns')
    if len(frame)<2 or not np.isfinite(frame.to_numpy(float)).all():raise ValueError('At least two finite source records required')
    frame.columns=FEATURES+['efficiency_pct']
    frame.insert(0,'record_id',np.arange(1,len(frame)+1))
    if shuffle:frame=frame.sample(frac=1,random_state=20261110).reset_index(drop=True)
    return frame

class ArchivedEvaluator:
    """Expose only selected stored responses, with complete query provenance."""
    def __init__(self,pool):self._pool=pool.reset_index(drop=True).copy();self.queries=[]
    def __call__(self,ids,features):
        from .engine import candidate_ids
        ids=candidate_ids(ids,len(self._pool))
        rows=self._pool.iloc[ids]
        np.testing.assert_allclose(features,rows[FEATURES].to_numpy(),atol=0,rtol=0)
        for i,r in zip(ids,rows.itertuples()):self.queries.append({'evaluation_number':len(self.queries)+1,'candidate_index':i,'record_id':int(r.record_id),'depth_mm':r.depth_mm,'utilization':r.utilization,'efficiency_pct':r.efficiency_pct})
        return rows.efficiency_pct.to_numpy().copy()
