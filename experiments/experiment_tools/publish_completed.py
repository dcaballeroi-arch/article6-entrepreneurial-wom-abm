"""Copy a completed private staging tree with single, flushed writes and full readback hashes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from run_experiments import file_sha256, write_json

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('source',type=Path);p.add_argument('destination',type=Path)
a=p.parse_args()
assert json.loads((a.source/'batch_manifest.json').read_text())['status']=='completed'
assert not (a.source/'.execution.lock').exists()
assert not a.destination.exists()
a.destination.mkdir(parents=True)
hashes={}
for src in sorted(a.source.rglob('*')):
    if not src.is_file():
        continue
    relative=src.relative_to(a.source)
    dst=a.destination/relative
    dst.parent.mkdir(parents=True,exist_ok=True)
    data=src.read_bytes()
    with dst.open('xb') as f:
        assert f.write(data)==len(data)
        f.flush();os.fsync(f.fileno())
    hashes[str(relative)]=hashlib.sha256(data).hexdigest()
for name,h in hashes.items():
    assert file_sha256(a.destination/name)==h
write_json(a.destination/'publication_receipt.json',{'status':'passed','copied_files':len(hashes),'file_sha256':hashes})
print(json.dumps({'status':'passed','copied_files':len(hashes)}))
