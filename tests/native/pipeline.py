# MAGI — Verifica o pipeline nativo.
# Arthur Cau, Lead do PRSIM, 2026. ~A.C
"""Offline integration tests; fixtures are deliberately synthetic, not forecasts."""
import datetime as dt
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import io
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from magi import Magi, MagiError
from Magi_source.native.python import weather
from magi.cli import main
LIBRARY=sys.argv.pop(1)

class Pipeline(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.m=Magi(LIBRARY)
        self.valid=weather.utc('2026-07-01T00:30:00Z')
    def tearDown(self): self.tmp.cleanup()
    def forecast(self):
        h={'time':['2026-07-01T00:00','2026-07-01T01:00']};units={}
        for p,z in [(1000,10),(975,200),(950,500)]:
            for key,unit,values in [('temperature','°C',[20,22]),('relative_humidity','%',[40,40]),
                ('wind_speed','m/s',[10,10]),('wind_direction','°',[350,10]),('geopotential_height','m',[z,z])]:
                k=f'{key}_{p}hPa';h[k]=values;units[k]=unit
        path=self.root/'forecast.json';path.write_text(json.dumps(dict(hourly=h,hourly_units=units,utc_offset_seconds=0,latitude=0,longitude=0)))
        return path
    def call(self,*args): return main(['--library',LIBRARY,*map(str,args)])
    def test_forecast_and_pipeline(self):
        f=self.forecast();r,meta=weather.open_meteo(f,self.valid,0)
        self.assertAlmostEqual(r[0][4],0,places=12);self.assertLess(r[0][5],-9)
        self.assertEqual(meta['temporal_method'],'linear_components')
        paths=[]
        for i in range(2):
            out=self.root/f'p{i}'
            self.call('query','--source','open-meteo','--input',f,'--latitude',0,'--longitude',0,
                '--elevation',0,'--time',self.valid.isoformat(),'--z-min',20,'--z-max',400,'--step',20,'--output',out)
            paths.append(str(out)+'.json')
        stats=self.root/'stats.json';self.call('stats',*paths,'--output',stats)
        self.assertEqual(json.loads(stats.read_text())['count'],2)
        out=self.root/'ensemble.json'
        self.call('ensemble','--profile',paths[0],'--statistics',stats,'--members',3,'--seed',42,'--output',out)
        data=json.loads(out.read_text());self.assertEqual(data['rejected'],0)
        self.assertEqual(len(data['members']),3)
        self.assertIsNone(data['members'][0][0]['w_up_mps'])
        self.assertLess(data['members'][0][0]['hypsometric_residual'],1e-10)
        with self.assertRaises(FileExistsError): self.call('stats',*paths,'--output',stats)
    def test_units_missing_time(self):
        f=self.forecast();d=json.loads(f.read_text());d['hourly_units']['temperature_1000hPa']='K';f.write_text(json.dumps(d))
        with self.assertRaises(ValueError): weather.open_meteo(f,self.valid,0)
        with self.assertRaises(ValueError): weather.open_meteo(f,self.valid+dt.timedelta(days=1),0)
    def test_covariance_and_ensembles(self):
        mean,cov=self.m.covariance([[1,10,2],[2,20,2],[3,30,2]])
        self.assertEqual(mean,[2,20,2]);self.assertAlmostEqual(cov[0],1);self.assertAlmostEqual(cov[1],10)
        self.assertAlmostEqual(cov[4],100);self.assertEqual(cov[8],0)
        _,shrunk=self.m.covariance([[1,10],[2,20],[3,30]],1)
        self.assertEqual(shrunk[1],0)
        levels=[(0,100000,290,40,2,1),(100,98830,290,40,2,1)];d=8
        c=[0.]*(d*d);c[0]=.1;c[9]=.1
        a,n=self.m.ensemble(levels,c,5,7);b,_=self.m.ensemble(levels,c,5,7)
        self.assertEqual([r.primary.u_east_mps for r in a],[r.primary.u_east_mps for r in b])
        self.assertEqual(n,5)
        c[0]=-1
        with self.assertRaises(MagiError):self.m.ensemble(levels,c,1,7)
        c[0]=1e12
        with self.assertRaises(MagiError):self.m.ensemble(levels,c,2,7,max_attempts=1)
        c=[0.]*(d*d);c[6*d+6]=1e12
        with self.assertRaisesRegex(MagiError,'attempt limit'): self.m.ensemble(levels,c,1,7,max_attempts=1)
        c[0]=float('nan')
        with self.assertRaises(MagiError):self.m.ensemble(levels,c,1,7)
    def test_igra(self):
        def header(hour,count):
            line=[' ']*71
            for a,b,v in [(0,1,'#'),(1,12,'TEST0000001'),(13,17,'2026'),(18,20,'07'),(21,23,'01'),
                (24,26,f'{hour:02}'),(27,31,'9999'),(32,36,f'{count:4}'),(55,62,'      0'),(63,71,'       0')]:line[a:b]=v
            return ''.join(line)
        def level(p,z):
            line=[' ']*51
            for a,b,v in [(0,1,'1'),(1,2,'0'),(3,8,'    0'),(9,15,f'{p:6}'),(16,21,f'{z:5}'),
                (22,27,'  200'),(28,33,'  500'),(34,39,'   50'),(40,45,'   90'),(46,51,'   50')]:line[a:b]=v
            return ''.join(line)
        path=self.root/'igra.txt';path.write_text('\n'.join([header(0,2),level(100000,10),level(99000,100),
            header(1,2),level(100000,10),level(95000,500)]))
        candidates=weather.igra(path,self.valid,0,0,0,1,1);self.assertEqual(len(candidates),2)
        out=self.root/'igra'
        self.call('query','--source','igra','--input',path,'--latitude',0,'--longitude',0,'--elevation',0,
            '--time',self.valid.isoformat(),'--z-max',400,'--step',20,'--max-age-hours',1,'--max-distance-km',1,'--output',out)
        data=json.loads(Path(str(out)+'.json').read_text())
        self.assertEqual(len(data['metadata']['rejected_candidates']),1)
    def test_acquisition(self):
        path=self.forecast();payload=path.read_bytes();target=self.root/'download.json'
        with patch('urllib.request.urlopen',return_value=io.BytesIO(payload)) as request:
            meta=weather.acquire(0,0,0,self.valid,self.valid+dt.timedelta(days=2),'best_match',target)
            self.assertIn('historical-forecast-api',request.call_args[0][0])
            self.assertEqual(meta['product'],'historical_forecast')
            self.assertEqual(target.read_bytes(),payload)
        with patch('urllib.request.urlopen',side_effect=OSError('offline')):
            with self.assertRaises(OSError): weather.acquire(0,0,0,self.valid,self.valid,'best_match',self.root/'failed.json')
        self.assertFalse((self.root/'failed.json').exists())

    def test_verification(self):
        pairs=self.root/'pairs.csv';pairs.write_text('predicted,observed\n359,1\n1,359\n,0\n')
        out=self.root/'metrics.json';self.call('verify','--pairs',pairs,'--circular','--output',out)
        d=json.loads(out.read_text());self.assertEqual(d['bias'],0);self.assertEqual(d['rmse'],2);self.assertEqual(d['excluded'],1)

unittest.main()
