// MAGI — Verifica a compatibilidade da API C.
// Arthur Cau, Lead do PRSIM, 2026. ~A.C
#include "magi/magi.h"
#include <string.h>
int main(void) {
    magi_config c=magi_default_config();
    magi_level a[2]={{0,100000,290,50,1,2},{100,99000,289,50,2,3}};
    double z[2]={0,100}; magi_sample out[2]; char err[128];
    if(magi_reconstruct(&c,a,2,z,2,out,err,sizeof(err))!=MAGI_OK) return 1;
    if(out[0].primary.pressure_pa!=100000) return 2;
    magi_sample saved[2]; memcpy(saved,out,sizeof(out)); z[1]=101;
    if(magi_reconstruct(&c,a,2,z,2,out,err,sizeof(err))!=MAGI_COVERAGE) return 3;
    if(memcmp(saved,out,sizeof(out))!=0 || !err[0]) return 4;
    if(magi_reconstruct(0,a,2,z,2,out,err,sizeof(err))!=MAGI_INVALID_ARGUMENT) return 5;
    return 0;
}
