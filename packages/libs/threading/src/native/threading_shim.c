#include <stdint.h>

static volatile int64_t g_tp_counter = 0;

extern int64_t _InterlockedIncrement64(int64_t volatile *Addend);
#pragma intrinsic(_InterlockedIncrement64)

void wb_tp_work_cb(uint64_t instance, uint64_t context, uint64_t work);

uint64_t wb_tp_work_cb_addr(void) {
    return (uint64_t)(uintptr_t)&wb_tp_work_cb;
}

void wb_tp_counter_reset(void) {
    g_tp_counter = 0;
}

void wb_tp_counter_inc(uint64_t _ctx) {
    (void)_ctx;
    _InterlockedIncrement64(&g_tp_counter);
}

int64_t wb_tp_counter_get(void) {
    return g_tp_counter;
}
