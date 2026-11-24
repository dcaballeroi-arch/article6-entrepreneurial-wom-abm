"""Verify design equivalence, original export parity, resume and archive provenance."""
from pathlib import Path
import csv
import io
import json
import tempfile
import zipfile
import hashlib
from dataclasses import replace
from run_experiments import *
from article6.m5_batch import BatchConfiguration


def main():
    checks = []
    assert verify_release() == 66
    checks.append('All 66 frozen release files and exact runtime versions match')
    canonical = BatchConfiguration.from_dict(json.loads((MODEL/'config/m5_main.json').read_text()))
    expected = [c.to_dict() for c in canonical.runs()]
    actual = [c.to_dict() for r in range(1001,1101) for c in configurations('main',r)]
    assert expected == actual
    checks.append('All 800 main configurations equal the original planned experiment')
    configs = list(configurations('sensitivity',201))
    assert len(configs)==48
    reference = list(configurations('main',201))
    fingerprint = None
    for c in configs:
        p = c.model.service.commercial
        m1 = replace(p.m1, parameters={**p.m1.parameters,'monthly-hours':40.})
        p = replace(p,m1=m1,scenario_id='reference_C050',rules=Rules({**p.rules.values,'conversation_fatigue':.3}))
        normalized = replace(c,model=replace(c.model,service=replace(c.model.service,commercial=p)))
        assert normalized.to_dict() == reference[list(PROFILE_BITS).index(m1.profile_id)].to_dict()
        f = initialize(p.m1).fingerprints()
        fingerprint = fingerprint or f
        assert f == fingerprint
    checks.append('Sensitivity changes only hours/fatigue/identity; 48 cells share input fingerprints')
    with tempfile.TemporaryDirectory(prefix='article6_verify_') as tmp:
        root = Path(tmp)
        (root/'runs').mkdir(); (root/'receipts').mkdir()
        for i,c in enumerate([configs[0],configs[-1],list(configurations('main',1001))[-1]]):
            env = initialize(c.model.service.commercial.m1)
            fp = env.fingerprints()
            hashes = {'verification_only':digest(fp)}
            full = i==0
            receipt = run_one(c,root,'verification',fp,full,hashes)
            name = run_identity(c)['run_id']
            zpath = root/'runs'/(name+'.zip')
            assert run_one(c,root,'verification',fp,full,hashes)==receipt
            model = c.model
            results = run_simulation(env,60,model.service.commercial.rules,model.service.service,model.social)
            native = root/f'native_{i}'
            export_run(env,c,results,native,purpose='verification',initial_reference='verification',initial_hashes=hashes)
            with zipfile.ZipFile(zpath) as z:
                assert z.testzip() is None
                mf = json.loads(z.read(name+'/manifest.json'))
                assert mf['scientific_fingerprint']==digest(mf['scientific_file_sha256'])
                for member,h in mf['file_sha256'].items():
                    data=z.read(name+'/'+member)
                    assert hashlib.sha256(data).hexdigest()==h
                    if member.endswith('.csv') and member not in {'thresholds.csv','runs.csv'}:
                        native_data=(native/member).read_bytes()
                        if not full:
                            native_data=native_data.replace(b',M1_M5_full_traces,',b',M1_M5_experiment_reconstructible,')
                        assert data==native_data,member
                record=list(csv.DictReader(io.StringIO(z.read(name+'/runs.csv').decode())))[0]
                assert record['scientific_fingerprint']==mf['scientific_fingerprint']
                assert record['execution_mode']==mf['execution_mode']
                present={Path(k).name for k in z.namelist()}
                assert (OMIT <= present) if full else not (OMIT & present)
                summary=list(csv.DictReader(io.StringIO(z.read(name+'/summary.csv').decode())))[0]
                checks.append({'case':name,'export_policy':mf['export_policy'],'all_retained_csv_equal_original':True,
                    'transactions':summary['transactions'],'independent_audit':receipt['audit']})
            # A corrupted archive must not be silently reused or overwritten.
            with zpath.open('ab') as f:
                f.write(b'verification-corruption')
            try:
                run_one(c,root,'verification',fp,full,hashes)
            except AssertionError:
                pass
            else:
                raise AssertionError('Corrupted archive accepted')
    report={'status':'passed','checks':checks,'runner_sha256':file_sha256(HERE/'run_experiments.py'),
            'verification_script_sha256':file_sha256(Path(__file__)),'runtime':runtime_versions()}
    write_json(HERE.parent/'verification_experiments.json',report)
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
