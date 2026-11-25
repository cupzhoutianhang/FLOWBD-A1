"""Run the full numerical review and save real subprocess output and provenance."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,platform,subprocess,sys,time

ROOT=Path(__file__).resolve().parents[1]

def main():
    logs=ROOT/'review_logs';logs.mkdir(exist_ok=True)
    env=os.environ.copy();env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
    commands=[('unit_tests',['-m','unittest','discover','-s','tests','-v']),
        ('reference_verification',['examples/verify_reference.py']),
        ('ten_model_training',['examples/validate_models.py']),
        ('archive_example',['examples/replay.py','--method','GP-EI','--seed','0','--plot']),
        ('main_40_seeds',['examples/benchmark.py','--protocol','main','--seeds','40','--workers','3']),
        ('large_initialization',['examples/benchmark.py','--protocol','large_initialization','--seeds','20','--workers','3']),
        ('coordinate_means',['examples/benchmark.py','--protocol','coordinate_means','--seeds','20','--workers','3']),
        ('without_record_400',['examples/benchmark.py','--protocol','without_record_400','--seeds','20','--workers','3']),
        ('surrogate_analysis',['examples/analyze_surrogate.py']),
        ('rerun_comparison',['examples/verify_rerun.py'])]
    manifest={'python':platform.python_version(),'platform':platform.platform(),
        'clock':'host datetime in UTC; elapsed time from perf_counter',
        'execution':'actual local subprocesses; COMSOL unit checks use mocks',
        'new_COMSOL_solves':0,'commands':[]}
    for package in ['numpy','scipy','pandas','sklearn','matplotlib']:
        manifest.setdefault('package_versions',{})[package]=__import__(package).__version__
    for name,args in commands:
        started=datetime.now(timezone.utc).isoformat();timer=time.perf_counter()
        result=subprocess.run([sys.executable,*args],cwd=ROOT,env=env,capture_output=True,text=True)
        stdout=logs/(name+'.stdout.txt');stderr=logs/(name+'.stderr.txt')
        stdout.write_text(result.stdout,encoding='utf-8');stderr.write_text(result.stderr,encoding='utf-8')
        row={'name':name,'command':['python',*args],'started_utc':started,
            'ended_utc':datetime.now(timezone.utc).isoformat(),'elapsed_seconds':time.perf_counter()-timer,
            'exit_code':result.returncode,'stdout':stdout.name,'stderr':stderr.name,
            'stdout_sha256':hashlib.sha256(stdout.read_bytes()).hexdigest(),
            'stderr_sha256':hashlib.sha256(stderr.read_bytes()).hexdigest()}
        manifest['commands'].append(row)
        (logs/(name+'.execution.json')).write_text(json.dumps(row,indent=2)+'\n')
        (logs/'execution_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
        print(json.dumps({'task':name,'exit_code':result.returncode,'elapsed_seconds':row['elapsed_seconds']}),flush=True)
        if result.returncode:raise SystemExit(result.returncode)

if __name__=='__main__':main()
