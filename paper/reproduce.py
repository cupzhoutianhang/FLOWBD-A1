"""Reproduce the manuscript's descriptive statistics and Figures 3–7."""
import argparse
import hashlib
import json
import platform
from pathlib import Path
from scripts.metrics import compute_metrics, verify_manifest

ROOT = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, default=ROOT/'data')
    parser.add_argument('--output-dir', type=Path, default=ROOT/'output')
    parser.add_argument('--dpi', type=int, default=300)
    parser.add_argument('--metrics-only', action='store_true')
    args = parser.parse_args()
    if args.dpi <= 0:
        parser.error('--dpi must be positive')
    if args.data_dir.resolve() == (ROOT/'data').resolve():
        verify_manifest(ROOT)
    summary = compute_metrics(args.data_dir)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir/'metrics.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    environment = {'python': platform.python_version(), 'mode': 'existing_csv_postprocessing', 'new_comsol_solutions': 0}
    if not args.metrics_only:
        import numpy, pandas, matplotlib
        from scripts.plot_tasks import render as render_tasks
        from scripts.plot_outputs import render as render_outputs
        render_tasks(args.data_dir, args.output_dir, args.dpi)
        render_outputs(args.data_dir, args.output_dir, args.dpi)
        environment.update({m.__name__: m.__version__ for m in [numpy,pandas,matplotlib]})
    environment['input_sha256'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(args.data_dir.glob('*.csv'))}
    (args.output_dir/'run_info.json').write_text(json.dumps(environment, indent=2)+'\n', encoding='utf-8')
    print(f'Reproduced statistics'+(' and Figures 3–7' if not args.metrics_only else '')+f' in {args.output_dir.resolve()}')
    print('COMSOL was not invoked; inputs were the supplied CSV records.')

if __name__ == '__main__':
    main()
