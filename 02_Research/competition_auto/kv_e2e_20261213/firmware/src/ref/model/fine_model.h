#ifndef TA_FINE_MODEL_H
#define TA_FINE_MODEL_H

/* At startup use the balanced 12/12 split. For subsequent cycles use only
 * observed information: two current queues, then the NS/EW arrival counts
 * for the last, preceding, and second preceding finished 30-second cycles.
 * Repeat the earliest finished cycle until a full history is available.
 * With an invalid input (NULL or more than 30 arrivals per axis/cycle), use 12. */
unsigned fine_model_select(const unsigned features[8]);
void fine_model_enable_fpu(void);

#endif
