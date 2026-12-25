#include <stdio.h>

int main(void) {
    int a, d, n;
    scanf("%d %d %d", &a, &d, &n);
    int sum = 0, today = a;
    for (int i = 0; i <= n; i++) {
        sum += today;
        today += d;
    }
    printf("%d\n", sum);
    return 0;
}
