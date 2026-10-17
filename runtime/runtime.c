#include <inttypes.h>
#include <stdlib.h>
#include <stdio.h>

int64_t __odenc_runtime_input(void) {
    int64_t value;
    if (scanf("%" SCNd64 , &value) != 1) {
        fputs("input_int: expected an integer of type int64_t\n", stderr);
        exit(EXIT_FAILURE);
    }
    return value;
}

void __odenc_runtime_print(int64_t x) {
    printf("%" PRId64 "\n", x);
}
