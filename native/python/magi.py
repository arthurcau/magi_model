# MAGI — Define a interface de acesso ao núcleo MAGI.
# Arthur Cau, Lead do PRSIM, 2026. ~A.C
"""ctypes binding for MAGI ABI 1. See ../docs/API.md. Standard library only."""
import ctypes as C
from pathlib import Path


class Level(C.Structure):
    _fields_ = [(name, C.c_double) for name in (
        'z_agl_m', 'pressure_pa', 'temperature_k', 'relative_humidity_pct',
        'u_east_mps', 'v_north_mps')]


class Config(C.Structure):
    _fields_ = [(name, C.c_double) for name in (
        'elevation_msl_m', 'roughness_m', 'max_surface_gap_m', 'gravity_mps2')]
    _fields_ += [('memory_budget_bytes', C.c_size_t)]


class Sample(C.Structure):
    _fields_ = [('primary', Level)] + [(name, C.c_double) for name in (
        'z_msl_m', 'specific_humidity_kg_kg', 'density_kgm3', 'wind_speed_mps',
        'wind_from_deg', 'w_up_mps', 'shear_s_1', 'hypsometric_residual')]
    _fields_ += [('vertical_method', C.c_int32)]


class MagiError(RuntimeError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class Magi:
    def __init__(self, library_path):
        self.lib = C.CDLL(str(Path(library_path).resolve()))
        self.lib.magi_version.argtypes = []
        self.lib.magi_version.restype = C.c_char_p
        if self.lib.magi_version() != b'0.3.0':
            raise RuntimeError('This binding requires MAGI 0.3.0')
        self.lib.magi_default_config.argtypes = []
        self.lib.magi_default_config.restype = Config
        self.lib.magi_reconstruct.argtypes = [C.POINTER(Config), C.POINTER(Level), C.c_size_t,
            C.POINTER(C.c_double), C.c_size_t, C.POINTER(Sample), C.POINTER(C.c_char), C.c_size_t]
        self.lib.magi_reconstruct.restype = C.c_int32

    def default_config(self):
        return self.lib.magi_default_config()

    def reconstruct(self, levels, grid, config=None, w=None):
        """Return an owning ctypes array. levels: iterable of six-value SI tuples."""
        levels, grid = list(levels), list(grid)
        if len(levels) < 2 or len(grid) < 2:
            raise ValueError('At least two source and output levels are required')
        config = self.default_config() if config is None else config
        raw = (Level * len(levels))(*(Level(*row) for row in levels))
        heights = (C.c_double * len(grid))(*grid)
        result = (Sample * len(grid))()
        message = C.create_string_buffer(512)
        if w is None:
            status = self.lib.magi_reconstruct(C.byref(config), raw, len(raw), heights,
                len(heights), result, message, len(message))
        else:
            w=list(w)
            if len(w)!=len(raw): raise ValueError('w length mismatch')
            vertical=(C.c_double*len(w))(*w)
            fn=self.lib.magi_reconstruct_w
            fn.argtypes=[C.POINTER(Config),C.POINTER(Level),C.POINTER(C.c_double),C.c_size_t,
                C.POINTER(C.c_double),C.c_size_t,C.POINTER(Sample),C.POINTER(C.c_char),C.c_size_t]
            fn.restype=C.c_int32
            status=fn(C.byref(config),raw,vertical,len(raw),heights,len(heights),result,message,len(message))
        if status:
            raise MagiError(status, message.value.decode('utf-8'))
        return result

    def covariance(self, samples, shrinkage=0.0, budget=268435456):
        samples = [list(row) for row in samples]
        if len(samples)<2 or not samples[0] or any(len(r)!=len(samples[0]) for r in samples):
            raise ValueError('Expected rectangular H x D complete samples, H>=2')
        h,d=len(samples),len(samples[0])
        if 8*(8*d*d+2*h*d)+4096>budget: raise ValueError('Statistical workspace exceeds budget')
        flat=(C.c_double*(h*d))(*(x for r in samples for x in r))
        mean=(C.c_double*d)();cov=(C.c_double*(d*d))();err=C.create_string_buffer(512)
        fn=self.lib.magi_covariance
        fn.argtypes=[C.POINTER(C.c_double),C.c_size_t,C.c_size_t,C.c_double,C.c_size_t,
                     C.POINTER(C.c_double),C.POINTER(C.c_double),C.POINTER(C.c_char),C.c_size_t]
        fn.restype=C.c_int32
        status=fn(flat,h,d,shrinkage,budget,mean,cov,err,len(err))
        if status: raise MagiError(status,err.value.decode())
        return list(mean),list(cov)

    def ensemble(self, levels, covariance, members, seed, retain=1.0, max_attempts=10000, config=None):
        levels=list(levels);l=len(levels);d=4*l
        if l<2 or len(covariance)!=d*d or members<1 or not 0<=seed<2**64:
            raise ValueError('Invalid ensemble dimensions/seed')
        config=self.default_config() if config is None else config
        if 8*(8*d*d+2*members*d)+members*l*C.sizeof(Sample)+4096>config.memory_budget_bytes:
            raise ValueError('Ensemble workspace exceeds budget')
        raw=(Level*l)(*(Level(*row) for row in levels));cov=(C.c_double*(d*d))(*covariance)
        result=(Sample*(members*l))();attempts=C.c_size_t();err=C.create_string_buffer(512)
        fn=self.lib.magi_ensemble
        fn.argtypes=[C.POINTER(Config),C.POINTER(Level),C.c_size_t,C.POINTER(C.c_double),C.c_size_t,
                     C.c_uint64,C.c_double,C.c_size_t,C.POINTER(Sample),C.POINTER(C.c_size_t),
                     C.POINTER(C.c_char),C.c_size_t];fn.restype=C.c_int32
        status=fn(C.byref(config),raw,l,cov,members,seed,retain,max_attempts,result,C.byref(attempts),err,len(err))
        if status: raise MagiError(status,err.value.decode()+f' (attempts={attempts.value})')
        return result,attempts.value

    def ensemble_stream(self, levels, covariance, members, seed, retain=1., max_attempts=10000, config=None):
        """Yield (owning member array, cumulative attempts); close iterator on early exit.
        Factorization and RNG state are retained across yields. No partial member is yielded.
        """
        levels=list(levels);l=len(levels);d=4*l
        if l<2 or len(covariance)!=d*d or members<1 or max_attempts<members or not 0<=seed<2**64:
            raise ValueError('Invalid stream dimensions/seed/attempt limit')
        config=self.default_config() if config is None else config
        if 8*(8*d*d+2*d)+4096>config.memory_budget_bytes: raise ValueError('Stream workspace exceeds budget')
        raw=(Level*l)(*(Level(*r) for r in levels));cov=(C.c_double*(d*d))(*covariance)
        handle=C.c_void_p();err=C.create_string_buffer(512);attempts=C.c_size_t()
        create=self.lib.magi_ensemble_create;next_member=self.lib.magi_ensemble_next;destroy=self.lib.magi_ensemble_destroy
        create.argtypes=[C.POINTER(Config),C.POINTER(Level),C.c_size_t,C.POINTER(C.c_double),C.c_uint64,C.c_double,C.c_size_t,C.POINTER(C.c_void_p),C.POINTER(C.c_char),C.c_size_t]
        create.restype=C.c_int32
        next_member.argtypes=[C.c_void_p,C.POINTER(Sample),C.c_size_t,C.POINTER(C.c_size_t),C.POINTER(C.c_char),C.c_size_t]
        next_member.restype=C.c_int32;destroy.argtypes=[C.c_void_p];destroy.restype=None
        status=create(C.byref(config),raw,l,cov,seed,retain,max_attempts,C.byref(handle),err,len(err))
        if status: raise MagiError(status,err.value.decode())
        try:
            for _ in range(members):
                member=(Sample*l)()
                status=next_member(handle,member,l,C.byref(attempts),err,len(err))
                if status: raise MagiError(status,err.value.decode()+f' (attempts={attempts.value})')
                yield member,attempts.value
        finally: destroy(handle)
