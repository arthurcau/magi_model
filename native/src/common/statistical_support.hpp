// MAGI — Fornece utilitários internos para operações estatísticas.
// Arthur Cau, Lead do PRSIM, 2026. ~A.C
#pragma once
#include "magi/statistics.h"
#include "magi/magi.hpp"
#include <Eigen/Dense>
#include <Eigen/Eigenvalues>
#include <cmath>
#include <cstdio>
#include <random>
#include <limits>
#include <algorithm>
namespace magi::detail {
using Matrix = Eigen::Matrix<double,Eigen::Dynamic,Eigen::Dynamic,Eigen::RowMajor>;
inline void need(bool ok,int code,const char* msg) {if(!ok) throw magi::Error(code,msg);}
inline void budget_check(size_t n,size_t d,size_t budget) {
    need(d>0 && n>0 && d<=10000 && n<=10000000,MAGI_INVALID_ARGUMENT,"invalid matrix dimensions");
    long double bytes=8.L*(8.L*d*d+2.L*n*d)+4096;
    need(bytes<=budget,MAGI_ALLOCATION,"statistical workspace exceeds budget");
}
template<class F> int32_t guard(char* e,size_t cap,F fn) {
    if(!e && cap) return MAGI_INVALID_ARGUMENT;
    if(e && cap) e[0]=0;
    try {fn();return MAGI_OK;}
    catch(const magi::Error& x){if(e&&cap)std::snprintf(e,cap,"%s",x.what());return x.code;}
    catch(const std::bad_alloc&){if(e&&cap)std::snprintf(e,cap,"allocation failed");return MAGI_ALLOCATION;}
    catch(...){if(e&&cap)std::snprintf(e,cap,"internal statistical failure");return MAGI_INTERNAL;}
}
}
