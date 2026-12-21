# MAGI — Define operações estatísticas e contratos de ensembles.
# Arthur Cau, Lead do PRSIM, 2026. ~A.C
"""MELCHIOR: historical alignment, covariance, percentiles and verification."""
from ..runtime import build_identity
import csv
from ..magi import Level, MagiError
from ..profile_io import load_profile, rows, save
from ..artifacts import identity
import math

def percentile(values, p):
    values=sorted(values);index=(len(values)-1)*p;lo=int(index);hi=min(lo+1,len(values)-1)
    return values[lo]+(values[hi]-values[lo])*(index-lo)


def characterize(args, m):
    profiles=[];identities=[];excluded=[];grid=None;vectors=[]
    for path in args.profiles:
        p,ident=load_profile(path);r=p['levels'];z=[a['z_agl_m'] for a in r]
        if grid is None: grid=z
        if any(a['vertical_method']==2 for a in r): excluded.append({'artifact':ident,'reason':'surface extrapolation'});continue
        if z!=grid:
            config=m.default_config();config.max_surface_gap_m=0
            config.elevation_msl_m=p['metadata']['config']['elevation_msl_m']
            try:
                aligned=m.reconstruct([tuple(a[k] for k,_ in Level._fields_) for a in r],grid,config)
            except (MagiError,ValueError) as exc:
                excluded.append({'artifact':ident,'reason':str(exc)});continue
            r=rows(aligned);p=dict(p,levels=r)
        if any(a['vertical_method']==2 for a in r): excluded.append({'artifact':ident,'reason':'surface extrapolation'});continue
        vector=[a[k] for k in ('u_east_mps','v_north_mps','temperature_k','specific_humidity_kg_kg') for a in r]
        if not all((isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)) for x in vector): excluded.append({'artifact':ident,'reason':'incomplete'});continue
        vectors.append(vector);profiles.append(p);identities.append(ident)
    mean,cov=m.covariance(vectors,args.shrinkage)
    summaries=[]
    for i,z in enumerate(grid):
        values=[p['levels'][i]['wind_speed_mps'] for p in profiles]
        summaries.append({'z_agl_m':z,'count':len(values),'wind_speed_percentiles':{str(p):percentile(values,p/100) for p in (5,10,25,50,75,90,95)}})
    save(args.output,dict(schema='magi.statistics.v1',build=build_identity(m),grid_agl_m=grid,order='u_block,v_block,T_block,q_block',
        count=len(vectors),mean=mean,covariance=cov,shrinkage=args.shrinkage,
        method='standardized_sample_covariance_identity_shrinkage',sources=identities,excluded=excluded,
        summaries=summaries,population='historical_variability_not_forecast_error',probabilistic_quality='NOT_ESTIMATED'))

def verify(args):
    raw,ident=identity(args.pairs);errors=[];excluded=0
    for row in csv.DictReader(raw.decode().splitlines()):
        try: a,b=float(row['predicted']),float(row['observed'])
        except (ValueError,TypeError): excluded+=1;continue
        if not math.isfinite(a) or not math.isfinite(b): excluded+=1;continue
        error=a-b;errors.append((error+180)%360-180 if args.circular else error)
    if not errors: raise ValueError('No valid observation pairs')
    n=len(errors);save(args.output,dict(schema='magi.verification.v1',source=ident,count=n,excluded=excluded,
        bias=sum(errors)/n,mae=sum(abs(x) for x in errors)/n,rmse=math.sqrt(sum(x*x for x in errors)/n),
        p90_absolute_error=percentile([abs(x) for x in errors],.9),circular=args.circular,
        pairing_policy='caller_pairs_same_location_time_altitude_condition; calm_direction_missing'))
