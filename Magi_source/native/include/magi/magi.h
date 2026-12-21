// MAGI — Define a interface de acesso ao núcleo MAGI.
// Arthur Cau, Lead do PRSIM, 2026. ~A.C
#ifndef MAGI_H
#define MAGI_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* ABI 1. All doubles use SI except relative humidity (%) and direction (degrees).
 * See docs/API.md before integrating. No pointer ownership crosses the ABI.  ~A.C */
#define MAGI_ABI_VERSION 1
#define MAGI_OK 0
#define MAGI_INVALID_ARGUMENT 1
#define MAGI_INVALID_DATA 2
#define MAGI_COVERAGE 3
#define MAGI_ALLOCATION 4
#define MAGI_INTERNAL 5
#define MAGI_SOURCE_LEVEL 0
#define MAGI_PCHIP 1
#define MAGI_SURFACE 2
typedef struct {
    double z_agl_m, pressure_pa, temperature_k, relative_humidity_pct;
    double u_east_mps, v_north_mps;
} magi_level;
typedef struct {
    double elevation_msl_m, roughness_m, max_surface_gap_m;
    double gravity_mps2;
    size_t memory_budget_bytes;
} magi_config;
typedef struct {
    magi_level primary;
    double z_msl_m, specific_humidity_kg_kg, density_kgm3;
    double wind_speed_mps, wind_from_deg, w_up_mps;
    double shear_s_1, hypsometric_residual;
    int32_t vertical_method;
} magi_sample;
const char *magi_version(void);
magi_config magi_default_config(void);
/* Input levels may be unsorted; duplicate heights and nondecreasing pressure
 * are rejected. Output grid must be strictly increasing and nonnegative.
 * output has capacity grid_count. On failure output is unchanged.
 * error may be NULL iff error_capacity=0; messages are truncated and NUL ended.
 * Arrays must not overlap. Calls are independent and thread safe.  ~A.C */
int32_t magi_reconstruct(const magi_config *config,
    const magi_level *levels, size_t level_count,
    const double *grid_agl_m, size_t grid_count,
    magi_sample *output, char *error, size_t error_capacity);
/* Conservative workspace estimate for reconstruction, excluding caller arrays.
 * SIZE_MAX means arithmetic overflow or unsupported dimensions.  ~A.C */
/* Optional complete geometric vertical velocity, m/s, aligned with source rows.
 * PCHIP inside source coverage; w remains NaN in modeled surface layer.
 * Does not interpret pressure velocity (Pa/s) as geometric w. Same output atomicity.  ~A.C */
int32_t magi_reconstruct_w(const magi_config*, const magi_level*, const double*, size_t,
    const double*, size_t, magi_sample*, char*, size_t);
size_t magi_workspace_bytes(size_t level_count, size_t grid_count);
#ifdef __cplusplus
}
#endif
#endif
