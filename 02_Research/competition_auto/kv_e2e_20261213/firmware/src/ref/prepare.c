/* Offline ARM work microbenchmark. Plan nibble order 00, 01, 10, 11, NS first.
 * Input: x[0..7] for a zero-count final second, first-cycle flag, then
 * an upstream CERTIFIED axis mask (NS high -> bit 1; EW high -> bit 0).
 * No observation from the final second is visible during preparation.
 * Four zero IDs are valid placeholders if a final occupancy override is certain.
 * Return bits 16+ contain the number of S calls for this experiment only.
 */
#include "occ.h"
#include "model/fine_model.h"

void boot(void) { fine_model_enable_fpu(); }

static const uint8_t plan_id[9] = {2,8,4,6,0,5,3,7,1}; /* g_NS = 8 .. 16 */

unsigned prepare(const unsigned *v) {
#if USE_PROOF
    if (v[9]) return 0;
#endif
    unsigned word=0, x[8];
    const occ_state s={0};
    for (unsigned i=0; i<4; ++i) {
        const unsigned a=i>>1, b=i&1;
        x[0]=v[0]+a; x[1]=v[1]+b;
        x[2]=v[2]+a; x[3]=v[3]+b;
        x[4]=v[8] ? x[2] : v[4]; x[5]=v[8] ? x[3] : v[5];
        x[6]=v[8] ? x[2] : v[6]; x[7]=v[8] ? x[3] : v[7];
        unsigned g=occ_choose(OCC_S,&s,x);
        if(g<8 || g>16) return 0xffffffffu;
        word|=(unsigned)plan_id[g-8] << (i*4u);
    }
    return word | (4u<<16);
}

