"""Package completed experiments into independently verifiable archives below 90 MiB."""
import json
import hashlib
import os
from pathlib import Path
import tempfile
import zipfile
from run_experiments import file_sha256, write_json

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT.parent/'deliverables_20261016'
OUT.mkdir(exist_ok=True)
index=[]


def package(filename,paths,role,stored=False):
    target=OUT/filename
    paths=sorted(paths)
    hashes={str(p.relative_to(ROOT.parent)):file_sha256(p) for p in paths}
    assert not target.exists()
    with tempfile.TemporaryDirectory(prefix='article6_package_') as temporary:
        private=Path(temporary)/filename
        with zipfile.ZipFile(private,'x',zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED,compresslevel=None if stored else 6) as z:
            for p in paths:
                z.write(p,str(p.relative_to(ROOT.parent)))
            z.writestr('CONTENTS_SHA256.json',json.dumps(hashes,indent=2)+'\n')
        with zipfile.ZipFile(private) as z:
            assert z.testzip() is None
        data=private.read_bytes()
        with target.open('xb') as destination:
            assert destination.write(data)==len(data)
            destination.flush();os.fsync(destination.fileno())
        assert file_sha256(target)==hashlib.sha256(data).hexdigest()
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
    assert target.stat().st_size<90*2**20
    index.append({'file':filename,'role':role,'bytes':target.stat().st_size,'sha256':file_sha256(target),
                  'source_files':len(paths)})
    print(filename,target.stat().st_size,flush=True)


for stage,expected in [('sensitivity',960),('main',800)]:
    base=ROOT/(stage+'_20261016')
    batch=json.loads((base/'batch_manifest.json').read_text())
    audit=json.loads((base/'analysis/audit.json').read_text())
    assert batch['status']=='completed' and batch['completed_runs']==expected
    assert audit['status']=='passed' and audit['runs']==expected
    paths=sorted((base/'runs').glob('*.zip'))
    assert len(paths)==expected
    parts=[]; current=[]; size=0
    for p in paths:
        if current and size+p.stat().st_size>88*2**20:
            parts.append(current); current=[]; size=0
        current.append(p); size+=p.stat().st_size
    if current:
        parts.append(current)
    spanish='Sensibilidad' if stage=='sensitivity' else 'Principal'
    for i,part in enumerate(parts,1):
        package(f'Article_6_{spanish}_Resultados_v1.0_parte_{i:02d}_de_{len(parts):02d}.zip',part,
                f'{stage}: raw run archives, part {i}/{len(parts)}',stored=True)

code=[]
for folder in ['article6_m5_python','experiment_tools']:
    code += [p for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
code += [ROOT/p for p in ['verification_core.log','verification_experiments.log','verification_experiments_v1_1.log','verification_experiments.json','verification_analysis.json']]
package('Article_6_Experimentos_Codigo_y_Protocolo_v1.0.zip',code,'Frozen model, experiment runner, analysis, verification and protocol')

control=[]
for folder in ['sensitivity_20261016','main_20261016']:
    control += [p for p in (ROOT/folder).rglob('*') if p.is_file() and 'runs' not in p.relative_to(ROOT/folder).parts]
for folder in ['figures','documents']:
    control += [p for p in (ROOT/folder).rglob('*') if p.is_file()]
control += [p for p in ROOT.glob('*.log') if p.name not in {'verification_core.log','verification_experiments.log'}]
package('Article_6_Experimentos_Analisis_y_Control_v1.0.zip',control,'Audits, inputs, receipts, complete analysis tables, figures and report')
for source,name in [(ROOT/'experiment_tools/protocol.md','Article_6_Protocolo_Sensibilidad_y_Principal_v1.0.md'),
                    (ROOT/'documents/Article_6_Resultados_Sensibilidad_y_Principal_v1.0.md','Article_6_Resultados_Sensibilidad_y_Principal_v1.0.md')]:
    target=OUT/name
    target.write_bytes(source.read_bytes())
    index.append({'file':name,'role':'Protocol' if 'Protocolo' in name else 'Results report',
                  'bytes':target.stat().st_size,'sha256':file_sha256(target)})
write_json(OUT/'Article_6_Experimentos_Indice_v1.0.json',{'version':'1.0','model_version':'0.6.0',
    'date':'2026-10-16','new_sensitivity_runs':960,'new_main_runs':800,'files':index,
    'extraction':'Extract code, control and all raw-data parts into the same parent directory; keep individual run ZIPs closed.'})
print(json.dumps(index,indent=2))
