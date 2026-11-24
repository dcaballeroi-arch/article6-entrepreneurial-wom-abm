"""Usage: python -m article6 --output NEW_DIRECTORY [--reference NETLOGO_DIRECTORY]."""
import argparse
from datetime import datetime,timezone
import json
import platform
from pathlib import Path
import time
import numpy as np
import networkx as nx
from .m1 import VERSION,Config,initialize,import_netlogo_reference,export_environment,file_sha256,PROCESSES

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path)
    parser.add_argument('--profile',choices=[f'P{i}' for i in range(1,9)])
    parser.add_argument('--replication',type=int)
    parser.add_argument('--reference',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    from dataclasses import replace
    config=Config.from_dict(json.loads(args.config.read_text())) if args.config else Config()
    if args.profile: config=replace(config,profile_id=args.profile)
    if args.replication is not None: config=replace(config,replication_id=args.replication)
    started=time.monotonic()
    env=import_netlogo_reference(args.reference,config) if args.reference else initialize(config)
    output=export_environment(env,args.output)
    package=Path(__file__).resolve().parent
    manifest={'module':'M1','module_version':VERSION,'specification_version':'0.1',
              'status':'initialized_only','month':0,'mode':env.mode,
              'python':platform.python_version(),'numpy':np.__version__,'networkx':nx.__version__,
              'generator':'PCG64 / SeedSequence' if env.mode=='python_native' else 'NetLogo 6.4.0 — imported data',
              'seeds':config.seeds,'seed_uint32':{k:v%(2**32) for k,v in config.seeds.items()},
              'draw_order':'customer_id, month, process','processes':PROCESSES,
              'source_reference_hashes':dict(env.source_hashes),
              'scientific_fingerprints':env.fingerprints(),
              'code_sha256':{p.name:file_sha256(p) for p in sorted(package.glob('*.py'))},
              'file_sha256':{p.name:file_sha256(p) for p in sorted(output.iterdir()) if p.is_file()},
              'created_utc':datetime.now(timezone.utc).isoformat(),
              'duration_seconds':time.monotonic()-started}
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'mode':env.mode,'status':'initialized_only','output':str(output.resolve()),
                      'metrics':env.metrics()},indent=2))

if __name__=='__main__': main()
