#ifndef ZX7_OCC_PROTOTYPE_H
#define ZX7_OCC_PROTOTYPE_H
#include <stdint.h>

/* Independent state per intersection. Start from 0. One update per COMPLETE
   30 s cycle. Input N,S,E,W at 10^-6 percentage point resolution. In hardware
   high bits could be produced upstream; no floating point needed here. */
typedef struct { uint8_t bits; } occ_state;
typedef enum { OCC_S, OCC_H, OCC_H12, OCC_O, OCC_OS, OCC_O12 } occ_mode;
int occ_push(occ_state *s, const uint32_t u[4]);
unsigned occ_window(const occ_state *s);
unsigned occ_choose(occ_mode mode,const occ_state *s,const unsigned x[8]);
#endif
