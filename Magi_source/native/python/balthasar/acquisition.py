# MAGI — Adquire e normaliza dados meteorológicos.
# Arthur Cau, Lead do PRSIM, 2026. ~A.C
"""BALTHASAR adapters. Only standard-library I/O; no numerical core duplication."""
import bisect
import datetime as dt
from ..artifacts import identity
import json
import math
from pathlib import Path
import urllib.parse
import urllib.request

UTC = dt.timezone.utc
PRESSURES = (1000, 975, 950, 925, 900, 850, 800, 700, 600, 500, 400, 300, 250)
RADIUS = 6371000.0


def utc(value):
    value = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
    if value.tzinfo is None:
        raise ValueError('UTC timestamp must include timezone')
    return value.astimezone(UTC)


def finite(value):
    return isinstance(value, (float, int)) and not isinstance(value, bool) and math.isfinite(value)


def uv(speed, direction):
    if speed < 0 or not 0 <= direction <= 360:
        raise ValueError('Invalid wind speed/direction')
    return -speed * math.sin(math.radians(direction)), -speed * math.cos(math.radians(direction))


def geometric(height):
    if not finite(height) or height >= RADIUS:
        raise ValueError('Invalid geopotential height')
    return RADIUS * height / (RADIUS - height)



def acquire(latitude, longitude, elevation, valid, reference, model, path, timeout=30, historical_threshold_hours=24):
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180 and math.isfinite(elevation)):
        raise ValueError('Invalid query coordinates')
    if model not in ('best_match', 'ecmwf_ifs025', 'gfs_seamless'):
        raise ValueError('Unsupported model')
    if not finite(historical_threshold_hours) or historical_threshold_hours<0:
        raise ValueError('Invalid historical endpoint threshold')
    historical = (reference-valid).total_seconds() > historical_threshold_hours*3600
    base = ('https://historical-forecast-api.open-meteo.com' if historical else 'https://api.open-meteo.com')
    fields = ['temperature_2m', 'relative_humidity_2m', 'wind_speed_10m', 'wind_direction_10m', 'surface_pressure']
    fields += [f'{v}_{p}hPa' for p in PRESSURES for v in
               ('temperature', 'relative_humidity', 'wind_speed', 'wind_direction', 'geopotential_height')]
    end = valid + dt.timedelta(hours=1)
    args = dict(latitude=latitude, longitude=longitude, elevation=elevation, models=model,
                hourly=','.join(fields), timezone='UTC', wind_speed_unit='ms', temperature_unit='celsius',
                start_date=valid.date().isoformat(), end_date=end.date().isoformat())
    url = base + '/v1/forecast?' + urllib.parse.urlencode(args)
    with urllib.request.urlopen(url, timeout=timeout) as response:
        raw = response.read(32*1024*1024+1)
    if len(raw)>32*1024*1024:
        raise ValueError('Response exceeds 32 MiB')
    data = json.loads(raw)
    if data.get('error'):
        raise ValueError(data.get('reason', 'Provider error'))
    meta = dict(url=url, acquired_utc=dt.datetime.now(UTC).isoformat(), model=model,
                historical_threshold_hours=historical_threshold_hours, product='historical_forecast' if historical else 'forecast', initialization_utc=None,
                request_latitude=latitude, request_longitude=longitude, request_elevation_msl_m=elevation)
    # Exclusive creation prevents silent replacement of a reproducibility artifact. ~A.C
    with Path(path).open('xb') as output:
        output.write(raw)
    Path(str(path)+'.meta.json').write_text(json.dumps(meta, indent=2))
    return meta


