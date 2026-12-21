// MAGI — Verifica a física do núcleo nativo.
// Arthur Cau, Lead do PRSIM, 2026. ~A.C
#include "magi/magi.hpp"
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <limits>
void check(bool ok) { if(!ok) { std::cerr<<"check failed\n"; std::exit(1); } }
bool near(double a,double b,double tol=1e-10) { return std::abs(a-b)<=tol*std::max(1.,std::abs(b)); }
int main() {
    auto c=magi_default_config(); c.elevation_msl_m=450;
    const double g=c.gravity_mps2, rd=287.05, t=290;
    std::vector<magi_level> a;
    for(double z:{10.,100.,500.,1000.}) a.push_back({z,100000*std::exp(-g*z/(rd*t)),t,0,2+z*.01,0});
    std::vector<double> z={0,10,50,100,250,500,1000};
    auto b=magi::reconstruct(a,z,c);
    check(near(b[0].primary.pressure_pa,100000));
    check(b[0].vertical_method==MAGI_SURFACE && std::isnan(b[0].wind_from_deg));
    check(std::isnan(b[0].w_up_mps) && near(b[0].z_msl_m,450));
    check(b[1].primary.pressure_pa==a[0].pressure_pa && b[1].vertical_method==MAGI_SOURCE_LEVEL);
    for(size_t i=1;i<b.size();++i) {
        check(near(b[i].primary.pressure_pa,100000*std::exp(-g*z[i]/(rd*t))));
        check(near(b[i].primary.u_east_mps,2+z[i]*.01));
        check(near(b[i].density_kgm3,b[i].primary.pressure_pa/(rd*t)));
        check(near(b[i].wind_from_deg,270));
        if(i+1<b.size()) check(b[i].hypsometric_residual<1e-10);
    }
    auto reject=[&](std::vector<magi_level> input,std::vector<double> grid,int expected) {
        try { magi::reconstruct(input,grid,c); check(false); } catch(const magi::Error& e) {check(e.code==expected);}
    };
    reject(a,{0,1001},MAGI_COVERAGE);
    reject(a,{10,10},MAGI_INVALID_ARGUMENT);
    auto bad=a; bad[1].z_agl_m=10; reject(bad,z,MAGI_INVALID_DATA);
    bad=a; bad[1].pressure_pa=200000; reject(bad,z,MAGI_INVALID_DATA);
    bad=a; bad[1].temperature_k=std::numeric_limits<double>::quiet_NaN(); reject(bad,z,MAGI_INVALID_DATA);
    bad=a; bad[0].z_agl_m=90; reject(bad,z,MAGI_COVERAGE);
    bad=a; for(auto& r:bad) r.relative_humidity_pct=50;
    auto moist=magi::reconstruct(bad,z,c);
    double e=.5*611.2*std::exp(17.67*(t-273.15)/(t-273.15+243.5));
    check(near(moist[1].specific_humidity_kg_kg,.622*e/(a[0].pressure_pa-.378*e)));
    check(moist[1].density_kgm3<b[1].density_kgm3);
    check(magi_workspace_bytes(SIZE_MAX,2)==SIZE_MAX);
    c.memory_budget_bytes=1; reject(a,z,MAGI_ALLOCATION);
    std::cout<<"core checks passed\n";
}
