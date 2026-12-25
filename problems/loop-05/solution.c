#include <stdio.h>

int main(void) {
    int x, count = 0, sum = 0;
    scanf("%d", &x);
    while (x != -1) {
        count++;
        sum += x;
        scanf("%d", &x);
    }
    if (count == 0) {
        printf("none\n");
    } else {
        printf("%d %.1f\n", count, 1.0 * sum / count);
    }
    return 0;
}
