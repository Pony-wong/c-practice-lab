#include <stdio.h>

int limit(int x, int low, int high) {
    if (x < low) return low;
    if (x > high) return high;
    return x;
}

int main(void) {
    int x, low, high;
    scanf("%d %d %d", &x, &low, &high);
    printf("%d\n", limit(x, low, high));
    return 0;
}
