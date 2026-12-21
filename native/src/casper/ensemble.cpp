// MAGI — Gera ensembles atmosféricos sintéticos.
// Arthur Cau, Lead do PRSIM, 2026. ~A.C
#include "../common/statistical_support.hpp"
using namespace magi::detail;
namespace { double es(double t){double c=t-273.15;return 611.2*std::exp(17.67*c/(c+243.5));} }
struct magi_ensemble_state {
    magi_config config;
    size_t l, d, start=0, tried=0, limit;
    std::vector<magi_level> raw;
    std::vector<double> z;
    std::vector<magi_sample> base;
    Eigen::VectorXd eigen;
    Matrix modes;
    std::mt19937_64 rng;
    magi_ensemble_state(const magi_config& cfg,const magi_level* nominal,size_t levels,
        const double* covariance,uint64_t seed,double retain,size_t max_attempts):
        config(cfg),l(levels),d(4*levels),limit(max_attempts),rng(seed) {
        auto c=&config;
        raw.assign(nominal,nominal+l);
        for(auto& r:raw)z.push_back(r.z_agl_m);
        base=magi::reconstruct(raw,z,*c);
        Eigen::Map<const Matrix> cov(covariance,d,d);
        need(cov.allFinite(),MAGI_INVALID_DATA,"nonfinite covariance");
        double tol=1e-10*std::max(1.,cov.cwiseAbs().maxCoeff());
        need((cov-cov.transpose()).cwiseAbs().maxCoeff()<=tol,MAGI_INVALID_DATA,"asymmetric covariance");
        Eigen::SelfAdjointEigenSolver<Matrix> solver((cov+cov.transpose())*.5);
        need(solver.info()==Eigen::Success,MAGI_INVALID_DATA,"eigendecomposition failed");
        eigen=solver.eigenvalues();
        need(eigen.minCoeff()>=-tol,MAGI_INVALID_DATA,"covariance is not positive semidefinite");
        eigen=eigen.cwiseMax(0.);
        double total=eigen.sum(),kept=0;start=d;
        while(start>0&&kept<retain*total){--start;kept+=eigen[start];}
        modes=solver.eigenvectors();
    }
    double normal(){
        // Strictly open (0,1) even after binary64 rounding: use 52-bit centers. ~A.C
        double a=((rng()>>12)+.5)*0x1.0p-52, b=((rng()>>12)+.5)*0x1.0p-52;
        return std::sqrt(-2*std::log(a))*std::cos(2*std::acos(-1)*b);
    }
    std::vector<magi_sample> next(){
        auto c=&config;
        while(tried<limit){
            ++tried;Eigen::VectorXd noise=Eigen::VectorXd::Zero(d);
            for(size_t j=start;j<d;++j)noise+=modes.col(j)*std::sqrt(eigen[j])*normal();
            auto candidate=raw;std::vector<double> tv(l);bool valid=true;
            for(size_t k=0;k<l;++k){
                auto& a=candidate[k];a.u_east_mps+=noise[k];a.v_north_mps+=noise[l+k];a.temperature_k+=noise[2*l+k];
                double q=base[k].specific_humidity_kg_kg+noise[3*l+k];
                if(!std::isfinite(q)||q<0||q>=1||a.temperature_k<173.15||a.temperature_k>333.15){valid=false;break;}
                tv[k]=a.temperature_k*(1+(1/.622-1)*q);
                if(k)a.pressure_pa=candidate[k-1].pressure_pa*std::exp(-c->gravity_mps2*(z[k]-z[k-1])/(287.05*.5*(tv[k-1]+tv[k])));
                double e=q*a.pressure_pa/(.622+.378*q);a.relative_humidity_pct=100*e/es(a.temperature_k);
                if(!std::isfinite(a.relative_humidity_pct)||a.relative_humidity_pct>100){valid=false;break;}
            }
            if(!valid)continue;
            try {auto r=magi::reconstruct(candidate,z,*c);return r;}
            catch(const magi::Error& e){if(e.code!=MAGI_INVALID_DATA)throw;}
        }
        throw magi::Error(MAGI_INVALID_DATA,"ensemble attempt limit exhausted");
    }
};
extern "C" int32_t magi_ensemble_create(const magi_config* c,const magi_level* nominal,size_t l,
    const double* covariance,uint64_t seed,double retain,size_t limit,magi_ensemble_state** state,char* error,size_t cap){
    return guard(error,cap,[&]{
        need(c&&nominal&&covariance&&state&&l>=2&&l<=2500&&limit>0&&std::isfinite(retain)&&retain>0&&retain<=1,
            MAGI_INVALID_ARGUMENT,"invalid stream arguments");
        budget_check(1,4*l,c->memory_budget_bytes);
        *state=new magi_ensemble_state(*c,nominal,l,covariance,seed,retain,limit);
    });
}
extern "C" int32_t magi_ensemble_next(magi_ensemble_state* state,magi_sample* output,size_t capacity,
    size_t* attempts,char* error,size_t cap){
    return guard(error,cap,[&]{
        need(state&&output&&attempts&&capacity>=state->l,MAGI_INVALID_ARGUMENT,"invalid stream output");
        try {auto r=state->next();std::copy(r.begin(),r.end(),output);*attempts=state->tried;}
        catch(...){*attempts=state->tried;throw;}
    });
}
extern "C" void magi_ensemble_destroy(magi_ensemble_state* state){delete state;}
extern "C" int32_t magi_ensemble(const magi_config* c,const magi_level* nominal,size_t l,
    const double* covariance,size_t members,uint64_t seed,double retain,size_t limit,
    magi_sample* output,size_t* attempts,char* error,size_t cap){
    return guard(error,cap,[&]{
        need(c&&nominal&&covariance&&output&&attempts&&l>=2&&l<=2500&&members>0&&limit>=members&&
            std::isfinite(retain)&&retain>0&&retain<=1,MAGI_INVALID_ARGUMENT,"invalid ensemble arguments");
        budget_check(members,4*l,c->memory_budget_bytes);
        need(8.L*(8.L*4*l*4*l+2.L*members*4*l)+members*static_cast<long double>(l)*sizeof(magi_sample)+4096<=c->memory_budget_bytes,
            MAGI_ALLOCATION,"ensemble output exceeds budget");
        magi_ensemble_state state(*c,nominal,l,covariance,seed,retain,limit);
        std::vector<magi_sample> result;result.reserve(members*l);
        try {for(size_t i=0;i<members;++i){auto r=state.next();result.insert(result.end(),r.begin(),r.end());}}
        catch(...){*attempts=state.tried;throw;}
        *attempts=state.tried;std::copy(result.begin(),result.end(),output);
    });
}
