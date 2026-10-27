#ifndef MAYBE_AES_H
#define MAYBE_AES_H

#if __has_include("generated_aes.h")
#define HAS_GENERATED_AES 1
#include "generated_aes.h"
#endif

#endif

