// MAGI — Calcula covariância dos perfis históricos.
// Arthur Cau, Lead do PRSIM, 2026. ~A.C
#include "../common/statistical_support.hpp"
using namespace magi::detail;
extern "C" int32_t magi_covariance(const double* input,size_t h,size_t d,double alpha,size_t budget,
    double* mean,double* covariance,char* error,size_t cap) {
    return guard(error,cap,[&]{
        need(input&&mean&&covariance&&h>=2&&std::isfinite(alpha)&&alpha>=0&&alpha<=1,MAGI_INVALID_ARGUMENT,"invalid covariance arguments");
        budget_check(h,d,budget);
        Eigen::Map<const Matrix> x(input,h,d);
        need(x.allFinite(),MAGI_INVALID_DATA,"incomplete historical sample");
        Eigen::VectorXd mu=x.colwise().mean();
        Matrix centered=x.rowwise()-mu.transpose();
        Eigen::VectorXd scale=(centered.array().square().colwise().sum()/(h-1)).sqrt();
        Matrix y=centered;
        for(size_t j=0;j<d;++j) {if(scale[j]>0)y.col(j)/=scale[j];else y.col(j).setZero();}
        Matrix cy=(y.transpose()*y)/(h-1);
        cy*=1-alpha;
        for(size_t j=0;j<d;++j) if(scale[j]>0)cy(j,j)+=alpha;
        Matrix cx=scale.asDiagonal()*cy*scale.asDiagonal();
        need(mu.allFinite()&&cx.allFinite(),MAGI_INVALID_DATA,"covariance overflow");
        std::copy(mu.data(),mu.data()+d,mean);std::copy(cx.data(),cx.data()+d*d,covariance);
    });
}
