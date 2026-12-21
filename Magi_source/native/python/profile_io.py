# MAGI — Lê e escreve perfis atmosféricos.
# Arthur Cau, Lead do PRSIM, 2026. ~A.C
"""Shared versioned CSV/JSON serialization, independent of subsystems."""
import csv
import json
import math
from pathlib import Path
from .magi import Level, Sample
from .artifacts import identity

def clean(value):
    if isinstance(value,float) and not math.isfinite(value): return None
    if isinstance(value,dict): return {k:clean(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)): return [clean(v) for v in value]
    return value


def save(path, obj):
    with Path(path).open('x') as f: json.dump(clean(obj),f,indent=2,allow_nan=False)


def rows(result):
    return [dict(**{k:getattr(r.primary,k) for k,_ in Level._fields_},
                 **{k:getattr(r,k) for k,_ in Sample._fields_ if k!='primary'}) for r in result]


def write_profile(prefix, result, metadata):
    values=rows(result)
    source_levels=metadata.get('level_flags',metadata.get('normalized_source_levels',[]))
    for value in values:
        z=value['z_agl_m']
        lower=[r for r in source_levels if r['z_agl_m']<=z]
        upper=[r for r in source_levels if r['z_agl_m']>=z]
        support=[]
        if lower: support.append(lower[-1])
        if upper and (not support or upper[0]!=support[0]): support.append(upper[0])
        value['provenance']={'source_class':metadata.get('source_class'),
            'vertical_method':value['vertical_method'],'valid_utc':metadata.get('valid_utc'),
            'age_hours':metadata.get('age_hours'),'distance_km':metadata.get('distance_km'),
            'support_levels':support,'w_method':'unavailable',
            'surface_assumptions':metadata.get('surface_assumptions',[]) if any(r['z_agl_m']==10 for r in support) else []}
    if Path(prefix+'.csv').exists() or Path(prefix+'.json').exists():
        raise ValueError('Output already exists; choose a new prefix')
    with Path(prefix+'.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=[k for k in values[0] if k!='provenance']);w.writeheader()
        w.writerows([{k:'' if v is None else v for k,v in clean(r).items() if k!='provenance'} for r in values])
    save(prefix+'.json',dict(schema='magi.profile.v1',metadata=metadata,levels=values))


def load_profile(path):
    raw,ident=identity(path);obj=json.loads(raw)
    if obj.get('schema')!='magi.profile.v1': raise ValueError('Expected magi.profile.v1')
    return obj,ident


