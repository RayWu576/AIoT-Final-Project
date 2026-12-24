#ifndef TRAFFICAGENT_PRODUCER_H
#define TRAFFICAGENT_PRODUCER_H
#include <stdint.h>

/* Prefix only. Both masks use NS=2, EW=1. All four coverage bounds refer to
 * a single lane each, in N,S,E,W order. Do not accumulate across lanes.
 * The caller certifies that prior_two and prefix are valid, monotonic and
 * time-aligned to the eventual complete occupancy sample for this epoch. */
typedef struct {
    unsigned x[8];          /* final-second observation assumed 00 */
    uint32_t covered_us[4]; /* lower bounds over [0,29 s) */
    uint16_t epoch;
    uint8_t valid, first_cycle, prior_two;
} prefix29;
typedef enum { REJECT_PREFIX=-1, SKIP_PACKET=0, SEND_PACKET=1 } status29;
typedef struct {
    status29 status;
    uint32_t packet;       /* meaningful only on SEND_PACKET */
    uint8_t certified;     /* lower bound, NEVER a final decision */
} result29;

/* Call only at the 29 s snapshot. No output is a traffic-light command.
 * An external transport must send only SEND_PACKET before the boundary.
 * On error, flag it upstream and suppress writes. */
result29 schedule29(const prefix29 *p, uint16_t active_epoch);
#endif
