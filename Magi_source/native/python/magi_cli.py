#!/usr/bin/env python3
# MAGI — Implementa a interface de linha de comando do MAGI.
# Arthur Cau, Lead do PRSIM, 2026. ~A.C
"""Reproducible MAGI command-line interface; see docs/PIPELINE.md."""
import argparse
import math
import sys
import time
from .magi import Magi, MagiError
from . import balthasar
from . import melchior
from . import casper
from .profile_io import write_profile


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--library',required=True)
    sub=parser.add_subparsers(dest='command',required=True)
    q=sub.add_parser('query')
    q.add_argument('--source',choices=['open-meteo','igra'],required=True)
    q.add_argument('--input');q.add_argument('--download',help='Save a new Open-Meteo raw response here')
    q.add_argument('--fallback',help='Explicit fallback Open-Meteo JSON file if no IGRA candidate covers grid')
    q.add_argument('--latitude',type=float,required=True);q.add_argument('--longitude',type=float,required=True)
    q.add_argument('--elevation',type=float,required=True);q.add_argument('--time',required=True)
    q.add_argument('--historical-threshold-hours',type=float,default=24)
    q.add_argument('--source-distance-km',type=float,default=50,help='Maximum Open-Meteo source grid-cell distance')
    q.add_argument('--reference-time',help='Clock for 24h endpoint selection; default current UTC')
    q.add_argument('--model',default='best_match',choices=['best_match','ecmwf_ifs025','gfs_seamless'])
    q.add_argument('--z-min',type=float,default=0);q.add_argument('--z-max',type=float,required=True)
    q.add_argument('--step',type=float,required=True);q.add_argument('--roughness',type=float,default=.03)
    q.add_argument('--surface-reference',action='store_true',help='Explicit modeled 10m reference from surface fields; see physics assumptions')
    q.add_argument('--surface-gap',type=float,default=50)
    q.add_argument('--max-age-hours',type=float);q.add_argument('--max-distance-km',type=float)
    q.add_argument('--output',required=True)
    s=sub.add_parser('stats');s.add_argument('profiles',nargs='+');s.add_argument('--shrinkage',type=float,default=0)
    s.add_argument('--output',required=True)
    e=sub.add_parser('ensemble');e.add_argument('--profile',required=True);e.add_argument('--statistics',required=True)
    e.add_argument('--members',type=int,required=True);e.add_argument('--seed',type=int,required=True)
    e.add_argument('--retain',type=float,default=1);e.add_argument('--max-attempts',type=int,default=10000)
    e.add_argument('--output',required=True)
    v=sub.add_parser('verify');v.add_argument('--pairs',required=True,help='CSV: predicted,observed; pre-paired same variable/altitude/condition')
    v.add_argument('--circular',action='store_true');v.add_argument('--output',required=True)
    args=parser.parse_args(argv);m=Magi(args.library);start=time.perf_counter()
    if args.command=='query':
        if not (-90<=args.latitude<=90 and -180<=args.longitude<=180): raise ValueError('Invalid coordinates')
        if not all(math.isfinite(x) for x in (args.z_min,args.z_max,args.step,args.elevation)) or args.step<=0 or args.z_max<=args.z_min:
            raise ValueError('Invalid grid')
        count=(args.z_max-args.z_min)/args.step
        if count>1000000 or abs(count-round(count))>1e-9: raise ValueError('Grid endpoints must align with step, <=1e6 intervals')
        grid=[args.z_min+i*args.step for i in range(round(count)+1)]
        valid=balthasar.utc(args.time);config=m.default_config();config.elevation_msl_m=args.elevation
        config.roughness_m=args.roughness;config.max_surface_gap_m=args.surface_gap
        if args.download:
            if args.source!='open-meteo' or args.input: raise ValueError('Download is exclusive with input, Open-Meteo only')
            reference=balthasar.utc(args.reference_time) if args.reference_time else balthasar.dt.datetime.now(balthasar.UTC)
            balthasar.acquire(args.latitude,args.longitude,args.elevation,valid,reference,args.model,args.download,historical_threshold_hours=args.historical_threshold_hours)
            args.input=args.download
        if not args.input: raise ValueError('Provide --input or --download')
        rejected=[]
        if args.source=='open-meteo': candidates=[balthasar.open_meteo(args.input,valid,args.elevation,args.latitude,args.longitude,args.source_distance_km,args.surface_reference)]
        else:
            if args.max_age_hours is None or args.max_distance_km is None: raise ValueError('IGRA requires explicit age/distance limits')
            candidates=balthasar.igra(args.input,valid,args.elevation,args.latitude,args.longitude,args.max_age_hours,args.max_distance_km)
        result=meta=None
        for raw,metadata in candidates:
            try: result=m.reconstruct(raw,grid,config);meta=metadata;break
            except (MagiError,ValueError) as exc: rejected.append(str(exc))
        if result is None and args.source=='igra' and args.fallback:
            raw,meta=balthasar.open_meteo(args.fallback,valid,args.elevation,args.latitude,args.longitude,args.source_distance_km,args.surface_reference)
            result=m.reconstruct(raw,grid,config);meta['fallback']={'requested':'IGRA','used':'Open-Meteo','reasons':rejected or ['no eligible sounding']}
        if result is None: raise ValueError('No source covers query: '+ '; '.join(rejected))
        meta.update(magi_version='0.3.0',query=vars(args),config={k:getattr(config,k) for k,_ in config._fields_},
                    rejected_candidates=rejected,elapsed_seconds=time.perf_counter()-start)
        write_profile(args.output,result,meta)
    elif args.command=='stats':
        melchior.characterize(args, m)
    elif args.command=='ensemble':
        casper.generate(args, m)
    else:
        melchior.verify(args)
    return 0

if __name__=='__main__':
    try: sys.exit(main())
    except (ValueError,KeyError,OSError,MagiError) as error:
        print('MAGI: '+str(error),file=sys.stderr);sys.exit(2)