def open_meteo(path, valid, elevation, latitude=None, longitude=None, max_distance_km=None, surface_reference=False):
    raw, artifact = identity(path)
    data = json.loads(raw)
    if data.get('utc_offset_seconds') != 0:
        raise ValueError('Open-Meteo response must be UTC')
    if not isinstance(data,dict) or not isinstance(data.get('hourly'),dict) or not isinstance(data.get('hourly_units'),dict):
        raise ValueError('Malformed Open-Meteo object')
    source_distance=None
    if latitude is not None:
        if longitude is None or max_distance_km is None or not finite(max_distance_km) or max_distance_km<0:
            raise ValueError('Source location check requires longitude and nonnegative distance limit')
        lat,lon=data.get('latitude'),data.get('longitude')
        if not finite(lat) or not finite(lon) or not -90<=lat<=90 or not -180<=lon<=180:
            raise ValueError('Missing or invalid source coordinates')
        source_distance=distance(latitude,longitude,lat,lon)
        if source_distance>max_distance_km: raise ValueError('Source location exceeds query distance limit')
    hourly, units = data['hourly'], data['hourly_units']
    times = [utc(t+'Z' if not t.endswith('Z') and '+' not in t else t) for t in hourly['time']]
    if len(times)<1 or any(a>=b for a,b in zip(times,times[1:])):
        raise ValueError('Unordered or empty source time axis')
    j = bisect.bisect_left(times, valid)
    if j<len(times) and times[j]==valid:
        lo=hi=j; weight=0.
    elif j==0 or j==len(times):
        raise ValueError('Requested time outside source coverage')
    else:
        lo,hi=j-1,j;weight=(valid-times[lo]).total_seconds()/(times[hi]-times[lo]).total_seconds()
    def pair(key, unit):
        if key not in hourly:
            return None
        values=hourly[key]
        if units.get(key)!=unit or len(values)!=len(times):
            raise ValueError('Invalid units/vector length: '+key)
        a,b=values[lo],values[hi]
        return (a,b) if finite(a) and finite(b) else None
    def mix(pair):
        return pair[0]*(1-weight)+pair[1]*weight
    rows, rejected = [], []
    for p in PRESSURES:
        pairs=[pair(f'{name}_{p}hPa',unit) for name,unit in
               [('temperature','°C'),('relative_humidity','%'),('wind_speed','m/s'),
                ('wind_direction','°'),('geopotential_height','m')]]
        if any(x is None for x in pairs):
            rejected.append({'pressure_hpa':p,'reason':'missing'});continue
        t,rh,speed,direction,height=pairs
        z=geometric(mix(height))-elevation
        if z<0:
            rejected.append({'pressure_hpa':p,'reason':'below_ground'});continue
        u0,v0=uv(speed[0],direction[0]);u1,v1=uv(speed[1],direction[1])
        rows.append((z,p*100,mix(t)+273.15,mix(rh),mix((u0,u1)),mix((v0,v1))))
    surface = {}
    for key,unit in [('temperature_2m','°C'),('relative_humidity_2m','%'),
                     ('wind_speed_10m','m/s'),('wind_direction_10m','°'),('surface_pressure','hPa')]:
        values=pair(key,unit)
        surface[key]=list(values) if values else None
    surface_assumptions=[]
    if surface_reference:
        if any(v is None for v in surface.values()): raise ValueError('Incomplete surface fields')
        t=mix(surface['temperature_2m'])+273.15;rh=mix(surface['relative_humidity_2m'])
        p0=100*mix(surface['surface_pressure'])
        if not 173.15<=t<=333.15 or not 0<=rh<=100 or p0<=0: raise ValueError('Invalid surface state')
        e=rh*.01*611.2*math.exp(17.67*(t-273.15)/(t-273.15+243.5))
        if e>=p0: raise ValueError('Invalid surface vapor pressure')
        shift=.378*e;p10=shift+(p0-shift)*math.exp(-9.80665*10/(287.05*t))
        speed=surface['wind_speed_10m'];direction=surface['wind_direction_10m']
        u0,v0=uv(speed[0],direction[0]);u1,v1=uv(speed[1],direction[1])
        for r in rows:
            if r[0]<=10: rejected.append({'pressure_hpa':r[1]/100,'reason':'replaced_by_explicit_surface_model'})
        rows=[r for r in rows if r[0]>10]
        rows.append((10.,p10,t,rh,mix((u0,u1)),mix((v0,v1))))
        surface_assumptions=['explicit_opt_in','constant_T_and_RH_0_to_10m_from_2m',
                             'hydrostatic_surface_pressure_to_10m_g_9.80665','wind_native_10m']
    side=Path(str(path)+'.meta.json')
    metadata=json.loads(side.read_text()) if side.exists() else {}
    return sorted(rows), dict(metadata, source='Open-Meteo', source_class='forecast', artifact=artifact,
        valid_utc=valid.isoformat(), initialization_utc=metadata.get('initialization_utc'),
        input_mode='stored_response', source_times_utc=[times[lo].isoformat(),times[hi].isoformat()],
        temporal_weight=weight, temporal_method='exact' if lo==hi else 'linear_components',
        rejected_levels=rejected, surface_observations=surface, distance_km=source_distance,
        normalized_source_levels=[{'z_agl_m':r[0],'pressure_pa':r[1]} for r in sorted(rows)],
        surface_policy='modeled_reference_10m' if surface_reference else 'preserved_at_native_heights_not_merged',
        surface_assumptions=surface_assumptions,
        surface_units={key:units.get(key) for key in surface},
        source_latitude=data.get('latitude'),source_longitude=data.get('longitude'),
        source_elevation_msl_m=data.get('elevation'), native_horizontal_resolution_m=None,
        probabilistic_quality='NOT_ESTIMATED', earth_radius_m=RADIUS)


