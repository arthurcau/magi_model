// MAGI — Define operações estatísticas e contratos de ensembles.
// Arthur Cau, Lead do PRSIM, 2026. ~A.C
#ifndef MAGI_STATISTICS_H
#define MAGI_STATISTICS_H
#include "magi.h"
#ifdef __cplusplus
extern "C" {
#endif
/* Row-major complete samples H x D. D=4L for atmospheric states [u,v,T,q].
 * shrinkage in [0,1], applied to standardized sample covariance toward identity.
 * Constant components have zero covariance. All buffers caller-owned, disjoint.
 * Output unchanged on failure. Workspace limited by budget.  ~A.C */
int32_t magi_covariance(const double *samples, size_t h, size_t d, double shrinkage,
    size_t budget, double *mean, double *covariance, char *error, size_t cap);
/* Dimensional covariance D x D, D=4L. Gaussian modes via symmetric eigensolver.
 * Surface pressure anchored at nominal first output level. Returned members are
 * contiguous member-major arrays of L samples. attempts includes rejections.
 * seed + mt19937_64 + explicit Box-Muller; retain in (0,1].  ~A.C */
int32_t magi_ensemble(const magi_config *config, const magi_level *nominal, size_t l,
    const double *covariance, size_t members, uint64_t seed, double retain,
    size_t max_attempts, magi_sample *output, size_t *attempts, char *error, size_t cap);
/* Streaming API: create factors once and owns a private copy of its inputs.
 * next writes exactly L samples only on success. attempts is cumulative, also
 * on exhaustion. One handle must not be used concurrently; independent handles
 * are independent. destroy(NULL) is valid. Destroy with this same library.
 * Creation leaves *state unchanged on failure; initialize it to NULL.  ~A.C */
typedef struct magi_ensemble_state magi_ensemble_state;
int32_t magi_ensemble_create(const magi_config*, const magi_level*, size_t,
    const double*, uint64_t, double, size_t, magi_ensemble_state**, char*, size_t);
int32_t magi_ensemble_next(magi_ensemble_state*, magi_sample*, size_t, size_t*, char*, size_t);
void magi_ensemble_destroy(magi_ensemble_state*);
#ifdef __cplusplus
}
#endif
#endif
