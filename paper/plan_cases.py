"""Export researcher-specified cases as a pending manifest; does not solve COMSOL."""
import argparse
import csv
import itertools
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parent

def make_cases(config):
    axes=config['parameters']
    if not axes or any(not p['values'] or not p['unit'] for p in axes.values()):
        raise ValueError('Each parameter requires values and a unit')
    for name in axes:
        if not name.isidentifier():
            raise ValueError('Invalid model parameter name')
        if any(not math.isfinite(float(v)) for v in axes[name]['values']):
            raise ValueError('Non-finite parameter value')
    rows=[]
    for i,values in enumerate(itertools.product(*(p['values'] for p in axes.values())),1):
        row={'case_id':f'case_{i:04d}','status':'pending'}
        row.update({name:f'{float(value):.12g}[{axes[name]["unit"]}]' for name,value in zip(axes,values)})
        rows.append(row)
    if len({tuple(r[k] for k in axes) for r in rows})!=len(rows):
        raise ValueError('Duplicate parameter combinations')
    return rows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',type=Path,default=ROOT/'examples/three_cases.json')
    p.add_argument('--output',type=Path,default=ROOT/'output/cases.csv')
    a=p.parse_args()
    config=json.loads(a.config.read_text(encoding='utf-8'))
    model=(a.config.parent/config['template_model']).resolve()
    if not model.is_file():
        p.error(f'Missing model: {model}')
    rows=make_cases(config)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(f'Wrote {len(rows)} pending cases to {a.output.resolve()}; no model was solved.')

if __name__=='__main__':
    main()
