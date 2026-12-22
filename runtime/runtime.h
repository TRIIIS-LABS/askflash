#pragma once
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
// One program: Lua source plus its images, as packed by app/mac/bundle.py.
// The caller keeps `data` alive until af_destroy.
typedef struct FlashVM FlashVM;
FlashVM *af_open(const void *data, size_t size, uint32_t seed);
const char *af_error(FlashVM *vm);
int af_draw(FlashVM *vm, uint16_t *pixels, double seconds);
// Finger down, moving and up. A short still touch also calls tap.
void af_press(FlashVM *vm, int x, int y);
void af_drag(FlashVM *vm, int x, int y);
void af_release(FlashVM *vm, int x, int y, int tapped);
void af_shake(FlashVM *vm);
// Gravity in screen axes (x right, y down, z into the screen), in g.
void af_tilt(FlashVM *vm, float x, float y, float z);
// Local wall clock in seconds since 1970, or 0 while unknown.
void af_clock(FlashVM *vm, int64_t local);
// Values the program keeps across restarts.
enum { AF_SAVE_MAX = 2048 };
int af_dirty(FlashVM *vm);
size_t af_saved(FlashVM *vm, uint8_t *out);
void af_restore(FlashVM *vm, const uint8_t *data, size_t size);
// Work done by the last frame: VM instructions (in thousands) and pixels.
void af_cost(FlashVM *vm, int *instructions, int *pixels, int *memory);
enum { AF_USES_TILT = 1, AF_USES_SHAKE = 2 };
int af_uses(FlashVM *vm);
void af_destroy(FlashVM *vm);
#ifdef __cplusplus
}
#endif
