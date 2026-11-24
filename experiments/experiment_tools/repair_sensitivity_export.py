"""Repeat complete affected blocks; preserve corrupt exports and compare unaffected scientific bytes."""
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import time
import zipfile
from run_experiments import run_block, run_identity, configurations, file_sha256, write_json, verify_release


def durable(path,data):
    with path.open('wb') as f:
        assert f.write(data)==len(data)
        f.flush(); os.fsync(f.fileno())
    assert file_sha256(path)==hashlib.sha256(data).hexdigest()


def main(root,repair):
    verify_release()
    assert not (root/'repair_manifest.json').exists()
    design=json.loads((root/'design.json').read_text())
    corrupt=[]
    for p in sorted((root/'runs').glob('*.zip')):
        r=json.loads((root/'receipts'/(p.stem+'.json')).read_text())
        if file_sha256(p)!=r['zip_sha256']:
            corrupt.append(p.stem)
    assert len(corrupt)==12
    reps=sorted({int(x.split('_r')[1]) for x in corrupt})
    repair.mkdir()
    for name in ['runs','receipts','initial_inputs']:
        (repair/name).mkdir()
    evidence=root/'repair_evidence'
    (evidence/'corrupt_archives').mkdir(parents=True)
    (evidence/'original_metadata').mkdir()
    durable(evidence/'initial_analysis_failure.log',(root.parent/'sensitivity_analysis.log').read_bytes())
    durable(evidence/'initial_archive_diagnostics.json',(root.parent/'sensitivity_archive_first_read_diagnostics.json').read_bytes())
    started=time.monotonic()
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures={pool.submit(run_block,'sensitivity',rep,str(repair)):rep for rep in reps}
        for f in as_completed(futures):
            result=f.result()
            print(json.dumps({'repeated_block':futures[f],'runs':result['completed_runs']}),flush=True)
    records=[]
    for rep in reps:
        oldinput=json.loads((root/'initial_inputs'/f'r{rep}'/'input_manifest.json').read_text())
        newinput=json.loads((repair/'initial_inputs'/f'r{rep}'/'input_manifest.json').read_text())
        assert oldinput==newinput
        for c in configurations('sensitivity',rep):
            name=run_identity(c)['run_id']
            oldpath=root/'runs'/(name+'.zip'); newpath=repair/'runs'/(name+'.zip')
            oldreceipt=json.loads((root/'receipts'/(name+'.json')).read_text())
            newreceipt=json.loads((repair/'receipts'/(name+'.json')).read_text())
            assert oldreceipt['configuration_sha256']==newreceipt['configuration_sha256']
            assert oldreceipt['code_sha256']==newreceipt['code_sha256']
            assert oldreceipt['input_fingerprints']==newreceipt['input_fingerprints']
            assert oldreceipt['audit']==newreceipt['audit']
            assert file_sha256(newpath)==newreceipt['zip_sha256']
            oldmeta={'receipt':oldreceipt,'observed_zip_sha256':file_sha256(oldpath)}
            with zipfile.ZipFile(newpath) as znew:
                assert znew.testzip() is None
                if name in corrupt:
                    durable(evidence/'corrupt_archives'/(name+'.zip.bad'),oldpath.read_bytes())
                else:
                    assert oldmeta['observed_zip_sha256']==oldreceipt['zip_sha256']
                    with zipfile.ZipFile(oldpath) as zold:
                        assert set(zold.namelist())==set(znew.namelist())
                        oldmeta['manifest']=json.loads(zold.read(name+'/manifest.json'))
                        for member in zold.namelist():
                            if Path(member).name not in {'manifest.json','runs.csv'}:
                                assert zold.read(member)==znew.read(member),(name,member)
            write_json(evidence/'original_metadata'/(name+'.json'),oldmeta)
            records.append({'run_id':name,'was_corrupt':name in corrupt,
                'old_expected_zip_sha256':oldreceipt['zip_sha256'],
                'old_observed_zip_sha256':oldmeta['observed_zip_sha256'],
                'new_zip_sha256':newreceipt['zip_sha256'],
                'all_scientific_members_equal':None if name in corrupt else True,
                'original_runtime_audit_equal':True})
    # Publish only after every repeated block passes comparison.
    for record in records:
        name=record['run_id']
        durable(root/'runs'/(name+'.zip'),(repair/'runs'/(name+'.zip')).read_bytes())
        durable(root/'receipts'/(name+'.json'),(repair/'receipts'/(name+'.json')).read_bytes())
    write_json(root/'repair_manifest.json',{'status':'completed','reason':'12 archives lacked a central directory and failed their recorded SHA-256',
        'cause':'not established; serialization changed to close and verify in memory before one flushed/fsynced publication',
        'original_runner_sha256':design['runner_sha256'],
        'replacement_runner_sha256':file_sha256(Path(__file__).parent/'run_experiments.py'),
        'replacement_runner_version':'1.1','model_code_sha256':design['model_code_sha256'],
        'repeated_blocks':reps,'repeated_runs':len(records),'original_corrupt_runs':corrupt,
        'scientific_byte_equal_intact_runs':sum(not r['was_corrupt'] for r in records),
        'elapsed_seconds':time.monotonic()-started,'finished_utc':datetime.now(timezone.utc).isoformat(),
        'repair_script_sha256':file_sha256(Path(__file__)),'records':records})
    print(json.dumps({'status':'completed','repeated_runs':len(records),'corrupt_exports_preserved':len(corrupt)}),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('repair',type=Path)
    a=p.parse_args();main(a.root.resolve(),a.repair.resolve())
