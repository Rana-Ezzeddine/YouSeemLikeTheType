"""Versioned analysis provenance and cache identity, independent of generation."""
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import sys

PROJECT_ROOT=Path(__file__).resolve().parents[2]
FORMAT_VERSION=1

def digest(data):return hashlib.sha256(data).hexdigest()
def encode(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()

def runtime_environment():
    import numpy,scipy,sklearn
    from threadpoolctl import threadpool_info
    distributions=sorted((d.metadata.get('Name','').lower().replace('_','-'),d.version) for d in metadata.distributions())
    return dict(python=sys.version,executable=sys.executable,platform=platform.platform(),
        machine=platform.machine(),byteorder=sys.byteorder,distributions=distributions,
        loaded_versions={'numpy':numpy.__version__,'scipy':scipy.__version__,'scikit-learn':sklearn.__version__},
        numerical_backends=threadpool_info(),
        threading_environment={k:os.environ.get(k) for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','NUMEXPR_NUM_THREADS']})

def analysis_provenance(project_root=None,environment=None):
    root=Path(project_root) if project_root is not None else PROJECT_ROOT
    files=sorted((root/'src/ysltt').rglob('*.py'))
    files += [root/'scripts/build_findings.py',root/'requirements-lock.txt']
    hashes={str(p.relative_to(root)):digest(p.read_bytes()) for p in files}
    environment=runtime_environment() if environment is None else environment
    installed=dict(environment['distributions'])
    pins={}
    for line in (root/'requirements-lock.txt').read_text().splitlines():
        if not line.strip() or line.startswith('#'):continue
        name,expected=line.strip().split('==',1)
        actual=installed.get(name.lower().replace('_','-'))
        loaded=environment.get('loaded_versions',{}).get(name)
        pins[name]={'expected':expected,'actual':actual,'loaded':loaded,
            'matches':actual==expected and (loaded is None or loaded==expected)}
    record=dict(format_version=FORMAT_VERSION,source_sha256=hashes,environment=environment,
        pinned_versions=pins,pins_match=all(v['matches'] for v in pins.values()))
    return record,digest(encode(record))

def cache_identity(raw,manifest,frozen_manifest,provenance_fingerprint,permutations):
    return digest(encode(dict(format_version=FORMAT_VERSION,raw_sha256=digest(raw),
        manifest=manifest,frozen_manifest=frozen_manifest,
        analysis_fingerprint=provenance_fingerprint,permutations=permutations)))

def reusable(report,key):
    return report.get('cache_key')==key and report.get('analysis_provenance',{}).get('format_version')==FORMAT_VERSION
