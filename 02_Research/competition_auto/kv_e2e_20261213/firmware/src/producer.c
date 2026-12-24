#include "producer.h"
#include <limits.h>

#if UINT_MAX != 0xffffffffu
#error The frozen reference requires a 32-bit unsigned int
#endif
extern unsigned prepare(const unsigned *v);

result29 schedule29(const prefix29 *p, uint16_t active_epoch) {
    const result29 bad = {REJECT_PREFIX, 0, 0};
    if (!p || p->valid != 1 || p->epoch != active_epoch ||
        p->first_cycle > 1 || p->prior_two > 3 ||
        (p->first_cycle && p->prior_two)) return bad;

    /* Leave room to add one detection on either axis for the four branches. */
    if (p->x[0] > 599 || p->x[1] > 599 ||
        p->x[2] > 29 || p->x[3] > 29) return bad;
    for (unsigned i=4; i<8; ++i)
        if (p->x[i] > 30) return bad;

    unsigned lower = p->prior_two;
    for (unsigned i=0; i<4; ++i) {
        if (p->covered_us[i] > 29000000u) return bad;
        if (p->covered_us[i] >= 15000000u) lower |= (i<2 ? 2u : 1u);
    }
    if (lower) return (result29){SKIP_PACKET, 0, (uint8_t)lower};

    unsigned v[10] = {0};
    for (unsigned i=0; i<8; ++i) v[i] = p->x[i];
    v[8] = p->first_cycle;
    unsigned out = prepare(v);
    if ((out >> 16) != 4u) return bad;  /* includes 0xffffffff error */
    for (unsigned i=0; i<4; ++i)
        if (((out >> (4*i)) & 15u) > 8u) return bad;
    uint32_t packet = ((uint32_t)active_epoch << 16) | (out & 0xffffu);
    return (result29){SEND_PACKET, packet, 0};
}
