// MAGI — Reconstrói perfis verticais e grandezas termodinâmicas.
// Arthur Cau, Lead do PRSIM, 2026. ~A.C
#include "magi/magi.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <limits>
#include <new>

namespace {
constexpr double rd = 287.05, epsilon = 0.622;
const double missing = std::numeric_limits<double>::quiet_NaN();
void require(bool condition, int code, const char *message) {
    if (!condition) throw magi::Error(code, message);
}
/* Bolton-style liquid-water saturation, Pa. Version 0.1 deliberately supports
 * only 173.15..333.15 K; this is a computational domain, not accuracy validation.  ~A.C */
double saturation(double t) {
    const double c = t - 273.15;
    return 611.2 * std::exp(17.67*c/(c+243.5));
}
double humidity(double p, double t, double rh) {
    const double e = rh * 0.01 * saturation(t);
    require(e < p, MAGI_INVALID_DATA, "vapor pressure must be below total pressure");
    return epsilon * e / (p - (1-epsilon)*e);
}
double virtual_temperature(double t, double q) {
    return t * (1 + (1/epsilon-1)*q);
}
void validate(const magi_level& a) {
    require(std::isfinite(a.z_agl_m) && a.z_agl_m >= 0 &&
        std::isfinite(a.pressure_pa) && a.pressure_pa > 0 &&
        std::isfinite(a.temperature_k) && a.temperature_k >= 173.15 && a.temperature_k <= 333.15 &&
        std::isfinite(a.relative_humidity_pct) && a.relative_humidity_pct >= 0 && a.relative_humidity_pct <= 100 &&
        std::isfinite(a.u_east_mps) && std::isfinite(a.v_north_mps),
        MAGI_INVALID_DATA, "invalid primary atmospheric state");
    (void)humidity(a.pressure_pa, a.temperature_k, a.relative_humidity_pct);
}
struct Pchip {
    std::vector<double> x, y, d;
    static double edge(double h0, double h1, double s0, double s1) {
        double v = ((2*h0+h1)*s0-h0*s1)/(h0+h1);
        if (v*s0 <= 0) return 0;
        if (s0*s1 <= 0 && std::abs(v) > 3*std::abs(s0)) return 3*s0;
        return v;
    }
    Pchip(const std::vector<magi_level>& a, double magi_level::*field, bool logarithm=false) {
        const size_t n=a.size();
        x.resize(n); y.resize(n); d.resize(n);
        std::vector<double> h(n-1), s(n-1);
        for(size_t i=0;i<n;++i) { x[i]=a[i].z_agl_m; y[i]=logarithm?std::log(a[i].*field):a[i].*field; }
        for(size_t i=0;i+1<n;++i) { h[i]=x[i+1]-x[i]; s[i]=(y[i+1]-y[i])/h[i]; }
        if(n==2) { d[0]=d[1]=s[0]; return; }
        d[0]=edge(h[0],h[1],s[0],s[1]);
        d[n-1]=edge(h[n-2],h[n-3],s[n-2],s[n-3]);
        for(size_t i=1;i+1<n;++i) {
            if(s[i-1]*s[i]<=0) d[i]=0;
            else { const double w1=2*h[i]+h[i-1],w2=h[i]+2*h[i-1];
                d[i]=(w1+w2)/(w1/s[i-1]+w2/s[i]); }
        }
    }
    double at(double z) const {
        auto it=std::lower_bound(x.begin(),x.end(),z);
        if(it!=x.end() && *it==z) return y[static_cast<size_t>(it-x.begin())];
        const size_t k=static_cast<size_t>(it-x.begin()-1);
        const double h=x[k+1]-x[k], t=(z-x[k])/h;
        return (2*t*t*t-3*t*t+1)*y[k]+(t*t*t-2*t*t+t)*h*d[k]
            +(-2*t*t*t+3*t*t)*y[k+1]+(t*t*t-t*t)*h*d[k+1];
    }
};
std::vector<magi_sample> calculate(const magi_config& c, const magi_level *raw, size_t n,
                                  const double *grid, size_t count) {
    require(n>=2 && count>=2, MAGI_INVALID_ARGUMENT, "at least two source and output levels required");
    require(std::isfinite(c.elevation_msl_m) && std::isfinite(c.roughness_m) && c.roughness_m>0 &&
        std::isfinite(c.max_surface_gap_m) && c.max_surface_gap_m>=0 &&
        std::isfinite(c.gravity_mps2) && c.gravity_mps2>0,
        MAGI_INVALID_ARGUMENT, "invalid configuration");
    size_t estimate=magi_workspace_bytes(n,count);
    require(estimate!=SIZE_MAX && estimate<=c.memory_budget_bytes, MAGI_ALLOCATION, "workspace exceeds budget");
    std::vector<magi_level> a(raw,raw+n);
    for(const auto& row:a) validate(row);
    std::sort(a.begin(),a.end(),[](const auto& l,const auto& r){return l.z_agl_m<r.z_agl_m;});
    for(size_t i=1;i<n;++i) require(a[i].z_agl_m>a[i-1].z_agl_m && a[i].pressure_pa<a[i-1].pressure_pa,
        MAGI_INVALID_DATA,"duplicate height or pressure inversion");
    for(size_t i=0;i<count;++i) require(std::isfinite(grid[i]) && grid[i]>=0 && (i==0 || grid[i]>grid[i-1]),
        MAGI_INVALID_ARGUMENT,"output heights must be finite, nonnegative and strictly increasing");
    require(grid[count-1]<=a.back().z_agl_m && a.front().z_agl_m-grid[0]<=c.max_surface_gap_m,
        MAGI_COVERAGE,"source does not cover requested heights");
    Pchip p(a,&magi_level::pressure_pa,true), t(a,&magi_level::temperature_k),
        rh(a,&magi_level::relative_humidity_pct), u(a,&magi_level::u_east_mps), v(a,&magi_level::v_north_mps);
    std::vector<magi_sample> result(count);
    for(size_t i=0;i<count;++i) {
        auto& r=result[i]; auto& b=r.primary; b.z_agl_m=grid[i];
        auto it=std::lower_bound(a.begin(),a.end(),grid[i],[](const auto& l,double z){return l.z_agl_m<z;});
        if(it!=a.end() && it->z_agl_m==grid[i]) { b=*it; r.vertical_method=MAGI_SOURCE_LEVEL; }
        else if(grid[i]<a.front().z_agl_m) {
            b=a.front(); b.z_agl_m=grid[i];
            const double scale=std::log1p(grid[i]/c.roughness_m)/std::log1p(a.front().z_agl_m/c.roughness_m);
            b.u_east_mps*=scale; b.v_north_mps*=scale;
            /* Exact hydrostatic integration for constant T and RH (constant e):
             * dp/dz = -g(p-(1-epsilon)e)/(Rd*T). Tv changes with p.  ~A.C */
            double shift=(1-epsilon)*b.relative_humidity_pct*0.01*saturation(b.temperature_k);
            b.pressure_pa=shift+(b.pressure_pa-shift)*std::exp(c.gravity_mps2*(a.front().z_agl_m-grid[i])/(rd*b.temperature_k));
            r.vertical_method=MAGI_SURFACE;
        } else {
            b.pressure_pa=std::exp(p.at(grid[i])); b.temperature_k=t.at(grid[i]);
            b.relative_humidity_pct=rh.at(grid[i]); b.u_east_mps=u.at(grid[i]); b.v_north_mps=v.at(grid[i]);
            r.vertical_method=MAGI_PCHIP;
        }
        validate(b);
        r.z_msl_m=b.z_agl_m+c.elevation_msl_m;
        r.specific_humidity_kg_kg=humidity(b.pressure_pa,b.temperature_k,b.relative_humidity_pct);
        r.density_kgm3=b.pressure_pa/(rd*virtual_temperature(b.temperature_k,r.specific_humidity_kg_kg));
        r.wind_speed_mps=std::hypot(b.u_east_mps,b.v_north_mps);
        r.wind_from_deg=r.wind_speed_mps==0?missing:std::fmod(std::atan2(-b.u_east_mps,-b.v_north_mps)*180/std::acos(-1)+360,360);
        r.w_up_mps=missing; r.hypsometric_residual=missing;
        require(std::isfinite(r.z_msl_m) && std::isfinite(r.density_kgm3) && std::isfinite(r.wind_speed_mps),
            MAGI_INVALID_DATA,"derived state overflow");
    }
    for(size_t i=0;i<count;++i) {
        size_t lo=i?i-1:0, hi=i+1<count?i+1:count-1;
        const double dz=grid[hi]-grid[lo];
        result[i].shear_s_1=std::hypot((result[hi].primary.u_east_mps-result[lo].primary.u_east_mps)/dz,
            (result[hi].primary.v_north_mps-result[lo].primary.v_north_mps)/dz);
        if(i+1<count) {
            const auto& b=result[i]; const auto& e=result[i+1];
            const double tv=(virtual_temperature(b.primary.temperature_k,b.specific_humidity_kg_kg)+
                             virtual_temperature(e.primary.temperature_k,e.specific_humidity_kg_kg))*0.5;
            result[i].hypsometric_residual=std::abs((grid[i+1]-grid[i])-rd*tv/c.gravity_mps2*
                std::log(b.primary.pressure_pa/e.primary.pressure_pa))/(grid[i+1]-grid[i]);
        }
        require(std::isfinite(result[i].shear_s_1) && (i+1==count || std::isfinite(result[i].hypsometric_residual)),
            MAGI_INVALID_DATA,"diagnostic overflow");
    }
    return result;
}
}
extern "C" {
const char *magi_version(void) { return "0.3.0"; }
magi_config magi_default_config(void) { return {0,0.03,50,9.80665,256*1024*1024}; }
size_t magi_workspace_bytes(size_t n,size_t m) {
    constexpr size_t per_source=sizeof(magi_level)+17*sizeof(double);
    constexpr size_t overhead=4096;
    if(n<2 || m<2 || n>(SIZE_MAX-overhead)/per_source) return SIZE_MAX;
    size_t bytes=overhead+n*per_source;
    if(m>(SIZE_MAX-bytes)/sizeof(magi_sample)) return SIZE_MAX;
    return bytes+m*sizeof(magi_sample);
}
int32_t magi_reconstruct(const magi_config *c,const magi_level *levels,size_t n,
    const double *grid,size_t count,magi_sample *output,char *error,size_t cap) {
    if(error && cap) error[0]='\0';
    auto fail=[&](int code,const char *msg){ if(error && cap) std::snprintf(error,cap,"%s",msg); return code; };
    if(!c || !levels || !grid || !output || (!error && cap)) return fail(MAGI_INVALID_ARGUMENT,"null pointer");
    try {
        auto result=calculate(*c,levels,n,grid,count);
        std::copy(result.begin(),result.end(),output); return MAGI_OK;
    } catch(const magi::Error& e) { return fail(e.code,e.what()); }
      catch(const std::bad_alloc&) { return fail(MAGI_ALLOCATION,"allocation failed"); }
      catch(...) { return fail(MAGI_INTERNAL,"unexpected internal failure"); }
}
}
namespace magi {
std::vector<magi_sample> reconstruct(const std::vector<magi_level>& a,const std::vector<double>& z,const magi_config& c) {
    return calculate(c,a.data(),a.size(),z.data(),z.size());
}

}