def distance(lat1,lon1,lat2,lon2):
    a,b=math.radians(lat1),math.radians(lat2)
    h=math.sin((b-a)/2)**2+math.cos(a)*math.cos(b)*math.sin(math.radians(lon2-lon1)/2)**2
    return 2*RADIUS*math.asin(math.sqrt(min(1,max(0,h))))/1000


def igra(path, valid, elevation, latitude, longitude, max_age_hours, max_distance_km):
    if not all(finite(x) and x>=0 for x in (max_age_hours,max_distance_km)):
        raise ValueError('IGRA age and distance limits must be nonnegative')
    raw,artifact=identity(path);lines=raw.decode('ascii').splitlines();i=0;candidates=[]
    while i<len(lines):
        head=lines[i];i+=1
        if not head.startswith('#') or len(head)<71:
            raise ValueError('Malformed IGRA header')
        count=int(head[32:36]);block=lines[i:i+count];i+=count
        if len(block)!=count or count<0:
            raise ValueError('Truncated IGRA sounding')
        year,month,day,hour=int(head[13:17]),int(head[18:20]),int(head[21:23]),int(head[24:26])
        if hour==99:
            continue
        timestamp=dt.datetime(year,month,day,hour,tzinfo=UTC)
        lat,lon=int(head[55:62])/10000,int(head[63:71])/10000
        if not -90<=lat<=90 or not -180<=lon<=180:
            continue
        age=abs((valid-timestamp).total_seconds())/3600;km=distance(latitude,longitude,lat,lon)
        if age>max_age_hours or km>max_distance_km:
            continue
        rows=[];flags=[];excluded=0
        for line in block:
            if len(line)<51:
                raise ValueError('Truncated IGRA level')
            values=[int(line[a:b]) for a,b in [(9,15),(16,21),(22,27),(28,33),(34,39),(40,45),(46,51)]]
            p,h,t,rh,dep,wd,ws=values
            if any(v in (-9999,-8888) for v in (p,h,t,ws)) or (ws!=0 and wd in (-9999,-8888)):
                excluded+=1;continue
            if any(line[k] not in ' AB' for k in (15,21,27)):
                excluded+=1;continue
            temp=t/10+273.15;derived=False
            if rh in (-9999,-8888):
                if dep in (-9999,-8888) or dep<0:
                    excluded+=1;continue
                tc=t/10;dew=tc-dep/10
                rh=1000*math.exp(17.67*dew/(dew+243.5)-17.67*tc/(tc+243.5));derived=True
            z=geometric(h)-elevation
            if z<0:
                excluded+=1;continue
            u,v=uv(ws/10,0 if ws==0 else wd)
            rows.append((z,p,temp,rh/10,u,v));flags.append(dict(z_agl_m=z,pressure_pa=p,source_record_index=len(flags),pflag=line[15],zflag=line[21],tflag=line[27],rh_from_dewpoint=derived))
        ordered=sorted(zip(rows,flags),key=lambda pair:pair[0][0])
        rows=[r for r,f in ordered];flags=[f for r,f in ordered]
        candidates.append((rows,dict(source='IGRA',source_class='observation',artifact=artifact,
            station=head[1:12],valid_utc=timestamp.isoformat(),query_utc=valid.isoformat(),
            time_basis='nominal_synoptic_UTC',release_time_raw=head[27:31],age_hours=age,distance_km=km,
            source_latitude=lat,source_longitude=lon,level_flags=flags,excluded_levels=excluded,
            input_mode='local_file',probabilistic_quality='NOT_ESTIMATED')))
    return sorted(candidates,key=lambda c:(c[1]['age_hours'],c[1]['distance_km']))
