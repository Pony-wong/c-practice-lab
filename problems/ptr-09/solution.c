#include <stdio.h>

int main(void) {
    int a, b, big;
    int *best = &big;
    scanf("%d %d", &a, &b);
    if (a > b) {
        *best = a;
    } else {
        *best = b;
    }
    printf("%d\n", *best);
    return 0;
}
