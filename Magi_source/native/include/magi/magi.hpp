// MAGI — Define a interface de acesso ao núcleo MAGI.
// Arthur Cau, Lead do PRSIM, 2026. ~A.C
#pragma once
#include "magi.h"
#include <stdexcept>
#include <string>
#include <vector>
namespace magi {
class Error : public std::runtime_error {
public:
    int32_t code;
    Error(int32_t c, const std::string &message): std::runtime_error(message), code(c) {}
};
/* Value-owning convenience interface. Same numerical contract as the C ABI.  ~A.C */
std::vector<magi_sample> reconstruct(const std::vector<magi_level>& levels,
    const std::vector<double>& grid, const magi_config& config = magi_default_config());
}
