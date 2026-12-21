# MAGI — Gera ensembles atmosféricos sintéticos.
# Arthur Cau, Lead do PRSIM, 2026. ~A.C
"""CASPER: ensemble workflow over the native physical core."""
from ..magi import Level, MagiError
from ..profile_io import load_profile, rows, save
from ..artifacts import identity
import math
import json

def generate(args, m):
    profile,profile_identity=load_profile(args.profile);raw,statid=identity(args.statistics);stats=json.loads(raw)
    if stats.get('schema')!='magi.statistics.v1': raise ValueError('Invalid statistics schema')
    levels=profile['levels'];grid=[r['z_agl_m'] for r in levels]
    if grid!=stats['grid_agl_m']: raise ValueError('Covariance grid mismatch')
    nominal=[tuple(r[k] for k,_ in Level._fields_) for r in levels]
    config=m.default_config()
    for k,v in profile['metadata']['config'].items(): setattr(config,k,v)
    # Stream to a private temporary artifact; publish only a complete ensemble. ~A.C
    from pathlib import Path
    import tempfile
    import os
    from ..profile_io import clean
    from ..runtime import build_identity
    target=Path(args.output)
    if target.exists(): raise FileExistsError(str(target))
    metadata=dict(schema='magi.ensemble.v1',build=build_identity(m),source_class='synthetic_ensemble',
        reference=profile_identity,statistics=statid,seed=args.seed,rng='mt19937_64_box_muller_v2_52bit',
        distribution='Gaussian',retained_variance_target=args.retain,covariance_space='dimensional_external',
        pressure_anchor_pa=nominal[0][1],config=profile['metadata']['config'],probabilistic_quality='NOT_ESTIMATED')
    iterator=m.ensemble_stream(nominal,stats['covariance'],args.members,args.seed,args.retain,args.max_attempts,config)
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',dir=target.parent,delete=False) as f:
            tmp=f.name
            f.write(json.dumps(metadata,allow_nan=False)[:-1]+',"members":[')
            attempts=0
            for i,(member,attempts) in enumerate(iterator):
                if i: f.write(',')
                json.dump(clean(rows(member)),f,allow_nan=False)
            f.write('],"attempts":'+str(attempts)+',"rejected":'+str(attempts-args.members)+'}')
        os.link(tmp,target) # exclusive publication; same filesystem as target ~A.C
    finally:
        iterator.close()
        if tmp is not None: os.unlink(tmp)
