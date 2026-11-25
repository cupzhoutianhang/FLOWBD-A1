"""Rerun the ten-model, five-fold grouped validation from the source archive."""
from pathlib import Path
import argparse
from flowbd_bo.validation import validate_models
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=ROOT/'generated/validation');a=p.parse_args()
    validate_models(ROOT/'data/raw/two_variables.csv',a.output)
