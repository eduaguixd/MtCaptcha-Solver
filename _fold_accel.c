
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
  #define EXPORT __declspec(dllexport)
#else
  #define EXPORT __attribute__((visibility("default")))
#endif

static void fold_array(const uint8_t *a1, int n, int fold_count, uint8_t *out) {
    int i, f, x, offset, y, z, val;
    uint8_t *a2 = (uint8_t *)malloc(n);

    for (i = 0; i < n; i++) a2[i] = a1[n - 1 - i];
    memcpy(out, a1, n);

    offset = 0; y = 0; z = 0;
    for (f = 0; f < fold_count; f++) {
        offset++;
        for (x = 0; x < n; x++) {
            val = ((int)out[x] + (int)a2[(x + offset) % n]) * 73 / 8 + y + z;
            out[x] = (uint8_t)(val % 64);
            z = y >> 1;
            y = out[x] >> 1;
        }
    }
    free(a2);
}

static int32_t hash_int_ary(const uint8_t *a, int n) {
    uint32_t h = 0;
    int i;
    int32_t sh;
    for (i = 0; i < n; i++) {
        h = (h << 5) - h + a[i];
    }
    sh = (int32_t)h;
    return sh < 0 ? -sh : sh;
}

EXPORT int solve_fold(
    const int32_t *seed_ints, int n, int depth, int xor_val,
    int32_t *out_hi, int32_t *out_lo)
{
    uint8_t *arr = (uint8_t *)malloc(n);
    uint8_t *tmp = (uint8_t *)malloc(n);
    int d;
    int32_t hashed;

    for (d = 0; d < n; d++) arr[d] = (uint8_t)seed_ints[d];

    for (d = 0; d < depth; d++) {
        fold_array(arr, n, 31, tmp);
        memcpy(arr, tmp, n);

        fold_array(arr, n, xor_val, tmp);
        hashed = hash_int_ary(tmp, n) % 4096;

        out_hi[d] = (hashed >> 6) % 64;
        out_lo[d] = hashed & 63;
    }

    free(arr);
    free(tmp);
    return depth;
}
