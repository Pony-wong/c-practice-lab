#include <stdio.h>

int main(void) {
    int i;
    for (i = 1; i <= 8; i++) {
        if (i == 2) continue;
        if (i == 5) break;
        printf("%d ", i);
    }
    printf("%d\n", i);
    return 0;
}