extern "C" int32_t magi_reconstruct_w(const magi_config* c,const magi_level* levels,
    const double* w,size_t n,const double* grid,size_t count,magi_sample* output,char* error,size_t cap) {
    if(error&&cap) error[0]=0;
    auto fail=[&](int code,const char* msg){if(error&&cap)std::snprintf(error,cap,"%s",msg);return code;};
    if(!c||!levels||!w||!grid||!output||(!error&&cap))return fail(MAGI_INVALID_ARGUMENT,"null pointer");
    try {
        auto result=calculate(*c,levels,n,grid,count);
        std::vector<magi_level> vertical(levels,levels+n);
        for(size_t i=0;i<n;++i){require(std::isfinite(w[i]),MAGI_INVALID_DATA,"w must be complete and finite");vertical[i].u_east_mps=w[i];}
        std::sort(vertical.begin(),vertical.end(),[](const auto& a,const auto& b){return a.z_agl_m<b.z_agl_m;});
        Pchip interp(vertical,&magi_level::u_east_mps);
        for(size_t i=0;i<count;++i) if(grid[i]>=vertical.front().z_agl_m) result[i].w_up_mps=interp.at(grid[i]);
        std::copy(result.begin(),result.end(),output);return MAGI_OK;
    }catch(const magi::Error& e){return fail(e.code,e.what());}
     catch(const std::bad_alloc&){return fail(MAGI_ALLOCATION,"allocation failed");}
     catch(...){return fail(MAGI_INTERNAL,"unexpected w reconstruction failure");}
}
